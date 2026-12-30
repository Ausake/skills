# -*- coding: utf-8 -*-
"""Bande son du film : voix nettoyée, une musique sous la voix, un son sur chaque coup, -14 LUFS.

python mixer.py <dossier du film>        écrit son/mix.wav et affiche les mesures

Dans film.json :
  "musique": {"fichier": "son/musique.mp3", "entree": "P02", "depart": 0.7,
              "reprises": {"P08": 92.5}, "silences": ["B05"]}
     entree : plan où elle commence ; depart : seconde du morceau ; reprises : plan -> seconde du morceau où sauter ;
     silences : blocs où la voix reste seule.
  "son_coup": "son/coup.wav"             posé sur chaque plan "coup": true
voix/silence.wav (quelques secondes de la pièce vide, facultatif) sert à retirer le souffle.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pyloudnorm
import soundfile as sf

SR, FPS = 48000, 24
VOIX_LUFS, ECART, REMONTEE, CIBLE = -16.0, 15.0, 6.0, -14.0
PLAFOND = 0.74  # limiteur, sous la crête vraie de -1,5 dB


def lire(fichier):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(fichier), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if r.returncode:
        sys.exit("Son illisible : %s" % fichier)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()


def filtrer(x, filtre):
    with tempfile.TemporaryDirectory() as d:
        sf.write(d + "/a.wav", x, SR, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", d + "/a.wav", "-af", filtre, "-ar", str(SR), "-c:a", "pcm_f32le", d + "/b.wav"], check=True)
        y = sf.read(d + "/b.wav", dtype="float32")[0]
    return np.pad(y, ((0, max(0, len(x) - len(y))), (0, 0)))[:len(x)]


def lufs(x):
    if len(x) < 0.4 * SR:
        x = np.tile(x, (int(0.4 * SR / len(x)) + 1, 1))
    return pyloudnorm.Meter(SR).integrated_loudness(x)


def actif(x):
    """Niveau (dB) des passages sonores : tranches de 20 ms à moins de 30 dB de la plus forte."""
    h = SR // 50
    n = max(1, len(x) // h)
    p = np.mean(np.square(x[:n * h], dtype=np.float64).reshape(n, -1), axis=1)
    return 10 * np.log10(p[p >= p.max() * 1e-3].mean() + 1e-12)


def gain(db):
    return 10 ** (db / 20)


def ech(images):
    return round(images * SR / FPS)


def piste_voix(dossier, voix, n):
    silence, piste = dossier / "voix" / "silence.wav", np.zeros((n, 2), np.float32)
    for ligne, t in voix.items():
        x = lire(dossier / "voix" / "segments" / (ligne + ".wav"))
        if silence.exists():
            import noisereduce
            x = noisereduce.reduce_noise(y=x.T, y_noise=lire(silence).T, sr=SR, stationary=True, prop_decrease=0.9).T.astype(np.float32)
        a = ech(t["debut"])
        x = x[:n - a] * gain(-20 - actif(x))
        piste[a:a + len(x)] += x
    piste = filtrer(piste, "highpass=f=80,acompressor=threshold=-20dB:ratio=2.5:attack=10:release=120")
    return piste * gain(VOIX_LUFS - lufs(piste))


def piste_musique(dossier, m, T, blocs, voix, parole, n):
    source, reprises = lire(dossier / m["fichier"]), m.get("reprises", {})
    debut = ech(T[m["entree"]]["debut"])
    sauts = sorted([(debut, m.get("depart", 0))] + [(ech(T[p]["debut"]), s) for p, s in reprises.items()])
    silences = [tuple(ech(i) for i in blocs[b]) for b in m.get("silences", [])]
    piste, fondu = np.zeros((n, 2), np.float32), round(0.25 * SR)
    for k, (a, s) in enumerate(sauts):
        z = sauts[k + 1][0] if k + 1 < len(sauts) else n
        z = min(n, z + (fondu if k + 1 < len(sauts) else 0))
        i = round(s * SR)
        if len(source) - i < z - a:
            sys.exit("Morceau trop court après %.1f s : ajouter une reprise" % s)
        x = source[i:i + z - a].copy()
        entree = round(0.005 * SR) if k == 0 else fondu
        x[:entree] *= np.sin(np.linspace(0, np.pi / 2, entree))[:, None]
        if k + 1 < len(sauts):
            x[-fondu:] *= np.cos(np.linspace(0, np.pi / 2, fondu))[:, None]
        piste[a:z] += x
    # niveau phrase par phrase, puis remontée dans les trous de voix
    points, precedent = [], None
    for t in voix.values():
        a, z = ech(t["debut"]), ech(t["fin"])
        if z <= debut or any(a < f and z > d for d, f in silences):
            continue
        g = np.clip(VOIX_LUFS - ECART - lufs(piste[max(a, debut):z]), -40, 20)
        if precedent is not None and a - precedent[0] > 0.6 * SR:
            points += [(precedent[0] + 0.2 * SR, precedent[1] + REMONTEE), (a - 0.15 * SR, g + REMONTEE)]
        points += [(a, g), (z, g)]
        precedent = (z, g)
    if not points:
        sys.exit("La musique ne passe sous aucune phrase : vérifier entree et silences")
    points.append((precedent[0] + 0.2 * SR, precedent[1] + REMONTEE))
    x, y = zip(*sorted(points))
    piste *= gain(np.interp(np.arange(n), x, y))[:, None].astype(np.float32)
    porte, court = np.ones(n, np.float32), round(0.08 * SR)
    for a, z in silences:
        porte[max(0, a - court):a] *= np.linspace(1, 0, min(court, a))
        porte[a:z] = 0
    fin = 2 * SR
    porte[-fin:] *= np.linspace(1, 0, fin)
    return piste * porte[:, None]


def master(x):
    y = x
    for _ in range(3):
        y = filtrer(y * gain(CIBLE - lufs(y)), "alimiter=limit=%s:level=false:attack=5:release=80" % PLAFOND)
    return y


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    dossier = Path(sys.argv[1])
    film = json.loads((dossier / "film.json").read_text(encoding="utf-8-sig"))
    temps = json.loads((dossier / "timeline.json").read_text(encoding="utf-8"))
    T, voix, n = {t["id"]: t for t in temps["plans"]}, temps["voix"], ech(temps["images"])
    blocs = {b["id"]: (T[b["plans"][0]["id"]]["debut"], T[b["plans"][-1]["id"]]["fin"]) for b in film["blocs"]}
    v = piste_voix(dossier, voix, n)
    parole = np.zeros(n, bool)
    for t in voix.values():
        parole[ech(t["debut"]):ech(t["fin"])] = True
    m = piste_musique(dossier, film["musique"], T, blocs, voix, parole, n)
    e = np.zeros((n, 2), np.float32)
    if film.get("son_coup"):
        coup = lire(dossier / film["son_coup"])
        crete = np.abs(coup).max(axis=1)
        coup = coup[int(np.argmax(crete > 0.2 * crete.max())):]  # l'attaque tombe sur la coupe
        coup *= gain(actif(v[parole]) - 3 - actif(coup))
        for p in (p for b in film["blocs"] for p in b["plans"] if p.get("coup")):
            a = ech(T[p["id"]]["debut"])
            e[a:a + len(coup)] += coup[:n - a]
    mix = master(v + m + e)
    (dossier / "son").mkdir(exist_ok=True)
    sf.write(dossier / "son" / "mix.wav", mix, SR, subtype="PCM_24")

    sous = parole & (np.abs(m).max(axis=1) > 0)
    ecart = lufs(v[sous]) - lufs(m[sous])
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(dossier / "son" / "mix.wav"), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr.split("Summary:")[-1]
    niveau = float(r.split("I:")[1].split("LUFS")[0])
    crete = float(r.split("Peak:")[1].split("dBFS")[0])
    controles = [("niveau %.1f LUFS (vise -14)" % niveau, abs(niveau + 14) <= 0.5), ("crête vraie %.1f dB (sous -1,5)" % crete, crete < -1.5),
                 ("musique %.1f LU sous la voix (vise 15)" % ecart, abs(ecart - ECART) <= 2)]
    for texte, bon in controles:
        print(("ok      " if bon else "ÉCHEC   ") + texte)
    sys.exit(not all(bon for _, bon in controles))


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""Découpe une prise de voix en segments Lxx.wav pour le montage.

python decouper.py <prise.wav> <mots.json> <choix.json> <dossier voix de sortie>

mots.json : sortie de transcrire.py (mots horodatés).
choix.json : {"L01": {"texte": "...", "morceaux": [[instant mini, "premier mot", "dernier mot"], ...]}, ...}
Un morceau peut aussi être [début, fin] en secondes ; "raccord" : silence entre deux morceaux d'une ligne.
Un morceau va du premier mot qui commence par "premier mot" après l'instant donné jusqu'au premier mot
suivant qui commence par "dernier mot". Les coupes tombent au point le plus calme entre deux mots, les
silences de bord partent. Écrit segments/Lxx.wav (48 kHz mono), timings.json et lines.json.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

SR_SORTIE = 48000
RACCORD = 0.16  # silence entre deux morceaux recollés d'une même ligne
PAS = 0.005


def net(mot):
    return re.sub(r"[^a-zàâçéèêëîïôûùüœ0-9]", "", mot.lower())


def enveloppe(x, sr):
    n = int(sr * 0.02)
    return np.array([np.sqrt(np.mean(x[k:k + n] ** 2) + 1e-12) for k in range(0, max(1, len(x) - n), int(sr * PAS))])


def calme(env, a, z):
    """Instant le plus calme entre a et z (secondes)."""
    i = max(0, int(a / PAS))
    j = max(i + 1, int(z / PAS))
    return (i + int(np.argmin(env[i:j]))) * PAS


def bords(x, sr):
    """Retire les silences de tête et de queue, pose de courts fondus."""
    e2 = enveloppe(x, sr)
    forts = np.nonzero(e2 > e2.max() * 10 ** (-34 / 20))[0]
    x = x[max(0, int((forts[0] * PAS - 0.03) * sr)):int((forts[-1] * PAS + 0.02 + 0.12) * sr)].copy()
    e, s = int(0.008 * sr), int(0.03 * sr)
    x[:e] *= np.linspace(0, 1, e)
    x[-s:] *= np.linspace(1, 0, s)
    return x


def main():
    prise, mots_json, choix_json, sortie = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
    son, sr = sf.read(prise, dtype="float32")
    if son.ndim > 1:
        son = son.mean(axis=1)
    mots = [m for s in json.loads(Path(mots_json).read_text(encoding="utf-8")) for m in s["mots"]]
    choix = json.loads(Path(choix_json).read_text(encoding="utf-8"))
    env = enveloppe(son, sr)
    (sortie / "segments").mkdir(parents=True, exist_ok=True)
    temps, curseur = [], 0.0
    for ident, ligne in choix.items():
        parties, lus = [], []
        for morceau in ligne["morceaux"]:
            if len(morceau) == 2:  # bornes données à la main : [début, fin] en secondes
                parties.append(bords(son[int(morceau[0] * sr):int(morceau[1] * sr)].copy(), sr))
                lus.append("%.2f-%.2f [bornes]" % tuple(morceau))
                continue
            instant, premier, dernier = morceau
            i = next((k for k, m in enumerate(mots) if m[0] >= instant and net(m[2]).startswith(premier)), None)
            j = next((k for k in range(i, len(mots)) if net(mots[k][2]).startswith(dernier)), None) if i is not None else None
            if j is None:
                sys.exit("%s : « %s ... %s » introuvable après %s s, vérifier l'instant et l'orthographe dans %s"
                         % (ident, premier, dernier, instant, mots_json))
            avant = mots[i - 1][1] if i else 0.0
            apres = mots[j + 1][0] if j + 1 < len(mots) else len(son) / sr
            debut, fin = mots[i][0], mots[j][1]
            # Whisper place mal les mots voisins d'une longue pause : on prend large, le silence part ensuite
            a = calme(env, max(avant - 0.04, debut - 0.25), debut + 0.04) if debut - avant > 0.02 else calme(env, debut - 0.08, debut + 0.08)
            z = calme(env, fin + 0.03, min(apres + 0.03, fin + 0.45)) if apres - fin > 0.05 else calme(env, fin - 0.06, fin + 0.10)
            parties.append(bords(son[int(a * sr):int(z * sr)].copy(), sr))
            lus.append("%.2f-%.2f [%s]" % (a, z, " ".join(m[2] for m in mots[i:j + 1])))
        silence = np.zeros(int(ligne.get("raccord", RACCORD) * sr), np.float32)
        x = parties[0]
        for p in parties[1:]:
            x = np.concatenate([x, silence, p])
        if sr != SR_SORTIE:
            x = resample_poly(x, SR_SORTIE, sr).astype(np.float32)
        sf.write(str(sortie / "segments" / (ident + ".wav")), x, SR_SORTIE, subtype="PCM_24")
        duree = len(x) / SR_SORTIE
        temps.append({"id": ident, "text": ligne["texte"], "start": round(curseur, 3), "end": round(curseur + duree, 3),
                      "dur": round(duree, 3), "file": ident + ".wav"})
        curseur += duree
        print("%s %.2f s  %s" % (ident, duree, " + ".join(lus)))
    (sortie / "timings.json").write_text(json.dumps(temps, ensure_ascii=False, indent=1), encoding="utf-8")
    (sortie / "lines.json").write_text(json.dumps([{"id": t["id"], "text": t["text"]} for t in temps], ensure_ascii=False, indent=1), encoding="utf-8")
    print("total voix : %.1f s, %d lignes" % (curseur, len(temps)))


if __name__ == "__main__":
    main()

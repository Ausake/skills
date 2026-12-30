# -*- coding: utf-8 -*-
"""Cadre et étalonne un clip par plan : clips/ -> film/assets/video/Pxx.mp4.

python etalonner.py <dossier du film> [P03 P07]

Réglages par plan dans film.json : clip, depart (s), zoom, x et y (position du cadre, 0 à 1),
ambiance "nuit" (bleu acier, désaturé) ou "aube" (la couleur revient), lumiere (luminance moyenne visée),
contraste, couleur (saturation de l'aube, 0 à 1).
Refuse tout clip que licences.py n'a pas marqué "libre".
"""
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

FPS, L, H = 24, 1920, 1080
MARGE = 12  # images en plus à la fin, pour les fondus
LUMA = np.array([0.2126, 0.7152, 0.0722])
ACIER = np.array([-1.0, 0.148, 1.5])  # bleu acier, presque sans effet sur la luminance


def executer(args, **k):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y"] + args, capture_output=True, **k)
    if r.returncode:
        raise RuntimeError(r.stderr.decode("utf-8", "replace")[-1500:])
    return r.stdout


def sonde(fichier):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=r_frame_rate,color_range", "-of", "json", str(fichier)], capture_output=True, check=True)
    flux = json.loads(r.stdout)["streams"][0]
    a, b = flux["r_frame_rate"].split("/")
    return float(a) / float(b), "pc" if flux.get("color_range") == "pc" else "tv"


def cadre(p, source):
    ips, plage = sonde(source)
    # 24 et 25 i/s lus à 24 ; 50 et 60 i/s deviennent un ralenti ; 30 i/s garde sa vitesse
    temps = "fps=24" if 26 < ips < 47 else "setpts=N/24/TB"
    zoom = p.get("zoom", 1.0)
    return ("%s,scale=%d:%d:force_original_aspect_ratio=increase:flags=lanczos:in_color_matrix=bt709:in_range=%s:out_range=pc,"
            "format=gbrp10le,crop=%d:%d:(iw-ow)*%s:(ih-oh)*%s"
            % (temps, round(L * zoom / 2) * 2, round(H * zoom / 2) * 2, plage, L, H, p.get("x", 0.5), p.get("y", 0.5)))


def courbe(x, a=0.0, b=1.0):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ton(x, contraste, exposition, s, blanc):
    """Exposition douce dans les hautes lumières, contraste en S, noirs relevés de 3 %."""
    t = np.power(1 - np.exp(-np.power(np.clip(x, 0, 1), 2.2 * contraste) * exposition), 1 / 2.2)
    return 0.03 + blanc * ((1 - s) * t + s * courbe(t))


def etalonner(rvb, p, exposition):
    y = rvb @ LUMA
    if p.get("ambiance") == "aube":
        x = y[..., None] + p.get("couleur", 0.5) * (rvb - y[..., None])
        sortie = ton(x, p.get("contraste", 1.25), exposition, 0.35, 0.97)
        chaud = courbe(sortie @ LUMA, 0.40, 0.75)[..., None]
        return np.clip(sortie * (1 + chaud * np.array([0.05, 0.0, -0.05])), 0, 1)
    t = ton(y, p.get("contraste", 1.2), exposition, 0.45, 0.92)
    chroma = (rvb - y[..., None]) * (t / np.maximum(y, 0.04))[..., None]
    angle = np.degrees(np.arctan2((rvb[..., 0] - y) / 1.5748, (rvb[..., 2] - y) / 1.8556))
    # seules les teintes froides gardent leur couleur
    garde = np.interp(angle, [-180, -140, -100, -60, 0, 15, 40, 180], [0.10, 0.12, 0.45, 1, 1, 0.4, 0.10, 0.10])
    teinte = 0.46 * t * (1 - 0.85 * t)
    return np.clip(t[..., None] + 0.45 * garde[..., None] * chroma + teinte[..., None] * ACIER, 0, 1)


def vignette(p):
    x, y = np.meshgrid((np.arange(L) + 0.5) / L, (np.arange(H) + 0.5) / H)
    return 1 - (0.10 if p.get("ambiance") == "aube" else 0.22) * ((x - 0.5) ** 2 + (y - 0.5) ** 2) / 0.5


def exposer(images, p, m):
    """Cherche l'exposition qui donne la luminance moyenne visée."""
    cible, petit, bas, haut = lumiere(p), m[4::8, 4::8], -9.0, 9.0
    for _ in range(26):
        milieu = (bas + haut) / 2
        y = 16 + 219 * float(((etalonner(images, p, 2.0 ** milieu) @ LUMA) * petit).mean())
        bas, haut = (milieu, haut) if y < cible else (bas, milieu)
    return 2.0 ** milieu


def lumiere(p):
    return p.get("lumiere", 90 if p.get("ambiance") == "aube" else 46)


def ecrire_lut(chemin, p, exposition, n=65):
    g = np.linspace(0, 1, n)
    b, v, r = np.meshgrid(g, g, g, indexing="ij")
    with open(chemin, "w", newline="\n") as f:
        f.write("LUT_3D_SIZE %d\n" % n)
        np.savetxt(f, etalonner(np.stack([r, v, b], axis=-1).reshape(-1, 3), p, exposition), fmt="%.6f")


def mesurer(fichier):
    texte = executer(["-i", str(fichier), "-vf", "signalstats,metadata=print:file=-", "-f", "null", "-"]).decode()
    return {c: round(float(np.mean([float(v) for v in re.findall(r"signalstats\.%s=([\d.]+)" % c, texte)])), 1)
            for c in ("YAVG", "SATAVG")}


def conformer(p, images_plan, source, sortie, tmp):
    n, m, base = images_plan + MARGE, vignette(p), cadre(p, source)
    entree = ["-ss", str(p.get("depart", 0)), "-i", str(source)]
    brut = executer(entree + ["-vf", base + ",select='not(mod(n,%d))',scale=%d:%d:flags=area,format=rgb24" % (max(1, n // 5), L // 8, H // 8),
                              "-frames:v", "5", "-fps_mode", "passthrough", "-f", "rawvideo", "-"])
    images = np.frombuffer(brut, np.uint8).reshape(-1, H // 8, L // 8, 3) / 255
    if not len(images):
        raise RuntimeError("aucune image après %s s" % p.get("depart", 0))
    Image.fromarray(np.round(m * 65535).astype(np.uint16)).save(tmp / (p["id"] + ".png"))
    ecrire_lut(tmp / (p["id"] + ".cube"), p, exposer(images, p, m))
    # noms relatifs, lancé depuis le dossier temporaire : un deux-points de lecteur Windows casse le filtre
    executer(entree + ["-i", p["id"] + ".png", "-filter_complex",
                       "[0:v]%s,lut3d=file=%s.cube:interp=tetrahedral[a];[1:v]format=gbrp10le,loop=-1:size=1[m];"
                       "[a][m]blend=all_mode=multiply:shortest=1,scale=out_color_matrix=bt709:in_range=pc:out_range=tv,"
                       "format=yuv420p,setsar=1[v]" % (base, p["id"]),
                       "-map", "[v]", "-frames:v", str(n), "-r", "24", "-an", "-c:v", "libx264", "-crf", "18", "-g", "12",
                       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                       "-movflags", "+faststart", str(sortie)], cwd=tmp)
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_frames", "-of", "csv=p=0", str(sortie)], capture_output=True, check=True)
    lues = int(r.stdout.split()[0].strip(b","))
    if lues < images_plan:
        sortie.unlink()
        raise RuntimeError("clip trop court : %d images pour un plan de %d. Avancer depart ou changer de clip" % (lues, images_plan))
    return mesurer(sortie)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    dossier = Path(sys.argv[1]).resolve()
    film = json.loads((dossier / "film.json").read_text(encoding="utf-8-sig"))
    durees = {t["id"]: t["fin"] - t["debut"] for t in json.loads((dossier / "timeline.json").read_text())["plans"]}
    libres = {c["fichier"] for c in json.loads((dossier / "clips.json").read_text(encoding="utf-8-sig")) if c.get("controle") == "libre"}
    plans = [p for b in film["blocs"] for p in b["plans"] if p.get("clip") and (not sys.argv[2:] or p["id"] in sys.argv[2:])]
    refuses = sorted({p["clip"] for p in plans} - libres)
    if refuses:
        sys.exit("Clips non prouvés libres de droits, lancer licences.py ou les remplacer : " + ", ".join(refuses))
    sortie = dossier / "film" / "assets" / "video"
    sortie.mkdir(parents=True, exist_ok=True)

    def un(p):
        try:
            return conformer(p, durees[p["id"]], dossier / "clips" / p["clip"], sortie / (p["id"] + ".mp4"), Path(d))
        except (RuntimeError, OSError, subprocess.CalledProcessError) as e:
            return str(e)

    rates = 0
    with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(4) as e:
        for p, r in zip(plans, e.map(un, plans)):
            bon = isinstance(r, dict) and abs(r["YAVG"] - lumiere(p)) <= 8
            rates += not bon
            print(p["id"], r, "" if bon else "<<< À REPRENDRE", flush=True)
    sys.exit(rates > 0)


if __name__ == "__main__":
    main()

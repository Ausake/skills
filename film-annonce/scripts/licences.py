# -*- coding: utf-8 -*-
"""Contrôle que chaque clip est libre de droits, usage commercial compris. À lancer avant tout étalonnage.

python licences.py <dossier du film>

Lit clips.json : [{"fichier": "P01_a.mp4", "page": "https://...", "auteur": "...", "licence": "...",
                   "preuve": "phrase lue sur la page du clip", "lu_le": "2027-01-05", "ia": false}, ...]
Une image tournée par la personne : {"fichier": "P02_a.mp4", "source": "perso"}.
Écrit le champ "controle" de chaque clip ("libre" ou la raison du refus) et CREDITS.md (images, plus le champ "credits" de film.json pour la musique et les sons).
Code de sortie 1 dès qu'un clip n'est pas prouvé libre.
"""
import datetime
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

# Ces sites refusent la lecture automatique ou n'affichent pas la licence clip par clip : la page se lit
# dans le navigateur, et la phrase qui donne la licence se recopie dans "preuve".
A_LIRE = {"pexels.com": "pexels license", "pixabay.com": "pixabay content license", "coverr.co": "coverr license"}
INTERDITS = re.compile(r"personal use|usage personnel|restricted|editorial|non.?commercial|\bnc\b|\bnd\b|premium", re.I)


def lire_mixkit(page):
    demande = urllib.request.Request(page, headers={"User-Agent": "Mozilla/5.0"})
    texte = urllib.request.urlopen(demande, timeout=20).read().decode("utf-8", "replace")
    if re.search(r"Restricted License|Personal Use only", texte, re.I):
        return "refusé : licence Mixkit restreinte, usage personnel seulement"
    if "Mixkit Stock Video Free License" in texte:
        return "libre"
    return "refusé : aucune licence libre lue sur la page"


def controler(clip):
    if clip.get("source") == "perso":
        return "libre"
    adresse = urlparse(clip.get("page") or "")
    site = (adresse.hostname or "").removeprefix("www.")
    if adresse.scheme != "https" or adresse.path in ("", "/"):
        return "refusé : il faut l'adresse https de la page du clip"
    if site == "mixkit.co":
        try:
            return lire_mixkit(clip["page"])
        except OSError as e:
            return "non vérifié : page illisible (%s)" % e
    licence, preuve = clip.get("licence") or "", clip.get("preuve") or ""
    if INTERDITS.search(licence) or INTERDITS.search(preuve):
        return "refusé : la licence limite l'usage"
    if site in A_LIRE:
        attendu = A_LIRE[site]
    elif re.search(r"\bcc0\b|public domain|domaine public", licence, re.I):
        attendu = None
    else:
        return "refusé : site hors liste et licence autre que CC0"
    if attendu and attendu not in licence.lower():
        return "refusé : licence attendue pour ce site, %s" % attendu
    if len(preuve) < 12 or not clip.get("lu_le"):
        return "non vérifié : lire la page du clip, puis remplir preuve et lu_le"
    if site == "pixabay.com" and "ia" not in clip:
        return "non vérifié : dire si la page signale une image générée par IA (champ ia)"
    return "libre"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    dossier = Path(sys.argv[1])
    fichier = dossier / "clips.json"
    clips = json.loads(fichier.read_text(encoding="utf-8-sig"))
    with ThreadPoolExecutor(4) as e:
        for clip, etat in zip(clips, e.map(controler, clips)):
            clip["controle"], clip["controle_le"] = etat, datetime.date.today().isoformat()
            print("%-14s %s" % (clip["fichier"], etat))
    fichier.write_text(json.dumps(clips, ensure_ascii=False, indent=1), encoding="utf-8")
    libres = [c for c in clips if c["controle"] == "libre"]
    lignes = ["# Images du film", ""] + ["- %s : %s" % (c["fichier"], " / ".join(
        x for x in (c.get("auteur"), c.get("page") or "image personnelle", "générée par IA" if c.get("ia") else "") if x)) for c in libres]
    film = dossier / "film.json"
    sons = json.loads(film.read_text(encoding="utf-8-sig")).get("credits", []) if film.exists() else []
    lignes += ["", "# Musique et sons", ""] + ["- " + s for s in sons]
    (dossier / "CREDITS.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print("%d clips libres sur %d" % (len(libres), len(clips)))
    sys.exit(len(libres) != len(clips))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Rend des visuels HTML en PNG avec Chrome ou Edge sans interface.

python rendre.py <fichier.html ou dossier src> <dossier png> [--taille 1080x1920] [--planche planche.png]
python rendre.py <dossier d'images PNG ou JPG> --planche planche.png

Un fichier existant n'est remplacé que par un rendu réussi.
"""
import argparse
import base64
import html
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import url2pathname

NAVIGATEURS = (
    r"%PROGRAMFILES%\Google\Chrome\Application\chrome.exe",
    r"%PROGRAMFILES(X86)%\Google\Chrome\Application\chrome.exe",
    r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
    r"%PROGRAMFILES(X86)%\Microsoft\Edge\Application\msedge.exe",
    r"%PROGRAMFILES%\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "microsoft-edge",
)
A_SIGNALER = {"\u2013": "demi-cadratin (U+2013)", "\u2014": "tiret cadratin (U+2014)", "\u20ac": "symbole euro"}
# url(...) et @import "..." d'une feuille de style.
APPEL_CSS = re.compile(r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^)'"\s]+))|@import\s+(?:"([^"]*)"|'([^']*)')""")


class Lecteur(HTMLParser):
    """Relève les src, les feuilles de style liées et le CSS d'une page."""

    def __init__(self):
        super().__init__()
        self.references, self.css, self.dans_style = [], [], False

    def handle_starttag(self, balise, attributs):
        valeurs = {nom: valeur for nom, valeur in attributs if valeur}
        if "src" in valeurs:
            self.references.append(valeurs["src"])
        if balise == "link" and "stylesheet" in valeurs.get("rel", "").lower().split() and "href" in valeurs:
            self.references.append(valeurs["href"])
        if "style" in valeurs:
            self.css.append(valeurs["style"])
        self.dans_style = balise == "style"

    def handle_endtag(self, balise):
        self.dans_style = False

    def handle_data(self, donnees):
        if self.dans_style:
            self.css.append(donnees)


def appels_css(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [next(filter(None, appel.groups()), "") for appel in APPEL_CSS.finditer(css)]


def chemin_local(reference, base):
    """Chemin du fichier visé, ou None si la référence n'est pas un fichier local."""
    reference = reference.strip()
    url = urlsplit(reference)
    if url.scheme == "file":
        return Path(url2pathname((f"//{url.netloc}" if url.netloc else "") + url.path))
    if len(url.scheme) == 1:  # lettre de lecteur Windows
        return Path(unquote(reference))
    if url.scheme or url.netloc or not url.path:  # web, data, ancre
        return None
    return base / unquote(url.path)


def fichiers_appeles(page):
    """Fichiers locaux appelés par la page et par ses feuilles de style : {chemin: référence écrite}."""
    lecteur = Lecteur()
    lecteur.feed(page.read_text(encoding="utf-8", errors="replace"))
    lecteur.close()
    a_voir = [(reference, page.parent) for reference in lecteur.references + appels_css("\n".join(lecteur.css))]
    appeles = {}
    while a_voir:
        reference, base = a_voir.pop()
        chemin = chemin_local(reference, base)
        if chemin is None or chemin.resolve() in appeles:
            continue
        chemin = chemin.resolve()
        appeles[chemin] = reference
        if chemin.suffix.lower() == ".css" and chemin.is_file():
            contenu = chemin.read_text(encoding="utf-8", errors="replace")
            a_voir += [(suivante, chemin.parent) for suivante in appels_css(contenu)]
    return appeles


def trouver_navigateur():
    choix = os.environ.get("CHROME_PATH")
    for candidat in [choix] if choix else NAVIGATEURS:
        trouve = shutil.which(os.path.expandvars(candidat))
        if trouve:
            return trouve
    if choix:
        sys.exit(f"ERREUR : CHROME_PATH ne désigne pas un programme : {choix}")
    sys.exit("ERREUR : Chrome ou Edge introuvable. Donner son chemin dans la variable CHROME_PATH.")


def dimensions(image):
    """Largeur et hauteur d'un PNG ou d'un JPEG."""
    donnees = image.read_bytes()
    if donnees[:8] == b"\x89PNG\r\n\x1a\n" and len(donnees) >= 24:
        return struct.unpack(">II", donnees[16:24])
    if donnees[:2] == b"\xff\xd8":
        i = 2
        while i + 9 <= len(donnees) and donnees[i] == 0xFF:
            marqueur = donnees[i + 1]
            if marqueur == 0xFF:  # octet de remplissage
                i += 1
                continue
            if 0xC0 <= marqueur <= 0xCF and marqueur not in (0xC4, 0xC8, 0xCC):
                haut, large = struct.unpack(">HH", donnees[i + 5 : i + 9])
                return large, haut
            i += 2 + struct.unpack(">H", donnees[i + 2 : i + 4])[0]
    raise RuntimeError(f"{image.name} n'est ni un PNG ni un JPEG lisible")


def supprimer(dossier):
    # Le navigateur peut garder un fichier verrouillé un instant après sa fermeture.
    for _ in range(10):
        shutil.rmtree(dossier, ignore_errors=True)
        if not dossier.exists():
            return
        time.sleep(0.5)
    print(f"ATTENTION : dossier temporaire non supprimé : {dossier}", file=sys.stderr)


def capturer(navigateur, page, png, largeur, hauteur):
    """Écrit la capture de `page` dans `png`. En cas d'échec, `png` n'est pas touché."""
    temp = Path(tempfile.mkdtemp(prefix="rendre-"))
    try:
        image = temp / "capture.png"
        resultat = subprocess.run(
            [
                navigateur,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-extensions",
                f"--user-data-dir={temp / 'profil'}",
                "--force-device-scale-factor=1",
                f"--window-size={largeur},{hauteur}",
                "--virtual-time-budget=8000",
                f"--screenshot={image}",
                page.as_uri(),
            ],
            capture_output=True,
            timeout=90,
        )
        if resultat.returncode != 0 or not image.is_file():
            raise RuntimeError(f"le navigateur n'a pas produit d'image (code {resultat.returncode})")
        obtenu = dimensions(image)
        if obtenu != (largeur, hauteur):
            raise RuntimeError(f"PNG de {obtenu[0]}x{obtenu[1]} au lieu de {largeur}x{hauteur}")
        png.parent.mkdir(parents=True, exist_ok=True)
        provisoire = png.with_name(f"{png.name}.{os.getpid()}.tmp")
        try:
            shutil.copyfile(image, provisoire)
            os.replace(provisoire, png)
        finally:
            provisoire.unlink(missing_ok=True)
    finally:
        supprimer(temp)


def faire_planche(navigateur, images, sortie):
    """Assemble les images en vignettes de la taille d'un téléphone, 5 par rangée."""
    vignette, marge, interligne = 360, 24, 24
    colonnes = min(5, len(images))
    cases, hauteurs = [], []
    for image in images:
        large, haut = dimensions(image)
        haut_vignette = round(vignette * haut / large)
        legende = interligne * math.ceil(len(image.stem) / 30)  # nom entier, sur plusieurs lignes
        nature = "png" if image.suffix.lower() == ".png" else "jpeg"
        donnees = base64.b64encode(image.read_bytes()).decode()
        cases.append(
            f'<figure><img width="{vignette}" height="{haut_vignette}" src="data:image/{nature};base64,{donnees}">'
            f'<figcaption style="height:{legende}px">{html.escape(image.stem)}</figcaption></figure>'
        )
        hauteurs.append(haut_vignette + legende)
    lignes = [max(hauteurs[i : i + colonnes]) for i in range(0, len(images), colonnes)]
    largeur = max(500, colonnes * (vignette + marge) + marge)
    hauteur = sum(lignes) + marge * (len(lignes) + 1)
    page = (
        '<!doctype html><meta charset="utf-8"><style>'
        "*{margin:0;padding:0}body{background:#444;overflow:hidden}"
        f"main{{display:grid;grid-template-columns:repeat({colonnes},{vignette}px);gap:{marge}px;padding:{marge}px;align-items:start}}"
        f"img{{display:block;object-fit:contain}}figcaption{{font:18px/{interligne}px Consolas,monospace;color:#fff;word-break:break-all}}"
        f"</style><main>{''.join(cases)}</main>"
    )
    with tempfile.TemporaryDirectory(prefix="planche-") as temp:
        source = Path(temp) / "planche.html"
        source.write_text(page, encoding="utf-8")
        capturer(navigateur, source.resolve(), sortie, largeur, hauteur)


def refuser(message):
    sys.exit(f"REFUS : {message}. Rien n'a été modifié.")


def main():
    analyse = argparse.ArgumentParser(description="Rend des visuels HTML en PNG.")
    analyse.add_argument("source", type=Path, help="fichier .html, dossier de .html, ou dossier d'images")
    analyse.add_argument("sortie", type=Path, nargs="?", help="dossier des PNG rendus")
    analyse.add_argument("--taille", default="1080x1350", help="largeur x hauteur (défaut 1080x1350)")
    analyse.add_argument("--planche", type=Path, help="PNG de relecture avec les visuels de ce passage")
    args = analyse.parse_args()
    try:
        largeur, hauteur = (int(n) for n in args.taille.lower().split("x"))
    except ValueError:
        analyse.error(f"taille attendue sous la forme 1080x1350, reçu : {args.taille}")

    source = args.source.resolve()
    if source.is_dir():
        dossier_source, pages = source, sorted(source.glob("*.html"))
    elif source.is_file() and source.suffix.lower() in (".html", ".htm"):
        dossier_source, pages = source.parent, [source]
    else:
        sys.exit(f"ERREUR : ni un fichier .html ni un dossier : {args.source}")
    images = []
    if not pages:
        if args.planche:
            images = sorted(p for p in source.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
        if not images:
            sys.exit(f"ERREUR : aucun fichier .html dans {args.source}")
    elif args.sortie is None:
        analyse.error("dossier des PNG attendu après la source")

    cibles = {}
    if pages:
        dossier = args.sortie.resolve()
        if dossier == dossier_source:
            refuser("le dossier des PNG est le dossier des HTML")
        cibles = {page: dossier / f"{page.stem}.png" for page in pages}
    planche = args.planche.resolve() if args.planche else None
    if planche:
        if planche.suffix.lower() != ".png":
            refuser("--planche attend un fichier .png")
        if planche in cibles.values():
            refuser("--planche désigne un des visuels du rendu")
        if dossier_source in planche.parents:
            refuser("--planche est dans le dossier des sources")
    appeles = {page: fichiers_appeles(page) for page in {*pages, *dossier_source.glob("*.html")}}
    for cible in [*cibles.values(), planche]:
        if any(cible in fichiers for fichiers in appeles.values()):
            refuser(f"{cible} est un fichier utilisé par un HTML")

    navigateur = trouver_navigateur()
    echecs = 0
    for page, png in cibles.items():
        texte = html.unescape(page.read_text(encoding="utf-8", errors="replace"))
        for signe, nom in A_SIGNALER.items():
            if signe in texte:
                print(f"ATTENTION : {page.name} contient un {nom}", file=sys.stderr)
        try:
            absents = sorted(ecrit for chemin, ecrit in appeles[page].items() if not chemin.is_file())
            if absents:
                raise RuntimeError(f"fichier local introuvable : {', '.join(absents)}")
            capturer(navigateur, page, png, largeur, hauteur)
            print(f"OK    {png} ({largeur}x{hauteur})")
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as erreur:
            garde = " (ancien PNG gardé, non mis à jour)" if png.exists() else ""
            print(f"ECHEC {page} : {erreur}{garde}", file=sys.stderr)
            echecs += 1

    if planche and echecs:
        print("ECHEC planche : non faite tant qu'un visuel est en échec", file=sys.stderr)
    elif planche:
        try:
            faire_planche(navigateur, list(cibles.values()) or images, planche)
            print(f"OK    {planche} (planche)")
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as erreur:
            print(f"ECHEC planche : {erreur}", file=sys.stderr)
            echecs += 1
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())

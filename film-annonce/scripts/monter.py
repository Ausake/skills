# -*- coding: utf-8 -*-
"""Fabrique le montage muet : film.json + timeline.json + clips étalonnés -> film/index.html (HyperFrames).

python monter.py <dossier du film>

Par plan, dans film.json :
  titre       texte à l'écran ; tout en capitales = géant, sinon phrase
  mots        pour chaque mot du titre, le rang du mot dit dans voix/mots/Lxx.json, ou un temps en secondes
              depuis le début de la phrase ; sans ce champ le titre arrive avec le plan
  sous_titre  petite ligne sous le titre
  accent      true : le titre prend la couleur d'accent (film.json, "accent")
  decalage    titre descendu de N pixels, remonté si N est négatif, pour dégager un visage
  coup        true : noir de six images avant, éclair, secousse, titre qui se pose
Un plan sans clip est un carton noir. Entre deux plans d'aube de plus de 1,5 s : fondu.
"""
import html
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

FPS, NOIR, DEMI_FONDU = 24, 6, 5
SECOUSSE = [(0, 11), (-8, -6), (4, 3), (-2, -1), (0, 0)]  # pixels, une position par image

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1920px;height:1080px;overflow:hidden;background:#000}
#root{position:relative;width:1920px;height:1080px;overflow:hidden;background:#000;color:#f4f1ea;font-family:Inter}
.plein{position:absolute;left:0;top:0;width:1920px;height:1080px}
video.plein{object-fit:cover}
.carton{background:#0a0a0b}
.ombre{position:absolute;left:60px;top:90px;width:1800px;height:900px;background:url(assets/ombre.svg)}
.centre{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.titre{font-family:Oswald;font-weight:700;line-height:1.15;letter-spacing:.01em;white-space:nowrap}
.titre.phrase{font-weight:500;line-height:1.25;white-space:normal;max-width:1500px;text-wrap:balance}
.mot{display:inline-block;vertical-align:top;overflow:hidden;padding:.1em 1em;margin:-.1em -1em}
.d,.l{display:inline-block}
.sous-titre{margin-top:14px;font:400 40px/1.3 'JetBrains Mono';color:rgba(255,255,255,.7)}
.legende{position:absolute;left:0;width:1920px;bottom:86px;text-align:center;font-weight:600;font-size:38px;line-height:1.3;color:rgba(255,255,255,.95);text-shadow:0 2px 14px rgba(0,0,0,.75);z-index:3}
.grain{position:absolute;left:0;top:0;width:2432px;height:1592px;background:url(assets/grain.png);opacity:.06}
.eclair{position:absolute;inset:0;background:#fff;opacity:0}
"""
OMBRE = ('<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="900"><radialGradient id="o">'
         '<stop offset="0" stop-opacity=".35"/><stop offset=".3" stop-opacity=".17"/><stop offset=".6" stop-opacity="0"/>'
         '</radialGradient><rect width="1800" height="900" fill="url(#o)"/></svg>')
PAGE = """<!doctype html>
<html lang="%(langue)s">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1920, height=1080" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>%(css)s</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="%(duree)s" data-width="1920" data-height="1080">
<div class="plein" id="cadre">
%(corps)s
</div>
%(dessus)s
</div>
<script>
const tl = gsap.timeline({ paused: true });
const ecart = (k) => (i, el, tous) => (i - (tous.length - 1) / 2) * k;
const alea = (graine) => (p) => { const s = Math.sin(Math.round(p * %(images)d) * graine) * 43758.5453; return Math.floor((s - Math.floor(s)) * 512) / 512; };
%(js)s
tl.set({}, {}, %(duree)s);
window.__timelines = window.__timelines || {};
window.__timelines["main"] = tl;
</script>
</body>
</html>
"""


def sec(images):
    return int(images / FPS * 1e6) / 1e6


def clip(ident, classe, a, z, piste, contenu="", style=""):
    return ('<div id="%s" class="clip %s" data-start="%s" data-duration="%s" data-track-index="%d" style="%s">%s</div>'
            % (ident, classe, sec(a), round(sec(z) - sec(a), 6), piste, style, contenu))


def anime(cible, de, vers, images, depart, courbe, plus=""):
    return 'tl.fromTo("%s",{%s},{%s,duration:%.6f,ease:"%s"%s},%s);' % (cible, de, vers, images / FPS, courbe, plus, sec(depart))


def taille(titre):
    if titre != titre.upper():
        return 80
    return max(90, min(300, int(1400 / (0.53 * len(titre)))))  # Oswald gras : environ 0,53 em par capitale


def couper(texte):
    """Deux lignes au plus, coupées à la ponctuation ou à l'espace le plus proche du milieu."""
    if len(texte) <= 52:
        return [texte]
    milieu = len(texte) / 2
    points = [i + 1 for i in range(15, len(texte) - 15) if texte[i] in ",.;:" and texte[i + 1] == " "]
    i = min(points or [i for i, c in enumerate(texte) if c == " "], key=lambda i: abs(i - milieu))
    return [texte[:i].strip(), texte[i:].strip()]


def entrees(p, b, t, dossier, voix):
    """Image d'arrivée de chaque mot du titre, jamais avant la coupe."""
    mots, premiere = p["titre"].split(" "), t["debut"] + (0 if p.get("coup") else 1)
    if not p.get("mots"):
        return [premiere] * len(mots)
    if len(p["mots"]) != len(mots):
        sys.exit("%s : %d mots dans le titre, %d reperes dans \"mots\"" % (p["id"], len(mots), len(p["mots"])))
    dits = [m for s in json.loads((dossier / "voix" / "mots" / (b["ligne"] + ".json")).read_text(encoding="utf-8")) for m in s["mots"]]
    return [max(premiere, voix[b["ligne"]]["debut"] + round((dits[r][0] if isinstance(r, int) else r) * FPS)) for r in p["mots"]]


def ecrire_grain(chemin, n=512):
    """Tuile de bruit raccordable, toujours la même."""
    bruit = np.random.default_rng(1).normal(size=(n, n))
    bruit = sum(np.roll(bruit, d, (0, 1)) * f for d, f in (((0, 0), 1), ((0, 1), 0.5), ((1, 0), 0.5), ((1, 1), 0.25)))
    gris = np.where(bruit > 0, 255, 0).astype(np.uint8)
    alpha = np.clip(np.abs(bruit / bruit.std()) * 110, 0, 255).astype(np.uint8)
    Image.fromarray(np.dstack([gris, gris, gris, alpha])).save(chemin)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    dossier = Path(sys.argv[1])
    film = json.loads((dossier / "film.json").read_text(encoding="utf-8-sig"))
    temps = json.loads((dossier / "timeline.json").read_text(encoding="utf-8"))
    T, voix, total = {t["id"]: t for t in temps["plans"]}, temps["voix"], temps["images"]
    plans = [(p, b) for b in film["blocs"] for p in b["plans"]]
    assets = dossier / "film" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    corps, dessus, js, fins = [], [], [], {}

    def dure(p):
        return T[p["id"]]["fin"] - T[p["id"]]["debut"]

    def fondu(a, z):
        return (a and z and not z.get("coup") and all(q.get("clip") and q.get("ambiance") == "aube" and dure(q) > 1.5 * FPS for q in (a, z)))

    for k, (p, b) in enumerate(plans):
        i, t = p["id"], T[p["id"]]
        precedent = plans[k - 1][0] if k else None
        suivant = plans[k + 1][0] if k + 1 < len(plans) else None
        debut = t["debut"]
        fins[i] = fin = t["fin"] - (NOIR if suivant and suivant.get("coup") else 0)
        if p.get("clip"):
            if not (assets / "video" / (i + ".mp4")).exists():
                sys.exit("%s : lancer etalonner.py d'abord" % i)
            entre, sort = fondu(precedent, p), fondu(p, suivant)
            a, z = debut - (DEMI_FONDU if entre else 0), fin + (DEMI_FONDU if sort else 0)
            corps.append('<div class="plein" id="z-%s"><video id="v-%s" class="clip plein" src="assets/video/%s.mp4" muted playsinline '
                         'data-start="%s" data-duration="%s" data-track-index="%d"></video></div>'
                         % (i, i, i, sec(a), round(sec(z) - sec(a), 6), 1 + k % 2))
            depart, vite = a, 0.012 if p.get("ambiance") == "aube" else 0.025
            if p.get("coup"):
                js.append(anime("#z-" + i, "scale:1.06", "scale:1", 6, debut, "power3.out", ",immediateRender:false"))
                depart += 6
            js.append(anime("#z-" + i, "scale:1", "scale:%.4f" % min(1.10, 1 + vite * (z - a) / FPS), z - depart, depart, "none",
                            ",immediateRender:false"))
            if entre:
                js.append(anime("#z-" + i, "opacity:0", "opacity:1", 2 * DEMI_FONDU, a, "sine.inOut"))
        else:
            corps.append(clip("k-" + i, "plein carton", debut, fin, 1 + k % 2))
        if p.get("titre"):
            em, geant = taille(p["titre"]), p["titre"] == p["titre"].upper()
            mots = " ".join('<span class="mot m%d"><span class="d">%s</span></span>' % (
                n, "".join('<span class="l">%s</span>' % html.escape(c) for c in m)) for n, m in enumerate(p["titre"].split(" ")))
            decalage = p.get("decalage", 0)
            contenu = '%s<div class="centre" style="top:%dpx;bottom:%dpx"><div class="titre%s" id="t-%s" style="font-size:%dpx%s">%s</div>%s</div>' % (
                '<div class="ombre" id="o-%s" style="top:%dpx"></div>' % (i, 90 + decalage) if p.get("clip") else "", decalage, -decalage,
                "" if geant else " phrase", i, em, ";color:" + film.get("accent", "#fbbf24") if p.get("accent") else "", mots,
                '<div class="sous-titre">%s</div>' % html.escape(p["sous_titre"]) if p.get("sous_titre") else "")
            corps.append(clip("p-" + i, "plein", debut, fin, 3, '<div class="plein" id="x-%s">%s</div>' % (i, contenu), "z-index:2"))
            arrivees = entrees(p, b, t, dossier, voix)
            if p.get("clip"):
                js.append(anime("#o-" + i, "opacity:0", "opacity:1", 6, arrivees[0], "none"))
            for n, a in enumerate(arrivees):
                if p.get("coup") and a == debut:
                    continue  # sur un coup, le mot est déjà là et l'impact le pose
                js.append(anime("#t-%s .m%d .d" % (i, n), "yPercent:125", "yPercent:0", 9, a, "power4.out"))
                js.append('tl.fromTo("#t-%s .m%d .l",{x:ecart(%.2f)},{x:0,duration:%.6f,ease:"power3.out"},%s);' % (i, n, 0.05 * em, 10 / FPS, sec(a)))
            if p.get("coup"):
                js.append(anime("#t-" + i, "scale:1.08", "scale:1", 6, arrivees[0], "power3.out"))
        if p.get("coup"):
            dessus.append(clip("b-" + i, "plein", debut, debut + 4, 5, '<div class="eclair" id="i-%s"></div>' % i, "z-index:4"))
            js.append(anime("#i-" + i, "opacity:0.3", "opacity:0", 4, debut, "none", ",immediateRender:false"))
            js += ['tl.set("#cadre",{x:%d,y:%d},%s);' % (x, y, sec(debut + n)) for n, (x, y) in enumerate(SECOUSSE)]

    for b in film["blocs"]:
        if not b.get("ligne") or not b.get("texte"):
            continue
        plages = []
        for p in b["plans"]:
            # pas de sous-titre sur un carton, ni quand le titre reprend la phrase
            if not p.get("clip") or (p.get("titre") or "").upper() == b["texte"].upper():
                continue
            a, z = max(voix[b["ligne"]]["debut"], T[p["id"]]["debut"]), min(voix[b["ligne"]]["fin"], fins[p["id"]])
            if plages and plages[-1][1] == a:
                plages[-1][1] = z
            elif z > a:
                plages.append([a, z])
        texte = "".join("<div>%s</div>" % html.escape(x) for x in couper(b["texte"]))
        corps += [clip("s-%s-%d" % (b["ligne"], n), "legende", a, z, 4, texte) for n, (a, z) in enumerate(plages) if z - a >= 0.6 * FPS]

    dessus.append(clip("g", "plein", 0, total, 6, '<div class="grain" id="grain"></div>', "z-index:5"))
    js += ['tl.to("#grain",{%s:-512,duration:%s,ease:alea(%s)},0);' % (axe, sec(total), graine) for axe, graine in (("x", 12.9898), ("y", 78.233))]
    ecrire_grain(assets / "grain.png")
    (assets / "ombre.svg").write_text(OMBRE, encoding="utf-8")
    (dossier / "film" / "index.html").write_text(PAGE % dict(
        langue=film.get("langue", "fr"), css=CSS, duree=sec(total), images=total, corps="\n".join(corps),
        dessus="\n".join(dessus), js="\n".join(js)), encoding="utf-8", newline="\n")
    coups = sum(1 for p, _ in plans if p.get("coup"))
    print("film/index.html : %.2f s, %d plans, %d coups%s" % (total / FPS, len(plans), coups, " <<< quatre au plus" if coups > 4 else ""))


if __name__ == "__main__":
    main()

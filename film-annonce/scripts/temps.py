# -*- coding: utf-8 -*-
"""Calcule la durée de chaque plan à partir de la voix. python temps.py <dossier du film>

Lit film.json et voix/timings.json (écrit par decouper.py), écrit timeline.json, tout en images (24 par seconde).
La durée d'un bloc = "avant" + la phrase + "apres". Un bloc sans phrase a une "duree". Les plans se partagent
le bloc selon leur "part". À relancer après tout changement de voix ou de découpage.
"""
import json
import sys
from pathlib import Path

FPS = 24


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    dossier = Path(sys.argv[1])
    film = json.loads((dossier / "film.json").read_text(encoding="utf-8-sig"))
    timings = dossier / "voix" / "timings.json"
    durees = {t["id"]: t["dur"] for t in json.loads(timings.read_text(encoding="utf-8"))} if timings.exists() else {}
    curseur, plans, voix = 0, [], {}
    for b in film["blocs"]:
        if b.get("ligne"):
            if b["ligne"] not in durees:
                sys.exit("Phrase %s absente de voix/timings.json" % b["ligne"])
            avant, parle = b.get("avant", 0), durees[b["ligne"]]
            debut = curseur + round(avant * FPS)
            voix[b["ligne"]] = {"debut": debut, "fin": debut + round(parle * FPS)}
            n = round((avant + parle + b.get("apres", 0)) * FPS)
        else:
            n = round(b["duree"] * FPS)
        total, cumul, a = sum(p.get("part", 1) for p in b["plans"]), 0, curseur
        for p in b["plans"]:
            cumul += p.get("part", 1)
            z = curseur + round(n * cumul / total)
            plans.append({"id": p["id"], "bloc": b["id"], "debut": a, "fin": z})
            court = "  <<< moins de 0,6 s" if z - a < 0.6 * FPS else ""
            print("%s %s %6.2f s  dure %.2f s%s" % (b["id"], p["id"], a / FPS, (z - a) / FPS, court))
            a = z
        curseur += n
    (dossier / "timeline.json").write_text(json.dumps(
        {"fps": FPS, "images": curseur, "plans": plans, "voix": voix}, indent=1), encoding="utf-8")
    print("film : %.2f s, %d plans" % (curseur / FPS, len(plans)))


if __name__ == "__main__":
    main()

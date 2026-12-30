# -*- coding: utf-8 -*-
"""python transcrire.py <fichier.wav> <sortie.json> : segments et mots horodatés (faster-whisper, CPU)."""
import json
import sys

from faster_whisper import WhisperModel

modele = WhisperModel("small", device="cpu", compute_type="int8")
segments, info = modele.transcribe(sys.argv[1], language="fr", word_timestamps=True, vad_filter=True,
                                   condition_on_previous_text=False)
sortie = []
for s in segments:
    sortie.append({"debut": round(s.start, 2), "fin": round(s.end, 2), "texte": s.text.strip(),
                   "mots": [[round(m.start, 2), round(m.end, 2), m.word.strip()] for m in (s.words or [])]})
    print("%7.2f %7.2f  %s" % (s.start, s.end, s.text.strip()), flush=True)
with open(sys.argv[2], "w", encoding="utf-8") as f:
    json.dump(sortie, f, ensure_ascii=False, indent=1)

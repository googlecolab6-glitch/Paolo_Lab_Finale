"""Ricognizione (2026-12-05): che forma hanno le voci delle sezioni "Nei dintorni" nel dump. Uso: python esplorazione/nei_dintorni.py"""
import re, sys
from collections import Counter
from pathlib import Path
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "rag" / "src"))
sys.stdout.reconfigure(encoding="utf-8")
from rag_fvg.config import NOME_DUMP
from rag_fvg.dump import leggi_pagine
SEZ = re.compile(r"^==+\s*Nei dintorni\s*==+\s*$(.*?)(?=^==[^=]|\Z)", re.M | re.S)
voci = Counter(); esempi = []
for p in leggi_pagine(RADICE / "data" / "raw" / NOME_DUMP):
    if p.redirect_a: continue
    for m in SEZ.finditer(p.testo):
        for riga in m.group(1).splitlines():
            if riga.startswith("*"):
                voci[riga[:1]] += 1
                if len(esempi) < 4000: esempi.append((p.titolo, riga[:140]))
import random; random.seed(1)
for t, r in random.sample(esempi, 60): print(t, "|", r)
for t, r in esempi:
    if "Bovec" in r or "Kobarid" in r or "Caporetto" in r: print("**", t, "|", r)

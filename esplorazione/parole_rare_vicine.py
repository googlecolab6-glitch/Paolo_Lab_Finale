"""Ricognizione (2026-12-05): parole del vocabolario rare nel dump e a una lettera da una parola molto piu' frequente ("grote" vs "grotte",
"museu" vs "museo"). Sono quasi sempre parole straniere o refusi del dump: candidati da togliere da parole_it. Uso: python esplorazione/parole_rare_vicine.py"""
import re, sys, random
from collections import Counter, defaultdict
from pathlib import Path
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "rag" / "src")); sys.stdout.reconfigure(encoding="utf-8")
from rag_fvg.config import NOME_DUMP
from rag_fvg.corpus import normalizza
from rag_fvg.dump import leggi_pagine
from rag_fvg.domanda import distanza_lettere
PAROLA = re.compile(r"(?<![\w/.=|-])[a-zà-ü]{2,}(?![\w/=|])")
TEMPLATE_E_LINK = re.compile(r"https?://\S+|<[^>]*>|\|\s*[\w ]+\s*=")
conta = Counter()
for p in leggi_pagine(RADICE / "data" / "raw" / NOME_DUMP):
    if p.redirect_a is None:
        conta.update(normalizza(w) for w in PAROLA.findall(TEMPLATE_E_LINK.sub(" ", p.testo)))
parole = {w: n for w, n in conta.items() if n >= 3}
# indice per cancellazione di una lettera, per trovare in fretta le coppie a distanza 1
chiavi = defaultdict(set)
for w in parole:
    chiavi[w].add(w)
    for i in range(len(w)):
        chiavi[w[:i] + w[i+1:]].add(w)
RARA, VOLTE = int(sys.argv[1]) if len(sys.argv) > 1 else 20, int(sys.argv[2]) if len(sys.argv) > 2 else 50
tolte = {}
for w, n in parole.items():
    if n >= RARA or len(w) < 4: continue
    vicine = set()
    for k in [w] + [w[:i] + w[i+1:] for i in range(len(w))]:
        vicine |= chiavi.get(k, set())
    # solo la doppia mancante ("grote" -> "grotte"): il refuso piu' comune in italiano
    doppie = {w[:i] + w[i] + w[i:] for i in range(len(w))}
    forti = [v for v in vicine & doppie if parole[v] >= VOLTE * n]
    if forti:
        tolte[w] = max(forti, key=parole.get)
print(len(parole), "parole;", len(tolte), "da togliere con rara <", RARA, "e vicina >=", VOLTE, "volte piu' frequente")
for w in ["grote", "museu", "tore", "gote", "cane", "pane", "rete", "vela", "ponti", "lagi", "spiagia"]:
    print(w, conta[w], tolte.get(w))
random.seed(3)
for w in sorted(tolte): print(f"{w}({conta[w]})->{tolte[w]}({conta[tolte[w]]})", end="  ")

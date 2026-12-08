"""Crea rag/dati/parole_it.txt.gz: le parole italiane che il correttore dei refusi non deve toccare.

Sono le parole scritte in minuscolo almeno MIN volte in tutto il dump di Wikivoyage (13.891 articoli, non solo il FVG).
Solo minuscole: "Castelo" in un nome portoghese non rende giusta la parola "castelo". Uso: python esplorazione/crea_parole.py
"""
import gzip
import re
import sys
from collections import Counter
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "rag" / "src"))
from rag_fvg.config import NOME_DUMP  # noqa: E402
from rag_fvg.corpus import normalizza  # noqa: E402
from rag_fvg.dump import leggi_pagine  # noqa: E402

MIN = 3
PAROLA = re.compile(r"(?<![\w/.=|-])[a-zà-ü]{2,}(?![\w/=|])")
TEMPLATE_E_LINK = re.compile(r"https?://\S+|<[^>]*>|\|\s*[\w ]+\s*=")

conta = Counter()
for p in leggi_pagine(RADICE / "data" / "raw" / NOME_DUMP):
    if p.redirect_a is None:
        conta.update(PAROLA.findall(TEMPLATE_E_LINK.sub(" ", p.testo)))
unite = Counter()
for p, n in conta.items():
    unite[normalizza(p)] += n
# Doppia mancante (2026-12-05, scheda 6): "grote" compare 3 volte nel dump (testo olandese) e "grotte" 1237, quindi il correttore la
# credeva giusta. Si tolgono le parole rare (< RARA) che con una lettera raddoppiata diventano una parola almeno VOLTE piu' frequente,
# tranne le parole italiane vere controllate a mano. Ricognizione in esplorazione/parole_rare_vicine.py (62 coppie, 12 tenute).
RARA, VOLTE = 20, 50
VERE = set("capello fata tuta contato steso stesa stese stesi vene vile legenda baso".split())
doppia = {p for p, n in unite.items() if n < RARA and len(p) >= 4 and p not in VERE
          and any(unite[p[:i] + p[i] + p[i:]] >= VOLTE * n for i in range(len(p)))}
# Parole che il dump contiene solo dentro un nome straniero composto, non come parole italiane (2026-12-08, proposta (d) della
# spec §14): "gado" viene solo dal piatto indonesiano "gado-gado" e nella guida del FVG e' Grado scritto male (§14.8).
NON_ITALIANE = {"gado"}
parole = sorted(p for p, n in unite.items() if n >= MIN and p not in doppia and p not in NON_ITALIANE)
uscita = RADICE / "rag" / "dati" / "parole_it.txt.gz"
with open(uscita, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as z:  # mtime fisso: file identico a ogni giro
    z.write("\n".join(parole).encode("utf-8"))
print(len(doppia & {p for p, n in unite.items() if n >= MIN}), "tolte per la doppia mancante:", sorted(doppia & {p for p, n in unite.items() if n >= MIN}))
print(len(parole), "parole,", uscita.stat().st_size // 1024, "KB")
print({w: unite[w] for w in "csa vedr mengia castelo mia nuotare figlia adora qunto ristornate spiagia one day kayak solo museeo rent manniago crco".split()})

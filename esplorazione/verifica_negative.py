"""Verifica delle domande "senza risposta nel corpus" (esito nessun_risultato) sul corpus vero.

Per ogni candidata in `valutazione/candidate_negative.yaml` cerca le parole chiave (espressioni regolari, senza
maiuscole) nei chunk della configurazione base (250/0.15 dopo il dedup):
  - dentro la località filtrata (località, pagina di origine, citata_in, località madre) e, se indicata, la sezione;
  - in tutto il corpus (solo informativo: dice se la cosa esiste altrove).
Una candidata è valida se nella sua località non c'è nessuna corrispondenza.

Uso (dalla cartella del progetto):
    PYTHONIOENCODING=utf-8 .venv/Scripts/python esplorazione/verifica_negative.py            # verifica
    PYTHONIOENCODING=utf-8 .venv/Scripts/python esplorazione/verifica_negative.py --sezioni  # sezioni per località

I chunk si salvano in `data/interim/chunk_base.pkl` (ignorato da Git) per non ricostruirli a ogni giro.
"""
import pickle
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

from rag_fvg.chunking import ParametriChunk, chunk_corpus
from rag_fvg.config import NOME_DUMP
from rag_fvg.corpus import costruisci_corpus
from rag_fvg.dedup import deduplica
from rag_fvg.dump import leggi_pagine
from rag_fvg.geo import carica_comuni

RADICE = Path(__file__).resolve().parents[1]
CACHE = RADICE / "data" / "interim" / "chunk_base.pkl"
CANDIDATE = RADICE / "valutazione" / "candidate_negative.yaml"


def carica_chunk():
    if CACHE.exists():
        return pickle.loads(CACHE.read_bytes())
    pagine = list(leggi_pagine(RADICE / "data" / "raw" / NOME_DUMP))
    corpus = costruisci_corpus(pagine)
    chunks = deduplica(chunk_corpus(corpus, lambda t: len(t.split()), ParametriChunk(250, 0.15), carica_comuni()), corpus)
    CACHE.write_bytes(pickle.dumps(chunks))
    return chunks


def localita_del_chunk(c) -> set[str]:
    return {c.localita, c.fonte_pagina, *c.citata_in} | ({c.localita_madre} if c.localita_madre else set())


def sezioni(chunks) -> None:
    per = defaultdict(lambda: defaultdict(int))
    for c in chunks:
        per[c.localita][c.sezione] += 1
    for loc in sorted(per, key=lambda l: -sum(per[l].values())):
        print(f"{loc} ({sum(per[loc].values())}): " + ", ".join(f"{s} {n}" for s, n in sorted(per[loc].items())))


def verifica(chunks) -> None:
    candidate = yaml.safe_load(CANDIDATE.read_text(encoding="utf-8"))
    for q in candidate:
        loc, sez = q["filtri"].get("localita"), q["filtri"].get("sezione")
        rx = re.compile("|".join(q["parole"]), re.IGNORECASE)
        # severa: tutta la località, qualunque sezione (la sezione del filtro si riporta solo nel dettaglio)
        nella_loc = [c for c in chunks if (loc is None or loc in localita_del_chunk(c)) and rx.search(c.testo)]
        ovunque = [c for c in chunks if rx.search(c.testo)]
        tot_loc = sum(1 for c in chunks if loc is None or loc in localita_del_chunk(c))
        esito = "OK" if not nella_loc and tot_loc else ("LOCALITA' SENZA CHUNK" if not tot_loc else "TROVATO")
        print(f"[{esito}] {q['id']}: {q['domanda']}  (chunk della località: {tot_loc}; altrove: {len(ovunque)})")
        for c in nella_loc[:5]:
            m = rx.search(c.testo)
            print(f"    - {'[sezione del filtro] ' if c.sezione == sez else ''}{c.id}: ...{c.testo[max(0, m.start() - 60):m.end() + 60]!r}...")
        for c in ovunque[:3]:
            print(f"    · altrove {c.id}")


if __name__ == "__main__":
    ch = carica_chunk()
    sezioni(ch) if "--sezioni" in sys.argv else verifica(ch)

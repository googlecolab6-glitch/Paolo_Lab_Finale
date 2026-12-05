"""Misura le fasi del caricamento di prova_a_mano.py e mostra come viene letta una domanda (diagnosi, 2026-12-05)."""
import os, sys, time
from pathlib import Path
os.environ.setdefault("RAG_CARTELLA_MODELLI", r"C:\Users\EliaMezzasalma\modelli_hf")
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")
t = time.perf_counter()
def tappa(nome):
    global t
    ora = time.perf_counter(); print(f"{nome:<28} {ora - t:6.1f} s", flush=True); t = ora
from misure_embedding import CARTELLA_CACHE
from misure_pipeline import BASE, DUMP, parole
from rag_fvg.chunking import ParametriChunk, chunk_corpus
from rag_fvg.config import Impostazioni
from rag_fvg.corpus import costruisci_corpus
from rag_fvg.dedup import deduplica
from rag_fvg.dump import leggi_pagine
from rag_fvg.embedding import codifica_con_cache, crea_embedder
from rag_fvg.geo import carica_comuni
from rag_fvg.ricerca import IndiceMemoria, Motore
tappa("import (torch ecc.)")
pagine = list(leggi_pagine(DUMP)); tappa("lettura dump")
corpus = costruisci_corpus(pagine); tappa("corpus")
chunks = deduplica(chunk_corpus(corpus, parole, ParametriChunk(*BASE), carica_comuni()), corpus); tappa("chunking + dedup")
emb = crea_embedder("bge-m3", Impostazioni().cartella_modelli); tappa("crea embedder")
vett = codifica_con_cache(emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE); tappa("vettori dalla cache")
motore = Motore(IndiceMemoria(chunks, vett), corpus, emb); tappa("motore (correttore ecc.)")
motore.cerca("prova", None, None); tappa("prima ricerca")
from rag_fvg.domanda import analizza_domanda
for q in sys.argv[1:]:
    a = analizza_domanda(q, corpus, motore.correttore if hasattr(motore, "correttore") else None)
    print(q, "->", a)

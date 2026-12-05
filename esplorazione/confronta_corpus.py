"""Salva o confronta l'uscita della pipeline (corpus + chunk) per verificare che un'ottimizzazione non cambi nulla.
Uso: confronta_corpus.py salva FILE   |   confronta_corpus.py confronta FILE"""
import pickle, sys, time
from pathlib import Path
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")
from misure_pipeline import BASE, DUMP, parole
from rag_fvg.chunking import ParametriChunk, chunk_corpus
from rag_fvg.corpus import costruisci_corpus
from rag_fvg.dedup import deduplica
from rag_fvg.dump import leggi_pagine
from rag_fvg.geo import carica_comuni
t = time.perf_counter()
corpus = costruisci_corpus(list(leggi_pagine(DUMP)))
t_corpus = time.perf_counter() - t
chunks = deduplica(chunk_corpus(corpus, parole, ParametriChunk(*BASE), carica_comuni()), corpus)
print(f"dump + corpus {t_corpus:.1f} s, totale {time.perf_counter() - t:.1f} s, localita {len(corpus.localita)}, chunk {len(chunks)}")
stato = {"localita": corpus.localita, "alias": corpus.alias, "pagine": sorted(corpus.pagine), "chunks": chunks}
f = Path(sys.argv[2])
if sys.argv[1] == "salva":
    f.write_bytes(pickle.dumps(stato))
else:
    prima = pickle.loads(f.read_bytes())
    for k in stato:
        print(k, "IDENTICO" if prima[k] == stato[k] else "DIVERSO")

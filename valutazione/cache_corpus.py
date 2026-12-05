"""Corpus e chunk salvati su disco, per non rileggere il dump a ogni prova (solo per prove e misure, non per il prodotto).

La chiave del file e' l'impronta di: dump, codice del pacchetto `rag_fvg`, dati versionati in `rag/dati/` e parametri
del chunking. Se cambia uno di questi si ricostruisce tutto da capo, quindi una cache vecchia non si usa mai per sbaglio.
Primo giro ~25 s (lettura del dump compresa), poi ~2 s.
"""
import hashlib
import pickle
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
CARTELLA = RADICE / "data" / "interim" / "cache_corpus"


def _impronta(token: int, overlap: float) -> str:
    from misure_pipeline import DUMP

    h = hashlib.sha256(f"{token}|{overlap}|{DUMP.name}|{DUMP.stat().st_size}|{DUMP.stat().st_mtime_ns}".encode())
    for cartella in (RADICE / "rag" / "src" / "rag_fvg", RADICE / "rag" / "dati"):
        for f in sorted(p for p in cartella.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
            h.update(f.relative_to(RADICE).as_posix().encode())
            h.update(f.read_bytes())
    return h.hexdigest()[:16]


def corpus_e_chunk(token: int = 250, overlap: float = 0.15):
    """(corpus, chunk deduplicati), dalla cache se valida."""
    from misure_pipeline import DUMP, parole
    from rag_fvg.chunking import ParametriChunk, chunk_corpus
    from rag_fvg.corpus import costruisci_corpus
    from rag_fvg.dedup import deduplica
    from rag_fvg.dump import leggi_pagine
    from rag_fvg.geo import carica_comuni

    prefisso = f"{token}_{overlap}_"
    file = CARTELLA / f"{prefisso}{_impronta(token, overlap)}.pkl"
    if file.exists():
        return pickle.loads(file.read_bytes())
    print("Prima volta con questo codice: costruisco corpus e chunk dal dump...", file=sys.stderr)
    corpus = costruisci_corpus(list(leggi_pagine(DUMP)))
    chunks = deduplica(chunk_corpus(corpus, parole, ParametriChunk(token, overlap), carica_comuni()), corpus)
    CARTELLA.mkdir(parents=True, exist_ok=True)
    for vecchio in CARTELLA.glob(f"{prefisso}*.pkl"):  # per ogni lunghezza tiene solo l'ultima versione
        vecchio.unlink()
    file.write_bytes(pickle.dumps((corpus, chunks)))
    return corpus, chunks

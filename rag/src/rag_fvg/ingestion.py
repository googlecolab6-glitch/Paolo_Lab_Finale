"""Ingestion (spec §15.4): dal dump di Wikivoyage ai file dei dati, ai vettori e alla collezione Qdrant.

Gli stessi passi di `valutazione/cache_corpus.py` (corpus, chunk, dedup), vettori con la cache (si codifica solo cio' che e' nuovo
o cambiato), poi `scrivi_dati` + `scrivi_vettori` in `destinazione` e `carica_in_qdrant`. Id dei chunk e ordine sono stabili:
due ingestion dello stesso dump con la stessa cache producono file identici.

    python -m rag_fvg.ingestion [--scarica] [--pubblica]

`--pubblica` scrive in `rag/indice/` (la cartella dell'indice pronto che si committa) invece che in `cartella_dati`.
"""
import argparse
import re
import sys
import time
from dataclasses import dataclass, replace
from pathlib import Path

from rag_fvg.chunking import ParametriChunk, chunk_corpus
from rag_fvg.config import NOME_DUMP, SHA256_DUMP, URL_DUMP, Impostazioni
from rag_fvg.corpus import Corpus, costruisci_corpus
from rag_fvg.dedup import deduplica
from rag_fvg.dump import leggi_pagine, scarica_dump
from rag_fvg.embedding import Embedder, codifica_con_cache, crea_embedder
from rag_fvg.geo import carica_comuni
from rag_fvg.prodotto import FILE_LOCALITA, Manifesto, scrivi_dati
from rag_fvg.pronto import carica_in_qdrant, scrivi_vettori

RADICE = Path(__file__).resolve().parents[3]
CARTELLA_DUMP = RADICE / "data" / "raw"
CARTELLA_CACHE = RADICE / "data" / "rag"  # la cache dei vettori sta sempre qui, anche quando si pubblica
CARTELLA_INDICE = RADICE / "rag" / "indice"


@dataclass(frozen=True)
class Statistiche:
    localita: int
    chunk: int
    secondi: float


def esegui_ingestion(dump: Path, impostazioni: Impostazioni, embedder: Embedder, destinazione: Path, cache: Path) -> Statistiche:
    inizio = time.perf_counter()
    corpus = costruisci_corpus(list(leggi_pagine(dump)))
    chunks = deduplica(chunk_corpus(corpus, lambda t: len(t.split()), ParametriChunk(impostazioni.token, impostazioni.overlap),
                                    carica_comuni()), corpus)
    vettori = codifica_con_cache(embedder, [(c.id, c.testo) for c in chunks], Path(cache))
    manifesto = Manifesto(impostazioni.modello_embedding, impostazioni.token, impostazioni.overlap,
                          f"{impostazioni.collezione}_{impostazioni.modello_embedding}",
                          re.sub(r"(-pages-articles)?\.xml\.bz2$", "", Path(dump).name), len(chunks))
    destinazione = Path(destinazione)
    scrivi_dati(destinazione, corpus, chunks, manifesto)
    scrivi_vettori(destinazione, impostazioni.modello_embedding, chunks, vettori)
    carica_in_qdrant(replace(impostazioni, cartella_dati=destinazione))
    return Statistiche(len(corpus.localita), len(chunks), time.perf_counter() - inizio)


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m rag_fvg.ingestion", description=__doc__.split("\n\n")[0])
    ap.add_argument("--scarica", action="store_true", help="scarica il dump di Wikivoyage in data/raw/ se manca")
    ap.add_argument("--pubblica", action="store_true", help="scrive in rag/indice/ (l'indice pronto da committare)")
    args = ap.parse_args(argv)
    impostazioni = Impostazioni()
    dump = CARTELLA_DUMP / NOME_DUMP
    if not dump.is_file():
        if not args.scarica:
            print(f"Manca il dump {dump}: scaricalo, oppure aggiungi --scarica.", file=sys.stderr)
            return 1
        print(f"Scarico il dump in {dump}...")
        scarica_dump(dump, URL_DUMP, SHA256_DUMP)
    destinazione = CARTELLA_INDICE if args.pubblica else Path(impostazioni.cartella_dati)
    embedder = crea_embedder(impostazioni.modello_embedding, impostazioni.cartella_modelli)
    s = esegui_ingestion(dump, impostazioni, embedder, destinazione, CARTELLA_CACHE)
    print(f"Ingestion finita in {s.secondi:.1f} s: {s.localita} località, {s.chunk} chunk, scritti in {destinazione}.")
    corpus = Corpus.da_file(destinazione / FILE_LOCALITA)
    print("Località: " + ", ".join(sorted(corpus.localita)))
    if args.pubblica:
        print("\nPromemoria: se il modello di embedding è cambiato, aggiorna RAG_MODELLO_EMBEDDING nel compose; poi committa "
              f"{destinazione}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

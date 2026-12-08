"""Scrive in `data/rag/` i dati salvati del prodotto (localita.json, chunks.jsonl, manifesto.json) dalla configurazione attuale.

Uso (dalla cartella del progetto): `.venv/Scripts/python esplorazione/scrivi_dati_prodotto.py`
"""
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE / "valutazione"), str(RADICE / "rag" / "src")]

from cache_corpus import corpus_e_chunk  # noqa: E402
from misure_pipeline import BASE, DUMP  # noqa: E402
from rag_fvg.prodotto import Manifesto, scrivi_dati  # noqa: E402

MODELLO = "bge-m3"
COLLEZIONE = "fvg_bge-m3"
CARTELLA = RADICE / "data" / "rag"


def main() -> None:
    token, overlap = BASE
    corpus, chunks = corpus_e_chunk(*BASE)
    dump = DUMP.name.split("-pages")[0]  # "itwikivoyage-20261101"
    scrivi_dati(CARTELLA, corpus, chunks, Manifesto(MODELLO, token, overlap, COLLEZIONE, dump, len(chunks)))
    for f in sorted(CARTELLA.glob("*.json*")):
        print(f"{f.name}: {f.stat().st_size:,} byte")


if __name__ == "__main__":
    main()

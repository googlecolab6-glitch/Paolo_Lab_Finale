"""Spunti per nuove domande di prova: schede descritte di alcune localita' (per scrivere le schede veloci)."""
import sys
from pathlib import Path
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")
from cache_corpus import corpus_e_chunk
corpus, chunks = corpus_e_chunk()
for loc in sys.argv[1:]:
    print(f"\n=== {loc}")
    for c in chunks:
        if c.localita == loc and len(c.testo) > 120:
            corpo = " ".join(c.testo.split("\n", 1)[-1].split())
            print(f"- [{c.sezione}] {c.nome or ''}: {corpo[:230]}")

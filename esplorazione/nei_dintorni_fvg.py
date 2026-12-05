"""Ricognizione (2026-12-05): voci di "Nei dintorni" delle pagine del corpus FVG e nomi che ne ricaverei."""
import re, sys
from pathlib import Path
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione")); sys.path.insert(0, str(RADICE / "rag" / "src"))
sys.stdout.reconfigure(encoding="utf-8")
from cache_corpus import corpus_e_chunk
from misure_pipeline import BASE
from rag_fvg.domanda import luoghi_esterni
from rag_fvg.corpus import normalizza
corpus, _ = corpus_e_chunk(*BASE)
SEZ = re.compile(r"^==+\s*Nei dintorni\s*==+\s*$(.*?)(?=^==[^=]|\Z)", re.M | re.S)
le = luoghi_esterni(); nostri = {**corpus.alias, **corpus._canonici}
for t, p in corpus.pagine.items():
    for m in SEZ.finditer(p.testo):
        for riga in m.group(1).splitlines():
            if riga.lstrip("*").strip() and riga.startswith("*"):
                print(t, "|", riga[:150])

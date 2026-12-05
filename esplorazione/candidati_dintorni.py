"""Ricognizione (2026-12-05): nomi linkati nelle sezioni "Nei dintorni" del corpus FVG che non hanno pagina e che il corpus nomina
solo in quelle liste (es. Bovec). Sono i candidati da aggiungere a luoghi_esterni."""
import re, sys
from collections import Counter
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
LINK = re.compile(r"\[\[([^\]|#]+)(?:\|([^\]]+))?\]\]")
le = luoghi_esterni()
cand = Counter(); fuori = Counter()
for p in corpus.pagine.values():
    resto = SEZ.sub("", p.testo)
    for m in SEZ.finditer(p.testo):
        for l in LINK.finditer(m.group(1)):
            for n in filter(None, l.groups()):
                cand[normalizza(re.sub(r"\s*\(.*\)$", "", n))] += 1
    for n in list(cand):
        pass
testo_fuori = normalizza(" ".join(SEZ.sub("", p.testo) for p in corpus.pagine.values()))
for n in sorted(cand):
    if corpus.risolvi(n) is not None: continue
    menz = len(re.findall(r"\b" + re.escape(n) + r"\b", testo_fuori))
    print(f"{n:40} gia_esterno={n in le!s:5} menzioni_fuori_dintorni={menz}")

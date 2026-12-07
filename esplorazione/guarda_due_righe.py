"""Diagnosi delle righe 2 e 17 della scheda 5 (2026-12-05): passaggi trovati e luoghi esterni."""
import os, sys
from pathlib import Path
os.environ.setdefault("RAG_CARTELLA_MODELLI", r"C:\Users\EliaMezzasalma\modelli_hf")
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")
from misure_embedding import CARTELLA_CACHE
from cache_corpus import corpus_e_chunk
from misure_pipeline import BASE
from rag_fvg.config import Impostazioni
from rag_fvg.embedding import codifica_con_cache, crea_embedder
from rag_fvg.ricerca import IndiceMemoria, Motore
from rag_fvg.domanda import luoghi_esterni, normalizza
corpus, chunks = corpus_e_chunk(*BASE)
emb = crea_embedder("bge-m3", Impostazioni().cartella_modelli)
motore = Motore(IndiceMemoria(chunks, codifica_con_cache(emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)), corpus, emb)
for q in sys.argv[1:]:
    print("=====", q)
    r = motore.cerca_luoghi(q, k=5)
    if isinstance(r, dict) and "risultati" not in r:
        print(r); continue
    for x in (r.get("risultati") if isinstance(r, dict) else r):
        print(f"- {x.get('localita')} › {x.get('sezione')} [{x.get('punteggio')}]\n  {x.get('testo','')[:400]}\n")
le = luoghi_esterni()
for n in ["bovec", "plezzo", "kranjska gora", "klagenfurt", "caporetto", "kobarid", "tolmino", "tolmin", "nova gorica", "bled", "lubiana", "ljubljana", "pirano", "piran", "capodistria", "koper", "portorose", "villach", "villaco"]:
    print(n, normalizza(n) in le)

"""Prova rapida di alcune frasi con cerca_luoghi (diagnosi): primo risultato o errore."""
import os, sys
from pathlib import Path
os.environ.setdefault("RAG_CARTELLA_MODELLI", r"C:\Users\EliaMezzasalma\modelli_hf")
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione")); sys.stdout.reconfigure(encoding="utf-8")
from cache_corpus import corpus_e_chunk
from misure_embedding import CARTELLA_CACHE
from rag_fvg.config import Impostazioni
from rag_fvg.embedding import codifica_con_cache, crea_embedder
from rag_fvg.ricerca import IndiceMemoria, Motore
corpus, chunks = corpus_e_chunk()
emb = crea_embedder("bge-m3", Impostazioni().cartella_modelli)
m = Motore(IndiceMemoria(chunks, codifica_con_cache(emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)), corpus, emb)
for q in sys.argv[1:]:
    r = m.cerca_luoghi(q, k=5)
    print(f"{q:<40} → " + (f"[{r['errore']}] {r['messaggio']}" if "errore" in r else " | ".join(f"{x['punteggio']:.3f} {x['localita']} › {x['nome'] or x['sezione']}" for x in r["risultati"][:3])))

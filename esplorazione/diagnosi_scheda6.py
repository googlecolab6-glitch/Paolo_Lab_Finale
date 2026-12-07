"""Diagnosi (2026-12-05) delle righe 6 e 13 della scheda 6: analisi della domanda e ricerca con soglie diverse."""
import os, sys
from pathlib import Path
os.environ.setdefault("RAG_CARTELLA_MODELLI", r"C:\Users\EliaMezzasalma\modelli_hf")
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione")); sys.stdout.reconfigure(encoding="utf-8")
from misure_embedding import CARTELLA_CACHE
from cache_corpus import corpus_e_chunk
from misure_pipeline import BASE
from rag_fvg.config import Impostazioni
from rag_fvg.embedding import codifica_con_cache, crea_embedder
from rag_fvg.ricerca import IndiceMemoria, Motore
from rag_fvg.domanda import analizza_domanda
corpus, chunks = corpus_e_chunk(*BASE)
emb = crea_embedder("bge-m3", Impostazioni().cartella_modelli)
motore = Motore(IndiceMemoria(chunks, codifica_con_cache(emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)), corpus, emb)
import dataclasses
for q in sys.argv[1:]:
    r, a = motore.cerca(q, k=5)
    assenti = motore.parole.quota_assente(a.corretto, motore.correttore.italiana)
    print("=====", q, "| corretto:", a.corretto, "| localita:", a.localita, "| esterna:", a.esterna, "| sezione:", a.sezione,
          "| generica:", a.generica, "| quota parole assenti:", round(assenti, 2),
          "| soglia usata:", round(motore.parametri.soglia + motore.parametri.soglia_assenti * assenti, 3), "| risultati:", len(r))
    vero = motore.parametri
    motore.parametri = dataclasses.replace(vero, soglia=0.0, soglia_assenti=0.0, coda=1.0)
    r0, _ = motore.cerca(q, k=5)
    motore.parametri = vero
    for x in r0[:5]:
        print("   ", x.chunk.localita, "|", x.chunk.testo.split(chr(10))[1][:50] if chr(10) in x.chunk.testo else "", "|", round(x.punteggio, 3))

"""Misura del Task 8.2: codifica ColBERT di tutti i chunk con cache (tempo, RAM di picco, dimensione del file) e
scarto dei punteggi maxsim float16 (cache) contro float32 (modello). Uso: RAG_CARTELLA_MODELLI=... python valutazione/misura_colbert.py"""
import os
import sys
import time
from pathlib import Path

import numpy as np
import psutil

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE / "rag" / "src"))
sys.path.insert(0, str(RADICE / "valutazione"))
from cache_corpus import corpus_e_chunk  # noqa: E402
from rag_fvg.embedding import colbert_con_cache, crea_embedder, maxsim  # noqa: E402

CARTELLA_CACHE = RADICE / "data" / "rag"

if __name__ == "__main__":
    _, chunks = corpus_e_chunk()
    print("chunk:", len(chunks), flush=True)
    emb = crea_embedder("bge-m3", Path(os.environ["RAG_CARTELLA_MODELLI"]))
    proc = psutil.Process()
    picco = [proc.memory_info().rss]
    import threading
    fermo = threading.Event()

    def sonda():
        while not fermo.wait(1.0):
            picco[0] = max(picco[0], proc.memory_info().rss)
    threading.Thread(target=sonda, daemon=True).start()
    t0 = time.time()
    mats = colbert_con_cache(emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)
    t = time.time() - t0
    fermo.set()
    f = CARTELLA_CACHE / "colbert_bge-m3.npz"
    print(f"tempo {t:.0f} s, RAM picco {picco[0]/2**30:.2f} GiB, file {f.stat().st_size/2**20:.1f} MiB")
    tok = [m.shape[0] for m in mats]
    print(f"token totali {sum(tok)}, medi {np.mean(tok):.1f}, max {max(tok)}; norme min/max "
          f"{min(np.linalg.norm(m,axis=1).min() for m in mats):.4f}/{max(np.linalg.norm(m,axis=1).max() for m in mats):.4f}")
    # scarto fp16 contro fp32 su 30 chunk e 5 query
    idx = list(range(0, len(chunks), max(1, len(chunks) // 30)))[:30]
    veri = emb.codifica_colbert([chunks[i].testo for i in idx])
    qs = [emb.codifica_colbert_query(q) for q in ["musei a Trieste", "spiaggia con bambini", "dove mangiare il frico",
                                                  "castello medievale", "escursioni in montagna"]]
    scarto = max(abs(maxsim(q, a) - maxsim(q, mats[i])) for q in qs for a, i in zip(veri, idx))
    print(f"scarto massimo maxsim fp16 vs fp32: {scarto:.2e}")

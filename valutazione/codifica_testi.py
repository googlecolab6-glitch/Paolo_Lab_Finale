"""Codifica con bge-m3 i testi di /lavoro/da_codificare.json ([tipo, testo]; tipo = documento | domanda) in /lavoro/vettori.pkl.
Gira nell'immagine `assistente-fvg-strumenti`; lo lancia `misure_lunghezza_chunk.py`. Salva a pezzi: se si interrompe, riprende."""
import json
import os
import pickle
import time
from pathlib import Path

import torch
from rag_fvg.embedding import crea_embedder

torch.set_num_threads(int(os.environ.get("THREAD", "4")))
L = Path("/lavoro")
fatti = pickle.loads((L / "vettori.pkl").read_bytes()) if (L / "vettori.pkl").exists() else {}
voci = [tuple(v) for v in json.loads((L / "da_codificare.json").read_text(encoding="utf-8")) if tuple(v) not in fatti]
voci.sort(key=lambda v: (v[0], len(v[1])))
emb, t0 = crea_embedder("bge-m3", Path("/modelli")), time.time()
for i in range(0, len(voci), 24):
    pezzo = voci[i:i + 24]
    doc = [v for v in pezzo if v[0] == "documento"]
    for v, r in zip(doc, emb.codifica_documenti([t for _, t in doc]) if doc else []):
        fatti[v] = (list(map(float, r.dense)), r.sparse)
    for v in pezzo:
        if v[0] == "domanda":
            r = emb.codifica_query(v[1])
            fatti[v] = (list(map(float, r.dense)), r.sparse)
    (L / "tmp.pkl").write_bytes(pickle.dumps(fatti))
    (L / "tmp.pkl").replace(L / "vettori.pkl")
    print(f"  {min(i + 24, len(voci))}/{len(voci)} ({time.time() - t0:.0f} s)", flush=True)

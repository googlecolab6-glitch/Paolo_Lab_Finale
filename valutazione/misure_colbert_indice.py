"""Task 8.5: costo di ColBERT acceso (variante a) con Qdrant incorporato e con `IndiceMemoria`.

Uso, dalla cartella del progetto:  .venv/Scripts/python valutazione/misure_colbert_indice.py
Costruisce (una volta) la collezione con i vettori ColBERT in `data/rag/qdrant_colbert/` (cartella a parte, `data/rag/qdrant/`
resta quella senza ColBERT di 8.3), poi misura mediana e p95 per ricerca con `colbert_n` = 0, 10, 20, 50 su ~20 domande
del set ufficiale (filtri dell'agente, vettori delle domande gia' calcolati: si misura solo indice + `Motore`).
Non misura la qualita' (R@1): lo fa la 8.7. Scrive `valutazione/risultati/misure_colbert_indice.md`.
"""
import os
import shutil
import sys
import threading
import time
from pathlib import Path

os.environ.setdefault("RAG_CARTELLA_MODELLI", r"C:\Users\EliaMezzasalma\modelli_hf")
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")

import numpy as np  # noqa: E402
import psutil  # noqa: E402
from misure_indice import cerca, tempi  # noqa: E402
from misure_ricerca import CARTELLA_CACHE, prepara, prove  # noqa: E402
from qdrant_client import QdrantClient  # noqa: E402


from rag_fvg.embedding import colbert_con_cache  # noqa: E402
from rag_fvg.indice import IndiceQdrant  # noqa: E402
from rag_fvg.ricerca import IndiceMemoria, Motore, Parametri  # noqa: E402

PERCORSO = RADICE / "data" / "rag" / "qdrant_colbert"
REPORT = RADICE / "valutazione" / "risultati" / "misure_colbert_indice.md"
DOMANDE = 20
NUMERI = (0, 10, 20, 50)


class Picco:
    """Campiona la RAM (RSS) del processo ogni 0,2 s."""

    def __init__(self):
        self.p, self.massimo, self._fermo = psutil.Process(), 0, threading.Event()
        self.massimo = self.p.memory_info().rss
        threading.Thread(target=self._giro, daemon=True).start()

    def _giro(self):
        while not self._fermo.wait(0.2):
            self.massimo = max(self.massimo, self.p.memory_info().rss)

    def ferma(self) -> float:
        self._fermo.set()
        return self.massimo / 2**30


def cartella_mib(p: Path) -> float:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / 2**20


class ConColbert:
    """Come `ConCache` ma ricorda anche la query ColBERT: la codifica del modello non entra nei tempi dell'indice."""

    def __init__(self, base):
        self.base, self.colbert = base, {}

    def codifica_query(self, t):
        return self.base.codifica_query(t)

    def codifica_colbert_query(self, t):
        if t not in self.colbert:
            self.colbert[t] = self.base.emb.codifica_colbert_query(t)
        return self.colbert[t]


def main() -> None:
    corpus, chunks, vettori, base = prepara()
    emb = ConColbert(base)
    picco = Picco()
    t = time.perf_counter()
    colbert = colbert_con_cache(base.emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)
    lettura = time.perf_counter() - t
    if PERCORSO.exists():
        shutil.rmtree(PERCORSO)
    t = time.perf_counter()
    client = QdrantClient(path=str(PERCORSO))
    qdrant = IndiceQdrant.costruisci(client, "fvg_bge-m3", chunks, vettori, colbert, ricrea=True)
    costruzione = time.perf_counter() - t
    memoria = IndiceMemoria(chunks, vettori, colbert)
    ram_costruzione = picco.massimo / 2**30
    print(f"lettura cache {lettura:.1f} s, costruzione {costruzione:.1f} s, RAM {ram_costruzione:.2f} GiB", file=sys.stderr)

    ufficiali = [q for q in prove()["ufficiale, con i filtri"] if q["attesi"]][:DOMANDE]
    # il Motore deve riconoscere l'embedder: gli si passa `emb` (stesse query cache + ColBERT)
    motori = {(n, nome): Motore(ind, corpus, emb, Parametri(colbert_n=n)) for n in NUMERI for nome, ind in (("memoria", memoria), ("qdrant", qdrant))}
    for m in motori.values():  # riscaldamento: codifiche delle domande e prima passata
        for q in ufficiali:
            cerca(m, q)
    righe = ["| colbert_n | memoria mediana | memoria p95 | qdrant mediana | qdrant p95 |", "|---|---|---|---|---|"]
    p95_q50 = 0.0
    for n in NUMERI:
        a = tempi(lambda q: cerca(motori[(n, "memoria")], q), ufficiali)
        b = tempi(lambda q: cerca(motori[(n, "qdrant")], q), ufficiali)
        righe.append(f"| {n}{' (spento)' if n == 0 else ''} | {a[0]:.3f} s | {a[1]:.3f} s | {b[0]:.3f} s | {b[1]:.3f} s |")
        print(righe[-1], file=sys.stderr)
        if n == 50:
            p95_q50 = b[1]
    ram = picco.ferma()
    disco = cartella_mib(PERCORSO)
    out = ["# Costo di ColBERT come riordino (Task 8.5)", "",
           f"Generato da `valutazione/misure_colbert_indice.py`. Variante a (`colbert_peso=None`), {len(ufficiali)} domande del set ufficiale "
           "con i filtri dell'agente, k automatico, vettori delle domande (densi e ColBERT) gia' calcolati: si misura solo indice + `Motore`. "
           "Qualita' (R@1) non misurata qui: Task 8.7.", "",
           f"- Lettura della cache ColBERT (`colbert_con_cache`): {lettura:.1f} s",
           f"- Costruzione della collezione Qdrant incorporata con ColBERT: {costruzione:.1f} s",
           f"- Spazio su disco di `data/rag/qdrant_colbert/`: {disco:.0f} MiB",
           f"- RAM di picco del processo (cache ColBERT + memoria + Qdrant + modello): {ram:.2f} GiB", "", *righe, "",
           f"p95 Qdrant a N = 50: {p95_q50:.3f} s (tetto 2 s: {'rispettato' if p95_q50 <= 2 else 'SUPERATO'})."]
    REPORT.write_text(chr(10).join(out) + chr(10), encoding="utf-8")
    print(chr(10).join(out))
    qdrant.chiudi()


if __name__ == "__main__":
    main()

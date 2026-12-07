# Costo di ColBERT come riordino (Task 8.5)

Generato da `valutazione/misure_colbert_indice.py`. Variante a (`colbert_peso=None`), 20 domande del set ufficiale con i filtri dell'agente, k automatico, vettori delle domande (densi e ColBERT) gia' calcolati: si misura solo indice + `Motore`. Qualita' (R@1) non misurata qui: Task 8.7.

- Lettura della cache ColBERT (`colbert_con_cache`): 0.9 s
- Costruzione della collezione Qdrant incorporata con ColBERT: 46.3 s
- Spazio su disco di `data/rag/qdrant_colbert/`: 2480 MiB
- RAM di picco del processo (cache ColBERT + memoria + Qdrant + modello): 13.89 GiB

| colbert_n | memoria mediana | memoria p95 | qdrant mediana | qdrant p95 |
|---|---|---|---|---|
| 0 (spento) | 0.005 s | 0.026 s | 0.063 s | 0.085 s |
| 10 | 0.008 s | 0.031 s | 1.322 s | 2.209 s |
| 20 | 0.007 s | 0.042 s | 1.290 s | 2.037 s |
| 50 | 0.008 s | 0.045 s | 1.326 s | 2.021 s |

p95 Qdrant a N = 50: 2.021 s (tetto 2 s: SUPERATO).

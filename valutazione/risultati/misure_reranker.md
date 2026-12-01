# Diagnosi della latenza del reranker (Task 7, giro di correzione 1)

Generato da `valutazione/diagnosi_reranker.py` il 2026-12-01 13:15. bge-reranker-v2-m3, fp32 su CPU, 12 CPU logiche, thread torch 10. **Il portatile era in uso** (carico CPU di sistema prima dell'avvio: 7.3%), un solo giro: tempi indicativi. Candidati = primi N per coseno denso. Sottoinsieme fisso per le prove A e C: 8 domande (q01, q08, q15, q22, q29, q36, q43, q50).

Equivalenza: differenza massima tra i punteggi di `FlagReranker` e del calcolo a mano = 0.0.

## A. Varianti di calcolo (20 candidati, max_length 1024), latenza in s

| variante | mediana | p95 | max |
|---|---|---|---|
| FlagReranker.compute_score (batch 16) | 67.5 | 88.79 | 90.5 |
| a mano, ordinato, batch 16 | 28.4 | 46.35 | 49.04 |
| a mano, ordinato, batch 8 | 10.72 | 14.96 | 15.05 |
| a mano, ordinato, batch 4 | 7.9 | 11.77 | 11.87 |
| a mano, NON ordinato, batch 16 | 20.59 | 26.01 | 27.13 |

## B. Thread torch (20 candidati, max_length 512, a mano batch 8)

| thread | mediana (s) | p95 (s) |
|---|---|---|
| 4 | 13.31 | 17.28 |
| 8 | 9.02 | 12.06 |
| 10 | 8.18 | 11.09 |

## C. Candidati x max_length: latenza mediana / p95 in s

| candidati | max_length | FlagReranker (come nel codice) | a mano, batch 8 |
|---|---|---|---|
| 5 | 256 | 5.86 / 6.08 | 2.89 / 3.0 |
| 5 | 512 | 6.89 / 12.26 | 3.45 / 6.12 |
| 5 | 1024 | 6.92 / 14.9 | 3.46 / 7.08 |
| 10 | 256 | 12.41 / 12.5 | 5.12 / 5.45 |
| 10 | 512 | 18.23 / 26.07 | 7.17 / 10.46 |
| 10 | 1024 | 17.62 / 30.31 | 7.11 / 12.08 |
| 20 | 256 | 21.01 / 23.02 | 7.96 / 10.74 |
| 20 | 512 | 55.98 / 66.59 | 11.02 / 14.61 |
| 20 | 1024 | 37.63 / 52.21 | 11.33 / 16.31 |

## D. Qualita' con reranking a max_length 256 (43 domande, anteprima senza filtri)

| strategia | recall@5 | recall@10 | MRR |
|---|---|---|---|
| solo denso | 0.589 | 0.655 | 0.532 |
| denso top-5 + reranking | 0.589 | 0.589 | 0.51 |
| denso top-10 + reranking | 0.601 | 0.655 | 0.511 |
| denso top-20 + reranking | 0.597 | 0.686 | 0.526 |

Tempo totale: 4328.7 s.

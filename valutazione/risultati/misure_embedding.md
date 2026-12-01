# Misure del Task 7: embedding e reranker

Generato da `valutazione/misure_embedding.py` il 2026-12-01 15:25. Modelli: bge-m3 e bge-reranker-v2-m3, fp32 su CPU. Chunk: configurazione base 250/0.15 dopo il dedup (3367 chunk; "250" = 250 parole).

Macchina: 12 CPU logiche, `torch.get_num_threads()` = 10, torch 2.15.0+cpu.

## 1. Token veri di bge-m3 (testo con intestazione, token speciali inclusi)

| gruppo | n | min | mediana | p90 | p95 | max | parole (mediana) | token/parola (aggregato) | token/parola (mediano) |
|---|---|---|---|---|---|---|---|---|---|
| schede | 2110 | 9 | 32 | 149 | 221 | 1448 | 17 | 1.717 | 1.8 |
| testo | 1257 | 10 | 53 | 303 | 363 | 509 | 30 | 1.685 | 1.724 |
| tutti | 3367 | 9 | 35 | 204 | 321 | 1448 | 19 | 1.701 | 1.771 |

- chunk oltre il limite del modello (8192 token), cioe' troncati: **0**
- chunk oltre 512 token: 21; oltre 1024 (lunghezza massima usata per il reranker, troncati li'): 1

## 2. Latenza della query (denso + sparso)

68 domande del set, dopo 3 query di riscaldamento, una query alla volta, 10 thread torch.

- mediana **0.183 s**, p95 **0.415 s** (min 0.139, max 0.557)

## 3. Latenza del reranking di 20 candidati

Candidati = primi 20 per coseno denso; testo del chunk con intestazione; lunghezza massima 1024, batch 4.

**Calcolo a mano, coppie ordinate per lunghezza, batch piccoli (default di `BgeReranker` dal Task 7 bis).** Riferimento, prima della correzione (`FlagReranker.compute_score`, batch 16, stesse domande): mediana 35,5 s, p95 74,5 s, min 1,9, max 100,2 s.

- mediana **7.568 s**, p95 **19.455 s** (min 1.121, max 21.742)
- riscaldamento: 3 domande vere del set (scartate dalla misura)
- carico CPU di sistema prima dell'avvio (3 s): 9.3%. Il portatile era in uso dall'utente: i tempi sono indicativi (un solo giro, nessuna ripetizione).

Latenza in funzione dei token delle 20 coppie (query + passaggio, passaggio troncato a 1024):

- correlazione di Pearson con la latenza: token totali **0.772**, token del piu' lungo 0.755, token calcolati con il riempimento dei batch 0.842
- velocita' mediana: 387.3 token/s (riempimento compreso)

| fascia (terzile) per token totali | n | latenza mediana (s) |
|---|---|---|
| 328-1710 | 22 | 4.6 |
| 1777-2572 | 23 | 6.95 |
| 2608-4715 | 23 | 11.67 |

Le 5 domande piu' lente:

| domanda | s | token totali | token max | token con riempimento |
|---|---|---|---|---|
| q10 | 21.74 | 4220 | 544 | 4940 |
| q07 | 21.37 | 4215 | 463 | 4840 |
| q12 | 21.32 | 3738 | 887 | 5672 |
| q09 | 20.13 | 3022 | 618 | 4548 |
| q04 | 18.21 | 3409 | 408 | 4076 |

Dettaglio e prove di rimedio (thread, batch, candidati, max_length) in `valutazione/risultati/misure_reranker.md` (`valutazione/diagnosi_reranker.py`).

## 4. Ingestion (codifica di tutti i chunk)

- numeri del giro precedente (cache riusata in questo giro, `--riusa-cache`):
- tempo totale: **862.8 s** (14.4 min) per 3367 chunk = **3.9 chunk/s** (scrittura della cache inclusa)
- picco di RAM del processo (RSS, campionato ogni 0,5 s, include i due modelli caricati): **5.89 GB**
- batch di codifica: 12; thread torch: 10; ordinamento per lunghezza interno a FlagEmbedding

## 5. Bilancio rispetto al tetto di 2 s al p95

| voce | p95 (s) |
|---|---|
| query (denso + sparso) | 0.415 |
| reranking di 20 | 19.455 |
| somma dei due p95 | 19.87 |
| p95 del totale per domanda (query + reranking, stessa domanda) | 19.807 |
| Qdrant (ricerca ibrida) | non misurato qui (Task 8) |

- tetto 2.0 s: **SUPERATO** dalla sola somma query + reranking (19.87 s), senza Qdrant e senza il tempo del processo MCP.
- margine rimasto per tutto il resto: -17.87 s.

Rimedi da decidere con l'utente (non applicati): meno candidati al reranker, lunghezza massima del reranker piu' bassa, quantizzazione/ONNX, modello piu' piccolo.

## 6. Anteprima di qualita' (NON e' il risultato della griglia)

In memoria, senza Qdrant, senza filtri, query = domanda grezza (nessun filtro dei `filtri` del set), su tutti i 3367 chunk. Il passaggio atteso e' coperto da un chunk se corrisponde per localita'/sezione/sottosezione e scheda o frase (stessa logica di `misure_pipeline.py`).

Definizioni: **recall@k** = media per domanda della quota di attesi coperti da almeno un chunk nei primi k; **MRR** = media di 1/rango del primo chunk che corrisponde a un qualsiasi atteso (0 se nessuno nei primi 20).

Domande incluse: **43** (livello retrieval o entrambi, con almeno un atteso con `localita`; escluse quelle con esito ['chiarimento', 'fuori_ambito', 'localita_non_coperta', 'nessun_risultato'] e le `e2e`). Attesi senza alcun chunk corrispondente (persi gia' al chunking): 0.

| strategia | recall@5 | recall@10 | MRR |
|---|---|---|---|
| solo denso (coseno su tutti i chunk) | 0.589 | 0.655 | 0.532 |
| denso top-20 + reranking | 0.62 | 0.698 | 0.554 |

Domande con recall@10 = 0 (solo denso): **11**
- q02: Domani sarò in giornata a Udine, attività carine da fare?
- q04: oggi piove a trieste, che faccio?
- q06: Trst cosa vedere
- q07: I'm in Trieste for just one day, what are the must-see places?
- q14: Vajont
- q20: cosa vedre a gorizzia
- q32: Siamo una coppia sulla sessantina, appassionati di storia romana e longobarda. Abbiamo un weekend e partiamo da Udine: cosa ci consigli di vedere nei dintorni?
- q38: frico
- q43: Sabato visito Cividale del Friuli e una seconda località nelle vicinanze: quali soluzioni sono consigliate in caso di pioggia?
- q46: Arriviamo a Trieste in treno venerdì sera e ripartiamo domenica pomeriggio. Non abbiamo la macchina: cosa possiamo vedere in città e nei dintorni con i mezzi pubblici, tipo il castello di Miramare o il tram di Opicina?
- q53: Vorrei visitare un borgo di montagna autentico, con le case tradizionali in pietra o in legno, non le solite località sciistiche piene di gente.

Domande con recall@10 = 0 (denso + reranking): **8**
- q02: Domani sarò in giornata a Udine, attività carine da fare?
- q04: oggi piove a trieste, che faccio?
- q06: Trst cosa vedere
- q10: Mia figlia ha 8 anni e adora gli animali e le giostre. Dove posso portarla in Friuli d'estate per una giornata diversa dal solito?
- q14: Vajont
- q29: dormire a Grado spendendo poco
- q32: Siamo una coppia sulla sessantina, appassionati di storia romana e longobarda. Abbiamo un weekend e partiamo da Udine: cosa ci consigli di vedere nei dintorni?
- q46: Arriviamo a Trieste in treno venerdì sera e ripartiamo domenica pomeriggio. Non abbiamo la macchina: cosa possiamo vedere in città e nei dintorni con i mezzi pubblici, tipo il castello di Miramare o il tram di Opicina?

Tempo totale dello script: 913.1 s.

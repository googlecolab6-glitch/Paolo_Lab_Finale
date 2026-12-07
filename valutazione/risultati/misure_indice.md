# Misure del Task 8: indice Qdrant, quanti risultati, coda, ColBERT

Generato da `valutazione/misure_indice.py`. Sezioni: equivalenza e tempi dell'indice Qdrant (8.3), accuratezza di `quanti` (8.4), coda più severa (8.6), configurazioni finali e ColBERT (8.7).

## Equivalenza di `IndiceQdrant` e `IndiceMemoria` (Task 8.3)

`IndiceMemoria` contro `IndiceQdrant` (Qdrant incorporato, ricerca esatta), `Parametri()` attuali (coda 0,1 dal Task 8.6), k = 5, ColBERT spento. Uguale = stessi passaggi, stessi doppioni, stesso ordine e punteggi entro 0.0001.

Apertura dell'indice (con eventuale costruzione della collezione): 0.4 s.

| gruppo | domande | uguali | differenze | scarto massimo dei punteggi | R@1 memoria | R@1 qdrant | colpite memoria | colpite qdrant |
|---|---|---|---|---|---|---|---|---|
| ufficiale, domanda grezza | 59 | 59 | 0 | 1.2e-07 | 0.581 | 0.581 | 36/43 | 36/43 |
| ufficiale, con i filtri | 59 | 59 | 0 | 1.2e-07 | 0.628 | 0.628 | 35/43 | 35/43 |
| bozza 2 | 50 | 50 | 0 | 9.0e-08 | 0.929 | 0.929 | 42/42 | 42/42 |
| bozza 2 con refusi | 210 | 210 | 0 | 9.3e-08 | 0.871 | 0.871 | 205/210 | 205/210 |
| conversazioni | 30 | 30 | 0 | 6.6e-08 | 0.964 | 0.964 | 28/28 | 28/28 |
| luogo nel testo invece che nel filtro | 74 | 74 | 0 | 9.0e-08 | 0.951 | 0.951 | 61/61 | 61/61 |
| scheda 5 | 20 | 20 | 0 | 5.2e-08 | 1.000 | 1.000 | 15/15 | 15/15 |
| scheda 6 | 20 | 20 | 0 | 9.2e-08 | 1.000 | 1.000 | 15/15 | 15/15 |

**Differenze in totale: 0.**

## Tempi per ricerca (vettori delle domande già calcolati)

| caso | domande | memoria mediana | memoria p95 | qdrant mediana | qdrant p95 |
|---|---|---|---|---|---|
| senza filtri (domanda com'è scritta) | 149 | 0.003 s | 0.066 s | 0.072 s | 0.228 s |
| con i filtri dell'agente | 41 | 0.003 s | 0.021 s | 0.070 s | 0.134 s |
| solo `somiglianze`, nessuna maschera (3351 chunk) | 149 | 0.001 s | 0.001 s | 0.073 s | 0.099 s |

Codifica della domanda con bge-m3 (da aggiungere, una o due per ricerca): mediana 0.176 s, p95 0.260 s.

## Quanti risultati: accuratezza di `quanti` (Task 8.4)

Etichette del Task 8.1 (non ancora approvate dall'utente; regola in `valutazione/etichette_quanti.md`). Solo `analizza_domanda`, con il filtro di località quando la domanda ne ha uno.

| gruppo | domande | giuste | accuratezza | 1 dato 1 | 3 dato 3 | 1 dato 3 (dà troppo poco) | 3 dato 1 (dà troppo) |
|---|---|---|---|---|---|---|---|
| ufficiale | 46 | 40 | 87.0% | 6/12 | 34/34 | 6 | 0 |
| bozza 2 | 42 | 37 | 88.1% | 10/15 | 27/27 | 5 | 0 |
| scheda 5 | 15 | 14 | 93.3% | 3/4 | 11/11 | 1 | 0 |
| scheda 6 | 15 | 13 | 86.7% | 3/5 | 10/10 | 2 | 0 |
| conversazioni | 28 | 28 | 100.0% | 10/10 | 18/18 | 0 | 0 |
| **tutti** | 146 | 132 | 90.4% | | | | |

### Domande sbagliate (14)

- ufficiale / q14: «Vajont» atteso 1, dato 3
- ufficiale / q26: «Sentiero Rilke» atteso 1, dato 3
- ufficiale / q34: «numero di telefono del rifugio Zacchi» atteso 1, dato 3
- ufficiale / q35: «Sagra dei Osei» atteso 1, dato 3
- ufficiale / q37: «tempietto longobardo» atteso 1, dato 3
- ufficiale / q38: «frico» atteso 1, dato 3
- bozza 2 / b18: «Festival del cinema asiatico: in che mese?» atteso 1, dato 3
- bozza 2 / b20: «festa della zucca» atteso 1, dato 3
- bozza 2 / b28: «Se a Trieste chiedo un capo in b cosa mi portano?» atteso 1, dato 3
- bozza 2 / b39: «castelo» atteso 1, dato 3
- bozza 2 / b40: «Is there a synagogue?» atteso 1, dato 3
- scheda 5 / 5.10: «museo delle arti popolari a Tolmezzo» atteso 1, dato 3
- scheda 6 / 6.7: «sagra dei cjalcions a Pontebba, quando?» atteso 1, dato 3
- scheda 6 / 6.11: «corsa degli asini» atteso 1, dato 3

## Coda più severa (Task 8.6)

Diagnosi e regola in `valutazione/risultati/diagnosi_coda.md`. Indice in memoria (uguale a Qdrant). **k = 5 fisso:** R@1, colpite, respinte, negative per gruppo (criteri §13.7: colpite ufficiali al massimo −1 su 43, nessuna in meno su refusi e conversazioni, respinte mai in aumento). **k automatico:** fuori tema mostrati = risultati delle domande con `quanti: 3` la cui sezione non è fra quelle dei passaggi attesi.

### k = 5 fisso

| gruppo | prima (coda 0,2) | A: coda_sezione | B: coda 0,15 | C: coda 0,1 (default dal Task 8.6) | D: coda_sezione + coda 0,1 | E: coda 0,05 |
|---|---|---|---|---|---|---|
| ufficiale, domanda grezza | R@1 0.581 · colpite 36/43 · resp. 0 · neg. 13/16 · ris. 4.3 | R@1 0.581 · colpite 35/43 · resp. 0 · neg. 13/16 · ris. 4.3 | R@1 0.581 · colpite 36/43 · resp. 0 · neg. 13/16 · ris. 3.8 | R@1 0.581 · colpite 36/43 · resp. 0 · neg. 13/16 · ris. 3.3 | R@1 0.581 · colpite 35/43 · resp. 0 · neg. 13/16 · ris. 3.2 | R@1 0.581 · colpite 35/43 · resp. 0 · neg. 13/16 · ris. 2.6 |
| ufficiale, con i filtri | R@1 0.628 · colpite 35/43 · resp. 1 · neg. 14/16 · ris. 3.9 | R@1 0.628 · colpite 34/43 · resp. 1 · neg. 14/16 · ris. 3.9 | R@1 0.628 · colpite 35/43 · resp. 1 · neg. 14/16 · ris. 3.5 | R@1 0.628 · colpite 35/43 · resp. 1 · neg. 14/16 · ris. 3.2 | R@1 0.628 · colpite 34/43 · resp. 1 · neg. 14/16 · ris. 3.1 | R@1 0.628 · colpite 34/43 · resp. 1 · neg. 14/16 · ris. 2.5 |
| bozza 2 | R@1 0.929 · colpite 42/42 · resp. 0 · neg. 8/8 · ris. 2.6 | R@1 0.929 · colpite 42/42 · resp. 0 · neg. 8/8 · ris. 2.5 | R@1 0.929 · colpite 42/42 · resp. 0 · neg. 8/8 · ris. 2.2 | R@1 0.929 · colpite 42/42 · resp. 0 · neg. 8/8 · ris. 1.8 | R@1 0.929 · colpite 42/42 · resp. 0 · neg. 8/8 · ris. 1.8 | R@1 0.929 · colpite 41/42 · resp. 0 · neg. 8/8 · ris. 1.5 |
| bozza 2 con refusi | R@1 0.871 · colpite 205/210 · resp. 3 · neg. 0/0 · ris. 2.6 | R@1 0.871 · colpite 205/210 · resp. 3 · neg. 0/0 · ris. 2.6 | R@1 0.871 · colpite 205/210 · resp. 3 · neg. 0/0 · ris. 2.3 | R@1 0.871 · colpite 205/210 · resp. 3 · neg. 0/0 · ris. 1.9 | R@1 0.871 · colpite 205/210 · resp. 3 · neg. 0/0 · ris. 1.9 | R@1 0.871 · colpite 200/210 · resp. 3 · neg. 0/0 · ris. 1.5 |
| conversazioni | R@1 0.964 · colpite 28/28 · resp. 0 · neg. 2/2 · ris. 2.2 | R@1 0.964 · colpite 28/28 · resp. 0 · neg. 2/2 · ris. 2.2 | R@1 0.964 · colpite 28/28 · resp. 0 · neg. 2/2 · ris. 1.8 | R@1 0.964 · colpite 28/28 · resp. 0 · neg. 2/2 · ris. 1.5 | R@1 0.964 · colpite 28/28 · resp. 0 · neg. 2/2 · ris. 1.5 | R@1 0.964 · colpite 28/28 · resp. 0 · neg. 2/2 · ris. 1.3 |
| luogo nel testo invece che nel filtro | R@1 0.951 · colpite 61/61 · resp. 0 · neg. 13/13 · ris. 2.1 | R@1 0.951 · colpite 61/61 · resp. 0 · neg. 13/13 · ris. 2.1 | R@1 0.951 · colpite 61/61 · resp. 0 · neg. 13/13 · ris. 1.8 | R@1 0.951 · colpite 61/61 · resp. 0 · neg. 13/13 · ris. 1.6 | R@1 0.951 · colpite 61/61 · resp. 0 · neg. 13/13 · ris. 1.6 | R@1 0.951 · colpite 61/61 · resp. 0 · neg. 13/13 · ris. 1.4 |
| scheda 5 | R@1 1.000 · colpite 15/15 · resp. 0 · neg. 5/5 · ris. 2.1 | R@1 1.000 · colpite 15/15 · resp. 0 · neg. 5/5 · ris. 2.1 | R@1 1.000 · colpite 15/15 · resp. 0 · neg. 5/5 · ris. 1.9 | R@1 1.000 · colpite 15/15 · resp. 0 · neg. 5/5 · ris. 1.7 | R@1 1.000 · colpite 15/15 · resp. 0 · neg. 5/5 · ris. 1.7 | R@1 1.000 · colpite 15/15 · resp. 0 · neg. 5/5 · ris. 1.5 |
| scheda 6 | R@1 1.000 · colpite 15/15 · resp. 0 · neg. 5/5 · ris. 2.1 | R@1 1.000 · colpite 15/15 · resp. 0 · neg. 5/5 · ris. 2.0 | R@1 1.000 · colpite 15/15 · resp. 0 · neg. 5/5 · ris. 2.0 | R@1 1.000 · colpite 15/15 · resp. 0 · neg. 5/5 · ris. 1.7 | R@1 1.000 · colpite 15/15 · resp. 0 · neg. 5/5 · ris. 1.7 | R@1 1.000 · colpite 15/15 · resp. 0 · neg. 5/5 · ris. 1.2 |

### k automatico: fuori tema mostrati (domande con `quanti: 3`)

| gruppo | prima (coda 0,2) | A: coda_sezione | B: coda 0,15 | C: coda 0,1 (default dal Task 8.6) | D: coda_sezione + coda 0,1 | E: coda 0,05 |
|---|---|---|---|---|---|---|
| ufficiale, con i filtri (escluse 0) | fuori 14/85 · con atteso 24/31 | fuori 14/85 · con atteso 24/31 | fuori 14/82 · con atteso 24/31 | fuori 14/81 · con atteso 24/31 | fuori 14/81 · con atteso 24/31 | fuori 11/69 · con atteso 24/31 |
| bozza 2 (escluse 0) | fuori 8/58 · con atteso 27/27 | fuori 7/57 · con atteso 27/27 | fuori 6/54 · con atteso 27/27 | fuori 5/47 · con atteso 27/27 | fuori 5/47 · con atteso 27/27 | fuori 5/38 · con atteso 26/27 |
| bozza 2 con refusi (escluse 0) | fuori 48/287 · con atteso 129/135 | fuori 44/283 · con atteso 129/135 | fuori 39/270 · con atteso 129/135 | fuori 33/242 · con atteso 129/135 | fuori 33/242 · con atteso 129/135 | fuori 31/195 · con atteso 124/135 |
| conversazioni (escluse 0) | fuori 3/33 · con atteso 18/18 | fuori 3/33 · con atteso 18/18 | fuori 3/32 · con atteso 18/18 | fuori 1/27 · con atteso 18/18 | fuori 1/27 · con atteso 18/18 | fuori 1/24 · con atteso 18/18 |
| scheda 5 (escluse 0) | fuori 3/21 · con atteso 11/11 | fuori 3/21 · con atteso 11/11 | fuori 2/19 · con atteso 11/11 | fuori 1/17 · con atteso 11/11 | fuori 1/17 · con atteso 11/11 | fuori 0/16 · con atteso 11/11 |
| scheda 6 (escluse 0) | fuori 4/18 · con atteso 10/10 | fuori 3/17 · con atteso 10/10 | fuori 4/18 · con atteso 10/10 | fuori 2/16 · con atteso 10/10 | fuori 2/16 · con atteso 10/10 | fuori 0/12 · con atteso 10/10 |
| **totale senza refusi** | **fuori 32/215** · con atteso 90/97 | **fuori 30/213** · con atteso 90/97 | **fuori 29/205** · con atteso 90/97 | **fuori 23/188** · con atteso 90/97 | **fuori 23/188** · con atteso 90/97 | **fuori 17/159** · con atteso 89/97 |

### Criteri §13.7 rispetto alla coda 0,2

| variante | colpite ufficiali (grezza / filtri) | refusi | conversazioni | respinte in aumento | fuori tema (senza refusi) | rispetta |
|---|---|---|---|---|---|---|
| prima (coda 0,2) | +0 / +0 | +0 | +0 | no | 32 → 32 (+0%) | sì |
| A: coda_sezione | -1 / -1 | +0 | +0 | no | 32 → 30 (-6%) | sì |
| B: coda 0,15 | +0 / +0 | +0 | +0 | no | 32 → 29 (-9%) | sì |
| C: coda 0,1 (default dal Task 8.6) | +0 / +0 | +0 | +0 | no | 32 → 23 (-28%) | sì |
| D: coda_sezione + coda 0,1 | -1 / -1 | +0 | +0 | no | 32 → 23 (-28%) | sì |
| E: coda 0,05 | -1 / -1 | -5 | +0 | no | 32 → 17 (-47%) | no |

### Domande che peggiorano rispetto alla coda 0,2 (k = 5)

- A: coda_sezione / ufficiale, domanda grezza / q34: numero di telefono del rifugio Zacchi (atteso assente)
- A: coda_sezione / ufficiale, con i filtri / q34: numero di telefono del rifugio Zacchi (atteso assente)
- D: coda_sezione + coda 0,1 / ufficiale, domanda grezza / q34: numero di telefono del rifugio Zacchi (atteso assente)
- D: coda_sezione + coda 0,1 / ufficiale, con i filtri / q34: numero di telefono del rifugio Zacchi (atteso assente)
- E: coda 0,05 / ufficiale, domanda grezza / q34: numero di telefono del rifugio Zacchi (atteso assente)
- E: coda 0,05 / ufficiale, con i filtri / q34: numero di telefono del rifugio Zacchi (atteso assente)
- E: coda 0,05 / bozza 2 / b32: birra artigianale di montagna (atteso assente)
- E: coda 0,05 / bozza 2 con refusi / b32/1: birrra artigianale di montagna (atteso assente)
- E: coda 0,05 / bozza 2 con refusi / b32/2: birra artigianale di montaggna (atteso assente)
- E: coda 0,05 / bozza 2 con refusi / b32/3: birra artiganale di montagna (atteso assente)
- E: coda 0,05 / bozza 2 con refusi / b32/4: birra artigianale di montagna (atteso assente)
- E: coda 0,05 / bozza 2 con refusi / b32/5: brira artigianale di montanga (atteso assente)

## Configurazioni finali e ColBERT (Task 8.7)

Spec §13.6. Ogni configurazione con i `Parametri()` attuali (coda 0,1) salvo quanto indicato. **R@1** (giusta al primo posto: non dipende da k), **MRR** e **colpite** lette con k = 5 (confronto con le misure di prima); **risultati medi**, **con atteso** (domande con un passaggio atteso fra i mostrati; con k = 1 solo se è primo) e **fuori tema** (domande con `quanti: 3`, sezione non fra quelle degli attesi) con il k automatico. Negative e respinte non dipendono da k. ColBERT misurato con `IndiceMemoria(colbert=...)`: stesso MaxSim di `IndiceQdrant.colbert` (test di 8.5), quindi stessa qualità; i tempi di Qdrant incorporato con ColBERT sono quelli del Task 8.5. Tempi: ricerca con k automatico, vettori delle domande già calcolati, 149 domande (ufficiale grezza, bozza 2, schede 5 e 6).

Codifica della domanda con bge-m3, da aggiungere: denso + sparso mediana 0.179 s, p95 0.274 s (una o due per ricerca: domanda scritta e corretta); query ColBERT (passata in più del modello, solo con ColBERT acceso) mediana 0.178 s, p95 0.275 s.

### Riassunto (criteri §13.7 rispetto a «memoria (default)»)

| configurazione | R@1 uff. grezza | R@1 uff. filtri | R@1 refusi | R@1 bozza 2 | R@1 conv. | R@1 schede 5/6 | respinte (tutti i gruppi) | §13.7 (R@1 refusi non in calo, respinte non in aumento) | colpite k=5, informativa (uff. grezza/filtri · refusi · conv.) | fuori tema (senza refusi) | tempo ricerca mediana / p95 | Qdrant incorporato mediana / p95 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **memoria (default)** | 0.581 | 0.628 | 0.871 | 0.929 | 0.964 | 1.000 / 1.000 | 4 | sì | 36/35 · 205 · 28 | 23/188 | 0.003 / 0.066 s | 0.070 / 0.205 s |
| qdrant (default) | 0.581 | 0.628 | 0.871 | 0.929 | 0.964 | 1.000 / 1.000 | 4 | sì | 36/35 · 205 · 28 | 23/188 | 0.070 / 0.205 s | 0.070 / 0.205 s |
| a, N=10, coda_colbert 0.02 | 0.512 | 0.535 | 0.910 | 0.952 | 0.964 | 1.000 / 1.000 | 4 | sì | 30/30 · 194 · 28 | 13/147 | 0.004 / 0.119 s | ~1.32 / 2.21 s (8.5) |
| a, N=10, coda_colbert 0.05 | 0.512 | 0.535 | 0.910 | 0.952 | 0.964 | 1.000 / 1.000 | 4 | sì | 34/34 · 199 · 28 | 28/177 | 0.004 / 0.127 s | ~1.32 / 2.21 s (8.5) |
| a, N=10, coda_colbert 0.1 | 0.512 | 0.535 | 0.910 | 0.952 | 0.964 | 1.000 / 1.000 | 4 | sì | 34/34 · 205 · 28 | 36/208 | 0.004 / 0.106 s | ~1.32 / 2.21 s (8.5) |
| a, N=20, coda_colbert 0.02 | 0.512 | 0.535 | 0.910 | 0.952 | 0.964 | 1.000 / 1.000 | 4 | sì | 30/30 · 195 · 28 | 12/147 | 0.005 / 0.083 s | ~1.29 / 2.04 s (8.5) |
| a, N=20, coda_colbert 0.05 | 0.512 | 0.535 | 0.910 | 0.952 | 0.964 | 1.000 / 1.000 | 4 | sì | 33/34 · 198 · 28 | 26/177 | 0.004 / 0.107 s | ~1.29 / 2.04 s (8.5) |
| a, N=20, coda_colbert 0.1 | 0.512 | 0.535 | 0.910 | 0.952 | 0.964 | 1.000 / 1.000 | 4 | sì | 33/34 · 204 · 28 | 32/208 | 0.005 / 0.114 s | ~1.29 / 2.04 s (8.5) |
| a, N=50, coda_colbert 0.02 | 0.512 | 0.535 | 0.910 | 0.952 | 0.964 | 1.000 / 1.000 | 4 | sì | 30/30 · 195 · 28 | 13/148 | 0.004 / 0.162 s | ~1.33 / 2.02 s (8.5) |
| a, N=50, coda_colbert 0.05 | 0.512 | 0.535 | 0.910 | 0.952 | 0.964 | 1.000 / 1.000 | 4 | sì | 33/34 · 198 · 28 | 26/177 | 0.005 / 0.128 s | ~1.33 / 2.02 s (8.5) |
| a, N=50, coda_colbert 0.1 | 0.512 | 0.535 | 0.910 | 0.952 | 0.964 | 1.000 / 1.000 | 4 | sì | 33/34 · 203 · 28 | 32/208 | 0.004 / 0.114 s | ~1.33 / 2.02 s (8.5) |
| b, w=0.3, N=10 | 0.581 | 0.628 | 0.919 | 0.976 | 0.964 | 1.000 / 1.000 | 4 | sì | 35/34 · 199 · 28 | 24/179 | 0.004 / 0.083 s | ~1.32 / 2.21 s (8.5) |
| b, w=0.3, N=20 | 0.581 | 0.628 | 0.919 | 0.976 | 0.964 | 1.000 / 1.000 | 4 | sì | 35/34 · 199 · 28 | 24/179 | 0.005 / 0.103 s | ~1.29 / 2.04 s (8.5) |
| b, w=0.3, N=50 | 0.581 | 0.628 | 0.919 | 0.976 | 0.964 | 1.000 / 1.000 | 4 | sì | 35/34 · 199 · 28 | 24/179 | 0.005 / 0.130 s | ~1.33 / 2.02 s (8.5) |
| b, w=0.5, N=10 | 0.581 | 0.628 | 0.924 | 0.976 | 0.964 | 1.000 / 1.000 | 4 | sì | 34/34 · 199 · 28 | 22/171 | 0.004 / 0.090 s | ~1.32 / 2.21 s (8.5) |
| b, w=0.5, N=20 | 0.581 | 0.628 | 0.924 | 0.976 | 0.964 | 1.000 / 1.000 | 4 | sì | 34/34 · 199 · 28 | 22/171 | 0.004 / 0.118 s | ~1.29 / 2.04 s (8.5) |
| b, w=0.5, N=50 | 0.581 | 0.628 | 0.924 | 0.976 | 0.964 | 1.000 / 1.000 | 4 | sì | 34/34 · 199 · 28 | 22/171 | 0.004 / 0.124 s | ~1.33 / 2.02 s (8.5) |
| b, w=1, N=10 | 0.558 | 0.581 | 0.929 | 0.976 | 0.964 | 1.000 / 1.000 | 4 | sì | 33/33 · 200 · 28 | 19/165 | 0.004 / 0.085 s | ~1.32 / 2.21 s (8.5) |
| b, w=1, N=20 | 0.558 | 0.581 | 0.929 | 0.976 | 0.964 | 1.000 / 1.000 | 4 | sì | 33/33 · 200 · 28 | 19/165 | 0.004 / 0.108 s | ~1.29 / 2.04 s (8.5) |
| b, w=1, N=50 | 0.558 | 0.581 | 0.929 | 0.976 | 0.964 | 1.000 / 1.000 | 4 | sì | 33/33 · 200 · 28 | 19/165 | 0.004 / 0.142 s | ~1.33 / 2.02 s (8.5) |
| a, N=20, coda_colbert 0.02, con elenchi | 0.488 | 0.512 | 0.910 | 0.952 | 0.964 | 1.000 / 1.000 | 4 | sì | 27/27 · 195 · 27 | 12/147 | 0.005 / 0.085 s | ~1.29 / 2.04 s (8.5) |
| b, w=0.5, N=10, con elenchi | 0.581 | 0.628 | 0.924 | 0.976 | 0.964 | 1.000 / 1.000 | 4 | sì | 34/34 · 199 · 28 | 22/171 | 0.004 / 0.125 s | ~1.32 / 2.21 s (8.5) |
| b, w=0.5, N=10, coda 0,2 | 0.581 | 0.628 | 0.924 | 0.976 | 0.964 | 1.000 / 1.000 | 4 | sì | 35/35 · 204 · 28 | 32/206 | 0.004 / 0.114 s | ~1.32 / 2.21 s (8.5) |
| b, w=0.5, N=10, coda 0.15 (0,1 sulla scala della somma) | 0.581 | 0.628 | 0.924 | 0.976 | 0.964 | 1.000 / 1.000 | 4 | sì | 35/35 · 204 · 28 | 27/192 | 0.004 / 0.102 s | ~1.32 / 2.21 s (8.5) |

Vincente secondo §13.7 (R@1 ufficiale più alto fra quelle che rispettano i criteri; a parità più veloce e più semplice): **senza ColBERT (memoria = Qdrant)**. Tutte le varianti ColBERT rispettano i criteri §13.7 per ColBERT (R@1 dei refusi 0,910–0,929 contro 0,871, respinte invariate); le colpite a k = 5 sono solo informative (il vincolo sulle colpite vale per la coda più severa). La variante a abbassa R@1 ufficiale; la b con w = 0,3/0,5 lo lascia uguale (0,581/0,628) e alza i refusi (0,871 → 0,919/0,924), ma fa uscire dai primi 5 alcune risposte giuste: a parità di R@1 ufficiale perde allo spareggio (p95 0,08–0,13 s contro 0,07 s, più la codifica della query ColBERT, e più complessa), quindi ColBERT resta spento. *Riassunto corretto a mano il 2026-12-06 (giro di correzioni finale) dai numeri di questo stesso run: i criteri del primo giro applicavano a ColBERT anche il vincolo sulle colpite. Le righe di controllo (con elenchi, coda 0,2, coda 0,15) sono state calcolate sulle migliori scelte con lo spareggio di allora (a: N=20, coda 0,02; b: w=0,5, N=10); con lo spareggio corretto (p95 al centesimo prima dei refusi) la migliore b sarebbe w=0,3, N=10, per pochi millesimi di p95, rumore. Per lo stesso motivo la frase "Migliore variante a/b" è scritta a mano e la sezione «Domande che cambiano» resta quella di w = 0,5 (con lo script corretto sarebbe di w = 0,3).*

### ufficiale, domanda grezza (59 domande)

| configurazione | R@1 | MRR (k=5) | colpite (k=5) | negative | respinte | risultati medi (k auto) | con atteso (k auto) | fuori tema (k auto, quanti 3) |
|---|---|---|---|---|---|---|---|---|
| memoria (default) | 0.581 | 0.684 | 36/43 | 13/16 | 0 | 2.33 | 35/43 | 15/83 |
| qdrant (default) | 0.581 | 0.684 | 36/43 | 13/16 | 0 | 2.33 | 35/43 | 15/83 |
| a, N=10, coda_colbert 0.02 | 0.512 | 0.597 | 30/43 | 13/16 | 0 | 1.88 | 30/43 | 13/68 |
| a, N=10, coda_colbert 0.05 | 0.512 | 0.627 | 34/43 | 13/16 | 0 | 2.26 | 32/43 | 21/80 |
| a, N=10, coda_colbert 0.1 | 0.512 | 0.627 | 34/43 | 13/16 | 0 | 2.49 | 32/43 | 23/87 |
| a, N=20, coda_colbert 0.02 | 0.512 | 0.597 | 30/43 | 13/16 | 0 | 1.93 | 30/43 | 14/70 |
| a, N=20, coda_colbert 0.05 | 0.512 | 0.622 | 33/43 | 13/16 | 0 | 2.26 | 32/43 | 20/80 |
| a, N=20, coda_colbert 0.1 | 0.512 | 0.622 | 33/43 | 13/16 | 0 | 2.49 | 32/43 | 21/87 |
| a, N=50, coda_colbert 0.02 | 0.512 | 0.597 | 30/43 | 13/16 | 0 | 1.95 | 30/43 | 15/71 |
| a, N=50, coda_colbert 0.05 | 0.512 | 0.622 | 33/43 | 13/16 | 0 | 2.26 | 32/43 | 20/80 |
| a, N=50, coda_colbert 0.1 | 0.512 | 0.622 | 33/43 | 13/16 | 0 | 2.49 | 32/43 | 21/87 |
| b, w=0.3, N=10 | 0.581 | 0.675 | 35/43 | 13/16 | 0 | 2.26 | 34/43 | 15/81 |
| b, w=0.3, N=20 | 0.581 | 0.675 | 35/43 | 13/16 | 0 | 2.26 | 34/43 | 15/81 |
| b, w=0.3, N=50 | 0.581 | 0.675 | 35/43 | 13/16 | 0 | 2.26 | 34/43 | 15/81 |
| b, w=0.5, N=10 | 0.581 | 0.671 | 34/43 | 13/16 | 0 | 2.23 | 34/43 | 14/80 |
| b, w=0.5, N=20 | 0.581 | 0.671 | 34/43 | 13/16 | 0 | 2.23 | 34/43 | 14/80 |
| b, w=0.5, N=50 | 0.581 | 0.671 | 34/43 | 13/16 | 0 | 2.23 | 34/43 | 14/80 |
| b, w=1, N=10 | 0.558 | 0.651 | 33/43 | 13/16 | 0 | 2.12 | 33/43 | 13/78 |
| b, w=1, N=20 | 0.558 | 0.651 | 33/43 | 13/16 | 0 | 2.12 | 33/43 | 13/78 |
| b, w=1, N=50 | 0.558 | 0.651 | 33/43 | 13/16 | 0 | 2.12 | 33/43 | 13/78 |
| a, N=20, coda_colbert 0.02, con elenchi | 0.488 | 0.551 | 27/43 | 13/16 | 0 | 1.93 | 26/43 | 14/70 |
| b, w=0.5, N=10, con elenchi | 0.581 | 0.671 | 34/43 | 13/16 | 0 | 2.23 | 34/43 | 14/80 |
| b, w=0.5, N=10, coda 0,2 | 0.581 | 0.682 | 35/43 | 13/16 | 0 | 2.44 | 35/43 | 16/85 |
| b, w=0.5, N=10, coda 0.15 (0,1 sulla scala della somma) | 0.581 | 0.682 | 35/43 | 13/16 | 0 | 2.42 | 35/43 | 16/85 |

### ufficiale, con i filtri (59 domande)

| configurazione | R@1 | MRR (k=5) | colpite (k=5) | negative | respinte | risultati medi (k auto) | con atteso (k auto) | fuori tema (k auto, quanti 3) |
|---|---|---|---|---|---|---|---|---|
| memoria (default) | 0.628 | 0.707 | 35/43 | 14/16 | 1 | 2.28 | 34/43 | 14/81 |
| qdrant (default) | 0.628 | 0.707 | 35/43 | 14/16 | 1 | 2.28 | 34/43 | 14/81 |
| a, N=10, coda_colbert 0.02 | 0.535 | 0.609 | 30/43 | 14/16 | 1 | 1.72 | 30/43 | 9/61 |
| a, N=10, coda_colbert 0.05 | 0.535 | 0.640 | 34/43 | 14/16 | 1 | 2.14 | 32/43 | 17/75 |
| a, N=10, coda_colbert 0.1 | 0.535 | 0.640 | 34/43 | 14/16 | 1 | 2.40 | 32/43 | 19/83 |
| a, N=20, coda_colbert 0.02 | 0.535 | 0.609 | 30/43 | 14/16 | 1 | 1.72 | 30/43 | 8/61 |
| a, N=20, coda_colbert 0.05 | 0.535 | 0.638 | 34/43 | 14/16 | 1 | 2.14 | 32/43 | 16/75 |
| a, N=20, coda_colbert 0.1 | 0.535 | 0.638 | 34/43 | 14/16 | 1 | 2.40 | 32/43 | 17/83 |
| a, N=50, coda_colbert 0.02 | 0.535 | 0.609 | 30/43 | 14/16 | 1 | 1.74 | 30/43 | 9/62 |
| a, N=50, coda_colbert 0.05 | 0.535 | 0.638 | 34/43 | 14/16 | 1 | 2.14 | 32/43 | 16/75 |
| a, N=50, coda_colbert 0.1 | 0.535 | 0.638 | 34/43 | 14/16 | 1 | 2.40 | 32/43 | 17/83 |
| b, w=0.3, N=10 | 0.628 | 0.698 | 34/43 | 14/16 | 1 | 2.19 | 34/43 | 14/78 |
| b, w=0.3, N=20 | 0.628 | 0.698 | 34/43 | 14/16 | 1 | 2.19 | 34/43 | 14/78 |
| b, w=0.3, N=50 | 0.628 | 0.698 | 34/43 | 14/16 | 1 | 2.19 | 34/43 | 14/78 |
| b, w=0.5, N=10 | 0.628 | 0.698 | 34/43 | 14/16 | 1 | 2.12 | 34/43 | 13/75 |
| b, w=0.5, N=20 | 0.628 | 0.698 | 34/43 | 14/16 | 1 | 2.12 | 34/43 | 13/75 |
| b, w=0.5, N=50 | 0.628 | 0.698 | 34/43 | 14/16 | 1 | 2.12 | 34/43 | 13/75 |
| b, w=1, N=10 | 0.581 | 0.667 | 33/43 | 14/16 | 1 | 2.00 | 33/43 | 12/73 |
| b, w=1, N=20 | 0.581 | 0.667 | 33/43 | 14/16 | 1 | 2.00 | 33/43 | 12/73 |
| b, w=1, N=50 | 0.581 | 0.667 | 33/43 | 14/16 | 1 | 2.00 | 33/43 | 12/73 |
| a, N=20, coda_colbert 0.02, con elenchi | 0.512 | 0.563 | 27/43 | 14/16 | 1 | 1.72 | 26/43 | 8/61 |
| b, w=0.5, N=10, con elenchi | 0.628 | 0.698 | 34/43 | 14/16 | 1 | 2.12 | 34/43 | 13/75 |
| b, w=0.5, N=10, coda 0,2 | 0.628 | 0.709 | 35/43 | 14/16 | 1 | 2.37 | 35/43 | 15/82 |
| b, w=0.5, N=10, coda 0.15 (0,1 sulla scala della somma) | 0.628 | 0.709 | 35/43 | 14/16 | 1 | 2.35 | 35/43 | 15/82 |

### bozza 2 (50 domande)

| configurazione | R@1 | MRR (k=5) | colpite (k=5) | negative | respinte | risultati medi (k auto) | con atteso (k auto) | fuori tema (k auto, quanti 3) |
|---|---|---|---|---|---|---|---|---|
| memoria (default) | 0.929 | 0.964 | 42/42 | 8/8 | 0 | 1.55 | 42/42 | 5/47 |
| qdrant (default) | 0.929 | 0.964 | 42/42 | 8/8 | 0 | 1.55 | 42/42 | 5/47 |
| a, N=10, coda_colbert 0.02 | 0.952 | 0.964 | 41/42 | 8/8 | 0 | 1.24 | 41/42 | 2/36 |
| a, N=10, coda_colbert 0.05 | 0.952 | 0.964 | 41/42 | 8/8 | 0 | 1.50 | 41/42 | 6/46 |
| a, N=10, coda_colbert 0.1 | 0.952 | 0.976 | 42/42 | 8/8 | 0 | 1.74 | 42/42 | 8/55 |
| a, N=20, coda_colbert 0.02 | 0.952 | 0.964 | 41/42 | 8/8 | 0 | 1.24 | 41/42 | 2/36 |
| a, N=20, coda_colbert 0.05 | 0.952 | 0.964 | 41/42 | 8/8 | 0 | 1.50 | 41/42 | 5/46 |
| a, N=20, coda_colbert 0.1 | 0.952 | 0.976 | 42/42 | 8/8 | 0 | 1.74 | 42/42 | 7/55 |
| a, N=50, coda_colbert 0.02 | 0.952 | 0.964 | 41/42 | 8/8 | 0 | 1.24 | 41/42 | 2/36 |
| a, N=50, coda_colbert 0.05 | 0.952 | 0.964 | 41/42 | 8/8 | 0 | 1.50 | 41/42 | 5/46 |
| a, N=50, coda_colbert 0.1 | 0.952 | 0.976 | 42/42 | 8/8 | 0 | 1.74 | 42/42 | 7/55 |
| b, w=0.3, N=10 | 0.976 | 0.976 | 41/42 | 8/8 | 0 | 1.45 | 41/42 | 6/44 |
| b, w=0.3, N=20 | 0.976 | 0.976 | 41/42 | 8/8 | 0 | 1.45 | 41/42 | 6/44 |
| b, w=0.3, N=50 | 0.976 | 0.976 | 41/42 | 8/8 | 0 | 1.45 | 41/42 | 6/44 |
| b, w=0.5, N=10 | 0.976 | 0.976 | 41/42 | 8/8 | 0 | 1.38 | 41/42 | 6/41 |
| b, w=0.5, N=20 | 0.976 | 0.976 | 41/42 | 8/8 | 0 | 1.38 | 41/42 | 6/41 |
| b, w=0.5, N=50 | 0.976 | 0.976 | 41/42 | 8/8 | 0 | 1.38 | 41/42 | 6/41 |
| b, w=1, N=10 | 0.976 | 0.976 | 41/42 | 8/8 | 0 | 1.33 | 41/42 | 5/40 |
| b, w=1, N=20 | 0.976 | 0.976 | 41/42 | 8/8 | 0 | 1.33 | 41/42 | 5/40 |
| b, w=1, N=50 | 0.976 | 0.976 | 41/42 | 8/8 | 0 | 1.33 | 41/42 | 5/40 |
| a, N=20, coda_colbert 0.02, con elenchi | 0.952 | 0.964 | 41/42 | 8/8 | 0 | 1.24 | 41/42 | 2/36 |
| b, w=0.5, N=10, con elenchi | 0.976 | 0.976 | 41/42 | 8/8 | 0 | 1.38 | 41/42 | 6/41 |
| b, w=0.5, N=10, coda 0,2 | 0.976 | 0.988 | 42/42 | 8/8 | 0 | 1.76 | 42/42 | 8/55 |
| b, w=0.5, N=10, coda 0.15 (0,1 sulla scala della somma) | 0.976 | 0.988 | 42/42 | 8/8 | 0 | 1.60 | 42/42 | 7/49 |

### bozza 2 con refusi (210 domande)

| configurazione | R@1 | MRR (k=5) | colpite (k=5) | negative | respinte | risultati medi (k auto) | con atteso (k auto) | fuori tema (k auto, quanti 3) |
|---|---|---|---|---|---|---|---|---|
| memoria (default) | 0.871 | 0.920 | 205/210 | 0/0 | 3 | 1.60 | 202/210 | 33/242 |
| qdrant (default) | 0.871 | 0.920 | 205/210 | 0/0 | 3 | 1.60 | 202/210 | 33/242 |
| a, N=10, coda_colbert 0.02 | 0.910 | 0.917 | 194/210 | 0/0 | 3 | 1.24 | 194/210 | 21/180 |
| a, N=10, coda_colbert 0.05 | 0.910 | 0.924 | 199/210 | 0/0 | 3 | 1.53 | 196/210 | 39/229 |
| a, N=10, coda_colbert 0.1 | 0.910 | 0.937 | 205/210 | 0/0 | 3 | 1.76 | 201/210 | 46/273 |
| a, N=20, coda_colbert 0.02 | 0.910 | 0.919 | 195/210 | 0/0 | 3 | 1.25 | 195/210 | 21/181 |
| a, N=20, coda_colbert 0.05 | 0.910 | 0.924 | 198/210 | 0/0 | 3 | 1.53 | 197/210 | 36/229 |
| a, N=20, coda_colbert 0.1 | 0.910 | 0.937 | 204/210 | 0/0 | 3 | 1.76 | 202/210 | 43/273 |
| a, N=50, coda_colbert 0.02 | 0.910 | 0.919 | 195/210 | 0/0 | 3 | 1.25 | 195/210 | 21/181 |
| a, N=50, coda_colbert 0.05 | 0.910 | 0.924 | 198/210 | 0/0 | 3 | 1.53 | 197/210 | 36/230 |
| a, N=50, coda_colbert 0.1 | 0.910 | 0.936 | 203/210 | 0/0 | 3 | 1.76 | 202/210 | 43/273 |
| b, w=0.3, N=10 | 0.919 | 0.931 | 199/210 | 0/0 | 3 | 1.48 | 198/210 | 36/220 |
| b, w=0.3, N=20 | 0.919 | 0.931 | 199/210 | 0/0 | 3 | 1.48 | 198/210 | 36/220 |
| b, w=0.3, N=50 | 0.919 | 0.931 | 199/210 | 0/0 | 3 | 1.48 | 198/210 | 36/220 |
| b, w=0.5, N=10 | 0.924 | 0.933 | 199/210 | 0/0 | 3 | 1.43 | 198/210 | 36/211 |
| b, w=0.5, N=20 | 0.924 | 0.933 | 199/210 | 0/0 | 3 | 1.43 | 198/210 | 36/211 |
| b, w=0.5, N=50 | 0.924 | 0.933 | 199/210 | 0/0 | 3 | 1.43 | 198/210 | 36/211 |
| b, w=1, N=10 | 0.929 | 0.937 | 200/210 | 0/0 | 3 | 1.38 | 197/210 | 35/207 |
| b, w=1, N=20 | 0.929 | 0.937 | 200/210 | 0/0 | 3 | 1.38 | 197/210 | 34/207 |
| b, w=1, N=50 | 0.929 | 0.937 | 200/210 | 0/0 | 3 | 1.38 | 197/210 | 34/207 |
| a, N=20, coda_colbert 0.02, con elenchi | 0.910 | 0.919 | 195/210 | 0/0 | 3 | 1.25 | 195/210 | 21/181 |
| b, w=0.5, N=10, con elenchi | 0.924 | 0.933 | 199/210 | 0/0 | 3 | 1.43 | 198/210 | 36/211 |
| b, w=0.5, N=10, coda 0,2 | 0.924 | 0.945 | 204/210 | 0/0 | 3 | 1.79 | 203/210 | 44/275 |
| b, w=0.5, N=10, coda 0.15 (0,1 sulla scala della somma) | 0.924 | 0.945 | 204/210 | 0/0 | 3 | 1.63 | 203/210 | 38/247 |

### conversazioni (30 domande)

| configurazione | R@1 | MRR (k=5) | colpite (k=5) | negative | respinte | risultati medi (k auto) | con atteso (k auto) | fuori tema (k auto, quanti 3) |
|---|---|---|---|---|---|---|---|---|
| memoria (default) | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.32 | 28/28 | 1/27 |
| qdrant (default) | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.32 | 28/28 | 1/27 |
| a, N=10, coda_colbert 0.02 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.21 | 28/28 | 1/24 |
| a, N=10, coda_colbert 0.05 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.32 | 28/28 | 2/27 |
| a, N=10, coda_colbert 0.1 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.46 | 28/28 | 3/31 |
| a, N=20, coda_colbert 0.02 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.21 | 28/28 | 1/24 |
| a, N=20, coda_colbert 0.05 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.32 | 28/28 | 2/27 |
| a, N=20, coda_colbert 0.1 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.46 | 28/28 | 3/31 |
| a, N=50, coda_colbert 0.02 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.21 | 28/28 | 1/24 |
| a, N=50, coda_colbert 0.05 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.32 | 28/28 | 2/27 |
| a, N=50, coda_colbert 0.1 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.46 | 28/28 | 3/31 |
| b, w=0.3, N=10 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.25 | 28/28 | 1/25 |
| b, w=0.3, N=20 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.25 | 28/28 | 1/25 |
| b, w=0.3, N=50 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.25 | 28/28 | 1/25 |
| b, w=0.5, N=10 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.25 | 28/28 | 1/25 |
| b, w=0.5, N=20 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.25 | 28/28 | 1/25 |
| b, w=0.5, N=50 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.25 | 28/28 | 1/25 |
| b, w=1, N=10 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.21 | 28/28 | 1/24 |
| b, w=1, N=20 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.21 | 28/28 | 1/24 |
| b, w=1, N=50 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.21 | 28/28 | 1/24 |
| a, N=20, coda_colbert 0.02, con elenchi | 0.964 | 0.964 | 27/28 | 2/2 | 0 | 1.21 | 27/28 | 1/24 |
| b, w=0.5, N=10, con elenchi | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.25 | 28/28 | 1/25 |
| b, w=0.5, N=10, coda 0,2 | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.50 | 28/28 | 3/32 |
| b, w=0.5, N=10, coda 0.15 (0,1 sulla scala della somma) | 0.964 | 0.982 | 28/28 | 2/2 | 0 | 1.29 | 28/28 | 1/26 |

### luogo nel testo invece che nel filtro (74 domande)

| configurazione | R@1 | MRR (k=5) | colpite (k=5) | negative | respinte | risultati medi (k auto) | con atteso (k auto) | fuori tema (k auto, quanti 3) |
|---|---|---|---|---|---|---|---|---|
| memoria (default) | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.41 | 61/61 | – |
| qdrant (default) | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.41 | 61/61 | – |
| a, N=10, coda_colbert 0.02 | 0.934 | 0.955 | 60/61 | 13/13 | 0 | 1.26 | 59/61 | – |
| a, N=10, coda_colbert 0.05 | 0.934 | 0.959 | 61/61 | 13/13 | 0 | 1.39 | 59/61 | – |
| a, N=10, coda_colbert 0.1 | 0.934 | 0.959 | 61/61 | 13/13 | 0 | 1.48 | 59/61 | – |
| a, N=20, coda_colbert 0.02 | 0.934 | 0.955 | 60/61 | 13/13 | 0 | 1.26 | 59/61 | – |
| a, N=20, coda_colbert 0.05 | 0.934 | 0.959 | 61/61 | 13/13 | 0 | 1.39 | 59/61 | – |
| a, N=20, coda_colbert 0.1 | 0.934 | 0.959 | 61/61 | 13/13 | 0 | 1.48 | 59/61 | – |
| a, N=50, coda_colbert 0.02 | 0.934 | 0.955 | 60/61 | 13/13 | 0 | 1.26 | 59/61 | – |
| a, N=50, coda_colbert 0.05 | 0.934 | 0.959 | 61/61 | 13/13 | 0 | 1.39 | 59/61 | – |
| a, N=50, coda_colbert 0.1 | 0.934 | 0.959 | 61/61 | 13/13 | 0 | 1.48 | 59/61 | – |
| b, w=0.3, N=10 | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.36 | 61/61 | – |
| b, w=0.3, N=20 | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.36 | 61/61 | – |
| b, w=0.3, N=50 | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.36 | 61/61 | – |
| b, w=0.5, N=10 | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.36 | 61/61 | – |
| b, w=0.5, N=20 | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.36 | 61/61 | – |
| b, w=0.5, N=50 | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.36 | 61/61 | – |
| b, w=1, N=10 | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.33 | 61/61 | – |
| b, w=1, N=20 | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.33 | 61/61 | – |
| b, w=1, N=50 | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.33 | 61/61 | – |
| a, N=20, coda_colbert 0.02, con elenchi | 0.951 | 0.955 | 59/61 | 13/13 | 0 | 1.26 | 58/61 | – |
| b, w=0.5, N=10, con elenchi | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.36 | 61/61 | – |
| b, w=0.5, N=10, coda 0,2 | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.51 | 61/61 | – |
| b, w=0.5, N=10, coda 0.15 (0,1 sulla scala della somma) | 0.951 | 0.973 | 61/61 | 13/13 | 0 | 1.38 | 61/61 | – |

### scheda 5 (20 domande)

| configurazione | R@1 | MRR (k=5) | colpite (k=5) | negative | respinte | risultati medi (k auto) | con atteso (k auto) | fuori tema (k auto, quanti 3) |
|---|---|---|---|---|---|---|---|---|
| memoria (default) | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| qdrant (default) | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| a, N=10, coda_colbert 0.02 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.27 | 15/15 | 0/15 |
| a, N=10, coda_colbert 0.05 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| a, N=10, coda_colbert 0.1 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.67 | 15/15 | 3/21 |
| a, N=20, coda_colbert 0.02 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.27 | 15/15 | 0/15 |
| a, N=20, coda_colbert 0.05 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| a, N=20, coda_colbert 0.1 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.67 | 15/15 | 3/21 |
| a, N=50, coda_colbert 0.02 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.27 | 15/15 | 0/15 |
| a, N=50, coda_colbert 0.05 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| a, N=50, coda_colbert 0.1 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.67 | 15/15 | 3/21 |
| b, w=0.3, N=10 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| b, w=0.3, N=20 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| b, w=0.3, N=50 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| b, w=0.5, N=10 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| b, w=0.5, N=20 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| b, w=0.5, N=50 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| b, w=1, N=10 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| b, w=1, N=20 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| b, w=1, N=50 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| a, N=20, coda_colbert 0.02, con elenchi | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.27 | 15/15 | 0/15 |
| b, w=0.5, N=10, con elenchi | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 1/17 |
| b, w=0.5, N=10, coda 0,2 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.53 | 15/15 | 2/19 |
| b, w=0.5, N=10, coda 0.15 (0,1 sulla scala della somma) | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.47 | 15/15 | 1/18 |

### scheda 6 (20 domande)

| configurazione | R@1 | MRR (k=5) | colpite (k=5) | negative | respinte | risultati medi (k auto) | con atteso (k auto) | fuori tema (k auto, quanti 3) |
|---|---|---|---|---|---|---|---|---|
| memoria (default) | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 2/16 |
| qdrant (default) | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.40 | 15/15 | 2/16 |
| a, N=10, coda_colbert 0.02 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.07 | 15/15 | 1/11 |
| a, N=10, coda_colbert 0.05 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.13 | 15/15 | 2/12 |
| a, N=10, coda_colbert 0.1 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.53 | 15/15 | 3/18 |
| a, N=20, coda_colbert 0.02 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.07 | 15/15 | 1/11 |
| a, N=20, coda_colbert 0.05 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.13 | 15/15 | 2/12 |
| a, N=20, coda_colbert 0.1 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.53 | 15/15 | 2/18 |
| a, N=50, coda_colbert 0.02 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.07 | 15/15 | 1/11 |
| a, N=50, coda_colbert 0.05 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.13 | 15/15 | 2/12 |
| a, N=50, coda_colbert 0.1 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.53 | 15/15 | 2/18 |
| b, w=0.3, N=10 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.33 | 15/15 | 2/15 |
| b, w=0.3, N=20 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.33 | 15/15 | 2/15 |
| b, w=0.3, N=50 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.33 | 15/15 | 2/15 |
| b, w=0.5, N=10 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.20 | 15/15 | 1/13 |
| b, w=0.5, N=20 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.20 | 15/15 | 1/13 |
| b, w=0.5, N=50 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.20 | 15/15 | 1/13 |
| b, w=1, N=10 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.07 | 15/15 | 0/11 |
| b, w=1, N=20 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.07 | 15/15 | 0/11 |
| b, w=1, N=50 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.07 | 15/15 | 0/11 |
| a, N=20, coda_colbert 0.02, con elenchi | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.07 | 15/15 | 1/11 |
| b, w=0.5, N=10, con elenchi | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.20 | 15/15 | 1/13 |
| b, w=0.5, N=10, coda 0,2 | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.53 | 15/15 | 4/18 |
| b, w=0.5, N=10, coda 0.15 (0,1 sulla scala della somma) | 1.000 | 1.000 | 15/15 | 5/5 | 0 | 1.47 | 15/15 | 3/17 |

### Domande che cambiano con «a, N=20, coda_colbert 0.02» rispetto al default

- ufficiale, domanda grezza / q05 perde il primo posto: Cividale pioggia
- ufficiale, domanda grezza / q16 perde il primo posto: caffè storici Trieste
- ufficiale, domanda grezza / q28 perde il primo posto: A dicembre vorrei vedere qualche festa tradizionale in montagna, tipo i Krampus o i mercatini di Natale.
- ufficiale, domanda grezza / q33 perde il primo posto: c'è un museo sulla prima guerra mondiale?
- ufficiale, domanda grezza / q47 perde il primo posto: posti per bambini tipo zoo, acquari o parchi divertimento
- ufficiale, domanda grezza / q10 guadagna il primo posto: Mia figlia ha 8 anni e adora gli animali e le giostre. Dove posso portarla in Friuli d'estate per una giornata diversa dal solito?
- ufficiale, domanda grezza / q36 guadagna il primo posto: voglio mangiare pesce in laguna
- ufficiale, domanda grezza / q05 esce dai primi 5: Cividale pioggia
- ufficiale, domanda grezza / q30 esce dai primi 5: spiaggia vicino a Trieste
- ufficiale, domanda grezza / q38 esce dai primi 5: frico
- ufficiale, domanda grezza / q46 esce dai primi 5: Arriviamo a Trieste in treno venerdì sera e ripartiamo domenica pomeriggio. Non abbiamo la macchina: cosa possiamo vedere in città e nei dintorni con i mezzi pubblici, tipo il castello di Miramare o il tram di Opicina?
- ufficiale, domanda grezza / q47 esce dai primi 5: posti per bambini tipo zoo, acquari o parchi divertimento
- ufficiale, domanda grezza / q50 esce dai primi 5: Mi piacciono i bianchi friulani, tipo Friulano e Ribolla gialla: c'è qualche occasione per assaggiarli in cantina?
- ufficiale, con i filtri / q05 perde il primo posto: Cividale pioggia
- ufficiale, con i filtri / q28 perde il primo posto: A dicembre vorrei vedere qualche festa tradizionale in montagna, tipo i Krampus o i mercatini di Natale.
- ufficiale, con i filtri / q30 perde il primo posto: spiaggia vicino a Trieste
- ufficiale, con i filtri / q33 perde il primo posto: c'è un museo sulla prima guerra mondiale?
- ufficiale, con i filtri / q47 perde il primo posto: posti per bambini tipo zoo, acquari o parchi divertimento
- ufficiale, con i filtri / q10 guadagna il primo posto: Mia figlia ha 8 anni e adora gli animali e le giostre. Dove posso portarla in Friuli d'estate per una giornata diversa dal solito?
- ufficiale, con i filtri / q05 esce dai primi 5: Cividale pioggia
- ufficiale, con i filtri / q30 esce dai primi 5: spiaggia vicino a Trieste
- ufficiale, con i filtri / q38 esce dai primi 5: frico
- ufficiale, con i filtri / q47 esce dai primi 5: posti per bambini tipo zoo, acquari o parchi divertimento
- ufficiale, con i filtri / q50 esce dai primi 5: Mi piacciono i bianchi friulani, tipo Friulano e Ribolla gialla: c'è qualche occasione per assaggiarli in cantina?
- bozza 2 / b29 perde il primo posto: dolce friulano ripieno di noci e uvetta
- bozza 2 / b24 guadagna il primo posto: dove vedere tanti presepi nel periodo di Natale
- bozza 2 / b36 guadagna il primo posto: Da Salisburgo vorrei scendere in bici fino al mare: esiste una ciclabile?
- bozza 2 / b32 esce dai primi 5: birra artigianale di montagna
- bozza 2 con refusi / b29/1 perde il primo posto: dolce friulano ripieno di noic e uveta
- bozza 2 con refusi / b29/3 perde il primo posto: doce friulano ripieeno di ncoi e uvteta
- bozza 2 con refusi / b24/1 guadagna il primo posto: doev vederre tanti persepi nel periodo di Natale
- bozza 2 con refusi / b24/2 guadagna il primo posto: dove veddere tanti presepi nel periodo di Natale
- bozza 2 con refusi / b24/3 guadagna il primo posto: dovve vedere tanti prresepi nel periodo di Natlae
- bozza 2 con refusi / b24/4 guadagna il primo posto: dove vedeere tanti presepi nel perodo di Nataale
- bozza 2 con refusi / b24/5 guadagna il primo posto: dve vedre tantti prseepi nel periodo di Natale
- bozza 2 con refusi / b36/1 guadagna il primo posto: Da Salisbrgo voorrei sccendere in bici fino al mare: eiste una ciclabile?
- bozza 2 con refusi / b36/2 guadagna il primo posto: Da Salisburgo vorrrei sceendere in bici fiino al mare: esiste una ciclabile?
- bozza 2 con refusi / b36/3 guadagna il primo posto: Da Slisburgo vorrei scendere in bcii finno al mare: esiste una ciclabile?
- bozza 2 con refusi / b36/4 guadagna il primo posto: Da Salisburgo vorrei scendeer in bici fnio al mare: esiste una ciclabile?
- bozza 2 con refusi / b36/5 guadagna il primo posto: Da Salisburgo vorei scendere in bici fio al mare: esiste una ciclabile?
- bozza 2 con refusi / b13/5 esce dai primi 5: un faaro da visitare sul mre
- bozza 2 con refusi / b17/3 esce dai primi 5: Doe si stuia l'arte del mosaico?
- bozza 2 con refusi / b17/4 esce dai primi 5: Dove si stdia l'arte del mosaico?
- bozza 2 con refusi / b29/3 esce dai primi 5: doce friulano ripieeno di ncoi e uvteta
- bozza 2 con refusi / b29/5 esce dai primi 5: dolce friulaano ripino di noci e uvetat
- bozza 2 con refusi / b32/1 esce dai primi 5: birrra artigianale di montagna
- bozza 2 con refusi / b32/2 esce dai primi 5: birra artigianale di montaggna
- bozza 2 con refusi / b32/3 esce dai primi 5: birra artiganale di montagna
- bozza 2 con refusi / b32/4 esce dai primi 5: birra artigianale di montagna
- bozza 2 con refusi / b32/5 esce dai primi 5: brira artigianale di montanga
- luogo nel testo invece che nel filtro / d5.5 perde il primo posto: castello a Duino
- luogo nel testo invece che nel filtro / n36 esce dai primi 5: dove compro il prosciutto a San Daniele

### Domande che cambiano con «b, w=0.5, N=10» rispetto al default

- ufficiale, domanda grezza / q34 esce dai primi 5: numero di telefono del rifugio Zacchi
- ufficiale, domanda grezza / q46 esce dai primi 5: Arriviamo a Trieste in treno venerdì sera e ripartiamo domenica pomeriggio. Non abbiamo la macchina: cosa possiamo vedere in città e nei dintorni con i mezzi pubblici, tipo il castello di Miramare o il tram di Opicina?
- ufficiale, con i filtri / q34 esce dai primi 5: numero di telefono del rifugio Zacchi
- bozza 2 / b24 guadagna il primo posto: dove vedere tanti presepi nel periodo di Natale
- bozza 2 / b36 guadagna il primo posto: Da Salisburgo vorrei scendere in bici fino al mare: esiste una ciclabile?
- bozza 2 / b32 esce dai primi 5: birra artigianale di montagna
- bozza 2 con refusi / b15/2 guadagna il primo posto: la cascata che si fora solo quando piovve tanto
- bozza 2 con refusi / b24/1 guadagna il primo posto: doev vederre tanti persepi nel periodo di Natale
- bozza 2 con refusi / b24/2 guadagna il primo posto: dove veddere tanti presepi nel periodo di Natale
- bozza 2 con refusi / b24/3 guadagna il primo posto: dovve vedere tanti prresepi nel periodo di Natlae
- bozza 2 con refusi / b24/4 guadagna il primo posto: dove vedeere tanti presepi nel perodo di Nataale
- bozza 2 con refusi / b24/5 guadagna il primo posto: dve vedre tantti prseepi nel periodo di Natale
- bozza 2 con refusi / b36/1 guadagna il primo posto: Da Salisbrgo voorrei sccendere in bici fino al mare: eiste una ciclabile?
- bozza 2 con refusi / b36/2 guadagna il primo posto: Da Salisburgo vorrrei sceendere in bici fiino al mare: esiste una ciclabile?
- bozza 2 con refusi / b36/3 guadagna il primo posto: Da Slisburgo vorrei scendere in bcii finno al mare: esiste una ciclabile?
- bozza 2 con refusi / b36/4 guadagna il primo posto: Da Salisburgo vorrei scendeer in bici fnio al mare: esiste una ciclabile?
- bozza 2 con refusi / b36/5 guadagna il primo posto: Da Salisburgo vorei scendere in bici fio al mare: esiste una ciclabile?
- bozza 2 con refusi / b17/3 esce dai primi 5: Doe si stuia l'arte del mosaico?
- bozza 2 con refusi / b32/1 esce dai primi 5: birrra artigianale di montagna
- bozza 2 con refusi / b32/2 esce dai primi 5: birra artigianale di montaggna
- bozza 2 con refusi / b32/3 esce dai primi 5: birra artiganale di montagna
- bozza 2 con refusi / b32/4 esce dai primi 5: birra artigianale di montagna
- bozza 2 con refusi / b32/5 esce dai primi 5: brira artigianale di montanga

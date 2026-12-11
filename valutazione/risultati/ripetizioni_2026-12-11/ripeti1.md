# Batteria dell'integrazione (Task 10.8)

Generato da `valutazione/batteria_integrazione.py` il 2026-12-11T19:27:28 contro http://localhost:8001. Casi eseguiti: 5 su 47.

## Totali

- Casi ok: **3/5**; turni ok: **7/9**
- Omonimi esteri (nessun errore ammesso): **1/1** ok
- Tempo per turno: mediana 3.3 min, p95 9.9 min, massimo 9.9 min; tempo totale 36.0 min

## Per categoria

| categoria | casi ok | turni ok | mediana per turno |
|---|---|---|---|
| scritte_male | 1/1 | 1/1 | 2.7 min |
| conversazione | 0/1 | 1/2 | 4.6 min |
| omonimi_esteri | 1/1 | 1/1 | 3.1 min |
| combinati | 0/1 | 0/1 | 9.9 min |
| catena | 1/1 | 4/4 | 2.9 min |

## Casi

| caso | categoria | esito | turni ok | secondi |
|---|---|---|---|---|
| m03-barcolana-refusi | scritte_male | ok | 1/1 | 162 |
| c01-bordano-farfalle | conversazione | **ko** | 1/2 | 553 |
| o05-moggio-austria | omonimi_esteri | ok | 1/1 | 188 |
| g01-cividale-pioggia | combinati | **ko** | 0/1 | 591 |
| t01-sauris-treno-poi-fuori-tema | catena | ok | 4/4 | 666 |

## Dettagli dei ko

### c01-bordano-farfalle (conversazione; da conversazioni.yaml c1)

1. **ko** (200 s) — «Dove posso vedere farfalle vive?»
   - motivo: nessuna fonte di ['Bordano'] (fonti: Trieste#Cosa_fare#3)
   - strumenti: cerca_luoghi {"query": "Dove vedere farfalle vive", "localita": null, "sezione": "Cosa fare", "k": 5} → ok
   - fonti: Trieste#Cosa_fare#3
   - risposta: La risposta fornita dai passaggi non include informazioni su dove osservare farfalle vive [1]. Potresti specificare una località o un'area del Friuli Venezia Giulia? Ad esempio, alcuni parchi naturali o riserve protette potrebbero essere luoghi adatti per questa attività. Se vuoi, posso cercare ulteriormente in base a una zona precisa.
2. ok (354 s) — «e lì si può anche dormire?»

### g01-cividale-pioggia (combinati; da agente/valutazione/casi.json T3)

1. **ko** (591 s) — «Sabato prevedo di visitare Cividale del Friuli e una seconda località nelle vicinanze: quali soluzioni sono consigliate in caso di pioggia?»
   - motivo: strumento atteso non chiamato: meteo {"argomenti": {"data": ["sabato", "@prossimo:sabato"]}} (chiamate: cerca_luoghi {"query": "cosa fare in caso di pioggia", "localita": "Cividale del Friuli", "sezione": "Cosa fare"}; cerca_luoghi {"query": "attività in caso di pioggia", "localita": "Cividale del Friuli", "sezione": "Dove mangiare"}; cerca_luoghi {"query": "attività in caso di pioggia", "localita": null, "sezione": "Cosa fare"})
   - motivo: strumento atteso non chiamato: distanza {"valori": [["Cividale"]]} (chiamate: cerca_luoghi {"query": "cosa fare in caso di pioggia", "localita": "Cividale del Friuli", "sezione": "Cosa fare"}; cerca_luoghi {"query": "attività in caso di pioggia", "localita": "Cividale del Friuli", "sezione": "Dove mangiare"}; cerca_luoghi {"query": "attività in caso di pioggia", "localita": null, "sezione": "Cosa fare"})
   - motivo: nessuna fonte di ['Cividale del Friuli'] (fonti: Magredi_del_Cellina#Sicurezza#1)
   - strumenti: cerca_luoghi {"query": "cosa fare in caso di pioggia", "localita": "Cividale del Friuli", "sezione": "Cosa fare"} → errore nessun_risultato; cerca_luoghi {"query": "attività in caso di pioggia", "localita": "Cividale del Friuli", "sezione": "Dove mangiare"} → errore nessun_risultato; cerca_luoghi {"query": "attività in caso di pioggia", "localita": null, "sezione": "Cosa fare"} → ok
   - fonti: Magredi_del_Cellina#Sicurezza#1
   - risposta: La guida Wikivoyage non fornisce informazioni specifiche su attività da fare in caso di pioggia a Cividale del Friuli o nelle sue vicinanze [1]. Tuttavia, puoi considerare le seguenti opzioni generali:    1. **Visita musei o luoghi storici** (es. Museo Civico di Cividale, Castello di San Vito) se aperti al pubblico.   2. **Passeggiata in aree coperte** come i giardini del Palazzo Ducale o il Parco Naturale delle Prealpi Giulie.   3. **Esplora mercati locali** (es. Mercato di Cividale) per scoprire prodotti tipici e artigianato.   4. **Assaggi enogastronomici** in ristoranti con menu regionali, come il "Trattoria da Giacomo" o il "Ristorante La Torre".    Per ulteriori dettagli, specifica una…


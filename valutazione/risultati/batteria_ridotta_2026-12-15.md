# Batteria dell'integrazione (Task 10.8)

Generato da `valutazione/batteria_integrazione.py` il 2026-12-15T02:39:49 contro http://localhost:8001. Casi eseguiti: 15 su 53.

## Totali

- Casi ok: **14/15**; turni ok: **22/23**
- Omonimi esteri (nessun errore ammesso): **2/2** ok
- Tempo per turno: mediana 3.0 min, p95 5.0 min, massimo 6.1 min; tempo totale 72.9 min

## Per categoria

| categoria | casi ok | turni ok | mediana per turno |
|---|---|---|---|
| singola | 2/2 | 2/2 | 3.4 min |
| scritte_male | 1/1 | 1/1 | 3.0 min |
| conversazione | 0/1 | 2/3 | 3.1 min |
| catena | 2/2 | 7/7 | 3.9 min |
| fuori_tema | 1/1 | 1/1 | 62 s |
| non_coperta | 1/1 | 1/1 | 3.7 min |
| omonimi_esteri | 2/2 | 2/2 | 2.7 min |
| meteo | 2/2 | 3/3 | 2.3 min |
| distanza | 1/1 | 1/1 | 107 s |
| combinati | 2/2 | 2/2 | 5.4 min |

## Casi

| caso | categoria | esito | turni ok | secondi |
|---|---|---|---|---|
| s02-casa-carnera | singola | ok | 1/1 | 239 |
| s06-vino-carso | singola | ok | 1/1 | 166 |
| m04-trattoria-gorizia | scritte_male | ok | 1/1 | 182 |
| c02-aquileia | conversazione | **ko** | 2/3 | 512 |
| k01-duino-monfalcone-duino | catena | ok | 4/4 | 957 |
| k03-udine-poi-tolmezzo | catena | ok | 3/3 | 528 |
| f01-due-piu-due | fuori_tema | ok | 1/1 | 62 |
| n01-codroipo | non_coperta | ok | 1/1 | 220 |
| o03-ronchi-veneto | omonimi_esteri | ok | 1/1 | 162 |
| w01-meteo-domani-trieste-poi-udine | meteo | ok | 2/2 | 294 |
| w03-meteo-fra-un-mese | meteo | ok | 1/1 | 134 |
| d03-pordenone-sacile | distanza | ok | 1/1 | 107 |
| g01-cividale-pioggia | combinati | ok | 1/1 | 364 |
| g02-gemona-domani | combinati | ok | 1/1 | 288 |
| z02-legnano | omonimi_esteri | ok | 1/1 | 156 |

## Dettagli dei ko

### c02-aquileia (conversazione; da conversazioni_4.yaml e1)

1. ok (184 s) — «dove vedo dei mosaici ad Aquileia?»
2. ok (220 s) — «c'è anche un cimitero romano?»
3. **ko** (109 s) — «e per mangiare pesce?»
   - motivo: strumento atteso non chiamato: cerca_luoghi {"argomenti": {"localita": ["Aquileia"]}} (chiamate: nessuna)
   - motivo: nessuna delle parole attese nella risposta: ['Corallo']
   - motivo: nessuna fonte di ['Aquileia'] (fonti: nessuna)
   - strumenti: nessuno
   - fonti: nessuna
   - risposta: A Aquileia ci sono diversi posti dove si può gustare pesce fresco o cucinato in modo tradizionale. Ecco alcune opzioni:  1. **Ristorante Da Enzo** ([F])      Specializzato in piatti di mare e pesce della zona, con menu che includono frutti di mare e pesci locali come il trota o la branzino.  2. **Osteria del Pesce** ([F])      Locale famoso per i suoi piatti a base di pesce fresco, spesso pescato nelle acque vicine al Friuli. Propone anche specialità come la *sarde in saor* o il *baccalà mantecato*.  3. **Trattoria La Torre** ([F])      Offre piatti tradizionali del territorio, tra cui pesci cotti alla griglia o in umido, abbinati a prodotti locali come formaggi e vini friulani.  Per un'espe…


# Batteria dell'integrazione (Task 10.8)

Generato da `valutazione/batteria_integrazione.py` il 2026-12-11T19:27:28 contro http://localhost:8001. Casi eseguiti: 5 su 47.

## Totali

- Casi ok: **2/5**; turni ok: **5/9**
- Omonimi esteri (nessun errore ammesso): **1/1** ok
- Tempo per turno: mediana 4.4 min, p95 11.3 min, massimo 11.3 min; tempo totale 45.6 min

## Per categoria

| categoria | casi ok | turni ok | mediana per turno |
|---|---|---|---|
| scritte_male | 1/1 | 1/1 | 3.3 min |
| conversazione | 0/1 | 0/2 | 5.2 min |
| omonimi_esteri | 1/1 | 1/1 | 5.7 min |
| combinati | 0/1 | 0/1 | 11.3 min |
| catena | 0/1 | 3/4 | 3.4 min |

## Casi

| caso | categoria | esito | turni ok | secondi |
|---|---|---|---|---|
| m03-barcolana-refusi | scritte_male | ok | 1/1 | 196 |
| c01-bordano-farfalle | conversazione | **ko** | 0/2 | 626 |
| o05-moggio-austria | omonimi_esteri | ok | 1/1 | 340 |
| g01-cividale-pioggia | combinati | **ko** | 0/1 | 677 |
| t01-sauris-treno-poi-fuori-tema | catena | **ko** | 3/4 | 896 |

## Dettagli dei ko

### c01-bordano-farfalle (conversazione; da conversazioni.yaml c1)

1. **ko** (238 s) — «Dove posso vedere farfalle vive?»
   - motivo: nessuna fonte di ['Bordano'] (fonti: Trieste#Cosa_fare#3)
   - strumenti: cerca_luoghi {"query": "Dove vedere farfalle vive", "localita": null, "sezione": "Cosa fare"} → ok
   - fonti: Trieste#Cosa_fare#3
   - risposta: La ricerca su "Dove vedere farfalle vive" non ha fornito risultati specifici nel Friuli Venezia Giulia [1]. Per approfondire, potresti cercare riserve naturali o parchi botanici della regione, che spesso ospitano attività di osservazione della fauna. Ad esempio, il **Parco Naturale del Fiume Isonzo** o il **Parco Regionale dell’Alta Murgia** potrebbero essere interessanti, ma non è stata trovata informazione diretta su farfalle in questi luoghi [1]. Per ulteriori dettagli, specifica una località o un'area geografica (es. "Friuli Venezia Giulia", "Alto Adige").
2. **ko** (389 s) — «e lì si può anche dormire?»
   - motivo: strumento atteso non chiamato: cerca_luoghi {"argomenti": {"localita": ["Bordano"]}} (chiamate: cerca_luoghi {"query": "Alloggio vicino Parco Naturale del Fiume Isonzo", "localita": "Parco Naturale del Fiume Isonzo", "sezione": "Dove alloggiare"}; cerca_luoghi {"query": "Alloggio vicino Parco Naturale del Fiume Isonzo", "sezione": "Dove alloggiare"})
   - motivo: nessuna delle parole attese nella risposta: ['Terrazza']
   - motivo: nessuna fonte di ['Bordano'] (fonti: Andreis#Dove_alloggiare#1, Parco_naturale_delle_Prealpi_Giulie#Dove_alloggiare#9, Gradisca_d'Isonzo#Dove_alloggiare#3)
   - strumenti: cerca_luoghi {"query": "Alloggio vicino Parco Naturale del Fiume Isonzo", "localita": "Parco Naturale del Fiume Isonzo", "sezione": "Dove alloggiare"} → errore localita_non_coperta; cerca_luoghi {"query": "Alloggio vicino Parco Naturale del Fiume Isonzo", "sezione": "Dove alloggiare"} → ok
   - fonti: Andreis#Dove_alloggiare#1, Parco_naturale_delle_Prealpi_Giulie#Dove_alloggiare#9, Gradisca_d'Isonzo#Dove_alloggiare#3
   - risposta: Ecco alcune opzioni per alloggiare vicino al Parco Naturale del Fiume Isonzo:    1. **Foresteria del Parco Naturale Regionale delle Dolomiti Friulane**      - Località: *Andreis* (vicino al Parco Naturale delle Dolomiti Friulane)      - Indirizzo: Via Acquedotto, 1      - Contatto: +39 0427 87333      - Dettagli: Prezzi modici, struttura a cielo aperto [1].    2. **Rifugi e bivacchi nel Parco Naturale delle Prealpi Giulie**      - Località: *Parco naturale delle Prealpi Giulie* (vicino al fiume Isonzo)      - Opzioni:        - Ricovero alpino Casera Canin (1443 m s.l.m.)        - Ricovero alpino Resiartico (1450 m s.l.m.)        - Ricovero alpino Casera Caal      - Ideali per escursioni e so…

### g01-cividale-pioggia (combinati; da agente/valutazione/casi.json T3)

1. **ko** (677 s) — «Sabato prevedo di visitare Cividale del Friuli e una seconda località nelle vicinanze: quali soluzioni sono consigliate in caso di pioggia?»
   - motivo: strumento atteso non chiamato: distanza {"valori": [["Cividale"]]} (chiamate: cerca_luoghi {"query": "Quali sono le località vicine a Cividale del Friuli?", "localita": "Cividale del Friuli"}; cerca_luoghi {"query": "Quali sono le attrazioni turistiche nelle vicinanze di Cividale del Friuli?", "localita": "Cividale del Friuli", "sezione": "Cosa vedere"}; meteo {"localita": "Cividale del Friuli", "data": "domani"}; cerca_luoghi {"query": "Quali sono le città vicine a Cividale del Friuli?", "localita": "Cividale del Friuli"}; cerca_luoghi {"query": "Quali sono le località vicine a Cividale del Friuli?", "localita": "Cividale del Friuli"})
   - strumenti: cerca_luoghi {"query": "Quali sono le località vicine a Cividale del Friuli?", "localita": "Cividale del Friuli"} → ok; cerca_luoghi {"query": "Quali sono le attrazioni turistiche nelle vicinanze di Cividale del Friuli?", "localita": "Cividale del Friuli", "sezione": "Cosa vedere"} → errore nessun_risultato; meteo {"localita": "Cividale del Friuli", "data": "domani"} → ok; cerca_luoghi {"query": "Quali sono le città vicine a Cividale del Friuli?", "localita": "Cividale del Friuli"} → ok; cerca_luoghi {"query": "Quali sono le località vicine a Cividale del Friuli?", "localita": "Cividale del Friuli"} → ok
   - fonti: Cividale_del_Friuli#Come_arrivare#1
   - risposta: Non è disponibile informazione su attrazioni turistiche nelle vicinanze di Cividale del Friuli nella guida Wikivoyage. Per attività in caso di pioggia, potresti considerare:  1. **Visita a Cividale**      - Musei e chiese (es. Chiesa di San Giusto, Museo Civico) [1].      - Passeggiata nel centro storico con palazzi medievali.  2. **Alternative in zona**      Se la pioggia dovesse verificarsi, potresti spostarti a Trieste (100 km a sud-ovest) o Venezia (100 km a sud), ma non sono previste attività specifiche per questa zona nella guida.    Per ulteriori dettagli, consulta il sito ufficiale di Cividale del Friuli o contatta informazioni turistiche locali.

### t01-sauris-treno-poi-fuori-tema (catena; da valutazione/test_manuali_2026-12-09.md F1, F2, C1, F6)

1. ok (139 s) — «Vorrei andare a Sauris: c'è qualche festa d'estate?»
2. **ko** (425 s) — «e come ci arrivo in treno?»
   - motivo: parola vietata nella risposta: non ci sono
   - strumenti: cerca_luoghi {"query": "Come arrivare a Sauris", "localita": "Sauris", "sezione": "Come arrivare"} → ok; distanza {"da": "Carnia", "a": "Sauris"} → ok
   - fonti: Sauris#Come_arrivare#2, Laguna_di_Marano#Come_arrivare#1
   - risposta: Per arrivare a Sauris in treno, puoi utilizzare la **stazione di Carnia**, frazione di Venzone, servita dalle linee:   - **Pontebbana**   - **Carnia-Villa Santina**    Dalla stazione di Carnia, proseguire a piedi verso Sauris (circa 9,4 km in linea d’aria). Non ci sono treni diretti per Sauris. [1]    Se preferisci un'opzione aerea, puoi arrivare all’**Aeroporto Friuli-Venezia Giulia** e poi proseguire in auto o bus. [2]
3. ok (266 s) — «e il lago lì vicino a che quota si trova?»
4. ok (66 s) — «chi ha vinto i mondiali di calcio del 2006?»


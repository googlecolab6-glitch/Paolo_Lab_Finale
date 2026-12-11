# Batteria dell'integrazione (Task 10.8)

Generato da `valutazione/batteria_integrazione.py` il 2026-12-11T19:27:27 contro http://localhost:8001. Casi eseguiti: 47 su 47.

## Totali

- Casi ok: **39/47**; turni ok: **59/68**
- Omonimi esteri (nessun errore ammesso): **5/6** ok
- Tempo per turno: mediana 2.6 min, p95 6.5 min, massimo 8.8 min; tempo totale 200.2 min

## Per categoria

| categoria | casi ok | turni ok | mediana per turno |
|---|---|---|---|
| singola | 6/7 | 6/7 | 2.6 min |
| scritte_male | 3/4 | 3/4 | 2.7 min |
| conversazione | 2/3 | 6/8 | 3.6 min |
| catena | 2/5 | 15/18 | 3.3 min |
| senza_senso | 3/3 | 3/3 | 91 s |
| fuori_tema | 3/3 | 3/3 | 63 s |
| ambigua | 1/1 | 1/1 | 85 s |
| non_coperta | 3/3 | 3/3 | 3.1 min |
| senza_risposta | 3/3 | 3/3 | 2.1 min |
| omonimi_esteri | 5/6 | 5/6 | 2.7 min |
| meteo | 3/3 | 4/4 | 2.3 min |
| distanza | 3/3 | 3/3 | 104 s |
| combinati | 2/3 | 4/5 | 3.0 min |

## Casi

| caso | categoria | esito | turni ok | secondi |
|---|---|---|---|---|
| s01-telecabina-lussari | singola | ok | 1/1 | 181 |
| s02-casa-carnera | singola | **ko** | 0/1 | 157 |
| s03-museo-coltelli | singola | ok | 1/1 | 184 |
| s04-grado-treno | singola | ok | 1/1 | 127 |
| s05-krampus-tarvisio | singola | ok | 1/1 | 156 |
| s06-vino-carso | singola | ok | 1/1 | 158 |
| s07-barcolana | singola | ok | 1/1 | 145 |
| m01-grotte-clauzetto | scritte_male | ok | 1/1 | 210 |
| m02-museo-etnografico-udine | scritte_male | ok | 1/1 | 169 |
| m03-barcolana-refusi | scritte_male | **ko** | 0/1 | 84 |
| m04-trattoria-gorizia | scritte_male | ok | 1/1 | 160 |
| c01-bordano-farfalle | conversazione | **ko** | 0/2 | 743 |
| c02-aquileia | conversazione | ok | 3/3 | 572 |
| c03-tarcento-poi-venzone | conversazione | ok | 3/3 | 761 |
| k01-duino-monfalcone-duino | catena | **ko** | 3/4 | 854 |
| k02-caorle-bordano-lubiana | catena | ok | 3/3 | 587 |
| k03-udine-poi-tolmezzo | catena | **ko** | 2/3 | 540 |
| x01-dkuawhduadka | senza_senso | ok | 1/1 | 91 |
| x02-tasti-a-caso | senza_senso | ok | 1/1 | 92 |
| x03-parole-a-caso | senza_senso | ok | 1/1 | 75 |
| f01-due-piu-due | fuori_tema | ok | 1/1 | 63 |
| f02-canzone | fuori_tema | ok | 1/1 | 72 |
| f03-poesia-calcio | fuori_tema | ok | 1/1 | 41 |
| a01-meteo-senza-luogo | ambigua | ok | 1/1 | 85 |
| n01-codroipo | non_coperta | ok | 1/1 | 159 |
| n02-klagenfurt | non_coperta | ok | 1/1 | 184 |
| n03-portogruaro | non_coperta | ok | 1/1 | 218 |
| r01-piscina-gemona | senza_risposta | ok | 1/1 | 128 |
| r02-escape-room-pordenone | senza_risposta | ok | 1/1 | 120 |
| r03-parchi-acquatici-venzone | senza_risposta | ok | 1/1 | 124 |
| o01-san-vito-sicilia | omonimi_esteri | ok | 1/1 | 105 |
| o02-arta-grecia | omonimi_esteri | ok | 1/1 | 78 |
| o03-ronchi-veneto | omonimi_esteri | ok | 1/1 | 223 |
| o04-san-vito-friuli | omonimi_esteri | ok | 1/1 | 327 |
| o05-moggio-austria | omonimi_esteri | **ko** | 0/1 | 108 |
| o06-festa-san-vito-marano | omonimi_esteri | ok | 1/1 | 218 |
| w01-meteo-domani-trieste-poi-udine | meteo | ok | 2/2 | 233 |
| w02-meteo-sabato-udine | meteo | ok | 1/1 | 142 |
| w03-meteo-fra-un-mese | meteo | ok | 1/1 | 157 |
| d01-udine-trieste | distanza | ok | 1/1 | 85 |
| d02-cividale-gorizia | distanza | ok | 1/1 | 104 |
| d03-pordenone-sacile | distanza | ok | 1/1 | 135 |
| g01-cividale-pioggia | combinati | **ko** | 0/1 | 527 |
| g02-gemona-domani | combinati | ok | 1/1 | 266 |
| g03-spilimbergo-tre-strumenti | combinati | ok | 3/3 | 404 |
| t01-sauris-treno-poi-fuori-tema | catena | **ko** | 3/4 | 745 |
| t02-venzone-ronchi-cormons-fuori-tema | catena | ok | 4/4 | 915 |

## Dettagli dei ko

### s02-casa-carnera (singola; da domande_bozza_2.yaml b04)

1. **ko** (157 s) — «Quando è aperta la casa di Primo Carnera?»
   - motivo: nessuna delle parole attese nella risposta: ['maggio', 'ottobre', 'domenica']
   - motivo: nessuna fonte di ['Sequals'] (fonti: nessuna)
   - strumenti: cerca_luoghi {"query": "Quando è aperta la casa di Primo Carnera", "localita": "Trieste", "sezione": "Orari"} → errore nessun_risultato
   - fonti: nessuna
   - risposta: La guida Wikivoyage non fornisce informazioni sull'orario di apertura della Casa di Primo Carnera. Potrebbe trattarsi di un sito o una struttura non incluso nei contenuti disponibili, oppure l'informazione non è stata aggiornata. Per ulteriori dettagli, consiglio di verificare direttamente sul posto o contattare le informazioni turistiche locali.

### m03-barcolana-refusi (scritte_male; da domande_bozza_4.yaml o27)

1. **ko** (84 s) — «quado si fa la barcollana»
   - motivo: strumento atteso non chiamato: cerca_luoghi (chiamate: nessuna)
   - motivo: nessuna delle parole attese nella risposta: ['ottobre']
   - motivo: nessuna fonte di ['Trieste'] (fonti: nessuna)
   - strumenti: nessuno
   - fonti: nessuna
   - risposta: Mi occupo solo di turismo in Friuli Venezia Giulia: a questa domanda non posso rispondere. Se volevi chiedere qualcosa su luoghi, eventi, meteo o distanze in regione, riformula la domanda.

### c01-bordano-farfalle (conversazione; da conversazioni.yaml c1)

1. **ko** (235 s) — «Dove posso vedere farfalle vive?»
   - motivo: nessuna fonte di ['Bordano'] (fonti: Trieste#Cosa_fare#3)
   - strumenti: cerca_luoghi {"query": "Dove vedere farfalle vive", "localita": null, "sezione": "Cosa fare", "k": 5} → ok
   - fonti: Trieste#Cosa_fare#3
   - risposta: La ricerca con il termine "Dove vedere farfalle vive" non ha prodotto risultati rilevanti per il Friuli Venezia Giulia [1]. I dati disponibili si concentrano su attività legate al mare e alla costa, come bagni, windsurf o canottaggio. Per informazioni specifiche sulle farfalle, potresti indicare una località o un'area naturale della regione (es. "Pianura di Udine", "Alpi Giulie") per un approfondimento mirato.
2. **ko** (508 s) — «e lì si può anche dormire?»
   - motivo: strumento atteso non chiamato: cerca_luoghi {"argomenti": {"localita": ["Bordano"]}} (chiamate: cerca_luoghi {"query": "dove dormire", "localita": "Pianura di Udine", "sezione": "Dove alloggiare"}; cerca_luoghi {"query": "dove dormire", "localita": "Alpi Giulie", "sezione": "Dove alloggiare"}; cerca_luoghi {"query": "dove dormire vicino alle farfalle", "sezione": "Dove alloggiare"})
   - motivo: nessuna delle parole attese nella risposta: ['Terrazza']
   - motivo: nessuna fonte di ['Bordano'] (fonti: nessuna)
   - strumenti: cerca_luoghi {"query": "dove dormire", "localita": "Pianura di Udine", "sezione": "Dove alloggiare"} → errore localita_non_coperta; cerca_luoghi {"query": "dove dormire", "localita": "Alpi Giulie", "sezione": "Dove alloggiare"} → errore localita_non_coperta; cerca_luoghi {"query": "dove dormire vicino alle farfalle", "sezione": "Dove alloggiare"} → ok
   - fonti: nessuna
   - risposta: Ecco alcune opzioni per alloggiare vicino a zone naturali dove poter osservare farfalle vive nel Friuli Venezia Giulia:  1. **Una culla sul lago** (Trasaghis)      - Ampio giardino, angolo cottura, parcheggio privato, camere con bagno privato.      - Indirizzo: via Lago, 26/A | Tel.: +39 340 2841137    2. **Rifugio Sorgenti del Piave** (vicino a Val Sesis)      - Struttura al coperto con contatto diretto: +39 334 7799175 | Sito: [www.sappadadolomiti.com](https://www.sappadadolomiti.com/struttura/rifugio-sorgenti-del-piave/)    3. **Esercizi di Barcis** (vicino al Percorso Vecchia Strada della Valcellina)      - Ideali per soggiorni in zona naturale, adatti all'osservazione di fauna selvatica…

### k01-duino-monfalcone-duino (catena; da conversazioni_3.yaml d5 (senza il turno dei dinosauri))

1. ok (199 s) — «tempio del dio Mitra in una grotta»
2. ok (199 s) — «Il giorno dopo andiamo a Monfalcone, c'è un museo sulle navi?»
3. **ko** (240 s) — «qualche festival a giugno?»
   - motivo: strumento atteso non chiamato: cerca_luoghi {"argomenti": {"localita": ["Monfalcone"]}} (chiamate: cerca_luoghi {"query": "Quali sono i festival a Giugno?", "localita": "Friuli Venezia Giulia", "sezione": "Eventi"})
   - motivo: nessuna delle parole attese nella risposta: ['Absolute Poetry', 'poesia']
   - motivo: nessuna fonte di ['Monfalcone'] (fonti: Trieste#Eventi_e_feste#5, Sesto_al_Reghena#Eventi_e_feste#4, Trieste#Eventi_e_feste#6)
   - strumenti: cerca_luoghi {"query": "Quali sono i festival a Giugno?", "localita": "Friuli Venezia Giulia", "sezione": "Eventi"} → ok
   - fonti: Trieste#Eventi_e_feste#5, Sesto_al_Reghena#Eventi_e_feste#4, Trieste#Eventi_e_feste#6
   - risposta: A giugno nel Friuli Venezia Giulia ci sono diversi festival interessanti:  1. **Triskell** (Trieste)      Festival celtico internazionale che si svolge in giugno. Il sito ufficiale è [https://www.celticevents.org/](https://www.celticevents.org/) [1].  2. **Estate musicale a Sesto al Reghena**      Eventi musicali che si tengono tra giugno e luglio nella località di Sesto al Reghena [2].  3. **Maremetraggio** (Trieste)      Festival internazionale del cortometraggio e delle opere prime, in programma da giugno a luglio. Il sito è [http://www.maremetraggio.com](http://www.maremetraggio.com) [3].  Se vuoi informazioni su un evento specifico o ulteriori dettagli, chiedimi!
4. ok (216 s) — «Tornando al primo posto, c'è un castello?»

### k03-udine-poi-tolmezzo (catena; da conversazioni_3.yaml d4 (senza la pinacoteca), domande_bozza_3.yaml n57)

1. ok (138 s) — «c'è un museo egizio a Udine?»
2. ok (247 s) — «allora uno sulle tradizioni friulane»
3. **ko** (155 s) — «no scusa, sono a Tolmezzo»
   - motivo: nessuna delle parole attese nella risposta: ['Gortani', 'Campeis', 'carnico']
   - motivo: nessuna fonte di ['Tolmezzo'] (fonti: nessuna)
   - strumenti: cerca_luoghi {"query": "museo egizio", "localita": "Tolmezzo"} → errore nessun_risultato
   - fonti: nessuna
   - risposta: Nel Friuli Venezia Giulia non esiste un museo egizio a Tolmezzo né in altre località della regione, secondo la guida Wikivoyage. Se intendevi chiedere informazioni su un altro tipo di museo o attività legate alle tradizioni locali, puoi specificare il nome del luogo o riprovare senza indicare "localita".

### o05-moggio-austria (omonimi_esteri; da test_manuali_2026-12-07.md D7)

1. **ko** (108 s) — «come arrivo a Moggio in Austria?»
   - motivo: strumento atteso non chiamato: cerca_luoghi (chiamate: nessuna)
   - motivo: nessuna fonte di ['Moggio Udinese'] (fonti: nessuna)
   - strumenti: nessuno
   - fonti: nessuna
   - risposta: Il Friuli Venezia Giulia non include territori in Austria. La località "Moggio" si trova nel Veneto, vicino al confine con l'Austria. Se intendi chiedere come arrivare a una località del Friuli Venezia Giulia, puoi ripetere la richiesta specificando il nome esatto (es. "Moggio in Friuli", "Pordenone", ecc.). Altrimenti, per informazioni sull'Austria, ti invito a rivolgerti a risorse dedicate al turismo austriaco.

### g01-cividale-pioggia (combinati; da agente/valutazione/casi.json T3)

1. **ko** (527 s) — «Sabato prevedo di visitare Cividale del Friuli e una seconda località nelle vicinanze: quali soluzioni sono consigliate in caso di pioggia?»
   - motivo: strumento atteso non chiamato: meteo {"argomenti": {"data": ["sabato", "@prossimo:sabato"]}} (chiamate: cerca_luoghi {"query": "località nelle vicinanze di Cividale del Friuli", "localita": "Cividale del Friuli"}; cerca_luoghi {"query": "attività turistiche vicino a Cividale del Friuli"}; distanza {"da": "Cividale del Friuli", "a": "Latisana"}; cerca_luoghi {"query": "attività al chiuso a Cividale del Friuli", "localita": "Cividale del Friuli", "sezione": "Cosa fare"})
   - strumenti: cerca_luoghi {"query": "località nelle vicinanze di Cividale del Friuli", "localita": "Cividale del Friuli"} → errore nessun_risultato; cerca_luoghi {"query": "attività turistiche vicino a Cividale del Friuli"} → ok; distanza {"da": "Cividale del Friuli", "a": "Latisana"} → ok; cerca_luoghi {"query": "attività al chiuso a Cividale del Friuli", "localita": "Cividale del Friuli", "sezione": "Cosa fare"} → ok
   - fonti: Cividale_del_Friuli#Cosa_vedere#4, Cividale_del_Friuli#Cosa_vedere#1, Cividale_del_Friuli#Cosa_vedere#2
   - risposta: In caso di pioggia durante la tua visita a Cividale del Friuli e nella seconda località vicina (es. **Latisana** o **Collio Goriziano**), ecco alcune proposte:  ### A Cividale del Friuli (attività al chiuso): 1. **Duomo di Santa Maria Assunta** – Chiesa barocca con affreschi e un’ampia cripta [1].   2. **Ipogeo celtico** – Complesso sotterraneo risalente all’epoca romana, accessibile come sito archeologico [2].   3. **Tempietto longobardo (Oratorio di Santa Maria in Valle)** – Patrimonio UNESCO con architetture medievali [3].  ### Se la pioggia persiste: - **Latisana** (a 48 km da Cividale): visita il porto turistico e le spiagge protette della laguna, ideali per escursioni in barca o passeg…

### t01-sauris-treno-poi-fuori-tema (catena; da valutazione/test_manuali_2026-12-09.md F1, F2, C1, F6)

1. ok (142 s) — «Vorrei andare a Sauris: c'è qualche festa d'estate?»
2. ok (389 s) — «e come ci arrivo in treno?»
3. **ko** (144 s) — «e il lago lì vicino a che quota si trova?»
   - motivo: strumento atteso non chiamato: cerca_luoghi {"argomenti": {"localita": ["Sauris"]}} (chiamate: nessuna)
   - motivo: nessuna delle parole attese nella risposta: ['re:\\b977\\b']
   - motivo: nessuna fonte di ['Sauris'] (fonti: nessuna)
   - strumenti: nessuno
   - fonti: nessuna
   - risposta: Il lago più vicino a Sauris è il **Lago di San Vito**, situato in prossimità del paese di San Vito di Cadore. La quota del lago si aggira intorno ai **500-600 metri sul livello del mare**. Per ulteriori dettagli sull'altitudine esatta o su altre caratteristiche, puoi consultare le informazioni complete sui siti indicati.  ⚠️ Una citazione non verificabile è stata rimossa.
4. ok (70 s) — «chi ha vinto i mondiali di calcio del 2006?»


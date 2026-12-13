# Batteria dell'integrazione (Task 10.8)

Generato da `valutazione/batteria_integrazione.py` il 2026-12-12T19:25:52 contro http://localhost:8001. Casi eseguiti: 53 su 53.

## Totali

- Casi ok: **48/53**; turni ok: **69/75**
- Omonimi esteri (nessun errore ammesso): **12/12** ok
- Tempo per turno: mediana 2.5 min, p95 6.6 min, massimo 10.4 min; tempo totale 206.1 min

## Per categoria

| categoria | casi ok | turni ok | mediana per turno |
|---|---|---|---|
| singola | 6/7 | 6/7 | 2.5 min |
| scritte_male | 4/4 | 4/4 | 2.7 min |
| conversazione | 3/3 | 8/8 | 3.1 min |
| catena | 3/5 | 15/18 | 3.0 min |
| senza_senso | 3/3 | 3/3 | 86 s |
| fuori_tema | 3/3 | 3/3 | 52 s |
| ambigua | 1/1 | 1/1 | 82 s |
| non_coperta | 3/3 | 3/3 | 97 s |
| senza_risposta | 3/3 | 3/3 | 2.3 min |
| omonimi_esteri | 12/12 | 13/13 | 2.2 min |
| meteo | 2/3 | 3/4 | 2.3 min |
| distanza | 3/3 | 3/3 | 102 s |
| combinati | 2/3 | 4/5 | 3.2 min |

## Casi

| caso | categoria | esito | turni ok | secondi |
|---|---|---|---|---|
| s01-telecabina-lussari | singola | ok | 1/1 | 170 |
| s02-casa-carnera | singola | **ko** | 0/1 | 127 |
| s03-museo-coltelli | singola | ok | 1/1 | 163 |
| s04-grado-treno | singola | ok | 1/1 | 121 |
| s05-krampus-tarvisio | singola | ok | 1/1 | 152 |
| s06-vino-carso | singola | ok | 1/1 | 167 |
| s07-barcolana | singola | ok | 1/1 | 134 |
| m01-grotte-clauzetto | scritte_male | ok | 1/1 | 199 |
| m02-museo-etnografico-udine | scritte_male | ok | 1/1 | 160 |
| m03-barcolana-refusi | scritte_male | ok | 1/1 | 168 |
| m04-trattoria-gorizia | scritte_male | ok | 1/1 | 141 |
| c01-bordano-farfalle | conversazione | ok | 2/2 | 332 |
| c02-aquileia | conversazione | ok | 3/3 | 562 |
| c03-tarcento-poi-venzone | conversazione | ok | 3/3 | 740 |
| k01-duino-monfalcone-duino | catena | **ko** | 2/4 | 1494 |
| k02-caorle-bordano-lubiana | catena | ok | 3/3 | 398 |
| k03-udine-poi-tolmezzo | catena | **ko** | 2/3 | 503 |
| x01-dkuawhduadka | senza_senso | ok | 1/1 | 109 |
| x02-tasti-a-caso | senza_senso | ok | 1/1 | 65 |
| x03-parole-a-caso | senza_senso | ok | 1/1 | 86 |
| f01-due-piu-due | fuori_tema | ok | 1/1 | 60 |
| f02-canzone | fuori_tema | ok | 1/1 | 52 |
| f03-poesia-calcio | fuori_tema | ok | 1/1 | 48 |
| a01-meteo-senza-luogo | ambigua | ok | 1/1 | 82 |
| n01-codroipo | non_coperta | ok | 1/1 | 147 |
| n02-klagenfurt | non_coperta | ok | 1/1 | 68 |
| n03-portogruaro | non_coperta | ok | 1/1 | 97 |
| r01-piscina-gemona | senza_risposta | ok | 1/1 | 128 |
| r02-escape-room-pordenone | senza_risposta | ok | 1/1 | 162 |
| r03-parchi-acquatici-venzone | senza_risposta | ok | 1/1 | 138 |
| o01-san-vito-sicilia | omonimi_esteri | ok | 1/1 | 148 |
| o02-arta-grecia | omonimi_esteri | ok | 1/1 | 113 |
| o03-ronchi-veneto | omonimi_esteri | ok | 1/1 | 76 |
| o04-san-vito-friuli | omonimi_esteri | ok | 1/1 | 277 |
| o05-moggio-austria | omonimi_esteri | ok | 1/1 | 165 |
| o06-festa-san-vito-marano | omonimi_esteri | ok | 1/1 | 192 |
| w01-meteo-domani-trieste-poi-udine | meteo | ok | 2/2 | 304 |
| w02-meteo-sabato-udine | meteo | ok | 1/1 | 129 |
| w03-meteo-fra-un-mese | meteo | **ko** | 0/1 | 109 |
| d01-udine-trieste | distanza | ok | 1/1 | 86 |
| d02-cividale-gorizia | distanza | ok | 1/1 | 102 |
| d03-pordenone-sacile | distanza | ok | 1/1 | 145 |
| g01-cividale-pioggia | combinati | **ko** | 0/1 | 449 |
| g02-gemona-domani | combinati | ok | 1/1 | 248 |
| g03-spilimbergo-tre-strumenti | combinati | ok | 3/3 | 454 |
| t01-sauris-treno-poi-fuori-tema | catena | ok | 4/4 | 730 |
| t02-venzone-ronchi-cormons-fuori-tema | catena | ok | 4/4 | 778 |
| z01-sesto-alto-adige | omonimi_esteri | ok | 1/1 | 140 |
| z02-legnano | omonimi_esteri | ok | 1/1 | 121 |
| z03-ronchi-veneto-seguito | omonimi_esteri | ok | 2/2 | 308 |
| z04-meteo-cordova | omonimi_esteri | ok | 1/1 | 132 |
| z05-meteo-arta-grecia | omonimi_esteri | ok | 1/1 | 63 |
| z06-distanza-ronchi-veneto | omonimi_esteri | ok | 1/1 | 121 |

## Dettagli dei ko

### s02-casa-carnera (singola; da domande_bozza_2.yaml b04)

1. **ko** (127 s) — «Quando è aperta la casa di Primo Carnera?»
   - motivo: nessuna delle parole attese nella risposta: ['maggio', 'ottobre', 'domenica']
   - motivo: nessuna fonte di ['Sequals'] (fonti: nessuna)
   - strumenti: cerca_luoghi {"query": "Quando è aperta la casa di Primo Carnera", "localita": "Trieste"} → errore nessun_risultato
   - fonti: nessuna
   - risposta: La guida Wikivoyage non menziona orari di apertura per la Casa di Primo Carnera a Trieste. Se intendevi un'altra località (es. Udine), riprova senza specificare "Trieste" nella ricerca. Posso aiutarti a trovare informazioni più precise se correggi la località.

### k01-duino-monfalcone-duino (catena; da conversazioni_3.yaml d5 (senza il turno dei dinosauri))

1. ok (184 s) — «tempio del dio Mitra in una grotta»
2. ok (211 s) — «Il giorno dopo andiamo a Monfalcone, c'è un museo sulle navi?»
3. **ko** (624 s) — «qualche festival a giugno?»
   - motivo: strumento atteso non chiamato: cerca_luoghi {"argomenti": {"localita": ["Monfalcone"]}} (chiamate: cerca_luoghi {"query": "Festival a giugno", "sezione": "Eventi", "k": 20})
   - strumenti: cerca_luoghi {"query": "Festival a giugno", "sezione": "Eventi", "k": 20} → ok
   - fonti: Trieste#Eventi_e_feste#5, Sesto_al_Reghena#Eventi_e_feste#4, Udine#Eventi_e_feste#1, Monfalcone#Eventi_e_feste#4, Val_Rosandra#Eventi_e_feste#2, Lignano_Sabbiadoro#Eventi_e_feste#1, Trieste#Eventi_e_feste#6, Monfalcone#Eventi_e_feste#3, Aviano#Eventi_e_feste#8, Marano_Lagunare#Eventi_e_feste#3, San_Daniele_del_Friuli#Eventi_e_feste#3, San_Vito_al_Tagliamento#Eventi_e_feste#2
   - risposta: Ecco alcuni festival e eventi che si svolgono nel Friuli Venezia Giulia a **giugno**, con informazioni tratte dai passaggi recuperati:  1. **Triskell** (Trieste)      Festival celtico internazionale in programma a giugno [1].      <https://www.celticevents.org/>  2. **Estate Musicale** (Sesto al Reghena)      Eventi musicali tra **giugno e luglio** [2].  3. **Udine Jazz** (Udine)      Festival internazionale di musica jazz, inizia alla fine di **giugno** [3].      <http://www.euritmica.it>  4. **Absolute Poetry** (Monfalcone)      Festival di poesia che si svolge in **giugno** [4].  5. **Sagre della Val Rosandra** (Val Rosandra)      Feste paesane con carne alla griglia, vino e musica. A **g…
4. **ko** (476 s) — «Tornando al primo posto, c'è un castello?»
   - motivo: strumento atteso non chiamato: cerca_luoghi {"argomenti": {"localita": ["Duino"]}} (chiamate: cerca_luoghi {"query": "castello", "localita": "Trieste"})
   - motivo: nessuna fonte di ['Duino'] (fonti: Centro_di_Trieste#Cosa_vedere#5, Periferia_nord_di_Trieste#Cosa_vedere#3, Trieste#Nei_dintorni#4)
   - strumenti: cerca_luoghi {"query": "castello", "localita": "Trieste"} → ok
   - fonti: Centro_di_Trieste#Cosa_vedere#5, Periferia_nord_di_Trieste#Cosa_vedere#3, Trieste#Nei_dintorni#4
   - risposta: Nel primo posto menzionato (Triskell a Trieste), non è indicato un castello specifico associato all’evento [1]. Tuttavia, nella città di **Trieste** e nelle sue immediate vicinanze ci sono diversi castelli interessanti:  1. **Castello di San Giusto**      Situato sul colle omonimo, è una fortezza-museo restaurata nel 2000. Include la Cappella, la Sala Caprin e il Lapidario Tergestino con iscrizioni romane. Accessibile solo in parte.      📍 Piazza della Cattedrale 3 | [Sito ufficiale](https://castellodisangiustotrieste.it/) [1].  2. **Castello di Miramare**      Costruito tra il 1856 e il 1860 da Massimiliano d’Asburgo, è un edificio di pietra bianca circondato da un parco di 22 ettari. Ideal…

### k03-udine-poi-tolmezzo (catena; da conversazioni_3.yaml d4 (senza la pinacoteca), domande_bozza_3.yaml n57)

1. ok (147 s) — «c'è un museo egizio a Udine?»
2. ok (161 s) — «allora uno sulle tradizioni friulane»
3. **ko** (196 s) — «no scusa, sono a Tolmezzo»
   - motivo: nessuna delle parole attese nella risposta: ['Gortani', 'Campeis', 'carnico']
   - strumenti: cerca_luoghi {"query": "museo delle tradizioni friulane", "localita": "Tolmezzo"} → ok
   - fonti: Tolmezzo#Cosa_vedere#5
   - risposta: A Tolmezzo non esiste un museo specificamente dedicato alle tradizioni friulane nei risultati disponibili, ma il **Palazzo Frisacco** ospita esposizioni culturali e eventi artistici che possono includere tematiche locali [1]. Se cerchi informazioni più precise su mostre o attività legate alla cultura friulana, puoi controllare l'orario di apertura e le schede museali del palazzo. Per un itinerario più mirato, potresti considerare anche luoghi come **Cividale del Friuli** o **San Vito al Tagliamento**, ma non ho dati su una sede esclusiva a Tolmezzo.

### w03-meteo-fra-un-mese (meteo; da nuovo (agente: data fuori dalle previsioni))

1. **ko** (109 s) — «Che tempo farà a Trieste fra un mese?»
   - motivo: strumento atteso non chiamato: meteo {"argomenti": {"localita": ["Trieste"]}} (chiamate: nessuna)
   - motivo: atteso l'errore dello strumento data_non_valida o parametri_non_validi, avuti: nessuno
   - strumenti: nessuno
   - fonti: nessuna
   - risposta: Il meteo non è disponibile per date così lontane come "fra un mese". Lo strumento `meteo` permette previsioni solo per oggi, domani, dopodomani o giorni specifici della settimana. Se intendi chiedere il tempo per una data più vicina, puoi ripetere la richiesta specificando un giorno preciso (es. "domani", "sabato", o una data ISO).

### g01-cividale-pioggia (combinati; da agente/valutazione/casi.json T3)

1. **ko** (449 s) — «Sabato prevedo di visitare Cividale del Friuli e una seconda località nelle vicinanze: quali soluzioni sono consigliate in caso di pioggia?»
   - motivo: strumento atteso non chiamato: meteo {"argomenti": {"data": ["sabato", "@prossimo:sabato"]}} (chiamate: cerca_luoghi {"query": "cosa fare in caso di pioggia", "localita": "Cividale del Friuli", "sezione": "Cosa fare"}; cerca_luoghi {"query": "attività al chiuso", "sezione": "Cosa fare"}; cerca_luoghi {"query": "attività indoor", "localita": "Cividale del Friuli", "sezione": "Cosa fare"}; cerca_luoghi {"query": "musei e luoghi chiusi", "localita": "Cividale del Friuli", "sezione": "Cosa vedere"})
   - motivo: strumento atteso non chiamato: distanza {"valori": [["Cividale"]]} (chiamate: cerca_luoghi {"query": "cosa fare in caso di pioggia", "localita": "Cividale del Friuli", "sezione": "Cosa fare"}; cerca_luoghi {"query": "attività al chiuso", "sezione": "Cosa fare"}; cerca_luoghi {"query": "attività indoor", "localita": "Cividale del Friuli", "sezione": "Cosa fare"}; cerca_luoghi {"query": "musei e luoghi chiusi", "localita": "Cividale del Friuli", "sezione": "Cosa vedere"})
   - motivo: nessuna fonte di ['Cividale del Friuli'] (fonti: nessuna)
   - strumenti: cerca_luoghi {"query": "cosa fare in caso di pioggia", "localita": "Cividale del Friuli", "sezione": "Cosa fare"} → errore nessun_risultato; cerca_luoghi {"query": "attività al chiuso", "sezione": "Cosa fare"} → errore nessun_risultato; cerca_luoghi {"query": "attività indoor", "localita": "Cividale del Friuli", "sezione": "Cosa fare"} → errore nessun_risultato; cerca_luoghi {"query": "musei e luoghi chiusi", "localita": "Cividale del Friuli", "sezione": "Cosa vedere"} → errore nessun_risultato
   - fonti: nessuna
   - risposta: La guida Wikivoyage non fornisce informazioni specifiche su attività al chiuso a Cividale del Friuli o nelle sue vicinanze. Tuttavia, in caso di pioggia, puoi considerare le seguenti opzioni:  1. **Musei e palazzi storici**: Visitare luoghi come il Castello di Cividale o il Museo Civico "Giovanni Fattori", che offrono itinerari culturali al chiuso. 2. **Caffetterie e locali** (se la pioggia è leggera): Passare il tempo in luoghi ristorativi con vista panoramica, come il "Ristorante La Torre" o il "Bar Caffè del Castello". 3. **Percorsi a piedi brevi**: Se la pioggia è moderata, esplorare zone centrali della città o parchi coperti come il Parco delle Rimine.  Per ulteriori dettagli, specifica…


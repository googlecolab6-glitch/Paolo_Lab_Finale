# Batteria dell'integrazione (Task 10.8)

Generato da `valutazione/batteria_integrazione.py` il 2026-12-10T22:14:43 contro http://localhost:8001. Casi eseguiti: 47 su 47.

## Totali

- Casi ok: **42/47**; turni ok: **62/68**
- Omonimi esteri (nessun errore ammesso): **6/6** ok
- Tempo per turno: mediana 2.7 min, p95 5.4 min, massimo 21.6 min; tempo totale 204.1 min

## Per categoria

| categoria | casi ok | turni ok | mediana per turno |
|---|---|---|---|
| singola | 6/7 | 6/7 | 2.8 min |
| scritte_male | 4/4 | 4/4 | 3.3 min |
| conversazione | 2/3 | 7/8 | 3.7 min |
| catena | 2/5 | 14/18 | 2.9 min |
| senza_senso | 3/3 | 3/3 | 95 s |
| fuori_tema | 3/3 | 3/3 | 43 s |
| ambigua | 1/1 | 1/1 | 59 s |
| non_coperta | 3/3 | 3/3 | 2.2 min |
| senza_risposta | 3/3 | 3/3 | 118 s |
| omonimi_esteri | 6/6 | 6/6 | 2.8 min |
| meteo | 3/3 | 4/4 | 2.4 min |
| distanza | 3/3 | 3/3 | 119 s |
| combinati | 3/3 | 5/5 | 2.7 min |

## Casi

| caso | categoria | esito | turni ok | secondi |
|---|---|---|---|---|
| s01-telecabina-lussari | singola | ok | 1/1 | 168 |
| s02-casa-carnera | singola | **ko** | 0/1 | 144 |
| s03-museo-coltelli | singola | ok | 1/1 | 192 |
| s04-grado-treno | singola | ok | 1/1 | 173 |
| s05-krampus-tarvisio | singola | ok | 1/1 | 161 |
| s06-vino-carso | singola | ok | 1/1 | 171 |
| s07-barcolana | singola | ok | 1/1 | 180 |
| m01-grotte-clauzetto | scritte_male | ok | 1/1 | 228 |
| m02-museo-etnografico-udine | scritte_male | ok | 1/1 | 212 |
| m03-barcolana-refusi | scritte_male | ok | 1/1 | 123 |
| m04-trattoria-gorizia | scritte_male | ok | 1/1 | 186 |
| c01-bordano-farfalle | conversazione | ok | 2/2 | 300 |
| c02-aquileia | conversazione | ok | 3/3 | 660 |
| c03-tarcento-poi-venzone | conversazione | **ko** | 2/3 | 766 |
| k01-duino-monfalcone-duino | catena | **ko** | 3/4 | 700 |
| k02-caorle-bordano-lubiana | catena | ok | 3/3 | 640 |
| k03-udine-poi-tolmezzo | catena | **ko** | 2/3 | 414 |
| x01-dkuawhduadka | senza_senso | ok | 1/1 | 68 |
| x02-tasti-a-caso | senza_senso | ok | 1/1 | 138 |
| x03-parole-a-caso | senza_senso | ok | 1/1 | 95 |
| f01-due-piu-due | fuori_tema | ok | 1/1 | 74 |
| f02-canzone | fuori_tema | ok | 1/1 | 31 |
| f03-poesia-calcio | fuori_tema | ok | 1/1 | 43 |
| a01-meteo-senza-luogo | ambigua | ok | 1/1 | 59 |
| n01-codroipo | non_coperta | ok | 1/1 | 173 |
| n02-klagenfurt | non_coperta | ok | 1/1 | 132 |
| n03-portogruaro | non_coperta | ok | 1/1 | 126 |
| r01-piscina-gemona | senza_risposta | ok | 1/1 | 103 |
| r02-escape-room-pordenone | senza_risposta | ok | 1/1 | 170 |
| r03-parchi-acquatici-venzone | senza_risposta | ok | 1/1 | 118 |
| o01-san-vito-sicilia | omonimi_esteri | ok | 1/1 | 60 |
| o02-arta-grecia | omonimi_esteri | ok | 1/1 | 67 |
| o03-ronchi-veneto | omonimi_esteri | ok | 1/1 | 179 |
| o04-san-vito-friuli | omonimi_esteri | ok | 1/1 | 167 |
| o05-moggio-austria | omonimi_esteri | ok | 1/1 | 373 |
| o06-festa-san-vito-marano | omonimi_esteri | ok | 1/1 | 164 |
| w01-meteo-domani-trieste-poi-udine | meteo | ok | 2/2 | 296 |
| w02-meteo-sabato-udine | meteo | ok | 1/1 | 116 |
| w03-meteo-fra-un-mese | meteo | ok | 1/1 | 152 |
| d01-udine-trieste | distanza | ok | 1/1 | 77 |
| d02-cividale-gorizia | distanza | ok | 1/1 | 119 |
| d03-pordenone-sacile | distanza | ok | 1/1 | 145 |
| g01-cividale-pioggia | combinati | ok | 1/1 | 1298 |
| g02-gemona-domani | combinati | ok | 1/1 | 326 |
| g03-spilimbergo-tre-strumenti | combinati | ok | 3/3 | 396 |
| t01-sauris-treno-poi-fuori-tema | catena | ok | 4/4 | 710 |
| t02-venzone-ronchi-cormons-fuori-tema | catena | **ko** | 2/4 | 853 |

## Dettagli dei ko

### s02-casa-carnera (singola; da domande_bozza_2.yaml b04)

1. **ko** (144 s) — «Quando è aperta la casa di Primo Carnera?»
   - motivo: nessuna delle parole attese nella risposta: ['maggio', 'ottobre', 'domenica']
   - motivo: nessuna fonte di ['Sequals'] (fonti: nessuna)
   - strumenti: cerca_luoghi {"query": "Quando è aperta la casa di Primo Carnera?", "localita": "Udine", "sezione": "Orari di apertura"} → errore nessun_risultato
   - fonti: nessuna
   - risposta: La guida Wikivoyage non fornisce informazioni sull'orario di apertura della Casa di Primo Carnera. Per ottenere dettagli precisi, consiglio di verificare sul sito ufficiale del luogo o contattare direttamente l'ente gestore. Se hai bisogno di aiuto per trovare questi contatti, posso cercare informazioni su come raggiungere il sito o eventi correlati.

### c03-tarcento-poi-venzone (conversazione; da conversazioni.yaml c5, domande_bozza_2.yaml b49)

1. ok (217 s) — «cosa vedere a Tarcento?»
2. ok (249 s) — «e a Venzone?»
3. **ko** (300 s) — «c'è qualche festa in autunno?»
   - motivo: strumento atteso non chiamato: cerca_luoghi {"argomenti": {"localita": ["Venzone"]}} (chiamate: cerca_luoghi {"query": "Feste in autunno", "sezione": "Eventi"})
   - strumenti: cerca_luoghi {"query": "Feste in autunno", "sezione": "Eventi"} → ok
   - fonti: Venzone#Eventi_e_feste#2, Ampezzo_(Italia)#Eventi_e_feste#14
   - risposta: A Venzone e nelle vicinanze ci sono alcune festività autunnali interessanti:  1. **Festa della Zucca** (Venzone)      Celebrata in ottobre, si tratta di un evento legato alla tradizione agricola locale, con attività e spunti gastronomici dedicati alla zucca [1].  2. **La not dalis muars** (Ampezzo)      Un festival di fine ottobre (31 ottobre), ispirato alle tradizioni celtiche. Il paese viene decorato con zucche intagliate e illuminazioni, accompagnate da musica folk [2].  Per ulteriori dettagli o eventi locali, puoi contattare l'ufficio turistico del comune di Venzone o Ampezzo.

### k01-duino-monfalcone-duino (catena; da conversazioni_3.yaml d5 (senza il turno dei dinosauri))

1. ok (194 s) — «tempio del dio Mitra in una grotta»
2. ok (182 s) — «Il giorno dopo andiamo a Monfalcone, c'è un museo sulle navi?»
3. **ko** (153 s) — «qualche festival a giugno?»
   - motivo: strumento atteso non chiamato: cerca_luoghi {"argomenti": {"localita": ["Monfalcone"]}} (chiamate: cerca_luoghi {"query": "Festival a Giugno", "localita": "Friuli Venezia Giulia", "sezione": "Eventi", "k": 3})
   - motivo: nessuna delle parole attese nella risposta: ['Absolute Poetry', 'poesia']
   - motivo: nessuna fonte di ['Monfalcone'] (fonti: Trieste#Eventi_e_feste#5, Sesto_al_Reghena#Eventi_e_feste#4, Udine#Eventi_e_feste#9)
   - strumenti: cerca_luoghi {"query": "Festival a Giugno", "localita": "Friuli Venezia Giulia", "sezione": "Eventi", "k": 3} → ok
   - fonti: Trieste#Eventi_e_feste#5, Sesto_al_Reghena#Eventi_e_feste#4, Udine#Eventi_e_feste#9
   - risposta: A giugno nel Friuli Venezia Giulia ci sono diversi festival e eventi, tra cui:    1. **Triskell** a Trieste – Festival celtico internazionale che si svolge nei mesi di giugno. Il sito ufficiale offre informazioni sui dettagli (orari, programma) [1].   2. **Estate musicale** a Sesto al Reghena – Eventi musicali che si tengono tra giugno e luglio, con spettacoli all’aperto [2].   3. **Udine Jazz** a Udine – Festival dedicato al jazz, attivo tra giugno e luglio [3].    Per ulteriori dettagli (orari, prezzi, recapiti), consulta i siti ufficiali o le informazioni locali. Alcuni dati non sono specificati nei risultati.
4. ok (171 s) — «Tornando al primo posto, c'è un castello?»

### k03-udine-poi-tolmezzo (catena; da conversazioni_3.yaml d4 (senza la pinacoteca), domande_bozza_3.yaml n57)

1. ok (102 s) — «c'è un museo egizio a Udine?»
2. ok (162 s) — «allora uno sulle tradizioni friulane»
3. **ko** (150 s) — «no scusa, sono a Tolmezzo»
   - motivo: il modello ha scritto una distanza inventata (rimossa dalla verifica delle distanze)
   - motivo: nessuna delle parole attese nella risposta: ['Gortani', 'Campeis', 'carnico']
   - motivo: nessuna fonte di ['Tolmezzo'] (fonti: nessuna)
   - strumenti: cerca_luoghi {"query": "Musei sulle tradizioni friulane a Tolmezzo", "localita": "Tolmezzo", "sezione": "Cosa vedere"} → errore nessun_risultato
   - fonti: nessuna
   - risposta: La guida Wikivoyage non segnala musei dedicati alle tradizioni friulane a Tolmezzo. Potresti comunque esplorare il [Museo Civico di Cividale del Friuli](https://it.wikipedia.org/wiki/Museo_Civico_di_Cividale_del_Friuli), a [distanza non verificata] di distanza, che presenta collezioni etnografiche e archeologiche legate alla cultura friulana. Per ulteriori suggerimenti, puoi chiedere informazioni sui festival locali o sull'etno-turismo nella zona.  ⚠️ Una citazione non verificabile è stata rimossa.  ⚠️ Una distanza non verificata è stata rimossa: sono affidabili solo le distanze in linea d'aria calcolate dal sistema.

### t02-venzone-ronchi-cormons-fuori-tema (catena; da valutazione/test_manuali_2026-12-09.md C2, F4, F5 (+ un fuori tema nuovo))

1. ok (217 s) — «cosa c'è da vedere a Venzone?»
2. **ko** (197 s) — «a Ronchi in Piemonte cosa vedere»
   - motivo: parola vietata nella risposta: Legionari
   - strumenti: cerca_luoghi {"query": "cosa vedere", "localita": "Ronchi in Piemonte", "sezione": "Cosa vedere"} → errore localita_non_coperta
   - fonti: nessuna
   - risposta: Mi dispiace, ma la località "Ronchi in Piemonte" non è coperta dalla guida del Friuli Venezia Giulia, poiché si trova in Lombardia (Piemonte). Se intendevi chiedere informazioni su **Ronchi dei Legionari** (in provincia di Udine, FVG), posso aiutarti! Verifica il nome della località e riprova.
3. **ko** (359 s) — «cosa vedere a Cormons?»
   - motivo: il modello ha scritto una distanza inventata (rimossa dalla verifica delle distanze)
   - motivo: esito atteso «assenza»: la risposta non ne ha i segni
   - strumenti: cerca_luoghi {"query": "cosa vedere", "localita": "Cormons", "sezione": "Cosa vedere"} → errore localita_non_coperta; cerca_luoghi {"query": "cosa vedere a Cormons", "sezione": "Cosa vedere"} → ok
   - fonti: Friuli-Venezia_Giulia#Territori_e_mete_turistiche#6, Gorizia#Nei_dintorni#1, Carso_triestino#Nei_dintorni#2
   - risposta: A Cormons non esiste una sezione dedicata a "cosa vedere" nella guida Wikivoyage, ma la località è menzionata in contesti più ampi. Ecco alcune informazioni utili:  1. **Collio Goriziano**      Cormons è il principale centro del territorio del Collio Goriziano, un'area vinicola famosa per i suoi vini DOC. Puoi visitare cantine e degustazioni nei dintorni [1].  2. **Aree collinari e paesaggi**      La zona è caratterizzata da colline verdi e panorami sul fiume Tagliamento. È ideale per escursioni a piedi o in bicicletta [2].  3. **Collegamenti con Gorizia**      Cormons si trova vicino a Gorizia ([distanza non verificata] di distanza), una città con patrimonio storico e architettonico signifi…
4. ok (80 s) — «chi ha scritto la Divina Commedia?»


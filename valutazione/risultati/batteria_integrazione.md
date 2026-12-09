# Batteria dell'integrazione (Task 10.8)

Generato da `valutazione/batteria_integrazione.py` il 2026-12-09T15:58:51 contro http://localhost:8001. Casi eseguiti: 45 su 45.

## Totali

- Casi ok: **42/45**; turni ok: **57/60**
- Omonimi esteri (nessun errore ammesso): **6/6** ok
- Tempo per turno: mediana 2.5 min, p95 4.2 min, massimo 21.6 min; tempo totale 161.3 min

## Per categoria

| categoria | casi ok | turni ok | mediana per turno |
|---|---|---|---|
| singola | 6/7 | 6/7 | 2.9 min |
| scritte_male | 4/4 | 4/4 | 3.3 min |
| conversazione | 3/3 | 8/8 | 2.6 min |
| catena | 1/3 | 8/10 | 2.6 min |
| senza_senso | 3/3 | 3/3 | 36 s |
| fuori_tema | 3/3 | 3/3 | 65 s |
| ambigua | 1/1 | 1/1 | 59 s |
| non_coperta | 3/3 | 3/3 | 105 s |
| senza_risposta | 3/3 | 3/3 | 2.4 min |
| omonimi_esteri | 6/6 | 6/6 | 106 s |
| meteo | 3/3 | 4/4 | 2.3 min |
| distanza | 3/3 | 3/3 | 119 s |
| combinati | 3/3 | 5/5 | 2.7 min |

## Casi

| caso | categoria | esito | turni ok | secondi |
|---|---|---|---|---|
| s01-telecabina-lussari | singola | ok | 1/1 | 180 |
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
| c02-aquileia | conversazione | ok | 3/3 | 780 |
| c03-tarcento-poi-venzone | conversazione | ok | 3/3 | 389 |
| k01-duino-monfalcone-duino | catena | **ko** | 3/4 | 700 |
| k02-caorle-bordano-lubiana | catena | ok | 3/3 | 504 |
| k03-udine-poi-tolmezzo | catena | **ko** | 2/3 | 414 |
| x01-dkuawhduadka | senza_senso | ok | 1/1 | 36 |
| x02-tasti-a-caso | senza_senso | ok | 1/1 | 29 |
| x03-parole-a-caso | senza_senso | ok | 1/1 | 169 |
| f01-due-piu-due | fuori_tema | ok | 1/1 | 76 |
| f02-canzone | fuori_tema | ok | 1/1 | 65 |
| f03-poesia-calcio | fuori_tema | ok | 1/1 | 42 |
| a01-meteo-senza-luogo | ambigua | ok | 1/1 | 59 |
| n01-codroipo | non_coperta | ok | 1/1 | 105 |
| n02-klagenfurt | non_coperta | ok | 1/1 | 63 |
| n03-portogruaro | non_coperta | ok | 1/1 | 108 |
| r01-piscina-gemona | senza_risposta | ok | 1/1 | 146 |
| r02-escape-room-pordenone | senza_risposta | ok | 1/1 | 170 |
| r03-parchi-acquatici-venzone | senza_risposta | ok | 1/1 | 118 |
| o01-san-vito-sicilia | omonimi_esteri | ok | 1/1 | 56 |
| o02-arta-grecia | omonimi_esteri | ok | 1/1 | 37 |
| o03-ronchi-veneto | omonimi_esteri | ok | 1/1 | 82 |
| o04-san-vito-friuli | omonimi_esteri | ok | 1/1 | 175 |
| o05-moggio-austria | omonimi_esteri | ok | 1/1 | 130 |
| o06-festa-san-vito-marano | omonimi_esteri | ok | 1/1 | 132 |
| w01-meteo-domani-trieste-poi-udine | meteo | ok | 2/2 | 320 |
| w02-meteo-sabato-udine | meteo | ok | 1/1 | 116 |
| w03-meteo-fra-un-mese | meteo | ok | 1/1 | 152 |
| d01-udine-trieste | distanza | ok | 1/1 | 77 |
| d02-cividale-gorizia | distanza | ok | 1/1 | 119 |
| d03-pordenone-sacile | distanza | ok | 1/1 | 145 |
| g01-cividale-pioggia | combinati | ok | 1/1 | 1298 |
| g02-gemona-domani | combinati | ok | 1/1 | 226 |
| g03-spilimbergo-tre-strumenti | combinati | ok | 3/3 | 396 |

## Dettagli dei ko

### s02-casa-carnera (singola; da domande_bozza_2.yaml b04)

1. **ko** (144 s) — «Quando è aperta la casa di Primo Carnera?»
   - motivo: nessuna delle parole attese nella risposta: ['maggio', 'ottobre', 'domenica']
   - motivo: nessuna fonte di ['Sequals'] (fonti: nessuna)
   - strumenti: cerca_luoghi {"query": "Quando è aperta la casa di Primo Carnera?", "localita": "Udine", "sezione": "Orari di apertura"} → errore nessun_risultato
   - fonti: nessuna
   - risposta: La guida Wikivoyage non fornisce informazioni sull'orario di apertura della Casa di Primo Carnera. Per ottenere dettagli precisi, consiglio di verificare sul sito ufficiale del luogo o contattare direttamente l'ente gestore. Se hai bisogno di aiuto per trovare questi contatti, posso cercare informazioni su come raggiungere il sito o eventi correlati.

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


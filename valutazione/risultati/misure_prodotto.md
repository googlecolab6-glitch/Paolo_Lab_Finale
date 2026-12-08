# Misure del prodotto

## Motore da file (Task 9.2)

Dati: `data/rag/` (localita.json, chunks.jsonl, manifesto.json) + collezione `fvg_bge-m3`; 827 ricerche (tutti i gruppi di `misure_ricerca.prove()` più le schede 5 e 6, chiamate come in `misure_indice.cerca`), k = 5, tolleranza 1e-06.

- chunk letti dal file uguali ai chunk della cache: **True**; `valida()` sulla collezione vera: **True**
- **differenze con il motore di `sistema_rag.py`: 0** su 827 ricerche (scarto massimo dei punteggi 0.00e+00)

| fase di `crea_motore` | tempo |
|---|---|
| leggere manifesto, località e chunk (file) | 0.06 s |
| aprire Qdrant incorporato | 0.41 s |
| `IndiceQdrant.valida()` (3.351 chunk) | 0.035 s |
| caricare bge-m3 | 2.20 s |
| **`crea_motore()` intero** (con il costo di `Motore.__init__`) | **3.32 s** |

`cerca_luoghi` (modello vero, k automatico, filtri della domanda): mediana 621 ms, p95 807 ms, massimo 2506 ms (criterio: p95 <= 2 s).

## Località scritte male (Task 9.5)

Generato da `valutazione/misure_prodotto.py --refusi` (codice in `valutazione/misure_refusi.py`). Prima = `domanda.py` del commit 7bc2821 (Task 9.2), dopo = codice attuale.

**(B) misure 3 e 4 insieme, dopo: 0 sbagliate su 608 correzioni (0.00%)** (criterio §14.8: sotto l'1%).

### Misura 3: località nel testo con refusi (305 domande)

| codice | giusta | sbagliata | nessuna |
|---|---|---|---|
| prima | 246 | 0 | 59 |
| dopo | 246 | 0 | 59 |

Con il refuso sul nome della località: 149 domande; dopo, località trovata (corretta) in 104, sbagliata in 0.

Perse prima: 59; recuperate dopo: **0**; giuste prima e perse dopo: **0**.

| id | domanda | attesa | prima | dopo |
|---|---|---|---|---|
| b02/1 | orrai museeo archeologio a Aquilae | Aquileia | – | – |
| b07/1 | frmacia in centro aperta il sabato mattina a Ude | Udine | – | – |
| n26/1 | csa c'è a fnie novembre a Travisio | Tarvisio | – | – |
| n35/1 | birrifiicio a Foorni di Sopra | Forni di Sopra | – | – |
| n36/1 | dove compro il prosciutto a San Dainele | San Daniele del Friuli | – | – |
| c2.3/1 | orari del santuario a Monnte Lussrai | Monte Lussari | – | – |
| c3.2/1 | pezzo mueso archeologico nazionale a Aquilea | Aquileia | – | – |
| c3.3/1 | muuseo gratis a Aquilea | Aquileia | – | – |
| c3.4/1 | coe arrivare in teno a Aquilae | Aquileia | – | – |
| c5.3/1 | fesat in autunno a Venzno | Venzone | – | – |
| c6.6/1 | autobus da Trieste a Val Rosaandra | Val Rosandra | – | – |
| d2.2/1 | rifugio con perrcorso faccile a Froni di Soppra | Forni di Sopra | – | – |
| d2.3/1 | comprare fromaggio di malga a Forni di Sopar | Forni di Sopra | – | – |
| d2.4/1 | come arrivare in teno a Forni di Sora | Forni di Sopra | – | – |
| b02/2 | orarri museo archeologico a Aquilea | Aquileia | – | – |
| b26/2 | caarnevale con mascheere tradizionlai a Sapda | Sappada | – | – |
| c2.3/2 | orari del santuario a Motne Lussai | Monte Lussari | – | – |
| c3.1/2 | orri musseo archeologico a Aquilea | Aquileia | – | – |
| c3.2/2 | preezzo museo archeologico nazionale a Aquilae | Aquileia | – | – |
| c6.6/2 | auobus da Trieste a Val Rosandrra | Val Rosandra | – | – |
| d2.2/2 | rfiugio con percorso faccile a Forni di Sopa | Forni di Sopra | – | – |
| d2.3/2 | comprare formaggio di malga a Fori di Sopra | Forni di Sopra | – | – |
| d2.4/2 | come arrviare in treno a Forni di Spora | Forni di Sopra | – | – |
| d4.3/2 | museo slule tradizioni poopolari a Tlomezo | Tolmezzo | – | – |
| b02/3 | orari museo archeologico a Aquila | Aquileia | – | – |
| b40/3 | Is theer a synaagogue a Triste | Trieste | – | – |
| n35/3 | birrificio a Foorni di Spra | Forni di Sopra | – | – |
| n36/3 | dvoe compro il prosciutto a San Danieel | San Daniele del Friuli | – | – |
| c2.3/3 | orari del santuario a Monte Lusssari | Monte Lussari | – | – |
| c3.1/3 | oari museo archeoologico a Aqiulea | Aquileia | – | – |
| c3.2/3 | prezzo museo archeologico nazoinale a Aquilea | Aquileia | – | – |
| c3.3/3 | museo graatis a Aquilea | Aquileia | – | – |
| c3.4/3 | come arrivare in treno a Aquilea | Aquileia | – | – |
| c6.6/3 | autous da Trieeste a Val Rosndra | Val Rosandra | – | – |
| c7.6/3 | evneto ad agossto a Gorizzai | Gorizia | – | – |
| d2.3/3 | comprre formaggio di mala a Fori di Soppra | Forni di Sopra | – | – |
| d4.3/3 | museeo sulle tradizioni popolari a Tolmeoz | Tolmezzo | – | – |
| b02/4 | oari mseo arheologico a Aquilea | Aquileia | – | – |
| b19/4 | cosa c'è il 16 giuugno a Triste | Trieste | – | – |
| n36/4 | dove compro il prosciutto a San Danilee | San Daniele del Friuli | – | – |
| c3.1/4 | orari museo archelogico a Aquilea | Aquileia | – | – |
| c3.2/4 | prezzo mueso archeologiico nazionale a Aquilea | Aquileia | – | – |
| c3.3/4 | mueo gratis a Aquilea | Aquileia | – | – |
| c3.4/4 | come arrivare in treno a Aquilea | Aquileia | – | – |
| c6.6/4 | autobbus da Trieste a Val Rosandra | Val Rosandra | – | – |
| d2.2/4 | rifugio con percorso facile a Forni di Spra | Forni di Sopra | – | – |
| d2.4/4 | coome arriavre in treno a Froni di Spora | Forni di Sopra | – | – |
| n35/5 | birrificiio a Foni di Sopra | Forni di Sopra | – | – |
| n36/5 | dove commpro il porsciutto a San Daneile | San Daniele del Friuli | – | – |
| c2.3/5 | orair del sanntuario a Monte Lusasri | Monte Lussari | – | – |
| c3.1/5 | oari musseo archeologico a Aquila | Aquileia | – | – |
| c3.2/5 | prezzo museo archeolgico nazzionale a Aquilea | Aquileia | – | – |
| c3.3/5 | mueso grats a Aquilae | Aquileia | – | – |
| c5.2/5 | cosa vedere a Venzno | Venzone | – | – |
| c5.3/5 | festa in autunno a Venozn | Venzone | – | – |
| c6.6/5 | auotbus da Triesste a Val Rsandra | Val Rosandra | – | – |
| d2.3/5 | comprare formaggio di malag a Forin di Soopra | Forni di Sopra | – | – |
| d2.4/5 | comme arrviare in trenno a Foni di Soopra | Forni di Sopra | – | – |
| d5.5/5 | castello a Dino | Duino | – | – |

### Misura 4: località nel filtro con un refuso

129 titoli e alias (aree escluse), 516 varianti (seme 20261208).

| codice | lunghezza del nome | giusta | sbagliata | incerta (giusta fra i suggerimenti) | incerta (giusta assente) | persa | altro nome esatto |
|---|---|---|---|---|---|---|---|
| prima | ≤ 5 | 34 | 1 | 0 | 0 | 12 | 1 |
| prima | 6–7 | 104 | 0 | 0 | 0 | 12 | 0 |
| prima | ≥ 8 | 350 | 0 | 0 | 0 | 2 | 0 |
| prima | tutte | 488 | 1 | 0 | 0 | 26 | 1 |
| dopo | ≤ 5 | 38 | 0 | 9 | 0 | 0 | 1 |
| dopo | 6–7 | 114 | 0 | 2 | 0 | 0 | 0 |
| dopo | ≥ 8 | 352 | 0 | 0 | 0 | 0 | 0 |
| dopo | tutte | 504 | 0 | 11 | 0 | 0 | 1 |

Sbagliate o altro nome esatto (prima): trs (da trst) → Aeroporto di Trieste-Ronchi dei Legionari; trsy (da trst) → Aeroporto di Trieste-Ronchi dei Legionari

Sbagliate o altro nome esatto (dopo): trs (da trst) → Aeroporto di Trieste-Ronchi dei Legionari

### Misura 5: correzioni false

Correzioni = località trovate nel testo che non sono un nome esatto. (A) parola giusta diventata località; (B) refuso di una località portato su un'altra; (C) refuso di una parola che non è un luogo diventato località.

| insieme | testi | codice | giuste | (A) | (B) | (C) |
|---|---|---|---|---|---|---|
| (a) set e prova di stress | 6269 | prima | 1423 | 34 | 22 | 63 |
| (a) set e prova di stress | 6269 | dopo | 1428 | 34 | 17 | 58 |
| (b) 76 parole italiane o comuni a una lettera da un nome, 6 frasi | 456 | prima | 0 | 0 | 0 | 0 |
| (b) 76 parole italiane o comuni a una lettera da un nome, 6 frasi | 456 | dopo | 0 | 0 | 0 | 0 |
| (d) 2539 parole rare della guida, 10 frasi | 25390 | prima | 0 | 370 | 0 | 0 |
| (d) 2539 parole rare della guida, 10 frasi | 25390 | dopo | 0 | 300 | 0 | 0 |
| (d) 259 nomi propri, di locali e di abitanti, 16 frasi | 4144 | prima | 0 | 96 | 0 | 0 |
| (d) 259 nomi propri, di locali e di abitanti, 16 frasi | 4144 | dopo | 0 | 24 | 0 | 0 |
| (e) 911 forme flesse generate fuori vocabolario, 1 frase | 911 | prima | 0 | 50 | 0 | 0 |
| (e) 911 forme flesse generate fuori vocabolario, 1 frase | 911 | dopo | 0 | 41 | 0 | 0 |

Parole corrette fuori dalle giuste (le (A) del gruppo (a) vengono da refusi scritti apposta nei set: da controllare a mano):

- (a) set e prova di stress, prima, (A) 13 parole: brodano → Bordano; clauzeto → Clauzetto; gorizzia → Gorizia; mugia → Muggia; pordenon → Pordenone; sapada → Sappada; sauirs → Sauris; spilinbergo → Spilimbergo; tarviso → Tarvisio; tolmezo → Tolmezzo; udin → Udine; udne → Udine; venzon → Venzone
- (a) set e prova di stress, prima, (B) 19 parole: firuli → Friuli (da «friuli»); fiuli → Friuli (da «friuli»); friiuli → Friuli (da «friuli»); frili → Friuli (da «friuli»); frilui → Friuli (da «friuli»); friuuli → Friuli (da «friuli»); frriuli → Friuli (da «friuli»); fruili → Friuli (da «friuli»); fruli → Friuli (da «friuli»); graado → Grado (Italia) (da «grado»); grdao → Grado (Italia) (da «grado»); grdo → Grado (Italia) (da «grado»); lgnano → Lignano Sabbiadoro (da «lignano»); lignanno → Lignano Sabbiadoro (da «lignano»); lignaon → Lignano Sabbiadoro (da «lignano»); lignno → Lignano Sabbiadoro (da «lignano»); linano → Lignano Sabbiadoro (da «lignano»); prodeone → Preone (da «pordenone»); traivsio → Travesio (da «tarvisio»)
- (a) set e prova di stress, prima, (C) 12 parole: aqilea → Aquileia (da «aquilea»); aqquilea → Aquileia (da «aquilea»); aquiea → Aquileia (da «aquilea»); aquiilea → Aquileia (da «aquilea»); aquileea → Aquileia (da «aquilea»); aquillea → Aquileia (da «aquilea»); aqulea → Aquileia (da «aquilea»); aqulia → Aquileia (da «aquilea»); aqulilea → Aquileia (da «aquilea»); aquuilea → Aquileia (da «aquilea»); auilea → Aquileia (da «aquilea»); torppo → Toppo (Travesio) (da «troppo»)
- (a) set e prova di stress, dopo, (A) 13 parole: brodano → Bordano; clauzeto → Clauzetto; gorizzia → Gorizia; mugia → Muggia; pordenon → Pordenone; sapada → Sappada; sauirs → Sauris; spilinbergo → Spilimbergo; tarviso → Tarvisio; tolmezo → Tolmezzo; udin → Udine; udne → Udine; venzon → Venzone
- (a) set e prova di stress, dopo, (B) 14 parole: firuli → Friuli (da «friuli»); fiuli → Friuli (da «friuli»); friiuli → Friuli (da «friuli»); frili → Friuli (da «friuli»); friuuli → Friuli (da «friuli»); frriuli → Friuli (da «friuli»); fruili → Friuli (da «friuli»); graado → Grado (Italia) (da «grado»); grdao → Grado (Italia) (da «grado»); grdo → Grado (Italia) (da «grado»); lgnano → Lignano Sabbiadoro (da «lignano»); linano → Lignano Sabbiadoro (da «lignano»); prodeone → Preone (da «pordenone»); traivsio → Travesio (da «tarvisio»)
- (a) set e prova di stress, dopo, (C) 10 parole: aqilea → Aquileia (da «aquilea»); aqquilea → Aquileia (da «aquilea»); aquiilea → Aquileia (da «aquilea»); aquileea → Aquileia (da «aquilea»); aquillea → Aquileia (da «aquilea»); aqulea → Aquileia (da «aquilea»); aqulilea → Aquileia (da «aquilea»); aquuilea → Aquileia (da «aquilea»); auilea → Aquileia (da «aquilea»); torppo → Toppo (Travesio) (da «troppo»)
- (d) 2539 parole rare della guida, 10 frasi, prima, (A) 37 parole: andreas → Andreis; andres → Andreis; avenzon → Venzone; avenzone → Venzone; bordan → Bordano; contovel → Contovello; cordovaro → Cordovado; glemona → Gemona del Friuli; goriza → Gorizia; goriziane → Gorizia; goriziani → Gorizia; grando → Grado (Italia); lignan → Lignano Sabbiadoro; magredile → Magredi del Cellina; magredili → Magredi del Cellina; malborghet → Malborghetto-Valbruna; maniaco → Maniago; monfalconi → Monfalcone; paularino → Paularo; pordenonesi → Pordenone; preon → Preone; proseco → Prosecco; sacilese → Sacile; sapada → Sappada; sornico → Sgonico; spilimbegro → Spilimbergo; squalus → Sequals; tarviasiano → Tarvisiano; terst → Trieste; tisanotta → Latisanotta; tors → Aeroporto di Trieste-Ronchi dei Legionari; triest → Trieste; udin → Udine; venzonese → Venzone; verzegnas → Verzegnis; vignano → Lignano Sabbiadoro; zugliano → Zuglio
- (d) 2539 parole rare della guida, 10 frasi, dopo, (A) 30 parole: andreas → Andreis; andres → Andreis; avenzon → Venzone; avenzone → Venzone; bordan → Bordano; contovel → Contovello; cordovaro → Cordovado; glemona → Gemona del Friuli; goriza → Gorizia; grando → Grado (Italia); lignan → Lignano Sabbiadoro; magredile → Magredi del Cellina; magredili → Magredi del Cellina; malborghet → Malborghetto-Valbruna; maniaco → Maniago; monfalconi → Monfalcone; preon → Preone; proseco → Prosecco; sapada → Sappada; sornico → Sgonico; spilimbegro → Spilimbergo; squalus → Sequals; tarviasiano → Tarvisiano; terst → Trieste; tisanotta → Latisanotta; tors → Aeroporto di Trieste-Ronchi dei Legionari; triest → Trieste; udin → Udine; verzegnas → Verzegnis; vignano → Lignano Sabbiadoro
- (d) 259 nomi propri, di locali e di abitanti, 16 frasi, prima, (A) 8 parole: gemonesi → Gemonese; goriziani → Gorizia; pordenonesi → Pordenone; sacilese → Sacile; sacilesi → Sacile; tarvisiani → Tarvisiano; venzonese → Venzone; venzonesi → Venzone
- (d) 259 nomi propri, di locali e di abitanti, 16 frasi, dopo, (A) 2 parole: gemonesi → Gemonese; tarvisiani → Tarvisiano
- (e) 911 forme flesse generate fuori vocabolario, 1 frase, prima, (A) 50 parole: ampiezzo → Ampezzo (Italia); andrei → Andreis; andremi → Andreis; andreti → Andreis; aquileiesa → Aquileia; aquili → Aquileia; avifauno → Aviano; aymaro → Amaro; azmaro → Amaro; barci → Barcis; bardano → Bordano; biscii → Borgo Grotta Gigante; bordana → Bordano; bordani → Bordano; budine → Udine; camaro → Amaro; fagiana → Fagagna; fiumicella → Fiumicello; fiumicelleso → Fiumicello; fiumicelli → Fiumicello; glauco → Lauco; magreda → Magredi del Cellina; magrede → Magredi del Cellina; magredo → Magredi del Cellina; monfalconesa → Monfalcone; monfalconeso → Monfalcone; muggina → Muggia; palazza → Paluzza; piccina → Opicina; porca → Porcia; pordenonesa → Pordenone; potrebba → Pontebba; predone → Preone; prosecca → Prosecco; prosecci → Prosecco; resiza → Resia; rigato → Rigolato; riscii → Borgo Grotta Gigante; sappiama → Sappada; sappiana → Sappada; sappiata → Sappada; scappana → Sappada; scappara → Sappada; traversi → Travesio; triesta → Trieste; triesti → Trieste; tuppo → Toppo (Travesio); viaro → Vivaro; vivao → Vivaro; viviparo → Vivaro
- (e) 911 forme flesse generate fuori vocabolario, 1 frase, dopo, (A) 41 parole: ampiezzo → Ampezzo (Italia); andrei → Andreis; andremi → Andreis; andreti → Andreis; aymaro → Amaro; azmaro → Amaro; barci → Barcis; bardano → Bordano; biscii → Borgo Grotta Gigante; bordana → Bordano; bordani → Bordano; budine → Udine; camaro → Amaro; fagiana → Fagagna; fiumicella → Fiumicello; fiumicelli → Fiumicello; glauco → Lauco; magreda → Magredi del Cellina; magrede → Magredi del Cellina; magredo → Magredi del Cellina; muggina → Muggia; palazza → Paluzza; porca → Porcia; predone → Preone; prosecca → Prosecco; prosecci → Prosecco; resiza → Resia; rigato → Rigolato; riscii → Borgo Grotta Gigante; sappiama → Sappada; sappiana → Sappada; sappiata → Sappada; scappana → Sappada; scappara → Sappada; traversi → Travesio; triesta → Trieste; triesti → Trieste; tuppo → Toppo (Travesio); viaro → Vivaro; vivao → Vivaro; viviparo → Vivaro

### Misura 6: parole vere passate come filtro `localita` ((A) nel filtro)

59275 parole: 56626 italiane o comuni, 2649 rare della guida o nomi propri, di locali e di abitanti (insiemi (d) della misura 5). Sicura = si cerca in quella località senza dirlo all'utente (correzione falsa); incerta = "località non coperta" con la località fra i suggerimenti; nessuna = "località non coperta".

| codice | sicura (A) | incerta | nessuna |
|---|---|---|---|
| prima | 101 | 0 | 59174 |
| dopo | 0 | 639 | 58636 |

Esempi di (A) (prima, primi 30): allignano → Lignano Sabbiadoro; ampezzano → Ampezzo (Italia); aquila → Aquileia; aquile → Aquileia; avviando → Aviano; avviano → Aviano; avvisano → Aviano; bordato → Bordano; carina → Carnia; carni → Carnia; carnica → Carnia; carnitas → Carnia; collegio → Collio (territorio); colli → Collio (territorio); collo → Collio (territorio); cresia → Resia; dine → Udine; eresia → Resia; fianco → Frisanco; franco → Frisanco; friulani → Friuli; goriziana → Gorizia; goriziano → Gorizia; grad → Grado (Italia); laotiana → Latisana; latina → Latisana; laut → Claut; maro → Amaro; martedi → Magredi del Cellina; monfalconese → Monfalcone

Esempi di (A) (dopo, primi 30): nessuno

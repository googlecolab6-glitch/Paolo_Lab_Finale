# Prova di conversazioni.yaml (`Motore` di rag_fvg.ricerca, indice in memoria)

Posizione = rango del primo passaggio atteso. "=": la domanda è già autonoma. "–": nessun passaggio atteso.

| turno | scritta dall'utente | pos. | riscritta con il contesto | pos. |
|---|---|---|---|---|
| c1.1 | Dove posso vedere farfalle vive? | 1 | = | = |
| c1.2 | e lì si può anche dormire? | – | dove dormire @Bordano | 1 |
| c2.1 | Quanto costa la telecabina del Monte Lussari? | 1 | = | = |
| c2.2 | e a piedi quanto ci si mette? | – | quanto tempo ci vuole a piedi per salire al Monte Lussari | 1 |
| c2.3 | il santuario quando è aperto? | 2 | orari del santuario @Monte Lussari | 1 |
| c3.1 | orari museo archeologico @Aquilea | 1 | = | = |
| c3.2 | e quanto costa? | – | prezzo museo archeologico nazionale @Aquilea | 1 |
| c3.3 | c'è un museo gratis? | 1 | museo gratis @Aquilea | 1 |
| c3.4 | come ci arrivo in treno? | – | come arrivare in treno @Aquilea | 1 |
| c4.1 | escape room @Pordenone | – | = | = |
| c4.2 | allora un festival di libri? | 1 | festival di libri @Pordenone | 1 |
| c4.3 | e uno di cinema? | 3 | festival di cinema @Pordenone | 1 |
| c5.1 | cosa vedere @Tarcento | non coperta | = | = |
| c5.2 | e a Venzone? | 1 | cosa vedere @Venzon | 1 |
| c5.3 | c'è qualche festa in autunno? | 3 | festa in autunno @Venzon | 1 |
| c5.4 | dove mangio cucina tipica? | 3 | ristorante di cucina tipica friulana @Venzon | 1 |
| c6.1 | Cosa sono le osmize? | 1 | = | = |
| c6.2 | che vino si beve lì? | 1 | vino tipico del Carso | 1 |
| c6.3 | campo di concentramento da visitare @Trieste | 1 | = | = |
| c6.4 | è a pagamento? | – | la Risiera di San Sabba è a pagamento? @Trieste | 1 |
| c6.5 | ci sono feste a giugno? | 5 | eventi a giugno @Trieste | 2 |
| c6.6 | Il giorno dopo vorrei andare in Val Rosandra, che autobus prendo? | 1 | autobus da Trieste @Val Rosandra | 1 |
| c7.1 | Ci sono le terme? @Grado | 1 | = | = |
| c7.2 | e un campeggio? | – | campeggio @Grado | 1 |
| c7.3 | posso noleggiare una bici? | – | noleggio biciclette @Grado | 1 |
| c7.4 | Poi ci spostiamo a Gorizia: c'è un parcheggio gratis? | 1 | parcheggio gratis @Gorizzia | 1 |
| c7.5 | dove si mangia tanto? | – | trattoria con porzioni abbondanti @Gorizzia | 1 |
| c7.6 | che evento c'è ad agosto? | – | evento ad agosto @Gorizzia | 1 |
| c7.7 | Tornando al primo posto, c'è una processione in barca? | 3 | processione in barca @Grado | 1 |
| c7.8 | e ci si arriva in treno? | – | come arrivare in treno @Grado | 1 |

Turni autonomi, atteso nei primi 5: 6 su 6

Turni che dipendono dal contesto, atteso nei primi 5: scritti dall'utente 12, riscritti 22, su 22

## Primi 5 risultati per turno

### c1 — Corta: farfalle a Bordano (2 turni)

**Turno 1.** Atteso: Casa delle Farfalle, Bordano

scritta: `Dove posso vedere farfalle vive?`

1. 0.890  Bordano › Cosa vedere: Casa delle Farfalle Sorge al centro del paese ed è un vero e proprio museo vivente di questi insetti. La casa, dove si riproducono oltre 400 specie di farfalle, è divisa 
2. 0.789  Bordano › Cosa vedere: Murales A Bordano sono presenti numerosi murales (231) che toccano varie tematiche ma soprattutto farfalle, che sono in pratica diventate l'anima stessa del paese. Per mo

**Turno 2.** Atteso: Albergo Trattoria Alla Terrazza

scritta: `e lì si può anche dormire?`

1. 0.660  Percorso Vecchia Strada della Valcellina › Dove dormire: Fare riferimento agli esercizi di Barcis.
2. 0.607  Alta Via Resiana › Dove dormire: Bivacco Marussich
3. 0.602  Alta Via Resiana › Dove dormire: Bivacco Franco Costantini
4. 0.590  Sentiero naturalistico Piave - Val Sesis › Dove dormire: Rifugio Piani del Cristo
5. 0.589  Sentiero naturalistico Piave - Val Sesis › Dove dormire: Rifugio Sorgenti del Piave

riscritta: `dove dormire @Bordano`

1. 0.267  Bordano › Dove alloggiare: Albergo Trattoria Alla Terrazza Nei pressi del lago di Cavazzo. Indirizzo: Via Principale, 87

### c2 — Corta: salita al Lussari (3 turni)

**Turno 1.** Atteso: 14 € andata e ritorno

scritta: `Quanto costa la telecabina del Monte Lussari?`

1. 0.970  Sentiero del Pellegrino (Monte Lussari) › Introduzione: Telecabina Monte Lussari Collega Monte Lussari a Camporosso. Indirizzo: Camporosso di Tarvisio Prezzo: 14 € andata e ritorno
2. 0.824  Monte Lussari › Cosa vedere: Santuario Orari: Il santuario è aperto quando è in funzione la telecabina
3. 0.801  Monte Lussari › Come arrivare: Autostrada A23: uscita Tarvisio sud. Seguire le indicazioni per Camporosso, paese della Val Canale, dove si parcheggerà l'auto: Monte Lussari è raggiungibile solo a piedi
4. 0.785  Tarvisio › Cosa fare: Pista sciistica "Di Prampero" e pista "Alpe Limerza" Nel territorio di Tarvisio sono presenti alcuni noti impianti sciistici, in particolare la famosa pista "Di Prampero"
5. 0.779  Sentiero del Pellegrino (Monte Lussari) › Cosa vedere: Santuario di Monte Lussari Orari: Il santuario è aperto quando è in funzione la telecabina

**Turno 2.** Atteso: circa 3 ore, 1000 m di dislivello

scritta: `e a piedi quanto ci si mette?`

1. 0.602  Monte Lussari › Come spostarsi: Solo a piedi.
2. 0.601  Grado (Italia) › Come spostarsi: Il centro storico è quasi interamente pedonale e i parcheggi maggiori sono decentrati. Il modo ideale per muoversi è quindi a piedi, lasciando l'auto in periferia e raggi
3. 0.589  Aquileia › Cosa fare: Passeggiate a piedi Sono disponibili diversi percorsi a piedi per visitare tutto ad Aquileia
4. 0.587  Poffabro › Cosa fare: Tennis, passeggiate a piedi e in mountain bike, escursioni di diverso livello (facili o per escursionisti esperti attrezzati), arrampicate alpinistiche, palestra di rocci
5. 0.587  Gradisca d'Isonzo › Come spostarsi: La città è così piccola da potersi spostare a piedi o in bici.

riscritta: `quanto tempo ci vuole a piedi per salire al Monte Lussari`

1. 0.692  Monte Lussari › Come arrivare: Il borgo è raggiungibile a piedi, attraverso il "Sentiero del Pellegrino", che si snoda tra i boschi della foresta di Tarvisio (da Camporosso (a 810 m.) prendere il senti
2. 0.586  Monte Lussari › Come spostarsi: Solo a piedi.

**Turno 3.** Atteso: quando è in funzione la telecabina

scritta: `il santuario quando è aperto?`

1. 0.845  Sentiero del Pellegrino (Monte Lussari) › Cosa vedere: Santuario di Monte Lussari Orari: Il santuario è aperto quando è in funzione la telecabina
2. 0.834  Monte Lussari › Cosa vedere: Santuario Orari: Il santuario è aperto quando è in funzione la telecabina
3. 0.765  Lauco › Cosa vedere: Santuario della Madonna di Trava risalente al 1660, il santuario è legato ad una singolare leggenda; si diceva infatti che vi venissero fatti rinascere i bambini morti ne
4. 0.763  Periferia nord di Trieste › Cosa vedere: Santuario mariano di Monte Grisa Tempio Nazionale a Maria Madre e Regina, in sloveno Marijino svetišče na Vejni Fu progettato dall'architetto Antonio Guacci su schizzo de
5. 0.740  Raveo › Cosa vedere: Santuario della Madonna del Monte Castellano Sorto nel 1619 sul luogo di un'antica chiesetta dedicata alla maternità di Maria, è tramandato come luogo di un'apparizione. 

riscritta: `orari del santuario @Monte Lussari`

1. 0.839  Monte Lussari › Cosa vedere: Santuario Orari: Il santuario è aperto quando è in funzione la telecabina

### c3 — Media: Aquileia, con refuso nella località (4 turni)

**Turno 1.** Atteso: mar-dom 8:30-19:30

scritta: `orari museo archeologico @Aquilea`

1. 0.811  Aquileia › Cosa vedere: Museo archeologico nazionale Una vasta collezione di reperti: statue, mosaici, rilievi, sarcofagi e altri oggetti rinvenuti in tempi diversi negli scavi di Aquileia. Uno 
2. 0.655  Aquileia › Cosa vedere: Museo nazionale paleocristiano Dal 1961 è ospitato all'interno di un ex convento delle benedettine. Il monastero stesso fu fondato nel IX secolo e secolarizzato nel 1762,
3. 0.643  Aquileia › Cosa vedere: Aquileia ha un patrimonio artistico e culturale di enorme importanza tanto che la Basilica e l'area archeologica sono parte del Patrimonio dell'UNESCO. Dai resti della ci
4. 0.637  Aquileia › Cosa vedere: Chiesa di Sant'Antonio Nel recinto della villa è incorporata una graziosa chiesetta seicentesca, che ospita il Museo Archeologico Nazionale. Indirizzo: Strada Provinciale
5. 0.613  Aquileia › Cosa vedere: Palazzo episcopale Domus L'area archeologica più recente aperta al pubblico (2016) è situata in un'ex stalla (stalla Violino) ed è composta da due piani. In quello superi

**Turno 2.** Atteso: 6 €, 12 € con la Basilica

scritta: `e quanto costa?`

1. 0.537  Trieste › Come spostarsi: Trieste dispone di una cinquantina di linee di autobus della Trieste Trasporti e le linee marittime per Muggia o Grignano/Miramare. Nelle ore notturne la maggior parte de
2. 0.533  Aeroporto di Trieste-Ronchi dei Legionari › Come arrivare: P2 Dotato di oltre 650 posti auto, è adatto per viaggi medio-lunghi. Prezzo: Da 0 a 10 minuti di sosta: 1,00 €; da 11 a 30 minuti di sosta: 2,00 €; da 31 a 60 minuti di s
3. 0.530  Aeroporto di Trieste-Ronchi dei Legionari › Come arrivare: P1 Dotato di oltre 400 posti auto, è il più economico per soste lunghe. Prenotabile solamente online. Prezzo: Da 0 a 10 minuti di sosta: 1,00 €; da 11 a 30 minuti di sost
4. 0.530  Aeroporto di Trieste-Ronchi dei Legionari › Come arrivare: P4 Riservato per soste brevi e agli accompagnatori. Qui sono permessi max 3 transiti giornalieri e 12 mensili. Prezzo: Da 0 a 10 minuti di sosta: 1,00 €; da 11 a 30 minut
5. 0.526  Aeroporto di Trieste-Ronchi dei Legionari › Come arrivare: P7 Parcheggio multipiano coperto da 500 posti auto. Prezzo: Gratuito i primi 10 minuti di sosta; da 11 a 30 minuti di sosta: 2,00 €; da 31 a 60 minuti di sosta: 2,00 €; 2

riscritta: `prezzo museo archeologico nazionale @Aquilea`

1. 0.832  Aquileia › Cosa vedere: Museo archeologico nazionale Una vasta collezione di reperti: statue, mosaici, rilievi, sarcofagi e altri oggetti rinvenuti in tempi diversi negli scavi di Aquileia. Uno 
2. 0.652  Aquileia › Cosa vedere: Museo nazionale paleocristiano Dal 1961 è ospitato all'interno di un ex convento delle benedettine. Il monastero stesso fu fondato nel IX secolo e secolarizzato nel 1762,

**Turno 3.** Atteso: Museo nazionale paleocristiano, gio-dom 8:30-13:30

scritta: `c'è un museo gratis?`

1. 0.865  Aquileia › Cosa vedere: Museo nazionale paleocristiano Dal 1961 è ospitato all'interno di un ex convento delle benedettine. Il monastero stesso fu fondato nel IX secolo e secolarizzato nel 1762,
2. 0.793  Aquileia › Cosa vedere: Decumano Aratria Galla Un tratto di strada romana accanto al foro. Prezzo: gratis
3. 0.780  Centro di Trieste › Cosa vedere: Museo Commerciale Gestito ed allestito dalla C.C.I.A.A. di Trieste illustra la vita economica della città dalla fine della dominazione asburgica. Piccolo museo, non molto
4. 0.725  Borgo Grotta Gigante › Cosa vedere: Museo Scientifico Speleologico Punto obbligato di accesso per la Grotta Gigante, al suo interno troverete l'esposizione dedicata a temi scientifici quali geologia, paleon
5. 0.698  Borgo Grotta Gigante › Cosa vedere: Grotta Gigante Una grande grotta turistica contenente la sala naturale più grande al mondo: un singolo vano alto circa 114 metri, lungo 280 metri e largo 76,3 metri, inse

riscritta: `museo gratis @Aquilea`

1. 0.838  Aquileia › Cosa vedere: Museo nazionale paleocristiano Dal 1961 è ospitato all'interno di un ex convento delle benedettine. Il monastero stesso fu fondato nel IX secolo e secolarizzato nel 1762,
2. 0.738  Aquileia › Cosa vedere: Decumano Aratria Galla Un tratto di strada romana accanto al foro. Prezzo: gratis

**Turno 4.** Atteso: treno fino a Cervignano, poi bus

scritta: `come ci arrivo in treno?`

1. 0.815  Maniago › Come arrivare: Stazione autobus Nel piazzale esterno della stazione c'è la stazione degli autobus che collegano la città ad altre località, quali Spilimbergo, Pordenone e le circostanti
2. 0.812  Lignano Pineta › Come arrivare: * Da Mestre prendere il treno in direzione Trieste e scendere alla stazione di Latisana. Da qui si prosegue con l'autobus per Lignano (20 km circa) che parte ogni mezz'or
3. 0.808  Trieste › Come arrivare: * Stazione di Trieste Centrale – Piazza della Libertà 8, a cinque minuti a piedi dal centro città. Trieste è il capolinea della rete ferroviaria del Nordest. Quasi ogni o
4. 0.808  Sequals › Come arrivare: * Le stazioni ferroviarie più vicine sono quelle di Udine, Pordenone o Casarsa della Delizia (proseguimento in corriera)
5. 0.807  Udine › Come arrivare: * Stazione di Udine – È attivo un collegamento Frecciargento con Roma ed un collegamento Frecciabianca con Milano, mentre da Venezia e da Trieste partono ogni ora treni r

riscritta: `come arrivare in treno @Aquilea`

1. 0.944  Aquileia › Come arrivare: * Aquileia non ha stazione ferroviaria. La stazione più vicina è quella di Cervignano, sulla linea Venezia - Trieste, e dista circa 8 km dalla città. Una volta giunti in 
2. 0.872  Aquileia › Come arrivare: Gli aeroporti più vicini sono: * Aeroporto Friuli-Venezia Giulia, a Ronchi dei Legionari, da cui partono degli autobus diretti ad Aquileia. * Aeroporto di Venezia-Marco P

### c4 — Media: domanda senza risposta, poi si cambia idea (3 turni)

**Turno 1.** Atteso: non c'è nel corpus

scritta: `escape room @Pordenone`


**Turno 2.** Atteso: Pordenonelegge, settembre

scritta: `allora un festival di libri?`

1. 0.900  Pordenone › Eventi e feste: Pordenonelegge.it - Festa del libro con gli autori Si tratta di un festival letterario di 5 giorni che si svolge a settembre nel cuore della città.
2. 0.824  Ronchi dei Legionari › Eventi e feste: * Ad aprile si svolge la manifestazione "Librinfesta. Giornata del libro e della lettura" * Tradizionale, il giorno precedente all'Epifania, l'accensione dei fuochi epifa
3. 0.732  Aeroporto di Trieste-Ronchi dei Legionari › Cosa fare: Flying books - Parole con le ali Spazio di book sharing gratuito dedicato alla lettura di libri depositati e scambiati gratuitamente dai passeggeri e frequentatori dell'a
4. 0.721  Aquileia › Acquisti: Presso il bookshop della basilica è possibile acquistare libri e souvenir.

riscritta: `festival di libri @Pordenone`

1. 0.906  Pordenone › Eventi e feste: Pordenonelegge.it - Festa del libro con gli autori Si tratta di un festival letterario di 5 giorni che si svolge a settembre nel cuore della città.

**Turno 3.** Atteso: Le Giornate del cinema muto, ottobre

scritta: `e uno di cinema?`

1. 0.743  Centro di Trieste › Come divertirsi: Da segnalare riguardo al settore cinematografico la presenza di due realtà interessanti che si occupano di cinema d'essai:
2. 0.670  Centro di Trieste › Come divertirsi: La Cappella Underground Storico cineclub della città. Indirizzo: Via Roma 19
3. 0.659  Pordenone › Eventi e feste: Le Giornate del cinema muto Pordenone Silent Film Festival È una rassegna cinematografica di 8 giorni che si svolge ogni anno a ottobre nel teatro comunale Giuseppe Verdi
4. 0.644  Udine › Eventi e feste: Bianco&Nero Arte, musica, cinema e teatro da settembre a febbraio
5. 0.614  Udine › Eventi e feste: Far East Film Festival Festival internazionale del cinema asiatico ad aprile

riscritta: `festival di cinema @Pordenone`

1. 0.814  Pordenone › Eventi e feste: Le Giornate del cinema muto Pordenone Silent Film Festival È una rassegna cinematografica di 8 giorni che si svolge ogni anno a ottobre nel teatro comunale Giuseppe Verdi

### c5 — Media: località non coperta, poi una vicina (4 turni)

**Turno 1.** Atteso: Tarcento non ha una pagina nel corpus

scritta: `cosa vedere @Tarcento`

località non coperta

**Turno 2.** Atteso: Duomo, mummie

scritta: `e a Venzone?`

1. 0.478  Venzone › Cosa vedere: Duomo di Venzone Dedicato a Sant'Andrea Apostolo fu eretto su una preesistente chiesa nel 1308, distrutto dal terremoto del Friuli del 1976 è stato in seguito ricostruito
2. 0.414  Venzone › Cosa vedere: Mummie di Venzone Appartenenti ad un'epoca compresa tra il XIV ed il XIX secolo, attualmente conservate in un edificio (battistero) vicino al duomo, tra cui il nobile uom
3. 0.260  Venzone › Cosa vedere: Palazzo Comunale
4. 0.095  Venzone › Cosa vedere: Porta di Sotto
5. 0.095  Venzone › Cosa vedere: Palazzo Zinutti

riscritta: `cosa vedere @Venzon`

1. 0.561  Venzone › Cosa vedere: Duomo di Venzone Dedicato a Sant'Andrea Apostolo fu eretto su una preesistente chiesa nel 1308, distrutto dal terremoto del Friuli del 1976 è stato in seguito ricostruito
2. 0.497  Venzone › Cosa vedere: Mummie di Venzone Appartenenti ad un'epoca compresa tra il XIV ed il XIX secolo, attualmente conservate in un edificio (battistero) vicino al duomo, tra cui il nobile uom
3. 0.398  Venzone › Cosa vedere: Palazzo Comunale
4. 0.239  Venzone › Cosa vedere: Palazzo Scaligeri
5. 0.236  Venzone › Cosa vedere: Porta di San Genesio

**Turno 3.** Atteso: Festa della zucca, ottobre

scritta: `c'è qualche festa in autunno?`

1. 0.683  Maniago › Eventi e feste: Maniago in Festa, tra agosto e settembre.
2. 0.667  Spilimbergo › Eventi e feste: *Carnevale, penultima domenica di Carnevale *Sapori d'Europa, maggio, rassegna gastronomica, d'arte popolare e musicale *Spilimbegro fotografia, da luglio mostre fotograf
3. 0.651  Venzone › Eventi e feste: Festa della Zucca - A Venzone (UD) in ottobre.
4. 0.642  Travesio › Eventi e feste: Settembre in villa – Portoni Aperti Una decina di case friulane in Borgo Martins e in via della Fornace aprono le loro porte ai visitatori; cuore della manifestazione è i
5. 0.637  Valvasone › Eventi e feste: Rievocazione storica La seconda settimana del mese di settembre è possibile riassaporare per un fine settimana la vita medioevale.

riscritta: `festa in autunno @Venzon`

1. 0.609  Venzone › Eventi e feste: Festa della zucca Questa kermesse si svolge dal 1991. Si tratta di una rievocazione storica dove per due giorni all'interno delle mura si torna indietro di qualche secolo

**Turno 4.** Atteso: Alle Scaligere, Marcurele, Caffè Vecchio

scritta: `dove mangio cucina tipica?`

1. 0.918  Trieste › Dove mangiare: I luoghi più caratteristici dove mangiare sono le varie caldaie del centro città; questi sono dei buffet che offrono degli spuntini tipici della tradizione asburgica trie
2. 0.897  Travesio › Dove mangiare: Trattoria Bar Al Marescial Cucina tipica locale con prodotti del territorio e gestione familiare; degustazione di specialità tipiche locali: pitina, formaggio salato, sal
3. 0.858  Venzone › Dove mangiare: Trattoria Alle Scaligere Cucina tipica. Indirizzo: Via Roma, 1
4. 0.828  Trieste › Dove mangiare: Una antica osteria con cucina tipica triestina si trova in Via della sorgente 2 (in pieno centro), e si chiama appunto La sorgente (6 tavoli in tutto!); se poi avete l'an
5. 0.819  Toppo (Travesio) › Dove mangiare: Ristorante Verdi Colline – Da Cesco Cucina tipica locale sempre a menu (in particolare selvaggina e funghi); specialità griglia con carni di tutto il mondo; eventi gastro

riscritta: `ristorante di cucina tipica friulana @Venzon`

1. 0.800  Venzone › Dove mangiare: Osteria Marcurele Osteria tipica friulana. Indirizzo: Via Roma, 21
2. 0.707  Venzone › Dove mangiare: Trattoria Alle Scaligere Cucina tipica. Indirizzo: Via Roma, 1
3. 0.665  Venzone › Dove mangiare: Caffè Vecchio ristorante Cucina casalinga e regionale. Indirizzo: Via Mistruzzi, 2

### c6 — Lunga: due giorni a Trieste e sul Carso (6 turni)

**Turno 1.** Atteso: case di contadini che vendono vino e prodotti propri

scritta: `Cosa sono le osmize?`

1. 0.822  Trieste › Dove mangiare: Una antica osteria con cucina tipica triestina si trova in Via della sorgente 2 (in pieno centro), e si chiama appunto La sorgente (6 tavoli in tutto!); se poi avete l'an
2. 0.726  Sgonico › Dove mangiare: Osmize Locali tipici del Carso dove si vendono e si consumano vini e prodotti locali quali uova, prosciutti, salami e formaggi prodotti dai contadini locali.
3. 0.719  Carso triestino › Dove mangiare: I luoghi più caratteristici dove mangiare sono le osmize (case private aperte al pubblico per degustazione di vino e prodotti artigianali, segnalate da frasche sulla stra

**Turno 2.** Atteso: Terrano

scritta: `che vino si beve lì?`

1. 0.621  Carso triestino › Dove mangiare: Un tipico vino secco del Carso è il Terrano, ottenuto dai vitigni del Refosco coltivato nella terra rossa che caratterizza l'altipiano. La Strada del vino Terrano compren
2. 0.609  Friuli-Venezia Giulia › A tavola: Vini bianchi: Chardonnay, Sauvignon, Malvasia, Pinot bianco, Pinot Grigio, Ramandolo. Vitigni autoctoni: Picolit, Ribolla Gialla (o Ribolla o Rebula), Friulano. Vini ross
3. 0.607  Trieste › Dove mangiare: Un tipico vino rosso secco del Carso è il Terrano, ottenuto dai vitigni del Refosco coltivato nella terra rossa che caratterizza l'altipiano. La tipica asprezza di questo
4. 0.605  Friuli › A tavola: Tra i vini sono famosi soprattutto i bianchi della zona del Collio come il Friulano e il Verduzzo. Di ottima qualità sono anche le produzioni di Merlot, Cabernet, Sauvign
5. 0.604  Collio (territorio) › A tavola: La zona è nota per il vino del Collio. Inoltre, come da tradizione, vengono prodotte le ciliegie. Ultimamente si sta riscoprendo anche la coltura dell'olivo.

riscritta: `vino tipico del Carso`

1. 0.907  Carso triestino › Dove mangiare: Un tipico vino secco del Carso è il Terrano, ottenuto dai vitigni del Refosco coltivato nella terra rossa che caratterizza l'altipiano. La Strada del vino Terrano compren
2. 0.833  Trieste › Dove mangiare: Un tipico vino rosso secco del Carso è il Terrano, ottenuto dai vitigni del Refosco coltivato nella terra rossa che caratterizza l'altipiano. La tipica asprezza di questo
3. 0.765  Carso triestino › Introduzione: Il Carso triestino (in sloveno Kras) è l'altipiano che si estende sopra la città noto soprattutto per il vino. Tutti i paesi che lo compongono sono abitati dalla minoranz

**Turno 3.** Atteso: Risiera di San Sabba

scritta: `campo di concentramento da visitare @Trieste`

1. 0.907  Periferia est di Trieste › Cosa vedere: Risiera di San Sabba La Risiera di San Sabba era uno stabilimento per la pilatura del riso, che durante la II Guerra Mondiale venne utilizzato dai nazisti come campo di c

**Turno 4.** Atteso: ingresso gratuito

scritta: `è a pagamento?`

1. 0.713  Paluzza › Come orientarsi: per informazioni e pagamento rivolgersi al Bar ai Laghetti Indirizzo: Via Nazionale - Località Laghetti Orari: 01/06 - 30/09 Prezzo: €10 x 24h - €5 solo parcheggio
2. 0.669  Val Cimoliana › Come arrivare: Autostrada A27: uscita Ponte nelle Alpi, quindi SS51 fino a Longarone, quindi SR251 fino a Cimolais. Attraversare Cimolais in direzione nord, qui una stretta strada asfal
3. 0.594  Collio (territorio) › Come arrivare: L'autostrada A34 si dirama dall'autostrada A4 presso lo svincolo di Villesse in direzione di Gorizia, terminando dopo 17 km a Sant'Andrea/Vertoiba dove poi prosegue come 
4. 0.569  Sappada › Da sapere: Nell'XI secolo alcune famiglie provenienti dalla vicina Austria (secondo la leggenda dal Tirolo orientale) si insediarono nella valle su invito dei conti di Gorizia e die

riscritta: `la Risiera di San Sabba è a pagamento? @Trieste`

1. 0.724  Periferia est di Trieste › Cosa vedere: Risiera di San Sabba La Risiera di San Sabba era uno stabilimento per la pilatura del riso, che durante la II Guerra Mondiale venne utilizzato dai nazisti come campo di c

**Turno 5.** Atteso: Bloomsday, Triskell, Maremetraggio

scritta: `ci sono feste a giugno?`

1. 0.940  Val Rosandra › Eventi e feste: Sagre Si svolgono le feste paesane nei vari villaggi del comune. Carne alla griglia, vino e birra, musica dal vivo e ballo. Orari: Durante tutti i weekend estivi. A fine 
2. 0.900  Marano Lagunare › Eventi e feste: Festa di San Vito - A Marano Lagunare (UD) in giugno.
3. 0.893  Sesto al Reghena › Eventi e feste: Estate musicale -A Sesto al Reghéna tra giugno e luglio
4. 0.889  Monfalcone › Eventi e feste: Festeggiamenti di S. Antonio e "Mostra del Vino e del Pesce" Nella settimana che comprende il 13 giugno (S. Antonio), con mostra e degustazione di vini regionali, italian
5. 0.874  Trieste › Eventi e feste: Triskell festival celtico internazionale Orari: giugno

riscritta: `eventi a giugno @Trieste`

1. 0.506  Trieste › Eventi e feste: * Mittelciok - fiera del cioccolato nel cuore della città, a dicembre. * Corri Trieste - manifestazione podistica a inizio luglio. * Sagre - durante tutti i weekend estiv
2. 0.355  Trieste › Eventi e feste: Bloomsday Festa in onore dello scrittore irlandese James Joyce. Orari: 16 giugno
3. 0.350  Trieste › Eventi e feste: Maremetraggio festival internazionale del cortometraggio e delle opere prime. Orari: giugno-luglio
4. 0.338  Trieste › Eventi e feste: Triskell festival celtico internazionale Orari: giugno

**Turno 6.** Atteso: 40 o 41 da via Ghega

scritta: `Il giorno dopo vorrei andare in Val Rosandra, che autobus prendo?`

1. 0.935  Val Rosandra › Come arrivare: Dal centro di Trieste prendere gli autobus numero 40 o 41 che partono da via Ghega (stazione ferroviaria) e scendere in piazza a Bagnoli della Rosandra da dove inizia la 
2. 0.770  Val Rosandra › Come arrivare: Per chi viene dall'autostrada A4, dall'uscita del casello Lisert proseguire sulla superstrada fino all'uscita di Bagnoli della Rosandra, riconoscibile dalla presenza dell
3. 0.768  Val Rosandra › Cosa vedere: Attaccato al teatro di Bagnoli (dove c'è il parcheggio per gli escursionisti) vi è il Centro Visite della Val Rosandra (tel. +39 040 8329237, cell. +39 329 1286325). Qui 

riscritta: `autobus da Trieste @Val Rosandra`

1. 0.822  Val Rosandra › Come arrivare: Dal centro di Trieste prendere gli autobus numero 40 o 41 che partono da via Ghega (stazione ferroviaria) e scendere in piazza a Bagnoli della Rosandra da dove inizia la 

### c7 — Lunga: si cambia posto e poi si torna al primo (8 turni)

**Turno 1.** Atteso: Terme marine

scritta: `Ci sono le terme? @Grado`

1. 0.786  Grado (Italia) › Cosa vedere: Terme marine L’aristocrazia asburgica frequentava le terme di Grado fin dai primi anni dell'Ottocento. Ora forniscono cure di medicina estetica, talassoterapia e prevenzi
2. 0.654  Grado (Italia) › Dove mangiare: Bar Ristorante Antiche Terme Indirizzo: Viale Dante Alighieri

**Turno 2.** Atteso: Isola del Paradiso, Al Bosco, Belvedere Pineta

scritta: `e un campeggio?`

1. 0.846  Paularo › Dove alloggiare: Area attrezzata per campeggio Saletti Area verde attrezzata per roulotte, tende, parco giochi, bar, servizi. Indirizzo: Strada Provinciale 23, 4
2. 0.837  Carso triestino › Dove alloggiare: Camping agrituristico Carso Parte di un’azienda agricola a conduzione familiare ed è situato a pochi chilometri da Trieste e dai principali siti di interesse storico-cult
3. 0.822  Carso triestino › Dove alloggiare: Campeggio alle Rose Indirizzo: Fraz. Sistiana 24/d
4. 0.816  Carso triestino › Dove alloggiare: Campeggio Mare Pineta Indirizzo: Fraz. Sistiana 60/d
5. 0.806  Carso triestino › Dove alloggiare: Campeggio Excelsior Indirizzo: Fernetti 23

riscritta: `campeggio @Grado`

1. 0.717  Grado (Italia) › Dove alloggiare: Campeggio Isola del Paradiso Indirizzo: Località Isola Volpera
2. 0.694  Grado (Italia) › Come arrivare: L'isola può essere raggiunta da solo due direzioni: da Aquileia (uscita autostradale di Palmanova) tramite una strada che corre su un terrapieno artificiale che taglia tu
3. 0.581  Grado (Italia) › Dove alloggiare: Villaggio Turistico Belvedere Pineta Camping Village Hotel 4 stelle Indirizzo: Località Belvedere

**Turno 3.** Atteso: Elektra mobilità sostenibile

scritta: `posso noleggiare una bici?`

1. 0.889  Toppo (Travesio) › Cosa fare: Bici A palazzo Toppo-Wassermann si può noleggiare una bici per percorrere la pista ciclabile che collega Toppo con Travesio, Prosegue per Molevana e Usago e si ricollega 
2. 0.734  Trieste › Cosa fare: FunActive Rent Trieste Noleggio bici. Indirizzo: Corso Cavour, 7
3. 0.695  Carso triestino › Come spostarsi: Anche la bicicletta può essere un buon modo per raggiungere i vari paesi, e godere del paesaggio della natura. Per agevolare gli spostamenti in bici molti treni regionali

riscritta: `noleggio biciclette @Grado`

1. 0.832  Grado (Italia) › Come spostarsi: Elektra mobilità sostenibile Noleggio biciclette o e-bike.

**Turno 4.** Atteso: via Manzoni 3

scritta: `Poi ci spostiamo a Gorizia: c'è un parcheggio gratis?`

1. 0.778  Gorizia › Come arrivare: Parcheggio Indirizzo: Via A. Manzoni 3 Prezzo: gratuito
2. 0.620  Gorizia › Come arrivare: Parcheggio Questo parcheggio è quasi sempre semivuoto, tranne che durante le manifestazioni importanti, in particolar modo durante la fiera di Sant’Andrea. Da lì a piedi,

riscritta: `parcheggio gratis @Gorizzia`

1. 0.836  Gorizia › Come arrivare: Parcheggio Indirizzo: Via A. Manzoni 3 Prezzo: gratuito
2. 0.650  Gorizia › Come arrivare: Parcheggio Questo parcheggio è quasi sempre semivuoto, tranne che durante le manifestazioni importanti, in particolar modo durante la fiera di Sant’Andrea. Da lì a piedi,

**Turno 5.** Atteso: Trattoria da Gianni

scritta: `dove si mangia tanto?`

1. 0.650  Trieste › Dove mangiare: I luoghi più caratteristici dove mangiare sono le varie caldaie del centro città; questi sono dei buffet che offrono degli spuntini tipici della tradizione asburgica trie
2. 0.646  Carso triestino › Dove mangiare: I luoghi più caratteristici dove mangiare sono le osmize (case private aperte al pubblico per degustazione di vino e prodotti artigianali, segnalate da frasche sulla stra
3. 0.628  Trieste › Da sapere: Trieste si trova a nordest dell'Italia. La città dista solo alcuni chilometri dal confine con la Slovenia e si trova fra la penisola italiana e la penisola istriana. E’ a
4. 0.624  Trieste › Acquisti: Se volete mangiare un ottimo gelato al cioccolato o una squisita cioccolata calda, la scelta obbligata è la cioccolateria/gelateria Chocolat, in via Cavana, vicino a Piaz
5. 0.622  Aquileia › Dove mangiare: In centro ci sono diversi ristoranti.

riscritta: `trattoria con porzioni abbondanti @Gorizzia`

1. 0.830  Gorizia › Dove mangiare: Trattoria da Gianni Assolutamente da provare. Famosa per le sue porzioni gigantesche. Indirizzo: Via Morelli

**Turno 6.** Atteso: Festival Mondiale del Folklore, Puppet Festival

scritta: `che evento c'è ad agosto?`

1. 0.875  Forni di Sopra › Eventi e feste: Corsa Par i Truois Orari: in agosto
2. 0.868  Gemona del Friuli › Eventi e feste: Agosto medievale Manifestazioni e rievocazioni storiche in costume, con ricostruzione di ambienti (taverne, negozi ecc.) Orari: in agosto
3. 0.866  Forni di Sopra › Eventi e feste: la Cjaminada Orari: in agosto
4. 0.864  Polcenigo › Eventi e feste: Festa dei Ciclamini Orari: ad agosto
5. 0.858  Sacile › Eventi e feste: Sagra dei Osei -A Sacile(PN) in agosto.

riscritta: `evento ad agosto @Gorizzia`

1. 0.439  Gorizia › Eventi e feste: Festival Mondiale del Folklore raduno di gruppi folcloristici provenienti da tutto il mondo Orari: agosto
2. 0.338  Gorizia › Eventi e feste: Puppett Festival -A Gorizia in agosto.

**Turno 7.** Atteso: Perdòn de Barbana, luglio

scritta: `Tornando al primo posto, c'è una processione in barca?`

1. 0.747  Marano Lagunare › Eventi e feste: Festa della Beata Vergine della Salute La statua della Beata Vergine della Salute viene portata processionalmente al molo per essere posta su una barca che si dirige alla
2. 0.725  Marano Lagunare › Eventi e feste: Festa di San Vito In occasione della festa del patrono della Laguna di Marano si tiene una suggestiva processione in barca. Orari: in giugno
3. 0.718  Grado (Italia) › Eventi e feste: Perdòn de Barbana È la principale tradizione religiosa della comunità. Si tratta di una processione votiva durante la quale una statua della Madonna degli Angeli viene tr
4. 0.694  Marano Lagunare › Cosa vedere: Chiesa della Madonna della Salute Poco distante dal centro, conserva la statua che si porta in processione in barca il 15 agosto con cadenza triennale.
5. 0.673  Pontebba › Eventi e feste: Riti pasquali Il Venerdì Santo antica processione notturna della Croce con il paese illuminato, con un Crocefisso ligneo del 1500. Sabato Santo, benedizione dell’acqua e 

riscritta: `processione in barca @Grado`

1. 0.821  Grado (Italia) › Eventi e feste: Perdòn de Barbana È la principale tradizione religiosa della comunità. Si tratta di una processione votiva durante la quale una statua della Madonna degli Angeli viene tr

**Turno 8.** Atteso: no: treno fino a Cervignano o Monfalcone, poi autobus

scritta: `e ci si arriva in treno?`

1. 0.837  Pordenone › Come arrivare: * Dalla stazione di Pordenone è attivo un collegamento Frecciargento con Roma ed un collegamento Frecciabianca con Milano, mentre ogni ora partono treni regionali da Vene
2. 0.837  Udine › Come arrivare: * Stazione di Udine – È attivo un collegamento Frecciargento con Roma ed un collegamento Frecciabianca con Milano, mentre da Venezia e da Trieste partono ogni ora treni r
3. 0.835  Maniago › Come arrivare: Stazione autobus Nel piazzale esterno della stazione c'è la stazione degli autobus che collegano la città ad altre località, quali Spilimbergo, Pordenone e le circostanti
4. 0.833  Foresta del Cansiglio › Come arrivare: *Stazione di Vittorio Veneto *Stazione di Budoia-Polcenigo
5. 0.827  Sequals › Come arrivare: * Le stazioni ferroviarie più vicine sono quelle di Udine, Pordenone o Casarsa della Delizia (proseguimento in corriera)

riscritta: `come arrivare in treno @Grado`

1. 0.940  Grado (Italia) › Come arrivare: Grado non è raggiunta dalla linea ferroviaria; nelle vicinanze le due stazioni più importanti sono quella di Monfalcone e quella di Cervignano. Entrambe sono collegate a 
2. 0.803  Grado (Italia) › Come arrivare: L'aeroporto più vicino è quello di Ronchi dei Legionari (TRS), collegato giornalmente con Roma e Milano e con altre importanti città europee come Londra o Monaco di Bavie
3. 0.761  Grado (Italia) › Come arrivare: L'isola può essere raggiunta da solo due direzioni: da Aquileia (uscita autostradale di Palmanova) tramite una strada che corre su un terrapieno artificiale che taglia tu

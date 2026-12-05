# Prova di conversazioni_3.yaml (`Motore` di rag_fvg.ricerca, indice in memoria)

Posizione = rango del primo passaggio atteso. "=": la domanda è già autonoma. "–": nessun passaggio atteso.

| turno | scritta dall'utente | pos. | riscritta con il contesto | pos. |
|---|---|---|---|---|
| d1.1 | cosa vedere a Udine | 1 | = | = |
| d1.2 | c'è un museo di arte moderna? | 1 | museo di arte moderna @Udine | 1 |
| d1.3 | dove parcheggio? | – | parcheggio @Udine | 1 |
| d1.4 | e un'osteria per pranzo? | – | osteria dove mangiare @Udine | 1 |
| d1.5 | se torno a settembre c'è qualche festa? | – | feste a settembre @Udine | 1 |
| d2.1 | passeggiate facili per bambini a Forni di Sopra | 1 | = | = |
| d2.2 | e un rifugio facile da raggiungere? | 1 | rifugio con percorso facile @Forni di Sopra | 1 |
| d2.3 | dove compriamo del formaggio di malga? | 1 | comprare formaggio di malga @Forni di Sopra | 1 |
| d2.4 | ci si arriva in treno? | – | come arrivare in treno @Forni di Sopra | 1 |
| d3.1 | Di che secolo è il carnevale di Muggia? | 1 | = | = |
| d3.2 | ci posso andare in barca da Trieste? | – | come arrivare in nave da Trieste @Muggia | 1 |
| d3.3 | il castello si visita? | – | il castello si può visitare? @Muggia | 1 |
| d4.1 | museo egizio @Udine | – | = | = |
| d4.2 | allora uno sulle tradizioni friulane | 3 | museo sulle tradizioni popolari friulane @Udine | 1 |
| d4.3 | no scusa, sono a Tolmezzo | – | museo sulle tradizioni popolari @Tolmezo | 1 |
| d4.4 | e una pinacoteca a Gorizia? | 1 | pinacoteca @Gorizia | 1 |
| d5.1 | tempio del dio Mitra in una grotta | 1 | = | = |
| d5.2 | in zona ci sono anche dinosauri? | 2 | dinosauro vicino a Duino | 1 |
| d5.3 | Il giorno dopo andiamo a Monfalcone, c'è un museo sulle navi? | 2 | museo sulle navi @Monfalcone | 1 |
| d5.4 | qualche festival a giugno? | – | festival a giugno @Monfalcone | 2 |
| d5.5 | Tornando al primo posto, c'è un castello? | – | castello @Duino | 1 |

Turni autonomi, atteso nei primi 5: 4 su 4

Turni che dipendono dal contesto, atteso nei primi 5: scritti dall'utente 7, riscritti 16, su 16

## Primi 5 risultati per turno

### d1 — Una giornata a Udine (5 turni)

**Turno 1.** Atteso: castello, piazza Libertà, cattedrale, musei

scritta: `cosa vedere a Udine`

1. 0.751  Udine › Cosa vedere: Loggia del Lionello Costruita a fasce alterne di pietre bianche e rosa è affacciata sulla centrale piazza Libertà (in precedenza chiamata Contarena e "Vittorio Emanuele I
2. 0.733  Udine › Cosa vedere: Castello L'imponente costruzione domina il colle e l'intera città di Udine. Da tempo immemorabile, era presente sul colle un sito fortificato testimoniato dai resti neoli
3. 0.656  Udine › Cosa vedere: Torre dell'Orologio Inglobata nella loggia di San Giovanni, la torre fu costruita nel 1527 su disegno di Giovanni da Udine che si ispirò alla torre veneziana di piazza Sa
4. 0.580  Udine › Cosa vedere: Loggia di San Giovanni Di fronte alla loggia del Lionello si trovano la loggia e il tempietto di San Giovanni, erette nel 1533 dall'architetto lombardo Bernardino da Morc
5. 0.572  Udine › Cosa vedere: Cattedrale Cattedrale Metropolitana di Santa Maria Annunziata Edificata a partire dal 1236 per volere del patriarca Bertoldo di Andechs-Merania. La costruzione venne ulti

**Turno 2.** Atteso: Casa Cavazzini

scritta: `c'è un museo di arte moderna?`

1. 0.852  Udine › Cosa vedere: Casa Cavazzini Museo di arte moderna e contemporanea Storico palazzo nel pieno centro storico. Oggetto di un lungo restauro, completato nel 2011, su progetto originario d
2. 0.816  Centro di Trieste › Cosa vedere: Museo Revoltella Galleria d'arte moderna fondata nel 1872 per volontà del barone Pasquale Revoltella e ospitato inizialmente nel Palazzo Revoltella (1852-1858, architetto
3. 0.735  Sacile › Cosa vedere: Palazzo Carli Al suo interno ospita la Galleria d'Arte Moderna Pino Casarini. Indirizzo: Piazza Duomo
4. 0.719  Verzegnis › Cosa vedere: Art Park Museo all'aperto d'arte contemporanea ideato e promosso da Egidio Marzona. Parte del sistema museale della Carnia, l'Art Park è visitabile tutto l'anno, senza vi
5. 0.697  Centro di Trieste › Cosa vedere: Museo d'arte orientale Inaugurato nel 2001 nel settecentesco "Palazzetto Leo", donato alla città dalla famiglia. Raccoglie materiali riguardanti oggetti provenienti dall'

riscritta: `museo di arte moderna @Udine`

1. 0.804  Udine › Cosa vedere: Casa Cavazzini Museo di arte moderna e contemporanea Storico palazzo nel pieno centro storico. Oggetto di un lungo restauro, completato nel 2011, su progetto originario d

**Turno 3.** Atteso: Magrini, piazza 1° Maggio

scritta: `dove parcheggio?`

1. 0.861  Aeroporto di Trieste-Ronchi dei Legionari › Come arrivare: P8 Parcheggio scoperto da 1.000 posti auto. Qui sono presenti parcheggi a sosta breve, parcheggi per disabili e colonnine elettriche. Prezzo: Gratuito fino a 30 minuti di
2. 0.851  Gorizia › Come arrivare: Parcheggio Questo parcheggio è quasi sempre semivuoto, tranne che durante le manifestazioni importanti, in particolar modo durante la fiera di Sant’Andrea. Da lì a piedi,
3. 0.845  Borgo Grotta Gigante › Come spostarsi: È presente un ampio parcheggio auto a 120 metri dall'ingresso della Grotta Gigante.
4. 0.845  Gorizia › Come arrivare: Parcheggio Indirizzo: Via A. Manzoni 3 Prezzo: gratuito
5. 0.842  Aeroporto di Trieste-Ronchi dei Legionari › Come arrivare: P7 Parcheggio multipiano coperto da 500 posti auto. Prezzo: Gratuito i primi 10 minuti di sosta; da 11 a 30 minuti di sosta: 2,00 €; da 31 a 60 minuti di sosta: 2,00 €; 2

riscritta: `parcheggio @Udine`

1. 0.804  Udine › Come arrivare: Park Piazza 1° Maggio Prossimo al centro città. Indirizzo: Piazza 1° Maggio
2. 0.803  Udine › Come arrivare: Parcheggio Magrini Prossimo al centro città. Indirizzo: Via Magrini 3
3. 0.638  Udine › Dove alloggiare: Hotel Suite Inn Udine Business Hotel, Bike Hotel e Hotel per Turismo. Si trova nei pressi della tangenziale per l'autostrada, alla sede del Rettorato dell'università a pa

**Turno 4.** Atteso: Al Vecchio Stallo

scritta: `e un'osteria per pranzo?`

1. 0.907  Trieste › Dove mangiare: Una antica osteria con cucina tipica triestina si trova in Via della sorgente 2 (in pieno centro), e si chiama appunto La sorgente (6 tavoli in tutto!); se poi avete l'an
2. 0.880  San Canzian d'Isonzo › Dove mangiare: Osteria Da Bepi Meo Osteria con cucina italiana e barbecue.
3. 0.873  Trieste › Dove mangiare: I luoghi più caratteristici dove mangiare sono le varie caldaie del centro città; questi sono dei buffet che offrono degli spuntini tipici della tradizione asburgica trie
4. 0.850  Valvasone › Dove mangiare: Osteria Pozzo Dipinto Indirizzo: Via Pozzodipinto, 44 Orari: chiuso domenica sera e lunedì
5. 0.848  Ampezzo (Italia) › Dove mangiare: Osteria con cucina Monte Jof - Allo Skilift Indirizzo: Strada esterna Corso

riscritta: `osteria dove mangiare @Udine`

1. 0.903  Udine › Dove mangiare: Osteria Al Vecchio Stallo Indirizzo: Via Viola 7

**Turno 5.** Atteso: Friuli DOC

scritta: `se torno a settembre c'è qualche festa?`

1. 0.819  Maniago › Eventi e feste: Maniago in Festa, tra agosto e settembre.
2. 0.810  Valvasone › Eventi e feste: Rievocazione storica La seconda settimana del mese di settembre è possibile riassaporare per un fine settimana la vita medioevale.
3. 0.803  Pordenone › Eventi e feste: Pordenonelegge - A Pordenone in settembre.
4. 0.797  Friuli-Venezia Giulia › Eventi e feste: Nei Suoni dei Luoghi, guigno a settembre.
5. 0.788  Valvasone › Eventi e feste: Medioevo a Valvasone(PN) in settembre.

riscritta: `feste a settembre @Udine`

1. 0.348  Udine › Eventi e feste: Friuli DOC - A Udine in settembre.
2. 0.348  Udine › Eventi e feste: Bianco&Nero Arte, musica, cinema e teatro da settembre a febbraio
3. 0.309  Udine › Eventi e feste: Salone internazionale della Sedia Orari: fiera a settembre
4. 0.286  Udine › Eventi e feste: Maratonina Città di Udine gara podistica internazionale Orari: settembre

### d2 — Famiglia in montagna a Forni di Sopra (4 turni)

**Turno 1.** Atteso: Sentiero dei Bambini, Giro dei laghetti

scritta: `passeggiate facili per bambini a Forni di Sopra`

1. 0.866  Forni di Sopra › Cosa fare: Sentiero dei Bambini Passeggiata facile di km. 4 alla scoperta della natura, ideale per scolaresche e famiglie.
2. 0.717  Forni di Sopra › Cosa fare: Passeggiata di Palas Passeggiata facile di km. 4 su pista forestale.
3. 0.692  Forni di Sopra › Cosa fare: Giro dei laghetti e pineta Passeggiata facile tra pinete, parco giochi e laghetti alpini

**Turno 2.** Atteso: Giaf o Baita Som Picol, circa 1 ora

scritta: `e un rifugio facile da raggiungere?`

1. 0.756  Forni di Sopra › Cosa fare: Escursione al Rifugio Baita Som Picol Percorso facile su pista sterrata o sentiero, ore 1 ca. (raggiungibile anche in seggiovia)
2. 0.738  Forni di Sopra › Cosa fare: Escursione al Rifugio Giaf Percorso facile su pista sterrata oppure attraverso sentiero tra boschi e torrenti, ore 1 ca.
3. 0.713  Parco naturale delle Prealpi Giulie › Dove alloggiare: Nel Parco Naturale sono presenti i seguenti rifugi: *Ricovero alpino Casera Canin, 1443 m s.l.m. *Ricovero alpino Resiartico, 1450 m s.l.m. *Ricovero alpino Casera Caal.
4. 0.678  Sappada › Dove alloggiare: Baita Rododendro Piccolo ristorante e rifugio di montagna.
5. 0.677  Sauris › Dove alloggiare: Rifugio da Miro a 1.441 metri di altitudine Indirizzo: localitàEimblatribn

riscritta: `rifugio con percorso facile @Forni di Sopra`

1. 0.848  Forni di Sopra › Cosa fare: Escursione al Rifugio Giaf Percorso facile su pista sterrata oppure attraverso sentiero tra boschi e torrenti, ore 1 ca.
2. 0.839  Forni di Sopra › Cosa fare: Escursione al Rifugio Baita Som Picol Percorso facile su pista sterrata o sentiero, ore 1 ca. (raggiungibile anche in seggiovia)
3. 0.681  Forni di Sopra › Cosa fare: Escursione al Rifugio Flaiban Pacherini Percorso panoramico di media difficoltà lungo l´incontaminata Val di Suola, ore 2 ca.
4. 0.680  Forni di Sopra › Cosa fare: Anello di Bianchi Percorso panoramico di media difficoltà con partenza ed arrivo al Rifugio Giaf - ore 2,30 ca.
5. 0.665  Forni di Sopra › Dove alloggiare: Rifugio Giaf m. 1405

**Turno 3.** Atteso: La Còpera, Malga alta Carnia

scritta: `dove compriamo del formaggio di malga?`

1. 0.874  Forni di Sopra › Acquisti: Malga alta Carnia Vendita e degustazione formaggi di malga. Indirizzo: Via Nazionale 112

riscritta: `comprare formaggio di malga @Forni di Sopra`

1. 0.876  Forni di Sopra › Acquisti: Malga alta Carnia Vendita e degustazione formaggi di malga. Indirizzo: Via Nazionale 112
2. 0.683  Forni di Sopra › Acquisti: La Còpera Cooperativa SMA Formaggio, burro e ricotta di malg della Casera Varmost

**Turno 4.** Atteso: no: dal Veneto treno fino a Calalzo, poi altri mezzi

scritta: `ci si arriva in treno?`

1. 0.836  Foresta del Cansiglio › Come arrivare: *Stazione di Vittorio Veneto *Stazione di Budoia-Polcenigo
2. 0.835  Udine › Come arrivare: * Stazione di Udine – È attivo un collegamento Frecciargento con Roma ed un collegamento Frecciabianca con Milano, mentre da Venezia e da Trieste partono ogni ora treni r
3. 0.834  Maniago › Come arrivare: Stazione autobus Nel piazzale esterno della stazione c'è la stazione degli autobus che collegano la città ad altre località, quali Spilimbergo, Pordenone e le circostanti
4. 0.833  Pordenone › Come arrivare: * Dalla stazione di Pordenone è attivo un collegamento Frecciargento con Roma ed un collegamento Frecciabianca con Milano, mentre ogni ora partono treni regionali da Vene
5. 0.827  Lignano Pineta › Come arrivare: * Da Mestre prendere il treno in direzione Trieste e scendere alla stazione di Latisana. Da qui si prosegue con l'autobus per Lignano (20 km circa) che parte ogni mezz'or

riscritta: `come arrivare in treno @Forni di Sopra`

1. 0.929  Forni di Sopra › Come arrivare: * Dal Veneto - Cadore: ultima stazione Calalzo di Cadore (dista 35 km. da Forni) da qui, servizio di trasporto pubblico con pullman di linea. * Dal Friuli-Carnia ultima s

### d3 — Corta: Muggia (3 turni)

**Turno 1.** Atteso: si fa risalire al XV secolo

scritta: `Di che secolo è il carnevale di Muggia?`

1. 1.120  Muggia › Eventi e feste: Carnevale muggesano Lo si fa risalire addirittura al XV secolo. Il sapore di un multicolore spettacolo popolare è però rimasto la caratteristica principale di questa fest

**Turno 2.** Atteso: sì, battelli di linea

scritta: `ci posso andare in barca da Trieste?`

1. 0.855  Trieste › Da sapere: I mesi migliori per visitare la città sono maggio, giugno e settembre quando ci sono delle belle giornate di sole e non fa ancora troppo caldo. Un ottimo periodo per ragg
2. 0.840  Trieste › Come arrivare: Porto di Trieste Trieste si raggiunge in nave da Grado solo durante l’estate. Ci sono collegamenti anche con la Slovenia e la Croazia con APT e Trieste Lines.
3. 0.802  Trieste › Cosa fare: Mare A Trieste il mare lo si vive tutto l'anno: per farci il bagno, per andar a correre sul lungomare, per fare canottaggio, windsurf o naturalmente vela. Dalla primavera
4. 0.789  Trieste › Come arrivare: Da Venezia- Mestre: arrivati al casello terminale dell'autostrada A4 presso Monfalcone-Lisert (a 24 km dal centro di Trieste) proseguire sul Tracciato Europeo E70, scegli
5. 0.784  Trieste › Nei dintorni: La manifestazione principale è il Carnevale Muggesano, che vede concorrere le varie compagnie nella sfilata di carri e maschere. A Muggia è locato anche il pittoresco Por

riscritta: `come arrivare in nave da Trieste @Muggia`

1. 0.907  Muggia › Come arrivare: * È collegata da regolari linee di navigazione di battelli con Trieste

**Turno 3.** Atteso: è privato, apre solo in particolari occasioni

scritta: `il castello si visita?`

1. 0.902  Artegna › Cosa vedere: Castello Ricostruito dopo il terremoto del 1976, è quanto resta del fortilizio che fino al XIV secolo occupava la sommità del colle, cingendolo con le sue mura. Appartien
2. 0.877  Gemona del Friuli › Cosa vedere: Castello Situato su un colle, è parzialmente distrutto. La sua posizione elevata offre un bel panorama fin oltre il Tagliamento. Costruito intorno al Mille, ha subito nel
3. 0.875  Gorizia › Cosa vedere: Castello di Gorizia Chi viene a Gorizia generalmente inizia la sua visita partendo dal castello, probabilmente il suo monumento più noto, il quale sorge sul punto più alt
4. 0.872  Duino › Cosa vedere: Castello Orari: Da metà marzo a fine mese aperto tutti i giorni tranne il martedì ore 9.30-16.00; apr-set 9.30-17.30; ottobre prima metà 9.30–17.00; seconda metà 9.30–16.
5. 0.867  Sequals › Cosa vedere: Resti del castello

riscritta: `il castello si può visitare? @Muggia`

1. 0.927  Muggia › Cosa vedere: Castello Il castello di Muggia, che si affaccia sul porto, è di proprietà privata e viene aperto al pubblico in particolari occasioni, specie per iniziative culturali e m

### d4 — Senza risposta, poi l'utente si corregge (4 turni)

**Turno 1.** Atteso: non c'è nel corpus

scritta: `museo egizio @Udine`


**Turno 2.** Atteso: Museo etnografico del Friuli

scritta: `allora uno sulle tradizioni friulane`

1. 0.733  Lauco › Eventi e feste: Tir des cidules Quella del Tîr des cidulis (anche cidulas, cidules, cidulos o pirulas, a seconda della parlata friulana locale) è un'antica tradizione della Carnia, proba
2. 0.727  Toppo (Travesio) › Dove mangiare: Specialità di Tocco e del territorio comunale di Travesio è la saporita frittata con il formaggio salato locale. Gli altri piatti sono quelli tradizionali friulani, come 
3. 0.708  Udine › Cosa vedere: Museo etnografico del Friuli Palazzo Giacomelli allestito nel restaurato Palazzo Giacomelli in borgo Grazzano, ospita dal 2010 oggetti e manufatti della vita tradizionale
4. 0.706  Fagagna › Acquisti: * Il formaggio di Fagagna è il prodotto celebre del paese, che deriva dalla antica tradizione delle sue latterie. Il formaggio è prodotto con latte crudo non pastorizzato
5. 0.680  Friuli › A tavola: La cucina friulana è il risultato del contatto della cucina dell'area padana con quella mitteleuropea. In generale abbondano le minestre, i piatti a base di carne di maia

riscritta: `museo sulle tradizioni popolari friulane @Udine`

1. 0.736  Udine › Cosa vedere: Museo etnografico del Friuli Palazzo Giacomelli allestito nel restaurato Palazzo Giacomelli in borgo Grazzano, ospita dal 2010 oggetti e manufatti della vita tradizionale
2. 0.599  Udine › Cosa vedere: Casa Cavazzini Museo di arte moderna e contemporanea Storico palazzo nel pieno centro storico. Oggetto di un lungo restauro, completato nel 2011, su progetto originario d
3. 0.577  Udine › Cosa vedere: Civici musei e gallerie di storia e arte dal 1906 hanno sede presso il Castello e si compongono di Museo Archeologico, Galleria d'Arte Antica, Galleria dei Disegni e dell

**Turno 3.** Atteso: Museo carnico Gortani, Palazzo Campeis

scritta: `no scusa, sono a Tolmezzo`


riscritta: `museo sulle tradizioni popolari @Tolmezo`

1. 0.695  Tolmezzo › Cosa vedere: Palazzo Campeis Il palazzo Campeis ospita il Museo carnico delle arti popolari "Michele Gortani" facente parte del Sistema museale della Carnia. L'importante raccolta, ch

**Turno 4.** Atteso: Palazzo Attems-Petzenstein

scritta: `e una pinacoteca a Gorizia?`

1. 0.759  Gorizia › Cosa vedere: Palazzo Attems-Petzenstein Pinacoteca dei Musei Provinciali Ospita la collezione di dipinti dei Musei Provinciali di Gorizia ed è sede di esposizioni temporanee. Indirizz

riscritta: `pinacoteca @Gorizia`

1. 0.683  Gorizia › Cosa vedere: Palazzo Attems-Petzenstein Pinacoteca dei Musei Provinciali Ospita la collezione di dipinti dei Musei Provinciali di Gorizia ed è sede di esposizioni temporanee. Indirizz

### d5 — Si cambia posto e poi si torna al primo (5 turni)

**Turno 1.** Atteso: Mitreo, Duino

scritta: `tempio del dio Mitra in una grotta`

1. 0.926  Duino › Cosa vedere: Mitreo Il Mitreo di Duino è una cavità naturale dove si praticava il culto di dio Mitra, diffuso nel mondo romano dalla fine del I secolo sino al trionfo del cristianesim

**Turno 2.** Atteso: Villaggio del Pescatore, dinosauro Antonio

scritta: `in zona ci sono anche dinosauri?`

1. 0.846  Claut › Cosa vedere: Parco dei Dinosauri Museo all'aperto; conserva orme di dinosauro impresse su un grande masso nelle vicinanze della casera "Malga Casavento" in Val Gere, dove è possibile 
2. 0.792  Trieste › Nei dintorni: Il dinosauro “Antonio”: In alcuni periodi dell'anno a Duino, presso il sito paleontologico in cui sono stati rinvenuti i suoi resti fossili, viene esposta al pubblico la 
3. 0.789  Trieste › Nei dintorni: * Duino-Aurisina — Dove si possono visitare il Castello di Duino con il panoramico Sentiero Rilke, le Risorgive del Timavo ed il sito paleontologico presso il Villaggio d
4. 0.773  Trieste › Nei dintorni: Le zone circostanti, inizialmente pressoché disabitate in quanto caratterizzate da un suolo carsico impervio poco adatto alle coltivazioni agricole, sono state invece pop
5. 0.713  Periferia est di Trieste › Cosa vedere: Museo Civico di Storia Naturale Inaugurato nel 1846 da un'associazione privata (la "Società di amici della scienza naturale") come "Gabinetto zoologico-zootomico", venne 

riscritta: `dinosauro vicino a Duino`

1. 0.752  Trieste › Nei dintorni: Il dinosauro “Antonio”: In alcuni periodi dell'anno a Duino, presso il sito paleontologico in cui sono stati rinvenuti i suoi resti fossili, viene esposta al pubblico la 
2. 0.721  Trieste › Nei dintorni: * Duino-Aurisina — Dove si possono visitare il Castello di Duino con il panoramico Sentiero Rilke, le Risorgive del Timavo ed il sito paleontologico presso il Villaggio d
3. 0.666  Periferia est di Trieste › Cosa vedere: Museo Civico di Storia Naturale Inaugurato nel 1846 da un'associazione privata (la "Società di amici della scienza naturale") come "Gabinetto zoologico-zootomico", venne 
4. 0.651  Trieste › Nei dintorni: Le zone circostanti, inizialmente pressoché disabitate in quanto caratterizzate da un suolo carsico impervio poco adatto alle coltivazioni agricole, sono state invece pop

**Turno 3.** Atteso: Museo della Cantieristica

scritta: `Il giorno dopo andiamo a Monfalcone, c'è un museo sulle navi?`

1. 0.583  Monfalcone › Da sapere: Il 9 giugno 1915 la città venne presa dall'esercito italiano, ma a seguito della battaglia di Caporetto (ottobre 1917) tornò in mano austro-ungarica per circa un anno. Al
2. 0.517  Monfalcone › Cosa vedere: Museo della Cantieristica Progetto museale unico in Italia appositamente dedicato alla cantieristica navale. Indirizzo: via del Mercato

riscritta: `museo sulle navi @Monfalcone`

1. 0.602  Monfalcone › Cosa vedere: Museo della Cantieristica Progetto museale unico in Italia appositamente dedicato alla cantieristica navale. Indirizzo: via del Mercato
2. 0.547  Monfalcone › Cosa vedere: Museo Paleontologico e Speleologico della Rocca Il museo della Rocca di Monfalcone è il coronamento delle ricerche e degli studi effettuati dal “Gruppo Speleologico Monfa
3. 0.525  Monfalcone › Da sapere: Il 9 giugno 1915 la città venne presa dall'esercito italiano, ma a seguito della battaglia di Caporetto (ottobre 1917) tornò in mano austro-ungarica per circa un anno. Al

**Turno 4.** Atteso: Absolute Poetry, festival di poesia

scritta: `qualche festival a giugno?`

1. 0.886  Sesto al Reghena › Eventi e feste: Estate musicale -A Sesto al Reghéna tra giugno e luglio
2. 0.879  Trieste › Eventi e feste: Triskell festival celtico internazionale Orari: giugno
3. 0.847  Val Rosandra › Eventi e feste: Sagre Si svolgono le feste paesane nei vari villaggi del comune. Carne alla griglia, vino e birra, musica dal vivo e ballo. Orari: Durante tutti i weekend estivi. A fine 
4. 0.835  Udine › Eventi e feste: Udine Jazz - tra giugno e luglio.
5. 0.822  Monfalcone › Eventi e feste: Festeggiamenti di S. Antonio e "Mostra del Vino e del Pesce" Nella settimana che comprende il 13 giugno (S. Antonio), con mostra e degustazione di vini regionali, italian

riscritta: `festival a giugno @Monfalcone`

1. 0.430  Monfalcone › Eventi e feste: Festeggiamenti di S. Antonio e "Mostra del Vino e del Pesce" Nella settimana che comprende il 13 giugno (S. Antonio), con mostra e degustazione di vini regionali, italian
2. 0.398  Monfalcone › Eventi e feste: Absolute Poetry Cantieri Internazionali di Poesia Festival di poesia che si svolge dal 2006. Orari: in giugno

**Turno 5.** Atteso: Castello di Duino

scritta: `Tornando al primo posto, c'è un castello?`

1. 0.716  Muggia › Cosa vedere: Castello Il castello di Muggia, che si affaccia sul porto, è di proprietà privata e viene aperto al pubblico in particolari occasioni, specie per iniziative culturali e m
2. 0.700  Valvasone › Cosa vedere: Castello del Lupo e piazza Prospetta sulla Piazza Castello, alla quale si accede dalla Torre passante, una antica porta del borgo. La piazza conserva palazzi antichi che 
3. 0.678  Gorizia › Cosa vedere: Castello di Gorizia Chi viene a Gorizia generalmente inizia la sua visita partendo dal castello, probabilmente il suo monumento più noto, il quale sorge sul punto più alt
4. 0.675  Sequals › Cosa vedere: Resti del castello
5. 0.673  Artegna › Cosa vedere: Castello Ricostruito dopo il terremoto del 1976, è quanto resta del fortilizio che fino al XIV secolo occupava la sommità del colle, cingendolo con le sue mura. Appartien

riscritta: `castello @Duino`

1. 0.716  Duino › Cosa vedere: Castello Orari: Da metà marzo a fine mese aperto tutti i giorni tranne il martedì ore 9.30-16.00; apr-set 9.30-17.30; ottobre prima metà 9.30–17.00; seconda metà 9.30–16.
2. 0.691  Duino › Da sapere: Sul litorale giuliano, il paese vanta due castelli: uno diroccato su uno scoglio circondato dal mare, l'altro affacciato al mare su una rupe. Il paese è frazione del comu
3. 0.680  Duino › Cosa vedere: Sentiero Rilke Il sentiero si sviluppa tra il castello di Duino e la baia di Sistiana. Corre sulle rocce della costa, all'interno della Riserva naturale, e costeggia rest
4. 0.673  Duino › Come orientarsi: Il piccolo centro storico, raccolto attorno al castello e punto di arrivo del sentiero Rilke, ha una struttura semicircolare, attraversata da vicoli e da una via principa

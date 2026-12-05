# Prova di conversazioni_4.yaml (`Motore` di rag_fvg.ricerca, indice in memoria)

Posizione = rango del primo passaggio atteso. "=": la domanda è già autonoma. "–": nessun passaggio atteso.

| turno | scritta dall'utente | pos. | riscritta con il contesto | pos. |
|---|---|---|---|---|
| e1.1 | dove vedo dei mosaici ad Aquileia? | 1 | = | = |
| e1.2 | c'è anche un cimitero romano? | – | cimitero romano ad Aquileia | 3 |
| e1.3 | e per mangiare pesce? | 4 | ristorante di pesce ad Aquileia | 1 |
| e2.1 | come arrivo a Valvasone in treno? | 1 | = | = |
| e2.2 | il castello com'è? | – | castello di Valvasone | 1 |
| e2.3 | a settembre fanno qualcosa di medievale? | 1 | festa medievale a settembre a Valvasone | 1 |
| e3.1 | cosa c'è da vedere a Caorle? | – | = | = |
| e3.2 | allora a Bordano | 1 | cosa vedere a Bordano | 1 |
| e3.3 | e a Lubiana? | – | cosa vedere a Lubiana | – |
| e4.1 | pinacotteca a gorizia | 1 | = | = |
| e4.2 | dove magno tanto? | – | trattoria con porzioni giganti a Gorizia | 1 |
| e4.3 | parchegio gratis? | 3 | parcheggio gratis a Gorizia | 1 |

Turni autonomi, atteso nei primi 5: 3 su 3

Turni che dipendono dal contesto, atteso nei primi 5: scritti dall'utente 4, riscritti 7, su 7

## Primi 5 risultati per turno

### e1 — Un giorno ad Aquileia (3 turni)

**Turno 1.** Atteso: basilica, fondo CAL, musei

scritta: `dove vedo dei mosaici ad Aquileia?`

1. 0.963  Aquileia › Cosa vedere: Territorio CAL Fondo CAL Un'area piuttosto vasta con le fondamenta di diverse case e diversi mosaici, anche di grandi dimensioni. Per lo più del IV secolo. Potete scender
2. 0.921  Aquileia › Cosa vedere: Palazzo episcopale Domus L'area archeologica più recente aperta al pubblico (2016) è situata in un'ex stalla (stalla Violino) ed è composta da due piani. In quello superi
3. 0.911  Aquileia › Cosa vedere: Domus di Tito Macro Fondo Cossar Rovine di vari periodi dal I al IV secolo, tra cui diversi mosaici ben conservati. Dal 2017 l'accesso è limitato e i mosaici non sono vis
4. 0.846  Aquileia › Cosa vedere: Museo archeologico nazionale Una vasta collezione di reperti: statue, mosaici, rilievi, sarcofagi e altri oggetti rinvenuti in tempi diversi negli scavi di Aquileia. Uno 
5. 0.835  Aquileia › Cosa vedere: Museo nazionale paleocristiano Dal 1961 è ospitato all'interno di un ex convento delle benedettine. Il monastero stesso fu fondato nel IX secolo e secolarizzato nel 1762,

**Turno 2.** Atteso: Sepolcreto

scritta: `c'è anche un cimitero romano?`

1. 0.709  Periferia est di Trieste › Cosa vedere: Cimitero Greco-ortodosso L'originario cimitero Greco-Orientale sulla collina di Montuzza fu trasferito nel complesso cimiteriale di Sant'Anna nel 1830. Fa parte della Com
2. 0.700  Clauzetto › Cosa vedere: Cimitero di guerra Piccolo cimitero di guerra italo-tedesco, noto anche come cimitero militare di Val da Ros.
3. 0.692  Comeglians › Cosa vedere: Chiesa parrocchiale di San Giorgio Pieve di San Giorgio È situata su uno sperone roccioso a 640 m s.l.m. in posizione panoramica sulla media Val Degano. L'attuale edifici
4. 0.684  Fogliano Redipuglia › Cosa vedere: Cimitero austro-ungarico Raccoglie le salme di 14.550 soldati dell'esercito austro-ungarico, provenienti dai vari cimiteri di guerra dimessi. Oltre a soldati ignoti, vi s
5. 0.667  Venezia Giulia › Territori e mete turistiche: * Duino — Sul litorale giuliano, il paese vanta due castelli: uno diroccato su uno scoglio circondato dal mare, l'altro affacciato al mare su una rupe. Il paese è frazion

riscritta: `cimitero romano ad Aquileia`

1. 0.641  Aquileia › Cosa vedere: Cimitero degli eroi Cimitero dei caduti della prima guerra mondiale, dove riposano dieci degli undici militi ignoti tra i quali Maria Bergamas, madre di un volontario di 
2. 0.596  Aquileia › Cosa vedere: Foro Romano I resti del Foro di Aquileia si trovano a pochi passi dalla Basilica. Era l'antica piazza della città romana e si trovava all'incrocio tra il decumano e il ca
3. 0.580  Aquileia › Cosa vedere: Sepolcreto Si tratta dell'unico sepolcreto ritrovato ad Aquileia e in origine, secondo la consuetudine romana, era posto al di fuori della città. Si tratta di un'area mol
4. 0.553  Aquileia › Cosa vedere: Museo archeologico nazionale Una vasta collezione di reperti: statue, mosaici, rilievi, sarcofagi e altri oggetti rinvenuti in tempi diversi negli scavi di Aquileia. Uno 
5. 0.500  Aquileia › Cosa vedere: Decumano Aratria Galla Un tratto di strada romana accanto al foro. Prezzo: gratis

**Turno 3.** Atteso: Ristorante Corallo

scritta: `e per mangiare pesce?`

1. 0.838  Sgonico › Dove mangiare: Enoteca Sgonico Ristorante di pesce. Indirizzo: Località Sgonico 15
2. 0.826  Periferia est di Trieste › Dove mangiare: Alla Sorgente Ristorante di pesce. Indirizzo: Via della Sorgente 2 Orari: Mar-Sab 9:30-15:00 e 18:30-23:00
3. 0.821  Centro di Trieste › Dove mangiare: El Cassettin Ristorante di pesce. Indirizzo: Via della Ginnastica 27 Orari: Lun e Mer-Ven 19:00-22:00, Sab-Dom 12:00-14:00 e 19:00-22:00
4. 0.801  Aquileia › Dove mangiare: Ristorante Corallo Ristorante di pesce. Indirizzo: Via Beligna, 3 Orari: 09:00-15:30, 18:00-22:30
5. 0.791  Sequals › Dove mangiare: Ristorantino Terramare ristorante di pesce Indirizzo: Via Odorico Odorico, 1

riscritta: `ristorante di pesce ad Aquileia`

1. 0.921  Aquileia › Dove mangiare: Ristorante Corallo Ristorante di pesce. Indirizzo: Via Beligna, 3 Orari: 09:00-15:30, 18:00-22:30

### e2 — Borgo medievale: Valvasone (3 turni)

**Turno 1.** Atteso: stazione di Casarsa, poi autobus

scritta: `come arrivo a Valvasone in treno?`

1. 0.747  Valvasone › Come arrivare: * Stazione ferroviaria a Casarsa della Delizia (6km) interessata alle linee ferroviarie: :*Trieste-Gorizia-Udine-Venezia :*Udine-Tarvisio :*Udine-Venezia :*Casarsa-Portog
2. 0.578  Valvasone › Come arrivare: * Il paese è servito dalle linee di autobus della compagnia provinciale ATAP

**Turno 2.** Atteso: Castello del Lupo e piazza

scritta: `il castello com'è?`

1. 0.735  Porcia › Cosa vedere: Castello È un complesso formato da edifici di stili differenti: un palazzo rinascimentale e un edificio di gusto veneziano affiancati a ciò che è rimasto dell'imponente t
2. 0.720  Gorizia › Cosa vedere: Castello di Gorizia Chi viene a Gorizia generalmente inizia la sua visita partendo dal castello, probabilmente il suo monumento più noto, il quale sorge sul punto più alt
3. 0.718  Artegna › Cosa vedere: Castello Ricostruito dopo il terremoto del 1976, è quanto resta del fortilizio che fino al XIV secolo occupava la sommità del colle, cingendolo con le sue mura. Appartien
4. 0.715  Gemona del Friuli › Cosa vedere: Castello Situato su un colle, è parzialmente distrutto. La sua posizione elevata offre un bel panorama fin oltre il Tagliamento. Costruito intorno al Mille, ha subito nel
5. 0.705  Fagagna › Cosa vedere: Castello di Fagagna Il castello, che si trova su una spianata a 233 m di altezza in posizione dominante sulla pianura sottostante, al termine di una salita che procede da

riscritta: `castello di Valvasone`

1. 0.990  Valvasone › Cosa vedere: Castello del Lupo e piazza Prospetta sulla Piazza Castello, alla quale si accede dalla Torre passante, una antica porta del borgo. La piazza conserva palazzi antichi che 
2. 0.940  Valvasone › Da sapere: Valvasone è sorto in corrispondenza di uno degli ultimi guadi sul Tagliamento transitabili per gran parte dell'anno; più a sud si passa nella bassa pianura e la portata d
3. 0.916  Valvasone › Come orientarsi: Sono centri abitati del suo territorio i paesi di Casamatta, Fornasini, Grava, Majaroff, Ponte Delizia, Pozzo Dipinto, San Gaetano, Sassonia, Tabina e Torricella. Ad essi
4. 0.867  Valvasone › Dove mangiare: Osteria La Torre Indirizzo: Piazza Castello, 11 Orari: chiuso il martedì
5. 0.816  Valvasone › Cosa vedere: Torre delle ore

**Turno 3.** Atteso: Rievocazione storica, seconda settimana di settembre

scritta: `a settembre fanno qualcosa di medievale?`

1. 0.740  Valvasone › Eventi e feste: Rievocazione storica La seconda settimana del mese di settembre è possibile riassaporare per un fine settimana la vita medioevale.
2. 0.700  Gemona del Friuli › Eventi e feste: Agosto medievale Manifestazioni e rievocazioni storiche in costume, con ricostruzione di ambienti (taverne, negozi ecc.) Orari: in agosto
3. 0.686  Valvasone › Eventi e feste: Medioevo a Valvasone(PN) in settembre.
4. 0.608  Pordenone › Eventi e feste: Pordenonelegge - A Pordenone in settembre.
5. 0.605  Spilimbergo › Eventi e feste: *Carnevale, penultima domenica di Carnevale *Sapori d'Europa, maggio, rassegna gastronomica, d'arte popolare e musicale *Spilimbegro fotografia, da luglio mostre fotograf

riscritta: `festa medievale a settembre a Valvasone`

1. 0.848  Valvasone › Eventi e feste: Rievocazione storica La seconda settimana del mese di settembre è possibile riassaporare per un fine settimana la vita medioevale.
2. 0.843  Valvasone › Eventi e feste: Medioevo a Valvasone(PN) in settembre.

### e3 — Prima un posto fuori dalla guida, poi uno dentro (3 turni)

**Turno 1.** Atteso: Caorle non è coperta

scritta: `cosa c'è da vedere a Caorle?`


**Turno 2.** Atteso: Casa delle Farfalle

scritta: `allora a Bordano`

1. 0.679  Bordano › Cosa vedere: Casa delle Farfalle Sorge al centro del paese ed è un vero e proprio museo vivente di questi insetti. La casa, dove si riproducono oltre 400 specie di farfalle, è divisa 
2. 0.674  Bordano › Cosa vedere: Lago di Cavazzo Lago dei tre comuni è il più esteso lago naturale del Friuli-Venezia Giulia. Il lago è anche conosciuto con l'appellativo di lago dei Tre Comuni poiché le
3. 0.506  Bordano › Cosa vedere: Chiesetta di San Simeone Si trova sull'altipiano del Monte San Simeone, a oltre 1200 metri di quota; risale al Medioevo ed è stat ristrutturata varie volte durante i seco
4. 0.450  Bordano › Cosa vedere: Chiesa parrocchiale di Sant'Antonio Abate Dedicata al patrono del paese, è stata costruita interamente nuova dopo il terremoto, dato che della precedente era sostanzialme
5. 0.433  Bordano › Cosa vedere: Murales A Bordano sono presenti numerosi murales (231) che toccano varie tematiche ma soprattutto farfalle, che sono in pratica diventate l'anima stessa del paese. Per mo

riscritta: `cosa vedere a Bordano`

1. 0.773  Bordano › Cosa vedere: Casa delle Farfalle Sorge al centro del paese ed è un vero e proprio museo vivente di questi insetti. La casa, dove si riproducono oltre 400 specie di farfalle, è divisa 
2. 0.750  Bordano › Cosa vedere: Lago di Cavazzo Lago dei tre comuni è il più esteso lago naturale del Friuli-Venezia Giulia. Il lago è anche conosciuto con l'appellativo di lago dei Tre Comuni poiché le
3. 0.582  Bordano › Cosa vedere: Chiesetta di San Simeone Si trova sull'altipiano del Monte San Simeone, a oltre 1200 metri di quota; risale al Medioevo ed è stat ristrutturata varie volte durante i seco
4. 0.503  Bordano › Cosa vedere: Murales A Bordano sono presenti numerosi murales (231) che toccano varie tematiche ma soprattutto farfalle, che sono in pratica diventate l'anima stessa del paese. Per mo
5. 0.502  Bordano › Cosa vedere: Chiesa parrocchiale di Sant'Antonio Abate Dedicata al patrono del paese, è stata costruita interamente nuova dopo il terremoto, dato che della precedente era sostanzialme

**Turno 3.** Atteso: Lubiana non è coperta

scritta: `e a Lubiana?`


riscritta: `cosa vedere a Lubiana`


### e4 — Gorizia, con errori di battitura (3 turni)

**Turno 1.** Atteso: Palazzo Attems-Petzenstein

scritta: `pinacotteca a gorizia`

1. 0.683  Gorizia › Cosa vedere: Palazzo Attems-Petzenstein Pinacoteca dei Musei Provinciali Ospita la collezione di dipinti dei Musei Provinciali di Gorizia ed è sede di esposizioni temporanee. Indirizz

**Turno 2.** Atteso: Trattoria da Gianni

scritta: `dove magno tanto?`


riscritta: `trattoria con porzioni giganti a Gorizia`

1. 0.938  Gorizia › Dove mangiare: Trattoria da Gianni Assolutamente da provare. Famosa per le sue porzioni gigantesche. Indirizzo: Via Morelli

**Turno 3.** Atteso: via Manzoni

scritta: `parchegio gratis?`

1. 0.856  Aeroporto di Trieste-Ronchi dei Legionari › Come arrivare: P8 Parcheggio scoperto da 1.000 posti auto. Qui sono presenti parcheggi a sosta breve, parcheggi per disabili e colonnine elettriche. Prezzo: Gratuito fino a 30 minuti di
2. 0.853  Aeroporto di Trieste-Ronchi dei Legionari › Come arrivare: P7 Parcheggio multipiano coperto da 500 posti auto. Prezzo: Gratuito i primi 10 minuti di sosta; da 11 a 30 minuti di sosta: 2,00 €; da 31 a 60 minuti di sosta: 2,00 €; 2
3. 0.836  Gorizia › Come arrivare: Parcheggio Indirizzo: Via A. Manzoni 3 Prezzo: gratuito
4. 0.797  Aeroporto di Trieste-Ronchi dei Legionari › Come arrivare: P9 Situato di fronte alla stazione ferroviaria, è dedicato agli accompagnatori degli utenti dei servizi ferroviaria. Prezzo: Gratuito fino a 30 minuti di sosta; da 31 a 6
5. 0.715  Aquileia › Cosa vedere: Decumano Aratria Galla Un tratto di strada romana accanto al foro. Prezzo: gratis

riscritta: `parcheggio gratis a Gorizia`

1. 0.836  Gorizia › Come arrivare: Parcheggio Indirizzo: Via A. Manzoni 3 Prezzo: gratuito
2. 0.650  Gorizia › Come arrivare: Parcheggio Questo parcheggio è quasi sempre semivuoto, tranne che durante le manifestazioni importanti, in particolar modo durante la fiera di Sant’Andrea. Da lì a piedi,

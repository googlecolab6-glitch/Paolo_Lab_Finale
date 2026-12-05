# Terza prova a mano: 40 domande e 4 conversazioni nuove

Avvio, in PowerShell dalla cartella del progetto: `.\.venv\Scripts\python.exe esplorazione\prova_a_mano.py`. Attendi `Domanda>`; per uscire scrivi `esci`.

Copia la domanda com'è, errori compresi. Segna **sì** se la risposta attesa è fra i passaggi mostrati, **no** se manca. Quasi tutte sono senza "@":
è il punto da verificare. Ora si vede il testo intero dei passaggi. Le risposte attese sono state scritte leggendo il corpus, prima di provare la ricerca.
Esito automatico in `risultati/prova_bozza_4.md` e `risultati/prova_conversazioni_4.md`: guardalo dopo.

## A. Il luogo è nella frase, senza chiocciola

| # | domanda | risposta attesa | ok? | note |
|---|---|---|---|---|
| 1 | `C'è un museo sulla guerra a Forni Avoltri?` | Museo della Grande guerra | | |
| 2 | `Quante specie di farfalle ci sono a Bordano?` | oltre 400, Casa delle Farfalle | | |
| 3 | `Dove posso mangiare pesce ad Aquileia?` | Ristorante Corallo | | |
| 4 | `Quando si fa la Barcolana a Trieste?` | seconda domenica di ottobre | | |
| 5 | `Come arrivo a Valvasone in treno?` | stazione di Casarsa (6 km), poi autobus | | |
| 6 | `a Gorizia voglio una trattoria con porzioni enormi` | Trattoria da Gianni | | |
| 7 | `È pericoloso girare di notte a Pordenone?` | no, è una città tranquilla | | |
| 8 | `Chi ha scolpito il crocifisso della chiesa di Erto?` | Andrea Brustolon | | |
| 9 | `In che anno è stato completato il duomo di Palmanova?` | 1636 | | |
| 10 | `C'è un supermercato a Villa Vicentina? Che orari fa?` | iN's Mercato, lun-sab 8:30-20 | | |
| 11 | `Quanto ci vuole per salire al rifugio Flaiban Pacherini?` | circa 2 ore | | |
| 12 | `C'è un treno da Trieste a Lubiana?` | sì, dalla stazione di Villa Opicina | | |

## B. Il nome del posto non c'è

| # | domanda | risposta attesa | ok? | note |
|---|---|---|---|---|
| 13 | `gallerie antiaeree sotterranee della seconda guerra mondiale` | Kleine Berlin, Trieste | | |
| 14 | `ci sono serpenti velenosi sui sentieri?` | vipera dal corno, Val Rosandra | | |
| 15 | `il paese che ha ispirato Ippolito Nievo e Pasolini` | Cordovado | | |
| 16 | `statua portata in processione in barca` | Madonna della Salute, Marano Lagunare | | |
| 17 | `museo sui moti friulani del 1864` | Casa Andreuzzi, Meduno | | |
| 18 | `palazzo liberty progettato da Raimondo D'Aronco` | Palazzo del Comune, Udine | | |
| 19 | `gara di corsa che arriva a Piancavallo` | 10 miglia Aviano-Piancavallo, fine giugno | | |
| 20 | `In quale paese ha soggiornato Carducci?` | Arta Terme | | |
| 21 | `festa che ricorda un miracolo eucaristico` | Sacra Tovaglia, Valvasone | | |
| 22 | `percorsi per mountain bike in un parco naturale` | cinque percorsi, Prealpi Giulie | | |

## C. Eventi e mesi

| # | domanda | risposta attesa | ok? | note |
|---|---|---|---|---|
| 23 | `cosa c'è il 25 aprile a Redipuglia?` | Marcia di Redipuglia | | |
| 24 | `festival del folklore ad agosto a Gorizia` | Festival Mondiale del Folklore | | |
| 25 | `feste a settembre a San Daniele` | Festa Ladina | | |
| 26 | `che feste ci sono a Cormons?` | eventi della pagina regionale (Cormons non ha una pagina sua) | | |

## D. Scritte male

| # | domanda | risposta attesa | ok? | note |
|---|---|---|---|---|
| 27 | `quado si fa la barcollana` | seconda domenica di ottobre | | |
| 28 | `casa dele farfale a brodano` | Casa delle Farfalle | | |
| 29 | `ristorannte di pesce ad aquilea` | Ristorante Corallo | | |
| 30 | `trattorria con porzzioni giganti a gorizzia` | Trattoria da Gianni | | |

## E. La risposta non c'è: deve dirlo

| # | domanda | risposta attesa | ok? | note |
|---|---|---|---|---|
| 31 | `cosa vedere a Caorle` | Caorle non è coperta (è in Veneto) | | |
| 32 | `ristoranti a Villaco` | Villaco non è coperta (è in Austria) | | |
| 33 | `hotel economico a Cortina` | Cortina non è coperta | | |
| 34 | `c'è un museo archeologico a Portogruaro?` | Portogruaro non è coperta | | |
| 35 | `che cosa si può fare a Capodistria?` | Capodistria non è coperta (è in Slovenia) | | |
| 36 | `cosa vedre a jesollo` | Jesolo non è coperta | | |
| 37 | `acquario a Sappada` | nessun risultato | | |
| 38 | `fermata della metropolitana a Udine` | nessun risultato | | |
| 39 | `pista di go-kart a Maniago` | nessun risultato | | |
| 40 | `ristorante giapponese a Spilimbergo` | nessun risultato | | |

## Conversazioni

Il RAG non ricorda la frase precedente: prova la frase dell'utente (può fallire, è compito dell'agente) e poi quella riscritta (deve riuscire).

### e1. Un giorno ad Aquileia

| turno | frase dell'utente | riscritta | risposta attesa | ok? |
|---|---|---|---|---|
| 1 | `dove vedo dei mosaici ad Aquileia?` | = | basilica, fondo CAL, musei | |
| 2 | `c'è anche un cimitero romano?` | `cimitero romano ad Aquileia` | Sepolcreto | |
| 3 | `e per mangiare pesce?` | `ristorante di pesce ad Aquileia` | Ristorante Corallo | |

### e2. Borgo medievale: Valvasone

| turno | frase dell'utente | riscritta | risposta attesa | ok? |
|---|---|---|---|---|
| 1 | `come arrivo a Valvasone in treno?` | = | stazione di Casarsa, poi autobus | |
| 2 | `il castello com'è?` | `castello di Valvasone` | Castello del Lupo e piazza | |
| 3 | `a settembre fanno qualcosa di medievale?` | `festa medievale a settembre a Valvasone` | Rievocazione storica, seconda settimana di settembre | |

### e3. Prima un posto fuori dalla guida, poi uno dentro

| turno | frase dell'utente | riscritta | risposta attesa | ok? |
|---|---|---|---|---|
| 1 | `cosa c'è da vedere a Caorle?` | = | Caorle non è coperta | |
| 2 | `allora a Bordano` | `cosa vedere a Bordano` | Casa delle Farfalle | |
| 3 | `e a Lubiana?` | `cosa vedere a Lubiana` | Lubiana non è coperta | |

### e4. Gorizia, con errori di battitura

| turno | frase dell'utente | riscritta | risposta attesa | ok? |
|---|---|---|---|---|
| 1 | `pinacotteca a gorizia` | = | Palazzo Attems-Petzenstein | |
| 2 | `dove magno tanto?` | `trattoria con porzioni giganti a Gorizia` | Trattoria da Gianni | |
| 3 | `parchegio gratis?` | `parcheggio gratis a Gorizia` | via Manzoni | |

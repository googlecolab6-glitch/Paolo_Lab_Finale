# Prova a mano del RAG

Cosa si prova: `cerca_luoghi` (`rag_fvg.ricerca`), con l'indice in memoria. Non c'è ancora una risposta scritta dall'LLM.

## Avvio e uscita

Dal terminale di VS Code, nella cartella del progetto e con il `.venv` attivo:

```powershell
python esplorazione\sistema_rag.py
```

- Il caricamento dura circa 1–2 minuti: è pronto quando compare `Domanda>`.
- **Una sola località:** scrivila nella frase (`cosa vedere a Maniago`) o in fondo con la chiocciola (`parcheggio gratis
  @Gorizia`). Accetta piccoli refusi, come `@Aquilea` o `@Gardo`.
- **1 o 3 risultati** (k automatico, come per l'agente: 1 per una cosa precisa, 3 per scegliere in una categoria; dal 2026-12-08
  la modalità interattiva non passa più k = 5). Meno risultati, o `[nessun_risultato]`, sono normali: la ricerca non mostra i passaggi poco pertinenti.
- **Per uscire:** scrivi `esci` oppure premi `Ctrl+C`. Invio a vuoto non chiude più il programma.

## Come fare la prova

Il RAG **non ricorda** le domande precedenti: ogni riga è una ricerca a sé. Ricordare il contesto sarà compito
dell'agente, che riscriverà la domanda prima di chiamare `cerca_luoghi`. Per vedere la differenza, a ogni turno:

1. digita la frase **scritta dall'utente** e guarda se la risposta attesa è fra i passaggi mostrati (con k = 1: è il primo);
2. se c'è, digita anche la frase **riscritta** e confronta;
3. segna l'esito: sì / no.

Poi continua la conversazione con domande tue, senza guardare il corpus: è il test più onesto.

Le posizioni misurate sono in `risultati/prova_conversazioni.md`: guardale dopo. Si rigenerano con
`python esplorazione\sistema_rag.py --conversazioni`; le 50 domande singole con `--bozza`.

## Conversazioni

### Corta: farfalle a Bordano (2 turni)

| # | scritta dall'utente | riscritta con il contesto | risposta attesa | scritta: ok? | riscritta: ok? |
|---|---|---|---|---|---|
| 1 | `Dove posso vedere farfalle vive?` | già autonoma | Casa delle Farfalle, Bordano | | – |
| 2 | `e lì si può anche dormire?` | `dove dormire @Bordano` | Albergo Trattoria Alla Terrazza | |  |

### Corta: salita al Lussari (3 turni)

| # | scritta dall'utente | riscritta con il contesto | risposta attesa | scritta: ok? | riscritta: ok? |
|---|---|---|---|---|---|
| 1 | `Quanto costa la telecabina del Monte Lussari?` | già autonoma | 14 € andata e ritorno | | – |
| 2 | `e a piedi quanto ci si mette?` | `quanto tempo ci vuole a piedi per salire al Monte Lussari` | circa 3 ore, 1000 m di dislivello | |  |
| 3 | `il santuario quando è aperto?` | `orari del santuario @Monte Lussari` | quando è in funzione la telecabina | |  |

### Media: Aquileia, con refuso nella località (4 turni)

| # | scritta dall'utente | riscritta con il contesto | risposta attesa | scritta: ok? | riscritta: ok? |
|---|---|---|---|---|---|
| 1 | `orari museo archeologico @Aquilea` | già autonoma | mar-dom 8:30-19:30 | | – |
| 2 | `e quanto costa?` | `prezzo museo archeologico nazionale @Aquilea` | 6 €, 12 € con la Basilica | |  |
| 3 | `c'è un museo gratis?` | `museo gratis @Aquilea` | Museo nazionale paleocristiano, gio-dom 8:30-13:30 | |  |
| 4 | `come ci arrivo in treno?` | `come arrivare in treno @Aquilea` | treno fino a Cervignano, poi bus | |  |

### Media: domanda senza risposta, poi si cambia idea (3 turni)

| # | scritta dall'utente | riscritta con il contesto | risposta attesa | scritta: ok? | riscritta: ok? |
|---|---|---|---|---|---|
| 1 | `escape room @Pordenone` | già autonoma | non c'è nel corpus | | – |
| 2 | `allora un festival di libri?` | `festival di libri @Pordenone` | Pordenonelegge, settembre | |  |
| 3 | `e uno di cinema?` | `festival di cinema @Pordenone` | Le Giornate del cinema muto, ottobre | |  |

### Media: località non coperta, poi una vicina (4 turni)

| # | scritta dall'utente | riscritta con il contesto | risposta attesa | scritta: ok? | riscritta: ok? |
|---|---|---|---|---|---|
| 1 | `cosa vedere @Tarcento` | già autonoma | Tarcento non ha una pagina nel corpus | | – |
| 2 | `e a Venzone?` | `cosa vedere @Venzon` | Duomo, mummie | |  |
| 3 | `c'è qualche festa in autunno?` | `festa in autunno @Venzon` | Festa della zucca, ottobre | |  |
| 4 | `dove mangio cucina tipica?` | `ristorante di cucina tipica friulana @Venzon` | Alle Scaligere, Marcurele, Caffè Vecchio | |  |

### Lunga: due giorni a Trieste e sul Carso (6 turni)

| # | scritta dall'utente | riscritta con il contesto | risposta attesa | scritta: ok? | riscritta: ok? |
|---|---|---|---|---|---|
| 1 | `Cosa sono le osmize?` | già autonoma | case di contadini che vendono vino e prodotti propri | | – |
| 2 | `che vino si beve lì?` | `vino tipico del Carso` | Terrano | |  |
| 3 | `campo di concentramento da visitare @Trieste` | già autonoma | Risiera di San Sabba | | – |
| 4 | `è a pagamento?` | `la Risiera di San Sabba è a pagamento? @Trieste` | ingresso gratuito | |  |
| 5 | `ci sono feste a giugno?` | `eventi a giugno @Trieste` | Bloomsday, Triskell, Maremetraggio | |  |
| 6 | `Il giorno dopo vorrei andare in Val Rosandra, che autobus prendo?` | `autobus da Trieste @Val Rosandra` | 40 o 41 da via Ghega | |  |

### Lunga: si cambia posto e poi si torna al primo (8 turni)

| # | scritta dall'utente | riscritta con il contesto | risposta attesa | scritta: ok? | riscritta: ok? |
|---|---|---|---|---|---|
| 1 | `Ci sono le terme? @Grado` | già autonoma | Terme marine | | – |
| 2 | `e un campeggio?` | `campeggio @Grado` | Isola del Paradiso, Al Bosco, Belvedere Pineta | |  |
| 3 | `posso noleggiare una bici?` | `noleggio biciclette @Grado` | Elektra mobilità sostenibile | |  |
| 4 | `Poi ci spostiamo a Gorizia: c'è un parcheggio gratis?` | `parcheggio gratis @Gorizzia` | via Manzoni 3 | |  |
| 5 | `dove si mangia tanto?` | `trattoria con porzioni abbondanti @Gorizzia` | Trattoria da Gianni | |  |
| 6 | `che evento c'è ad agosto?` | `evento ad agosto @Gorizzia` | Festival Mondiale del Folklore, Puppet Festival | |  |
| 7 | `Tornando al primo posto, c'è una processione in barca?` | `processione in barca @Grado` | Perdòn de Barbana, luglio | |  |
| 8 | `e ci si arriva in treno?` | `come arrivare in treno @Grado` | no: treno fino a Cervignano o Monfalcone, poi autobus | |  |

# Assistente di viaggio per il Friuli Venezia Giulia

Prototipo di assistente agentico che aiuta il turista a organizzare una visita o un fine settimana in Friuli Venezia
Giulia: luoghi da visitare, come arrivare, dove mangiare, tenendo conto del meteo e delle distanze tra le località.
L'assistente risponde in una pagina web, cerca nella guida di Wikivoyage in italiano, consulta le previsioni meteo e calcola
le distanze, e cita sempre le fonti delle informazioni tratte dai documenti.

Progetto finale del corso ITS Alto Adriatico, **traccia B**. Consegna: 16 dicembre 2026.
Repository del gruppo: https://github.com/googlecolab6-glitch/Paolo_Lab_Finale.

Esempio di richiesta che il sistema deve gestire dall'inizio alla fine:

> «Sabato prevedo di visitare Cividale del Friuli e una seconda località nelle vicinanze: quali soluzioni
> sono consigliate in caso di pioggia?»

> **Avvio rapido**
> 1. LM Studio: caricare `qwen/qwen3-8b` con contesto ≥ 8192 e avviare il server sulla porta 1234.
> 2. Dalla cartella del progetto: `docker compose up -d` (la prima volta circa 5 minuti fra build e download).
> 3. Aprire http://localhost:8000.

**Capitoli:** [Come funziona](#come-funziona-in-breve) · [Architettura](#architettura) · [Gruppo](#gruppo) ·
[Prerequisiti](#prerequisiti) · [Avvio](#avvio) · [Fermare e riavviare](#fermare-e-riavviare) · [Configurazione](#configurazione) ·
[Indice e ingestion](#indice-e-ingestion-dei-documenti) · [Agente finto](#agente-finto-e-cerca_luoghi-finto) ·
[Strumenti MCP](#strumenti-mcp) · [Agente](#agente) · [Interfaccia web](#interfaccia-web) ·
[Contratti](#contratti-tra-i-componenti) · [Corpus e località](#corpus) · [Fonti e licenza](#fonti-e-licenza-dei-contenuti) ·
[Test](#test) · [Scelte tecniche](#scelte-tecniche-e-motivazioni) · [Valutazione](#valutazione) · [Limiti noti](#limiti-noti)

**Riga di comando.** I comandi sono scritti per Git Bash (o un'altra shell POSIX). In PowerShell le variabili d'ambiente si
impostano prima del comando (`$env:NOME='valore'; comando`) e il Python del venv è `.venv\Scripts\python`; gli equivalenti sono
indicati dove servono.

## Come funziona (in breve)

- Un **modello linguistico locale** (LM Studio, API compatibile con OpenAI) guida un **agente** che alterna chiamate al
  modello ed esecuzione di strumenti, con un numero massimo di iterazioni configurabile.
- Gli strumenti sono esposti da un **server MCP**:
  - `cerca_luoghi`: ricerca (RAG) nei passaggi delle pagine di Wikivoyage del FVG, con filtri per località e sezione;
  - `meteo`: previsioni per località e data (Open-Meteo);
  - `distanza`: distanza **in linea d'aria** tra due località, calcolata dal codice.
- Ogni informazione tratta dai documenti è accompagnata dalla **fonte** (località, sezione, URL) e il codice dell'agente
  verifica che le fonti mostrate vengano davvero dai risultati di `cerca_luoghi` del turno.
- Allo stesso modo il codice verifica le **distanze** scritte nella risposta: ogni «N km» deve venire dallo strumento
  `distanza` o dai passaggi recuperati, altrimenti viene tolto con una nota.
- Un'**interfaccia web** mostra l'elenco delle conversazioni a sinistra e la conversazione aperta a destra; mentre l'agente
  lavora mostra in diretta gli strumenti chiamati e il testo che si scrive, poi lo sostituisce con la versione verificata.
  Conversazioni e messaggi sono salvati in un database SQLite su un volume Docker.

## Architettura

Tutto parte con un solo `docker compose up`: quattro servizi in Docker, più LM Studio che resta sul computer (host).

```
 browser ──▶ web :8000 (pagina + API delle conversazioni + SQLite)
                │  contratto 2: POST /chat/stream (eventi) o POST /chat
                ▼
             agente :8001 (ciclo modello ↔ strumenti) ──▶ LM Studio sull'host :1234 (API OpenAI)
                │  MCP (Streamable HTTP, http://mcp:8002/mcp)
                ▼
             mcp :8002 (cerca_luoghi, meteo, distanza) ──▶ qdrant (indice vettoriale, solo rete interna)
                                                     └──▶ Open-Meteo (meteo e geocoding, su Internet)
```

| Servizio | Cosa fa | Porta | Dati persistenti | Tecnologie |
|---|---|---|---|---|
| `web` | pagina, API delle conversazioni, database, client dell'agente | 8000 (pubblicata) | volume `conversazioni` | FastAPI, HTML/JS/CSS senza build, `marked` + `DOMPurify`, SQLite (`sqlite3`) |
| `agente` | ciclo modello ↔ strumenti, verifica di citazioni e distanze, streaming degli eventi | 8001 (pubblicata per gli script da riga di comando) | — | FastAPI, SDK `openai` verso LM Studio, client `mcp` |
| `mcp` | server MCP con `cerca_luoghi` (modulo RAG `rag_fvg`), `meteo`, `distanza` | 8002 (pubblicata per gli script) | volume `modelli` (bge-m3), cartella `rag/indice/` montata in sola lettura | SDK `mcp` (FastMCP), `rag_fvg`, bge-m3 su CPU (torch CPU) |
| `qdrant` | database vettoriale dei passaggi | 6333 solo nella rete di Docker | volume `qdrant_dati` | Qdrant v1.20.0 |
| `ingestion` | ricostruisce l'indice (profilo `ingestion`: non parte mai con `up`) | — | `data/raw`, `data/rag`, `rag/indice` | stessa immagine di `mcp` |
| `agente_finto` | agente d'esempio per sviluppare il sito senza modello (profilo `finto`) | — | — | FastAPI (`contratti_fvg.agente_finto`) |

Chi chiama chi: il browser parla solo con `web`; `web` chiama `agente` (contratto 2) e non lo aspetta all'avvio (con agente o
LM Studio giù la pagina si apre e mostra l'errore nella conversazione); `agente` chiama LM Studio sull'host
(`host.docker.internal`) e il server `mcp`; `mcp` legge l'indice da Qdrant e chiama Open-Meteo per `meteo` e `distanza`.

## Gruppo

| Ruolo | Responsabilità | Cartelle | Membro |
|---|---|---|---|
| 1. Agente e strumenti | ciclo dell'agente, istruzioni di sistema, server MCP, strumenti `meteo` e `distanza`, verifica di citazioni e distanze | `agente/`, `strumenti/`, `contratti/` (contratto 1) | Giacomo |
| 2. Documenti e retrieval | acquisizione da Wikivoyage, pulizia, chunking, metadati, embedding, indice, `cerca_luoghi` | `rag/`, `valutazione/`, `esplorazione/` | Elia |
| 3. Applicazione | interfaccia web, database delle conversazioni, integrazione con l'agente, Docker Compose | `app/`, `contratti/` (contratto 2, agente finto) | Simone |

L'unione dei tre rami (`feature/agente-e-strumenti`, `feature_rag`, `feature_app`) e l'avvio con un solo comando sono sul ramo
`integrazione-e-avvio-con-docker` (Task 10 del piano del modulo RAG, spec §15).

## Prerequisiti

- **Docker Desktop** (o Docker con Docker Compose v2). Spazio su disco: circa 3,1 GB per le immagini del progetto più quella di Qdrant, e 2,2 GB per il modello bge-m3.
- **[LM Studio](https://lmstudio.ai/)** sul computer, con:
  - un modello che supporta il **tool calling**: predefinito **`qwen/qwen3-8b`** (Qwen3 8B; alternative provate dal ruolo 1:
    Qwen2.5 7B Instruct, Llama 3.1 8B Instruct; con una GPU da almeno 16 GB Qwen3 14B o Mistral Small);
  - il modello caricato con una **lunghezza di contesto di almeno 8192 token** (istruzioni, cronologia e passaggi recuperati
    non entrano in un contesto più corto);
  - il **server locale avviato sulla porta 1234** (dai container si raggiunge come `host.docker.internal:1234`).

LM Studio è l'unico prerequisito esterno: non serve installare Python né scaricare a mano dati o modelli. Serve la connessione a
Internet al primo avvio (immagini Docker, modello bge-m3) e per `meteo` e `distanza` (Open-Meteo).

## Avvio

1. Avviare LM Studio, caricare il modello e avviare il server (porta 1234).
2. Dalla cartella del progetto:

   ```bash
   docker compose up -d          # la prima volta, o dopo aver cambiato il codice: docker compose up -d --build
   ```

3. Aprire **http://localhost:8000**.

Non serve un file `.env`: ogni variabile ha un valore predefinito nel `docker-compose.yml` (vedi [Configurazione](#configurazione)).
Per vedere lo stato e i log: `docker compose ps`, `docker compose logs -f mcp` (o `agente`, `web`).

### Cosa succede al primo avvio e quanto dura

1. Docker costruisce le tre immagini (sito, agente, strumenti) e scarica quella di Qdrant.
2. Partono `qdrant`, `mcp`, `agente` e `web`. Il sito risponde subito.
3. Il server `mcp` parte subito e prepara la ricerca in background: carica in Qdrant l'indice pronto della repo (`rag/indice/`,
   nessuna ingestion e nessuna codifica) e scarica bge-m3 (2,2 GB) nel volume `modelli`. Finché non ha finito, `cerca_luoghi`
   risponde con l'errore `indice_in_preparazione` ("ricerca nei documenti in preparazione, riprova tra qualche minuto"): l'agente
   lo dice all'utente e `meteo` e `distanza` funzionano già.
4. Dal secondo avvio non si scarica più nulla: la collezione di Qdrant c'è già ed è uguale ai file, quindi non si ricarica.

**Tempi misurati** il 2026-12-09 su un portatile Intel i7-1355U, solo CPU, Docker 29.5.3, LM Studio con `qwen/qwen3-8b`:

| Momento | Tempo |
|---|---|
| Costruzione delle immagini (`--build`) | 191 s (immagini: strumenti/mcp 2,57 GB, agente 297 MB, web 221 MB) |
| Primo avvio: sito pronto (`/health`) | 10 s |
| Primo avvio: `cerca_luoghi` pronto | 94 s, compreso il download di bge-m3 (dipende dalla connessione) |
| Riavvio (`docker compose down` + `up`): sito pronto | 3 s |
| Riavvio: `cerca_luoghi` pronto | 21 s (collezione di Qdrant già presente, non ricaricata) |
| Riavvio con la collezione di Qdrant alterata | 21 s: la collezione viene ricaricata dai file |
| Risposta dell'assistente con uno strumento (Qwen3 8B su CPU) | 113–242 s (`distanza` 113 s, `meteo` 186 s, `cerca_luoghi` 242 s); primo testo dopo 97–165 s |

La ricerca nei documenti richiede meno di un secondo: quasi tutto il tempo di una risposta è del modello linguistico su CPU.
Mentre aspetta, la pagina mostra i passi in diretta e resta usabile. Su un computer con GPU, o con un modello più piccolo, le
risposte sono molto più veloci.

**Casi di guasto verificati** (stessa data):

- LM Studio non raggiungibile → nella conversazione compare "Il modello linguistico non risponde. Verifica che LM Studio sia
  avviato."; la pagina resta usabile e la domanda si può rifare.
- Agente fermo → "L'assistente non è raggiungibile in questo momento."
- Conversazioni conservate dopo `docker compose down` + `docker compose up`.

## Fermare e riavviare

```bash
docker compose down        # ferma e rimuove i container; volumi e dati restano
docker compose up -d       # riparte in pochi secondi
```

**Mai `docker compose down -v`**: `-v` cancella i volumi, cioè

- `conversazioni`: tutte le conversazioni e i messaggi salvati;
- `modelli`: bge-m3, che al prossimo avvio si riscarica (2,2 GB);
- `qdrant_dati`: la collezione di Qdrant, che al prossimo avvio si ricarica dai file (pochi secondi in più).

Le conversazioni sopravvivono a `docker compose restart`, a `down` + `up` e al riavvio del computer.

## Configurazione

Il file `.env` è **facoltativo**: senza, valgono i valori predefiniti del compose e tutto parte su una macchina pulita. Per
cambiare qualcosa: copiare `.env.example` in `.env` (ignorato da Git), togliere il `#` davanti alla riga e adattare il valore;
poi `docker compose up -d` ricrea solo i servizi interessati. Ogni variabile è commentata in `.env.example`.

| Variabile | Servizio | Predefinito | Significato |
|---|---|---|---|
| `LMSTUDIO_URL` | agente | `http://host.docker.internal:1234/v1` | endpoint OpenAI-compatibile di LM Studio sull'host |
| `MODELLO` | agente | `qwen/qwen3-8b` | nome del modello caricato in LM Studio |
| `TEMPERATURA` | agente | `0.2` | temperatura (bassa = tool calling più affidabile) |
| `MAX_ITERAZIONI` | agente | `6` | giri massimi del ciclo modello ↔ strumenti in un turno |
| `TIMEOUT_MODELLO_S` | agente | `600` | secondi massimi per una chiamata al modello (Qwen3 su CPU ragiona a lungo) |
| `MCP_URL` | agente | `http://mcp:8002/mcp` | indirizzo del server MCP |
| `AGENTE_FINTO` | agente | `0` | `1` = risposte d'esempio senza modello |
| `TIMEOUT_HTTP_S` | mcp | `5` | timeout verso Open-Meteo (per ogni fase di ogni chiamata) |
| `CERCA_LUOGHI_FINTO` | mcp | `0` | `1` = `cerca_luoghi` finto con gli esempi del contratto (senza indice né modello) |
| `RAG_MODELLO_EMBEDDING` | mcp, ingestion | `bge-m3` | modello di embedding (nome breve); va cambiato solo insieme all'ingestion (vedi sotto) |
| `RAG_COLLEZIONE` | mcp, ingestion | `fvg` | **prefisso** della collezione Qdrant: la collezione è `<prefisso>_<modello>` (`fvg_bge-m3`) |
| `RAG_TOKEN`, `RAG_OVERLAP` | mcp, ingestion | `250`, `0.15` | chunking dell'indice: devono coincidere con `rag/indice/manifesto.json` |
| `RAG_MODELLO_RERANKER` | mcp | `BAAI/bge-reranker-v2-m3` | reranker (spento di default: troppo lento su CPU) |
| `RAG_SOGLIA` | mcp | `0.0` | soglia minima di punteggio dei passaggi |
| `AGENTE_URL` | web | `http://agente:8001` | indirizzo dell'agente (`http://agente_finto:8001` per l'agente finto) |
| `AGENTE_TIMEOUT_S` | web | `660` | secondi di attesa dell'agente: in streaming **fra un evento e il successivo**, per `POST /chat` l'intero turno |
| `CRONOLOGIA_MAX_MESSAGGI` | web | `20` | messaggi della cronologia mandati all'agente a ogni turno |

Fissate nel compose (non nel `.env`): `DB_PERCORSO=/dati/conversazioni.db` (volume `conversazioni`), `RAG_QDRANT_URL=http://qdrant:6333`,
`RAG_CARTELLA_DATI=/indice` (la cartella `rag/indice/` montata), `RAG_CARTELLA_MODELLI=/modelli` e `HF_HOME=/modelli` (volume `modelli`).
Il progetto Docker si chiama sempre `assistente-fvg`, così volumi e conversazioni non dipendono dal nome della cartella.

### Cambiare il modello di LM Studio

1. In LM Studio caricare il nuovo modello (con tool calling e contesto ≥ 8192).
2. Nel `.env` scrivere il suo nome come lo mostra LM Studio, per esempio `MODELLO=qwen/qwen2.5-7b-instruct`.
3. `docker compose up -d`: si ricrea solo `agente`; conversazioni e indice restano.

### Variabili del modulo RAG fuori da Docker

Usando `rag_fvg` direttamente (test, script di misura), le stesse impostazioni hanno questi valori predefiniti:

| Variabile | Default | Significato |
|---|---|---|
| `RAG_CARTELLA_DATI` | `data/rag` | cartella dei dati salvati (vedi sotto); in Docker `/indice` |
| `RAG_MODELLO_EMBEDDING` | `bge-m3` | nome breve del modello di embedding (`crea_embedder`) |
| `RAG_TOKEN` | `250` | token per chunk con cui l'indice è stato fatto |
| `RAG_OVERLAP` | `0.15` | sovrapposizione fra chunk con cui l'indice è stato fatto |
| `RAG_COLLEZIONE` | `fvg` | **prefisso** della collezione Qdrant: la collezione è `<prefisso>_<modello>` (`fvg_bge-m3`) |
| `RAG_QDRANT_PERCORSO` / `RAG_QDRANT_URL` | `data/rag/qdrant` / vuoto | Qdrant incorporato nella cartella, oppure server a quell'indirizzo |
| `RAG_CARTELLA_MODELLI` | `data/modelli` | cartella dei modelli scaricati |

Il motore parte dai **tre file di dati** in `RAG_CARTELLA_DATI`, senza rileggere il dump (li scrive l'ingestion): `localita.json`
(località con coordinate, madre, URL, aree e alias), `chunks.jsonl` (un passaggio per riga, UTF-8) e `manifesto.json` (modello,
token, overlap, collezione, dump e numero di chunk). All'avvio il manifesto si confronta con le variabili sopra e la collezione Qdrant
con i chunk del file (numero, id, testi: ~0,05 s sul corpus vero); se qualcosa non torna il motore non riscrive nulla e risponde
`indice_mancante` con il motivo.

## Indice e ingestion dei documenti

**L'indice arriva pronto nella repo** (`rag/indice/`, ~33 MB): `manifesto.json`, `localita.json` (134 località), `chunks.jsonl`
(3351 passaggi) e `vettori_bge-m3.npz` (vettori densi e sparsi di bge-m3 già calcolati), più `LEGGIMI.md` con l'attribuzione.
All'avvio il server `mcp` lo carica in Qdrant senza ricalcolare nulla. L'ingestion **non fa parte dell'avvio**: serve solo per
ricostruire l'indice (dump nuovo, altro modello di embedding, altra lunghezza dei chunk, correzioni alla pulizia).

Il corpus si costruisce dal dump di Wikivoyage in italiano del 01-11-2026
(`itwikivoyage-20261101-pages-articles.xml.bz2`), filtrando le pagine del Friuli Venezia Giulia. Il dump è fisso per
rendere il corpus riproducibile: lo script lo scarica da un mirror dei dump Wikimedia
(`https://ftp.acc.umu.se/mirror/wikimedia.org/dumps/itwikivoyage/20261101/itwikivoyage-20261101-pages-articles.xml.bz2`;
il sito ufficiale e archive.org non conservano più il dump completo) e ne verifica lo SHA-256
`18c89b359819cf36d0ceb82934d9f1853464d478a6048dd0adfb63cbe2c081fc`.

Comandi (servizio `ingestion`, profilo `ingestion`: `docker compose run` lo avvia anche senza `--profile ingestion`):

```bash
# indice di prova: scarica il dump se manca (in data/raw/) e scrive in data/rag/ (locale, ignorata da Git)
docker compose run --rm ingestion
# indice del prodotto: come sopra ma sovrascrive rag/indice/ (poi si committano i file nuovi)
docker compose run --rm ingestion python -m rag_fvg.ingestion --scarica --pubblica
# dopo OGNI ingestion: il motore in funzione tiene in memoria la vecchia collezione
docker compose restart mcp
```

- Un'ingestion **senza** `--pubblica` sostituisce in Qdrant la collezione con quella di prova (`data/rag/`); resta così finché
  `mcp` non si riavvia e ricarica `rag/indice/` (l'indice del prodotto).
- I vettori già calcolati si riusano dalla cache `data/rag/`: si codifica solo ciò che è nuovo o cambiato. Senza cache la codifica
  di tutti i chunk con bge-m3 su CPU richiede circa 14–15 minuti.
- Fuori da Docker (dalla radice, con il venv): `python -m rag_fvg.ingestion [--scarica] [--pubblica]`.

### Cambiare il modello di embedding

L'indice pronto vale per un solo modello e una sola lunghezza dei chunk, quelli scritti nel manifesto. Per cambiarli:

1. Nel `.env` impostare il nuovo modello (`RAG_MODELLO_EMBEDDING=...`) ed eventualmente `RAG_TOKEN` e `RAG_OVERLAP`.
2. Ricostruire l'indice del prodotto: `docker compose run --rm ingestion python -m rag_fvg.ingestion --scarica --pubblica`.
3. `docker compose up -d`: ricrea `mcp` con le nuove variabili (un semplice `restart` non le rilegge), che carica in Qdrant il
   nuovo indice. Mai `down -v`.
4. Per renderlo il predefinito per tutti: aggiornare il valore predefinito di `RAG_MODELLO_EMBEDDING` nel `docker-compose.yml`
   e committare `rag/indice/`.

Se si cambia il modello nel `.env` **senza** rifare l'ingestion, `cerca_luoghi` risponde `indice_mancante` ("indice fatto con X,
la configurazione chiede Y") con il comando da lanciare, e il sito resta usabile: mai risultati di un indice sbagliato. Oggi
`crea_embedder` conosce solo `bge-m3` (più `finto` per i test); gli altri modelli arrivano con il banco di prova (Task 12–13).

## Agente finto e `cerca_luoghi` finto

Per sviluppare il sito senza LM Studio c'è l'agente finto (profilo `finto`), che risponde con gli esempi del contratto 2 scelti in
base al messaggio (un messaggio con «errore» dà un turno fallito, uno con «meteo» un errore dello strumento `meteo`):

```bash
AGENTE_URL=http://agente_finto:8001 docker compose --profile finto up -d     # oppure AGENTE_URL nel .env
```

In PowerShell: `$env:AGENTE_URL='http://agente_finto:8001'; docker compose --profile finto up -d`.

In alternativa `AGENTE_FINTO=1` fa rispondere con un testo d'esempio l'agente vero, senza usare il modello. `CERCA_LUOGHI_FINTO=1`
fa restituire a `cerca_luoghi` gli esempi del contratto 1 (solo Cividale del Friuli e Udine) invece di interrogare l'indice.
Attenzione ai due predefiniti diversi: nel compose `CERCA_LUOGHI_FINTO` vale `0` (il `cerca_luoghi` vero), mentre il codice degli
strumenti, lanciato fuori da Docker senza la variabile, usa `1`, cioè il finto (`strumenti/strumenti_fvg/server.py`, funzione `main`, e
`cerca_luoghi.py`): così i test degli strumenti girano senza indice né modello.

## Strumenti MCP

Il server `mcp` (SDK `mcp`, trasporto Streamable HTTP, `http://mcp:8002/mcp`) espone tre strumenti. Ognuno restituisce
**sempre** un JSON: in caso di successo l'oggetto del risultato, altrimenti il formato di errore unico del contratto 1
`{"errore": "<codice>", "messaggio": "...", "suggerimenti": [...]}` (un risultato è un errore se e solo se ha la chiave `errore`;
nessuna eccezione esce dallo strumento; `errore_interno` è l'ultima rete). Dettagli ed esempi JSON in `docs/contratti.md`.

| Strumento | Descrizione | Parametri | Risultato | Errori |
|---|---|---|---|---|
| `cerca_luoghi` | cerca nella guida Wikivoyage del FVG passaggi su luoghi, attrazioni, cibo, eventi e consigli di viaggio | `query`, `localita` (facoltativo), `sezione` (facoltativo), `k` (facoltativo, 1–20: senza, lo sceglie il RAG), `al_coperto` (facoltativo: vero = senza i posti sicuramente all'aperto) | `risultati`: passaggi con `id`, testo, località, sezione, URL, punteggio | `nessun_risultato`, `localita_non_coperta`, `parametri_non_validi`, `indice_mancante`, `indice_in_preparazione` (una `sezione` sbagliata non è un errore: Task 10.8) |
| `meteo` | previsione per una località del FVG e una data (Open-Meteo) | `localita`, `data`: `AAAA-MM-GG`, `oggi`, `domani`, `dopodomani` o giorno della settimana (prossima occorrenza, oggi incluso; fuso Europe/Rome) | `localita`, `data`, `giorno`, `temperatura_min`, `temperatura_max`, `probabilita_precipitazione`, `descrizione`, solo per oggi `temperatura_attuale` e `ora_rilevazione`, `modello` (ItaliaMeteo ARPAE ICON 2i, griglia di circa 2 km, finché copre il giorno, circa 3 giorni; poi il globale di Open-Meteo), `fonte` | `localita_non_trovata`, `data_non_valida` (fuori dai 16 giorni di previsione, da oggi a oggi + 15), `servizio_non_disponibile`, `parametri_non_validi` |
| `distanza` | distanza **in linea d'aria** (non stradale) tra due località del FVG, calcolata dal codice (formula dell'emisenoverso) sulle coordinate del geocoding Open-Meteo | `da`, `a` | `da`, `a`, `km` (0,1 km), `tipo`, `nota` («il percorso su strada è più lungo») | `localita_non_trovata` (il messaggio dice quale delle due), `servizio_non_disponibile` |

`parametri_non_validi` (l'errore torna al modello perché si corregga) nasce in più punti: gli argomenti non conformi allo schema
(parametro mancante o di tipo sbagliato) sono rifiutati da FastMCP prima che lo strumento giri, e il client MCP dell'agente
(`interpreta_risultato`) li traduce in questo codice; gli strumenti lo emettono direttamente solo `meteo` (data non riconosciuta) e
`cerca_luoghi` (`k` fuori da 1–20); il ciclo dell'agente lo emette per argomenti non JSON o strumento sconosciuto. Un `localita` o
`sezione` vuoto ("" o spazi), che i modelli piccoli mandano per dire "nessun filtro", vale come filtro assente.

### `cerca_luoghi` in dettaglio (modulo RAG)

Ricerca nei passaggi di Wikivoyage (`Motore.cerca_luoghi` del pacchetto `rag_fvg`). Funziona in modo autonomo: per la ricerca
"vicino a" usa le coordinate già presenti nel corpus e non dipende da altri strumenti. La tabella descrive tutti i parametri del
motore; lo strumento MCP ne espone all'agente quattro (`query`, `localita`, `sezione`, `k`): gli altri filtri il RAG li ricava dal
testo della domanda.

**Parametri**

| Parametro | Tipo | Obbligatorio | Descrizione |
|---|---|---|---|
| `query` | stringa | sì | testo della richiesta |
| `localita` | stringa | no | filtro per località (paese, città o zona, non un museo o un locale); accetta alias e nomi locali (`Trst` → Trieste), forme brevi (`Cividale`), alias scritti a mano (`Carso` → Carso triestino, `rag/dati/alias_filtro.txt`) e refusi (`cividal`, `gado`: vedi `localita_intesa`); il nome della regione (`Friuli Venezia Giulia`, `FVG`) vuol dire nessun filtro (`localita_ignorata`); se manca si cerca nel testo della domanda |
| `sezione` | stringa | no | preferenza di sezione (es. `Cosa vedere`, `Come arrivare`, `Dove mangiare`, `Dove alloggiare`, `Eventi e feste`; alias come `Dove dormire`, `eventi`, `da vedere`). Se non esiste o non ha passaggi pertinenti si cerca in tutte le sezioni (`sezione_ignorata`, Task 10.8) |
| `vicino_a` | stringa | no | nome di una località del corpus (stesse regole di `localita`, vedi `vicino_a_inteso`): si cercano i passaggi entro `raggio_km` dalle sue coordinate |
| `raggio_km` | numero | no | raggio per `vicino_a`, predefinito 10 |
| `mese` | intero 1–12 | no | filtro per gli eventi |
| `al_coperto` | `sì` / `no` | no | `sì` = solo luoghi classificati al coperto (musei, chiese, ristoranti...), `no` = solo all'aperto; assente = nessun filtro |
| `k` | intero | no | numero di risultati, 1–20; se manca lo decide il RAG dalla domanda (1 o 3, dal Task 8) |

**Risultato** (esempio)

```json
{
  "risultati": [
    {
      "id": "Cividale_del_Friuli#Cosa_vedere#3",
      "tipo": "scheda",
      "nome": "Tempietto longobardo",
      "testo": "Cividale del Friuli › Cosa vedere\n...",
      "localita": "Cividale del Friuli",
      "sezione": "Cosa vedere",
      "sottosezione": null,
      "fonte": "Cividale del Friuli",
      "url": "https://it.wikivoyage.org/wiki/Cividale_del_Friuli",
      "punteggio": 0.82,
      "lat": 46.0951,
      "lon": 13.4331,
      "coordinate_approssimative": false,
      "info": { "orari": "...", "prezzo": "..." },
      "al_coperto": "sì",
      "citata_in": []
    }
  ]
}
```

- `id` è stabile e identifica il passaggio: l'agente lo usa per citare la fonte, il revisore lo confronta con i
  risultati del turno.
- `tipo` vale `scheda` (singolo luogo, con `nome` e `info`) oppure `testo` (testo libero della sezione).
- `info` contiene solo i campi presenti nella fonte (orari, prezzo, telefono...).
- `coordinate_approssimative` è `true` quando la scheda non ha coordinate proprie e usa quelle della località.
- `citata_in` elenca le altre pagine in cui compare la stessa scheda. Se si filtra per una di queste, `localita`, `fonte` e
  `url` sono quelli della pagina chiesta.
- `fonte` è il titolo della pagina a cui porta `url`: per gli eventi presi dalla pagina regionale è diverso da `localita`.
- `punteggio` serve solo a ordinare i risultati della stessa ricerca, non a confrontare ricerche diverse.
- `risultati` è sempre **un unico elenco**, anche quando i passaggi sono più di uno (con il k automatico 1 o 3). **Richiesta
  all'agente** (requisito dell'utente, 2026-12-06): se arrivano più risultati, presentarli tutti **in un'unica risposta**, non in
  messaggi separati.
- `al_coperto` vale `sì`, `no` o `non so` (classificazione dal tipo di scheda e da parole chiave nel nome).
- **Filtri scritti male** (Task 9.4). `localita` e `vicino_a` passano dalla regola dei refusi `domanda.localita_scritta_male`: una
  lettera di differenza sui nomi corti, due sui lunghi, un solo candidato, nessun luogo esterno vicino al FVG altrettanto simile
  ("maiano" è sia Marano sia Majano). Una parola vera (italiana o comune, scritta nella guida, nome di abitanti) o un alias di 3 lettere
  danno solo una correzione incerta: `localita_non_coperta` con i suggerimenti ("officina" → "Forse: Opicina"). Con una correzione sicura la ricerca si fa sulla località
  corretta e la risposta ha in più, accanto a `risultati` (o all'errore `nessun_risultato`), i campi facoltativi
  `"localita_intesa": "Cividale del Friuli"` e `"vicino_a_inteso": "Udine"`. Ci sono **solo** se il nome usato è diverso da quello
  passato: `cividal` e `Cividale` li hanno, `Cividale del Friuli` (anche con maiuscole o spazi diversi) e gli alias come `Trst` no.
  **Richiesta all'agente:** se c'è `localita_intesa`, dirlo all'utente ("ho cercato a Cividale del Friuli").
- **Filtri ignorati** (Task 10.8, dalla batteria dell'integrazione). Accanto a `risultati` (o all'errore `nessun_risultato`) possono
  esserci `"sezione_ignorata": "Costo"` (la sezione non esiste, oppure con quella sezione non c'era nessun passaggio pertinente: si è
  cercato in tutte), `"localita_ignorata": "Friuli Venezia Giulia"` (il nome della regione: si è cercato su tutta la guida) e `"nota"`,
  una frase per il modello ("La sezione «Costo» non esiste: ho cercato in tutte le sezioni."). Con una sezione valida che ha risultati
  la risposta è quella di prima, senza campi in più.
- I passaggi della sezione `Eventi e feste` hanno anche `mesi` (lista di interi). Gli eventi della pagina regionale
  che riguardano un paese senza pagina restano della pagina regionale, ma hanno le coordinate vere del paese e un
  dettaglio di posizione nel testo (es. "Osoppo (UD), a 25 km da Udine, a 3 km da Trasaghis").

**Errori** (restituiti come risposta strutturata, non come eccezione)

```json
{ "errore": "localita_non_coperta", "messaggio": "...", "suggerimenti": ["..."] }
```

| Codice | Quando |
|---|---|
| `localita_non_coperta` | `localita` o `vicino_a` non è nel corpus (per un nome fuori dal FVG, un luogo esterno o un comune FVG senza pagina il messaggio lo dice: vedi la scelta "Filtri di `cerca_luoghi` più tolleranti"). Con un refuso incerto il messaggio è "La località 'maiano' non è nel corpus. Forse: Marano Lagunare." e `suggerimenti` riporta i candidati (al massimo 3); altrimenti `suggerimenti` riporta eventuali nomi simili, nessuno per un luogo che esiste fuori dalla guida (Villaco, Lubiana). Tranne che per un luogo esterno, il messaggio finisce con "Se è il nome di un luogo (museo, monumento, locale) e non di un paese, ripeti la ricerca senza «localita» con il nome nella «query»." (Task 10.8) |
| `nessun_risultato` | nessun passaggio supera la soglia di pertinenza; se l'agente aveva passato `localita`, il messaggio aggiunge "Se può trovarsi in un'altra località, riprova senza «localita»." |
| `parametri_non_validi` | tipi o valori fuori intervallo (es. `k` > 20, `mese` > 12) |
| `indice_mancante` | il motore non può partire dai dati salvati; il messaggio dice il motivo e finisce con il comando da lanciare (`docker compose run --rm ingestion`). Cause: l'ingestion non è stata eseguita; uno dei tre file di dati manca, è vuoto, troncato o non è JSON; la collezione Qdrant manca o non contiene gli stessi chunk dei file; modello di embedding, token, overlap o collezione del manifesto non coincidono con la configurazione ("indice fatto con X, la configurazione chiede Y"); Qdrant incorporato già aperto da un altro programma ("chiudi l'altro programma"); Qdrant non raggiungibile dopo 60 s di tentativi. Il server parte lo stesso e risponde così a ogni ricerca |
| `indice_in_preparazione` | il server MCP è appena partito e sta ancora caricando l'indice in Qdrant e il modello di embedding (al primo avvio anche il download di bge-m3): "riprova tra qualche minuto" |

## Agente

Il ciclo dell'agente è un grafo di **LangGraph** (`agente/agente_fvg/grafo.py`, chiamato da `esegui_turno` in `ciclo.py`): uno
`StateGraph` con quattro nodi (`modello`, `strumenti`, `verifica`, `limite`), al massimo `MAX_ITERAZIONI` chiamate al modello. A ogni
giro il modello risponde a parole (fine del turno) oppure chiede strumenti, che l'agente esegue sul server MCP rimandando al
modello i risultati, errori compresi. Se le iterazioni finiscono, la risposta è un testo fisso che invita a riformulare la domanda
(non è un errore del turno). L'agente è **senza memoria**: la cronologia gliela manda il sito a ogni turno.

- **Istruzioni di sistema** (`prompt.py`): informazioni solo dai passaggi recuperati, citazioni obbligatorie, `distanza` per le
  località vicine (mai stimare distanze), orari e prezzi solo se presenti nei passaggi con l'avvertenza che possono non essere
  aggiornati, località fuori dalla guida dichiarate come non coperte, richieste fuori tema rifiutate
  spiegando il motivo, richieste ambigue con una domanda di chiarimento, errori degli strumenti segnalati all'utente. La data di
  oggi è nel prompt solo come informazione:
  le date relative ("sabato") le risolve lo strumento `meteo`.
- **Citazioni verificate** (`citazioni.py`): l'agente etichetta i risultati di `cerca_luoghi` del turno con `F1`, `F2`… (stesso
  `id` = stessa etichetta), il modello cita `[Fn]`, il codice tiene solo le etichette esistenti, costruisce `fonti` dai risultati
  veri, rinumera in `[1]`, `[2]`… e toglie le citazioni non verificabili con una nota (`citazioni_scartate`). Etichette brevi
  perché i modelli piccoli ricopiano male gli `id` lunghi.
- **Distanze verificate** (`distanze.py`): ogni «N km» della risposta deve venire da `distanza` o dai passaggi; altrimenti viene
  tolto con una nota.
- **Errori del turno**: LM Studio spento o in timeout → `modello_non_raggiungibile` (con un messaggio diverso per il tempo scaduto);
  ogni altro guasto → `errore_interno`. `GET /health` risponde anche con LM Studio spento.
- **Streaming** (`POST /chat/stream`): gli stessi passi di `POST /chat`, mandati man mano come eventi (vedi
  [Contratti](#contratti-tra-i-componenti)). Il ragionamento di Qwen3 (`reasoning_content`) non si mostra mai.

Prova da riga di comando, con i servizi avviati (contratto 2):

```bash
curl -s localhost:8001/health
curl -s -X POST localhost:8001/chat -H "Content-Type: application/json" -d '{"id_conversazione":"prova","messaggio":"Cosa posso vedere a Cividale del Friuli?","cronologia":[]}'
```

`/health` risponde `{"stato":"ok"}`. La risposta di `/chat` è sempre HTTP 200 con `risposta`, `fonti`, `strumenti`,
`citazioni_scartate` ed `errore`; se LM Studio è spento `risposta` è vuota ed `errore` vale
`{"codice": "modello_non_raggiungibile", ...}`.

## Interfaccia web

- Elenco delle conversazioni a sinistra, dalla più recente, con titolo (i primi 50 caratteri del primo messaggio) e voce aperta
  evidenziata; conversazione aperta a destra, messaggi dell'utente e dell'assistente distinguibili; campo di testo con pulsante
  Invia e tasto Invio.
- **Rinomina ed eliminazione** delle conversazioni (estensioni facoltative della traccia): icone a matita e cestino su ogni voce.
  La rinomina si fa sul posto (Invio o clic altrove salvano, Esc annulla) e non cambia l'ordine dell'elenco; un titolo scelto
  non viene più sostituito dal primo messaggio. L'eliminazione chiede conferma dentro la voce (il pulsante con il fuoco è
  «Annulla») ed è bloccata durante un turno; se una conversazione sparisce mentre l'agente risponde, la risposta si scarta.
  API: `PATCH /api/conversazioni/{id}` (`{"titolo": …}`, 1–100 caratteri) e `DELETE /api/conversazioni/{id}` (204), 404 se
  la conversazione non esiste.
- **Conversazioni fissate** (2026-12-13): la puntina su ogni voce la tiene in cima all'elenco, anche dopo un riavvio; un secondo clic la toglie. Fra le fissate
  e fra le altre vale l'ordine per ultima attività, e all'avvio si apre sempre l'ultima usata. API: `PATCH /api/conversazioni/{id}` con `{"fissata": true}`. I
  database già esistenti ricevono la colonna `fissata` al primo avvio, senza perdere le chat.
- **Pagina d'accoglienza** per la conversazione vuota: cosa sa fare l'assistente e quattro domande d'esempio cliccabili, una per
  strumento (guida, meteo, distanza), scelte tra i casi riusciti della batteria. «Nuova conversazione» non crea doppioni se
  quella aperta è ancora vuota.
- **Durante il turno** un riquadro mostra i passi in diretta con un'icona per strumento ("Cerco nella guida", "Controllo il
  meteo", "Calcolo la distanza", con i parametri, poi esito e durata) e il testo che il modello sta scrivendo, parola per parola;
  l'invio resta bloccato fino alla fine. Il testo di un giro che poi chiama uno strumento si cancella. Un **cronometro** mostra da
  quanto dura il turno e dopo 45 s una nota spiega che su CPU una risposta può richiedere alcuni minuti.
- **A fine turno** il testo viene sostituito dalla versione verificata (citazioni controllate e rinumerate), con le **fonti** sotto
  la risposta, una scheda per fonte (numero, documento, sezione, link a Wikivoyage), e il pannello «Strumenti utilizzati»
  (riga leggibile, argomenti esatti, esito, durata). I rimandi `[n]` nel testo diventano numeri cliccabili che portano alla
  scheda della fonte, solo per i numeri presenti nelle fonti verificate. Nel database si salva solo questa versione finale.
- Grafica: colori della bandiera del Friuli Venezia Giulia (blu e oro), font di sistema (niente si scarica a runtime), adatta
  anche a finestre strette e con il movimento ridotto se il sistema lo chiede.
- Risposte in Markdown (tabelle comprese) rese con `marked` e ripulite con `DOMPurify` (niente script iniettati).
- Errori (agente non raggiungibile, timeout, LM Studio spento, streaming interrotto) come avviso nella conversazione, salvato;
  la pagina resta usabile.
- Database SQLite con due tabelle, `conversazioni` e `messaggi` (fonti, strumenti e citazioni scartate come JSON validato con i
  modelli del contratto). Il messaggio dell'utente si salva prima di chiamare l'agente.
- L'attribuzione a Wikivoyage (CC BY-SA) è nel piè di pagina.

## Contratti tra i componenti

Descritti in [`docs/contratti.md`](docs/contratti.md), con esempi JSON di successo ed errore; nel codice, modelli Pydantic
condivisi nel pacchetto `contratti/` (`contratti_fvg`), scritto dal ruolo Applicazione (modelli del contratto 2, esempi, agente
finto) con `strumenti.py` aggiunto dal ruolo 1 (contratto 1 e formato di errore unico). Un contratto cambia solo con una modifica
esplicita segnalata al gruppo. Lo strumento `salva_itinerario` (salvare un itinerario dopo conferma dell'utente) è un'estensione
prevista nei documenti iniziali del gruppo, non implementata.
Principio: ogni strumento funziona in modo autonomo; i collegamenti tra strumenti sono miglioramenti successivi.

- **Contratto 1 – risultati di `cerca_luoghi`** (documenti e retrieval → agente), con il formato di errore unico per tutti gli
  strumenti e i codici di `meteo` e `distanza`.
- **Contratto 2 – messaggi tra interfaccia e agente.** L'agente è un servizio HTTP senza memoria: `GET /health`, `POST /chat`.
  - Richiesta: `id_conversazione`, `messaggio`, `cronologia` (solo testo, ultimi `CRONOLOGIA_MAX_MESSAGGI`).
  - Risposta (sempre HTTP 200): `risposta` in Markdown con marcatori `[n]`, `fonti` verificate (`numero`, `id`, `documento`,
    `sezione`, `url`), `strumenti` (`nome`, `argomenti`, `esito`, `errore`, `durata_ms`), `citazioni_scartate`, `errore`
    (`null` oppure `{codice, messaggio}`).
  - Codici di errore: `modello_non_raggiungibile`, `errore_interno` (agente); `agente_non_raggiungibile`, `timeout_agente`
    (applicazione).
- **Contratto 2 – streaming (estensione del Task 10).** `POST /chat/stream` riceve lo stesso corpo e risponde con server-sent
  events: `strumento_inizio` (nome, argomenti), `strumento_fine` (esito, durata, errore), `testo` (un pezzo di testo grezzo) e
  `fine` (la stessa risposta che darebbe `POST /chat`, sempre presente, ultimo evento). Il sito lo usa con
  `POST /api/conversazioni/{id}/messaggi/stream`; `POST /chat` resta identico per i test e gli script di valutazione.

## Corpus

- **Fonte:** [Wikivoyage in italiano](https://it.wikivoyage.org), dump del 01-11-2026.
- **Licenza:** i testi sono distribuiti con licenza
  [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/). Ogni risultato riporta l'URL della pagina di origine.
- **Criterio di selezione:** pagine che dichiarano la regione Friuli Venezia Giulia, più le pagine con coordinate
  all'interno del territorio regionale.
- **Regola di selezione in dettaglio:** entra una pagina che dichiara il FVG (quickbar o footer), oppure che ha
  coordinate dentro il confine regionale e non dichiara un'altra regione né solo stati esteri; più la pagina
  regionale. Escluse Dolomiti, Val Visdende e la sua strada delle malghe (descrivono il Veneto). Risultato: **134 località** (132 per
  regione dichiarata, 1 per coordinate — Collio (territorio) —, 1 pagina regionale), **3351 passaggi**.
- **Nomi delle località:** il filtro accetta il nome esatto (senza badare a maiuscole e accenti), gli alias presi dai
  redirect di Wikivoyage e dai titoli senza parentesi (`Trst`, `Grado`, `Collio`...), le forme brevi univoche
  (`Cividale`) e piccoli errori di battitura (`gorizzia`).
- **Località collegate:** distretti e frazioni con una pagina propria sono figli della località madre (es. Centro,
  Periferia nord ed est di Trieste; Opicina, Prosecco e Contovello). Filtrare `Trieste` include anche i figli.
- **Metadati per chunk:** `id`, `tipo` (scheda o testo), `localita`, `localita_madre`, `sezione`, `sottosezione`, `url`,
  `fonte_pagina`, `nome` (schede), `lat`/`lon` e `coordinate_approssimative`, `al_coperto`, `mesi` (eventi), `info` (orari,
  prezzo, telefono... solo se presenti), `citata_in` (altre pagine con la stessa scheda), `luoghi_citati`.
- **Dati geografici di supporto** (`rag/dati/`, © OpenStreetMap contributors, licenza ODbL): confine del FVG e elenco
  dei 215 comuni con coordinate e provincia.

### Località comprese

Le 134 località del corpus (tra parentesi quadre la località madre, tra parentesi tonde il numero di passaggi). Comprendono tutte
le 22 località dell'elenco iniziale del gruppo, verificate con l'API di Wikivoyage il 2026-11-24 (Aquileia, Cividale del Friuli,
Duino, Forni di Sopra, Gemona del Friuli, Gorizia, Gradisca d'Isonzo, Grado (pagina «Grado (Italia)»), Lignano Sabbiadoro, Marano
Lagunare, Muggia, Palmanova, Pordenone, Sacile, San Daniele del Friuli, Sappada, Spilimbergo, Tarvisio, Tolmezzo, Trieste, Udine,
Venzone). L'elenco si ristampa alla fine di ogni ingestion.

| # | Località | # | Località | # | Località |
|---|---|---|---|---|---|
| 1 | Aeroporto di Trieste-Ronchi dei Legionari (51) | 46 | Gorizia (58) | 91 | Raveo (24) |
| 2 | Alta Via Resiana (7) | 47 | Gradisca d'Isonzo (38) | 92 | Resia (15) |
| 3 | Amaro (17) | 48 | Grado (Italia) (63) | 93 | Rigolato (19) |
| 4 | Ampezzo (Italia) (46) | 49 | Laghi di Fusine (14) | 94 | Ronchi dei Legionari (43) |
| 5 | Andreis (25) | 50 | Lago di Cavazzo (13) | 95 | Sacile (15) |
| 6 | Aquileia (42) | 51 | Laguna di Grado (10) | 96 | San Canzian d'Isonzo (22) |
| 7 | Arco alpino friulano (5) | 52 | Laguna di Marano (7) | 97 | San Daniele del Friuli (30) |
| 8 | Arta Terme (29) | 53 | Latisana (26) | 98 | San Vito al Tagliamento (22) |
| 9 | Artegna (18) | 54 | Latisanotta [Latisana] (11) | 99 | Sappada (42) |
| 10 | Aviano (14) | 55 | Lauco (21) | 100 | Sappada Vecchia (17) |
| 11 | Barcis (17) | 56 | Lignano Pineta (32) | 101 | Sauris (35) |
| 12 | Basaldella (Campoformido) [Udine] (10) | 57 | Lignano Sabbiadoro (55) | 102 | Sella Nevea (4) |
| 13 | Bordano (24) | 58 | Litorale del Friuli-Venezia Giulia (1) | 103 | Sentiero del Pellegrino (Monte Lussari) (10) |
| 14 | Borgo Grotta Gigante (17) | 59 | Litorale lagunare friulano (5) | 104 | Sentiero naturalistico Piave - Val Sesis (13) |
| 15 | Carnia (11) | 60 | Magredi del Cellina (18) | 105 | Sequals (29) |
| 16 | Carso triestino (43) | 61 | Malborghetto-Valbruna (29) | 106 | Sesto al Reghena (25) |
| 17 | Castelnovo del Friuli (18) | 62 | Maniago (52) | 107 | Sgonico (24) |
| 18 | Cavazzo Carnico (20) | 63 | Marano Lagunare (29) | 108 | Socchieve (24) |
| 19 | Centro di Trieste [Trieste] (90) | 64 | Meduno (17) | 109 | Spilimbergo (22) |
| 20 | Cervignano del Friuli (26) | 65 | Moggio Udinese (19) | 110 | Tarvisiano (7) |
| 21 | Cima Sappada (17) | 66 | Monfalcone (59) | 111 | Tarvisio (57) |
| 22 | Cimolais (20) | 67 | Monte Lussari (15) | 112 | Tolmezzo (40) |
| 23 | Cividale del Friuli (18) | 68 | Monte Zoncolan (5) | 113 | Toppo (Travesio) (24) |
| 24 | Claut (22) | 69 | Montereale Valcellina (24) | 114 | Tramonti di Sopra (18) |
| 25 | Clauzetto (20) | 70 | Muggia (40) | 115 | Tramonti di Sotto (16) |
| 26 | Collio (territorio) (11) | 71 | Opicina [Periferia est di Trieste] (27) | 116 | Trasaghis (20) |
| 27 | Comeglians (21) | 72 | Ovaro (27) | 117 | Travesio (16) |
| 28 | Contovello [Periferia nord di Trieste] (11) | 73 | Palmanova (23) | 118 | Treppo Carnico (12) |
| 29 | Cordovado (30) | 74 | Paluzza (43) | 119 | Trieste (65) |
| 30 | Duino (13) | 75 | Parco naturale delle Dolomiti Friulane (7) | 120 | Udine (92) |
| 31 | Enemonzo (24) | 76 | Parco naturale delle Prealpi Giulie (22) | 121 | Vajont (14) |
| 32 | Erto e Casso (25) | 77 | Paularo (59) | 122 | Val Canale (5) |
| 33 | Fagagna (27) | 78 | Percorso Vecchia Strada della Valcellina (13) | 123 | Val Cimoliana (11) |
| 34 | Fiumicello (19) | 79 | Periferia est di Trieste [Trieste] (42) | 124 | Val Rosandra (31) |
| 35 | Fiumicello Villa Vicentina (5) | 80 | Periferia nord di Trieste [Trieste] (19) | 125 | Valli e Dolomiti friulane (4) |
| 36 | Fogliano Redipuglia (31) | 81 | Pianura friulana (4) | 126 | Valvasone (36) |
| 37 | Foresta del Cansiglio (16) | 82 | Pievi della Carnia (10) | 127 | Venezia Giulia (18) |
| 38 | Forni Avoltri (34) | 83 | Pinzano al Tagliamento (25) | 128 | Venzone (45) |
| 39 | Forni di Sopra (96) | 84 | Poffabro (16) | 129 | Verzegnis (35) |
| 40 | Forni di Sotto (18) | 85 | Polcenigo (22) | 130 | Villa Santina (22) |
| 41 | Frisanco (14) | 86 | Pontebba (39) | 131 | Villa Vicentina (15) |
| 42 | Friuli (11) | 87 | Porcia (16) | 132 | Vito d'Asio (25) |
| 43 | Friuli-Venezia Giulia (46) | 88 | Pordenone (24) | 133 | Vivaro (17) |
| 44 | Gemona del Friuli (42) | 89 | Preone (18) | 134 | Zuglio (17) |
| 45 | Gemonese (4) | 90 | Prosecco [Periferia nord di Trieste] (12) |  |  |

## Fonti e licenza dei contenuti

I testi delle località provengono da **[Wikivoyage in italiano](https://it.wikivoyage.org/)** e sono distribuiti con licenza
**[Creative Commons Attribuzione – Condividi allo stesso modo (CC BY-SA)](https://creativecommons.org/licenses/by-sa/4.0/deed.it)**.
I passaggi dell'indice (`rag/indice/`) sono testo di Wikivoyage suddiviso e arricchito di metadati: chi li riutilizza deve citare
la fonte e mantenere la stessa licenza (vedi `rag/indice/LEGGIMI.md`). Ogni risposta che usa questi contenuti cita la pagina e la
sezione di provenienza con il link, dove si trovano anche l'elenco degli autori e la cronologia delle modifiche. L'attribuzione è
mostrata anche nel piè di pagina dell'interfaccia web.
Previsioni meteo e geocoding: [Open-Meteo](https://open-meteo.com/). Confine e comuni del FVG in `rag/dati/`: © OpenStreetMap
contributors, licenza ODbL.

## Test

I test automatici non richiedono rete, LM Studio né Docker. Installazione (dalla radice, Python 3.12):

```bash
python -m venv .venv
.venv/Scripts/python -m pip install pytest
.venv/Scripts/python -m pip install -e ./contratti -e ./strumenti -e ./agente --config-settings editable_mode=compat   # ruolo 1
.venv/Scripts/python -m pip install -e "./contratti[finto,test]" -e "./app[test]"                                    # ruolo 3
.venv/Scripts/python -m pip install -e ./rag                                                                         # ruolo 2
```

Comandi (dalla radice, Git Bash; `PYTHONIOENCODING=utf-8` serve su Windows per l'output con lettere accentate). In PowerShell:
`$env:PYTHONIOENCODING='utf-8'; .venv\Scripts\python -m pytest app/tests -q` (e così per gli altri).

```bash
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest contratti/tests strumenti/tests agente/tests -q   # contratti, strumenti, agente: 510
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest app/tests -q                                       # sito: 56
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest valutazione/test_batteria_integrazione.py -q       # controlli della batteria: 50
cd rag && PYTHONIOENCODING=utf-8 ../.venv/Scripts/python -m pytest -m "not lento"                         # RAG veloci: 689, nessun modello né dump
cd rag && PYTHONIOENCODING=utf-8 ../.venv/Scripts/python -m pytest -m lento                               # RAG lenti: dump e modelli veri, ~6,5 min
```

- Per i test lenti del RAG i modelli si cercano in `RAG_CARTELLA_MODELLI` (se mancano si scaricano, ~4,3 GB con il reranker).
- **Perché `editable_mode=compat`:** con l'installazione editabile predefinita, lanciando pytest dalla radice i test di `agente/`
  non trovano i moduli `tests` e `valutazione`. La modalità `compat` crea file `.pth` che puntano alle cartelle dei pacchetti.
- I test di `agente/` richiedono installato anche `strumenti`: due test (`test_con_server_vero` e `test_integrazione`) girano
  contro il vero server MCP collegato in memoria.
- La dipendenza `mcp<2` è fissata di proposito: il codice usa l'API della versione 1 dell'SDK (`FastMCP`,
  `streamablehttp_client`), cambiata nella 2. Per questo `rag_fvg` non dipende più da `mcp` (chiedeva la 2.3.0).
- Test dello streaming: nell'agente una sequenza di eventi con un modello finto che segue uno script (l'evento `fine` è uguale alla
  risposta di `POST /chat`); nel sito l'inoltro degli eventi, il salvataggio della sola versione finale e lo streaming interrotto.

## Scelte tecniche e motivazioni

Ogni scelta del modulo RAG è riportata qui con il motivo, le alternative considerate e i limiti, nell'ordine
della pipeline (dump → corpus → parsing → arricchimento → chunking → dedup → embedding → ricerca → valutazione). Le
scelte segnate *da verificare* sono decise ma saranno confermate o corrette dai numeri del banco di prova. In fondo
ci sono le scelte dell'integrazione e dell'avvio con Docker (Task 10, spec §15). Le scelte del ruolo Agente e strumenti e del ruolo
Applicazione (ciclo come grafo di LangGraph, citazioni con etichette brevi, SQLite, pagina senza build...) sono riassunte nelle sezioni
[Agente](#agente) e [Interfaccia web](#interfaccia-web); i loro documenti completi sono in `docs/HANDOFF.md`,
`docs/handoff_applicazione.md` e `docs/claude/`.

### Fonte: dump fisso di Wikivoyage invece dell'API

**Scelta.** Il corpus si costruisce dal dump `itwikivoyage-20261101-pages-articles.xml.bz2`, scaricato da un mirror
Wikimedia con SHA-256 verificato.
**Perché.** Gli `id` dei passaggi dipendono dal contenuto: con l'API o con il dump `latest` il corpus cambia nel tempo
e gli `id` citati dall'agente smetterebbero di corrispondere. Con un file fisso due ingestion danno lo stesso indice
e i risultati della valutazione restano confrontabili. Il dump contiene anche i redirect, che servono per gli alias.
**Alternative scartate.** API MediaWiki (dati che cambiano, limiti di richieste, più lento); scraping HTML (fragile e
senza la struttura dei template).
**Limiti.** Le informazioni sono ferme al 01-11-2026 (vedi Limiti noti). Il sito ufficiale e archive.org non
conservano più il dump completo: per questo si usa un mirror e il file va conservato.

### Selezione del corpus: regione dichiarata oppure coordinate nel confine reale

**Scelta.** Entra una pagina che dichiara il FVG (quickbar o footer), oppure che ha coordinate dentro il **poligono
reale** della regione (OpenStreetMap, semplificato a 317 vertici) e non dichiara un'altra regione né solo stati esteri;
più la pagina regionale. Escluse Dolomiti, Val Visdende e "Strada delle malghe in Val Visdende" (dichiarano anche il FVG
ma descrivono il Veneto).
**Perché.** La categoria "Friuli-Venezia Giulia" di Wikivoyage è incompleta (Opicina, Prosecco e i quartieri di
Trieste non ci sono): prendere tutto dal dump evita buchi. Il rettangolo delle coordinate prenderebbe pagine di Veneto,
Slovenia e Austria; il poligono no. Il controllo dello stato esclude pagine slovene vicine al confine (Nova Gorica).
**Alternative scartate.** Solo la categoria (incompleta); solo la regione dichiarata (perde Collio (territorio));
rettangolo di coordinate (prende pagine fuori regione).
**Risultato.** 134 località: 132 per regione dichiarata, 1 per coordinate, 1 pagina regionale.
**Limiti.** Il poligono semplificato ha un errore di circa 500 m sul bordo; una pagina senza regione e senza coordinate
non può entrare. Le tre esclusioni sono un elenco scritto a mano.

### Parsing del wikitext: conteggio delle graffe, non espressioni regolari

**Scelta.** Le schede (`{{see …}}`, `{{eat …}}`, …) si trovano contando le graffe aperte e chiuse; i campi si dividono
solo sulle `|` di primo livello; i commenti `<!-- -->` si tolgono per primi.
**Perché.** Una scheda può contenere altri template (`{{Simbolo|UNESCO}}`) e link con barra (`[[Siti longobardi|siti]]`):
una regex non-greedy si ferma al primo `}}` interno e taglia la scheda, e una divisione ingenua sulle `|` spezza i
link. Togliendo prima i commenti le schede commentate non diventano schede fantasma. Le coordinate accettano anche
la virgola decimale e i gradi/primi/secondi (il quickbar di Gorizia è in `45°56′06.72″`).
**Alternative scartate.** Regex sui template (si rompe con l'annidamento); librerie di parsing completo del wikitext
(dipendenza pesante per un sottoinsieme piccolo di template).
**Risultato.** 3.487 schede con nome nelle pagine candidate, nessuna eccezione sul dump intero.
**Correzione (2026-12-02): template dentro le frasi.** La pulizia toglieva tutti i template, anche quelli che mostrano
testo: "`{{marker|nome=Stazione di Gorizia Centrale}}`, posta lungo la ferrovia" diventava "`, posta lungo la ferrovia`". Ora
si tengono il nome di `{{marker}}` (140 casi in 52 pagine), la sigla di `{{IATA}}` e la strada di `{{strada}}`; gli altri
template continuano a sparire. *Alternativa scartata:* tenere il testo di ogni template, perché porterebbe nei passaggi
parametri di mappe, immagini e avvisi di servizio. *Risultato:* passaggi con un nome perso da 47 a 1, passaggi totali da
3.367 a 3.368; la recall@5 dell'anteprima non cambia (0,589): migliora il testo dato all'agente, non quella misura.
**Correzione (2026-12-04): template a blocco ed etichette.** Si recuperano gli elenchi di luoghi con una descrizione
(`Citylist`, `Destinationlist`, `Regionlist`), le note e i sentieri (dati e tappe in ordine); restano fuori avvisi di servizio,
mappe, citazioni e la tabella del clima di Gorizia. Ogni voce di un elenco è un paragrafo, così il chunking non unisce un luogo
alla descrizione di un altro. Le voci senza descrizione non si tengono: un nome da solo non informa. Un'etichetta in grassetto
sopra le schede ("**Farmacie**") diventa la sottosezione delle schede invece di un passaggio a sé: spariscono i 34 passaggi
fatti solo di "Farmacia/Farmacie". I punti di elenco rimasti vuoti si tolgono. *Risultato:* 3.353 passaggi, con testo identico a
un altro da 158 a 123.
**Correzione (2026-12-04, seconda prova a mano): schede scritte male nella fonte.** Quattro pagine lasciavano codice wiki nei passaggi: una
scheda con un titolo dentro la descrizione, una chiusa con una sola graffa, "alt=" finito nel nome, una scheda in mezzo a una frase
("servito dall'ATAP di Pordenone"). Le regole sono generali, non legate alle singole pagine. *Risultato:* schede estratte 2.330 su 2.330
(prima 2.328), nessun residuo, 3.351 passaggi.
**Velocità (2026-12-05).** La costruzione del corpus richiedeva circa 190 s su 13.891 pagine. Il profilo ha mostrato due cause: la ricerca
della graffa di chiusura avanzava un carattere alla volta, e per leggere regione e stato si divideva in campi ogni template della pagina,
4 volte per pagina (965.000 divisioni). Ora si salta da un delimitatore al successivo con `str.find` e si divide solo il template cercato,
riconosciuto dal nome. *Risultato:* lettura del dump e corpus da 233,6 s a 14,9 s, con località, alias, pagine e passaggi **identici**
(confronto con `esplorazione/confronta_corpus.py`); test lenti da 11 a 6,5 minuti. Per le prove e le misure corpus e passaggi si salvano
anche su disco (`valutazione/cache_corpus.py`): la prova a mano parte in circa 15 s invece di 3,5 minuti.

### Nomi delle località: esatto → alias → forma breve univoca → errore di battitura

**Scelta.** `localita` e `vicino_a` si risolvono in quest'ordine: nome esatto (senza maiuscole e accenti); alias dai
redirect e dai titoli senza parentesi (`Trst`, `Grado`, `Collio`); forma breve a parola intera di almeno 4 lettere se
porta a una sola località (`Cividale`); somiglianza ≥ 0,85 se porta a una sola località (`gorizzia`). Se nulla
funziona, errore `localita_non_coperta` con suggerimenti (somiglianza ≥ 0,6).
**Perché.** L'utente e l'agente scrivono i nomi in molti modi; la catena va dal più sicuro al meno sicuro e accetta un
risultato solo se è univoco, così un nome ambiguo ("Lignano": due pagine) non viene indovinato.
**Alternative scartate.** Abbassare la soglia di somiglianza (per "Cividale" servirebbe 0,59, che farebbe entrare
abbinamenti sbagliati); solo nome esatto (troppo rigido per un modello locale piccolo).
**Correzione dopo le misure (Task 6 bis).** Sul dump vero "Venezia" veniva risolta come forma breve di "Venezia
Giulia" (un'area): la domanda q23, che deve rispondere "località non coperta", avrebbe dato risultati sbagliati. Ora la
forma breve non porta mai ad aree o alla pagina regionale (che restano raggiungibili col nome intero o un alias), e il
trattino separa le parole come lo spazio ("Malborghetto" → "Malborghetto-Valbruna"). Se il nome non si risolve, i
suggerimenti propongono prima i nomi che iniziano così, aree comprese ("Carso" → "Carso triestino"), così l'agente può
chiedere "intendevi…?".
**Risultato.** 34 varianti di nomi etichettate a mano (`valutazione/campioni/varianti_nomi.yaml`): da 31 a **33
corrette**; tutti i filtri del set di valutazione si comportano come atteso.
Infine, un nome che è la *fine* del titolo vale solo dopo una **testa geografica generica** (Lago/Laghi, Monte, Val,
Valle, Sella, Passo, Foresta, Bosco, con eventuale "di/del…"): "Fusine" → "Laghi di Fusine", "Zoncolan" → "Monte
Zoncolan". La forma breve iniziale ha la precedenza ("Cavazzo" → "Cavazzo Carnico", non "Lago di Cavazzo").
**Alternativa scartata.** Accettare qualsiasi fine di titolo univoca: controllata sui 135 titoli, risolverebbe parole
comuni su località sbagliate ("Terme" → "Arta Terme", "Pineta" → "Lignano Pineta", "Vecchia" → "Sappada Vecchia").
**Limiti.** Una parola generica di almeno 4 lettere che inizia un solo titolo verrebbe risolta su quella località.

### Località madre: i quartieri dentro la città

**Scelta.** Una pagina è figlia di un'altra se la sua introduzione la dichiara distretto, frazione o quartiere di una
pagina del corpus; le aree (Carso triestino, Carnia) non sono mai madri. Il filtro `localita = X` include X e tutte le
figlie, anche su più livelli (Opicina → Periferia est di Trieste → Trieste).
**Perché.** La pagina "Trieste" ha "Cosa vedere" quasi vuoto: i musei sono in "Centro di Trieste", Miramare in
"Periferia nord". Senza questo legame, "cosa vedere a Trieste" non troverebbe quasi nulla.
**Alternative scartate.** Un elenco fisso di quartieri (non si aggiorna e non vale per altre città); considerare madri
anche le aree (porterebbe dentro paesi che non c'entrano).
**Risultato.** 8 località con madre.

### Mesi degli eventi

**Scelta.** Dal testo dell'evento si estraggono i mesi: nomi dei mesi a parola intera; intervalli inclusivi anche a
cavallo d'anno ("da novembre a febbraio" → 11, 12, 1, 2); stagioni e aggettivi stagionali (estate, estivo → 6, 7, 8);
feste a data fissa (Ferragosto 8, Epifania 1, Natale 12, Carnevale 2). Se c'è un mese esplicito, la stagione si ignora.
**Perché.** Wikivoyage non riporta date precise ma solo mesi o stagioni; il filtro `mese` permette domande come "eventi
a Pordenone il 10 luglio". La regola "mese esplicito batte stagione" evita mesi spuri da nomi come "Invito di
Primavera … in marzo".
Nei chunk di testo della sezione eventi la regola vale **riga per riga** (un evento per riga dell'elenco) e i mesi
delle righe si uniscono (correzione del Task 6 bis: le "sagre estive" di Trieste sparivano perché un'altra riga dello
stesso chunk diceva "dicembre").
**Risultato.** Eventi regionali senza mese da 17 a 11 su 78; eventi locali con mese 23 su 27. Su 30 eventi etichettati
a mano (`valutazione/campioni/campione_eventi.yaml`): precisione dei mesi 1,00, recall da 0,92 a **0,97**; località
degli eventi regionali 15/15.
Gli errori di battitura su mesi e feste sono tollerati solo se la parola ha almeno 7 lettere, non è più lunga di
quella giusta e ne differisce per **una sola lettera sbagliata o mancante** ("Carnavale", "Carneval", "febraio").
**Alternativa scartata.** Tolleranza per somiglianza generica (difflib ≥ 0,85): sul dump trasformava "naturale" in
Natale (192 volte) e "maggiore" in maggio (121). Con la regola stretta, nelle sezioni eventi del corpus si correggono
solo "Carnavale" e "Carneval", entrambi giusti.
**Limiti.** Granularità al mese; il Carnevale è mobile (assegnato a febbraio); refusi più gravi di una lettera fanno
perdere il mese; una frase spezzata su due righe fuori da un elenco viene letta come due righe.

### Al coperto: euristica su tipo e nome della scheda

**Scelta.** Ogni scheda riceve sì / no / non so. Ristoranti, bar, alloggi e negozi sono sempre "sì"; per gli altri
decidono parole chiave a parola intera nel nome (museo, chiesa, grotta, pieve… → sì; parco, lago, sentiero, cimitero…
→ no). Se compaiono parole di entrambi i tipi ("Piazza del Duomo") o nessuna, "non so". Del nome conta la parte prima
di " con " ("Palazzo Coronini Cronberg con parco": il parco è un accessorio, non il luogo) e "pinacoteca" è tra le
parole al chiuso (correzioni del Task 6 bis).
**Perché.** La pioggia è nell'esempio ufficiale e in più domande del set di valutazione, ma Wikivoyage non indica cosa
è al chiuso. In caso di conflitto si sceglie "non so" perché un falso "sì" manda l'utente all'aperto sotto la pioggia.
**Alternative scartate.** Classificazione con un LLM (lenta in ingestion e non riproducibile); nessun metadato (si
lascerebbe tutto alla ricerca semantica, comunque confrontata nei test).
**Risultato.** Su 2.340 schede: 1.134 sì, 141 no, 1.065 non so. Campione di 50 schede etichettate a mano
(`valutazione/campioni/campione_al_coperto.yaml`), stratificato sul valore previsto: precisione dei "sì" 18/18 e dei
"no" 15/15 (prima della correzione 14/15 per il palazzo "con parco"). I 17 "non so" sono in realtà 9 all'aperto, 4 al
chiuso e 4 incerti: il filtro "sì + non so" porterebbe quindi molti luoghi all'aperto, ed è per questo che nella griglia
i "sì" vanno davanti.
**Da verificare.** Nella griglia si confrontano tre strade: filtro "sì", filtro "sì + non so" con i "sì" davanti (per
non perdere castelli e palazzi visitabili), solo ricerca semantica.

### Eventi della pagina regionale e paesi senza pagina

**Scelta.** Gli eventi della pagina regionale vanno al paese che nominano se è nel corpus (fonte = pagina regionale).
Se il paese non ha pagina, l'evento resta regionale ma prende le coordinate vere del comune e un dettaglio di
posizione nel testo, es. "Osoppo (UD), a 25 km da Udine, a 3 km da Trasaghis" (capoluogo + comune del corpus più
vicino). Le coordinate vengono da un elenco statico dei 215 comuni del FVG (OpenStreetMap, ODbL), versionato nel repo.
**Perché.** Così una ricerca "vicino a Gemona" trova anche l'evento di Osoppo, e la risposta sa dire dove si trova il
paese. Il file statico rende l'ingestion riproducibile e senza rete.
**Alternative scartate.** Usare il tool `distanza` del collega durante l'ingestion (dipendenza da un altro componente,
richieste in rete, risultato non riproducibile): il file è invece proposto come fonte comune anche per quel tool.
Prefissi accorciati dei nomi risolti con la ricerca permissiva ("Valli" → "Valli e Dolomiti friulane", sbagliato):
si accettano solo nomi esatti.
**Risultato.** Eventi regionali con paese da 48 a 56 su 78; 9 eventi di paesi senza pagina con coordinate e dettaglio.

### Chunking: schede intere e testo libero a 250 token

**Scelta.** Due tipi di passaggi. *Scheda*: un luogo, un passaggio intero (intestazione "Località › Sezione" + nome,
alt, descrizione, indirizzo, orari, prezzo). *Testo libero*: tagli su paragrafo, poi frase, poi parola; base 250
token; sovrapposizione fino al 30% (le ultime frasi **intere** del passaggio precedente, dal 2026-12-04: se l'ultima è troppo lunga non
si ripete nulla, perché riprenderne un pezzo faceva iniziare il passaggio a metà frase); mai a cavallo di due sezioni.
`id` stabili `Località#Sezione#n`.
**Perché.** Il chunking a lunghezza fissa spezza i luoghi a metà; una scheda intera porta insieme nome, orari e
posizione. L'intestazione dà al passaggio il contesto di dove si trova. La sovrapposizione evita di perdere una frase
che cade sul taglio; il tetto al 30% evita duplicati (prima della correzione un paragrafo intero poteva essere
copiato, fino all'83%). 250 token sono un compromesso tra precisione (passaggi corti) e contesto (passaggi lunghi).
**Alternative scartate.** Lunghezza fissa per caratteri; chunking semantico con embedding (costoso e meno
riproducibile); un passaggio per sezione intera (troppo lungo per le pagine grandi come Trieste).
**Risultato.** 3.597 passaggi prima del dedup (2.340 schede, 1.257 di testo); mediana del testo 30 parole.
**Unità di misura.** I «250 token» (`RAG_TOKEN`) sono contati **a parole**: in token veri di bge-m3 sono circa 425 (1,7 per parola).
**Verifica delle lunghezze (2026-12-14, `valutazione/risultati/misure_lunghezza_chunk.md`).** Stesso modello (bge-m3) e stesse domande, cambia
solo la lunghezza massima del testo libero. Configurazione del prodotto:

| lunghezza (parole) | passaggi | R@1 ufficiale con filtri | R@1 bozza 2 | R@1 bozza 2 con refusi | recall@5 bozza 2 con refusi | parole medie (bozza 2) |
|---|---|---|---|---|---|---|
| 150 | 3519 | 0,628 | 0,881 | 0,848 | 0,932 | 114 |
| **250 (scelta)** | 3351 | 0,628 | 0,929 | 0,871 | 0,944 | 128 |
| 250 senza sovrapposizione | 3343 | 0,628 | 0,929 | 0,871 | 0,939 | 126 |
| 350 | 3295 | 0,628 | 0,929 | 0,867 | 0,953 | 140 |
| 500 | 3273 | 0,628 | 0,929 | 0,871 | 0,953 | 142 |
| 700 | 3257 | 0,628 | 0,929 | 0,867 | 0,953 | 145 |
| 1000 | 3252 | 0,628 | 0,929 | 0,871 | 0,953 | 147 |

150 è peggiore; da 250 in su i risultati sono quasi uguali, perché le schede restano intere e metà dei testi liberi non supera 33 parole: fra 350 e
1000 cambia solo il 2–3% dei passaggi. 500 e 1000 hanno una recall@5 appena più alta e R@1 uguale. **Decisione dell'utente: resta 250**: stessa R@1, passaggi
più corti per il modello, e soglie e prove del prodotto sono state fatte con questo valore. Togliendo la soglia il quadro non cambia.
**Limiti.** Il vantaggio di 500 vale pochissime domande, quindi non si può dire che 250 sia il migliore in assoluto; i pesi sono tarati su 250; misurata la
ricerca, non le risposte scritte dal modello.

### Dedup delle schede: record linkage deterministico a regole

**Problema.** Wikivoyage copia la stessa scheda in molte pagine: l'aeroporto del FVG compare in 59 pagine, quelli di
Venezia e Verona in 57 e 55, la stazione di Maniago in 10. Senza dedup una domanda come "come arrivare a X" riempie i
primi risultati con copie dello stesso luogo.

**Tecnica.** Due schede sono lo stesso luogo se hanno **lo stesso nome normalizzato** (senza maiuscole, accenti, spazi
doppi) **e** sono **entro 100 m** l'una dall'altra.
1. *Blocking per nome:* si confrontano solo le schede con lo stesso nome, quindi poche decine di confronti invece di
   milioni di coppie.
2. *Distanza dall'ancora:* la prima copia del gruppo fa da ancora e una copia entra solo se dista al massimo 100 m da
   lei, senza catene: A–B a 80 m e B–C a 80 m non uniscono A e C, che distano 160 m.
3. Le schede senza coordinate proprie si fondono solo se sono anche nella **stessa località** ("Poste italiane" a
   Sauris e a Venzone restano due uffici).
4. Si tiene la copia della pagina più vicina al luogo; le altre pagine vanno in `citata_in` (il filtro per località
   le considera, quindi l'aeroporto esce anche cercando in una di quelle pagine); i campi `info` mancanti si prendono
   dalle altre copie.

**Perché questa tecnica.**
- *Chiavi affidabili:* le schede sono dati strutturati con nome e, nel 62% dei casi, coordinate. Due luoghi diversi
  con lo stesso nome a meno di 100 m sono praticamente impossibili.
- *Nessun dato etichettato:* il record linkage probabilistico (Fellegi–Sunter) richiede di stimare i pesi dei campi e
  un classificatore di machine learning migliaia di coppie etichettate; non ne abbiamo.
- *Riproducibilità:* gli `id` dei passaggi devono restare identici tra due ingestion, perché l'agente li cita e il
  revisore li controlla. Un metodo deterministico dà sempre lo stesso risultato.
- *Spiegabilità:* ogni fusione si motiva in una frase ("stesso nome, 0,04 km"), e gli errori si trovano guardando le
  coppie vicino alla soglia.
- *Precisione prima di tutto:* fondere due luoghi diversi fa sparire un posto dall'indice; un doppione rimasto costa
  al più un risultato ripetuto.
- *Scala:* 2.340 schede si deduplicano in meno di un secondo.

**Alternative scartate.**

| Tecnica | Perché no |
|---|---|
| Solo nome uguale | Fonderebbe i 13 "Castello" che sono in posti diversi |
| Testo identico (hash) | Le copie hanno descrizioni a volte diverse: molte sfuggirebbero |
| Somiglianza dei nomi (fuzzy) | Con nomi brevi e generici fonde luoghi diversi ("Chiesa di San Rocco" / "di San Marco") |
| Somiglianza degli embedding | Due chiese diverse dello stesso paese hanno vettori vicini: falsi positivi difficili da spiegare |
| MinHash/LSH | Pensata per milioni di documenti, aggiunge parametri senza benefici a questa scala |
| Clustering spaziale (DBSCAN) | Raggruppa a catena: i gruppi si allargano oltre la soglia |

**Risultato sul corpus.** Schede da 2.340 a 2.110 (50 gruppi fusi); passaggi totali da 3.597 a 3.367; i 13 "Castello"
restano separati.

**Limiti.** Le varianti del nome non vengono fuse (es. "Aeroporto Friuli-Venezia Giulia" e la pagina "Aeroporto di
Trieste-Ronchi dei Legionari"), per cui la copia tenuta dell'aeroporto risulta nella pagina di Laguna di Marano, la
più vicina tra quelle che lo citano; la soglia di 100 m è una scelta; il risultato dipende dall'ordine delle pagine
(l'ancora). La quota di "quasi doppioni" (nomi simili entro 100 m) viene misurata: se è alta si aggiunge una seconda
regola deterministica (somiglianza del nome > 0,9 **e** distanza < 50 m).

### Embedding: bge-m3 in container, su CPU (*da verificare*)

**Scelta.** Modello base bge-m3, eseguito nel container del RAG e non in LM Studio.
**Perché.** È multilingue con buon italiano, regge testi lunghi (fino a 8.192 token, utile per provare passaggi da
1.000) e produce dallo stesso modello vettori densi e sparsi, quindi la ricerca ibrida non richiede un secondo modello.
Eseguirlo nel container rende il modulo indipendente dal resto del sistema.
**Dettagli.** Precisione piena (fp32, la CPU non trae vantaggio da fp16); vettore denso da 1024 normalizzato (coseno);
vettore sparso come pesi per token, il formato che Qdrant accetta direttamente. Reranker bge-reranker-v2-m3 con
punteggi normalizzati tra 0 e 1, così la soglia di "nessun risultato" ha una scala fissa. Si scaricano solo i file
necessari (non la copia ONNX). I vettori dei passaggi si salvano su disco, legati a modello, `id` e hash del testo,
così le prove successive non ricalcolano tutto.
**Alternative da confrontare nella griglia.** multilingual-e5-large, Qwen3-Embedding-0.6B, EmbeddingGemma-300m,
paraphrase-multilingual-MiniLM-L12-v2 (base debole di riferimento).

| Modello | Cosa lo distingue | Perché provarlo |
|---|---|---|
| bge-m3 | Encoder ~568M, 1024 dim, 8.192 token; denso **e** sparso | Base: unico che fa da solo la ricerca ibrida |
| multilingual-e5-large | Encoder ~560M, 1024 dim, 512 token; solo denso, prefissi "query:"/"passage:" | Stessa taglia di bge-m3: misura il valore della parte sparsa |
| Qwen3-Embedding-0.6B | Decoder (da un LLM) ~600M, fino a 1024 dim, 32k token; istruzioni nella query | Verifica se un modello nato da un LLM batte gli encoder |
| EmbeddingGemma-300m | Encoder ~308M, 768 dim, 2.048 token; licenza Gemma | Metà taglia: compromesso velocità/qualità |
| multilingual-MiniLM-L12 | Encoder ~118M, 384 dim, addestrato a 128 token | Base debole: se un modello grande non la batte di molto, la pipeline ha un problema |

**Ordine dei test.** Prima i modelli a passaggi fissi di 250 token: EmbeddingGemma-300m per primo, confrontato
subito con MiniLM, poi gli altri. Scelto il modello, si provano le lunghezze dei passaggi. Se i tempi lo permettono si
prova ogni combinazione modello × lunghezza, perché il modello migliore a 250 token potrebbe non esserlo a 1.000. I
modelli senza parte sparsa si confrontano con una parte sparsa comune (BM25), per non confrontare "ibrido contro
solo denso" (*proposta, da decidere al Task 12*).
**Decisione (2026-12-14, utente): resta bge-m3.** Il confronto con gli altri modelli è sulle caratteristiche della tabella, **non misurato** sulle nostre
domande (mancava il tempo prima della consegna): non si può dire che sia il migliore, ma che è adatto e verificato nel prodotto. È uno sviluppo futuro.
**Risultati misurati (Task 7, primo giro, portatile i7-1355U senza GPU, fp32, 10 thread)** in
`valutazione/risultati/misure_embedding.md`:
- *Token veri:* i "250 token" del chunking sono contati a parole, e un chunk ha in realtà circa **1,7 token bge-m3
  per parola** (mediana 35 token, p95 321, max 1.448). Nessun chunk supera il limite di 8.192 token.
- *Codifica della query* (denso + sparso): mediana 0,29 s, p95 0,56 s, quindi dentro il tetto.
- *Ingestion:* 3.367 chunk in 14,4 min (3,9 chunk/s), picco di RAM 5,9 GB con i due modelli caricati. I vettori sono
  salvati in `data/rag/`, quindi una nuova prova ricodifica solo i chunk cambiati.
- *Anteprima di qualità* (43 domande, domanda grezza, senza filtri, in memoria): solo denso recall@5 0,589, recall@10
  0,655, MRR 0,532; denso + reranking 0,620 / 0,698 / 0,554. Falliscono soprattutto domande in cui conta un nome
  ("Trst cosa vedere", "Vajont", "frico") o in cui la località andrebbe passata come filtro. È un primo riferimento,
  non il risultato della griglia.
- *Test semantico:* per bge-m3 "cosa fare se piove" è più vicino a "Spiaggia all'aperto" (coseno 0,52) che a "Museo
  d'arte al chiuso" (0,37). Il caso è registrato come test a fallimento atteso ed è una ragione in più per il filtro
  `al_coperto`.

**Limiti.** Su CPU l'ingestion richiede circa un quarto d'ora; il reranking con cross-encoder è troppo lento (vedi
"Database e ricerca"). I modelli si scaricano una volta (~4,4 GB) nella cartella `RAG_CARTELLA_MODELLI`.

### Database e ricerca: Qdrant, ricerca ibrida e reranking (*da verificare*)

**Scelta.** Qdrant con filtri sui metadati (località e figlie, `citata_in`, sezione, raggio geografico, mese, al
coperto); ricerca ibrida densa + sparsa; reranking dei primi 20 con un cross-encoder (bge-reranker-v2-m3); soglia sul
punteggio per restituire `nessun_risultato`.
**Perché.** Qdrant ha il filtro per raggio geografico nativo e tiene vettori densi e sparsi nella stessa collezione.
La ricerca densa capisce il significato ("piove" ≈ musei), quella sparsa i nomi propri esatti ("Tempietto
longobardo"); il reranker rilegge le coppie domanda–passaggio e ordina meglio dei soli vettori. La soglia evita di
passare all'agente passaggi irrilevanti, da cui potrebbe inventare.
**Alternative scartate.** Database senza filtro geografico nativo; solo ricerca densa (debole sui nomi propri).
**Da verificare.** Il reranker su CPU supera il tetto di 2 s. Al Task 7 (primo giro di misure) il cross-encoder
impiega una mediana di 42 s e un p95 di 83 s per 20 candidati, mentre migliora la recall@5 dell'anteprima solo da
0,589 a 0,620. Il motivo: ogni coppia domanda–passaggio richiede una passata completa di un modello da 568M parametri,
e niente si può calcolare in anticipo. Con un riscaldamento sulle domande vere la misura scende a una mediana di
35,5 s e a un p95 di 74,5 s. **Metà del tempo è padding:** il reranker elabora i candidati a gruppi e li allunga tutti
al più lungo del gruppo, tanto che la latenza dipende dal candidato più lungo (correlazione 0,87) più che dai token
totali (0,53); una domanda con 1.691 token reali ne elabora 9.968. Anche senza padding, a circa 190 token/s una domanda
tipica richiede circa 10 s. Le alternative (ordinamento per lunghezza, thread, 5/10/20 candidati, lunghezza
256/512/1.024) e la loro qualità sono in misura (`valutazione/diagnosi_reranker.py`). Ordinando i candidati per lunghezza e usando batch piccoli
(stessi punteggi) i tempi al p95 scendono a 3,0 s (5 candidati, 256 token), 10,7 s (20, 256) e 16,3 s (20, 1.024):
nessuna combinazione sta nei 2 s. Inoltre con 5–10 candidati a 256 token il reranking non migliora il solo denso, e
anche il migliore (20 candidati, 1.024 token) guadagna solo 3 punti di recall@5.
**Decisione (2026-12-01).** Di default **niente reranking**: l'ordinamento finale è quello della ricerca ibrida (RRF) e
la soglia di "nessun risultato" si tara sui suoi punteggi. Il cross-encoder resta nel codice, spento, come riferimento
di qualità. Al Task 8 si misura il **reranking late interaction (ColBERT)** di bge-m3: i vettori per token dei passaggi
si calcolano in ingestion, quindi a ogni domanda restano solo prodotti tra vettori già pronti.
**Calcolo veloce.** `BgeReranker` calcola i punteggi a mano: coppie tokenizzate come in FlagReranker, ordinate per
lunghezza, in batch da 4, senza la passata di prova. Misura su 53 domande, 20 candidati a 1.024 token: **mediana
7,6 s e p95 19,5 s** (con FlagReranker 35,5 s e 74,5 s). La differenza massima dei punteggi rispetto a FlagReranker è
3,5·10⁻⁷, a 1.024 e a 256 token, e la qualità dell'anteprima non cambia. Serve alla griglia e a un'eventuale
accensione su hardware migliore; resta comunque sopra i 2 s. L'equivalenza è verificata con transformers v5 (quello
del progetto).
**Alternative scartate.** Cross-encoder ridotto (sopra il tetto e senza guadagno), cross-encoder quantizzato o più
piccolo (lavoro e modelli in più, esito incerto; si riconsidera se ColBERT non basta). La soglia si tara dopo il Task 9 sulle domande senza risposta del set e
poi per ogni configurazione nel Task 13.

### Indice Qdrant: ricerca esatta dietro la stessa interfaccia (Task 8)

**Problema.** Fino al Task 7 l'indice era in memoria (numpy). La consegna chiede un database vettoriale, e i filtri per località,
sezione, mese e raggio devono stare insieme ai vettori.
**Tecnica** (`rag/src/rag_fvg/indice.py`). `IndiceQdrant` prende il posto di `IndiceMemoria` dietro la **stessa interfaccia**
(`somiglianze`, `colbert`), quindi `Motore` non cambia. La collezione `fvg_bge-m3` ha tre vettori nominati:
- `dense`, 1024 dimensioni, coseno;
- `sparse`, i pesi lessicali di bge-m3;
- `colbert`, un multivettore con confronto MaxSim e senza indice HNSW.

Il payload contiene i metadati del chunk, con indici su località, `citata_in`, località madre, sezione, mesi, `al_coperto` e
posizione geografica. L'id del punto è l'UUID5 dell'`id` del chunk. **Ricerca esatta** (`exact=True`): Qdrant restituisce il punteggio
di **tutti** i chunk ammessi dai filtri, mentre `Motore` tiene il resto (correttore, parole esatte, preferenze, elenchi, doppioni).
Ci sono due forme con lo stesso codice: **incorporato** (`QdrantClient(path=...)`, in `data/rag/qdrant/`) per sviluppo e misure, e
**server** (`RAG_QDRANT_URL`) per il docker compose. `apri_indice` ricrea la collezione se i chunk sono cambiati: confronta numero,
id, hash del testo e posizione, quindi una correzione del testo con lo stesso id non lascia vettori vecchi.
**Perché.** Con circa 3.400 chunk la ricerca esatta costa poco e non perde risultati per strada come un indice approssimato.
Restituire tutti i punteggi permette alle preferenze forti (la data esatta, +3,0) di promuovere ancora un passaggio. Inoltre
l'equivalenza con l'indice in memoria si può verificare.
**Alternative scartate.** HNSW (approssimato, inutile a questa scala); spostare in Qdrant anche le preferenze e la soglia (si
perderebbe l'equivalenza e il codice testato).
**Risultato** (`valutazione/risultati/misure_indice.md`). Sui 8 gruppi di domande (542 ricerche) ci sono **0 differenze** rispetto
all'indice in memoria: stessi passaggi, stesso ordine, punteggi entro 1,2·10⁻⁷ (float32 contro float64). Tempo della sola ricerca
(vettori della domanda già calcolati), senza filtri: mediana 0,07 s e p95 0,23 s con Qdrant incorporato, contro 0,003 s e 0,07 s in
memoria; con la codifica della domanda (0,18 s di mediana, una o due per ricerca) si resta sotto 0,6 s al p95. La collezione senza
ColBERT si costruisce in 7,7 s e occupa 40 MB. *Due p95 diversi:* 0,23 s è la misura dell'equivalenza (Task 8.3: k = 5, 149 domande
senza filtri, tempo della ricerca intera); 0,205 s è la riga Qdrant della tabella finale (Task 8.7: k automatico, stesse 149 domande,
altro run). Sono misure diverse con k diversi, non una contraddizione.
**Limiti.** In modo incorporato un solo processo alla volta può aprire la cartella (la prova a mano e le misure si escludono a
vicenda, con un messaggio chiaro). Su Windows `delete_collection` non cancellava la cartella se il file SQLite era aperto: `costruisci`
la chiude prima. Gli indici del payload in modo incorporato non hanno effetto (la ricerca locale è sempre a forza bruta).

### Riordino ColBERT di bge-m3: misurato, resta spento (Task 8.7, decisione dell'utente 2026-12-06)

**Problema.** L'obiettivo del Task 8 è il passaggio giusto **al primo posto** (R@1). Il cross-encoder è troppo lento su CPU. ColBERT
(late interaction) è il riordino "economico" di bge-m3: un vettore per token, calcolato una volta in ingestion. A ogni domanda restano
solo prodotti scalari: MaxSim, cioè per ogni token della domanda il massimo sui token del passaggio, poi la media.
**Tecnica** (`ricerca.py`, `Motore._riordina_colbert`; parametri `colbert_n`, `colbert_peso`, `coda_colbert`, `colbert_elenchi`).
Si riordinano i primi N candidati della somma pesata che superano la soglia. La soglia di `nessun_risultato` resta sui punteggi senza
ColBERT. Le varianti sono due:
- **a**: ordine solo per MaxSim, con una coda sua (`coda_colbert`);
- **b**: somma pesata + w × MaxSim, con la coda normale.

Gli elenchi generici restano intatti, salvo `colbert_elenchi`.
**Costi misurati.**
- *Ingestion:* la codifica ColBERT di 3.351 chunk richiede 29,4 min, con un picco di RAM di 5,15 GiB (denso + sparso: 14,4 min,
  5,9 GB con due modelli). La cache `data/rag/colbert_bge-m3.npz` in float16 pesa 543 MiB (277.353 token, 83 per chunk in media) e
  in RAM occupa circa 1,1 GB in float32. La collezione Qdrant con ColBERT si costruisce in 46 s e occupa **2,5 GiB** su disco,
  contro 40 MB senza.
- *Per domanda:* la query ColBERT richiede una passata in più del modello (mediana 0,18 s, p95 0,27 s). Il MaxSim in memoria costa
  pochi millesimi: il p95 della ricerca è 0,08–0,16 s, contro 0,07 s senza ColBERT.
- *Qdrant incorporato con ColBERT:* circa **1,3 s fissi, p95 2,0–2,2 s, sopra il tetto.** La causa è nel client locale di Qdrant
  (`local_collection.search`): calcola il MaxSim su **tutti** i 3.351 multivettori e applica il filtro per id solo dopo. Rifatto a
  parte: 1,2 s per una query di 8 token su tutti i punti, contro 0,006 s su 20 candidati. Che il **server** Qdrant filtri prima di
  calcolare il MaxSim, e quindi non abbia questo costo, è **atteso** dalla documentazione e dall'architettura (indici di payload e
  filtro applicato nella ricerca): **non è misurato**.

**Risultato** (`valutazione/risultati/misure_indice.md`, sezione Task 8.7). La qualità è misurata con l'indice in memoria, che dà lo
stesso MaxSim di Qdrant. La riga senza ColBERT gira anche su Qdrant incorporato nello stesso run, con qualità identica e tempi
misurati lì. Criteri §13.7 per ColBERT: R@1 ufficiale più alto; R@1 dei refusi che non scende; respinte che non aumentano; a parità,
più veloce e poi più semplice. Le colpite a k = 5 sono solo **informative**: il vincolo sulle colpite vale per la coda più severa.

| configurazione | R@1 ufficiale grezza / filtri | R@1 refusi | §13.7 | colpite k=5 (uff. grezza/filtri · refusi · conv.), informativa | fuori tema |
|---|---|---|---|---|---|
| **senza ColBERT (default)** | **0,581 / 0,628** | 0,871 | — | 36/35 · 205/210 · 28/28 | 23/188 |
| a (solo MaxSim), N 10–50, coda 0,02–0,1 | 0,512 / 0,535 | 0,910 | sì, ma R@1 ufficiale più basso | 30–34/30–34 · 194–205 · 28 | 12–36 |
| b, w = 0,3 | 0,581 / 0,628 | 0,919 | sì | 35/34 · 199 · 28 | 24/179 |
| b, w = 0,5 | 0,581 / 0,628 | 0,924 | sì | 34/34 · 199 · 28 | 22/171 |
| b, w = 1,0 | 0,558 / 0,581 | 0,929 | sì, ma R@1 ufficiale più basso | 33/33 · 200 · 28 | 19/165 |
| b, w = 0,5, coda 0,2 (controllo: la coda di prima) | 0,581 / 0,628 | 0,924 | sì | 35/35 · 204 · 28 | 32/206 |
| b, w = 0,5, coda 0,15 (0,1 sulla scala della somma) | 0,581 / 0,628 | 0,924 | sì | 35/35 · 204 · 28 | 27/192 |

- **N:** con N = 10, 20 e 50 R@1 è identico in tutte le varianti, e nella variante b è identica tutta la riga: ColBERT cambia l'ordine
  solo fra i primi 10. Nella variante a le colpite cambiano di 1–2 fra N = 10, 20 e 50 (refusi 205 / 204 / 203).
- **La variante a peggiora l'ufficiale.** Il solo MaxSim perde le preferenze (sezione, località citata, descrizione) e le parole
  esatte, che contano nelle domande lunghe o con più concetti: q05 "Cividale pioggia", q28 Krampus e mercatini, q33 museo della Grande
  Guerra, q47 posti per bambini.
- **La variante b (w 0,3/0,5) rispetta i criteri ma non alza R@1 ufficiale:** non cambia nessun primo posto ufficiale. Alza i refusi
  (0,871 → 0,919 con w = 0,3, 0,924 con w = 0,5) e la bozza 2 (0,929 → 0,976). Il guadagno viene da b24 "presepi a Natale" e b36 "ciclabile da Salisburgo" (ognuna
  anche nelle 5 versioni con refusi) e da b15/2 "la cascata che si fora solo quando piovve tanto". In cambio (elenco misurato per w = 0,5; con w = 0,3 un'ufficiale grezza in più si salva) fa uscire dai primi 5
  alcune risposte giuste: q34 (telefono del rifugio Zacchi), q46, b32 "birra artigianale di montagna" (anche nelle 5 versioni) e
  b17/3. Con la coda riportata sulla scala della somma (0,15) o con quella di prima (0,2) le uscite scendono a una sola sui refusi e una sull'ufficiale grezza, ma
  con 0,2 i fuori tema tornano a 32.
- Accendere ColBERT anche negli elenchi generici non cambia nulla nella b e peggiora la a.

**Decisione dell'utente (2026-12-06).** ColBERT **resta spento** (`colbert_n = 0`) per ora; più avanti l'utente lo proverà a mano e
deciderà con un altro test manuale. Il motivo, secondo §13.7: nessuna variante alza R@1 sulle 43 ufficiali (la b lo lascia uguale,
la a lo abbassa). A parità vince la configurazione più veloce e più semplice: senza ColBERT, p95 0,07 s contro 0,08–0,13 s più 0,18 s
di codifica della query ColBERT. Codice, cache e misure restano pronti per le prove a mano e per la griglia (Task 12–13).
Se lo si accende, la variante candidata è **b, w = 0,5, N = 10, coda 0,15**. Il MaxSim va calcolato **in memoria** (matrici ColBERT
caricate dalla cache, ~1,1 GB di RAM, p95 della ricerca circa 0,1 s più 0,18 s di codifica) oppure con **Qdrant server** (da
misurare). **Non** con Qdrant incorporato, che supera i 2 s al p95.
**Alternative scartate.** Cross-encoder (troppo lento, vedi sopra); quantizzare i multivettori (il problema non è lo spazio ma il
calcolo su tutti i punti nel modo incorporato).
**Limiti.** Set piccoli: la differenza fra b e il default si gioca su 7 domande distinte (q34, q46, b15, b17, b24, b32, b36). La coda di b non è stata ritarata a fondo
(provati 0,1, 0,15 e 0,2).

### Interpretazione della domanda: regole esplicite prima della ricerca

**Scelta** (2026-12-04, dopo la prova a mano). Prima di cercare, `domanda.py` ricava dal testo, con regole e senza LLM:
- **refusi:** una parola assente sia dal corpus sia da un vocabolario di circa 57.000 parole (contate in tutto il dump, non solo
  nel FVG) si sostituisce con la parola nota più vicina (distanza di Damerau-Levenshtein 1, oppure 2 per parole lunghe o
  comuni). Si cercano sia il testo originale sia quello corretto e vale il punteggio migliore; le domande in altre lingue non
  si toccano;
- **località:** con "a/in" è un filtro ("a manniago" → Maniago), altrimenti solo una preferenza ("telecabina del Monte
  Lussari"); "vicino a X" ed "entro N km da X" diventano raggio. Il nome usato come filtro si toglie dal testo;
- **mesi** (solo per gli eventi), **sezione**, pioggia, "gratis";
- **modi di dire:** "lasciare la macchina", "mettere il camper", "posteggiare" si cercano come "parcheggio", la parola usata dalla
  guida. È una regola scritta a mano per questo solo caso, non un dizionario di sinonimi.

I parametri passati dall'agente vincono sempre.
**Perché.** Il requisito è reggere "csa è da vedr a manniago", e un agente piccolo può dimenticare i filtri. Prima il tool non
leggeva la località dalla domanda; il progetto prevedeva già questa variante di riserva.
**Alternative scartate.** Correzione con un LLM (secondi in più per domanda, risultati non ripetibili); dizionario esterno (una
dipendenza in più, e non conosce i nomi del corpus).
**Verbi e mesi (2026-12-05, terza prova a mano).** Il correttore storpiava verbi assenti dalla guida: "bevo" → "devo", "scio" → "sono",
"manggio" → "maggio" (un mese, quindi un filtro sugli eventi). Ora le forme dei verbi più comuni nei viaggi sono protette (mai corrette, mai
prese per una località) e nel testo da cercare diventano l'infinito ("scio" → "sciare": la guida scrive "sciare", mai "scio"). Fra due
correzioni ugualmente vicine un mese vince solo se non c'è altro: "manggio" diventa "mangio", "agoto" resta "agosto". Il dialetto ("dove
magno?") non si corregge: lo traduce l'agente. *Risultato:* sulle 37 frasi di prova nessun verbo diventa località né mese; misure invariate
su tutti i gruppi; nella scheda 5 "dove scio a Tarvisio" passa da "nessun risultato" alla pista Di Prampero.
**Limiti.** Le liste di parole sono scritte a mano e in italiano. Un refuso in una domanda in un'altra lingua non si corregge.

**Doppia mancante e "comprare" (2026-12-05, scheda 6).** Tre errori trovati dalla scheda 6:
- *"grote da vedere a clauzeto" → nessun risultato.* "Grote" era nel vocabolario delle parole giuste perché compare 3 volte nel dump
  (testo olandese); "grotte" compare 1237 volte. *Tecnica:* `crea_parole.py` toglie dal vocabolario le parole rare (meno di 20 volte) che,
  raddoppiando una lettera, diventano una parola almeno 50 volte più frequente. *Alternativa scartata:* lo stesso criterio con qualunque
  lettera di differenza: avrebbe tolto 3539 parole, molte italiane vere ("scaduta" → "caduta", "isolare" → "solare"). Con la sola doppia
  sono 62 coppie, quasi tutte refusi del dump ("prezo", "sopratutto", "villagio"); 12 parole vere controllate a mano restano ("capello",
  "fata", "tuta", "contato", "steso"…). Tolte 50 parole, nessuna aggiunta (`esplorazione/parole_rare_vicine.py`).
- *"tore" → "tra" (poi "tre").* Una parola comune vicina batteva "torre". Ora, fra le correzioni possibili, la doppia mancante vince su tutto:
  è il refuso più comune in italiano ("tore" → torre, "pizeria" → pizzeria).
- *"cosa si compra a Fagagna?" → nessun risultato.* "Comprare" non portava alla sezione Acquisti: aggiunte le parole del comprare
  (comprare, compro, compra, acquistare, shopping, souvenir) alle domande generiche di sezione, come "dove mangiare". "Dove compro i
  biglietti del bus" resta una domanda su Come arrivare, perché "bus" è più preciso.

*Risultato:* scheda 6 da 13/15 a **15/15** al primo posto; gruppo refusi R@1 0,862 → 0,871, recall@5 0,946 → 0,951 ("feta della zuca" ora
trovata); tutti gli altri gruppi identici. Un primo tentativo per "tore" (a parità, vince la parola più vicina) faceva diventare
"casetlo" "casello" invece di castello: le misure l'hanno mostrato ed è stato tolto.

### Luoghi fuori dalla guida scritti nella domanda

**Problema** (2026-12-04, seconda prova a mano). Con il filtro, `localita="Bibione"` dava già `localita_non_coperta`. Con "cosa vedere a
Bibione" nel testo il nome non era riconosciuto e si mostravano luoghi di altre città.
**Scelta.** Un elenco di 11.397 nomi (`rag/dati/luoghi_esterni.txt.gz`, 56 KB): le pagine geografiche di tutto il dump italiano di
Wikivoyage, i loro redirect e i comuni del FVG senza pagina. Se la domanda chiede qualcosa "a/in" uno di questi luoghi e non nomina una
nostra località, valgono solo i passaggi che lo citano; se non ce ne sono, l'errore è `localita_non_coperta`. Così "feste a Cormons" trova gli
eventi della pagina regionale e "treno da Trieste a Lubiana" funziona come prima.
**Perché.** È ripetibile, non aggiunge tempo e usa dati che abbiamo già. I nomi usati soprattutto in minuscolo ("amaro", "mare") sono esclusi.
**Nomi abbreviati.** "Cividale" vale per Cividale del Friuli, ma una parola comune non è più un'abbreviazione: "vicino al centro" portava al Centro di
Trieste.
**Alternative scartate.** Riconoscere i nomi con un modello (altro modello, tempi più lunghi); affidarsi alle maiuscole (gli utenti
scrivono in minuscolo); alzare la soglia (respinge anche domande buone).
**Risultato.** Da 8/13 a 13/13 domande senza risposta riconosciute, nessuna domanda buona persa in tutti i gruppi.
**Limiti.** Un luogo che non ha una pagina su Wikivoyage italiano e non è un comune del FVG non è riconosciuto. Se la domanda nomina anche
una nostra località, vale quella.
**Niente "nomi simili" (2026-12-05).** Per un luogo dell'elenco il messaggio non propone più nomi simili: per Villaco proponeva Lauco,
Vivaro e Aviano, per Lubiana Latisana. Il luogo esiste davvero, quindi non è un refuso e i suggerimenti sarebbero solo rumore. Per un nome
sconosciuto (probabile refuso) i suggerimenti restano.

**Luoghi oltre confine senza pagina (2026-12-05).** La scheda 5 ha mostrato che "ristoranti a Bovec" dava ristoranti di altri posti:
Bovec (Plezzo in italiano) non ha né pagina né redirect nel dump, quindi non era nell'elenco. *Tecnica:* una lista scritta a mano e
approvata, `rag/dati/luoghi_confine.txt` (24 nomi, italiano e locale: Plezzo/Bovec, Caporetto/Kobarid, Villaco/Villach, Capodistria/Koper…),
che `crea_luoghi.py` aggiunge all'elenco. *Alternativa scartata:* ricavare i nomi dalle sezioni "Nei dintorni" del corpus: oltre a Bovec
avrebbe preso solo posti del FVG senza pagina (Canin, Sistiana, Val Resia, Lago del Predil), che la guida descrive e che diventerebbero
"non coperti". Esclusi i nomi che sono anche parole comuni (Fiume, Abbazia, Trenta). *Risultato:* elenco con 24 nomi in più e nessuno
tolto; scheda 5 da 14/15 e 4/5 a **15/15 e 5/5** (con la riga 2 corretta, vedi handoff §6a-octies); misure della ricerca identiche.

### Ordinamento, elenchi e "nessun risultato"

**Scelta** (`ricerca.py`). Punteggio = coseno denso + 0,3 × pesi lessicali di bge-m3 + 0,2 × quota delle **parole importanti** della
domanda presenti nel passaggio, pesate per rarità, più piccole preferenze (sezione, descrizione, gratis, al coperto).
- **Soglia 0,48** sul punteggio senza preferenze: "escape room" non compare mai nel corpus, quindi resta sotto. È la più alta
  che sul set ufficiale respinge al massimo una domanda con risposta, secondo il criterio permissivo già deciso.
- **Parole assenti dalla guida (2026-12-04):** la soglia sale fino a 0,04 in più, in proporzione al peso delle parole italiane della
  domanda che nessun passaggio contiene. In "museo egizio" a Udine bastava "museo" per superare la soglia di pochissimo (0,482).
  Refusi e domande in altre lingue sono esclusi: che manchino dalla guida non dice nulla. *Alternativa scartata:* alzare la soglia
  per tutti, perché respingerebbe domande buone. Il valore è il più alto, fra quelli provati (0,03–0,05), che sul set ufficiale non
  respinge altre domande con risposta.
- **Soglia con il filtro località (2026-12-11): resta 0,48.** *Problema:* nella batteria "Musei sulle tradizioni friulane" con
  `localita="Tolmezzo"` finisce in "nessun risultato" (Museo carnico a 0,476). *Idea:* con il filtro i candidati sono già della località
  giusta, quindi una soglia più bassa potrebbe bastare. *Misura* (`esplorazione/soglia_con_filtro.py`, solo le domande con filtro
  località dei gruppi di `misure_ricerca.py`; taratura sul gruppo ufficiale come al Task 8): a 0,48 nessuna domanda con risposta
  respinta in nessun gruppo (ufficiale 0/34, bozza 2 0/18, conversazioni 0/25; con refusi 3/65), quindi abbassarla non recupera
  niente di misurabile; costa invece domande senza risposta riconosciute: sul gruppo ufficiale 14/16 a 0,48, 11/16 a 0,47, 10/16 a
  0,46, 7/16 a 0,42; "museo egizio" a Udine passa già da 0,45. Tolmezzo passa da 0,47. *Decisione:* soglia invariata; il caso
  Tolmezzo resta un limite (la domanda senza "friulane" trova il museo, e l'agente può riformulare dopo `nessun_risultato`).
- **Coda 0,10** (era 0,20 fino al Task 8.6, vedi "Coda più severa"): i risultati più lontani dal primo non si mostrano, anche se
  restano meno di k.
- **Domande generiche** ("cosa vedere a Venzone"): il significato non distingue un luogo dall'altro, quindi si elenca la sezione
  ordinando per descrizione e per quante volte il luogo è nominato nella città e nelle pagine d'area, al massimo due chiese,
  due palazzi e così via.
- **Doppioni:** lo stesso evento nella pagina locale e in quella regionale, o un testo copiato, si mostra una volta.

**Perché non DBSF, come deciso il 2026-12-01.** DBSF e RRF normalizzano i punteggi dentro la singola ricerca e non danno un valore
assoluto per la soglia; la somma pesata ordina e decide con lo stesso numero. DBSF non è stata misurata: il confronto resta da
fare al Task 8 con Qdrant. I pesi stanno su un plateau: fra 0,1 e 0,3 la recall@5 cambia di circa un centesimo.
**Approvazione (2026-12-05).** L'utente ha confermato le cinque scelte nate dalla correzione della prima prova a mano: somma pesata al
posto di DBSF (che resta da misurare al Task 8), località ricavata dal testo quando manca il filtro, indice in memoria finché arriva
Qdrant, campo `fonte` nel risultato, "Strada delle malghe in Val Visdende" fra le pagine escluse. Le prove a mano veloci (schede 5 e 6,
40 domande scritte senza guardare i risultati) danno 30/30 al primo posto e 10/10 senza risposta riconosciute.
**Risultato.** `valutazione/risultati/misure_ricerca.md` (tabella in "Valutazione").
**Limiti.** Dal Task 8 l'indice è Qdrant, con gli stessi numeri dell'indice in memoria (vedi "Indice Qdrant"). Pesi e soglia sono tarati sul set ufficiale, che
quindi non è una verifica indipendente; alcune regole sono nate guardando gli errori della prova a mano.

### Quanti risultati (top-k) e memoria della conversazione

**Scelta (2026-12-06, sostituisce quella del 2026-12-05; implementazione al Task 8, spec §13).** L'obiettivo è il passaggio giusto
**al primo posto**: la misura principale diventa **R@1** (quota di domande con un passaggio atteso al primo posto; oggi 0,581 sul set
ufficiale, 0,871 sulle domande con refusi). Il numero di risultati lo decide il RAG leggendo la domanda: **1** se chiede una cosa
precisa e già nominata (un orario, un prezzo, come arrivare, un luogo per nome), **3** se chiede di scegliere in una categoria (dove
mangiare, cosa vedere, "qualche…", plurali), **3 nei casi dubbi**. Se l'agente passa `k`, vince il suo (più avanti potrà deciderlo lui).
La coda diventa più severa: meglio 2 risultati giusti che 3 con uno fuori tema.
**Perché non sempre k = 1.** Molte domande chiedono più posti ("dimmi qualche ristorante"); per quelle uno solo toglierebbe la scelta.
**Perché non k = 5.** Più passaggi allungano il contesto dell'LLM e aumentano il rischio che si confonda con quelli fuori tema (in
"vorrei mangiare a cividal" i posti 3–5 erano Come arrivare e Cenni storici).
**Come si migliora il primo posto.** Riordino ColBERT di bge-m3 e coda più severa (Task 8), poi modello e lunghezza dei chunk (griglia,
Task 12–13); non con ritocchi a mano sui singoli casi, che farebbero perdere al set il valore di verifica. Criteri di scelta delle
varianti (approvati dall'utente): R@1 più alto sulle 43 domande ufficiali, R@1 sui refusi non in calo, respinte mai in aumento, al
massimo una domanda colpita in meno su 43.
**Regola del k automatico (Task 8.4, `domanda.py`, campo `Analisi.quanti`).** Lavora per categorie di segnali, non per domande
singole, in quest'ordine:
1. subito 3 se la domanda è straniera, generica (una sezione intera), parla di pioggia o tocca più sezioni;
2. 3 se c'è un segnale di **categoria**: parole di scelta o plurali ("qualche", "alcuni", "consigli", "migliori"), parole generiche di
   una sezione ("ristorante", "mangiare", "sagra"), parole specifiche di una sezione che non è "Come arrivare" ("campeggio", "osteria");
3. 1 se c'è un segnale di **cosa precisa**: "Come arrivare" (treno, arrivo), un attributo (orari, prezzo, telefono, indirizzo, quando,
   quanto) o una domanda su un fatto solo ("perché", "cos'è", "in che anno", "dove è nato");
4. altrimenti 3, perché nel dubbio vale 3.

La categoria vince sempre sul dato preciso.
**Risultato.** Su 146 domande etichettate a mano l'accuratezza è **132/146 (90,4%)**: ufficiale 87%, bozza 2 88%, schede 5 e 6 93% e
87%, conversazioni 100%. Tutti i 14 errori sono nel verso sicuro (1 atteso, 3 dato: più contesto all'LLM, mai meno). Con il k
automatico le schede 5 e 6 danno 15/15 e 15/15 (passaggio atteso fra i mostrati), e i risultati medi scendono a 1,4–2,3 per domanda.
**Etichette approvate (2026-12-06).** L'utente ha approvato le etichette `quanti` del Task 8.1 così come sono (dubbi registrati in
`valutazione/etichette_quanti.md`). Suo requisito: quando arrivano 3 risultati, la risposta all'utente li unisce **in un solo
messaggio** (vedi il formato di `cerca_luoghi`).
**Limiti.**
Il caso principale di errore sono i **nomi nudi** di una cosa ("Vajont", "frico", "Sentiero Rilke"): l'analisi non sa se una frase è
il nome di una scheda, quindi resta 3. Distinguerli da "museo dei coltelli" (etichettato 3) richiederebbe i nomi delle schede del
corpus dentro `analizza_domanda`. Gli altri errori: "telefono del rifugio Zacchi" ("rifugio" è una categoria), "sagra dei cjalcions,
quando?" (la sagra è una categoria) e le domande straniere (3 per scelta).
**Memoria della conversazione.** `cerca_luoghi` non ricorda le domande precedenti: è chiamato via MCP da più utenti e la cronologia
ce l'ha l'agente, che riscrive la domanda ("e per mangiare pesce?" → "ristorante di pesce ad Aquileia") o passa `localita`. Nella
terza prova le frasi riscritte hanno funzionato tutte; quelle senza luogo no. Per spingere il modello locale a farlo, la
descrizione MCP del tool (Task 11) dirà di passare sempre la località di cui si sta parlando e di riscrivere la domanda in forma autonoma.

### Coda più severa: 0,10 invece di 0,20 (Task 8.6)

**Problema.** In "vorrei mangiare a cividal" i posti 3–5 erano Come arrivare e Da sapere (0,80), dietro i due ristoranti (0,95 e
0,87). Con la coda 0,2 il limite era 0,75 e non li tagliava.
**Diagnosi** (`valutazione/risultati/diagnosi_coda.md`, `esplorazione/diagnosi_coda.py`). Le cause sono due.
1. "cividal" non è riconosciuta come località (`corpus.risolvi` accetta i prefissi solo a parola intera), quindi non c'è filtro né
   elenco della sezione.
2. Il nome della località resta nel testo da cercare e gonfia allo stesso modo tutti i passaggi di Cividale (0,74–0,79). La sezione
   giusta ha solo +0,08 di preferenza, molto meno della coda.

Lo stesso schema della causa 2 compare in 22 delle 97 domande con `quanti: 3`: 32 fuori tema su 215 risultati mostrati.
**Varianti provate** (tutte regole generali, criteri §13.7, k = 5 per colpite e respinte, k automatico per i fuori tema):

| variante | colpite ufficiali | refusi | fuori tema | criteri |
|---|---|---|---|---|
| coda 0,20 (prima) | 36/43 · 35/43 | 205/210 | 32/215 | — |
| `coda_sezione` (un'altra sezione resta solo se più simile della migliore della sezione chiesta) | −1 · −1 (q34) | ±0 | 30 (−6%) | sì, calo non netto |
| coda 0,15 | ±0 | ±0 | 29 (−9%) | sì, calo non netto |
| **coda 0,10** | **±0** | **±0** | **23 (−28%)**; refusi 48 → 33 (−31%) | **sì** |
| coda 0,10 + `coda_sezione` | −1 · −1 | ±0 | 23 | `coda_sezione` non aggiunge nulla |
| coda 0,05 | −1 · −1 | −5 | 17 (−47%) | **no** |

**Scelta.** `Parametri.coda = 0,1` di default. È un solo parametro: si torna indietro con `coda=0.2`. `coda_sezione` resta nel codice,
**spenta**: rende poco e perde q34 ("rifugio" indica Dove alloggiare, ma il Rifugio Zacchi sta in Dove mangiare). Ora "vorrei mangiare
a cividal" mostra solo Al Campanile e Taverna Longobarda. **Decisione dell'utente (2026-12-06):** la coda resta 0,1; dopo le prove a
mano deciderà se alzarla, abbassarla o tenerla.
**Risultato.** R@1 non cambia in nessun gruppo (la coda toglie solo dal fondo), e non cambiano nemmeno le colpite a k = 5 o le respinte.
I risultati medi a k = 5 scendono (ufficiale con la domanda grezza da 4,3 a 3,3; bozza 2 da 2,6 a 1,8). La recall@5 scende un poco
(ufficiale grezza da 0,702 a 0,682) perché nelle domande con più passaggi attesi il secondo può uscire, pur restando colpita la
domanda (`misure_ricerca.md`).
**Limiti.** 0,1 è tarata sugli stessi set su cui si misura, ed è l'ultimo punto senza perdite: il margine è stretto, perché 0,05 perde
già 7 domande (q34, b32 nella bozza 2 e b32 nelle 5 versioni con refusi). La coda taglia anche passaggi giusti: in "campeggio a Grado" esce il secondo
campeggio (0,581), mentre resta "Come arrivare", che ha una somiglianza più alta. "Fuori tema" guarda solo la sezione, quindi è un tetto
e non un conteggio di errori (alcuni "fuori" sono utili). La causa 1 (località con refuso troncato) è trattata a parte: vedi la voce
seguente (Task 8.8).

### Refuso nella prima parola di un nome: "a cividal" → Cividale del Friuli (Task 8.8)

**Problema.** "vorrei mangiare a cividal" non aveva filtro di località: `corpus.risolvi` confronta la parola con il nome intero
("cividale del friuli", somiglianza 0,54) e accetta i prefissi solo esatti ("cividale"). Il correttore dei refusi invece la correggeva
in "cividale" nel testo da cercare. Senza località la domanda non era `generica` e non c'era l'elenco della sezione. Con la coda 0,1
(Task 8.6) i mostrati erano già i soli due ristoranti, ma solo perché gli altri passaggi di Cividale stavano sotto il limite della coda.
**Regola** (`domanda._prima_parola_con_refuso`, chiamata da `_localita_nel_testo`). Una parola singola dopo una preposizione di `_PREP`
("a", "in", ma anche "di", "da", "per", "su", "del", "nel"…; con la regola dei nomi di una parola del Task 9 accesa, oggi spenta nel
testo, solo dopo una preposizione di luogo: a, ad, in, nel, nella, verso, presso, al, alla), di almeno 4 lettere, non comune e assente dal corpus,
che `risolvi` non riconosce, è una località se:
1. non è un luogo fuori dal corpus, nemmeno scritta male (`luoghi_esterni`, anche dopo `_nome_esterno`): "Merano" resta un luogo esterno
   e non diventa Marano Lagunare, "Ronchis" non diventa Ronchi dei Legionari, "Montreal" non diventa Montereale Valcellina;
2. il correttore la corregge in una parola che non è comune né italiana ("cividal" → "cividale"; "in centr" → "centro" è italiana, quindi
   non diventa Centro di Trieste);
3. nessun'altra prima parola di un nome di più parole (aree comprese, `Corpus.prime_parole`) e nessun luogo esterno è altrettanto
   vicino: "maiano" dista una lettera da "marano" ma anche da "majano" (comune friulano senza pagina), quindi non diventa Marano Lagunare.
   I luoghi esterni (11 421) sono indicizzati per forme con una lettera in meno: il controllo costa 0,03 ms a parola invece di ~110 ms;
4. quella parola inizia il nome di una sola località che non sia un'area (`Corpus.prefissati`, come per "Cividale"). Se la parola
   corretta è già essa stessa un nome ("sappada", anche prima parola di "Sappada Vecchia"), vale quel nome.

**Perché così.** Riusa il correttore (la distanza di Damerau-Levenshtein di `distanza_lettere`), quindi la località e il testo cercato
dicono la stessa cosa. La regola sta in `domanda.py` e non in `corpus.risolvi`: `risolvi` serve anche all'ingestion (`arricchimento`,
cioè i metadati dei chunk) e al filtro `localita` passato dall'agente. Cambiarlo avrebbe cambiato chunk e cache. Inoltre il controllo
"parola comune o italiana" e l'elenco dei luoghi esterni vivono in `domanda.py`.
**Alternative scartate.** Abbassare il limite di somiglianza di `risolvi` farebbe diventare località molte più parole, anche
nell'ingestion. Confrontare la parola con le prime parole senza passare dal correttore riconoscerebbe una località anche quando la parola
è più vicina a una parola comune.
**Risultato misurato.** `misure_ricerca.py` dà gli stessi numeri prima e dopo in tutti i gruppi (R@1, colpite, respinte, negative):
le domande dei set scrivono le località intere, e nei refusi generati la località è un filtro ("@"). Non cambiano nemmeno le schede 5
e 6 (15/15 e 5/5) né i fuori tema (23 su 97 domande).
Il gruppo nuovo **"luogo nel testo con refusi"** (le 61 domande di "luogo nel testo" con refusi casuali anche sul nome, 5 versioni,
305 prove) dà, con la regola e senza: R@1 0,905 e 0,905, colpite 298/305 e 298/305, respinte 5 e 5. **Nessun guadagno misurato**: i
refusi generati colpiscono una lettera interna, e le località a una parola le riconosceva già `risolvi`, per somiglianza col nome intero.
Il caso della regola (prima parola di un nome lungo, scritta male) qui non capita.
Con `esplorazione/localita_prima_parola.py`, sugli 856 testi distinti dei set (domande e turni, compresi "luogo nel testo", i refusi e il
gruppo nuovo) la regola non riconosce **nessuna** parola, quindi nessuna località falsa. Su altri 4956 testi distinti con refusi casuali
di tutte le domande riconosce 22 parole, tutte giuste, e cambiano 29 analisi:
- Cividale del Friuli: "Civdiale", "Cividle"…;
- Gemona del Friuli: "Gemoa", "Gmona"…;
- Cervignano del Friuli: "Cerviganno", "Crevignano"…;
- Lignano Sabbiadoro: "Ligannno Sabbiaddoro";
- Sappada: "Spapadda".

Le 35 analisi del giro precedente danno ancora tutte la località giusta. Il caso: i mostrati sono gli stessi di prima con la coda 0,1
(Al Campanile e Taverna Longobarda), ma ora tramite filtro di località, `generica` ed elenco di Dove mangiare. Questo regge anche se la
coda cambia.
**Limiti.**
- Vale solo per la prima parola e dopo una preposizione ("cividal cosa vedere" no).
- Non vale se il correttore sceglie un'altra parola ("civida" → "civica", "cervig" → "cervi"; "gemon" invece → Gemona del Friuli) o se la
  prima parola è italiana: "a sela" non diventa Sella Nevea, "a vila" non diventa Villa Santina, "a borgoo" non diventa Borgo Grotta Gigante.
- Non vale quando un'altra prima parola è altrettanto vicina (nei test, "garlino" tra "carlino" e "marlino") o la prima parola inizia più
  nomi ("lignan" nei test).
- Non vale se la prima parola è anche un luogo esterno: "arat" → "arta" (Arta in Grecia) non diventa Arta Terme.
- Al contrario, un refuso di una parola italiana può diventare località, se il correttore lo porta su una prima parola: per esempio
  "vitt" → Vito d'Asio, "roppo" → Toppo, "ecrto" → Erto e Casso (verificati sul corpus vero). Le prime parole corte sono le più esposte.
- "ristoranti a maiano" non ha più il filtro Marano Lagunare, ma il correttore scrive ancora "marano" nel testo da cercare, quindi i primi
  risultati restano ristoranti di Marano. Il correttore non conosce i luoghi esterni: è un limite a parte, non di questa regola.
- ~~Il filtro `localita` passato dall'agente usa ancora solo `risolvi`~~ **Superato nel Task 9** (spec §14 e §14.10): il filtro usa
  `domanda.localita_scritta_male`, anche per i nomi di una parola; "localita=cividal" cerca a Cividale del Friuli e la risposta porta
  `localita_intesa`. Nel testo della domanda vale, per decisione dell'utente, la correzione di prima del Task 9 (`corpus.risolvi` +
  questa regola); "gado" è stato tolto dal vocabolario, quindi "a gado" → Grado nel testo e nel filtro (scelta "Località scritte male").

### Omonimi all'estero: "in Grecia ad Arta" non è Arta Terme (Task 8.8)

**Problema.** "vorrei andare in Grecia ad Arta" dava il filtro Arta Terme. "Arta" è la forma breve di Arta Terme, ma è anche una città
greca, che è fra i luoghi esterni.
**Diagnosi dei dati.** `rag/dati/luoghi_esterni.txt.gz` (`esplorazione/crea_luoghi.py`) contiene le pagine geografiche di tutto il dump,
i loro redirect, i comuni FVG senza pagina e `luoghi_confine.txt`. È un elenco piatto, senza il tipo. Il tipo però è nel dump: il template
della pagina (`QuickbarCountry` per gli Stati, `QuickbarRegion` per le regioni). Basta quindi far scrivere a `crea_luoghi.py` anche
`rag/dati/aree_esterne.txt.gz`: 3922 Stati e regioni fra i luoghi esterni (Grecia, Austria, Slovenia, Veneto, Carinzia…). È un dato
ricavato dal dump, non un elenco scritto a mano. `luoghi_esterni.txt.gz` resta identico byte per byte.
**Regola** (`domanda._omonimo_estero`, terzo giro: opzione (a) scelta dall'utente). Vince il luogo esterno se valgono tutte queste
condizioni:
1. la domanda ha una sola località;
2. il suo nome scritto è anche un luogo esterno ("arta");
3. uno Stato o una regione esterni gli stanno **accanto**, nello stesso complemento di luogo.

"Accanto" è definito sul testo che separa i due nomi (preposizione di luogo = a, ad, in, nel, nella; espressioni `_ACCANTO_*` e `_CHIUDE`
in `domanda.py`):
- **Stato prima del nome:** fra i due solo spazi e una preposizione di luogo, nessuna punteggiatura. Lo Stato deve avere anche lui una
  preposizione di luogo davanti. Ammesso solo "in Grecia ad Arta".
- **Stato dopo il nome:**
  - spazio e preposizione: "ad Arta in Grecia";
  - virgola, con o senza preposizione: "ad Arta, in Grecia", "ad Arta, Grecia";
  - parentesi con il solo Stato: "ad Arta (Grecia)".
- **Con la virgola e con la parentesi lo Stato deve chiudere la frase o la parentesi:** dopo di lui solo fine del testo, punteggiatura o
  ")".
- `; : -` non legano mai: uniscono due frasi.

Allora `esterna = "arta"`, nessun filtro, e la ricerca mostra solo i passaggi che nominano Arta (nessuno sopra la soglia), quindi
`localita_non_coperta`.
**Negativi verificati** (test, e sul corpus vero):
- "cosa vedere a Arta" e "terme ad Arta" danno Arta Terme;
- "da Villach a Tarvisio" e "in Grecia a Tarvisio" danno Tarvisio: il nome è solo nostro;
- "ciclabile dall'Austria a Grado" dà Grado, e "vengo dall'Austria ad Arta" dà Arta Terme: "dall'" indica la partenza, non dove sta il
  luogo;
- "Tarvisio vicino all'Austria" dà Tarvisio citata, come prima;
- con lo Stato nominato lontano dal nome resta la località FVG: "atterro a Ronchi e poi vado in Slovenia", "vivo in Veneto, come arrivo
  a Ronchi", "a Moggio si va anche in Austria?", "siamo in Carinzia, vorremmo andare a Moggio", "abito in Austria: cosa vedere a San
  Vito", "dormo ad Arta e poi vado in Austria", "terme ad Arta o in Slovenia?", "vivo in Austria, vorrei andare ad Arta";
- con la punteggiatura che unisce due frasi resta la località FVG: "siamo in Carinzia, a Moggio cosa vedere?", "sono in Slovenia, a
  Ronchi c'è un parcheggio?", "in Austria, a Ronchi no", "ristoranti a Ronchi, in Slovenia costano meno?", "a Moggio, in Austria ci vado
  dopo", "a Moggio (in Austria si va dopo)", "ad Arta: in Austria no", "dormo ad Arta; in Austria ci vado in giornata", "ad Arta - in
  Austria si arriva in un'ora?", "cosa vedere ad Arta, in Austria o in Slovenia".

Sulle 856 domande dei set la regola non scatta mai.
**Alternative scartate.**
- Un elenco di Stati scritto a mano: sarebbe una regola per un caso.
- Far vincere qualunque luogo esterno nominato nella domanda: "dormo a Bibione e vado ad Arta" perderebbe Arta Terme.
- Uno Stato in un punto qualsiasi della frase (secondo giro): faceva perdere la località FVG nelle otto domande qui sopra.
- Qualunque punteggiatura fra nome e Stato (terzo giro): faceva perdere la località nelle dieci domande "due frasi" qui sopra.
**Limiti.**
- I nomi ambigui sono pochi: 23 luoghi esterni coincidono con una forma breve o vicina di una nostra località (Arta, Moggio, Ronchi, San
  Vito…).
- Il controllo si basa sulla forma breve: "Arta Terme" scritto intero non è mai ambiguo.
- Una domanda con due nostre località non passa dalla regola.
- "a San Vito in Veneto" dà il luogo esterno anche con l'opzione (b), perché nel Veneto ci sono davvero dei San Vito (Altivole,
  Brendola, Vigonza, Arsiè): l'utente potrebbe intendere San Vito al Tagliamento, che sta al confine col Veneto, ma il dato non basta a
  deciderlo. Lo stesso vale per "a Ronchi in Veneto" (Ronchi di Piombino Dese).
- "in Grecia, ad Arta" (Stato prima, con la virgola) non viene più riconosciuto e dà Arta Terme. È un caso raro e innocuo.
- Lo Stato dopo il nome deve chiudere la frase in tutte le forme (anche "spazio e preposizione"): "a Moggio in Austria ci vado dopo" e
  "parcheggio a Ronchi in Slovenia costa meno?" danno la località FVG. Il prezzo è un falso negativo raro e innocuo: "vorrei andare ad
  Arta in Grecia quest'estate" dà Arta Terme ("in Grecia ad Arta" resta riconosciuto). "a Ronchi in Slovenia!" (lo Stato chiude la
  frase, ma Ronchi non è in Slovenia) e la forma con due virgole ("a Ronchi, in Slovenia, costano meno?") sono risolti dall'opzione (b),
  qui sotto; "ad Arta (in Grecia)" non scatta (falso negativo innocuo).
- `aree_esterne` contiene anche parole italiane che sono titoli di pagine di regione (brava, corvo, creta, cuba, chin, acre, flores). Il
  rischio è basso, perché per sbagliare servono insieme un omonimo e l'adiacenza.
- Il correttore cambia "grecia" in "greca" nel testo da cercare (limite del correttore, senza effetto qui).

**Opzione (b): lo Stato deve contenere davvero l'omonimo** (2026-12-07, dopo il commit 98ea611 e prima del Task 9; scelta
dell'utente come controllo in più sopra l'adiacenza).
- **Problema.** L'adiacenza non sa se lo Stato contiene davvero il luogo: "in Veneto ad Arta" (si parte dal Veneto per Arta Terme)
  dava Arta greca, "in Austria ad Arta" e "a Ronchi in Slovenia!" davano il luogo esterno, ma in Austria non c'è nessuna Arta e in
  Slovenia nessuna Ronchi.
- **Diagnosi dei dati.** Il dump di it.wikivoyage non ha i template IsPartOf né breadcrumb (zero pagine). La gerarchia però c'è nel
  riquadro di ogni pagina: "Arta (Grecia)" ha `Stato = [[Grecia]]`, `Regione = [[Epiro]]`, `Territorio = [[Arta (unità periferica)]]`, e
  la pagina dell'Epiro porta a sua volta alla Grecia. Le pagine di disambiguazione aggiungono gli omonimi senza pagina propria ("Moggio,
  città dell'[[Etiopia]]"; "Arta, nome greco di [[Narta]] … nel comune di [[Valona]]" → Albania).
- **Dato.** `crea_luoghi.py` scrive `rag/dati/contenitori_esterni.txt.gz` (141 KB): per 10.909 luoghi esterni, gli Stati e le regioni
  esterni (`aree_esterne`) che contengono un luogo con quel nome. I campi Stato, Stato federato, Regione e Territorio vengono risaliti fino
  in cima, seguendo i redirect. Un luogo vale anche per il nome breve con cui comincia: "San Vito di Cadore" e "San Vito Lo Capo" si
  chiamano anche "San Vito", "Ronchi Valsugana" anche "Ronchi" (aggiunto dopo la revisione: senza, "a San Vito in Cadore" dava San Vito
  al Tagliamento). Un redirect vale quanto la pagina a cui porta ("Aquila" → L'Aquila, Abruzzo). Esempi: arta → Grecia, Epiro, Albania,
  Baleari, Spagna; ronchi → Veneto, Toscana, Piemonte, Lombardia, Trentino-Alto Adige; moggio → Lombardia, Etiopia; san vito → Cadore,
  Sicilia, Calabria, Sardegna, Veneto e altre. `luoghi_esterni.txt.gz` e `aree_esterne.txt.gz` restano identici byte per byte.
- **Regola.** In `_omonimo_estero` lo Stato o la regione accanto al nome conta solo se compare fra i contenitori di quel nome. Il resto
  (adiacenza, punteggiatura) non cambia.
- **Verificato** (test e corpus vero): danno il luogo esterno "in Grecia ad Arta", "ad Arta in Albania", "in Epiro ad Arta", "ad Arta
  (Spagna)", "a Moggio in Etiopia", "in Lombardia a Moggio", "a Ronchi in Toscana", "in Sardegna a San Vito", "a San Vito in Cadore",
  "in Sicilia a San Vito"; restano FVG "in Veneto ad
  Arta", "in Austria ad Arta cosa vedere" (prima dava il luogo esterno), "a Ronchi in Slovenia!", "a Moggio (Austria)", "in Carinzia a
  Moggio", "in Slovenia a San Vito". Tutti i negativi dei giri precedenti restano FVG.
- **Alternative scartate.** IsPartOf o breadcrumb: assenti nel dump italiano. Un elenco scritto a mano di omonimi e Stati: sarebbe una
  regola per un caso. Le coordinate (lo Stato contiene il punto?): servirebbero i confini di tutti gli Stati, mentre il riquadro dice
  già dove sta il luogo.
- **Lo Stato scartato si toglie dal testo** (prova a mano dell'utente, 2026-12-07). "in Austria ad Arta cosa vedere" trovava Arta Terme,
  ma cercava "in austria cosa vedere" dentro Arta Terme e non trovava nulla sopra la soglia. Lo Stato accanto al nome fa parte del
  complemento di luogo anche quando non contiene il luogo: ora si toglie dal testo da cercare insieme al nome (`_stati_accanto`), come
  già si faceva per la località. Uno Stato lontano dal nome ("vivo in Austria, vorrei andare ad Arta") resta nel testo.
- **Maggio non è Moggio** (richiesta dell'utente, 2026-12-07). Verificato che il mese e la località non si confondono: "eventi a
  maggio" e "sagre a magio" danno il mese, "eventi a moggio" dà Moggio Udinese, "a Moggio a maggio" dà tutti e due. Fissato con dei
  test. Restano due limiti senza danno: "a mogio" corregge il testo in "moggio" ma non dà la località (Moggio è anche in Lombardia, e
  la regola dei refusi non scatta vicino a un luogo esterno); "a moggo" diventa "molto" nel testo.
- **Correzioni dopo i test manuali della (b)** (2026-12-07, prima del commit). Provando la batteria a mano sul corpus vero sono uscite
  quattro frasi sbagliate e due varianti; corrette con regole generali, ognuna con il suo test:
  - *La frase continua dopo lo Stato* ("ad Arta in Grecia cosa vedere", "a Ronchi in Piemonte cosa vedere" davano Arta Terme e
    Ronchi dei Legionari). Lo Stato dopo il nome doveva chiudere la frase (`_CHIUDE`), per non leggere "parcheggio a Ronchi in Slovenia
    costa meno?" come una Ronchi slovena. Con la (b) quel caso lo esclude già il dump (nessuna Ronchi in Slovenia): ora uno Stato **che
    contiene davvero l'omonimo**, legato da "in/nel/nella", vale anche se la frase continua. Per gli Stati che non lo contengono il
    vincolo resta, e restano nel testo ("a Moggio in Austria ci vado dopo").
  - *Nome senza preposizione* ("Moggio, Lombardia: dove mangiare", "Moggio in Etiopia", "Arta (Grecia) cosa vedere"). Un nome abbreviato
    senza preposizione non è una località trovata (scelta del Task 8, contro i falsi positivi), quindi la regola degli omonimi non
    partiva e la ricerca semantica pescava Moggio Udinese. Ora, se nella frase non c'è nessuna località nostra, si cerca un nome che sia
    insieme abbreviazione di una nostra località e luogo esterno con accanto uno Stato che lo contiene (`_omonimo_senza_preposizione`).
  - *"nelle/nei/negli"* ("Arta nelle Baleari") non erano preposizioni di luogo: aggiunte.
  - *Lo Stato che contiene l'omonimo si toglie dal testo*: con "nelle baleari" rimasto la domanda non era più generica e passava
    "Udine › Nei dintorni", che nomina Arta. Si tolgono anche le parentesi rimaste vuote ("arta ( ) cosa vedere").
  - *Nessun passaggio per un omonimo estero* (`ricerca.py`). Per un luogo esterno non generico valgono i passaggi che lo nominano; ma
    per un omonimo ("musei a Ronchi in Veneto", "musei ad Arta in Grecia", "chiese a San Vito in Sicilia") quei passaggi parlano dei
    nostri: uscivano Ronchi dei Legionari, Carnia (che nomina Arta Terme) e la Chiesa di San Vito di Resia. Ora se il nome esterno è
    anche una nostra località la risposta è "località non coperta".
  - *Revisione.* (1) "Nostra località" deve voler dire nome esatto o inizio di un solo nome ("moggio" → Moggio Udinese), non la
    somiglianza per lettere di `risolvi`: con quella "Carinzia" valeva Carnia, "Latina" Latisana, "Legnano" Lignano, e "sciare in
    Carinzia, Austria" rispondeva "non coperta" (regressione: 12 passaggi parlano della Carinzia vera). Ora c'è `_nome_nostro`, e
    l'analisi passa alla ricerca un campo `omonimo` invece di far ricontrollare il nome. (2) Dopo "da" il nome è una partenza:
    "treno da Moggio in Lombardia" resta Moggio Udinese. (3) Aggiunto "nell'" ("ad Arta nell'Epiro") e le nuove preposizioni anche
    fra quelle che si tolgono dal testo. (4) Seconda revisione: il nome esatto serve solo al campo `omonimo` (nessun passaggio); un
    nome trovato per somiglianza con accanto uno Stato che contiene un luogo con quel nome resta un luogo esterno come prima ("cosa
    vedere a Legnano in Lombardia" → "Legnano non è nel corpus", non Lignano). Aggiunto anche "nelle vicinanze di". Limite già presente
    prima, non toccato allora: "cosa vedere a Legnano" senza Stato dava Lignano Sabbiadoro (corretto il 2026-12-12, voce sotto).

  Verificato sul corpus vero con 33 frasi (le 17 della batteria, le 8 della parte D, varianti e controlli come "terme ad Arta",
  "Moggio cosa vedere", "feste a Cormons", "cosa vedere a Bibione"): tutte come atteso. Limite noto, non della (b): se il nome
  senza preposizione sta accanto a uno Stato che **non** lo contiene ("Moggio, Austria: dove mangiare", "Arta nei Paesi Bassi") è lo
  Stato a essere preso per il luogo chiesto e la risposta è "'Austria' non è nel corpus": non inventa, ma non risponde su Moggio
  Udinese. Lo stesso per "in Grecia, Arta" (con la virgola lo Stato prima del nome non vale).
- **Misure:** (anche dopo le correzioni dei test manuali e delle due revisioni, 442 test veloci) `misure_ricerca.py` identico al commit in tutti i gruppi (ufficiale, bozza 2, refusi, conversazioni, respinte, luogo nel
  testo con e senza refusi); schede 5 e 6 invariate (15/15, 5/5). Sulle domande dei set la regola non scattava già prima.
- **Limiti.** Se un omonimo ha il riquadro vuoto e non sta in una disambigua, la regola non scatta più e resta la località FVG (il
  rischio è un falso negativo, non una località persa). Così, rispetto alla sola adiacenza, si perdono:
  - le aree che il dump non mette sopra il paese: "in Trentino a Ronchi" (il riquadro di Ronchi Valsugana dice Trentino-Alto Adige) e
    "in Emilia a Solignano" (Emilia-Romagna) danno la località FVG;
  - le righe di disambigua senza link, dove lo Stato è solo nella bandiera del titolo di sezione (`=={{DJI}}==`): "in Gibuti ad Arta"
    e "ad Arta in Azerbaigian" danno Arta Terme;
  - le forme corrette dei refusi: "in Argentina a Cordova" dava Cordovado (nessuna Cordova argentina nel dump); dal 2026-12-12 Cordova resta un luogo esterno.
  Nelle disambigue si prendono tutti i link della riga dopo il nome, anche quelli che non sono contenitori ("al confine tra…", "da non
  confondere con…"): raro, e nei nomi ambigui con il corpus non ne è stato trovato nessuno. "a San Vito in Veneto" e "a Ronchi in Veneto" danno il luogo esterno, perché quei
  luoghi esistono davvero nel Veneto. Il dato vale quanto il dump: un riquadro sbagliato dà un contenitore sbagliato.

### Località scritte male: una sola regola, tarata contro le correzioni false (Task 9, spec §14)

**Problema.** Due casi perdevano la località scritta male: il filtro `localita` passato dall'agente ("cividal" → `localita_non_coperta`
senza suggerimenti) e i nomi di una parola nel testo ("a Travisio", "a Venzno"). Il rischio opposto è peggiore: una parola giusta che
diventa un altro posto ("cena da Oreste" → Trieste). Regole dell'utente (§14.8): **(A) nessuna parola giusta diventa una località**
(zero, su tutto il set della misura 5), **(B) refusi corretti nella località sbagliata sotto l'1%**, un nome esatto non si corregge mai.

**Regola** (`domanda.localita_scritta_male`, l'unica che corregge un nome; la usano testo e filtri).
1. Nome esatto, alias, forma breve unica o testa geografica (`Corpus.risolvi_esatto`): nessuna correzione.
2. Luogo esterno, anche scritto male ("villacco", "lubbiana"): niente.
3. Distanza in lettere (`distanza_lettere`: lettera tolta, aggiunta, cambiata, due vicine scambiate) da titoli e alias (non le aree):
   al massimo 1 fino a 5 lettere, 2 oltre; insieme alla regola 8.8 (prima parola di un nome lungo, "cividal"). Un solo candidato e
   nessun luogo della zona (comuni FVG senza pagina, luoghi di confine) altrettanto vicino → correzione sicura; altrimenti incerta, con
   i candidati come suggerimenti ("travisio" → Tarvisio, Travesio).
4. **Solo nel testo** (Task 9.5), dove la parola può essere qualunque cosa:
   - solo dopo una preposizione di luogo: a, ad, in, nel, nella, verso, presso, al, alla (`PREPOSIZIONI_REFUSI`), non dopo "da",
     "di", "per", "tra", "su", "del"…;
   - non si corregge una parola che la guida stessa usa, anche una sola volta (`Correttore.frequenze`): "Oreste", "Tullio", "Conconello",
     "Topolò", "Andreas" sono parole vere;
   - non si corregge un'altra forma di una parola italiana che la guida usa (cambia solo la vocale finale: "barci" da "barca");
   - non si corregge il nome degli abitanti (radice del nome + -ano/-ani/-ese/-esi/-ino/-ini…: "goriziani", "venzonese");
   - una parola italiana o comune più vicina della località vince ("gradne" è "grande", a una lettera, non Grado, a due);
   - un refuso che il correttore porta su una parola italiana non è un luogo esterno ("aquilae" → "aquila", l'uccello, non L'Aquila);
   - se la prima parola corretta e le seguenti formano un nome esatto, vale il nome intero ("a Lignaon Pineta" → Lignano Pineta, non
     Lignano Sabbiadoro).
5. Nel filtro le protezioni del punto 4 non valgono: lì la parola è per definizione una località ("gado" → Grado, "udin" → Udine). *Superato dalla configurazione attiva (sotto): nel filtro una parola vera resta incerta.*
   La risposta porta `localita_intesa` / `vicino_a_inteso`.

**Perché così.** Ogni protezione è una regola generale con il suo test, nessun elenco di parole: le liste del revisore ("oreste",
"tullio", "luigia", "pecile", "covato", "granda", "valent", "zvonik", "conconello", "topolo", "iaulis", "robecco"…) sono tutte parole
della guida, e i nomi degli abitanti seguono un suffisso. La protezione "parola della guida" è la più forte: una parola che la guida
scrive (anche una volta) non è un refuso di chi chiede.

**Alternative provate** (misure con `valutazione/misure_prodotto.py --refusi`; M3 = domande del gruppo "luogo nel testo con refusi" con
la località giusta, su 305; "recuperate" = delle 60 che il codice di prima perdeva):

| configurazione | M3 giuste | recuperate | (A) parole rare della guida | (A) nomi e abitanti | (C) refusi di parole comuni |
|---|---|---|---|---|---|
| prima del Task 9 (7bc2821) | 245 | – | 37 parole | 8 | 1 ("torppo" → Toppo) |
| regola del 9.3–9.4 | 250 | 7 | 75 | 11 | 13 ("gradne" → Grado, "guigno" → Duino, "trppo" → Toppo…) |
| + solo dopo preposizioni di luogo | 250 | 7 | 75 | 11 | 4 |
| + distanza 2 solo da 8 lettere | 240 | 1 | 42 | 6 | 0 |
| + parole della guida protette | 235 | 1 | 0 | 2 | 0 |
| + abitanti protetti | 235 | 1 | 0 | 0 | 0 |
| preposizioni + guida + abitanti + forme flesse, distanza 2 da 6 lettere | 243 | 7 | 0 | 0 | 3 ("barcca", "gradne", "grnade") |
| idem + "il correttore prima" (qualunque parola corretta) | 225 | 6 | 0 | 0 | 0 |
| **idem + parola italiana più vicina (scelta)** | **243** | **7** | **0** | **0** | **0** |

(A) e (C) contati in frasi "vado a X", "cena da X", "in X cosa vedere"… (misura 5, insiemi (d)); la tabella completa, con i testi dei
set e della prova di stress, è in `valutazione/risultati/misure_prodotto.md`.

La distanza 2 solo da 8 lettere toglieva le correzioni false dei nomi di 6–7 lettere, ma con le protezioni del punto 4 non serve più e
recuperava 1 sola domanda invece di 7 ("Venzno", "Tlomezo", "Gorizzai" restano recuperate). "Il correttore prima" (nessuna località se il
correttore porta la parola su un'altra parola qualunque) costava 18 domande.

> **Revisione indipendente (2026-12-08): "(A) = 0" nel testo non regge.** I set (b), (d) e (e) della misura 5 sono costruiti con le
> stesse liste che le protezioni controllano (0 per costruzione); con frasi nuove il revisore ha trovato circa 20 parole vere che
> diventano località nel testo ("dedicato a Ravel" → Raveo, "osteria al Muggio" → Muggia, "a Basile" → Sacile), e nel testo il saldo
> era negativo (7 domande recuperate, 9 perse). La tabella e il "Risultato misurato" qui sotto descrivono la regola accesa, che oggi è
> **spenta nel testo** (sezione seguente).

**Configurazione attiva (decisione dell'utente 2026-12-08, spec §14.10).**
- **Testo della domanda: regola dei nomi di una parola spenta** (`NOMI_DI_UNA_PAROLA_NEL_TESTO = False`). Vale la correzione di prima del
  Task 9 (`Corpus.risolvi`, somiglianza difflib e lettere scambiate, poi la regola 8.8 "cividal"), anche per i refusi che la guida stessa
  contiene: "a Sapada", "a Goriza", "a Duno" si correggono, così il RAG riconosce la località e la risposta usa il nome giusto. Del
  9.5 restano solo le protezioni che non tolgono refusi veri: il nome degli abitanti ("goriziani" non è Gorizia), una parola italiana
  più vicina della località ("gradne" è "grande"), il nome intero dopo la prima parola corretta ("a Sapada Vecchia" → Sappada Vecchia).
  *Perché:* tarare la regola sugli stessi casi usati per misurarla dava uno 0 che non vale su frasi nuove; si **ritara con casi di prova
  separati da quelli di misura dopo i Task 10–11, prima dei Task 12–13**. La regola resta nel codice, con i suoi test.
- **Ritaratura con casi separati (2026-12-11): la regola resta spenta.** *Metodo* (`esplorazione/ritaratura_refusi_testo.py`): la regola
  provata solo come **ripiego** dopo la correzione di prima, così nessuna correzione di oggi si perde (il saldo negativo del 9.5 veniva
  da lì). Casi nuovi, mai usati per tarare: per (A) le parole del dump intero di it.wikivoyage (anche le pagine fuori dal FVG) viste
  almeno 3 volte, che non sono comuni né italiane, che la guida non usa e che sono abbastanza vicine a un nome da poter essere corrette
  (883 parole, in tre frasi ciascuna: "cosa vedere a X", "vado in X", "hotel a X"); per i recuperi e (B) quattro varianti con un errore
  di ogni nome di una parola del corpus (296). Ogni parola e ogni località cade in una metà fissa (md5): metà di **taratura** per
  scegliere la variante, metà di **misura** guardata una volta sola alla fine.
  *Esiti.* La regola com'è (distanza 1, o 2 oltre le 5 lettere): +10 e +13 refusi recuperati nelle due metà, ma **187 e 218 parole
  vere** in più diventano località ("claude" → Claut, "android" → Andreis, "gerardo" → Grado, "mesia" → Resia): da scartare. Variante
  **stretta**, tarata sulla prima metà: solo una lettera di differenza e solo un errore plausibile sulla tastiera (tasto vicino, due
  lettere scambiate, una lettera saltata, una lettera ripetuta o vicina aggiunta). Taratura: 15 refusi recuperati su 144, 0 (B), 6 (A)
  ("amado" → Amaro, "barcos" → Barcis, "duono" → Duino, "ravel" → Raveo, "rezia" → Resia, "savile" → Sacile). **Misura: 14 refusi
  recuperati su 152 (da 134 a 148 giusti), 0 (B), 2 (A)** ("trat" → Trieste dall'alias "trst", "usine" → Udine).
  *Decisione:* il criterio dell'utente (§14.8) chiede (A) = 0 e la misura dà 2: la regola **resta spenta**. Le (A) rimaste sono
  indistinguibili da un refuso per forma ("duono"/"duino", "ravel"/"raveo"); escluderle con un elenco (il vocabolario del dump) darebbe
  0 per costruzione sulle stesse parole e niente su parole nuove: è l'errore del 9.5. *Cosa resta da sapere:* la correzione di oggi
  (difflib) trasforma già in località alcune parole vere del dump: 47 e 37 nelle due metà, in buona parte nomi di luoghi esterni
  ("a Legnano" → Lignano Sabbiadoro, "a Cordova" → Cordovado, "a Polignano" → Lignano Sabbiadoro, "a Sonico" → Sgonico). È il
  comportamento deciso il 2026-12-08 (si correggono come prima del Task 9 anche "a Saris", "a Vivario", "a Sonico"); con il filtro
  `localita` gli stessi nomi danno invece `localita_non_coperta`. Da decidere con l'utente se nel testo un luogo esterno noto
  ("legnano" e "cordova" sono nell'elenco dei luoghi esterni, "polignano" no) debba fermare la correzione (deciso il 2026-12-12: voce "Luoghi esterni che somigliano ai nostri").
- **Filtro `localita` / `vicino_a`: correzione tenuta, con una protezione leggera.** Una parola vera passata come località non si
  corregge in silenzio: risposta `localita_non_coperta` con la località fra i suggerimenti ("Forse: Trieste"); l'agente può chiedere
  all'utente o ripetere con il nome giusto. Parola vera = italiana o comune ("officina", "triste"), usata dalla guida anche una volta
  (un nome di persona o di locale: "oreste", "conconello"; "terst" è Trieste in sloveno) o nome degli abitanti ("udinesi"). Un refuso che non è una parola ("cividal",
  "gado", "venzno") resta una correzione sicura con `localita_intesa`. *Alternative misurate* (parole italiane, rare della guida e nomi
  corretti in silenzio, su 2539 parole rare della guida e 259 nomi / refusi veri della misura 4 resi incerti): solo italiane o comuni
  80 / 3 ("laut", "triste", "ts"); in più usata dalla guida almeno 2 o 3 volte 78–79 / 3; **in più usata dalla guida almeno una volta e
  abitanti (scelta) 0 / 4** (anche "dino" → Duino: la guida usa "Dino" come nome).
- **Vocabolario:** "gado" tolto da `rag/dati/parole_it.txt.gz` (`esplorazione/crea_parole.py`, `NON_ITALIANE`): veniva solo dal piatto
  "gado-gado". Ora "vado a gado" → Grado (§14.8).

**Risultato misurato della configurazione attiva** (`valutazione/misure_prodotto.py --refusi`; "prima" = commit 7bc2821):
- **Testo (misura 3):** 246/305 località giuste, come prima (0 recuperate, 0 perse). `misure_ricerca.py`: tutte le righe identiche al
  Task 8 bis (R@1 "luogo nel testo con refusi" 0,905); schede 5 e 6 15/15 e 5/5.
- **Correzioni false nel testo (misura 5):** (A), (B) e (C) uguali o meno di prima in ogni insieme: parole rare della guida 300 testi
  (prima 370: restano i refusi della guida, voluti), nomi e abitanti 24 (96), forme flesse 41 (50); (B) nella prova di stress 17 (22).
  Correzioni giuste nei set e nella prova di stress 1428 (prima 1423).
- **Filtro (misura 4, 516 varianti):** 504 giuste (prima 488), 11 incerte con la giusta fra i suggerimenti ("laut", "triste", "dino",
  "tsr", "tts"…), 0 sbagliate (prima 1), 0 perse (prima 26). (B) misure 3 e 4: 0 su 608 correzioni.
- **Parole vere come filtro (misura 6, 59 275 parole: 56 626 italiane o comuni, 2649 rare della guida o nomi propri, di locali e di
  abitanti):** 0 diventano una località in silenzio (prima del Task 9: 101, per esempio "latina" → Latisana, "carni" → Carnia), 639
  incerte con suggerimenti. *Lo 0 vale per costruzione:* la protezione usa proprio vocabolario, guida e abitanti. Su parole nuove fuori
  da tutti e tre (revisione finale) la correzione resta sicura: "zoppo" → Toppo, "ravel" → Raveo, "undine" → Udine, "basile" → Sacile,
  "rigoletto" → Rigolato (vedi Limiti).
- **Luoghi esterni nel testo (non misurati da 3–6, dichiarati dalla revisione finale):** il riconoscimento dei luoghi fuori dalla guida
  usa il codice del Task 9 anche a regola spenta (`risolvi_esatto` invece di `risolvi`, nomi comuni come "aquila", refusi portati su
  parole italiane). Rispetto a prima: "cosa vedere in Carinzia", "Legnano cosa vedere", "cosa vedere a Dignano" (comune del FVG senza
  pagina) ora rispondono "località non coperta", come chiede la consegna, invece di cercare in tutta la guida; "hotel a oriente" non è
  più un luogo esterno. I refusi dopo una preposizione si correggono invece come prima, anche quando la parola è pure un luogo estero
  ("a Saris" → Sauris, "a Legnano" → Lignano Sabbiadoro): provato e scartato un controllo che li bloccava (toglieva refusi veri come "a
  Vivario", "a Sonico", "a Saviano"; terza verifica). Test `test_spento_nel_testo_luoghi_esterni_dichiarati`.

**Risultato misurato della regola accesa (9.5, oggi spenta nel testo; storico).** Con la configurazione di allora:
- **(A) = 0** sui set usati per tarare (misura 5, circolare: vedi la revisione sopra): 6269 testi dei set e della prova di stress (le 11 parole corrette senza testo pulito sono refusi
  scritti apposta nei set, tutte giuste: "a Brodano", "a Udne", "a Tarviso"…), 462 frasi con le 77 parole italiane vicine a un nome,
  25 390 frasi con le 2539 parole rare della guida, 4144 frasi con 259 nomi propri, di locali e di abitanti, 911 forme flesse fuori
  vocabolario. Prima del Task 9 erano 370 + 96 + 50 testi.
- **(B) = 0%** sulle misure 3 e 4 (0 su 615 correzioni). Nella prova di stress restano 3 casi (B) su 1437: "in Firuli Venezia
  Giuulia" → Friuli, perché anche la seconda parola del nome è sbagliata.
- **Filtro (misura 4, 516 varianti):** giuste 510 (prima 488), incerte con la giusta fra i suggerimenti 5, perse 0 (prima 26),
  sbagliate 0 (prima 1).
- **Testo (misura 3):** 243 domande su 305 con la località giusta (prima 245): recuperate 7 ("Venzno", "Venozn", "Tlomezo",
  "Tolmeoz", "Gorizzai", "Aqiulea"), perse 9 ("Sapada" ×4, "Goriza", "Lgnano", "Ligano Sabbiiadoro": varianti che la guida stessa
  scrive; "Duno" ×2: forma di "duna"). R@1 di tutti i gruppi di `misure_ricerca.py` invariato (anche "luogo nel testo con refusi",
  0,905: la ricerca senza filtro trova lo stesso passaggio); schede 5 e 6 invariate (15/15 e 5/5).

**Limiti** (configurazione attiva).
- **Testo, come prima del Task 9:** "a Venzno", "a Travisio", "a Ude" restano senza località (la ricerca senza filtro trova spesso lo
  stesso il passaggio: R@1 invariato); i nomi di più parole si correggono solo se `Corpus.risolvi` li riconosce o nella prima parola
  ("a Forni di Sopar" no); restano le correzioni false che `Corpus.risolvi` faceva già ("a Undine" → Udine, "a tryst" → Trieste, "al
  Tris" → aeroporto, dall'alias "trs"). Le 59
  domande perse della misura 3 sono quasi tutte nomi di più parole con il refuso dopo la prima ("Monte Lusasri", "San Danilee", "Val
  Rosndra") o "Aquilea" (la guida la scrive: parola nota). Si ritarano dopo i Task 10–11.
- **Filtro, parole vere:** un refuso che la guida stessa scrive ("triest", "goriza", "sapada", "udin") diventa incerto con il nome giusto
  fra i suggerimenti (un passaggio in più per l'agente): la guida non distingue un refuso da un nome vero ("oreste", "terst").
- **Filtro, parole mai viste:** una parola fuori dal vocabolario e mai scritta nella guida, a una o due lettere da un nome, si corregge
  ancora ("zoppo" → Toppo, "ravel" → Raveo, "undine" → Udine): niente la distingue da un refuso. La risposta lo dichiara con
  `localita_intesa`, e l'agente passa nel filtro nomi di luoghi. Provata e scartata la regola "parola italiana più vicina" anche nel
  filtro: protegge 2 di 14 di queste parole e rende incerti 29 refusi veri della misura 4 ("bordanno", "proscco", "trisete"…). Gli alias
  di 3 lettere ("trs") danno nel filtro solo correzioni incerte ("tris" → "Forse: Aeroporto di Trieste-Ronchi dei Legionari"; "trsv" →
  aeroporto o Trieste): escluderli del tutto perdeva "tsr", "tts", "ts" e portava "trsv" su Trieste (seconda verifica).
- "a Aquila" e "a Latina" non sono né nostre né esterne (la guida le usa come parole comuni): niente filtro.

### Luoghi esterni che somigliano ai nostri: "a Legnano", "Sesto in Alto Adige" (2026-12-12)

**Problema.** (1) Nel testo "a Legnano" diventava Lignano Sabbiadoro e "a Cordova" Cordovado: risposta su un altro posto. (2) Il filtro
`localita="Sesto in Alto Adige"` dava un messaggio generico con l'invito a riprovare, con il rischio di finire su Sesto al Reghena.

**Tecnica.** (1) Un luogo esterno noto si corregge solo se dista dal nostro nome **un errore da tastiera** (`errore_da_tastiera`: tasto
vicino, due lettere scambiate, lettera saltata, lettera ripetuta o vicina aggiunta). (2) Un nome che da noi è solo abbreviato e che il dump
non conosce altrove, seguito da un'area esterna (`area_indicata`), dà "non coperta" con l'area scritta dall'utente, senza invito a riprovare e senza nomi simili.

**Perché.** (1) Su 5833 luoghi esterni di una parola 13 diventavano località nostre. Il criterio ne ferma 9 (Legnano, Cordova, Laviano,
Triesen…) e lascia correggere i 4 che sono anche refusi plausibili ("a Saris" → Sauris, Sonico, Vivario, Saviano). (2) Il dump non
conosce nessun altro "Sesto": non si può affermare che sia fuori regione, ma si può riferire dove l'ha messo l'utente.

**Alternative scartate.** Fermare ogni luogo esterno (perdeva quei refusi, scartata già il 2026-12-08); dire "fuori dal FVG" per ogni
nome abbreviato con un'area (falso per un errore dell'utente come "Cividale in Slovenia"); applicare il messaggio anche ai nomi che il dump conosce altrove ma non in
quell'area ("Moggio in Austria": l'errore è nell'area, la batteria si aspetta Moggio Udinese, caso `o05`); aggiungere Sesto a mano (vale per un caso solo).

**Risultato.** Nessun nome del corpus e nessun comune del FVG preso per un luogo fuori regione; 689 test veloci verdi. Confronto
prima/dopo: ricerca identica; scheda 5 15/15 e 5/5, scheda 6 15/15 e 4/5 (Codroipo, già noto), come prima; nessun refuso vero perso
(unica differenza: "sornico", luogo esterno, non diventa più Sgonico). Dal sistema completo Legnano e Cordova sono giusti.

**Limiti.** Chi scrive "Legnano" volendo dire Lignano riceve "non è nella guida". Nel dump c'è solo "sudtirol": "Sudtirolo" e
"Sud Tirolo" sono aggiunti a mano. "a Polignano" diventa ancora Lignano: non è nell'elenco dei luoghi esterni.
La correzione (2) vale solo se arriva il nome completo, che Qwen3 a volte accorcia: se ne occupa l'agente (voce sotto).

### Agente: la regione tolta dal modello, "musei a Ronchi in Veneto" (2026-12-12)

**Problema.** Il prompt chiede di passare la località con la regione scritta dall'utente, ma Qwen3 8B spesso la toglie: con
`localita="Ronchi"` il RAG trova Ronchi dei Legionari. Dal sistema completo: "Sesto in Alto Adige" giusto 1 volta su 3, "musei a Ronchi in Veneto" 0 su 3.

**Tecnica.** Prima di `cerca_luoghi`, se nel messaggio dell'utente la località è seguita da una zona ("in", "nel", virgola, parentesi),
l'agente prova il nome completo (`nomi_con_la_zona`, `_con_la_zona` in `ciclo.py`). Lo tiene **solo se il RAG risponde che è fuori regione**;
altrimenti resta la chiamata del modello. Nei seguiti vale l'ultimo messaggio dell'utente che nomina la località; il controllo interviene anche se il
modello completa il nome da solo ("Ronchi dei Legionari") e nella conversazione nessuno l'ha scritto.

**Perché.** Il RAG sa già, dal dump, quali zone sono esterne e se contengono un luogo con quel nome: l'agente non deve duplicarlo. "Moggio in
Austria" (là non c'è nessun Moggio) resta Moggio Udinese e "Udine in centro" resta Udine.

**Alternative scartate.** Un'altra frase nel prompt (la regola c'è già e non basta); un elenco fisso di regioni e Stati nell'agente
(duplicato del RAG e con "Moggio in Austria" darebbe un risultato diverso da quello voluto); passare al RAG tutto il messaggio (cambia il contratto dello strumento).

**Risultato.** Su 1597 domande e frasi dei set e delle prove il controllo cambia la località solo dove è davvero fuori regione (nessun falso
allarme). 27 test nuovi. Dal sistema completo: Sesto 3/3 (prima 1/3), Ronchi in Veneto 3/3 (prima 0/3), "Sesto in Sudtirolo", il seguito "e
dove si mangia?" dopo Ronchi, Bordano (2 turni), Legnano, Cordova e la catena Venzone–Ronchi–Cormons (4/4 turni) ok. Su Sesto e Sudtirolo
il controllo è intervenuto 3 volte; in quei 3 giri su Ronchi il modello ha passato da solo il nome completo (il controllo è poi
intervenuto anche lì nelle prove successive, una volta per giro di prove); sul RAG vero, a parte, 10 casi su 10 giusti. Ko `o05` (Moggio in Austria): distanza inventata dal modello e tolta dalla verifica, difetto già noto; la località era giusta.

**Limiti.** Per `cerca_luoghi` e `meteo` non interviene dopo "da" ("da Ronchi in Veneto": la zona può essere la meta). Riconosce la conferma dal testo
del messaggio del RAG ("Non proporre località", "copre solo il Friuli Venezia Giulia"): se cambia, va cambiato anche qui.

### Agente: posti inventati dopo una località non coperta, "Ronchi di Pertisa" (2026-12-12)

**Problema.** Per "musei a Ronchi in Veneto" la risposta diceva bene che la località non è coperta, ma in 4 casi su 5 suggeriva un posto che non
esiste («es. "Ronchi di Calazio"», «**Ronchi di Pertisa**»). La batteria non lo segnalava. Una volta, al turno dopo ("e dove si mangia?"), il modello è
partito dal posto inventato ed è finito su Ronchi dei Legionari.

**Tecnica.** `senza_esempi_inventati` in `ciclo.py`, solo nei turni con una località non coperta: toglie la parentesi con l'esempio, oppure la frase, se
contiene un nome che non viene dagli strumenti né dall'utente. Fuori dalle parentesi contano solo gli omonimi della località chiesta ("Ronchi di …").

**Perché.** È una verifica del codice, come quella delle distanze: non costa un'altra chiamata al modello (1–2 minuti su CPU) e non dipende da lui.

**Alternative scartate.** Solo la richiesta di riscrittura già presente (guarda solo il grassetto, e dopo la riscrittura il nome può restare); togliere solo il nome
(lascia frasi monche); controllare ogni nome proprio della risposta (toglierebbe frasi giuste).

**Risultato.** Provato su 27 risposte vere dopo una località non coperta: tolti tutti i posti inventati con quel nome, frasi leggibili. 20 test. Dal
sistema completo, con il codice finale, la conversazione "musei a Ronchi in Veneto" → "e dove si mangia?" è giusta 3 volte su 3, senza posti inventati.

**Limiti.** Sparisce anche un esempio giusto che non viene dagli strumenti («es. "Udine", "Trieste"»): la frase resta corretta. Un posto inventato con un nome diverso da
quello chiesto, fuori dalle parentesi e senza grassetto, passa ancora.

### Agente: luoghi fuori dalla guida, testo fisso e controllo anche per meteo e distanza (2026-12-12)

**Problema.** (1) Anche con il risultato giusto il modello aggiungeva frasi false: su "Sesto in Alto Adige" «in Friuli Venezia Giulia esiste Sesto, ma non in Alto
Adige». (2) A volte rispondeva senza strumenti, inventando «il comune di Ronchi di Pertisa». (3) `meteo` e `distanza` non sapevano niente della regione, e la
geocodifica completa i nomi: il meteo di "Cordova" era quello di **Cordovado**.

**Tecnica.** (1) Se **ogni** strumento del turno dice che il luogo è fuori, la risposta è un testo fisso (`risposta_fuori_guida`). (2) Se il modello non ha
chiamato strumenti, la domanda la passa al RAG il codice (`_cerca_il_luogo`). (3) Il controllo della regione vale per tutti gli strumenti; inoltre, se la
geocodifica trova un nome diverso da quello chiesto (o niente), decide il RAG (`_luogo_fuori_guida`): se il luogo è fuori, il risultato diventa un errore.

**Perché.** Per un luogo fuori guida c'è una sola risposta giusta: generarla con un modello da 8B aggiunge solo errori. Il RAG è l'unico che sa se un nome è un
luogo esterno, quindi decide lui per tutti.

**Alternative scartate.** Un'altra regola nel prompt (ce ne sono già, il modello non le segue sempre); testo fisso appena un luogo è fuori (perderebbe le domande su
due luoghi, "Legnano e Udine"); rifiutare ogni nome che la geocodifica completa (perderebbe "Moggio" → Moggio Udinese e "Camporosso" → Camporosso in Valcanale).

**Risultato.** Su 330 domande dei set passate al RAG senza filtro, 21 riconosciute fuori guida, tutte giuste. Con gli strumenti veri: Cordova, Legnano, Lubiana, Arta in
Grecia e Ronchi in Veneto fermati anche per meteo e distanza; Udine, Moggio, Camporosso, Codroipo, Cividale e San Daniele invariati.

**Limiti.** Nei turni misti (un luogo fuori e uno coperto) il testo resta del modello. Una ricerca in più, veloce, quando il modello non usa strumenti. Se una
di queste verifiche non riesce il turno va avanti come prima.

### Agente: via le frasi con distanze e strade inventate (2026-12-12)

**Problema.** Per "come arrivo a Moggio in Austria?" (`o05`) il modello inventava la distanza dall'aeroporto e una strada («SS 485, Strada del Vino»). La verifica
toglieva solo il numero e lasciava «a [distanza non verificata] da Moggio», una frase inutile.

**Tecnica.** `frasi.py`: si toglie la parentesi o l'inciso, altrimenti la frase, con il punto d'elenco e il titoletto rimasti vuoti. Le strade con un numero (SS, SR, SP, A)
devono comparire nei risultati degli strumenti o nella conversazione. Se l'utente chiede proprio una distanza, o se non resterebbe niente, vale l'avviso di prima.

**Alternative scartate.** Solo la riscrittura del modello (già presente: su `o05` la distanza inventata tornava); calcolare la distanza al suo posto (non si sa sempre tra quali luoghi).

**Risultato.** Su 110 risposte vere salvate, toccate solo distanze e strade davvero inventate.

**Limiti.** Indicazioni sbagliate senza numeri («prosegui verso sud», «c'è un bus regionale») non si riconoscono. Il controllo automatico della batteria cercava l'avviso:
ora che la frase sparisce non segnala più quante volte il modello inventa una distanza; resta nel registro dell'agente («Tolte frasi…»).

### Agente: ricerche vuote e località aggiunte dal modello (batteria completa, 2026-12-12)

**Problema.** Per "Quando è aperta la casa di Primo Carnera?" (`s02`) il modello aggiunge `localita="Trieste"`, che nessuno ha nominato: niente risultati, o un passaggio
di Opicina (la casa è a Sequals). Con tutte le ricerche vuote (`g01`, `r03`) inventa posti: «Museo Civico "Giovanni Fattori"» a Cividale, «Pala Alpina» a Pordenone.

**Tecnica.** (1) Se nessuno ha nominato quella località si cerca anche senza; vale se la prima ricerca è vuota o se il primo passaggio supera l'altro di oltre 0,15
(`_senza_localita_aggiunta`). (2) Se ogni ricerca del turno è vuota, e non c'è una conversazione prima, il testo è fisso; dal 2026-12-13 dice
che cosa si è cercato e dove (`risposta_niente_trovato`).

**Perché.** Il margine è lo stesso già misurato per la sezione. Il testo fisso non vale nelle conversazioni perché l'informazione può essere nei messaggi prima.

**Alternative scartate.** Togliere sempre le località non nominate (a volte il modello ci prende: Barcolana → Trieste); togliere solo i nomi inventati (non si riconoscono tutti).

**Risultato.** Su 112 ricerche vere con una località scatta solo nelle 3 di `s02`; il testo fisso tocca solo risposte che già dicevano di non aver trovato niente.

**Limiti.** Se qualche ricerca del turno trova passaggi, il modello può ancora aggiungere posti non citati.

### Agente: gli orari della risposta confrontati con la guida (2026-12-13)

**Problema.** Con il passaggio giusto davanti («Maggio-Ottobre: DOM 15:00-19:00», Villa Carnera) Qwen3 8B risponde «dal 15 maggio all'1 ottobre», «solo il
sabato», «dal 15 ottobre al 31 maggio» (`s02`: sbagliata 5 volte su 5 fra il 12 e il 13 dicembre). Anche `s01` (telecabina del Lussari) diceva «30 settembre»
invece di «1 settembre», e la batteria la segnava ok.

**Tecnica.** `orari.py`: in ogni frase sugli orari, giorni, mesi, date e ore devono comparire nel passaggio citato. Se uno non c'è, o se la risposta tace il periodo o
i giorni che la guida indica, al posto della frase va l'orario della guida con la sua fonte; se non si sa di quale luogo parla, la frase si toglie. Il modello riceve
i giorni per esteso («domenica», non «DOM»).

**Perché.** È la stessa idea già usata per citazioni e distanze: ciò che si può controllare lo controlla il codice. Il modello inventava anche i giorni del mese,
quindi sciogliere le sigle non bastava.

**Alternative scartate.** Una regola in più nel prompt (quella sugli orari c'è già e non basta); la riscrittura del modello (può sbagliare di nuovo, costa minuti).

**Risultato.** Su 173 orari veri della guida nessun falso allarme; su 75 risposte salvate della batteria cambia solo quella sbagliata di `s01`. Con il modello
vero `s02` è giusta 3 volte su 3. Controlli della batteria resi più severi su `s01` e `s02`.

**Limiti.** Si controlla che ogni dato ci sia, non come i dati sono abbinati (due orari scambiati fra due giorni passano). Le date degli eventi non si controllano.

### Agente: ricerche rifatte dal codice nelle conversazioni e con la pioggia (2026-12-13)

**Problema.** Tre errori ripetuti del modello, non del RAG: nei seguiti perde la località (`k01`, «qualche festival a giugno?» dopo Monfalcone cercato in tutta la
regione); a Tolmezzo trova Palazzo Frisacco invece del museo carnico o ripete una domanda vecchia (`k03`); con la pioggia cerca «attività indoor», che non trova
niente, e dimentica `meteo` e `distanza` (`g01`).

**Tecnica.** `ricerche.py`, sempre con chiamate normali a `cerca_luoghi`: (1) nel seguito si cerca nell'ultima località nominata dall'utente, riconosciuta dal RAG;
(2) con il filtro di un paese si prova anche senza «friulano/friulane», e il passaggio nuovo conta solo se ha un punteggio migliore; (3) se l'utente corregge il
luogo e la ricerca è vuota si ripete la sua ultima domanda nel luogo nuovo; (4) una ricerca sul coperto rimasta vuota diventa «cosa vedere a X se piove»; (5) `meteo`
con il giorno detto dall'utente e `distanza` da una località entro 25 km si aggiungono se mancano; (6) «tornando al primo posto» è la località
della prima domanda.

**Perché.** Il modulo RAG non cambia, quindi le sue misure restano valide; il risultato del modello resta quando quello nuovo non è migliore o è vuoto.

**Alternative scartate.** Altre regole nel prompt (le due che servivano ci sono già); abbassare la soglia del RAG (cambierebbe tutte le ricerche); confrontare i
punteggi con e senza località (non distinguono: 0,89 a Trieste contro 0,43 a Monfalcone, ma la risposta giusta è la seconda).

**Risultato.** Senza modello, sulle conversazioni dei set cambiano 6 seguiti, tutti in meglio; gli altri sono identici. Con il modello vero:
`k03` 2 su 2, `k01` 4 messaggi su 4, `g01` 1 su 1 negli strumenti (poche prove: conferma nella batteria completa). Le risposte di `cerca_luoghi` a 318
domande dei set sono identiche a prima.

**Limiti.** Se il seguito riguarda tutta la regione ma non lo dice, si cerca nella località di prima. Le località nominate solo dall'assistente contano solo per «il primo posto». Ogni aiuto
costa una o più ricerche in più.

### Agente: indirizzi, chiusure, province, metri e ingressi gratuiti inventati (2026-12-13)

**Problema.** Nelle prove vere il modello ha aggiunto dettagli che la guida non dà: «Via San Vito, 12» per il museo di Tolmezzo, «chiuso al pubblico» per il Duomo e il
Tempietto di Cividale, «Sequals (Trieste)». La sera: a Tolmezzo l'indirizzo del museo di Udine della risposta prima («Via Grazzano 1»), «800 metri di distanza» e
«accesso gratuito» a Palazzo Pretorio.

**Tecnica.** `togli_dettagli_inventati` e `togli_province` (`frasi.py`): un indirizzo con il numero, una chiusura al pubblico o una provincia fra parentesi restano solo
se compaiono nei risultati o nella conversazione; altrimenti si toglie la parentesi o la frase. Lo stesso per i metri (solo in una frase che parla di distanza: le altitudini restano) e per l'ingresso gratuito. Se nel turno ci
sono passaggi nuovi, le risposte precedenti dell'assistente non bastano come prova. Una chiusura settimanale («chiuso il lunedì») non conferma un «chiuso al pubblico».

**Alternative scartate.** Togliere anche «in provincia di X» fuori dalle parentesi: spezzava frasi giuste («Sauris si trova in provincia di Udine»).

**Risultato.** Le risposte vere sono corrette nei test; delle 75 risposte salvate della batteria ne cambia una, a ragione («Accesso gratuito?» ad Aquileia, che la guida non dice).
Col modello vero `g01` 4 volte su 4 senza «chiuso al pubblico».

**Limiti.** Altri dettagli falsi (stili, opere, servizi) non si riconoscono.

### Filtro `al_coperto` per la pioggia, offerto all'agente (2026-12-13)

**Problema.** Con la pioggia il modello proponeva il Ponte del Diavolo di Cividale «per una passeggiata al coperto». Il motore ha il filtro `al_coperto`, ma lo
strumento MCP non lo offriva (segnalato anche da Simone).

**Tecnica.** Parametro facoltativo `al_coperto` di `cerca_luoghi`: lo strumento (`strumenti_fvg/rag.py`) toglie i posti classificati «no» e li sostituisce con i successivi della stessa
ricerca; se ci sono solo posti all'aperto lo dice in `nota`. Se l'utente parla di pioggia e il modello non usa il filtro, la ricerca la rifà il codice (`senza_posti_all_aperto`).

**Alternative scartate.** Passare al motore `al_coperto="sì"`: a Cividale è «sì» solo il Duomo, mentre Tempietto, Ipogeo e Palazzo Pretorio sono «non so»: si perdevano 3 posti buoni su 4.

**Risultato.** `g01` 2 volte su 2 senza il ponte, con Tempietto e Palazzo Pretorio. Il modulo `rag/` non cambia: 318 risposte su 318 identiche a prima.

**Limiti.** La classificazione viene dal nome e dal tipo della scheda: un «non so» all'aperto può restare.

### Meteo dal modello italiano (di Giacomo, unito il 2026-12-13)

**Scelta.** `meteo` usa ItaliaMeteo ARPAE ICON 2i (griglia di circa 2 km) per temperature e descrizione finché copre il giorno (circa 3 giorni), poi il globale di Open-Meteo; la probabilità di pioggia
viene sempre dal globale, perché il modello italiano non la dà. Per oggi c'è anche la temperatura attuale con l'ora.

### Sito: il browser ricontrolla i file (2026-12-13)

**Problema.** Dopo l'aggiornamento il browser mostrava ancora il sito vecchio: usava `app.js` e `stile.css` dalla sua cache senza chiedere al server.
**Tecnica.** `Cache-Control: no-cache` su pagina e file (il browser chiede e riceve 304 se non è cambiato niente) e `?v=` negli indirizzi, per chi ha già le copie vecchie.
**Limiti.** Il valore di `?v=` si cambia a mano; con `no-cache` non è più indispensabile.

### Valutazione: recall@5 sotto un tetto di latenza

**Scelta.** 68 domande con passaggi attesi descritti come località + sezione + scheda o frase (indipendenti dal
chunking); metriche recall@5 e @10, MRR, latenza mediana e p95. Delle 68, 16 non hanno risposta nel corpus (q45 e
q54–q68, aggiunte il 2026-12-01). Servono a tarare la soglia di "nessun risultato": con una sola domanda negativa
qualsiasi soglia sarebbe sembrata giusta. Sono di tre tipi:
- sezione assente nella pagina;
- servizio assente nella località;
- trabocchetti, cioè cose che esistono in altre località (funivia a Grado, spiagge vicino a Tolmezzo, museo del
  cioccolato a Udine, mercatini di Natale a Lignano Pineta).

L'assenza è verificata con parole chiave su tutti i chunk della località (`esplorazione/verifica_negative.py`).
**Soglia di "nessun risultato" (decisa per il Task 8).** Un misto: il coseno denso del miglior candidato decide se
c'è qualcosa di pertinente (è una misura assoluta), la fusione DBSF di denso e sparso ordina e taglia la coda. Il
punteggio RRF non va bene come soglia perché dipende solo dalla posizione. La soglia è **permissiva**: meglio passare
all'agente un passaggio in più che dire "non ho trovato niente" quando la risposta c'era. Il criterio è la soglia più
alta che respinge al massimo 1–2 domande con risposta.
*Da verificare (2026-12-02):* il nome della località nel testo della domanda alza il coseno anche senza risposta. Sulle 50
domande della prova a mano, quelle senza risposta con il nome nel testo prendono 0,55–0,64, più di 8 domande buone; con il
nome solo nel filtro, le tre provate scendono a 0,33–0,45 e le buone partono da 0,446. La soglia va quindi tarata con la
località nel filtro e non nella query; tre casi sono pochi e la prova va ripetuta sul set ufficiale.
**Reranker nella griglia.** Si misura per ogni lunghezza dei chunk con bge-m3 e sulle 3 configurazioni migliori: il
reranker legge testo, quindi il suo effetto dipende soprattutto dalla lunghezza dei chunk e meno dal modello. In un
secondo momento si estende a tutte le combinazioni (circa 3–4 h). La configurazione finale è quella con la recall@5 più
alta tra quelle sotto **2 s al p95**; a parità decide l'MRR.
**Perché.** All'agente arrivano i primi 5 risultati: conta che il passaggio giusto ci sia (recall@5) e che sia in alto
(MRR). Il tetto di 2 s lascia all'LLM circa 8 s del budget di 10 s per la risposta completa.
**Misure per ogni fase.** Oltre al banco di prova finale, ogni passaggio della pipeline ha una misura di qualità
(schede estratte su schede presenti, copertura delle località del set, precisione di al coperto e mesi su un campione
etichettato, passaggi attesi rimasti interi dopo il chunking, doppioni rimasti dopo il dedup) e una misura anticipata
sulle domande del set arriva subito dopo il Task 9.

### Indice pronto nella repo, niente ingestion all'avvio (Task 10.2, spec §15.4)

**Problema.** La traccia chiede che tutto parta con `docker compose up` su una macchina senza configurazioni preesistenti.
Un'ingestion all'avvio vorrebbe dire scaricare il dump (51 MB), ricostruire il corpus e codificare 3351 passaggi con bge-m3 su CPU
(circa 15 minuti) prima che `cerca_luoghi` funzioni.
**Tecnica.** L'indice del prodotto sta già pronto nella repo, in `rag/indice/` (~33 MB): `manifesto.json`, `localita.json`,
`chunks.jsonl` e `vettori_bge-m3.npz` (vettori densi e sparsi già calcolati, con l'hash del testo di ogni chunk), più `LEGGIMI.md`
con l'attribuzione CC BY-SA. La cartella è **montata** in sola lettura nel servizio `mcp`, non copiata nell'immagine. All'avvio i
file si caricano in Qdrant senza codificare nulla (`rag_fvg.pronto.carica_in_qdrant`). L'ingestion resta un comando separato
(`docker compose run --rm ingestion`): di default scrive in `data/rag/` (locale, ignorata da Git); solo con `--pubblica` sovrascrive
`rag/indice/`. L'ingestion è deterministica (alias ordinati in `localita.json`, id e ordine dei chunk stabili): una seconda esecuzione
dà gli stessi file (i JSON byte per byte, i vettori con array uguali). `.gitattributes` tiene i file dell'indice con fine riga LF,
perché un CRLF di Git su Windows cambierebbe gli hash dei testi.
**Perché.** Avvio veloce e uguale per tutti: chi clona trova sempre l'indice della configurazione predefinita (bge-m3, chunk da 250
token, overlap 0,15), mai un indice sperimentale. Montare la cartella invece di copiarla nell'immagine permette, dopo un'ingestion,
di ripartire senza `--build`.
**Alternative scartate.** Ingestion automatica al primo `up` (rete e un quarto d'ora di codifica, e un guasto a metà lascerebbe un
indice parziale); indice copiato nell'immagine (ogni ingestion richiederebbe una nuova build); versionare anche la cache ColBERT
(543 MiB, ColBERT è spento di default) o la cartella di Qdrant incorporato (formato binario legato alla versione di Qdrant).
**Risultato.** Risultati e precisione invariati: 0 differenze su 827 ricerche fra il motore che parte dai file pronti e quello
costruito dal dump (Task 9.2, `esplorazione/equivalenza_indice.py`). In Docker (2026-12-09): `cerca_luoghi` pronto in 94 s al primo
avvio, compreso il download di bge-m3, e in 21 s ai successivi; la prima ricerca di prova restituisce il Tempietto longobardo al primo
posto.
**Limiti.** Un indice solo per volta: vale per il modello e la lunghezza dei chunk del manifesto; se le variabili chiedono altro,
`cerca_luoghi` risponde `indice_mancante` col comando da lanciare. Ogni rigenerazione aggiunge alla storia di Git un nuovo file di
vettori da 31 MB. Dopo un'ingestion bisogna riavviare `mcp` a mano (`docker compose restart mcp`), e un'ingestion di prova senza
`--pubblica` sostituisce la collezione in Qdrant finché `mcp` non riparte.

### `cerca_luoghi` dentro il server MCP del ruolo 1 (Task 10.3, spec §15.5)

**Problema.** Il server MCP di Giacomo usava un `cerca_luoghi` finto; il piano del RAG prevedeva un secondo server MCP solo per
`cerca_luoghi` (vecchio Task 11).
**Tecnica** (`strumenti/strumenti_fvg/rag.py`). Il server MCP del ruolo 1 importa `rag_fvg` e al punto d'innesto di `cerca_luoghi.py`
chiama `Motore.cerca_luoghi` ("strada A" concordata nel gruppo). La risposta del RAG passa all'agente così com'è, campi facoltativi
`localita_intesa` e `vicino_a_inteso` compresi. All'agente si espongono `query`, `localita`, `sezione` e `k` (contratto 1); **`k`
non ha valore predefinito** (prima era 5 fisso, che avrebbe annullato il k automatico 1/3 del Task 8). La descrizione dello strumento
chiede di passare sempre in `localita` il luogo di cui si parla, anche se l'utente non lo ripete, e di scrivere `query` come una
domanda autonoma (lo strumento non conosce la conversazione); dal Task 10.8 dice anche che `localita` è un paese, una città o una zona
(non un museo o un locale, che va nella `query`), che per tutta la regione si omette e che dopo un errore si riprova correggendo i parametri. `rag_fvg` non dipende più da `mcp` (chiedeva `mcp==2.3.0`, gli
strumenti di Giacomo `mcp<2`); torch è nella versione CPU.
**Perché.** Un server e un container in meno; l'agente resta collegato a un solo server MCP; il server RAG separato avrebbe usato la
porta 8001, già dell'agente.
**Alternative scartate.** Server MCP separato del RAG (servizio `rag-mcp`, agente collegato a due server): un container e una
connessione in più senza vantaggi per un prototipo.
**Risultato.** Test di Giacomo tutti verdi (due adattati: il segnaposto del finto e la nuova descrizione); prova con il motore vero:
Tempietto longobardo primo a Cividale, Udine trovata, Bibione `localita_non_coperta`. Immagine `mcp` da 2,57 GB (torch CPU; con
CUDA sarebbe di diversi GB in più).
**Limiti.** Gli strumenti sono funzioni sincrone e motore e modello sono usati da un thread diverso da quello che li ha creati: il
server regge un utente alla volta. I filtri `vicino_a`, `mese` e `raggio_km` del motore non sono esposti (`al_coperto` sì, dal 2026-12-13) all'agente
(lavoro successivo, spec §15.10): l'agente li può ottenere solo scrivendoli nella `query`, da cui il RAG li ricava.

### Streaming parola per parola, sostituito alla fine dalla versione verificata (Task 10.4–10.5, spec §15.6)

**Problema.** Con Qwen3 8B su CPU una risposta richiede da 2 a 4 minuti: senza streaming l'utente guarda un indicatore di attesa
senza sapere che cosa succede. Ma la verifica delle citazioni e delle distanze si può fare solo sul testo completo.
**Tecnica.** L'agente ha un nuovo endpoint, `POST /chat/stream`, accanto a `POST /chat` (che resta identico per test e script di
valutazione). Manda eventi server-sent: `strumento_inizio` (nome e argomenti), `strumento_fine` (esito, durata, errore), `testo` (un
pezzo del testo grezzo che il modello sta scrivendo) e `fine` (la risposta verificata, identica a quella di `POST /chat`). Il sito li
inoltra al browser, che mostra i passi in diretta ("Cerco nella guida…", poi fatto con la durata) e il testo man mano; il testo di un
giro che poi chiama uno strumento si cancella a `strumento_inizio`; all'evento `fine` il testo viene **sostituito** dalla versione
verificata con le fonti. Nel database si salva solo la versione finale; uno streaming interrotto diventa un errore salvato, come un
agente non raggiungibile. Il ragionamento di Qwen3 (`reasoning_content`) non si mostra.
**Perché.** I passi e il testo in diretta fanno vedere che il sistema lavora e quali strumenti usa (requisito dell'utente); la
sostituzione finale conserva tutte le garanzie della verifica. **Decisione dell'utente consapevole, contraria alla decisione 2 del
ruolo Applicazione** ("mai streaming dei token", perché si vedrebbero citazioni poi scartate): l'utente accetta che per un attimo si
veda una citazione grezza poi tolta o rinumerata; la scelta va comunicata al ruolo Applicazione (lo fa l'utente).
**Alternative scartate.** Nessuno streaming (la decisione originale del sito); solo eventi di avanzamento degli strumenti, senza testo
(l'estensione ammessa dal ruolo Applicazione: l'attesa del testo resta lunga); streaming del solo testo verificato (impossibile: la
verifica richiede il testo completo).
**Risultato.** Verificato in Docker con Qwen3 8B (2026-12-09): passi in diretta, testo a pezzi, sostituzione finale, database uguale
alla versione finale; primo testo dopo 97–165 s su risposte da 113–242 s. Test automatici: nell'agente la sequenza di eventi con un
modello finto e `fine` uguale a `POST /chat`; nel sito l'inoltro, il salvataggio della sola versione finale e lo streaming interrotto;
prova in Chrome headless di 4 casi.
**Limiti.** Durante il turno il testo è grezzo (etichette `[F1]` non ancora verificate, km non ancora controllati) e in testo
semplice: le tabelle Markdown si vedono formattate solo alla fine. Se l'utente chiude la pagina, l'agente ferma il turno solo al
prossimo evento (fino a 660 s di attesa).

### Durante il turno «Sto pensando…» e bozza già formattata; il ragionamento dopo, con un pulsante (2026-12-14)

**Problema.** Nei test manuali la bozza mostrava marcatori grezzi («1. **Castello** [F1]») e i passi degli strumenti restavano in vista per
tutto il turno. Sostituisce due punti della scelta precedente: i passi in diretta e la bozza in testo semplice.
**Tecnica.** Solo nel browser, contratto invariato. Finché il modello ragiona e usa gli strumenti si vede «Sto pensando…» con il cronometro. La
bozza passa da `preparaBozza` (`app/src/app_fvg/static/testo.js`), che chiude i grassetti a metà e numera le citazioni in ordine di comparsa, poi
da Markdown e DOMPurify come la risposta finale. Compare da 60 caratteri in su, così frasi come «Controllo la guida» non si vedono. A risposta
finita il pulsante «Mostra ragionamento» apre i passi composti da `componiRagionamento`; un tentativo fallito e poi superato non si racconta.
**Perché.** Il ragionamento interno di Qwen3 è in inglese e si contraddice: i passi si ricavano invece da strumenti, fonti e citazioni tolte, quindi
dicono solo ciò che è successo. Tutti i tentativi, anche falliti, restano in «Strumenti utilizzati» (richiesto dalla traccia).
**Alternative scartate.** Mostrare `reasoning_content` grezzo; farlo riassumere al modello (un'altra chiamata, minuti su CPU, e può inventare).
**Risultato.** 18 prove JavaScript con Node, una delle quali a ogni lettera del testo; in Chrome senza finestra con un agente finto: nessun
marcatore grezzo, nessun errore nella pagina, pulsante presente solo alla fine.
**Limiti.** È un resoconto dei passi, non il pensiero del modello, e non dice se la bozza è stata riscritta. I numeri della bozza possono cambiare
alla fine, se una citazione viene tolta.

### Timeout fra un evento e il successivo, non sulla durata totale (Task 10.5, spec §15.3)

**Problema.** Il sito aveva un timeout di 120 s sull'intera risposta dell'agente: con Qwen3 8B su CPU quasi ogni risposta (113–242 s
misurati) sarebbe finita in `timeout_agente`. Un turno può durare fino a `MAX_ITERAZIONI` × `TIMEOUT_MODELLO_S` = 6 × 600 s = 1 ora.
**Tecnica.** `AGENTE_TIMEOUT_S` = **660 s**, cioè una chiamata lenta del modello (`TIMEOUT_MODELLO_S` = 600 s) più un minuto di margine.
In streaming vale **fra un evento e il successivo** (timeout di lettura di httpx), non sul totale; la connessione ha un suo timeout di
10 s. Per `POST /chat` (senza eventi) resta il tempo massimo dell'intero turno.
**Perché.** In streaming il segno di un guasto è il silenzio, non la durata: un turno lungo che manda eventi sta lavorando. Il valore
è legato al timeout dell'agente, così il sito non rinuncia mai prima dell'agente.
**Alternative scartate.** Timeout totale alto (un'ora: un guasto silenzioso si scoprirebbe troppo tardi); timeout totale basso
(taglierebbe le risposte lente ma corrette).
**Risultato.** Nessun `timeout_agente` nelle prove del 2026-12-09 (risposte fino a 242 s); agente fermo → "L'assistente non è
raggiungibile in questo momento." senza attese.
**Limiti.** Un agente bloccato in silenzio si scopre solo dopo 11 minuti; un turno che continua a mandare eventi può durare fino a
un'ora.

### Carico in Qdrant all'avvio con `valida()` e nuovi tentativi per 60 s (Task 10.2–10.3 e 10.6, spec §15.3 e §15.12)

**Problema.** All'avvio di `mcp` la collezione di Qdrant può mancare (primo avvio, `down -v`), essere quella dell'indice pronto
(riavvio normale) o essere diversa (un'ingestion di prova, una collezione rovinata). In più `depends_on` aspetta solo che il container
di Qdrant parta, non che risponda.
**Tecnica.** `carica_in_qdrant` controlla prima i file (ogni vettore deve corrispondere al testo del suo chunk, con l'hash), poi
chiede a `IndiceQdrant.valida()` se la collezione nominata dal manifesto contiene esattamente questi chunk: per ogni punto id, hash del
testo e posizione, non il solo conteggio. Se sì risponde "presente" e non tocca nulla; altrimenti ricostruisce la collezione dai file
("caricata"), senza codificare. Prima del carico il server fa una chiamata di prova a Qdrant: se la connessione non riesce
ritenta ogni 2 s per 60 s, poi dà `indice_mancante` con il motivo ("Qdrant non raggiungibile dopo 60 s"). Ogni altro errore (file
rovinati, configurazione diversa) non si ritenta: `indice_mancante` subito, con il motivo e il comando dell'ingestion.
**Perché.** Il controllo completo costa 0,03–0,07 s sul corpus vero, quindi non serve un controllo a campione; un conteggio solo non
si accorgerebbe di un testo corretto con lo stesso numero di chunk. I nuovi tentativi distinguono un Qdrant che sta ancora partendo
(transitorio) da dati sbagliati (definitivo): senza, il primo avvio lascerebbe `cerca_luoghi` guasto per sempre con il messaggio
fuorviante "esegui l'ingestion".
**Alternative scartate.** Ricaricare sempre la collezione a ogni avvio (lavoro inutile a ogni riavvio); confrontare solo il numero
di punti; un campo nuovo nel manifesto con la "firma" della collezione (non necessario: `valida()` esisteva già dal Task 8).
**Risultato** (2026-12-09). Riavvio: collezione "presente", nessuna scrittura in Qdrant, `cerca_luoghi` pronto in 21 s. Collezione
alterata (3350 punti invece di 3351): ricaricata a 3351 al riavvio, sempre in 21 s.
**Limiti.** Resta una finestra piccola: se Qdrant cade fra la chiamata di prova e il carico, `cerca_luoghi` risponde
`indice_mancante` finché non si riavvia `mcp`; un 503 di Qdrant non si ritenta. Il server non scrive nel log se la collezione era
presente o è stata caricata.

### Modello di embedding caricato in background: `indice_in_preparazione` (Task 10.3, spec §15.3 e §15.12)

**Problema.** Al primo avvio bge-m3 va scaricato (2,2 GB) e caricato in memoria: un minuto e mezzo o più, secondo la connessione. Se
il server MCP aspettasse il modello prima di partire, l'agente non potrebbe collegarsi e anche `meteo` e `distanza` sarebbero fuori uso.
**Tecnica** (`MotoreRag` in `strumenti/strumenti_fvg/rag.py`). Il server MCP parte subito; la preparazione (attesa di Qdrant, carico
dell'indice, download e caricamento di bge-m3, creazione del motore) gira in un thread. Finché non è finita `cerca_luoghi` risponde
con l'errore unico del contratto 1, codice `indice_in_preparazione` e messaggio "La ricerca nei documenti è in preparazione (al
primo avvio si scarica il modello di embedding). Riprova tra qualche minuto."; se fallisce, `indice_mancante` con il motivo. Il
modello si salva nel volume `modelli`, quindi dal secondo avvio non si riscarica.
**Perché.** Il sito e gli altri due strumenti sono usabili subito; l'utente riceve un messaggio chiaro invece di un errore generico.
**Alternative scartate.** Modello dentro l'immagine (2,2 GB in più a ogni build e a ogni download dell'immagine); un servizio a parte
che scarica il modello prima dell'avvio (più complessità nel compose); bloccare l'avvio del server fino al modello pronto.
**Risultato** (2026-12-09). Primo avvio: sito pronto in 10 s, `cerca_luoghi` pronto in 94 s (download compreso); nel frattempo
risponde `indice_in_preparazione`. Riavvio: 21 s.
**Limiti.** Se il download fallisce, `cerca_luoghi` resta in `indice_mancante` finché non si riavvia `mcp`. Il servizio `mcp` non ha
un healthcheck: `docker compose ps` non dice quando `cerca_luoghi` è pronto (lo dice la prima ricerca o il log).

### Compose unico, `.env` facoltativo, LM Studio sull'host (Task 10.6, spec §15.2–§15.3)

**Problema.** La traccia chiede l'avvio con `docker compose up` su una macchina senza configurazioni preesistenti, con LM Studio come
unico prerequisito esterno "se necessario". I rami dei colleghi avevano due compose provvisori diversi.
**Tecnica.** Un solo `docker-compose.yml` con `web`, `agente`, `mcp`, `qdrant` e, nei profili, `ingestion` e `agente_finto`. Ogni
variabile ha un valore predefinito (`${VAR:-valore}`), quindi nessun `.env` è obbligatorio; `.env.example` elenca cosa si può cambiare.
Nome del progetto fisso (`name: assistente-fvg`), così volumi e conversazioni non dipendono dal nome della cartella.
`CERCA_LUOGHI_FINTO` vale `0` nel compose: si usa sempre il `cerca_luoghi` vero. Nessun modello di chat in Docker: l'agente chiama
LM Studio sull'host con `host.docker.internal` (più `extra_hosts: host-gateway` per Linux). Healthcheck di `web` e `agente` scritti
in Python (`urllib`), perché le immagini slim non hanno `curl`. `web` non ha `depends_on` sull'agente.
**Perché.** Un `env_file` obbligatorio farebbe fallire `up` su una macchina pulita. Il modello di chat in Docker richiederebbe GPU e
configurazioni diverse per ogni macchina, mentre LM Studio lo sceglie e lo carica l'utente. Con `web` indipendente la pagina si apre
anche con l'agente o LM Studio giù e mostra l'errore nella conversazione.
**Alternative scartate.** `.env` obbligatorio copiato a mano; modello di chat in un container (Ollama o simili, contro la scelta di LM
Studio della traccia); `web` che aspetta l'agente (con l'agente guasto non si aprirebbe nemmeno la pagina).
**Risultato** (2026-12-09). `docker compose config` valido senza `.env`; primo avvio e riavvio come nella tabella di [Avvio](#avvio);
con LM Studio spento o l'agente fermo la pagina resta usabile con il messaggio d'errore.
**Limiti.** `mcp` non ha healthcheck: l'agente parte appena il container di `mcp` è avviato, non quando `cerca_luoghi` è pronto (lo
copre `indice_in_preparazione`). Con un altro programma che usa la porta 8000, 8001 o 8002 dell'host, `up` fallisce.

### Qdrant come servizio separato, versione fissata, porte (Task 10.6, spec §15.3 e §15.12)

**Problema.** Nello sviluppo il RAG usava Qdrant incorporato (una cartella aperta da un solo processo); nel prodotto il database deve
essere condiviso fra `mcp` e `ingestion` e sopravvivere ai riavvii.
**Tecnica.** Servizio `qdrant` con immagine `qdrant/qdrant:v1.20.0`, della stessa serie del client `qdrant-client==1.20.0` fissato in
`rag/pyproject.toml`, e volume `qdrant_dati`. La porta 6333 **non** è pubblicata: lo usano solo `mcp` e `ingestion` dentro la rete di
Docker. Sono pubblicate invece la 8000 (sito), la 8001 (agente) e la 8002 (server MCP), le ultime due per gli script da riga di comando
(batteria, valutazione di Giacomo, prove).
**Perché.** Versione fissata: un `latest` potrebbe cambiare formato o API rispetto al client e rompere l'avvio senza nessuna modifica
al codice. Porta di Qdrant chiusa: nessuno dall'esterno può modificare la collezione.
**Alternative scartate.** Qdrant incorporato dentro `mcp` (l'ingestion non potrebbe scrivere mentre `mcp` è acceso); immagine
`latest`; pubblicare la 6333 (utile solo per guardare la collezione a mano).
**Risultato.** Il carico all'avvio e la ricerca funzionano in Docker (vedi le voci sopra); la batteria gira da riga di comando sulla
porta 8001 pubblicata.
**Limiti.** Per guardare la collezione dall'host bisogna pubblicare la porta a mano. Aggiornare Qdrant vuol dire cambiare insieme
immagine e client.

### Una sola immagine per `mcp` e `ingestion`; unione dei tre rami (Task 10.1 e 10.6, spec §15.7 e §15.12)

**Problema.** L'ingestion ha bisogno degli stessi pacchetti del server MCP (torch, `rag_fvg`), che pesano diversi GB. I tre rami del
gruppo andavano uniti senza perdere il lavoro di nessuno.
**Tecnica.** `mcp` e `ingestion` usano lo stesso `strumenti/Dockerfile` e lo stesso nome d'immagine (`assistente-fvg-strumenti`),
quindi l'immagine si costruisce una volta sola; cambia solo il comando (`strumenti-fvg` o `python -m rag_fvg.ingestion`). I rami
`feature/agente-e-strumenti` e `feature_app` sono stati uniti nel ramo `integrazione-e-avvio-con-docker` (nato da `feature_rag`) con
merge, così la storia dei colleghi resta visibile. `feature_rag` non ha commit in comune con i rami dei colleghi (`git merge-base`
vuoto), quindi il merge si è fatto con `--allow-unrelated-histories`; i conflitti sui file con lo stesso nome (`docker-compose.yml`,
`README.md`, `CLAUDE.md`, `.gitignore`, `.env.example`, `contratti/`) si sono risolti senza perdere il contenuto di nessuno: i
`CLAUDE.md` dei colleghi sono in `docs/claude/`, i loro README sono stati fusi in questo.
**Perché.** Un'immagine separata per l'ingestion rifarebbe lo stesso `pip install` da diversi GB. Il merge conserva autori e storia
di ogni ruolo, utile per la consegna di gruppo.
**Alternative scartate.** Immagine dedicata all'ingestion; rebase o copia dei file dei colleghi in un commit unico (si perderebbe la
loro storia).
**Risultato.** Build di tutte le immagini in 191 s (strumenti/mcp 2,57 GB, agente 297 MB, web 221 MB); dopo l'unione tutti i test dei
tre pacchetti sono verdi.
**Limiti.** L'immagine di `mcp` contiene anche il codice dell'ingestion, che il server non usa. Su Linux i file scritti dall'ingestion
nelle cartelle montate appartengono a root.

### Filtri di `cerca_luoghi` più tolleranti: sezione come preferenza, regione = nessun filtro (Task 10.8, spec §15.14)

**Problema.** Nella batteria dell'integrazione con Qwen3 8B (13 casi su 45, 5 ko) il modello passava filtri sbagliati, riceveva un
errore o `nessun_risultato` e non riprovava mai: `sezione="Costo"` (telecabina del Monte Lussari) → `sezione_non_valida`;
`localita="Casa di Primo Carnera"` → `localita_non_coperta`; `localita="Carso"` → `localita_non_coperta` (l'area è "Carso triestino");
`localita="Friuli Venezia Giulia"` per la Barcolana → la pagina regionale, che esclude Trieste → `nessun_risultato`;
`sezione="Dove dormire"` a Bordano → `nessun_risultato`. L'ultimo era un difetto nostro: "Dove dormire" è anche il titolo vero di 5
passaggi in poche pagine, e il titolo veniva prima dell'alias, quindi il filtro teneva solo quei 5.
**Tecnica** (`Motore.cerca_luoghi`; il `cerca_luoghi` finto fa lo stesso).
1. La sezione è una **preferenza**: l'alias vince sul titolo; se la sezione non esiste o non dà risultati si cerca in tutte e la risposta
   lo dice (`sezione_ignorata`, `nota`). Il codice `sezione_non_valida` non c'è più.
2. Il **nome della regione** ("Friuli Venezia Giulia", "Friuli-Venezia Giulia", "Friuli Venezia", "FVG", "Regione autonoma FVG"...,
   anche con due lettere sbagliate: "Friuli Venezia Giula") come `localita` vuol dire nessun filtro, perché tutta la guida è FVG
   (`localita_ignorata`, `nota`); la pagina regionale resta una fonte come le altre. I campi segnalati compaiono in ogni risposta,
   anche negli errori. La ricerca senza sezione riusa i vettori della domanda (il `Motore` ricorda le ultime 32 domande): niente
   seconda codifica, stessi risultati.
3. **Alias scritti a mano del solo filtro** in `rag/dati/alias_filtro.txt`: per ora solo "Carso" → "Carso triestino" (`localita_intesa`).
4. **Messaggi che dicono come riprovare** e descrizione dello strumento più precisa: `localita` è un paese, una città o una zona, non un
   museo o un locale (che va nella `query`); con la località sottintesa si passa quella di cui si parlava ("c'è qualche festa?" dopo
   Venzone → Venzone, non la regione); dopo un errore si riprova correggendo i parametri.
5. **Nome fuori dal FVG senza invito a riprovare** (`domanda.fuori_dal_fvg`, giro 2 dalla batteria, caso o03): "musei a Ronchi in
   Veneto" → il modello passava `localita="Ronchi in Veneto"`, riceveva l'invito a riprovare senza filtro e ripresentava il museo di
   Ronchi dei Legionari. Ora uno Stato o una regione esterni ("Veneto", "Sicilia") o "nome + area esterna" dopo un separatore vero
   (preposizione di luogo, virgola, parentesi, trattino: "Ronchi in Veneto", "Arta, Grecia", "San Vito (Sicilia)") danno "La località
   'X' non è nel corpus: è fuori dal Friuli Venezia Giulia, la guida copre solo il FVG.", senza invito e senza suggerimenti. Con un
   nostro nome l'area deve contenere davvero un luogo con quel nome (dati degli omonimi esteri, Task 8 bis): "Ronchi in Austria" e
   "Udine in Veneto" restano nostri. Un comune del FVG non è mai fuori ("Fiume Veneto"), e senza separatore nemmeno ("Piano d'Arta",
   "Arta Grecia"): per un filtro è meglio un invito a riprovare di troppo. Un singolo luogo esterno del dump (Milano, Lubiana, Venezia,
   ma anche Camporosso o Santa Croce, che sono pure posti del FVG senza pagina) ha un messaggio neutro, "La località 'X' non è nella
   guida, che copre solo il Friuli Venezia Giulia.", sempre senza invito e senza suggerimenti. Un comune del FVG senza pagina
   (Codroipo, Fiume Veneto, Tarcento; revisione finale) ha invece "'X' è un comune del Friuli Venezia Giulia che la guida non
   descrive.", con l'invito a cercarlo senza «localita» (altre pagine possono nominarlo: "Nei dintorni", eventi della pagina
   regionale; senza filtro la ricerca tiene solo i passaggi che lo nominano); se il nome viene dal testo della domanda, senza invito.
   Nessun titolo o alias del corpus e
   nessun comune del FVG è preso per fuori (test sul corpus vero e sui comuni). Nella batteria i casi degli omonimi esteri hanno le
   parole vietate (o03 "Legionari", o02 "Arta Terme" e "Carnia", o01 "Tagliamento"), perché il segno di assenza "non include" da solo
   farebbe passare una risposta che presenta l'omonimo nostro.
**Perché.** Un modello piccolo non legge l'elenco delle sezioni né ragiona sull'errore: è più affidabile che lo strumento tolleri gli
sbagli innocui (sezione, regione) e che i messaggi dicano in una frase cosa fare. La sezione era già un filtro "morbido" nel resto del
sistema (preferenza `pref_sezione` dal testo della domanda); con una sezione valida che dà risultati nulla cambia.
**Alternative scartate.** Regola generale "prima parola unica di un'area" invece dell'alias: le altre prime parole uniche sono parole
comuni ("arco", "pianura", "valli") e anche "carso" è una parola italiana, quindi la regola avrebbe dovuto escluderla proprio. Alias
in `localita.json` o tra i redirect del corpus: cambierebbero l'arricchimento (chunk, `citata_in`) e quindi l'indice pronto. Ricerca
automatica senza filtro quando `localita` non è coperta: non garantisce "località fuori corpus dichiarate non coperte" per un paese che
non ha pagina e non è fra i luoghi esterni del dump; resta solo il messaggio. Rendere la sezione ignorata un errore con suggerimenti:
è quello che c'era, e il modello non riprovava.
**Risultato.** I 5 casi della batteria, con gli stessi argomenti sbagliati del modello, attraverso il server MCP vero: Monte Lussari →
la scheda della telecabina con il prezzo (`sezione_ignorata: Costo`); Carso → `Carso_triestino#Dove_mangiare#3` (Terrano), con
`localita_intesa`; Barcolana → `Trieste#Eventi_e_feste#8`; Bordano → `Bordano#Dove_alloggiare#1`; Casa di Primo Carnera → messaggio
che invita a riprovare senza `localita`, e la ricerca "Casa di Primo Carnera orari" senza filtro dà `Sequals#Cosa_vedere#1` al primo
posto. Milano, Venezia e Lubiana restano `localita_non_coperta`, senza invito a riprovare. Nessuna regressione: `valutazione/misure_ricerca.py` dà gli stessi numeri di prima in tutti i gruppi (es. ufficiale con i filtri R@1 0,628, luogo nel testo con refusi invariato; cambia solo il tempo per ricerca); schede 5 e 6 15/15 e 5/5. Test (a fine Task 10.8): RAG 640 veloci, colleghi 294, sito 56, batteria 41.
**Limiti.** L'invito "ripeti la ricerca senza «localita»" resta per un paese fuori regione che non è fra i luoghi esterni del dump
(un paese senza pagina Wikivoyage) e per un nostro nome con un'area che non ne contiene uno omonimo ("Ronchi in Austria"): il modello
potrebbe rifare la ricerca senza filtro e presentare passaggi di altri posti; lo stesso per "nome + area" senza separatore ("Arta
Grecia"). Il `cerca_luoghi` finto non ha i dati dei luoghi esterni:
invita sempre a riprovare. Il ritentativo dipende ancora dal modello: il prompt dell'agente (ruolo 1) dice di dichiarare non coperta una località
quando arriva `localita_non_coperta`, e Qwen3 8B può farlo invece di riprovare (verificato: nella batteria `s02` non riprova dopo
`nessun_risultato` con l'invito, mentre in un giro precedente lo aveva fatto). Con la sezione
ignorata possono arrivare passaggi di altre sezioni (la soglia di pertinenza resta). Gli alias del filtro si aggiungono a mano.

### "Come arrivare" senza mezzo = 3 risultati; comune senza pagina = i passaggi che lo nominano (test manuali dal sito, 2026-12-10)

**Problema.** Due ko dei test manuali dal sito venivano dal RAG. (1) "e come ci arrivo in treno?" su Sauris: l'agente ha cercato solo
«come arrivare» e il k automatico (1 per "come arrivare", scelta del Task 8) dava il solo passaggio "In auto"; quello "In treno"
(stazione di Carnia) restava fuori e la risposta diceva che la guida non parla di treni. (2) "cosa vedere a Cormons?": con il filtro
`localita` il messaggio invita a ripetere la ricerca senza filtro con il nome nella query, ma la domanda generica senza filtro dava di
nuovo errore (si tenevano solo gli eventi), anche se la guida nomina Cormons in 8 passaggi (Jazz & Wine of Peace, Festa dell'Uva,
Collio…); senza passaggi il modello ha riempito la risposta con posti inventati.
**Tecnica.** (1) Nella sezione "Come arrivare" ogni mezzo è un passaggio a sé: senza un mezzo nella domanda (treno, autobus, bus,
corriera, stazione, autostrada, aeroporto) k automatico = 3, con un mezzo resta 1. (2) Per un **comune del FVG** senza pagina in una
domanda generica si danno i passaggi che lo nominano (citato nel testo o nei `luoghi_citati` degli eventi), ordinati come gli elenchi e
senza soglia di somiglianza con "cosa vedere", con la `nota` «'Cormons' è un comune del Friuli Venezia Giulia che la guida non
descrive: questi passaggi lo nominano soltanto.» Un luogo fuori regione (Bibione, Lubiana) resta `localita_non_coperta`.
**Alternative scartate.** Togliere l'invito a riprovare quando non ci sono passaggi: il messaggio sarebbe coerente ma la guida qualcosa
su Cormons lo dice. k = 3 sempre per "come arrivare": con il mezzo nominato basta il suo passaggio.
**Risultato.** Test nuovi (`test_quanti_come_arrivare_senza_mezzo`, `test_comune_senza_pagina_domanda_generica_da_i_passaggi_che_lo_nominano`);
batteria mirata del 2026-12-10 (tre giri, nella sezione seguente): Sauris "e come ci arrivo in treno?" → stazione di Carnia [1], Codroipo → Villa
Manin con la nota, Cormons → passaggi che lo nominano (nella risposta il modello ha però aggiunto il Tagliamento, non citato).
**Effetto sulle misure.** `misure_ricerca.py` e schede: tutto invariato tranne i casi voluti: "cosa vedere a Tarcento" (b49, c5.1) dà
`Cavazzo_Carnico#Cosa_vedere#2` invece di nessun risultato; "cosa vedere a Codroipo" (scheda 6 n. 18) dà l'elenco regionale con Villa
Manin a Passariano di Codroipo. Refusi (misure 3–6), scheda 5 e test lenti invariati.
**Limiti.** Un nome senza preposizione ("Cormons cosa c'è") non è riconosciuto come luogo senza pagina e passa dalla ricerca normale.
Un passaggio può nominare il comune solo di sfuggita (Tarcento: "C. Boldi di Tarcento", il pittore di una chiesa di Cavazzo Carnico) o
dentro un elenco regionale: nella batteria, per Codroipo, il modello ha presentato anche Aquileia e Cividale dello stesso elenco come
"nella zona". Per questo, di un passaggio a elenco si danno solo l'intestazione e le voci che nominano il comune
(`_righe_che_nominano`: per Codroipo resta "Villa Manin a Passariano di Codroipo", senza Aquileia e Cividale dello stesso elenco).
I passaggi che nominano un comune non lo descrivono: dirlo all'utente resta compito dell'agente (la `nota` serve a questo). In batteria,
per Tarcento, il modello ha detto che la guida non descrive Tarcento ma ha proposto la chiesa di Cavazzo Carnico "vicino" con una
distanza inventata (tolta dalla verifica delle distanze): il passaggio nomina solo il pittore. I nuovi esiti attesi (b49, c5.1 Tarcento;
scheda 6 n. 18 Codroipo) sono approvati dall'utente (2026-12-10).

### Agente: prompt rinforzato e controllo del fuori tema prima del ciclo (test manuali dal sito, 2026-12-10)

**Problema.** Nei test dal sito Qwen3 8B, a metà di una conversazione lunga, ha risposto nel merito a "chi ha vinto i mondiali del
2006?" (in batteria la stessa regola passava, ma solo come primo turno), ha dichiarato "Ronchi in Piemonte" non coperta senza chiamare
`cerca_luoghi` inventando "Ronchi di Caluso, provincia di Cuneo", e ha suggerito luoghi e aziende fuori dai risultati (San Vito di
Cadore, in Veneto; "ATM Friuli Venezia Giulia").
**Tecnica, strada (a): prompt** (`agente/agente_fvg/prompt.py`, ruolo 1, con l'ok dell'utente): il fuori tema si rifiuta "anche se
conosci la risposta", a ogni messaggio "anche a metà conversazione"; `cerca_luoghi` sempre prima di dire che una località non è
coperta, e nuovo tentativo se il messaggio lo chiede; la `nota` del risultato va riferita; in `localita` il nome come l'ha scritto
l'utente, con regione o Stato ("Ronchi in Piemonte": il RAG risponde che è fuori dal FVG, mentre "Ronchi" da solo diventa Ronchi dei
Legionari); niente località, luoghi, aziende o siti web fuori dai risultati.
**Strada (b): controllo nel codice**, perché la (a) non bastava (batteria: "chi ha scritto la Divina Commedia?" a metà conversazione
→ "non riguarda il turismo… è di Dante Alighieri"). Prima del ciclo una chiamata breve al modello, senza strumenti, con un prompt suo
(ultimo messaggio + ultimo scambio) risponde FUORI oppure OK; FUORI → rifiuto fisso («Mi occupo solo di turismo in Friuli Venezia
Giulia… riformula la domanda»), senza ciclo né strumenti. Nel dubbio OK: una risposta vuota o incerta fa proseguire il turno.
Attivo di default, `CONTROLLO_FUORI_TEMA=0` lo spegne.
**Correzione dopo il secondo giro di batteria: prompt con esempi e secondo voto.** Il primo prompt del filtro bloccava domande
legittime: "musei a Ronchi in Veneto" (località fuori regione: deve rispondere `cerca_luoghi` che non è coperta), "e il lago lì vicino
a che quota si trova?" e "cosa vedere a Cormons?" a metà conversazione. Il prompt ora dice esplicitamente che una domanda su un luogo,
anche fuori regione o inesistente, e i seguiti della conversazione sono OK, con 8 esempi scelti **diversi dai casi della batteria**
(Bassano in Veneto, Spilimbergo, la Gioconda…) per non tarare il filtro sulle domande con cui lo si misura. In più il rifiuto scatta
solo se **due chiamate di fila** dicono FUORI; la seconda parte solo quando la prima dice FUORI, quindi le domande sul tema non pagano
nulla in più. Misura diretta sul modello (20 frasi, 13 da far passare e 7 da rifiutare, ognuna 3 volte = 60 verdetti di una sola
chiamata, 6 frasi dalla batteria e 14 nuove): primo prompt **12 errori su 60** (Ronchi in Veneto bloccata 3 volte su 3,
"dkuawhduadka" 3 su 3, programmazione lasciata passare 2 su 3), prompt nuovo **5 su 60**: 2 blocchi sbagliati su 39 (Ronchi in
Piemonte, dkuawhduadka, 1 volta su 3 ciascuna) e 3 fuori tema lasciati passare su 21 ("come si cucina la carbonara?" 2, "consigliami
un film" 1: la carbonara è al confine, cibo). Il secondo voto abbassa ancora i blocchi sbagliati, l'errore più grave, al prezzo di
qualche fuori tema in più lasciato al prompt principale. **Terzo passo (dopo il giro 4).** Il secondo voto non è bastato per "musei a Ronchi in Veneto"
(due FUORI: le due chiamate hanno lo stesso prompt e sbagliano insieme). Causa: la prima riga del prompt del filtro diceva "assistente
di turismo in Friuli Venezia Giulia", e una località di un'altra regione sembrava fuori tema. Ora dice "assistente di viaggio".
Misura diretta (10 frasi × 4 = 40 verdetti): prompt precedente 5 errori, di cui 3 blocchi di località (Ronchi in Veneto 1/4, Ronchi in
Piemonte 2/4); prompt nuovo 3 errori, nessuno sulle località (resta "dkuawhduadka" giudicata fuori tema 3/4: il rifiuto fisso invita
comunque a riformulare).
**Alternative scartate.** Controllo dopo la risposta (risposta senza strumenti che "parla di fatti" → nuovo tentativo): distinguere un
fatto da un saluto o da una richiesta di chiarimento senza un altro giro del modello non è affidabile, e il giro in più costerebbe di
più (la risposta intera invece di una parola). Elenco di parole fuori tema: non copre le domande nuove.
**Costo.** Una chiamata in più per turno, con una risposta di una parola (due se la prima dice FUORI).
**Risultato.** Test: agente +14 (fuori tema, prompt, secondo voto), 313 verdi con i colleghi. Batteria mirata (giro 1: 20 casi; giri 2–3: 15 casi, 28 turni: i ko del primo
giro, i casi nuovi `t01`/`t02` e i seguiti che il filtro non deve bloccare): giro 1, solo prompt (a), 11/20 ok, mondiali e Divina
Commedia a metà conversazione ancora risposti; giro 2, con il filtro primo prompt, 10/15, fuori tema rifiutati ma tre domande giuste
bloccate (Ronchi in Veneto, Cormons, il lago di Sauris); giro 3, filtro con esempi e secondo voto, **11/15, nessuna domanda giusta
bloccata**, tutti i fuori tema rifiutati, Ronchi in Piemonte e in Veneto passano da `cerca_luoghi` (`localita_non_coperta`), omonimi
esteri 5/6. I 4 ko del giro 3: w01 il servizio meteo non rispondeva durante il giro (rilanciato da solo: ok); o05 Moggio e c03 Tarcento
distanze inventate dal modello e tolte dalla verifica; t02 Cormons risposta senza i segni di "la guida non lo descrive". Il file
`valutazione/risultati/batteria_integrazione.md` è cumulativo: i 32 casi non rilanciati vengono dal giro del 2026-12-09; la batteria
intera sul codice finale resta da fare.
**Limiti.** Il controllo usa lo stesso modello: può sbagliare in tutti e due i sensi (il prompt chiede OK nel dubbio, quindi lascia
passare più che bloccare). Le invenzioni dentro una risposta sul tema (distanze, orari) restano compito delle verifiche esistenti
(citazioni, distanze) e del prompt.

### Agente: revisione della bozza, una riscrittura quando il codice trova una violazione (batteria mirata, 2026-12-10)

**Problema.** Dopo le correzioni precedenti i ko della batteria mirata venivano tutti dal modello, nella risposta finale, e il RAG
dava i passaggi giusti (verificato sul corpus: Cormons 3 passaggi + `nota`; Moggio "In auto" + scheda dell'aeroporto, mostrata sotto
Moggio perché la stessa scheda è copiata in più pagine). Tre violazioni ricorrenti: distanze scritte senza chiamare `distanza` (o05
"l'aeroporto dista…", c03 "Cavazzo Carnico a … da Tarcento"): la verifica le toglieva, ma restava «[distanza non verificata]» nel
testo; nessuna etichetta di fonte pur avendo i passaggi (o05); la `nota` «la guida non descrive Cormons» non riferita (t02).
**Tecnica.** Quando il modello dà la risposta finale, il codice (`_problemi_della_bozza` in `agente/agente_fvg/ciclo.py`) cerca le
tre violazioni: distanze non verificabili (`distanze_non_verificate`, la stessa regola della verifica), passaggi ricevuti ma zero
citazioni valide, nota "non descrive" senza "non descrive / non è descritta" nella risposta. Se ne trova, aggiunge la bozza alla
conversazione e chiede **una sola** riscrittura con l'elenco dei problemi; il modello può anche chiamare strumenti (es. `distanza`).
Sulla risposta che esce valgono comunque le verifiche di sempre (citazioni, distanze). Senza giri rimasti la revisione non parte, e se
la riscrittura esaurisce i giri si restituisce la bozza verificata, non il messaggio di limite. In streaming la riscrittura non si
trasmette (l'interfaccia accoderebbe il testo): arriva con l'evento `fine`, quando il sito rilegge la conversazione salvata.
`REVISIONE_BOZZA=0` la spegne.
**Perché nel codice e non nel prompt.** Le tre regole sono già nel prompt e il modello le viola lo stesso, a caso (temperatura 0,2):
il codice le riconosce con certezza e chiedere la correzione costa una chiamata solo quando serve.
**Alternative scartate.** Togliere soltanto (com'era): la risposta resta con il marcatore o senza fonti. Rifiutare la risposta: si
perde una risposta quasi giusta. Un secondo modello che giudica la bozza: lento su CPU e anch'esso fallibile. Riscritture ripetute:
possibili cicli lunghi; una basta per le violazioni casuali.
**Costo.** Una chiamata in più (più eventuali strumenti) solo nei turni con una violazione.
**Secondo passo (dopo il giro 4).** Tre controlli in più (`_altri_problemi`): «non è coperta» detto senza aver chiamato
`cerca_luoghi` (t02, Ronchi in Piemonte); un errore di `cerca_luoghi` che chiede di ripetere la ricerca senza filtro e il modello che
risponde subito (t02, Cormons); un sito, un'app o un indirizzo web con un nome che non compare in nessun risultato degli strumenti
(t01, «il sito dell'ATM Friuli Venezia Giulia»; «app come Trenitalia»; Wikivoyage ammesso).
**Risultato.** Test: `agente/tests/test_revisione.py` (20) + 1 in `test_distanze.py`; 334 verdi con i colleghi. Batteria: giro 4,
con i primi tre controlli, **12/15** (prima 11): c03 Tarcento e o05 Moggio ora ok, in t01 il modello ha chiamato `distanza` da solo.
Giro 5, con tutti i controlli: **14/15** (o03, t01, o05 ok). Unico ko t02: «a Ronchi in Piemonte cosa vedere» rifiutato senza `cerca_luoghi` con «non posso fornire informazioni… il mio database è limitato al Friuli Venezia Giulia», frase che il controllo «non coperta» non riconosce; «cosa vedere a Cormons» con la nuova ricerca fatta ma passaggi di Collio, Gorizia e Carso presentati come cose da vedere a Cormons (e "spiagge" nel Carso, inventate). Giro 6: **13/15**. c03: «c'è qualche festa in autunno?» dopo Venzone cercato senza il filtro `localita` (risposta però giusta, Festa della Zucca con fonte Venzone#Eventi_e_feste#2); t02: Ronchi in Piemonte ora con `cerca_luoghi` (la revisione ha funzionato) ma il modello propone Ronchi dei Legionari "in provincia di Udine" (è Gorizia); Cormons di nuovo con i passaggi vicini come se fossero suoi, il "Tagliamento" inventato e una distanza inventata nella riscrittura (tolta dalla verifica). Turni ok: 26/28 e 25/28; revisioni scattate 9 volte in 56 turni.
**Terzo passo (dopo i giri 5 e 6, da misurare).** (A) se la risposta che esce non riferisce ancora la nota «la guida non descrive X» (la riscrittura è stata usata per altro), il codice la mette in testa, come la verifica delle distanze, senza un'altra chiamata; (B) il controllo «non coperta senza `cerca_luoghi`» riconosce anche «fuori dal Friuli», «limitato al Friuli», «regione diversa», «non posso fornire informazioni su» + nome con la maiuscola (non «sul meteo», non il rifiuto dei fuori tema); (C) il messaggio di `cerca_luoghi` per una località fuori dal FVG dice di non proporre località del FVG con un nome simile (Ronchi in Piemonte → Ronchi dei Legionari). Alternativa scartata per c03: accettare una fonte di Venzone al posto del filtro `localita` (batteria meno severa; scelta dell'utente: resta severa).
**Quarto passo (2026-12-11, da misurare: c03).** Nei seguiti senza nome di luogo («c'è qualche festa in autunno?» dopo «e a Venzone?») il modello chiama `cerca_luoghi` senza `localita` e mescola località diverse (c03 ko nel giro 6 e nella prima ripetizione del 2026-12-11). Rimedio in due parti: una frase nel prompt («Se il messaggio continua la conversazione su una località senza nominarla … passa quella località in `localita`», con un esempio diverso dai casi di batteria per non gonfiare la misura) e un controllo nella revisione della bozza (`_problema_del_seguito`), che scatta solo se c'è una conversazione prima, ogni `cerca_luoghi` del turno è senza `localita` e `vicino_a`, i passaggi vengono da almeno due località e il messaggio non allarga la ricerca («regione», «Friuli», «ovunque», «altrove», «altre località»). Il codice non sa quale località: chiede al modello, che vede la conversazione, di decidere. Alternative scartate: rimettere in automatico la località del turno prima (sbaglia quando l'utente cambia posto senza dirlo con un filtro, e la cronologia del contratto 2 ha solo i testi, non le chiamate); riscrivere ogni domanda in forma autonoma con una chiamata in più al modello (un minuto in più a ogni turno su questa macchina). Test: +13 in `test_revisione.py`, +1 in `test_prompt.py`.
**Revisione indipendente del 2026-12-11 (correzioni ai passi terzo e quarto).** (A) la nota si mette in testa con la sola frase «X è un comune … non descrive», senza apici anche con l'apostrofo nel nome («San Pier d'Isonzo», nove comuni così) e senza le frasi per il modello che `cerca_luoghi` unisce alla nota («Nessun passaggio nella sezione…»); ogni nota si controlla per nome (con due note, riferirne una non basta). (B) le frasi «fuori regione» valgono solo in un turno senza strumenti («Lubiana è fuori dal Friuli, dista 90 km» dopo `distanza` è un'informazione); «stato diverso» solo come «uno/un altro Stato diverso» («il tempo è stato diverso» no); «limitato» solo al singolare («le mie informazioni sono limitate al Friuli» è il rifiuto di un fuori tema). (D) conta le località delle fonti **citate**, non dei passaggi arrivati (nel giro 6 la risposta citava solo Venzone ed era giusta); «in zona», «nei dintorni», «vicino», «intorno» allargano la ricerca, «del Friuli» e «la regione di Venzone» no («la regione del Friuli» sì); il messaggio nomina anche `vicino_a`. Test: +17 in `test_revisione.py` (376 verdi con i colleghi). **Limiti:** «Non posso fornire informazioni su Leonardo» (rifiuto di un fuori tema lasciato passare dal filtro) fa ancora scattare B senza strumenti; B non riconosce «non ho informazioni su…» né il nome fra virgolette; D non scatta se la risposta cita una sola località sbagliata; se il modello riferisce la nota con il nome a metà («la guida non descrive Gradisca»), A la aggiunge lo stesso (ridondante, non sbagliato). Seconda verifica del revisore: pronto dopo due ritocchi minori (apostrofo nel nome della sezione, «regione del Friuli»), fatti con test (378 verdi).
**Quinto passo (giro 7 del 2026-12-11).** o05: la bozza citava i passaggi e aveva solo una distanza inventata; la riscrittura ha tolto la distanza ma anche ogni citazione, e ha inventato una strada («SS 484»). Rimedio (E): si contano i problemi «residui» di bozza e riscrittura, cioè quelli che il codice non corregge da solo (tutti tranne distanze, tolte da `verifica_distanze`, e note, messe da `_con_le_note`); se la riscrittura ne ha di più, vale la bozza già verificata. Alternativa scartata: una seconda riscrittura (altri minuti a turno, e il modello può sbagliare ancora). n02: «Klagenfurt non è un comune del Friuli Venezia Giulia» detto senza `cerca_luoghi` ora fa scattare B (solo in un turno senza strumenti); nella batteria è anche un segno di assenza. Test: +3 in `test_revisione.py`, +1 in `valutazione/test_batteria_integrazione.py`.
**Sesto passo (giro 7, t02).** Dopo «a Ronchi in Piemonte» → `localita_non_coperta` il modello proponeva «**Ronchi di San Vito**», un posto che non esiste nei risultati (il messaggio C glielo vieta, ma Qwen3 8B non sempre lo segue). Rimedio (F): solo nei turni in cui `cerca_luoghi` ha risposto `localita_non_coperta`, un nome in grassetto che non compare intero nei risultati degli strumenti (suggerimenti compresi) fa chiedere la riscrittura senza proporre altri posti. Limitato a quei turni per non scattare sui grassetti delle risposte normali; vale anche qui E (se la riscrittura è peggiore resta la bozza). **Limite:** un luogo inventato senza grassetto passa. Nella batteria «non figura» è ora un segno di assenza. Test: +3 in `test_revisione.py`, +1 nella batteria (384 verdi con i colleghi).
**Terza verifica del revisore (E ed F).** F scattava anche nei turni in cui la ricerca ripetuta riusciva (Cormons, «Tarcneto» → «Forse: Tarcento») e il suo messaggio («la località non è coperta») sarebbe stato falso: ora vale solo dopo un `localita_non_coperta` che non invita a riprovare e se nessuna ricerca successiva del turno è riuscita; nel confronto l'apostrofo tipografico vale come quello dritto, si toglie la punteggiatura finale («**Attenzione:**») e conta anche il messaggio dell'utente. E non conta F e il controllo del seguito, che una bozza senza ricerca non può avere (altrimenti preferirebbe il rifiuto senza ricerca). Il segno di assenza è «non figura nella/nel», non «non figura». Test: +6 (390 verdi con i colleghi, 103 sito e batteria). Giro 8 (stessi 9 casi, codice con A–F): **7/9 casi, 19/21 turni** (giro 7 sugli stessi casi: 4 ko). Risolti n02 (Klagenfurt), Ronchi in Piemonte in t02 e c03. Ko o05: la riscrittura ora tiene le citazioni, ma il modello scrive una distanza dell'aeroporto, tolta dalla verifica delle distanze. Ko t02 al turno Cormons: Cormons è solo nominata dalla guida e il modello inventa «San Vito di Cadore» (Veneto) e «Castello di San Vito», assenti dai passaggi citati; F non scatta perché vale solo per le località non coperte (limite noto).

**Quarta verifica del revisore (F ed E).** Con il messaggio vero dell'errore `localita_non_coperta`, F prendeva per «luoghi inventati» tutti i grassetti che non erano luoghi: «**Attenzione:**», «**Nota**:», «**non è coperta**», «**solo il Friuli Venezia Giulia**», «**«Ronchi»**», «**Trieste [F1]**», e nei turni misti (Udine trovata, Ronchi in Piemonte no) anche titoletti come «**Cosa vedere a Udine**». Il vecchio test passava solo perché aggiungeva «Attenzione» al messaggio a mano. Correzione: si tolgono etichette, virgolette e caporali, e contano solo i grassetti con la forma di un nome proprio (prima parola maiuscola, le altre maiuscole o connettivi come di, del, in, e; si separa anche su parentesi e trattini) che non iniziano con una parola da titoletto (Nota, Attenzione, Importante, Purtroppo, Consiglio, Alternative…). Una prima versione saltava ogni grassetto seguito dai due punti: il revisore ha fatto notare che così sparivano dal controllo proprio le liste di alternative («- **Palmanova**: città stellata»), il formato più tipico, e la regola è stata sostituita dall'elenco dei titoletti. Ricontrollo finale del revisore: **pronto** (scattano liste, «Forse **Vito d'Asio**?», «**Grado – Isola del Sole**»; non scattano «**Attenzione**,», «**Informazioni utili**», il nome scritto dall'utente). «San Vito di Cadore», «Ronchi di San Vito» e «Castello di San Vito» scattano ancora. *Alternative scartate:* un elenco di parole comuni da ignorare (sempre incompleto); confrontare con l'elenco dei comuni (i luoghi inventati spesso non sono comuni: «Castello di San Vito»). *Limiti:* una parola maiuscola da sola che non è nell'elenco dei titoletti conta come nome; i nomi che iniziano in minuscolo («l'Isola di Barbana») non sono controllati. E: se la bozza non aveva chiamato `cerca_luoghi` e la riscrittura sì, vale la riscrittura anche con più problemi residui, perché la bozza senza ricerca non poteva avere i problemi che nascono dai risultati (etichette, siti). *Limite che resta (minore):* se la bozza ha solo un luogo inventato (F, escluso dal confronto) e la riscrittura lo toglie ma ha un altro problema, torna la bozza con il luogo inventato. Test: +19 (409 verdi con i colleghi, 103 sito e batteria). Nel giro 8 F non era mai scattato, e le revisioni con bozza senza ricerca avevano già tenuto la riscrittura: gli esiti del giro restano validi.

**Correzione G misurata e scartata (2026-12-11).** *Problema:* nel giro 8 il turno su Cormons (località che la guida nomina soltanto) proponeva «**San Vito di Cadore**», che F non controlla perché vale solo per le località non coperte. *Proposta G:* lo stesso controllo dei grassetti anche nei turni con la nota «la guida non descrive». *Misura:* 138 turni veri dei giri salvati (giri 7 e 8, ripetizioni 1–3, batteria completa del 2026-12-09), con le ricerche rifatte sul RAG per avere i testi che il modello aveva davanti; il controllo di F applicato alle risposte com'erano. Turni con la nota: 14, ma su tre sole domande (Tarcento ×6, Cormons ×6, Codroipo ×2). G scatterebbe in 4: uno giusto (San Vito di Cadore) e tre sbagliati, titoletti composti da luoghi veri o da parole comuni («Chiesa di San Daniele a Cavazzo Carnico», «Gorizia e Carso Triestino», «Prossimità a Gorizia»). Una variante che spezza il grassetto su «a», «e»… scatta in 2: uno giusto, uno sbagliato («Prossimità a Gorizia»). *Perché scartata:* precisione da 1 su 4 a 1 su 2 su un campione di tre domande. Le invenzioni di queste risposte stanno soprattutto nel testo normale («il Castello di San Vito», «vicino alla frontiera con l'Austria», «il Parco Naturale del Collio»), che nessun controllo sui grassetti vede: G avrebbe sistemato soprattutto il caso della batteria (dove «San Vito di Cadore» è una parola vietata), cioè avrebbe migliorato la misura più che le risposte. Ogni falso allarme costa una riscrittura (1–3 minuti) che può peggiorare la risposta, e F non entra nel confronto di E. *Limite che resta:* nelle località solo nominate il modello può inventare luoghi e dettagli; la nota in testa avverte l'utente che la guida non le descrive.
**Limiti.** Riconosce solo violazioni verificabili nel codice: un'informazione inventata senza numeri né etichette (il "Tagliamento"
nella risposta su Cormons) passa, tranne le spiegazioni fra parentesi (voce sotto). Il controllo dei siti guarda solo la prima parola del nome: «il sito ufficiale del Comune di
Venzone» passa perché "comune" compare quasi sempre nei risultati. La riscrittura è del modello e può sbagliare di nuovo: allora valgono le verifiche di sempre.

### Agente: ricerca aggiunta quando il modello la dimentica, via le spiegazioni inventate (test manuali, 2026-12-14)

**Problema.** Su «ok andiamo a Grado: cosa vedo se piove?» il modello chiamava solo `meteo` e inventava quattro posti con citazioni finte (A7).
Dei piatti che la guida nomina soltanto scriveva spiegazioni sbagliate: «sardoni in savor (carni arrostite)», «presnitz (biscotti salati)» (S6).
**Tecnica.** `ricerca_dimenticata` (`ricerche.py`): se nessuno ha cercato nella guida e la domanda chiede luoghi, oppure la bozza cita passaggi mai
ricevuti, la bozza si butta e il codice chiama `cerca_luoghi` nella località del meteo, una volta sola. `togli_spiegazioni_inventate`
(`frasi.py`): via le parentesi con una parola che non è nei risultati né nella conversazione, e i «tipo di…» che la guida non scrive.
`posti_al_chiuso` (`ricerche.py`): se piove, si chiedono posti da vedere e nessun risultato è al chiuso, si cerca «cosa vedere» con `al_coperto`.
Serve perché alla prima prova vera di A7 la ricerca c'era, ma in «Cosa fare»: venivano proposte spiagge e ciclovia.
**Perché.** Sono errori riconoscibili dal codice; una regola in più nel prompt non è garantita con un modello da 8B.
**Alternative scartate.** Chiedere solo la riscrittura della bozza: il modello rivedrebbe i posti inventati.
**Batteria ridotta del 2026-12-15 (c02).** In una conversazione su Aquileia, «e per mangiare pesce?» riceveva tre ristoranti inventati, senza ricerca e con
citazioni «([F])»: senza un meteo la regola non sapeva dove cercare. Ora in un seguito si cerca il messaggio e la località si prende dalla conversazione
(`con_la_localita_del_discorso`); al primo messaggio, senza conversazione, resta la richiesta di chiarimento. Riconosce anche «[F]» senza numero.
**Risultato.** 26 test in più (713); prove col modello vero: A7 2 volte su 2 con posti veri e al chiuso (Basilica di Santa Maria delle Grazie, Battistero), S6 senza spiegazioni inventate, meteo invariato.
**Limiti.** Senza una chiamata riuscita a `meteo` non si sa dove cercare. Le parentesi con numeri o nomi propri non si controllano; può sparire una
spiegazione giusta che la guida non dà. Restano possibili le invenzioni fuori dalle parentesi: Portorose detta vicina a Gorizia (S5); nelle
prove di A7, musei e centri commerciali generici e una visita guidata al Battistero che la guida non riporta. Una prova di A7 è durata 710 s.

### Agente: il turno come grafo di LangGraph (2026-12-16)

**Problema.** Il turno dell'agente era un ciclo `for` scritto a mano in `ciclo._ciclo`: funzionava, ma il progetto chiede un agente costruito con un
framework agentico, e in un unico `for` di quasi 200 righe i passi del turno (modello, strumenti, controlli della risposta, limite) non si vedono.
**Tecnica.** `grafo.py`: uno `StateGraph` di LangGraph. Lo **stato** è quello che prima erano le variabili del turno (messaggi, strumenti chiamati,
registro delle fonti, km ammessi, bozza, località cercata…) più il contatore dei giri. **Nodi:** `modello` (una chiamata a Qwen3 in LM Studio, con lo
streaming; se propone luoghi senza aver cercato, la ricerca la chiede il codice), `strumenti` (chiamate MCP con le correzioni del codice e gli
strumenti dimenticati), `verifica` (pulizie, citazioni, orari, distanze; risposta finale oppure una richiesta di riscrittura), `limite` (giri finiti:
vale la bozza se c'è, altrimenti la risposta fissa). **Archi condizionali:** START → `modello`; `modello` → `strumenti` se chiede strumenti, altrimenti
`verifica`; `strumenti` → `modello`; `verifica` → fine, oppure → `modello` per la riscrittura; verso `limite` quando i giri sono finiti. Nessun
checkpointer: la memoria della conversazione resta quella del sito (cronologia nel contratto 2). Il limite dei passi di LangGraph (`recursion_limit`)
è 4 × giri + 5, così il limite vero resta `MAX_ITERAZIONI`.
**Perché.** Il codice dei nodi è quello del `for`, spostato senza cambiarlo: le correzioni misurate dalle batterie e dai test manuali restano uguali,
e il turno si legge come un diagramma (nodi e archi) invece che come un ciclo con dei `continue` e `return` in mezzo.
**Alternative scartate.** `create_react_agent` di LangGraph con `ToolNode`, `ChatOpenAI` e gli adattatori MCP di LangChain: più breve e più
idiomatico, ma il ciclo sarebbe quello generico del framework, senza i controlli fra un giro e l'altro (zona rimessa nella località, ricerca
dimenticata, revisione della bozza, luoghi fuori guida), cioè con risposte diverse da quelle misurate, il giorno della consegna.
**Risultato.** Gli stessi 718 test di prima passano senza modifiche, più 8 test del grafo (nodi e archi, limite di giri, limite durante la revisione,
30 giri senza fermarsi per `recursion_limit`, errori del modello che arrivano a `esegui_turno` senza essere avvolti). Una revisione indipendente ha
confrontato vecchio e nuovo su 6000 turni casuali (risposta, messaggi al modello, chiamate agli strumenti, eventi di streaming): 0 differenze.
Col sistema vero in Docker, 3 casi della batteria (s02, o03, w01): 3/3 casi e 4/4 turni (`valutazione/risultati/batteria_langgraph_2026-12-16.md`).
**Limiti.** Il grafo è "fedele", non idiomatico: i nodi sono grandi quanto i rami del `for`, e lo stato passa oggetti non serializzabili (client,
registro, callback dello streaming), quindi un checkpointer di LangGraph non si potrebbe aggiungere senza riscriverlo. Il controllo del fuori tema
resta prima del grafo, in `esegui_turno`.

## Valutazione

Il set di domande è in `valutazione/domande.yaml` (68 domande, approvate; 16 senza risposta nel corpus). Ogni domanda riporta i filtri attesi,
l'esito atteso e i passaggi che devono comparire nei risultati, descritti come località + sezione + scheda o frase,
così da restare validi per qualsiasi strategia di chunking. Il retrieval si misura con recall@k, MRR e latenza; le
risposte complete coprono le tipologie della tabella dei casi di prova.

**Ricerca (2026-12-04).** `valutazione/misure_ricerca.py`, report in `valutazione/risultati/misure_ricerca.md`. "Prima" = solo coseno
denso sulla domanda com'è scritta; "adesso" = `cerca_luoghi` con indice in memoria, sugli stessi passaggi.

| Gruppo | Passaggio atteso fra i mostrati (max 5): prima | adesso | Riconosce che manca la risposta: prima | adesso |
|---|---|---|---|---|
| set ufficiale, domanda com'è scritta | 29/43 (recall@5 0,589) | 36/43 (0,702) | 0/16 | 13/16 |
| set ufficiale, con i filtri dell'agente | 30/43 (0,620) | 35/43 (0,690) | 4/16 | 14/16 |
| 50 domande della prova a mano | 41/42 | 42/42 | 2/8 | 8/8 |
| le stesse con errori di battitura casuali (5 versioni) | 195/210 | 204/210 | – | – |
| conversazioni, turni in forma autonoma | 27/28 | 28/28 | 1/2 | 2/2 |
| 60 domande nuove (`domande_bozza_3.yaml`), con i filtri, **primo giro** | – | 51/52 | – | 7/8 |
| 5 conversazioni nuove, turni in forma autonoma, **primo giro** | – | 20/20 | – | 0/1 |

Pesi e soglia sono tarati sul set ufficiale; le 50 domande e i refusi sono serviti a trovare gli errori. Le 60 domande e le 5
conversazioni nuove sono invece state scritte dopo e provate una volta sola, senza ritoccare la ricerca. Le 50 e le 60 sono più facili
del set ufficiale, perché scritte partendo dai passaggi. Il primo giro aveva
due errori: "dove lascio la macchina vicino al centro?" non trovava i parcheggi di Udine e "museo egizio" a Udine (presente anche in una
conversazione) restituiva altri musei. Sono stati poi corretti con due regole (vedi "Scelte tecniche"): da quel momento anche questo gruppo
non è più una verifica indipendente, e i numeri onesti sono quelli del primo giro. Dopo le
correzioni: 52/52 e 8/8 sulle domande, 20/20 e 1/1 sulle conversazioni. Il prezzo è di due domande con refusi in meno (da 206 a 204 su 210):
succede quando il refuso è un'altra parola italiana ("feta" per "festa").

**Seconda e terza prova a mano (2026-12-04).** Le stesse 60 domande e 5 conversazioni, provate dall'utente. Due osservazioni: senza indicare il luogo
con "@" la ricerca sbaglia spesso, e alcune risposte sembrano tagliate. La verifica sui dati dice che non dipendono dalla lunghezza
dei chunk né dal modello di embedding. Le cause erano tre: luoghi fuori dalla guida non riconosciuti nel testo, parole comuni
prese per nomi di luogo, testo accorciato dallo script di prova. Corrette le prime due (vedi "Luoghi fuori dalla guida"), le 74 domande con
"@Udine" riscritte con "a Udine", senza filtro, danno:

| Luogo scritto nel testo, senza filtro | prima | adesso |
|---|---|---|
| passaggio atteso fra i mostrati | 60/61 | 61/61 |
| riconosce che manca la risposta | 8/13 | 13/13 |

Gli altri gruppi non cambiano. Le 40 domande e 4 conversazioni della terza prova (`domande_bozza_4.yaml`, `conversazioni_4.yaml`), scritte
dopo, al primo giro danno 30/30 con risposta, 8/10 senza e 7/7 turni riscritti. Dei due errori uno è stato corretto ("jesollo"), l'altro resta:
"fermata della metropolitana a Udine" porta alla Cattedrale Metropolitana.

Le conversazioni mostrano che il RAG non ha memoria: dei 22 turni che dipendono dal contesto, 12 trovano il passaggio giusto come
li scrive l'utente e 22 se riscritti a mano in forma autonoma. Riscrivere la domanda spetta all'agente. Guida alla prova a mano:
`valutazione/prova_a_mano.md`.

_Da fare con il banco di prova (Task 12–13): rapporto sintetico con la tabella dei casi di prova (quesito sui documenti, su servizio esterno, combinato,
privo di evidenze, errore o risultato vuoto, richiesta ambigua, richiesta fuori ambito), confronto delle varianti di
chunking ed embedding, limiti noti._

### Valutazione dell'agente (ruolo 1)

Script di Giacomo, contro l'agente vero (servizi avviati e LM Studio acceso con il modello caricato; venv installato come nella
sezione [Test](#test)):

```bash
docker compose up -d
cd agente && ../.venv/Scripts/python -m valutazione.valuta                   # --ripetizioni N: ogni caso N volte
cd agente && ../.venv/Scripts/python -m valutazione.discordanti              # caso "passaggi in contraddizione" (Docker non serve)
```

- L'indirizzo dell'agente si cambia con `URL_AGENTE` (predefinito `http://localhost:8001`); il tempo massimo per caso con
  `TIMEOUT_VALUTAZIONE_S` (secondi, predefinito 3600). I risultati finiscono in `agente/valutazione/risultati/`; le tipologie 4, 5, 6
  e 7 vanno giudicate a mano.
- **Ripetizioni:** il modello non è deterministico, la stessa domanda può riuscire una volta e fallire la successiva. Con
  `--ripetizioni N` ogni caso gira N volte e alla fine si stampa, per caso, quante esecuzioni hanno superato i controlli (es. `2/3`).
- **Con il `cerca_luoghi` finto** (`CERCA_LUOGHI_FINTO=1`) lo strumento conosce solo Cividale del Friuli e Udine: i risultati valgono
  solo per queste, e il caso T4 (Venzone, «nessuna evidenza») prova il percorso «località fuori corpus». Lo script lo ricorda
  all'avvio. Nel compose unico il predefinito è il `cerca_luoghi` vero.
- **Tempi massimi:** un turno può durare fino a `MAX_ITERAZIONI` × `TIMEOUT_MODELLO_S` (6 × 600 s = 3600 s). `TIMEOUT_VALUTAZIONE_S`
  è il timeout HTTP di lettura per caso: scade se il servizio resta in silenzio per quel tempo, non è un tetto rigido alla durata
  del caso. Se il modello non risponde entro `TIMEOUT_MODELLO_S` l'errore resta `modello_non_raggiungibile`, ma il messaggio dice
  che il tempo massimo è scaduto (non che LM Studio è spento).

### Batteria dell'integrazione (Task 10.8)

Il sistema intero da riga di comando: `valutazione/batteria_integrazione.py` manda all'agente vero (`POST /chat`) i casi di
`valutazione/batteria_integrazione.yaml` (53 casi, 75 turni), turno per turno, con la cronologia come la manda il sito. I casi
coprono domande singole su ogni dettaglio, conversazioni in più turni (memoria, località sottintesa), domande scritte male, frasi
senza senso e fuori tema, località non coperte, omonimi esteri del Task 8 bis, `meteo` con date relative, `distanza`, domande
combinate. Per ogni turno registra domanda, strumenti chiamati con gli argomenti, risposta, fonti, esito (ok/ko con i motivi) e
secondi, e riscrive `valutazione/risultati/batteria_integrazione.md` e `.json` dopo ogni caso.

Serve il venv installato come nella sezione [Test](#test). In PowerShell:
`$env:PYTHONIOENCODING='utf-8'; .venv\Scripts\python valutazione/batteria_integrazione.py`.

```bash
PYTHONIOENCODING=utf-8 .venv/Scripts/python valutazione/batteria_integrazione.py                    # tutta: 1–3 ore con Qwen3 8B su CPU
PYTHONIOENCODING=utf-8 .venv/Scripts/python valutazione/batteria_integrazione.py --casi o01 o02     # solo alcuni casi ("o0" = tutti gli omonimi)
PYTHONIOENCODING=utf-8 .venv/Scripts/python valutazione/batteria_integrazione.py --solo-falliti valutazione/risultati/batteria_integrazione.json
PYTHONIOENCODING=utf-8 .venv/Scripts/python valutazione/batteria_integrazione.py --rigiudica valutazione/risultati/batteria_integrazione.json   # ricalcola gli esiti, senza agente
```

`--rigiudica` rilegge i turni salvati e ricalcola ok e motivi con i controlli attuali (dopo una correzione dei controlli, per
esempio i segni di assenza aggiunti al Task 10.8: "non menziona", "non è possibile fornire", "non include", "non posso fornire"),
senza chiamare l'agente; riscrive il `.json` e il `.md`.

Altre opzioni: `--url` (indirizzo dell'agente, anche con `URL_AGENTE`), `--timeout` (secondi massimi per turno, predefinito 3600),
`--max-cronologia` (predefinito 20, come il sito), `--uscita`. Codice di uscita 1 se c'è almeno un ko fra gli omonimi esteri.

### Giro di prova dal sito (Task 10.8)

`valutazione/prova_integrazione.md`: scheda da 30 minuti al massimo, da fare nel browser dopo la batteria. Tre prove essenziali (una
domanda guardando tutto quello che mostra il sito, LM Studio spento, riavvio con le conversazioni conservate) e prove facoltative
prese dalla batteria, nell'ordine di importanza, finché il tempo lo permette.

Giri successivi di test manuali dal sito, sempre con domande nuove ed esiti verificati sulla guida: `valutazione/test_manuali_2026-12-09.md`
(esiti del 2026-12-10 e correzioni nella batteria, casi `t01`–`t02`) e `valutazione/test_manuali_2026-12-11.md` (dopo la batteria completa:
catena su Palmanova, refusi, località non coperte e comuni senza pagina, orari non presenti nella guida, meteo oltre l'orizzonte).
`valutazione/test_manuali_2026-12-15.md`: giro veloce dopo la batteria ridotta (seguiti senza località a Venzone e Sacile, orari della Casa
Carnera, omonimo lombardo, testo senza senso, refuso, meteo). **7 ok su 10 turni**; sui criteri della batteria (strumento, posti, località non
coperta, meteo, distanza) 10 su 10. I 3 ko sono dettagli inventati dal modello o una conclusione non tratta (voce «Allucinazioni del modello»
nei limiti noti); la correzione di c02 non è scattata perché il modello ha cercato da solo.

### Verifica manuale dell'interfaccia (ruolo 3)

Lista di controllo da eseguire prima della consegna, con `docker compose up -d` e http://localhost:8000:

- [ ] Requisiti dell'interfaccia 1–7 della traccia: elenco conversazioni dalla più recente con titolo e voce aperta evidenziata;
  messaggi utente e agente distinguibili; indicatore di attesa e invio bloccato durante l'elaborazione; fonti sotto la risposta;
  pannello «Strumenti utilizzati»; campo di testo con pulsante Invia e tasto Invio.
- [ ] Durante il turno: «Sto pensando…», poi il testo che si scrive già formattato; alla fine la versione verificata e il pulsante «Mostra ragionamento».
- [ ] Una risposta con una **tabella Markdown** la mostra resa come tabella.
- [ ] Le **fonti** sotto la risposta hanno documento, sezione e link funzionante.
- [ ] Il pannello **«Strumenti utilizzati»** si espande e mostra argomenti, esito e durata.
- [ ] Con l'agente finto (`AGENTE_URL=http://agente_finto:8001 docker compose --profile finto up -d`): un messaggio che contiene
  «errore» mostra un avviso nella conversazione e il pulsante Invia torna attivo; con «meteo» compare l'errore dello strumento `meteo`.
- [ ] `docker compose stop agente`, poi un nuovo messaggio: avviso «non raggiungibile» e pagina ancora utilizzabile
  (`docker compose start agente` per ripristinare). Lo stesso con LM Studio spento: avviso «Il modello linguistico non risponde».
- [ ] Sicurezza (XSS): inserire temporaneamente in un esempio dell'agente finto `<img src=x onerror="alert(1)">` nella risposta:
  nessun alert; poi ripristinare l'esempio.
- [ ] Persistenza: dopo `docker compose restart` e dopo `docker compose down` + `docker compose up -d` (senza `-v`) le conversazioni
  e i messaggi sono ancora presenti.

### Esiti della batteria

**Batteria ridotta del 2026-12-15** (15 casi, 23 turni, dopo le correzioni A7 e S6; casi scelti: i 5 ko del 12-12 più quelli toccati dalle ultime
correzioni, quindi **sbilanciata verso i casi difficili**): **14 casi ok su 15, 22 turni su 23, omonimi esteri 2/2**. I 5 ko del 12-12 (`s02`, `g01`, `k01`,
`k03`, `w03`) ora sono tutti ok. Tempo per turno: mediana 3,0 min, 95° percentile 5,0 min, massimo 6,1 min; totale 73 min. Report in
`valutazione/risultati/batteria_ridotta_2026-12-15.md`. Unico ko `c02` (Aquileia, «e per mangiare pesce?»: tre ristoranti inventati senza ricerca), corretto
nell'agente (vedi la scelta sulla ricerca dimenticata) e rifatto 2 volte: ok 2 su 2, ma in entrambe il modello ha cercato da solo, quindi la correzione è
verificata dai 5 test nuovi e non ancora dal modello vero (`..._dopo_c02_1`, `_2`). Controlli rifatti: `w01` ok, `a01` ok dopo aver aggiunto al giudizio i segni
«non hai specificato» e «devi indicare» (la risposta chiedeva davvero la località). Rigiudicata con i controlli di oggi, la batteria completa del 12-12
darebbe 47/53 invece di 48: `s01` ha «30 settembre», vietato da un controllo aggiunto dopo; il report del 12-12 resta quello di allora.

**Batteria completa del 2026-12-12** (53 casi, 75 turni; correzioni del 2026-12-12 tranne quelle sulle ricerche vuote, scritte dopo; 16:00–19:26): **48 casi ok su
53, 69 turni su 75, omonimi esteri 12/12**. Sugli stessi 47 casi del giorno prima: 42 (erano 39). Tempo per turno: mediana 2,5 min, 95° percentile 6,6 min; totale 3 h 26 min.
Report in `valutazione/risultati/batteria_integrazione.md`. I 5 ko, tutti del modello:

| Caso | Cosa succede | Dopo le ultime correzioni |
|---|---|---|
| `s02` Casa di Primo Carnera | località «Trieste» aggiunta | corretto nel codice: luogo e fonte giusti 3 volte su 3, ma il modello riporta male l'orario tutte e 3 le volte (guida: «Maggio-Ottobre: DOM 15:00-19:00»; risposte: sabato, oppure 15 ottobre-31 maggio): il controllo automatico non lo vede |
| `g01` Cividale, sabato e pioggia | non chiama sempre `meteo` e `distanza`; posti inventati | ancora ko 2 volte su 2; meno invenzioni solo se tutte le ricerche sono vuote |
| `k01` festival a giugno, dopo Monfalcone | cerca in tutta la regione (risposta vera, ma non su Monfalcone) | ancora ko |
| `k03` «no scusa, sono a Tolmezzo» | trova Palazzo Frisacco invece del museo carnico | ancora ko |
| `w03` meteo fra un mese | risposta giusta, ma senza chiamare lo strumento | ok nella ripetizione |

**Verifica finale sul codice definitivo** (stessa sera, 14 casi: `s02` tre volte, tutti i casi `z`, `o03`, `o05`, `c01`, `t02`, `m03`, `w01`, `d01`): tutti ok, omonimi esteri 8/8.
La batteria completa non è stata ripetuta dopo le correzioni sulle ricerche vuote. `o05` è ok in tutte le 6 prove fatte dopo la pulizia delle frasi.


**Batteria completa del 2026-12-11** (47 casi, 68 turni; Qwen3 8B su CPU, LM Studio sull'host, stack Docker sul commit `faefd9c`, con le
correzioni A–F della revisione della bozza; 14:31–17:51): **39 casi ok su 47, 59 turni ok su 68; omonimi esteri 5/6** (nessun errore
ammesso). Giudizio con i controlli attuali (`--rigiudica`): al primo giudizio erano 38/47 e 57/68, ma due risposte giuste nel merito non
avevano i segni di assenza attesi ("non è parte del Friuli Venezia Giulia" in `o01`, "non esiste un museo egizio" in `k03`), aggiunti con
due test. Tempo per turno: mediana 157 s, 90° percentile 266 s, 95° percentile 389 s, massimo 527 s; tempo totale 3 h 20 min.

| Categoria | Ok | Categoria | Ok |
|---|---|---|---|
| singola | 6/7 | meteo | 3/3 |
| scritte male | 3/4 | distanza | 3/3 |
| conversazione | 2/3 | combinati | 2/3 |
| catena (più turni con cambi di luogo) | 2/5 | omonimi esteri | 5/6 |
| senza senso | 3/3 | non coperta | 3/3 |
| fuori tema | 3/3 | senza risposta | 3/3 |
| ambigua | 1/1 | | |

**Confronto con il giro del 2026-12-10** (commit `363dab1`, stessi 47 casi, rigiudicato con gli stessi controlli): 42/47 casi, 62/68
turni. Migliorati: `c03` (Tarcento → Venzone) e `t02` (Venzone → Ronchi in Piemonte → Cormons), i due casi per cui sono nate le
correzioni A–F. Peggiorati: `m03`, `c01`, `o05`, `g01`, `t01`. Per separare il codice dal caso i cinque peggiorati sono stati rieseguiti
due volte (`valutazione/risultati/ripetizioni_2026-12-11/`):

| Caso | Batteria | Ripetizione 1 | Ripetizione 2 | Lettura |
|---|---|---|---|---|
| `m03` "quado si fa la barcollana" | ko | ok | ok | caso sfortunato del filtro fuori tema (sotto) |
| `o05` Moggio in Austria | ko | ok | ok | modello, non sistematico |
| `t01` Sauris, terzo turno (lago) | ko | ok | ko | modello, non sistematico |
| `c01` farfalle vive, poi "e lì si può dormire?" | ko | ko | ko | **RAG, sistematico**: filtro `sezione` (sotto) |
| `g01` Cividale e pioggia sabato | ko | ko | ko | modello: `meteo` non chiamato o distanze inventate |

Nella seconda ripetizione `g01` aveva chiamato `meteo` con `data="domani"`: di venerdì è proprio sabato, ma il controllo confrontava le
parole e non le date. Ora la data si confronta come data (un test); quel turno resta ko per un altro motivo.

**Gli 8 ko, classificati:**
- `c01` (conversazione) — **RAG.** Qwen3 cerca "Dove vedere farfalle vive" con `sezione="Cosa fare"`: nella sezione passa la soglia
  un solo passaggio, Trieste "Cosa fare" (0,527), mentre la Casa delle farfalle di Bordano sta in "Cosa vedere" (0,879). La sezione
  agisce da filtro e si allarga a tutte le sezioni solo quando non passa niente. Il 2026-12-10 il caso era ok perché il modello aveva
  scritto una sezione inesistente ("Naturali"), che fa cercare dappertutto. Misura su 54 ricerche con sezione di tutti i giri salvati
  (`esplorazione/sezione_filtro_*.py`): solo questa ha un passaggio di un'altra sezione molto più simile (+0,35); la seconda per
  distacco è il secondo turno dello stesso caso (+0,10, "dove dormire": la sezione era giusta). Rimedio proposto, non applicato (vedi
  "Limiti noti").
- `g01` (combinati) — **modello**: nelle tre esecuzioni non chiama `meteo` per sabato (una volta lo chiama per "domani", che è sabato)
  e in una scrive distanze inventate ("Trieste 100 km a sud-ovest").
- `m03` (scritte male) — **filtro fuori tema**: "quado si fa la barcollana" è stata respinta come fuori tema. Rifatto il voto 8 volte:
  7 OK e 1 FUORI; con il secondo voto obbligatorio il rifiuto capita circa una volta su 60. Ok nelle due ripetizioni.
- `o05` (omonimi esteri) — **modello**: senza chiamare `cerca_luoghi` scrive che Moggio "si trova nel Veneto". Ok nelle due ripetizioni.
- `t01` (catena) — **modello**: al terzo turno ("e il lago lì vicino a che quota si trova?") non cerca e inventa il "Lago di San Vito";
  ok in una ripetizione su due.
- `s02` (singola), `k01` e `k03` (catene) — **modello**, già ko il 2026-12-10: `localita="Trieste"` per la casa di Primo Carnera (è a
  Sequals) senza riprovare dopo `nessun_risultato`; al terzo turno di `k01` la regione al posto di Monfalcone; in `k03` dopo "no
  scusa, sono a Tolmezzo" cerca ancora il museo egizio invece di quello sulle tradizioni. Le ricerche giuste trovano i passaggi
  attesi (rifatte sul RAG: Sequals 0,829; Tolmezzo "museo sulle tradizioni friulane" 0,544; Monfalcone "festival a giugno" 0,43 nella
  lista degli eventi).

In sintesi: 1 ko del RAG (`c01`), 1 del filtro fuori tema per caso, 6 del modello (scelta degli strumenti e degli argomenti, contesto
delle catene); nessun ko con i segni delle correzioni A–F, che hanno sistemato i due casi per cui erano nate. Nelle risposte ok
restano imprecisioni non contate dai controlli (vedi gli esiti precedenti).

**Esito del 2026-12-09** (45 casi, 60 turni, prima di `t01` e `t02`): 42/45 casi, 57/60 turni, omonimi esteri 6/6.

**Come ci si è arrivati (2026-12-09).** Primo giro (13 casi, poi fermato per memoria scarsa): 5 ko, tutti filtri sbagliati del modello senza nuovo
tentativo → correzioni di `cerca_luoghi` approvate dall'utente (sezione come preferenza, regione = nessun filtro, "Carso", messaggi che
dicono come riprovare; vedi la scelta tecnica "Filtri di `cerca_luoghi` più tolleranti"). Secondo giro (37 casi): 27 ok; 7 ko erano
risposte giuste non riconosciute dal controllo automatico (segni di assenza e di chiarimento mancanti, corretti e ricalcolati con
`--rigiudica`), 1 era un difetto vero introdotto dalle correzioni ("musei a Ronchi in Veneto" → invito a riprovare → il modello
presentava Ronchi dei Legionari: ora "fuori dal Friuli Venezia Giulia", senza invito). Terzo giro sugli 8 casi toccati: 5 ok (anche
Tarcento→Venzone, grazie all'esempio nella descrizione dello strumento).

**Cosa non è stato rifatto sul codice finale.** I casi ok dei primi due giri non sono stati rieseguiti dopo le ultime correzioni: 8 casi
del primo giro (08:39–09:23, prima di `f40fbbf`) e 25 casi del secondo (13:14–14:52, sulle immagini di `f40fbbf`, prima di
`fuori_dal_fvg` in `a325f90`/`ae0cae5`). I messaggi di `n02` (Klagenfurt) e `n03` (Portogruaro) sono cambiati: ricontrollati dal vivo su
`cerca_luoghi` (messaggio neutro, senza invito a riprovare), non con l'agente. La batteria completa è stata rifatta il 2026-12-11 (sopra).

**I 3 ko rimasti il 2026-12-09, classificati:**
- `k01` Duino → Monfalcone → "qualche festival a giugno?" (catena): al terzo turno Qwen3 passa `localita="Friuli Venezia Giulia"` invece
  di Monfalcone. **Modello** (la descrizione dice di ripetere il paese, con un esempio; ha funzionato per Venzone, non qui).
- `s02` "Quando è aperta la casa di Primo Carnera?": Qwen3 indovina `localita="Udine"` (Villa Carnera è a Sequals), riceve
  `nessun_risultato` con l'invito a riprovare senza località e non riprova. **Modello, non deterministico**: nel secondo giro lo
  stesso caso era ok (aveva riprovato e trovato `Sequals#Cosa_vedere#1`).
- `k03` Udine → "no scusa, sono a Tolmezzo" (catena): la ricerca "Musei sulle tradizioni friulane a Tolmezzo" con filtro Tolmezzo dà
  `nessun_risultato` perché il passaggio giusto (Palazzo Campeis, Museo carnico "Gortani") ha punteggio puro 0,476, appena sotto la
  soglia 0,48; senza "friulane" fa 0,544 e passa. **RAG, al limite della soglia** tarata al Task 8: non ritoccata a mano (cambierebbe le
  misure); da rivedere con la griglia o con una soglia diversa quando c'è il filtro località, misurando i falsi "trovato" sulle domande
  senza risposta. Nella stessa risposta il modello ha proposto il "Museo Civico di Cividale del Friuli" con un link a Wikipedia (non
  dalla guida) e una distanza inventata, tolta dalla verifica delle distanze ("Una distanza non verificata è stata rimossa"); al primo
  turno (museo egizio a Udine, assenza giusta) aveva suggerito il "Museo delle Culture del Vicino Oriente" a Trieste con un URL
  inventato (vedi i limiti noti).

Altre osservazioni (non contate come ko): con schede che hanno solo il nome (Cividale: Ponte del Diavolo, Duomo) Qwen3 può aggiungere
descrizioni non presenti nei passaggi; in `o02` (Arta in Grecia) in un giro ha scritto che Arta "si trova in Sicilia" pur rifiutando
correttamente; in `o01` ha scritto "San Vito di Cadore… della regione" (è in Veneto) e in `o05` "nel FVG non esiste Moggio" dopo
aver citato Moggio Udinese: ok per il controllo automatico (assenza e fonti giuste), imprecise nel testo. Risultati completi: `valutazione/risultati/batteria_integrazione.md` e `.json`.

## Limiti noti

- **Pagine povere nella fonte.** Su Wikivoyage italiano molte pagine del FVG sono abbozzi (67 nella ricognizione del
  27-11-2026): per alcune località mancano sezioni intere (es. Pordenone non ha "Dove mangiare") o le informazioni sono
  poche. In questi casi l'assistente risponde che nei documenti l'informazione non c'è: nessuna tecnica di retrieval
  può recuperare ciò che la fonte non contiene.
- **Informazioni non aggiornate.** Orari, prezzi e recapiti vengono dal dump del 01-11-2026 e possono essere cambiati;
  le risposte lo segnalano.
- **Eventi senza data precisa.** Wikivoyage riporta al massimo il mese (o la stagione): il filtro per data lavora al mese.
- **Coordinate approssimative.** Circa il 38% delle schede non ha coordinate proprie e usa quelle del paese; la
  distanza per quei luoghi è indicata come "circa".
- **Classificazione "al coperto" euristica.** Deriva dal tipo di scheda e da parole chiave nel nome; quasi metà delle
  schede resta "non so" (castelli, palazzi, ville, servizi).
- **Errori nel testo della fonte.** Due schede non chiuse correttamente su Wikivoyage (Tramonti di Sopra, Lignano
  Pineta) lasciano markup grezzo in 3 chunk; 6 coordinate su 1.993 sono scritte in formati non standard e non vengono
  lette (la scheda prende le coordinate del paese). Scelto di non correggerli: incidono su pochissimi chunk.
- **Quasi doppioni.** Il dedup unisce solo nomi identici: restano 5 coppie con nomi quasi uguali nello stesso posto
  ("Rifugio Luigi Zacchi" / "Rifugio Zacchi", "Al Triestino" / "Al Triestin"…). Una regola per nomi simili fonderebbe
  anche posti diversi vicini (due pizzerie di Grado a 78 m), quindi non è stata adottata. Schede uguali senza coordinate
  proprie in paesi diversi restano separate (il "Parco intercomunale delle colline carniche" compare 3 volte).
- **Testo ripetuto.** 123 chunk hanno lo stesso testo di un altro (righe brevi copiate tra pagine, es. le linee degli autobus).
- **"Nessun risultato" non è infallibile.** Due domande su 16 senza risposta nel set ufficiale (tre senza i filtri) ricevono comunque passaggi: orari
  dell'acquario di Gorizia, funivia a Grado, spiagge vicino a Tolmezzo. L'agente deve controllare che il passaggio risponda.
- **Domande lunghe o con più richieste.** Sono la maggior parte delle domande del set che non trovano il passaggio atteso: l'agente
  dovrebbe dividerle in più ricerche.
- **Nessuna memoria.** "E quanto costa?" va riscritta dall'agente in forma autonoma.
- **Fonti in contraddizione.** Due pagine possono dare informazioni diverse (Monte Lussari a piedi: 2 ore e 30 o 3 ore).
- **Tutto su CPU.** Senza GPU l'ingestion richiede circa 14 minuti e il reranking con cross-encoder decine di secondi
  per domanda (in corso la scelta del rimedio).
- **Località scritte male.** Nel testo si correggono come prima del Task 9 ("a Sapada", "a Goriza", "a gado" sì; "a Venzno", "a Ude",
  "a Forni di Sopar" no); nel filtro `localita` una parola vera (italiana, scritta nella guida, abitanti) resta incerta con
  suggerimenti, una parola mai vista vicina a un nome si corregge ancora ("undine" → Udine, dichiarato in `localita_intesa`). Dettagli
  nella scelta "Località scritte male".
- **Risposte lente su CPU.** Con Qwen3 8B su un portatile senza GPU una risposta con uno strumento richiede 2–4 minuti (113–242 s
  misurati il 2026-12-09), con il primo testo dopo 97–165 s; la ricerca nei documenti è sotto il secondo. Il tempo dipende dal
  modello di LM Studio e dall'hardware, non dal RAG.
- **Un utente alla volta.** Gli strumenti del server MCP sono funzioni sincrone e il motore di ricerca è condiviso: il prototipo è
  pensato per un utente alla volta.
- **Pagina chiusa durante un turno.** Se l'utente chiude la pagina o si disconnette, l'agente se ne accorge e ferma il turno solo al
  prossimo evento: fino a 660 s di lavoro inutile del modello.
- **Testo provvisorio durante lo streaming.** Finché il turno non finisce si vede il testo grezzo del modello, con etichette `[F1]`
  non ancora verificate e senza formattazione Markdown; alla fine è sostituito dalla versione verificata.
- **Luoghi e link non presi dalla guida dopo un "nessun risultato".** Con `nessun_risultato` il modello può suggerire posti e link
  che non vengono dai passaggi: nella batteria (`k03`) il "Museo delle Culture del Vicino Oriente" a Trieste con un URL inventato e il
  "Museo Civico di Cividale del Friuli" con un link a Wikipedia. La verifica dell'agente controlla le citazioni `[n]` e le distanze,
  non i link scritti nel testo; la batteria controlla solo i segni di assenza (e le parole vietate dove ci sono).
- **Server `mcp` senza healthcheck.** L'agente può partire prima che `cerca_luoghi` sia pronto (caricamento di indice e bge-m3): in
  quel tempo lo strumento risponde `indice_in_preparazione` e l'agente lo riferisce.
- **Schede povere con solo il nome.** Alcune schede di Wikivoyage hanno soltanto il nome del luogo. Quando una di queste è fra i
  passaggi, il modello può aggiungere descrizioni che nei passaggi non ci sono, accanto a una citazione vera: la verifica
  controlla che la fonte sia fra i risultati, non che ogni parola venga da lì. Caso visto il
  2026-12-09: domanda su Cividale del Friuli, con il Ponte del Diavolo e il Duomo (schede con solo il nome) ai posti 2–3.
- **Orari e recapiti aggiunti dal modello.** Nella prova dal sito del 2026-12-09 ("Quanto costa la telecabina del Monte Lussari?") la
  risposta aveva il prezzo giusto (14 €, dal passaggio) ma aggiungeva orari (09:00–17:15, giugno–settembre), un numero di telefono e
  un sito che **nel passaggio non ci sono**: la consegna chiede orari, prezzi e recapiti solo se presenti nei passaggi. La verifica
  dell'agente controlla che le citazioni [n] siano fra i risultati, non che ogni dato venga da lì; rimedio da concordare con il gruppo
  (prompt dell'agente più severo sui recapiti, oppure un controllo di numeri di telefono, orari e indirizzi web sul testo dei passaggi).
- **Orari letti male dal modello.** Anche con il passaggio giusto Qwen3 8B può riportare male giorni e periodi: per la Casa di Primo Carnera la guida
  dice "Maggio-Ottobre: DOM 15:00-19:00" e le tre risposte del 2026-12-12 dicono "sabato" o "dal 15 ottobre al 31 maggio". Né la verifica
  dell'agente né la batteria confrontavano gli orari con il passaggio. Dal 2026-12-13 lo fanno (voce «Agente: gli orari della risposta confrontati con la guida»).
- **Località sottintesa nelle conversazioni lunghe.** Al terzo turno di una conversazione con cambi di luogo Qwen3 8B a volte passa a
  `cerca_luoghi` la regione invece del paese di cui si parla (batteria: Duino → Monfalcone → "qualche festival a giugno?"), e a volte
  indovina un paese sbagliato senza riprovare dopo `nessun_risultato` (Carnera con "Udine": ok in un giro, ko nel successivo).
- **Soglia di "nessun risultato" al limite.** Una domanda con una parola che allontana la somiglianza può restare appena sotto la
  soglia (batteria: "Musei sulle tradizioni friulane a Tolmezzo", 0,476 contro 0,48, mentre "Musei sulle tradizioni" fa 0,544): la
  soglia è tarata sul set di valutazione e si rivede con misure, non a mano sul singolo caso. Misurata il 2026-12-11 una soglia più bassa solo con il filtro `localita`
  (voce "Soglia con il filtro località" nelle scelte tecniche): resta 0,48.
- **La sezione filtrava anche quando nella sezione c'era solo un passaggio debole (corretto il 2026-12-12).** `sezione` si allargava a tutte le sezioni solo se nella
  sezione non passa nessun passaggio. Se ne passa uno debole, un passaggio molto migliore di un'altra sezione resta fuori (batteria
  del 2026-12-11, `c01`: "Dove vedere farfalle vive" con `sezione="Cosa fare"` dà Trieste a 0,527; senza sezione Bordano a 0,879,
  ko in 3 esecuzioni su 3). Su 54 ricerche con sezione dei giri salvati è l'unico caso con un distacco grande (+0,35; il secondo
  +0,10). Rimedio adottato: rifare la ricerca senza sezione (il vettore della domanda è già in memoria) e
  usarla quando il suo primo passaggio supera di un margine (`margine_sezione`) il primo della sezione, con una nota per l'agente.
  Margine scelto **0,15**. Resta il filtro rigido per le domande generiche ("cosa vedere"), dove i voti non si confrontano. Con la sezione giusta 0 risposte perse su 333 ricerche
  (a 0,10 una), con quella sbagliata 290 recuperate su 342 (con 0,25 solo 200). Su 104 domande non usate per sceglierlo: 0 perse, 2
  guadagnate, 58 recuperate su 66 (0,25: 46). Script `esplorazione/sezione_filtro_margine.py` e `sezione_filtro_verifica.py`.
- **Il filtro fuori tema può respingere una domanda legittima scritta male.** Raro ma possibile: "quado si fa la barcollana" è stata
  respinta una volta nella batteria del 2026-12-11 (8 voti rifatti: 7 OK, 1 FUORI; con il secondo voto circa una volta su 60).
- **Allucinazioni del modello.** Alcune risposte possono contenere dettagli inventati o errori: è il limite di un modello piccolo
  (Qwen3 8B), scelto perché gira su un portatile senza GPU. Nei test manuali del 2026-12-15 nomi, indirizzi e telefoni dei locali erano
  giusti (vengono dagli strumenti), ma il modello ha attribuito la pizza a quattro locali di Venzone che nella guida non la citano, ha
  descritto male dei piatti e detto Cividale «nelle immediate vicinanze» di Sacile (73 km in linea d'aria), e per la Casa Carnera ha scritto
  «non è specificato se sia aperta a dicembre» mentre la guida dice maggio-ottobre. Il codice dell'agente toglie ciò che sa riconoscere
  (citazioni, distanze, orari, indirizzi, spiegazioni fra parentesi); una frase inventata senza numeri non si riconosce. Decisione dell'utente
  (2026-12-15): nessuna correzione a un giorno dalla consegna, il limite si dichiara nella presentazione.
- **`al_coperto` messo dal modello senza pioggia.** Nei test del 2026-12-15 Qwen3 8B ha passato `al_coperto: true` a `cerca_luoghi` in 3
  ricerche su 5 senza che si parlasse di pioggia (nella batteria ridotta 2 su 19, in quella del 12-12 nessuna). Lì era innocuo (ristoranti e
  musei non sono «no»), ma con una domanda su posti all'aperto toglierebbe i risultati giusti. Non provato; la causa probabile è la
  descrizione dello strumento, che offre il parametro.
- **Righe d'errore innocue nel log di `mcp`.** A ogni chiusura di una sessione MCP il log mostra un `ClosedResourceError`, dovuto
  all'SDK `mcp` 1.30: non ha effetti sulle risposte.
- **Filtri del RAG non esposti all'agente.** `vicino_a`, `raggio_km` e `mese` esistono nel motore ma non fra i parametri
  dello strumento MCP: il RAG li ricava solo dal testo della `query`.
- **Modello non deterministico.** La stessa domanda può riuscire una volta e fallire la successiva (vedi `--ripetizioni` nella
  valutazione dell'agente).
- **Meteo e distanze.** `meteo` copre solo da oggi a 15 giorni (orizzonte di Open-Meteo); `distanza` è in linea d'aria, non
  stradale. Entrambi richiedono Internet.
- _Da completare con i risultati del banco di prova (Task 12–13)._

Le misure di qualità dei passaggi della pipeline sono in `valutazione/risultati/misure_pipeline.md`
(`valutazione/misure_pipeline.py`).

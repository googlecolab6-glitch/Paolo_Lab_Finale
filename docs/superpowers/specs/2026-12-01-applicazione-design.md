# Design – ruolo Applicazione

> Stato: **bozza da approvare** (2026-12-01). Nessun codice prima dell'approvazione.
> Ruolo Applicazione: interfaccia web, database delle conversazioni, integrazione con l'agente, Docker Compose.
> Documenti collegati: `docs/traccia.md` (requisiti), `docs/contratti.md` (contratto 2, fonte di verità),
> `docs/handoff_applicazione.md` (decisioni con motivazioni).

## 1. Scopo

Dare al turista una pagina web in cui parlare con l'assistente di viaggio FVG, con conversazioni salvate e
riprendibili, e far partire l'intero sistema con `docker compose up`. L'applicazione non contiene logica dell'agente:
riceve il messaggio, lo salva, chiama il servizio `agente` (contratto 2), salva e mostra la risposta.

Il codice va spiegato alla lavagna: poche dipendenze, niente build del frontend, nessuna "magia".

### Obiettivi
- Requisiti della traccia per l'interfaccia (§ «Interfaccia web», punti 1–7, incluso il pannello facoltativo
  «Strumenti utilizzati», che il docente desidera).
- Persistenza su volume Docker; dopo il riavvio dei container le conversazioni ci sono ancora.
- Alla ripresa di una conversazione l'agente riceve la cronologia **della sola** conversazione selezionata.
- Con LM Studio spento o agente irraggiungibile l'interfaccia mostra un errore nella conversazione e resta usabile.
- `docker-compose.yml` dell'intero sistema; fonte Wikivoyage (CC BY-SA) citata nell'interfaccia.

### Non obiettivi
- Streaming della risposta (escluso: mostrerebbe citazioni non ancora verificate, vedi contratto 2).
- Utenti, login, più persone sulla stessa istanza.
- Logica dell'agente, strumenti, retrieval (altri ruoli).

### Anti-obiettivi (fallimento anche se "funziona")
- L'interfaccia si blocca o non si apre perché LM Studio o l'agente sono spenti.
- Una conversazione vede messaggi di un'altra.
- Si mostra una fonte che non arriva dal campo `fonti` verificato dall'agente.
- Il frontend richiede npm, una build o un framework che il gruppo non sa spiegare.

### Estensioni facoltative (solo a fine lavoro, nell'ordine)
1. Rinomina ed eliminazione delle conversazioni.
2. Tabella per `salva_itinerario` (se il gruppo la fa): tabella nuova, lo schema sotto non cambia.
3. Eventi di avanzamento degli strumenti (mai streaming dei token).

## 2. Vincoli
- Python 3.12, FastAPI, Pydantic; dipendenze dell'app: `fastapi`, `uvicorn`, `httpx`, `pytest` (versioni fissate
  nel `pyproject.toml`, come in `rag/`).
- Database: SQLite con il modulo `sqlite3` della libreria standard, file su volume Docker.
- Frontend: HTML + JS + CSS semplici serviti da FastAPI; `marked` e `DOMPurify` copiati nel repo (niente CDN:
  deve funzionare anche offline).
- Test automatici senza rete né LM Studio.
- Un contratto cambia solo con una modifica esplicita segnalata al gruppo (documento, modelli, esempi, test insieme).

## 3. Approcci considerati

| Decisione | Scelta | Alternative scartate e perché |
|---|---|---|
| Confine app ↔ agente | Agente = servizio HTTP senza memoria (`POST /chat`, `GET /health`); la cronologia la conserva l'app | Agente come libreria importata dall'app: confine tra ruoli sfumato, mock più difficile |
| Streaming | No: un JSON a fine turno | Streaming dei token: citazioni mostrate prima della verifica |
| Stack interfaccia | FastAPI + HTML/JS/CSS serviti dallo stesso processo | React (build e npm, sovradimensionato); Streamlit/Gradio (scomodi per layout a due colonne e blocco dell'invio) |
| Database | SQLite, due tabelle, fonti e strumenti in colonne JSON | Schema normalizzato (4 tabelle e join senza nessuna funzione che li richieda); Postgres (container in più) |
| Avvio | `web` non aspetta l'agente | `depends_on: agente healthy`: se l'agente non parte non si apre neanche l'interfaccia |
| Ingestion | Comando separato (servizio in profilo) | Automatica in `up`: rete e minuti di embedding al primo avvio, contro la scelta del ruolo RAG |
| Agente finto | Servizio HTTP in `contratti/`, scelto da `.env` | Interruttore interno all'app: non proverebbe client HTTP, timeout ed errori |

## 4. Struttura del repository

```
contratti/            condiviso tra i ruoli
  pyproject.toml
  src/contratti_fvg/
    modelli.py        modelli Pydantic del contratto 2 (e del contratto 1, a cura del ruolo RAG)
    esempi/           esempi JSON di docs/contratti.md (uno per file)
    agente_finto.py   FastAPI che risponde con gli esempi
  tests/              test di contratto (gli esempi rispettano i modelli; l'agente finto rispetta il contratto)
rag/                  ruolo Documenti e retrieval
agente/               ruolo Agente e strumenti (struttura interna a cura del collega 1)
app/                  ruolo Applicazione
  pyproject.toml
  Dockerfile
  src/app_fvg/
    config.py         impostazioni da variabili d'ambiente
    db.py             schema e query SQLite
    client_agente.py  chiamata HTTP all'agente e traduzione degli errori
    principale.py     FastAPI: API delle conversazioni + file statici
    static/           index.html, app.js, stile.css, vendor/marked.min.js, vendor/purify.min.js
  tests/
docker-compose.yml
.env.example
README.md
```

**Chi lo scrive e quando.** Il ruolo Applicazione scrive `contratti/` come **primo blocco** del lavoro, limitato a:
modelli del contratto 2, modello dell'errore unico degli strumenti, esempi JSON, agente finto, test di contratto.
Lo fa confermare al gruppo e lo porta su `main` subito, prima del resto dell'app. L'agente vero, il server MCP,
`meteo` e `distanza` restano del collega 1; i modelli del risultato di `cerca_luoghi` li aggiunge il collega 2.

`contratti/` è installato da ogni servizio che lo usa (`pip install ./contratti` nel Dockerfile, con build
`context: .`). È l'unico punto in cui sono definiti i modelli dei contratti.

Regole dei modelli (scelte del ruolo Applicazione, da segnalare al gruppo con il contratto 2):
- **Campi in più ignorati** (comportamento predefinito di Pydantic): un campo nuovo e innocuo aggiunto dall'agente
  non deve far apparire al turista «agente non raggiungibile». Campi obbligatori mancanti o di tipo sbagliato
  rendono invece la risposta non valida.
- Errore degli strumenti (contratto 1) `{errore, messaggio, suggerimenti}`: `suggerimenti` è **facoltativo, default
  lista vuota**, perché `meteo` e `distanza` spesso non hanno suggerimenti (come nell'esempio del contratto 2).

## 5. Database

File `DB_PERCORSO` (default `/dati/conversazioni.db`) sul volume `conversazioni`. Le tabelle si creano all'avvio
dell'app con `CREATE TABLE IF NOT EXISTS`; `PRAGMA foreign_keys = ON`.

```sql
CREATE TABLE IF NOT EXISTS conversazioni (
    id            TEXT PRIMARY KEY,   -- uuid4
    titolo        TEXT NOT NULL,
    creata_il     TEXT NOT NULL,      -- ISO 8601 UTC
    aggiornata_il TEXT NOT NULL       -- ISO 8601 UTC, ultima attività
);

CREATE TABLE IF NOT EXISTS messaggi (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    id_conversazione    TEXT NOT NULL REFERENCES conversazioni(id) ON DELETE CASCADE,
    tipo                TEXT NOT NULL CHECK (tipo IN ('utente', 'assistente', 'errore')),
    testo               TEXT NOT NULL,
    fonti               TEXT,          -- JSON, solo per 'assistente'
    strumenti           TEXT,          -- JSON, solo per 'assistente'
    citazioni_scartate  TEXT,          -- JSON, solo per 'assistente'
    creato_il           TEXT NOT NULL
);
```

Regole:
- Ordine dei messaggi: `id` crescente (ordine di inserimento).
- **Titolo:** «Nuova conversazione» alla creazione; al primo messaggio dell'utente diventa il messaggio ripulito
  dagli spazi, troncato a 50 caratteri con «…» se più lungo.
- `aggiornata_il` si aggiorna a ogni messaggio salvato; l'elenco è ordinato per `aggiornata_il` decrescente.
- Le colonne JSON contengono gli oggetti del contratto 2 (`model_dump` dei modelli Pydantic) e si rileggono
  validandoli con gli stessi modelli.
- Messaggio di tipo `errore`: `testo` = `errore.messaggio` del contratto 2; il codice non si salva e non si
  mostra: l'interfaccia ricarica la conversazione dal server e vede solo il testo (scelta del costruttore, vedi § 11).
- Una connessione per richiesta (`sqlite3.connect` nel corpo della funzione): niente pool, nessuna concorrenza
  rilevante con un solo utente.

## 6. API dell'applicazione (servizio `web`)

| Metodo e percorso | Risposta | Note |
|---|---|---|
| `GET /` | `index.html` | file statici sotto `/static` |
| `GET /health` | `200 {"stato": "ok"}` | healthcheck del compose |
| `GET /api/conversazioni` | `[{id, titolo, aggiornata_il}]` | dalla più recente |
| `POST /api/conversazioni` | `201 {id, titolo, creata_il, aggiornata_il}` | conversazione vuota |
| `GET /api/conversazioni/{id}` | `{id, titolo, messaggi: [{id, tipo, testo, fonti, strumenti, citazioni_scartate, creato_il}]}` | `404` se non esiste |
| `POST /api/conversazioni/{id}/messaggi` | risposta del contratto 2 (`RispostaChat`), sempre `200` | body `{"messaggio": "..."}`; `422` se vuoto; `404` se la conversazione non esiste |

Flusso di `POST /api/conversazioni/{id}/messaggi`:
1. Valida il messaggio (stringa non vuota dopo `strip`) e l'esistenza della conversazione.
2. Legge la cronologia **prima** di salvare il nuovo messaggio: messaggi della conversazione `{id}` con tipo
   `utente` o `assistente` (gli `errore` esclusi), gli ultimi `CRONOLOGIA_MAX_MESSAGGI` in ordine cronologico,
   convertiti in `{ruolo, testo}`.
3. Salva il messaggio dell'utente (e il titolo, se è il primo).
4. Chiama l'agente (`client_agente.chiedi`) con `id_conversazione`, `messaggio`, `cronologia`.
5. Se `errore` è `null` salva un messaggio `assistente` con `risposta`, `fonti`, `strumenti`, `citazioni_scartate`;
   altrimenti un messaggio `errore`.
6. Restituisce all'interfaccia la `RispostaChat` così com'è.

Dopo un errore la cronologia successiva può contenere due messaggi `utente` di fila: è accettato (il secondo è il
nuovo tentativo dell'utente).

## 7. Client dell'agente

`client_agente.chiedi(richiesta) -> RispostaChat`, con `httpx` e timeout `AGENTE_TIMEOUT_S`. Non solleva mai
eccezioni verso l'API: ogni guasto diventa una `RispostaChat` con `errore` valorizzato.

| Situazione | `errore.codice` |
|---|---|
| Connessione rifiutata, nome non risolto, errore di rete | `agente_non_raggiungibile` |
| Nessuna risposta entro `AGENTE_TIMEOUT_S` | `timeout_agente` |
| Stato HTTP diverso da 200, JSON non valido o non conforme a `RispostaChat` | `agente_non_raggiungibile` |
| L'agente risponde con `errore` non nullo (`modello_non_raggiungibile`, `errore_interno`) | inoltrato com'è |

I messaggi d'errore sono frasi in italiano per il turista (es. «L'assistente non è raggiungibile in questo momento.
Riprova tra poco.»). Il client accetta un `transport` opzionale per i test (`httpx.MockTransport`).

## 8. Interfaccia

```
┌───────────────────────────┬──────────────────────────────────────────────────┐
│ [+ Nuova conversazione]   │                    Cosa vedere a Cividale? (utente)│
│                           │ A Cividale puoi visitare il Tempietto [1]...      │
│ ▌Cosa vedere a Cividale…  │   Fonti: [1] Cividale del Friuli – Cosa vedere ↗  │
│  Gita a Trieste sabato    │   ▸ Strumenti utilizzati (2)                      │
│  Meteo Sappada            │ ⚠ L'assistente non è raggiungibile... (errore)    │
│                           │ ● ● ● (attesa)                                    │
│                           │ ┌──────────────────────────────────┐ [Invia]      │
│                           │ └──────────────────────────────────┘              │
│                           │ Contenuti da Wikivoyage (CC BY-SA 4.0)            │
└───────────────────────────┴──────────────────────────────────────────────────┘
```

- Colonna sinistra: pulsante «Nuova conversazione» (crea subito la conversazione e la apre) ed elenco dalla più
  recente; quella aperta evidenziata. All'apertura della pagina si apre la più recente, se esiste.
- Messaggi: utente a destra con colore proprio, assistente a sinistra, errori con stile di avviso.
- Risposta dell'assistente: Markdown con `marked`, poi `DOMPurify.sanitize` prima di inserirlo nella pagina;
  link aperti in una nuova scheda.
- Sotto ogni risposta: elenco «Fonti» da `fonti` (`[numero] documento – sezione`, link a `url`). Mai fonti prese
  dal testo.
- Pannello `<details>` «Strumenti utilizzati (n)»: per ogni chiamata nome, argomenti, esito (con il messaggio
  d'errore dello strumento se c'è) e durata. Se `citazioni_scartate` non è vuota, una riga «Citazioni scartate dal
  controllo: n».
- Invio: pulsante Invia o tasto Invio (Maiusc+Invio va a capo). Durante l'attesa campo e pulsante disabilitati,
  indicatore di attesa visibile; riabilitati sempre, anche in caso di errore o eccezione del `fetch`.
- Il messaggio dell'utente compare subito; alla risposta si aggiunge il messaggio dell'assistente o l'errore e si
  ricarica l'elenco (titolo e ordine possono cambiare).
- Piè di pagina con l'attribuzione Wikivoyage (CC BY-SA 4.0, link alla licenza).
- Un solo file `app.js` con funzioni piccole e nominate (`caricaElenco`, `apriConversazione`, `mostraMessaggio`,
  `inviaMessaggio`); nessun framework.

## 9. Docker Compose

| Servizio | Immagine / build | Porte | Volumi | Dipende da |
|---|---|---|---|---|
| `qdrant` | `qdrant/qdrant` (versione fissata) | – | `qdrant_dati` | – |
| `mcp` | build ruoli 1+2 (a cura loro) | – | `modelli` | `qdrant` avviato |
| `agente` | `agente/Dockerfile` | `8001:8001` | – | `mcp` sano |
| `web` | `app/Dockerfile` | `8000:8000` | `conversazioni:/dati` | **nessuno** |
| `ingestion` | stessa immagine del RAG | – | `qdrant_dati`, `modelli`, dati grezzi | `qdrant`; profilo `ingestion` |
| `agente_finto` | `contratti/Dockerfile` | – | – | profilo `finto` |

**In due tempi.** Sul branch `feature_app` il compose contiene solo `web` e `agente_finto` (attivo senza profilo,
con `AGENTE_URL=http://agente_finto:8001` di default nel `.env.example`), così `docker compose up` funziona e si
verificano persistenza e riavvio. Dopo il merge dei colleghi, un compito di integrazione del ruolo Applicazione
aggiunge `qdrant`, `mcp`, `agente`, `ingestion`, sposta `agente_finto` nel profilo `finto`, riporta il default a
`http://agente:8001` e ripete i controlli manuali.

- Tutte le build con `context: .` per poter copiare `contratti/`.
- `agente`: `LMSTUDIO_URL=http://host.docker.internal:1234/v1` da `.env` e
  `extra_hosts: ["host.docker.internal:host-gateway"]`.
- Healthcheck di `web` e `agente` con `python -c` e `urllib` su `/health` (le immagini slim non hanno `curl`).
- Comandi: `docker compose run --rm ingestion` (una volta), `docker compose up`; per lavorare con l'agente finto
  `docker compose --profile finto up` con `AGENTE_URL=http://agente_finto:8001` in `.env`.

### Variabili d'ambiente dell'app (`.env.example`)

| Variabile | Default | Uso |
|---|---|---|
| `AGENTE_URL` | `http://agente:8001` | indirizzo del servizio agente (o `http://agente_finto:8001`) |
| `AGENTE_TIMEOUT_S` | `120` | timeout della chiamata all'agente |
| `CRONOLOGIA_MAX_MESSAGGI` | `20` | messaggi di cronologia inviati all'agente |
| `DB_PERCORSO` | `/dati/conversazioni.db` | file SQLite |

## 10. Test

Automatici (pytest, senza rete né LM Studio):
- **Contratto** (`contratti/tests`): ogni esempio JSON valida contro il suo modello; l'agente finto risponde con
  oggetti conformi; richiesta non valida → `422`.
- **Database** (`app/tests`, file SQLite in `tmp_path`): creazione, titolo e troncamento, ordine dell'elenco,
  andata e ritorno dei campi JSON, dati presenti riaprendo il file (simula il riavvio).
- **API** (`TestClient` + `httpx.MockTransport` al posto dell'agente):
  turno riuscito salvato con fonti e strumenti; cronologia con solo i messaggi della conversazione richiesta
  (isolamento), senza errori, limitata a `CRONOLOGIA_MAX_MESSAGGI`; agente irraggiungibile, timeout, risposta non
  valida e `errore` dell'agente → messaggio di tipo `errore` salvato e risposta `200` nel formato del contratto;
  `404` e `422`.

Manuali (lista di controllo nel README, eseguita prima della consegna):
- requisiti 1–7 dell'interfaccia; Markdown con tabella; fonti con link; pannello strumenti;
- `docker compose restart` → conversazioni ancora presenti;
- LM Studio spento e agente fermo → errore nella conversazione, interfaccia usabile, invio riabilitato.

## 11. Lasciato al costruttore
- Testi esatti dei messaggi d'errore e delle etichette, colori e CSS.
- Non salvare il codice d'errore (si può aggiungere una colonna senza cambiare il contratto).
- Versioni esatte delle dipendenze e delle copie di `marked` e `DOMPurify`.
- Healthcheck di `qdrant` e `mcp` concordati con i colleghi.

## 12. Da concordare con il gruppo
- Conferma del contratto 2 (`docs/contratti.md`), in particolare dal collega 1.
- Cartella del server MCP (propria o dentro `agente/`); immagine usata da `ingestion`.
- Il collega 2 aggiunge in `contratti/` i modelli del risultato di `cerca_luoghi`.
- Regole dei modelli (campi in più ignorati, `suggerimenti` facoltativo), vedi § 4.
- Riconciliazione dei due `CLAUDE.md` al merge.

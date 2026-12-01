# Handoff – ruolo Applicazione

> Passaggio di consegne per il ruolo **Applicazione** (interfaccia web, database delle conversazioni, integrazione
> con l'agente, Docker Compose). Chi riprende il lavoro (persona o nuova sessione di Claude) parte da qui.
> Aggiornarlo a ogni passo importante. Lo stato generale del gruppo è in `docs/HANDOFF.md` (fermo al 2026-11-24).

| | |
|---|---|
| **Ultimo aggiornamento** | 2026-12-01 |
| **Branch** | `feature_app`, pubblicato su `origin/feature_app` (non ancora in `main`, nessuna pull request) |
| **Repository** | `https://github.com/googlecolab6-glitch/Paolo_Lab_Finale` |
| **Stato** | Task 1–7 del piano completati e verificati nel browser; Task 8 (integrazione) in attesa dei colleghi |
| **Test** | `pytest contratti/tests app/tests` → 50 passati, senza rete né LM Studio |
| **Consegna** | 16 dicembre 2026 |

## 1. Ripartire in 5 minuti

Dalla radice del repository (Git Bash su Windows: `.venv/Scripts/python` al posto di `python`):

```bash
git switch feature_app && git pull
python -m venv .venv && source .venv/Scripts/activate        # solo la prima volta
pip install -e "./contratti[finto,test]" -e "./app[test]"    # solo la prima volta
python -m pytest contratti/tests app/tests                   # deve dare 50 passati
docker compose up --build                                    # http://localhost:8000 (web + agente finto)
docker compose down                                          # MAI con -v: cancella le conversazioni
```

Per provare l'interfaccia con l'agente finto: un messaggio qualsiasi → risposta riuscita (Cividale, tabella, fonte);
un messaggio con «meteo» → errore dello strumento `meteo`; un messaggio con «errore» → turno fallito.

## 2. Documenti da leggere

- `docs/traccia.md` – traccia completa (requisiti dell'interfaccia, persistenza, contratti, test, consegna).
- `docs/contratti.md` – **contratto 2 (interfaccia ↔ agente)**, scritto dal ruolo Applicazione, da far confermare.
- `docs/superpowers/specs/2026-12-01-applicazione-design.md` – design approvato del ruolo.
- `docs/superpowers/plans/2026-12-01-applicazione.md` – piano: Task 1–7 spuntati, Task 8 da fare.
- `README.md` – avvio, configurazione, contratti, lista «Verifica manuale», fonti e licenze.
- Branch `origin/feature_rag` (collega 2, Documenti e retrieval): `README.md` (formato di `cerca_luoghi`,
  § Interfacce), `handoff.md`, `docs/superpowers/specs/2026-11-28-modulo-rag-design.md`.

## 3. Mappa del codice

```
contratti/                      condiviso tra i ruoli (unico punto di definizione dei contratti)
  src/contratti_fvg/modelli.py    modelli Pydantic del contratto 2 (RichiestaChat, RispostaChat, Fonte, ...)
  src/contratti_fvg/esempi/*.json esempi ufficiali: richiesta, riuscita, errore di strumento, turno fallito
  src/contratti_fvg/esempi.py     carica_esempio(nome)
  src/contratti_fvg/agente_finto.py  FastAPI finta: POST /chat restituisce gli esempi, GET /health
  tests/                          test di contratto (modelli, esempi, agente finto via HTTP)
  Dockerfile                      immagine dell'agente finto (porta 8001)
app/                            ruolo Applicazione
  src/app_fvg/config.py           Impostazioni da variabili d'ambiente
  src/app_fvg/db.py               SQLite: conversazioni e messaggi (fonti/strumenti come JSON validato)
  src/app_fvg/client_agente.py    chiedi(): POST all'agente, trasforma timeout/connessione in errori del contratto
  src/app_fvg/schemi.py           modelli dell'API dell'app verso il browser
  src/app_fvg/principale.py       crea_app(): GET /, /health, /api/conversazioni (GET, POST),
                                  /api/conversazioni/{id} (GET), /api/conversazioni/{id}/messaggi (POST)
  src/app_fvg/static/             index.html, app.js, stile.css, vendor/ (marked + DOMPurify copiati nel repo)
  tests/                          test db, client (httpx.MockTransport), API (TestClient)
  Dockerfile                      immagine web (porta 8000)
docker-compose.yml              fase 1: web + agente_finto, volume `conversazioni`, nome progetto fisso
.env.example                    AGENTE_URL, AGENTE_TIMEOUT_S, CRONOLOGIA_MAX_MESSAGGI, DB_PERCORSO
```

## 4. Decisioni prese (ruolo Applicazione)

| # | Decisione | Scelta | Motivo |
|---|---|---|---|
| 1 | Confine app ↔ agente | **Agente = servizio HTTP separato, senza memoria** (`POST /chat`, `GET /health`) | Confine netto tra ruoli, mock banale, coincide col servizio "agente" del compose; la cronologia resta nell'app |
| 2 | Streaming | **No**: un JSON a fine turno. Estensione eventuale: eventi di avanzamento (strumento iniziato/finito), mai streaming dei token | Il revisore verifica le citazioni a fine turno: lo streaming dei token mostrerebbe citazioni poi scartate |
| 3 | Contratto 2 | Vedi `docs/contratti.md` e § 5 | — |
| 4 | Stack dell'app | **FastAPI + HTML/JS/CSS semplici serviti da FastAPI**, Markdown con `marked` + `DOMPurify` copiati nel repo | Un container, un linguaggio col gruppo, modelli Pydantic condivisi, niente build/npm; React sovradimensionato, Streamlit/Gradio scomodi per layout a due colonne e blocco invio |
| 5 | Database conversazioni | **SQLite su volume, modulo `sqlite3`, due tabelle**: `conversazioni(id uuid, titolo, creata_il, aggiornata_il)` e `messaggi(id, id_conversazione, tipo utente\|assistente\|errore, testo, fonti JSON, strumenti JSON, citazioni_scartate JSON, creato_il)`. Titolo «Nuova conversazione» poi i primi 50 caratteri del primo messaggio; elenco per `aggiornata_il`; messaggio utente salvato prima di chiamare l'agente; date UTC ISO | Fonti e strumenti si leggono/scrivono sempre col messaggio e non si interrogano da soli: JSON validato coi modelli Pydantic del contratto = meno tabelle e niente join. Scartati: schema normalizzato (4 tabelle senza vantaggi), Postgres (container in più) |
| 6 | Struttura repo e compose | Cartelle `contratti/` (condiviso), `rag/`, `agente/`, `app/`. Servizi: `qdrant` (volume `qdrant_dati`) → `mcp` (volume `modelli`) → `agente` (porta 8001, `LMSTUDIO_URL=http://host.docker.internal:1234/v1` + `extra_hosts: host-gateway`); `web` (porta 8000, volume `conversazioni`) **non aspetta** l'agente. Build con `context: .` per copiare `contratti/` | Stessa forma di `feature_rag`; `web` indipendente così con agente o LM Studio giù l'interfaccia si apre e mostra l'errore; un'unica definizione dei contratti installata da tutti |
| 7 | Ingestion nell'avvio | Servizio compose `ingestion` in un **profilo**: `docker compose run --rm ingestion` una volta, poi `docker compose up`. Senza indice `cerca_luoghi` dà `indice_mancante` e l'app resta utilizzabile | Decisione già presa dal ruolo RAG (comando separato) e dalla traccia; l'ingestion automatica in `up` richiederebbe rete e minuti di embedding a ogni primo avvio |
| 8 | Agente finto | Piccola FastAPI in `contratti/` che restituisce gli esempi JSON del contratto 2; servizio compose `agente_finto`: nella fase 1 è attivo di default; nella fase 2 passa al profilo `finto`. Nei test automatici dell'app: `httpx.MockTransport`, nessun servizio | L'app usa sempre lo stesso client HTTP (timeout ed errori provati davvero); vive coi contratti come chiede il `CLAUDE.md` e serve anche al collega 1. Scartato: interruttore interno all'app (non prova la parte HTTP) |

## 5. Contratto 2 in breve (dettagli in `docs/contratti.md`)

- Richiesta: `id_conversazione`, `messaggio`, `cronologia` = lista `{ruolo: utente|assistente, testo}`, **solo testo**,
  ultimi `CRONOLOGIA_MAX_MESSAGGI` (default 20). I messaggi di errore non vanno nella cronologia.
- Risposta: `risposta` (Markdown con marcatori `[n]`), `fonti` (`numero, id, documento, sezione, url`, verificate),
  `strumenti` (`nome, argomenti, esito, errore, durata_ms`), `citazioni_scartate`, `errore` (`null` o `{codice, messaggio}`).
- Sempre HTTP 200 con questo JSON; 422 per richiesta non valida.
- Codici di errore: `modello_non_raggiungibile`, `errore_interno` (agente); `agente_non_raggiungibile`,
  `timeout_agente` (app, timeout `AGENTE_TIMEOUT_S` default 120 s). L'app restituisce all'interfaccia lo stesso formato.
- Errori degli strumenti e limite di iterazioni **non** sono errori del turno.
- Un contratto cambia solo con una modifica esplicita segnalata al gruppo, che aggiorna insieme documento,
  modelli in `contratti/`, esempi e test.

## 6. Verifica manuale (2026-12-01, `docker compose up --build`, agente finto, Chrome)

Tutti i punti della lista del README superati:
- requisiti 1–7 dell'interfaccia: elenco dalla più recente con voce aperta evidenziata, messaggi distinguibili,
  indicatore «L'assistente sta rispondendo…» con invio bloccato, fonti, pannello strumenti, Invio e pulsante;
- tabella Markdown resa; fonte `[1]` con link a Wikivoyage funzionante (HTTP 200);
- messaggio con «meteo» → pannello con `meteo` in errore («Open-Meteo non ha risposto entro 10 s.») e
  «Citazioni scartate dal controllo: 1»;
- messaggio con «errore» → avviso «LM Studio non risponde all'indirizzo configurato.», Invio di nuovo attivo;
- `docker compose stop agente_finto` → avviso «non raggiungibile», pagina usabile;
- XSS: `<img src=x onerror=...>` e `<script>` nell'esempio → DOMPurify li neutralizza, nessun alert (esempio ripristinato);
- persistenza: conversazioni presenti dopo `docker compose restart` e dopo `down` + `up --build`;
- nessun errore nella console del browser.

## 7. Attenzione (trappole note)

- `docker compose down -v` **cancella il volume delle conversazioni**: usare sempre `down` senza `-v`.
- Con l'agente spento l'avviso arriva dopo alcuni secondi (non misurato con precisione): probabilmente la
  risoluzione del nome del container fermato nel DNS di Docker, non un problema dell'app. In demo è normale.
- L'agente finto risponde sempre con gli stessi esempi (Cividale), qualunque sia la domanda: non è un bug.
- Su Windows git avvisa «LF will be replaced by CRLF»: innocuo.
- Il nome del progetto Compose è fisso (`assistente-fvg`): cambiando cartella del checkout il volume resta lo stesso.

## 8. Da concordare / segnalare al gruppo

- **Contratto 2**: da far confermare, in particolare al collega 1 (testo pronto in § 10): cronologia solo
  testuale; il revisore numera le citazioni `[n]` e costruisce `fonti`; `GET /health` non dipende da LM Studio.
- **Collega 1**: il server MCP sta in una cartella propria o dentro `agente/`? (il servizio compose `mcp` resta separato).
- **Contratto 1**: il formato di `cerca_luoghi` è definito su `feature_rag`; per il contratto 2 servono solo l'`id`
  del passaggio e il formato di errore unico `{errore, messaggio, suggerimenti}`.
- **Desideri del collega 2** (handoff su `feature_rag`, §6b): streaming e strumenti visibili. Gli strumenti visibili
  sono coperti dal pannello «Strumenti utilizzati»; lo streaming dei token è escluso (decisione 2).
- **Stack di gruppo** su `main` (`docs/HANDOFF.md`): ancora "proposta"; la parte Applicazione la adotta.
- **Due `CLAUDE.md` diversi**: quello di gruppo su `main` e quello del collega 2 su `feature_rag`. Al merge vanno
  riconciliati, non sovrascritti.
- **Permessi GitHub**: il 2026-12-01 `simonetamagno25-blip` è stato aggiunto come collaboratore. `docs/HANDOFF.md`
  segnala lo stesso errore 403 per `GiacomoCapone`: anche lui va invitato dal proprietario (`googlecolab6-glitch`).

## 9. Prossimi passi

1. Mandare ai colleghi il messaggio del § 10 e raccogliere la conferma del contratto 2.
2. **Task 8 – integrazione** (piano, § Task 8), appena `rag/` e `agente/` sono su `main` con i loro Dockerfile.
   Al 2026-12-01 non è possibile: su `origin` c'è solo `feature_rag` (senza Dockerfile, indice/embedding e server
   MCP) e l'agente non ha ancora un branch. Lavoro da fare:
   - in `docker-compose.yml` aggiungere `qdrant` (immagine con versione fissata, volume `qdrant_dati`), `mcp`
     (volume `modelli`, `depends_on: qdrant`), `agente` (porta 8001, `LMSTUDIO_URL` con default
     `http://host.docker.internal:1234/v1`, `extra_hosts: ["host.docker.internal:host-gateway"]`, `depends_on: mcp`
     sano), `ingestion` nel profilo `ingestion`;
   - spostare `agente_finto` nel profilo `finto`; riportare il default di `AGENTE_URL` a `http://agente:8001`;
     `web` resta senza `depends_on`;
   - aggiornare `.env.example`, `README.md`, `CLAUDE.md` (comandi);
   - verificare: `docker compose config`; `docker compose run --rm ingestion`; domanda d'esempio con LM Studio acceso;
     LM Studio spento → `modello_non_raggiungibile`; `docker compose stop agente` → `agente_non_raggiungibile`.
3. Dopo il Task 8: ripetere la lista «Verifica manuale» del README con l'agente reale e LM Studio, poi pull request
   di `feature_app` verso `main`.
4. Facoltativo se avanza tempo (13–15 dic): rinomina/eliminazione delle conversazioni, supporto allo script di
   valutazione end-to-end.

## 10. Messaggio pronto per i colleghi (contratto 2)

> Ciao! Ho scritto il **contratto 2** (interfaccia ↔ agente) in `docs/contratti.md` sul branch `feature_app`
> (già su GitHub). Vi chiedo di confermarlo, soprattutto a chi fa l'agente:
> - l'agente è un servizio HTTP **senza memoria**: `POST /chat` e `GET /health` (porta 8001). Ogni volta l'app gli
>   manda `id_conversazione`, `messaggio` e `cronologia` (solo testo, ultimi 20 messaggi);
> - la risposta è sempre HTTP 200 con `risposta` (Markdown con i rimandi `[n]`), `fonti` (verificate dall'agente
>   sugli id dei chunk di `cerca_luoghi`), `strumenti`, `citazioni_scartate`, `errore`;
> - la numerazione `[n]` e la lista `fonti` le costruisce l'agente: l'interfaccia non legge le fonti dal testo del modello;
> - `GET /health` non deve dipendere da LM Studio;
> - gli errori degli strumenti e il limite di iterazioni **non** sono errori del turno: vanno in `strumenti` e la
>   risposta arriva lo stesso.
>
> Dal contratto 1 (`cerca_luoghi`) mi servono solo l'`id` del passaggio e il formato di errore unico
> `{errore, messaggio, suggerimenti}`. Per provare: `docker compose up --build` su `feature_app` e
> <http://localhost:8000> (con l'agente finto). Quando caricate i vostri Dockerfile faccio io l'integrazione nel
> `docker-compose.yml`.

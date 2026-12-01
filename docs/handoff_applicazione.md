# Handoff – ruolo Applicazione

> Passaggio di consegne per il ruolo **Applicazione** (interfaccia web, database delle conversazioni, integrazione
> con l'agente, Docker Compose). Chi riprende il lavoro (persona o nuova sessione di Claude) parte da qui.
> Aggiornarlo a ogni passo importante. Lo stato generale del gruppo è in `docs/HANDOFF.md`.

**Ultimo aggiornamento:** 2026-12-01
**Branch:** `feature_app` (il worktree di lavoro è stato chiuso; il branch esiste solo in locale).
**Fase:** Task 1–7 del piano completati (contratti, agente finto, database, client, API, interfaccia web, Docker Compose di fase 1: `docker compose up` avvia web + agente finto). Lista «Verifica manuale» del README eseguita nel browser il 2026-12-01 con l'agente finto: tutto superato (dettagli in § Verifica manuale). Il push è ancora bloccato da GitHub (403, ultimo tentativo 2026-12-01).
**Codice scritto:** `contratti/` (modelli, esempi, agente finto) e `app/` (FastAPI, SQLite, interfaccia), con test.
**Consegna:** 16 dicembre 2026.

## Documenti da leggere
- `docs/traccia.md` – traccia completa (requisiti dell'interfaccia, persistenza, contratti, test, consegna).
- `docs/contratti.md` – **contratto 2 (interfaccia ↔ agente) scritto e approvato dal ruolo Applicazione**.
- `docs/HANDOFF.md` – stato del gruppo su `main`, con la proposta di stack.
- Branch `origin/feature_rag` (ruolo Documenti e retrieval): `README.md` (formato di `cerca_luoghi`, § Interfacce),
  `handoff.md`, `docs/superpowers/specs/2026-11-28-modulo-rag-design.md`.

## Decisioni prese (ruolo Applicazione)

| # | Decisione | Scelta | Motivo |
|---|---|---|---|
| 1 | Confine app ↔ agente | **Agente = servizio HTTP separato, senza memoria** (`POST /chat`, `GET /health`) | Confine netto tra ruoli, mock banale, coincide col servizio "agente" del compose; la cronologia resta nell'app |
| 2 | Streaming | **No**: un JSON a fine turno. Estensione eventuale: eventi di avanzamento (strumento iniziato/finito), mai streaming dei token | Il revisore verifica le citazioni a fine turno: lo streaming dei token mostrerebbe citazioni poi scartate |
| 3 | Contratto 2 | Vedi `docs/contratti.md` | — |
| 4 | Stack dell'app | **FastAPI + HTML/JS/CSS semplici serviti da FastAPI**, Markdown con `marked` + `DOMPurify` copiati nel repo | Un container, un linguaggio col gruppo, modelli Pydantic condivisi, niente build/npm; React sovradimensionato, Streamlit/Gradio scomodi per layout a due colonne e blocco invio |
| 5 | Database conversazioni | **SQLite su volume, modulo `sqlite3`, due tabelle**: `conversazioni(id uuid, titolo, creata_il, aggiornata_il)` e `messaggi(id, id_conversazione, tipo utente\|assistente\|errore, testo, fonti JSON, strumenti JSON, citazioni_scartate JSON, creato_il)`. Titolo «Nuova conversazione» poi i primi 50 caratteri del primo messaggio; elenco per `aggiornata_il`; messaggio utente salvato prima di chiamare l'agente; date UTC ISO | Fonti e strumenti si leggono/scrivono sempre col messaggio e non si interrogano da soli: JSON validato coi modelli Pydantic del contratto = meno tabelle e niente join. Scartati: schema normalizzato (4 tabelle senza vantaggi), Postgres (container in più) |
| 6 | Struttura repo e compose | Cartelle `contratti/` (condiviso: modelli Pydantic, esempi, test di contratto), `rag/`, `agente/`, `app/`. Servizi: `qdrant` (volume `qdrant_dati`) → `mcp` (volume `modelli`) → `agente` (porta 8001, `LMSTUDIO_URL=http://host.docker.internal:1234/v1` + `extra_hosts: host-gateway`); `web` (porta 8000, volume `conversazioni`) **non aspetta** l'agente. Build con `context: .` per copiare `contratti/` | Stessa forma di `feature_rag`; `web` indipendente così con agente o LM Studio giù l'interfaccia si apre e mostra l'errore; un'unica definizione dei contratti installata da tutti |
| 7 | Ingestion nell'avvio | Servizio compose `ingestion` in un **profilo**: `docker compose run --rm ingestion` una volta, poi `docker compose up`. Senza indice `cerca_luoghi` dà `indice_mancante` e l'app resta utilizzabile | Decisione già presa dal ruolo RAG (comando separato) e dalla traccia; l'ingestion automatica in `up` richiederebbe rete e minuti di embedding a ogni primo avvio |
| 8 | Agente finto | Piccola FastAPI in `contratti/` che restituisce gli esempi JSON del contratto 2; servizio compose `agente_finto`: nella fase 1 (branch attuale) è attivo di default; nella fase 2 (dopo il merge) passa al profilo `finto`. Si usa con `AGENTE_URL=http://agente_finto:8001` (da `.env`). Nei test automatici dell'app: `httpx.MockTransport`, nessun servizio | L'app usa sempre lo stesso client HTTP (timeout ed errori provati davvero); vive coi contratti come chiede il `CLAUDE.md` e serve anche al collega 1. Scartato: interruttore interno all'app (non prova la parte HTTP) |

Punti chiave del contratto 2 (dettagli in `docs/contratti.md`):
- Richiesta: `id_conversazione`, `messaggio`, `cronologia` = lista `{ruolo: utente|assistente, testo}`, **solo testo**,
  ultimi `CRONOLOGIA_MAX_MESSAGGI` (default 20). I messaggi di errore non vanno nella cronologia.
- Risposta: `risposta` (Markdown con marcatori `[n]`), `fonti` (`numero, id, documento, sezione, url`, verificate),
  `strumenti` (`nome, argomenti, esito, errore, durata_ms`), `citazioni_scartate`, `errore` (`null` o `{codice, messaggio}`).
- Sempre HTTP 200 con questo JSON; 422 per richiesta non valida.
- Codici di errore: `modello_non_raggiungibile`, `errore_interno` (agente); `agente_non_raggiungibile`,
  `timeout_agente` (app, timeout `AGENTE_TIMEOUT_S` default 120 s). L'app restituisce all'interfaccia lo stesso formato.
- Errori degli strumenti e limite di iterazioni **non** sono errori del turno.

## Da concordare / segnalare al gruppo
- **Collega 1**: il server MCP sta in una cartella propria o dentro `agente/`? (il servizio compose `mcp` resta comunque separato).
- **Contratto 2**: mandare `docs/contratti.md` ai colleghi e farlo confermare, in particolare al collega 1:
  cronologia solo testuale; il revisore numera le citazioni `[n]` e costruisce `fonti`; `GET /health` non deve
  dipendere da LM Studio.
- **Contratto 1**: il formato di `cerca_luoghi` è definito su `feature_rag`; per il contratto 2 servono solo l'`id`
  del passaggio e il formato di errore unico `{errore, messaggio, suggerimenti}`.
- **Desideri del collega 2** (handoff su `feature_rag`, §6b): streaming e strumenti visibili nell'interfaccia. Gli
  strumenti visibili sono coperti dal pannello «Strumenti utilizzati»; lo streaming dei token è stato escluso (motivo
  sopra), resta possibile l'estensione con eventi di avanzamento.
- **Stack di gruppo** su `main` (`docs/HANDOFF.md`): ancora "proposta"; la parte Applicazione la adotta.
- **Due `CLAUDE.md` diversi**: quello di gruppo su `main` e quello del collega 2 su `feature_rag` (scritto per il suo
  ruolo). Al momento del merge vanno riconciliati, non sovrascritti.
- `docs/HANDOFF.md` segnala un push rifiutato (403) da un altro PC: verificare i permessi prima di pushare `feature_app`.

## Stato del piano
Design approvato (`docs/superpowers/specs/2026-12-01-applicazione-design.md`), piano scritto, Task 1–7 completati e verificati nel browser,
Task 8 (integrazione con gli altri ruoli) in attesa del merge.

## Verifica manuale (2026-12-01, `docker compose up --build`, agente finto, Chrome)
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
- nessun errore nella console del browser; `pytest contratti/tests app/tests` → 50 passati.

Nota: con l'agente spento l'avviso arriva dopo alcuni secondi (non misurato con precisione), probabilmente il tempo
della risoluzione del nome del container fermato nel DNS di Docker, non un problema dell'app. Durante la demo
non spaventarsi se l'indicatore di attesa resta qualche secondo.

## Prossimo passo
1. **Push**: il proprietario del repo (`googlecolab6-glitch`) deve aggiungere come collaboratore l'account GitHub
   di questo PC (`simonetamagno25-blip`); poi `git push -u origin feature_app`.
2. Mandare `docs/contratti.md` ai colleghi (in particolare al collega 1) per la conferma del contratto 2.
3. Task 8 (integrazione: qdrant, mcp, agente, ingestion nel compose; agente finto in profilo) dopo il merge dei
   colleghi. Al 2026-12-01 non è ancora possibile: su `origin` c'è solo `feature_rag`, senza Dockerfile, senza
   indice/embedding e senza server MCP; l'agente (collega 1) non ha ancora un branch.
4. Dopo il Task 8: ripetere la lista «Verifica manuale» del README con l'agente reale e LM Studio.

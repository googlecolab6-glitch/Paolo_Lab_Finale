# CLAUDE.md – Assistente di viaggio FVG (Progetto finale ITS, Traccia B)

> Istruzioni per Claude in questo repository. Chi lavora qui segue il **ruolo 1 «Agente e strumenti»**.
> Aggiornato il 2026-12-04 (adottati il contratto 2 del ruolo 3 e il formato di errore del ruolo 2).

## Contesto
- Prototipo per il progetto finale ITS, gruppo di 3 persone, consegna entro il **16 dicembre** via Git.
- Assistente che aiuta un turista a organizzare una visita in Friuli Venezia Giulia usando
  RAG su Wikivoyage (it), meteo e distanze (Open-Meteo), con modello locale su LM Studio.
- Il codice va spiegato alla lavagna da ogni membro: **leggibile, poco "magico", poche dipendenze**,
  commenti dove le scelte non sono ovvie. Sempre la soluzione più semplice che soddisfa i requisiti.
- L'utente deve saper difendere ogni scelta in presentazione: per ogni tecnica spiegare il perché, le
  alternative scartate e i limiti; valutare con numeri e casi concreti, non fermarsi a "funziona".

## Lingua
- Conversazione, README, design doc, piano, commenti, messaggi e rapporto di valutazione: **in italiano**.
- Nomi degli strumenti MCP esattamente: `cerca_luoghi`, `meteo`, `distanza` (`salva_itinerario` facoltativo).

## Ruoli e confini del repository
1. **Agente e strumenti** (questo filone): ciclo dell'agente, prompt di sistema, server MCP, strumenti
   `meteo` e `distanza`, adattatore di `cerca_luoghi`, valutazione end-to-end.
2. **Documenti e retrieval** (collega): ingestion Wikivoyage, chunking, embedding, indice, logica di
   `cerca_luoghi` (pacchetto `rag_fvg`). Scelte su modello di embedding, database vettoriale, chunking:
   **le decide il collega**, qui non si discutono.
3. **Applicazione** (collega): interfaccia web, database conversazioni, compose completo.

Le parti dei ruoli 2 e 3 si toccano solo se l'utente lo chiede. Ci si interfaccia con loro **solo tramite
i contratti** (`docs/contratti.md`); finché i loro moduli non sono pronti si usano i componenti finti
(`CERCA_LUOGHI_FINTO=1`, `AGENTE_FINTO=1`).

## Dove trovare cosa
- `docs/HANDOFF.md` — stato del lavoro, decisioni con i motivi, prossimi passi. **Leggerlo a inizio
  sessione e aggiornarlo a fine sessione.**
- `docs/traccia.md` — testo della traccia (requisiti ufficiali: in caso di dubbio vale questo).
- `docs/contratti.md` — contratto 2 (`POST /chat`, `GET /health`), scritto dal ruolo 3; rimando al contratto 1
  del ruolo 2 (README di `feature_rag`); in fondo l'aggiunta del ruolo 1 (codici di `meteo`/`distanza`).
- `docs/superpowers/specs/2026-11-30-agente-e-strumenti-design.md` — design approvato del ruolo 1.
- `docs/superpowers/plans/2026-11-30-agente-e-strumenti.md` — piano in 14 task (completato).
- `contratti/` — pacchetto condiviso `contratti_fvg` (layout `src/`) del ruolo 3: modelli Pydantic, esempi JSON,
  agente finto. **Non riscriverne le definizioni.** Il ruolo 1 vi ha aggiunto solo `strumenti.py` (contratto 1:
  `Passaggio`, `RisultatiCercaLuoghi`, `errore_strumento`, `e_errore`) ed esempi `cerca_luoghi_*.json`.
- `strumenti/` — pacchetto `strumenti_fvg`: server MCP (FastMCP, Streamable HTTP, porta 8002, `/mcp`),
  `meteo`, `distanza`, geocoding, date relative, `cerca_luoghi` finto + segnaposto per `rag_fvg`.
- `agente/` — pacchetto `agente_fvg`: FastAPI (`/chat`, `/health`, porta 8001), ciclo, prompt,
  citazioni, client del modello e client MCP; `agente/valutazione/` script end-to-end e casi.
- `docker-compose.yml` — **provvisorio** (`agente` + `mcp`), sarà sostituito dal compose del ruolo 3.

## Contratti tra componenti
- Definiti nel codice in un unico punto (`contratti/`), documentati in `docs/contratti.md`, con esempi
  e test di contratto.
- **Un contratto cambia solo con una modifica esplicita**, segnalata al gruppo, che aggiorna insieme
  documento (sezione «Modifiche»), definizione condivisa, esempi e test.

## Regole non negoziabili
- Ciclo agente come grafo di LangGraph (`grafo.py`, dal 2026-12-16, richiesta del gruppo; prima scritto a mano), senza
  `create_react_agent`/LangChain; arresto esplicito quando il modello non
  chiede strumenti, **numero massimo di iterazioni configurabile**; al limite risposta controllata fissa.
- **Citazioni verificate nel codice**: etichette `F1`, `F2`… sui risultati di `cerca_luoghi` del turno;
  le fonti mostrate vengono solo da quei risultati; citazioni non riscontrabili rimosse con nota.
- Calcoli deterministici nel codice, mai dal modello: date relative («sabato» = prossima occorrenza
  **incluso oggi**, fuso Europe/Rome), distanze (emisenoverso / haversine, in linea d'aria).
- Ogni strumento restituisce **sempre** JSON conforme (riuscito, senza `ok`, oppure
  `{"errore": "<codice minuscolo>", "messaggio": ..., "suggerimenti": [...]}`);
  nessuna eccezione esce da uno strumento né da `/chat`.
- Orari, prezzi e recapiti solo se presenti nei passaggi, con l'avvertenza che possono non essere
  aggiornati. Località fuori corpus dichiarate come non coperte.
- Tutto parte con `docker compose up`; LM Studio sull'host è l'unico prerequisito esterno.
- Fonte Wikivoyage citata (licenza CC BY-SA) in interfaccia e README.

## Flusso di lavoro
- Processo superpowers: brainstorming → design approvato → piano → esecuzione con TDD, revisione dopo
  ogni task, revisione finale del ramo, verification-before-completion.
- **Decisioni: proporre, non imporre.** Le scelte di design le approva l'utente; quando ci sono varianti,
  prevedere il test e misurare.
- I test automatici non usano rete né LM Studio (`httpx.MockTransport`, modello e strumenti finti).
  Lo script di valutazione gira invece contro LM Studio reale.
- File durevoli (script, risultati dei test, rapporti) nel progetto, non in cartelle temporanee.

## Git
- Si lavora su `feature/agente-e-strumenti`; a fine blocco merge `--no-ff` su `dev`; **`main` non si tocca**.
- **Commit locali a fine task autorizzati** (decisione dell'utente del 2026-11-30): messaggio in italiano,
  `git add` con percorsi espliciti, chiusura con la riga `Co-Authored-By` indicata dalla sessione.
- **Nessun push senza richiesta esplicita.** Il ramo segue `origin/feature/agente-e-strumenti`
  (il 403 di prima è risolto dal 2026-12-06).
- Non committare: `.env`, `CLAUDE.collega-ruolo2.md`, `.superpowers/`, dati scaricati (`data/`):
  sono in `.gitignore`.

## Ambiente
- Windows 11, nessuna GPU NVIDIA; Docker; LM Studio sull'host (`http://localhost:1234/v1`, dai container
  `http://host.docker.internal:1234/v1`). Modello suggerito: Qwen3 8B.
- Python 3.14 in locale (immagini Docker `python:3.12-slim`); venv `.venv/` alla radice.
- `mcp<2` obbligatorio: il codice usa l'API 1.x (`mcp.server.fastmcp.FastMCP`), rinominata nella 2.x.
- Installazione editable in **modalità compat**: con quella predefinita, lanciando pytest dalla radice i
  test di `agente/` non trovano i moduli `tests` e `valutazione` (verificato il 2026-12-04).
- `agente` fissa `fastapi==0.165.0` e `opentelemetry-api==1.45.2`: con `opentelemetry-api` 1.46.0 ogni
  richiesta a FastAPI risponde 500 (visto nel container il 2026-12-04).

## Comandi
Preparazione (una volta, dalla radice):
```bash
python -m venv .venv
.venv/Scripts/python -m pip install pytest
.venv/Scripts/python -m pip install -e ./contratti -e ./strumenti -e ./agente --config-settings editable_mode=compat
```
Test (nessuna rete né LM Studio; su Windows serve `PYTHONIOENCODING=utf-8`):
```bash
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest contratti/tests strumenti/tests agente/tests -q
```
Avvio (serve `.env`, copiato da `.env.example`):
```bash
docker compose up --build -d
curl -s localhost:8001/health
docker compose down
```
Valutazione end-to-end (LM Studio acceso con il modello caricato, stack avviato):
```bash
cd agente && ../.venv/Scripts/python -m valutazione.valuta [--ripetizioni N]   # risultati in agente/valutazione/risultati/
```

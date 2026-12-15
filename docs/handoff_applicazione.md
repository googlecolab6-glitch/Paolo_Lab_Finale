# Handoff – ruolo Applicazione (sito web)

> Passaggio di consegne per il ruolo **Applicazione**: interfaccia web, database delle conversazioni, integrazione
> con l'agente, Docker Compose. Chi riprende il lavoro (persona o nuova sessione di Claude) parte da qui.
> Aggiornarlo a ogni passo importante.

| | |
|---|---|
| **Ultimo aggiornamento** | 2026-12-13 sera |
| **Dove sta il codice del sito** | Ramo **`integrazione-e-avvio-con-docker`**, commit `bf6932b` (pushato): sito unito ad agente, strumenti e RAG, con lo streaming di Elia **e** le funzioni nuove e la grafica del 13/12 (§ 12). `sito-funzioni-e-grafica` è allo stesso commit ed è chiuso: non serve più. `feature_app` è la versione vecchia, solo storia |
| **Questo file** | Aggiornato sul ramo d'integrazione; la copia su `feature_app` è ferma a prima del § 12 |
| **Stato** | Sistema completo avviato con Docker e LM Studio: **il sito funziona** e su http://localhost:8000 gira la versione nuova (contenitore `web` ricostruito il 13/12). La domanda d'esempio della traccia esce male, ma per cause di agente e RAG (§ 6.2) |
| **Test** | `pytest contratti/tests app/tests` → **101 passati** |
| **`main`** | Ancora fermo al 24/11: l'unione finale è da decidere col gruppo |
| **Consegna** | **16 dicembre 2026**, con presentazione ai professori |
| **Repository** | `https://github.com/googlecolab6-glitch/Paolo_Lab_Finale` (pubblica; in questa cartella il remoto si chiama `origin`) |

## 0-bis. Modifiche di Elia (2026-12-14, committate e pushate in 84a45a5)

- Durante il turno si vede solo «Sto pensando…» con il cronometro, non più i passi degli strumenti; la bozza è già formattata.
- Nelle risposte finite c'è il pulsante «Mostra ragionamento»; «Strumenti utilizzati» resta com'era.
- Funzioni pure in `static/testo.js`, provate con `node --test app/tests/test_testo.js` (le lancia anche pytest, se c'è Node).
- Dal 13-12: conversazioni fissate con la puntina e cache di `app.js` e `stile.css` corretta. Contratti invariati.

## 0. Ripartire da qui (2026-12-13 sera)

**Fatto oggi:**
- Test dello streaming corretto con l'ok di Elia (`d69c934`, § 6.1).
- Funzioni nuove e grafica per la presentazione (§ 12): rinomina ed eliminazione delle conversazioni, pagina
  d'accoglienza con 4 domande d'esempio cliccabili, cronometro e nota durante l'attesa, icone degli strumenti, fonti
  come schede con i `[n]` cliccabili, colori della bandiera FVG. Commit `6cc58c5`, `da45112`, `bf6932b`.
- Su indicazione di Simone il ramo è stato **unito nel ramo d'integrazione** (avanti veloce, senza conflitti) e
  pushato, senza aspettare Elia.

**Da fare, in ordine:**
1. **Avvisare Elia e Giacomo** che il ramo d'integrazione ha il sito nuovo (devono fare `git pull` prima di lavorarci).
2. **Giro dal browser** della lista «Verifica manuale» del README col sistema vero (§ 11 punto 2), più le funzioni
   nuove: rinomina, eliminazione con conferma, domanda d'esempio dalla pagina d'accoglienza, `[n]` → scheda.
3. **Preparare la demo per i professori:** scegliere 2–3 domande che riescono (quelle della pagina d'accoglienza
   sono casi ok della batteria) e farle partire **prima** di spiegare, perché ogni risposta dura 4–12 minuti su CPU;
   intanto mostrare passi degli strumenti, cronometro e conversazioni salvate.
4. **Ripassare** streaming (§ 3) e funzioni nuove (§ 12) per saperli spiegare alla lavagna.
5. **Unione finale su `main`** col gruppo (§ 11 punto 4).

**Da sapere:**
- `.impeccable/` nella radice è la configurazione di uno strumento di controllo della grafica usato da Claude: non
  va committata.
- L'estensione di Chrome per Claude non era collegata: le prove sono state fatte con un Chrome senza finestra
  pilotato da uno script temporaneo (non nel progetto). Per rifarle, collegare l'estensione o provare a mano.
- Per provare il sito senza toccare il database vero: copiarlo con
  `docker cp assistente-fvg-web-1:/dati/conversazioni.db <cartella>/`, poi
  `DB_PERCORSO=<cartella>/conversazioni.db AGENTE_URL=http://localhost:8001 .venv/Scripts/python -m uvicorn --factory app_fvg.principale:crea_app --port 8010`.

## 1. Provare tutto in 10 minuti

Prerequisiti: **Docker Desktop acceso** e **LM Studio** con `qwen/qwen3-8b` caricato (contesto ≥ 8192) e il server
avviato sulla porta 1234.

```bash
git fetch
git switch integrazione-e-avvio-con-docker        # la prima volta: git switch -c integrazione-e-avvio-con-docker --track origin/integrazione-e-avvio-con-docker
git pull
docker compose up -d --build     # build ~3-5 min la prima volta
docker compose ps                # qdrant, mcp, agente, web devono essere "Up"
# aprire http://localhost:8000
docker compose down              # MAI con -v: cancella conversazioni, modello bge-m3 e Qdrant
```

- Il sito risponde subito. `cerca_luoghi` è pronto solo dopo che il servizio `mcp` ha caricato l'indice e scaricato
  bge-m3 (2,2 GB): il 13/12 ci sono voluti **~4,5 minuti** al primo avvio. Prima risponde `indice_in_preparazione`;
  `meteo` e `distanza` funzionano già.
- Le risposte sono **lente su CPU**: 4 minuti per una distanza, **12 minuti** per la domanda d'esempio della traccia.
  Mentre aspetti la pagina mostra i passi (strumenti) e la bozza del testo.
- Sito da solo, senza LM Studio: `AGENTE_URL=http://agente_finto:8001 docker compose --profile finto up -d web agente_finto`.

Test senza rete né LM Studio (dalla radice, Git Bash; su Windows `.venv/Scripts/python`):

```bash
pip install -e "./contratti[finto,test]" -e "./app[test]"
python -m pytest contratti/tests app/tests
```

## 2. Cosa è successo dal 2026-12-04

- Giacomo (ruolo 1) ha adeguato agente e strumenti al **contratto 2** scritto da noi (porta 8001, `POST /chat`,
  `GET /health`, `fonti` costruite dall'agente, codici di errore minuscoli). Il server MCP è nella cartella
  `strumenti/`, porta 8002. Le tre domande del messaggio del 2026-12-04 sono quindi chiuse nei fatti.
- Elia (ruolo 2) ha fatto l'**integrazione** (il nostro «Task 8», da lui chiamato Task 10) sul ramo
  `integrazione-e-avvio-con-docker`: ha unito `feature_app`, `feature_rag` e il ramo dell'agente, scritto il compose
  unico e aggiunto lo **streaming** nel sito e nell'agente. Ha poi fatto una batteria di 47 casi end-to-end:
  39/47 ok (README del ramo, «Esiti della batteria»).
- Restano fuori dal ramo d'integrazione gli **ultimi 4 commit di Giacomo** su `feature/agente-e-strumenti`
  (meteo ICON 2i, «in linea d'aria», geocoding di `Cividale_del_Friuli`): l'unione ha conflitti in `README.md`,
  `strumenti_fvg/cerca_luoghi.py`, `strumenti_fvg/server.py`, `contratti/tests/test_strumenti.py`. Tocca a loro.

## 3. Cosa ha cambiato Elia nella nostra parte

Da conoscere bene: alla lavagna lo streaming lo possono chiedere a noi.

| File | Modifica |
|---|---|
| `contratti/src/contratti_fvg/modelli.py` | **Estensione del contratto 2**: eventi dello streaming `EventoTesto`, `EventoStrumentoInizio`, `EventoStrumentoFine`, `EventoFine` (discriminati da `tipo`), più `evento_sse()` e `leggi_evento()`. L'ultimo evento è sempre `fine` e contiene la stessa `RispostaChat` di `POST /chat` |
| `app/src/app_fvg/client_agente.py` | `chiedi_in_streaming()`: `POST /chat/stream` all'agente, legge le righe `data:` e restituisce gli eventi. Come `chiedi`, **non solleva mai eccezioni**: ogni guasto diventa un `EventoFine` con `errore`. Connessione: timeout di 10 s; `AGENTE_TIMEOUT_S` vale **fra un evento e il successivo**, non per tutto il turno |
| `app/src/app_fvg/config.py` | `AGENTE_TIMEOUT_S` predefinito da 120 a **660 s** (chiamata lenta del modello, 600 s, più un margine) |
| `app/src/app_fvg/principale.py` | Nuovo endpoint **`POST /api/conversazioni/{id}/messaggi/stream`** (server-sent events). `prepara_turno()` è in comune con l'endpoint normale: 404, cronologia letta prima, messaggio dell'utente salvato. Il generatore gira nel threadpool con `_nel_threadpool()`, che **chiude sempre il generatore** quando il browser si disconnette, così si chiude anche la connessione con l'agente. La risposta di `fine` viene salvata nel database |
| `app/src/app_fvg/static/app.js`, `stile.css` | Riquadro «turno in corso»: passi degli strumenti con durata e una **bozza di testo semplice** (mai HTML), svuotata a ogni `strumento_inizio`. A `fine` la bozza sparisce e la conversazione viene riletta dal server, che mostra la versione verificata con fonti e «Strumenti utilizzati». `fetch` con lettore dello stream, perché `EventSource` fa solo GET |
| `app/tests/test_streaming.py` | 23 test nuovi dello streaming (client, endpoint, chiusura del generatore) |
| `docker-compose.yml` | Compose unico: `web` (8000), `agente` (8001), `mcp` (8002, immagine `assistente-fvg-strumenti`), `qdrant` (v1.20.0), `ingestion` nel profilo `ingestion`, `agente_finto` nel profilo `finto`. Volumi `conversazioni`, `modelli`, `qdrant_dati`. Funziona **senza `.env`** (tutti i valori predefiniti nel compose; elenco commentato in `.env.example`) |

**Decisione 2 superata.** Il 2026-12-01 avevamo scelto «niente streaming dei token», per non mostrare citazioni poi
scartate. La soluzione di Elia lo rispetta comunque: la bozza è provvisoria, senza Markdown né fonti, e alla fine
viene sostituita dalla risposta verificata.

## 4. Mappa del codice del sito (ramo d'integrazione)

```
contratti/src/contratti_fvg/
  modelli.py        contratto 2 (RichiestaChat, RispostaChat, Fonte, ...) + eventi dello streaming
  strumenti.py      contratto 1 (cerca_luoghi, formato di errore unico), aggiunto dal ruolo 1
  esempi/*.json     esempi ufficiali dei due contratti
  agente_finto.py   FastAPI finta (POST /chat, GET /health)
app/src/app_fvg/
  config.py         Impostazioni da variabili d'ambiente
  db.py             SQLite: conversazioni e messaggi (fonti/strumenti come JSON validato), rinomina, eliminazione
  client_agente.py  chiedi() e chiedi_in_streaming(): mai eccezioni, guasti -> errori del contratto
  schemi.py         modelli dell'API dell'app verso il browser (ModificaConversazione: titolo di 1–100 caratteri e/o fissata)
  principale.py     crea_app(): /, /health, /api/conversazioni (GET, POST), /api/conversazioni/{id} (GET, PATCH
                    rinomina, DELETE), /api/conversazioni/{id}/messaggi (POST) e .../messaggi/stream (POST, SSE)
  static/           index.html, app.js, stile.css, vendor/ (marked + DOMPurify copiati nel repo)
app/tests/          test db, client (httpx.MockTransport), API (TestClient), streaming — 101 con contratti/tests
docs/claude/CLAUDE-applicazione.md   il CLAUDE.md del nostro ruolo (spostato lì da Elia nell'unione)
```

## 5. Verifica del 2026-12-13 (sistema vero, Docker 29.6.1, LM Studio con qwen/qwen3-8b, solo CPU)

- `docker compose up -d --build`: build e avvio ok, i 4 servizi "Up", `web` e `agente` "healthy".
- **Distanza**: «Quanto dista Cividale del Friuli da Udine?» → «**14,9 km** in linea d'aria», strumento `distanza`
  ok in 286 ms; turno intero **255 s**.
- **Streaming**: la domanda d'esempio della traccia via `/messaggi/stream` → 280 eventi (275 `testo`, 2 strumenti,
  1 `fine`), turno di **720 s**; la risposta finale è salvata nel database.
- **Persistenza**: le conversazioni nuove compaiono in `GET /api/conversazioni` insieme a quelle del 2026-12-01.
- **Da fare dal browser** (non ancora rifatta col sistema vero): la lista «Verifica manuale» del README
  (pannello strumenti, fonti cliccabili, LM Studio spento, `docker compose stop agente`, nessun errore in console).

## 6. Problemi aperti

### 6.1 Test dello streaming che falliva — RISOLTO il 2026-12-13 (commit `d69c934`)

`app/tests/test_streaming.py::test_nel_threadpool_chiude_il_generatore_se_la_risposta_e_cancellata` fallisce
**sempre**: `ValueError: generator already executing`. Succede su Windows con Python 3.13/3.14 e anche in un
container `python:3.12-slim` su Linux; cambiare la versione di anyio (4.12, 4.15, 4.16) non cambia niente.

**Causa (verificata):** il test simula la disconnessione con `asyncio` puro (`compito.cancel()`). Quella
cancellazione non aspetta il thread che sta eseguendo `next()`, quindi `generatore.close()` arriva mentre il
generatore è ancora in esecuzione. Starlette invece, quando il browser si disconnette, cancella con
`task_group.cancel_scope.cancel()` di **anyio**: `run_sync` gira in un cancel scope schermato, il thread finisce il
suo `next()` e poi `close()` funziona. Riprodotto il caso come fa Starlette (task group di anyio + `cancel_scope.cancel()`):
**il generatore si chiude correttamente**. Quindi il codice di `_nel_threadpool` è giusto e il test è sbagliato.

**Correzione (fatta con l'ok di Elia, commit `d69c934` sul ramo d'integrazione, pushato):** il test ora cancella
come Starlette, con `anyio.create_task_group()` e `gruppo.cancel_scope.cancel()`, al posto di
`asyncio.create_task()` e `compito.cancel()`. Il test tiene un riferimento al generatore, così a chiuderlo può
essere solo `_nel_threadpool` e non il garbage collector. Controlla che il generatore venga chiuso e che `"c"` non
venga mai chiesto. Il codice di `_nel_threadpool` **non è cambiato**.

Verifiche: il test passa 5 volte su 5; togliendo per prova `generatore.close()` da `_nel_threadpool` il test
**fallisce** (`assert [] == [True]`), quindi controlla davvero la chiusura; `pytest contratti/tests app/tests` →
88 passati su Windows (Python 3.13 e 3.14) e in un container `python:3.12-slim`.

### 6.2 Domanda d'esempio della traccia (non è del sito)

«Sabato prevedo di visitare Cividale del Friuli e una seconda località nelle vicinanze: quali soluzioni sono
consigliate in caso di pioggia?» (caso `g01` della batteria di Elia, già ko 2 volte su 2):
- `meteo` non viene chiamato e il modello inventa posti («Castello di San Vito», «San Vito di Cadore»…) → Giacomo;
- `cerca_luoghi` con Cividale e `sezione="Cosa fare"` dà `nessun_risultato`; l'unica fonte mostrata è
  «Magredi del Cellina» → Elia;
- il RAG ha il filtro `al_coperto` (`rag/src/rag_fvg/ricerca.py`), ma lo strumento MCP `cerca_luoghi` non lo offre
  all'agente → Giacomo ed Elia.

Il sito fa il suo lavoro: mostra la risposta, la fonte verificata e l'avviso «Una citazione non verificabile è
stata rimossa» (3 citazioni scartate).

## 7. Decisioni del ruolo (aggiornate)

| # | Decisione | Scelta |
|---|---|---|
| 1 | Confine app ↔ agente | Agente = servizio HTTP separato **senza memoria**; la cronologia la tiene l'app |
| 2 | Streaming | ~~Niente streaming~~ → **streaming con bozza provvisoria**, sostituita a fine turno dalla risposta verificata (Elia, 2026-12-08) |
| 3 | Contratto 2 | `docs/contratti.md` + estensione degli eventi (§ 3) |
| 4 | Stack | FastAPI + HTML/JS/CSS semplici, `marked` + `DOMPurify` copiati nel repo, niente npm |
| 5 | Database | SQLite su volume, modulo `sqlite3`, tabelle `conversazioni` e `messaggi` (fonti/strumenti in JSON validato) |
| 6 | Compose | Unico; `web` **non aspetta** l'agente, così la pagina si apre anche con agente o LM Studio giù |
| 7 | Ingestion | Non serve all'avvio: l'indice pronto è nella repo (`rag/indice/`); il servizio `ingestion` resta nel profilo `ingestion` |
| 8 | Agente finto | In `contratti/`, servizio `agente_finto` nel profilo `finto` |

## 8. Contratto 2 in breve

- `POST /chat`: richiesta `id_conversazione`, `messaggio`, `cronologia` (solo testo, ultimi `CRONOLOGIA_MAX_MESSAGGI`,
  predefinito 20; i messaggi di errore non vanno nella cronologia). Risposta sempre HTTP 200: `risposta` (Markdown
  con `[n]`), `fonti` verificate, `strumenti`, `citazioni_scartate`, `errore` (`null` o `{codice, messaggio}`).
- `POST /chat/stream`: gli stessi dati come eventi SSE (`testo`, `strumento_inizio`, `strumento_fine`, `fine`).
- Codici di errore: `modello_non_raggiungibile`, `errore_interno` (agente); `agente_non_raggiungibile`,
  `timeout_agente` (app). Errori degli strumenti e limite di iterazioni **non** sono errori del turno.
- Un contratto cambia solo con una modifica esplicita, segnalata al gruppo, che aggiorna insieme documento,
  modelli, esempi e test.

## 9. Trappole note

- `docker compose down -v` **cancella** conversazioni, bge-m3 e Qdrant: sempre `down` senza `-v`.
- **Fermare lo stack dal ramo giusto**: i comandi `docker compose` leggono il `docker-compose.yml` del ramo in uso.
  Con lo stack d'integrazione acceso e `feature_app` aperto, il compose vecchio non conosce `agente`, `mcp` e
  `qdrant`. Prima di `down`, tornare su `integrazione-e-avvio-con-docker`.
- Sul ramo d'integrazione il `CLAUDE.md` in radice è **quello di Elia** (dice «l'utente ha il ruolo Documenti e
  retrieval»): non vale per noi. Il nostro è `docs/claude/CLAUDE-applicazione.md`.
- `curl` da Git Bash manda male le lettere accentate scritte nel comando («località» → `There was an error parsing
  the body`): per provare l'API, scrivere il JSON in un file UTF-8 e usare `--data-binary @file.json`. Non è un
  difetto del sito.
- Con l'agente spento l'avviso arriva dopo qualche secondo (timeout di connessione di 10 s): normale.
- Il nome del progetto Compose è fisso (`assistente-fvg`): i volumi restano gli stessi anche cambiando cartella.

## 10. Messaggio per il gruppo (preparato il 2026-12-13)

> Ciao ragazzi, ho provato il ramo d'integrazione: si avvia e il sito funziona. Da sistemare prima del 16:
>
> 1. **Domanda d'esempio della traccia (pioggia a Cividale) esce male:** `meteo` non viene chiamato e il modello
>    inventa posti (Giacomo). `cerca_luoghi` con Cividale + «Cosa fare» non trova niente (Elia). Il filtro
>    `al_coperto` c'è nel RAG ma lo strumento MCP non lo offre all'agente (Giacomo + Elia).
> 2. **Test streaming** (`test_streaming.py`) fallisce sempre: il codice è giusto, è il test che cancella in modo
>    diverso da Starlette. Elia, se ti va bene lo correggo io.
> 3. **Ultimi 4 commit di Giacomo** (meteo ICON, Cividale_del_Friuli) non sono nel ramo d'integrazione: unendoli ci
>    sono conflitti in 4 file.
> 4. **`main`** è ancora vuoto: quando facciamo l'unione finale?

**Risposte:** punto 2 → Elia ha dato l'ok, test corretto (§ 6.1). Punti 1, 3 e 4: in attesa.

Da aggiungere al prossimo messaggio: «Ho unito nel ramo d'integrazione il sito nuovo (rinomina/eliminazione delle
conversazioni, pagina d'accoglienza, cronometro, fonti come schede, grafica nuova). Fate `git pull` prima di lavorarci;
per vederlo: `docker compose up -d --build web`.»

## 11. Prossimi passi

1. ✅ Test dello streaming corretto e pushato sul ramo d'integrazione (`d69c934`, § 6.1), con l'ok di Elia.
2. **Rifare dal browser la lista «Verifica manuale»** del README con il sistema vero: pannello strumenti con durate,
   fonti cliccabili, bozza che sparisce a fine turno, LM Studio spento → avviso, `docker compose stop agente` →
   avviso «non raggiungibile», conversazioni dopo `down` + `up`, console senza errori. Annotare l'esito qui (§ 5).
3. **Ripassare lo streaming** (§ 3) per saperlo spiegare alla lavagna: `chiedi_in_streaming`, `_nel_threadpool`,
   riquadro «turno in corso» in `app.js`.
4. **Unione finale su `main`** insieme al gruppo, dopo l'unione dei commit di Giacomo: rilanciare i test e
   `docker compose up -d --build` sul risultato prima di consegnare.
5. ✅ Rinomina ed eliminazione delle conversazioni + grafica (§ 12), sul ramo `sito-funzioni-e-grafica`.
6. ✅ `sito-funzioni-e-grafica` pushato e unito nel ramo d'integrazione (avanti veloce, 2026-12-13); contenitore `web`
   ricostruito con `docker compose up -d --build web` e sito aperto nel browser. Resta da avvisare Elia e Giacomo
   che il ramo d'integrazione ha il sito nuovo.

## 12. Funzioni nuove e grafica (2026-12-13 sera)

Obiettivo dell'utente: far bella figura nella **presentazione ai professori**. Le risposte su CPU durano minuti, quindi si è
curata anche l'attesa, non solo la risposta.

| Cosa | Dove | Note |
|---|---|---|
| Rinomina | `PATCH /api/conversazioni/{id}` `{"titolo"}` (1–100 caratteri, spazi tolti) → 200 con la conversazione, 404, 422 | `db.rinomina_conversazione`: non cambia `aggiornata_il` (l'ordine dell'elenco resta quello dei messaggi). Il titolo dal primo messaggio si scrive solo se il titolo è ancora «Nuova conversazione» |
| Eliminazione | `DELETE /api/conversazioni/{id}` → 204, 404 | `db.elimina_conversazione`, messaggi via `ON DELETE CASCADE`. `salva_risposta` ignora una conversazione eliminata nel frattempo (altrimenti la chiave esterna interromperebbe lo streaming). Nel sito: conferma dentro la voce (fuoco su «Annulla», niente `confirm()` del browser), cestini bloccati durante un turno |
| Pagina d'accoglienza | `index.html` `.benvenuto` | Profilo SVG Alpi → colline → Adriatico, 4 domande d'esempio cliccabili (Barcolana, meteo sabato a Udine, Cividale–Gorizia, vino del Carso: casi ok della batteria), una per strumento. «Nuova conversazione» non crea doppioni vuoti |
| Attesa | `app.js` `avviaCronometro` | Cronometro m:ss; dopo 45 s la nota «senza scheda grafica: alcuni minuti». Passi degli strumenti con icona |
| Fonti | `app.js` `mostraFonti`, `collegaCitazioni` | Una scheda per fonte (numero oro, documento, sezione). I `[n]` del testo diventano numeri cliccabili verso la scheda, **solo** se `n` è nelle fonti verificate; si lavora sui nodi di testo dopo DOMPurify (nessun HTML nuovo dal modello) |
| Strumenti utilizzati | `app.js` `mostraStrumenti` | Riga leggibile con icona + sotto la chiamata esatta (`nome {argomenti}`) |
| Grafica | `stile.css` | Blu della bandiera FVG (`--notte` #12305a, `--adriatico` #1f5fa8) e oro dell'aquila (`--oro` #e3b23c), sfondo `--cielo` #eef3f7; font di sistema; `prefers-reduced-motion` rispettato; layout per telefono |

Verifiche: 13 test nuovi (6 db, 7 API) scritti prima del codice, **101 passati**. Prova in un Chrome senza finestra pilotato
con il protocollo di debug (l'estensione non era collegata), sito locale su 8010 contro l'agente vero, con una **copia** del
database: rinomina, conferma ed eliminazione (si apre la più recente rimasta), rimando `[1]` → scheda evidenziata, pannello
strumenti, layout a 390 px, turno vero «Quanti km… Cividale… Gorizia?» (cronometro, nota a 1:00, cestini bloccati, risposta
22,3 km), console senza errori. Il database del volume Docker non è stato toccato.
Nota: `valutazione/test_batteria_integrazione.py` (di Elia) non parte nel venv perché manca PyYAML: c'era già prima.

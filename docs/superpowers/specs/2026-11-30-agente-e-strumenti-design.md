# Design – Ruolo 1: Agente e strumenti

> Stato: **approvato** (2026-11-30).
> Riferimenti: traccia completa in `docs/traccia.md`, contratti approvati in `docs/contratti.md`,
> decisioni e motivi in `docs/HANDOFF.md`.

## 1. Intento

Il ruolo 1 costruisce il "cervello" dell'assistente di viaggio per il FVG: l'**agente** che dialoga con il
modello locale (LM Studio) e gli **strumenti** che il modello può usare (`cerca_luoghi`, `meteo`,
`distanza`), esposti da un server MCP. Riceve i messaggi dall'applicazione (ruolo 3) secondo il
contratto 2 e usa la ricerca sui documenti del ruolo 2 secondo il contratto 1.

Il codice va spiegato alla lavagna: **leggibile, poco "magico", poche dipendenze**, la soluzione più
semplice che soddisfa i requisiti.

## 2. Obiettivi, non-obiettivi, anti-obiettivi

**Obiettivi**
- Far funzionare end-to-end la richiesta d'esempio: «Sabato prevedo di visitare Cividale del Friuli e
  una seconda località nelle vicinanze: quali soluzioni sono consigliate in caso di pioggia?»
- Ciclo agente con condizione di arresto esplicita e limite di iterazioni configurabile.
- Strumenti `meteo` e `distanza` deterministici, testati, con errori gestiti nel formato unico.
- Citazioni verificate nel codice; date relative risolte nel codice.
- Componenti finti per lavorare in parallelo con i ruoli 2 e 3.
- Script di valutazione end-to-end contro LM Studio reale (7 tipologie di caso della traccia).

**Non-obiettivi**
- Ingestion, chunking, embedding, indice, logica di `cerca_luoghi` (ruolo 2).
- Interfaccia web, database delle conversazioni, `docker-compose.yml` (ruolo 3; il ruolo 1 fornisce i
  Dockerfile dei suoi servizi e le variabili d'ambiente che servono).
- Streaming (estensione finale, non nel blocco base); `salva_itinerario` (facoltativo, solo a fine lavoro).
- Autenticazione e utenti (fuori perimetro).

**Anti-obiettivi** (sarebbe un fallimento anche se "funziona")
- Il modello fa calcoli: date, distanze, giorni della settimana.
- Fonti mostrate che non vengono dai risultati reali di `cerca_luoghi` del turno.
- Il sistema si blocca o va in errore non gestito con LM Studio spento o Open-Meteo irraggiungibile.
- Codice "furbo" o framework pesanti che il gruppo non sa spiegare (niente LangGraph/LangChain).

## 3. Vincoli

- Python 3.12; dipendenze principali: `fastapi`, `uvicorn`, `pydantic`, `openai`, `mcp`, `httpx`
  (già dipendenza di `openai` e `mcp`), `pytest` per i test.
- LM Studio sull'host, raggiunto dai container tramite URL in `.env`
  (es. `http://host.docker.internal:1234/v1`).
- Test automatici senza rete né LM Studio: modello finto, Open-Meteo finto (risposte HTTP simulate).
- Fuso orario Europe/Rome per tutte le date (`zoneinfo`).
- Nomi strumenti esattamente: `cerca_luoghi`, `meteo`, `distanza` (`salva_itinerario` eventuale).
- Contratti di `docs/contratti.md`: si cambiano solo con modifica esplicita segnalata al gruppo.

## 4. Approcci considerati (decisi in brainstorming)

| Tema | Scelto | Scartati e perché |
|---|---|---|
| Ciclo agente | Scritto a mano (~100 righe): `for` fino a `MAX_ITERAZIONI`, si ferma quando il modello non chiede strumenti | LangGraph/simili: più "magici", più dipendenze, difficili da spiegare alla lavagna |
| Agente ↔ MCP | Server MCP in container separato, trasporto Streamable HTTP | stdio: obbligherebbe agente e server nello stesso container |
| Integrazione RAG | **Strada A**: il server MCP importa il pacchetto Python del ruolo 2 (`rag_fvg`) ed espone `cerca_luoghi` accanto a `meteo` e `distanza` | Strada B (server MCP separato del ruolo 2): un container e una connessione in più senza vantaggi |
| Date relative | **Strada B**: `meteo` accetta data ISO o parola (`oggi`, `domani`, `dopodomani`, `lunedì`…`domenica`) e la risolve il codice | A: calcolo fatto dal modello (vietato); C: strumento `risolvi_data` in più |
| Citazioni | **Strada A**: etichette `F1`, `F2`… assegnate dall'agente, il modello cita `[Fn]`, il codice verifica e costruisce le fonti | B: elenca anche fonti non usate; C: risposta JSON poco affidabile con modelli piccoli |
| Streaming | No nel blocco base | La verifica delle citazioni avviene a risposta completa |

## 5. Architettura del ruolo 1

```
 applicazione (ruolo 3)
        │  POST /chat  (contratto 2)
        ▼
 ┌───────────── container "agente" ─────────────┐
 │ FastAPI /chat → ciclo agente → verifica fonti │──▶ LM Studio sull'host (API OpenAI)
 └───────────────────────┬──────────────────────┘
                         │  MCP, Streamable HTTP
                         ▼
 ┌───────────── container "mcp" ─────────────────┐
 │ server MCP: cerca_luoghi │ meteo │ distanza    │──▶ Open-Meteo (forecast + geocoding)
 │   (cerca_luoghi → pacchetto rag_fvg del ruolo 2, oppure versione finta)          │
 └───────────────────────────────────────────────┘
```

**L'agente non salva nulla**: ogni `POST /chat` contiene la cronologia (contratto 2).

### Struttura delle cartelle (proposta, mia scelta)

```
contratti/            codice CONDIVISO: modelli Pydantic dei contratti + esempi JSON
  esempi/             esempi di docs/contratti.md, usati da finti componenti e test di contratto
agente/               ruolo 1 – servizio "agente"
  agente_fvg/         app FastAPI, ciclo, prompt, citazioni, client modello, client MCP, agente finto
  valutazione/        script end-to-end contro LM Studio reale + casi di prova
  tests/
  Dockerfile
strumenti/            ruolo 1 – servizio "mcp"
  strumenti_fvg/      server MCP, meteo, distanza, geocoding, date relative, adattatore cerca_luoghi
  tests/
  Dockerfile
```
Le cartelle dei ruoli 2 e 3 le decidono i colleghi. `contratti/` è l'unico codice condiviso.

### Blocco comune (a carico del ruolo 1, approvato 2026-11-30)
Prima dei lavori in parallelo, il ruolo 1 costruisce:
- `contratti/`: pacchetto Python installabile (`pip install ./contratti`) con i modelli Pydantic dei due
  contratti e del formato di errore unico (codici compresi), più gli esempi JSON di `docs/contratti.md`
  in `contratti/esempi/`;
- test di contratto sugli esempi (gli esempi sono validi per i modelli); i test che un componente reale
  produce/accetta il formato li scrive ogni ruolo nel proprio filone, importando `contratti`;
- un `docker-compose.yml` **provvisorio** con soli `agente` e `mcp`, finché il ruolo 3 non consegna il
  compose completo (che poi lo sostituisce). Le immagini si costruiscono con la radice del repository
  come contesto, così possono installare `contratti/` (e, per `mcp`, il pacchetto del ruolo 2).

## 6. Agente

### 6.1 Servizio HTTP
- `POST /chat`: richiesta e risposta del contratto 2. Risponde sempre con JSON del contratto 2
  (anche in errore), stato HTTP 200; richieste malformate → 422 di FastAPI (errore dell'applicazione,
  non dell'utente).
- `GET /salute`: risposta semplice per verificare che il servizio sia su (utile al compose).
- **Agente finto** (per il ruolo 3): con `AGENTE_FINTO=1` in `.env`, `/chat` restituisce la risposta
  d'esempio di `contratti/esempi/` senza chiamare modello né MCP.

### 6.2 Ciclo
1. Messaggi = prompt di sistema + cronologia (contratto 2, solo testi) + nuovo messaggio utente.
2. Per `i` da 1 a `MAX_ITERAZIONI` (da `.env`, predefinito 6):
   - chiama il modello con gli strumenti disponibili (letti dal server MCP all'avvio di ogni richiesta);
   - **se il modello non chiede strumenti → arresto** (`arresto: "risposta"`), si passa alla verifica fonti;
   - altrimenti esegue ogni chiamata richiesta tramite MCP, misura la durata, registra
     nome/argomenti/esito/codice_errore/durata in `strumenti`, e aggiunge il risultato ai messaggi.
     In `argomenti` vanno **gli argomenti così come li ha mandati il modello** (es. `"data": "sabato"`),
     non i valori risolti dallo strumento: mostrano cosa ha deciso il modello, e la data risolta è
     comunque nel risultato di `meteo` (mia scelta).
3. Se si esce per limite: **risposta controllata fissa** (testo predefinito che spiega che la richiesta è
   troppo complessa e invita a riformularla o dividerla), `arresto: "limite_iterazioni"`, `strumenti`
   compilato. Scelto un testo fisso invece di un'ulteriore chiamata al modello: deterministico e
   funziona anche se il modello è il problema.
4. Modello non raggiungibile (errore di connessione o timeout verso LM Studio) → risposta d'errore
   `MODELLO_NON_RAGGIUNGIBILE`. Server MCP non raggiungibile → `ERRORE_INTERNO` con messaggio chiaro.
   Qualsiasi altra eccezione → `ERRORE_INTERNO`; nessuna eccezione esce da `/chat`.

### 6.3 Gestione di tool calling inaffidabile
- Temperatura bassa (predefinita 0,2, da `.env`); descrizioni degli strumenti brevi e precise.
- Argomenti non JSON o non conformi → il risultato rimandato al modello è un errore
  `ARGOMENTI_NON_VALIDI` con messaggio che spiega cosa correggere; il ciclo prosegue e l'unico limite
  ai tentativi è `MAX_ITERAZIONI` (mia scelta: sostituisce il «un solo nuovo tentativo» della proposta di
  stack, perché evita un secondo contatore e un secondo tipo di arresto da spiegare e testare).
- Strumento con nome inesistente → stesso trattamento (`ARGOMENTI_NON_VALIDI`).
- Modelli suggeriti: Qwen3 8B (prima scelta), Qwen2.5 7B Instruct, Llama 3.1 8B Instruct; nome del
  modello da `.env`. Lo script di valutazione serve anche a confrontarli.

### 6.4 Prompt di sistema (contenuti; il testo esatto lo scrive il builder)
- Ruolo: assistente per il turismo in Friuli Venezia Giulia; risponde in italiano.
- Data di oggi e giorno della settimana (Europe/Rome) **solo come informazione**: per il meteo passare a
  `meteo` la parola dell'utente («sabato», «domani») o una data esplicita, mai una data calcolata.
- Usare `cerca_luoghi` per ogni informazione sui luoghi; citare con `[F1]`, `[F2]`… le etichette dei
  risultati; non citare nulla che non provenga dai risultati.
- Se i risultati non contengono l'informazione: dichiarare l'assenza di evidenze, non inventare.
- Orari, prezzi e recapiti solo se presenti nei passaggi, con l'avvertenza che possono non essere aggiornati.
- Località non presenti nel corpus (errore `LOCALITA_NON_NEL_CORPUS`): dichiararle non coperte.
- `distanza` è in linea d'aria: dirlo sempre, mai presentarla come percorso stradale.
- Aggiunti il 2026-11-30 dopo la valutazione reale: informazioni sui luoghi solo dai passaggi con `[Fn]`, mai da
  conoscenze proprie; mai stimare distanze o tempi di percorrenza, per «vicino» usare `distanza`; regola
  giorno + visita (`meteo` con la parola dell'utente, `cerca_luoghi` per le località, `distanza` solo se c'è una
  seconda località); «nelle vicinanze» senza nome: `cerca_luoghi` senza filtro di località, solo località presenti
  nei risultati, distanza verificata con `distanza`.
- Aggiunti il 2026-12-01 dopo la quarta valutazione (T3 e T5 dicevano «vicino» senza `distanza`): mai definire
  «vicino» un luogo senza il risultato di `distanza`; la regola giorno + visita diventa una sequenza di passi
  numerati (`cerca_luoghi` per X → `cerca_luoghi` per la seconda località → `distanza` → `meteo`).
- Errore di uno strumento: segnalarlo all'utente e proseguire con le informazioni disponibili
  (es. meteo non disponibile).
- Richieste fuori ambito (non turismo in FVG): rifiuto motivato senza risposta nel merito.
- Richieste ambigue: chiedere un chiarimento.

### 6.5 Verifica delle citazioni
- Ogni risultato riuscito di `cerca_luoghi` passato al modello riceve un campo `etichetta` (`F1`, `F2`…),
  progressivo nel turno; lo stesso `id` già visto nel turno riprende la stessa etichetta. La mappa
  etichetta → passaggio è tenuta dall'agente per il solo turno corrente.
- A risposta finale, il codice cerca nel testo i marcatori `[Fn]` (anche `[F1, F2]` / `[F1][F2]`):
  - etichetta esistente → entra in `fonti` (nell'ordine di prima citazione) con `id`, `localita`,
    `sezione`, `url` **presi dal risultato reale**; il marcatore diventa `[k]`, posizione in `fonti`;
  - etichetta inesistente → il marcatore viene tolto e in fondo al testo si aggiunge
    «⚠️ Una citazione non verificabile è stata rimossa.» (una volta sola).
- Aggiunto il 2026-11-30 dopo la valutazione reale: il modello a volte scrive marcatori simili a citazioni ma
  non validi (`[M1]`, `[1]`). Un gruppo tra parentesi quadre fatto solo di «token» (lettera facoltativa + 1-3 cifre)
  separati da virgole e/o spazi è trattato come marcatore: `F<n>`/`f<n>` registrati diventano fonti, ogni altro
  token viene tolto (nota in fondo, una volta sola; un gruppo svuotato sparisce con gli spazi/tab che lo precedono,
  non con l'a capo). Testo di altra forma (`[nota]`, date, link Markdown `[testo](url)`) resta invariato.
- Le etichette non escono dall'agente: i contratti restano invariati.

### 6.6 Verifica delle distanze (aggiunta il 2026-12-01, dopo la quinta valutazione)
- Motivo: in T5 il modello scriveva distanze inventate («Cividale 18 km da Codroipo») senza chiamare `distanza`;
  la regola del prompt non bastava. Stessa idea della verifica delle citazioni, nel codice (`distanze.py`).
- Km ammessi nel turno: i `km` dei risultati riusciti di `distanza`, i km scritti nei passaggi di
  `cerca_luoghi` («a 5 km dal centro») e quelli già nella domanda o nella cronologia («entro 30 km», la
  distanza data al turno precedente, già verificata allora).
- A risposta finale (dopo la verifica delle citazioni) ogni «N km» / «N chilometri» / «circa N km» /
  intervallo «N-M km» è confrontato con i km ammessi, con tolleranza di 0,5 km (il modello arrotonda 14,9 a 15).
  Se non torna, il numero (con l'eventuale «circa») diventa «[distanza non verificata]» e in fondo si aggiunge
  una nota, una volta sola. Non sono distanze: numeri attaccati a lettere («SS13 km 120»), punti chilometrici
  («SS 13 km 5»), velocità («km/h», «km orari»), «kmq».
- Lo script di valutazione considera fallito un caso la cui risposta contiene la nota.
- Limiti: non copre distanze senza numero («vicino», «a due passi») né tempi di percorrenza; in «tra 10 e
  15 km» controlla solo il 15; «1.200 km» è letto come 1,2; toglie anche le somme fatte dal modello
  («in tutto 45 km»), coerentemente con «calcoli nel codice, mai dal modello».

## 7. Server MCP e strumenti

Server con SDK ufficiale `mcp` (FastMCP), trasporto Streamable HTTP. Ogni strumento valida i
parametri con Pydantic e restituisce **sempre** un JSON conforme a `docs/contratti.md` (riuscito o
errore unico); nessuna eccezione esce da uno strumento (`ERRORE_INTERNO` come ultima rete).
Ogni strumento ha nome, descrizione, parametri tipizzati, formato del risultato e condizioni di errore
documentati (nel codice e nel README).

### 7.1 `cerca_luoghi`
- Adattatore sottile che chiama la funzione del pacchetto `rag_fvg` (ruolo 2) e ne restituisce il
  risultato conforme al contratto 1.
- **Versione finta** attiva con `CERCA_LUOGHI_FINTO=1`: restituisce gli esempi di `contratti/esempi/`
  e applica i filtri `localita`/`sezione` su quegli esempi (così si possono provare anche gli errori).
- Firma esatta della funzione Python di `rag_fvg`, dove sta l'indice e come arriva nel container:
  **da concordare con il ruolo 2** (vedi §10).

### 7.2 Geocoding (condiviso da `meteo` e `distanza`)
- Open-Meteo geocoding (`geocoding-api.open-meteo.com/v1/search`), `language=it`, `countryCode=IT`;
  tra i risultati si sceglie il primo con `admin1 == "Friuli Venezia Giulia"`; se nessuno è in FVG →
  `LOCALITA_NON_TROVATA` (dettagli: il nome cercato).
- Timeout esplicito (predefinito 5 s, da `.env`); timeout o errore HTTP → `SERVIZIO_NON_DISPONIBILE`,
  sia per `meteo` sia per `distanza` (per `distanza` è una modifica esplicita del contratto,
  approvata il 2026-11-30 e già riportata in `docs/contratti.md`; va segnalata al gruppo).
  Codici predefiniti in Python e test devono includerla.

### 7.3 `meteo`
- Parametri: `localita` (stringa), `data` (stringa: `AAAA-MM-GG` oppure `oggi`, `domani`,
  `dopodomani`, `lunedì`…`domenica`, maiuscole/minuscole e accenti tolleranti, es. «lunedi»).
- Risoluzione data (codice, Europe/Rome): giorno della settimana = prossima occorrenza **incluso oggi**.
  Parola non riconosciuta → `ARGOMENTI_NON_VALIDI`.
- Data passata o oltre l'orizzonte (16 giorni, limite di Open-Meteo) → `DATA_NON_VALIDA`.
- Chiamata a `api.open-meteo.com/v1/forecast` con `daily=temperature_2m_min,temperature_2m_max,
  precipitation_probability_max,weather_code`, `timezone=Europe/Rome`, `start_date=end_date=data`.
- Risultato riuscito:
  ```json
  {"ok": true, "localita": "Cividale del Friuli", "data": "2026-12-05", "giorno": "sabato",
   "temperatura_min": 2.1, "temperatura_max": 8.4, "probabilita_precipitazione": 80,
   "descrizione": "pioggia moderata", "fonte": "Open-Meteo"}
  ```
- `weather_code` → testo italiano con tabella fissa nel codice (codici WMO usati da Open-Meteo);
  codice sconosciuto → «condizioni non disponibili».

### 7.4 `distanza`
- Parametri: `da`, `a` (nomi di località).
- Coordinate dal geocoding (§7.2), distanza con formula dell'emisenoverso (raggio terrestre 6371 km),
  arrotondata a 0,1 km; stessa località → 0.
- Risultato riuscito:
  ```json
  {"ok": true, "da": "Cividale del Friuli", "a": "Udine", "km": 15.0, "tipo": "in linea d'aria"}
  ```
- Errori: `LOCALITA_NON_TROVATA` (dettagli: quale delle due), `SERVIZIO_NON_DISPONIBILE`.

## 8. Configurazione (`.env`, variabili del ruolo 1)

| Variabile | Predefinito | Uso |
|---|---|---|
| `LMSTUDIO_URL` | `http://host.docker.internal:1234/v1` | endpoint OpenAI-compatibile |
| `MODELLO` | `qwen/qwen3-8b` | nome del modello in LM Studio |
| `TEMPERATURA` | `0.2` | |
| `MAX_ITERAZIONI` | `6` | limite del ciclo |
| `TIMEOUT_MODELLO_S` | `600` | timeout di una chiamata al modello |
| `MCP_URL` | `http://mcp:8001/mcp` | indirizzo del server MCP |
| `TIMEOUT_HTTP_S` | `5` | timeout verso Open-Meteo |
| `AGENTE_FINTO` | `0` | agente finto per il ruolo 3 |
| `CERCA_LUOGHI_FINTO` | `1` finché `rag_fvg` non è pronto | |

Modificato il 2026-11-30 dopo la valutazione reale: `MODELLO` è `qwen/qwen3-8b` (id reale in LM Studio) e
`TIMEOUT_MODELLO_S` sale a 600 (Qwen3 su CPU: 3 min 50 s per un turno); il timeout dà ora un messaggio proprio
(stesso codice `MODELLO_NON_RAGGIUNGIBILE`); lo script di valutazione legge `TIMEOUT_VALUTAZIONE_S` (predefinito 3600);
il prompt (§6.4) è più rigido su fonti solo dai passaggi e su `distanza` per località vicine.

## 9. Test

TDD su tutto il codice deterministico; nessun test usa rete o LM Studio.
- **distanza**: Trieste–Udine ≈ 64 km (tolleranza ±2 km), stessa località = 0, località sconosciuta,
  servizio non disponibile (geocoding finto).
- **date relative**: oggi/domani/dopodomani, ogni giorno della settimana partendo da ogni giorno (incluso
  "sabato di sabato = oggi"), varianti senza accento, parola sconosciuta, cambio di mese/anno,
  mezzanotte in Europe/Rome (orologio iniettabile).
- **meteo**: parsing della risposta, data passata, oltre orizzonte, località non trovata/fuori FVG,
  timeout, errore HTTP, traduzione dei weather code.
- **citazioni**: etichette progressive e riuso per stesso id, marcatori multipli, etichette inesistenti
  rimosse con nota, rinumerazione, risposta senza citazioni.
- **ciclo agente** con modello finto a copione: sequenza di chiamate, arresto senza strumenti, limite di
  iterazioni con risposta controllata, errori degli strumenti passati al modello, argomenti non validi,
  modello non raggiungibile → `MODELLO_NON_RAGGIUNGIBILE`.
- **contratti**: esempi di `contratti/esempi/` validati dai modelli Pydantic; `/chat` reale (con modello e
  MCP finti) e agente finto producono risposte conformi al contratto 2; `cerca_luoghi` finto e
  (quando pronto) reale conformi al contratto 1.
- **valutazione end-to-end** (`agente/valutazione/`, contro LM Studio reale, non nei test automatici):
  almeno un caso per ciascuna delle 7 tipologie della traccia; per ogni caso registra richiesta,
  strumenti invocati, risposta ed esito in un file di risultati che alimenta il rapporto di valutazione.

## 10. Da concordare con i colleghi

Con il **ruolo 2** (RAG):
- punti «Da concordare» del contratto 1 (formato `id`, nomi delle sezioni, `k`);
- firma della funzione Python che l'adattatore chiama, come si installa `rag_fvg` nell'immagine `mcp`,
  dove sta l'indice (cartella/volume) e chi lo costruisce prima dell'avvio;
- elenco delle località del corpus: non serve nel prompt, perché `cerca_luoghi` restituisce
  `LOCALITA_NON_NEL_CORPUS` con l'elenco nei dettagli.

Con il **ruolo 3** (applicazione):
- contratto 2 (già approvato da noi, da mostrargli);
- nomi dei servizi e porte nel `docker-compose.yml`, variabili `.env` del ruolo 1 (§8).

## 11. Lasciato al builder
- Testo esatto del prompt di sistema e delle descrizioni degli strumenti.
- Testo esatto dei messaggi di errore e della risposta controllata al limite.
- Organizzazione interna dei moduli dentro `agente_fvg/` e `strumenti_fvg/`.
- Tabella completa dei weather code.
- Formato del file di risultati della valutazione (CSV o JSON).

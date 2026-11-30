# Piano di implementazione – Ruolo 1: Agente e strumenti

> **Per chi esegue (agenti):** SOTTO-SKILL OBBLIGATORIA: usare superpowers:subagent-driven-development
> (consigliata) o superpowers:executing-plans per eseguire il piano task per task. I passi usano le
> caselle (`- [ ]`) per tenere traccia dell'avanzamento.

**Obiettivo:** costruire il pacchetto condiviso dei contratti, il server MCP con `cerca_luoghi` (finto),
`meteo` e `distanza`, e il servizio agente (`POST /chat`) con ciclo, verifica delle citazioni e script di
valutazione, avviabili con un `docker compose up` provvisorio.

**Architettura:** tre pacchetti Python installabili: `contratti` (modelli Pydantic condivisi + esempi
JSON), `strumenti_fvg` (server FastMCP su Streamable HTTP, container `mcp`), `agente_fvg` (FastAPI +
ciclo scritto a mano, container `agente`). L'agente parla a LM Studio con l'SDK `openai` e al server
con l'SDK `mcp`. Gli strumenti sono funzioni sincrone con `httpx.Client` iniettabile; l'agente è
asincrono perché il client MCP lo è.

**Stack:** Python ≥ 3.12 (immagini Docker `python:3.12-slim`; in locale va bene anche la 3.14
installata), `pydantic`, `fastapi`, `uvicorn`, `openai`, `mcp`, `httpx`, `pytest` (+ plugin `anyio`,
già portato da `mcp`, per i test asincroni).

**Spec:** `docs/superpowers/specs/2026-11-30-agente-e-strumenti-design.md` (approvata) e
`docs/contratti.md` (contratti approvati). Chi esegue legge entrambi.

## Vincoli globali

- Nomi strumenti MCP esattamente: `cerca_luoghi`, `meteo`, `distanza`.
- Codici di errore esattamente quelli di `docs/contratti.md` (con `SERVIZIO_NON_DISPONIBILE` anche per `distanza`).
- Ogni strumento restituisce **sempre** un JSON conforme (riuscito o `{"ok": false, "errore": {...}}`); nessuna eccezione esce da uno strumento né da `/chat`.
- Fuso Europe/Rome per tutte le date (`zoneinfo.ZoneInfo("Europe/Rome")`).
- Giorno della settimana = prossima occorrenza **incluso oggi**; orizzonte previsioni 16 giorni (oggi … oggi+15).
- Geocoding: `language=it`, `countryCode=IT`, primo risultato con `admin1 == "Friuli Venezia Giulia"`.
- Distanza: emisenoverso, raggio 6371 km, arrotondata a 0,1 km, `"tipo": "in linea d'aria"`.
- Timeout HTTP verso Open-Meteo esplicito (predefinito 5 s).
- Test automatici senza rete né LM Studio (`httpx.MockTransport`, modello finto, strumenti finti).
- Codice leggibile e commentato dove le scelte non sono ovvie; italiano per nomi, commenti, messaggi.
- Git: si lavora su `feature/agente-e-strumenti`; a fine blocco merge `--no-ff` su `dev`; `main` non si tocca; niente push senza richiesta. Ogni messaggio di commit termina con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. `CLAUDE.md` non va mai committato.

## Attenzione in revisione

Casi non coperti esplicitamente dalla spec ma probabili nell'uso reale (ognuno ha il suo test nel task indicato):
1. Il modello passa `localita` con maiuscole/spazi diversi («cividale del friuli », «UDINE») → deve funzionare come il nome esatto (Task 6, finto `cerca_luoghi`; Task 3, geocoding passa il testo ripulito).
2. Il modello cita la stessa fonte più volte o con `[F1,F2]` senza spazi → una sola fonte in elenco, numerazione coerente (Task 8).
3. Il modello risponde con testo **e** chiamate a strumenti nello stesso messaggio → si eseguono gli strumenti, il testo intermedio non è la risposta finale (Task 11).
4. Il modello passa `data` come data ISO di un giorno passato o con formato sbagliato («5/12») → `DATA_NON_VALIDA` / `ARGOMENTI_NON_VALIDI`, mai eccezione (Task 5).
5. Il server MCP è giù quando arriva `/chat` → risposta `ERRORE_INTERNO` con messaggio chiaro, il servizio resta su (Task 12).

---

## Struttura dei file

```
.gitignore                         (.venv/, __pycache__/, .env, agente/valutazione/risultati/)
.env.example                       variabili del ruolo 1 (Task 13)
docker-compose.yml                 provvisorio: agente + mcp (Task 13)
contratti/
  pyproject.toml
  contratti/__init__.py            riesporta i nomi pubblici
  contratti/modelli.py             modelli Pydantic + CodiceErrore + funzione errore()
  contratti/esempi/*.json          esempi di docs/contratti.md (+ passaggi in più per il finto)
  contratti/esempi.py              carica_esempio(nome)
  tests/test_esempi.py
strumenti/
  pyproject.toml, Dockerfile
  strumenti_fvg/date_relative.py   risoluzione delle date
  strumenti_fvg/geocoding.py       Open-Meteo geocoding + eccezioni
  strumenti_fvg/distanza.py        emisenoverso + strumento distanza
  strumenti_fvg/meteo.py           tabella weather code + strumento meteo
  strumenti_fvg/cerca_luoghi.py    finto + segnaposto per rag_fvg
  strumenti_fvg/server.py          FastMCP: registra i tre strumenti, avvio
  tests/test_*.py
agente/
  pyproject.toml, Dockerfile
  agente_fvg/config.py             Config da variabili d'ambiente
  agente_fvg/citazioni.py          RegistroFonti
  agente_fvg/modello.py            interfaccia Modello + ModelloLMStudio
  agente_fvg/prompt.py             prompt di sistema
  agente_fvg/strumenti_mcp.py      interfaccia Strumenti + client MCP
  agente_fvg/ciclo.py              esegui_turno()
  agente_fvg/app.py                FastAPI /chat, /salute, agente finto
  tests/finti.py                   ModelloFinto, StrumentiFinti
  tests/test_*.py
  valutazione/casi.json, valutazione/valuta.py
```

Ambiente locale (una volta, dalla radice del repository):
```bash
python -m venv .venv
.venv/Scripts/python -m pip install pytest
```
Ogni task che crea un pacchetto lo installa con `.venv/Scripts/python -m pip install -e ./<cartella>`.
Su Windows impostare `PYTHONIOENCODING=utf-8` prima di lanciare i test.

---

## Blocco comune

### Task 1: Pacchetto condiviso `contratti`

**File:**
- Create: `.gitignore`, `contratti/pyproject.toml`, `contratti/contratti/__init__.py`, `contratti/contratti/modelli.py`, `contratti/contratti/esempi.py`, `contratti/contratti/esempi/*.json`
- Test: `contratti/tests/test_esempi.py`

**Interfacce:**
- Produce (tutto importabile da `contratti`):
  - `CodiceErrore(StrEnum)`: `NESSUN_RISULTATO`, `LOCALITA_NON_NEL_CORPUS`, `SEZIONE_NON_VALIDA`, `LOCALITA_NON_TROVATA`, `DATA_NON_VALIDA`, `SERVIZIO_NON_DISPONIBILE`, `ARGOMENTI_NON_VALIDI`, `ERRORE_INTERNO`, `MODELLO_NON_RAGGIUNGIBILE`
  - `Errore(codice: CodiceErrore, messaggio: str, dettagli: dict = {})`, `RispostaErrore(ok: Literal[False], errore: Errore)`
  - `Passaggio(id, testo, localita, sezione, url: str, punteggio: float)`, `RisultatiCercaLuoghi(ok: Literal[True], risultati: list[Passaggio])` con almeno 1 elemento e ordinati per `punteggio` decrescente (validatore)
  - `MessaggioCronologia(ruolo: Literal["utente","assistente"], testo: str)`, `RichiestaChat(conversazione_id: str, messaggio: str, cronologia: list[MessaggioCronologia] = [])`
  - `Fonte(id, localita, sezione, url: str)`, `ChiamataStrumento(nome: str, argomenti: dict, esito: Literal["ok","errore"], codice_errore: CodiceErrore | None, durata_ms: int)`
  - `RispostaChat(ok: bool, risposta: str | None, fonti: list[Fonte], strumenti: list[ChiamataStrumento], arresto: Literal["risposta","limite_iterazioni"] | None, errore: Errore | None)` con validatore: `ok=True` ⇒ `risposta` e `arresto` non nulli, `errore` nullo; `ok=False` ⇒ `errore` non nullo, `risposta` e `arresto` nulli
  - `errore(codice: CodiceErrore, messaggio: str, **dettagli) -> dict` → `{"ok": False, "errore": {"codice": codice.value, "messaggio": ..., "dettagli": dettagli}}` (lo usano tutti gli strumenti)
  - `carica_esempio(nome: str) -> dict` (legge `contratti/esempi/<nome>.json` con `importlib.resources`)
- Esempi (nomi file senza `.json`): `cerca_luoghi_ok`, `cerca_luoghi_nessun_risultato`, `cerca_luoghi_localita_non_nel_corpus`, `cerca_luoghi_sezione_non_valida`, `chat_richiesta`, `chat_risposta_ok`, `chat_risposta_errore`. `cerca_luoghi_ok` contiene **5 passaggi**: Cividale del Friuli «Cosa vedere» ×2, Cividale del Friuli «Dove mangiare», Udine «Cosa vedere», Udine «Come arrivare» (testi brevi plausibili, URL Wikivoyage reali delle pagine), ordinati per punteggio. Gli altri riprendono gli esempi di `docs/contratti.md`.

- [ ] **Passo 1: scrivere i test che falliscono** in `contratti/tests/test_esempi.py`:
  - `test_esempi_cerca_luoghi_validi`: `RisultatiCercaLuoghi.model_validate(carica_esempio("cerca_luoghi_ok"))` non solleva; i tre esempi di errore passano `RispostaErrore.model_validate` e hanno codici `NESSUN_RISULTATO`, `LOCALITA_NON_NEL_CORPUS`, `SEZIONE_NON_VALIDA`
  - `test_esempi_chat_validi`: `chat_richiesta` → `RichiestaChat`, `chat_risposta_ok` e `chat_risposta_errore` → `RispostaChat`
  - `test_risultati_vuoti_rifiutati`: `RisultatiCercaLuoghi(ok=True, risultati=[])` solleva `ValidationError`
  - `test_risultati_non_ordinati_rifiutati`: due passaggi con punteggi `[0.2, 0.9]` → `ValidationError`
  - `test_risposta_chat_incoerente_rifiutata`: `ok=True` con `risposta=None` → `ValidationError`; `ok=False` con `errore=None` → `ValidationError`
  - `test_funzione_errore`: `errore(CodiceErrore.LOCALITA_NON_TROVATA, "x", nome="Pippo")` == `{"ok": False, "errore": {"codice": "LOCALITA_NON_TROVATA", "messaggio": "x", "dettagli": {"nome": "Pippo"}}}` e valida come `RispostaErrore`
  - `test_codice_sconosciuto_rifiutato`: `Errore(codice="BOH", messaggio="x")` → `ValidationError`
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest contratti/tests -v` → FALLISCE (modulo inesistente).
- [ ] **Passo 3:** creare `pyproject.toml` (nome `contratti`, dipendenza `pydantic>=2`, esempi inclusi come package data), i modelli, `errore()`, `carica_esempio()`, i file JSON; `.gitignore` con `.venv/`, `__pycache__/`, `.env`, `agente/valutazione/risultati/`. Installare: `.venv/Scripts/python -m pip install -e ./contratti`.
- [ ] **Passo 4:** `.venv/Scripts/python -m pytest contratti/tests -v` → PASSA.
- [ ] **Passo 5: commit** `git add .gitignore contratti && git commit -m "Task 1: pacchetto condiviso contratti con esempi e test"`, poi merge su `dev` (`git switch dev && git merge --no-ff feature/agente-e-strumenti && git switch feature/agente-e-strumenti`).

---

## Filone strumenti (container `mcp`)

### Task 2: Date relative

**File:**
- Create: `strumenti/pyproject.toml` (nome `strumenti_fvg`, dipendenze `contratti`, `mcp`, `httpx`), `strumenti/strumenti_fvg/__init__.py`, `strumenti/strumenti_fvg/date_relative.py`
- Test: `strumenti/tests/test_date_relative.py`

**Interfacce:**
- Produce:
  - `GIORNI: list[str] = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]` (indice = `date.weekday()`)
  - `class DataNonRiconosciuta(ValueError)`
  - `oggi_roma(adesso: datetime | None = None) -> date` — data corrente in Europe/Rome (`adesso` aware, per i test)
  - `risolvi_data(testo: str, oggi: date) -> date` — accetta `AAAA-MM-GG`, `oggi`, `domani`, `dopodomani`, nomi dei giorni; ignora maiuscole, spazi e accenti (`lunedi` = `lunedì`); altrimenti `DataNonRiconosciuta`. Non controlla passato/orizzonte (lo fa `meteo`).

- [ ] **Passo 1: test che falliscono** (con `oggi = date(2026, 12, 5)`, che è un **sabato**):
  - `test_parole_fisse`: `oggi`→2026-12-05, `domani`→12-06, `dopodomani`→12-07
  - `test_sabato_di_sabato_e_oggi`: `risolvi_data("sabato", oggi) == date(2026,12,5)`
  - `test_giorni_della_settimana` (parametrizzato su ogni giorno di partenza lun→dom della settimana 2026-11-30…2026-12-06 e ogni nome): risultato con `weekday()` giusto e `0 <= (risultato - partenza).days <= 6`
  - `test_senza_accento_e_maiuscole`: `"  Lunedi "` → 2026-12-07; `"VENERDÌ"` → 2026-12-11
  - `test_cambio_anno`: `risolvi_data("venerdì", date(2026,12,30)) == date(2027,1,1)`
  - `test_data_iso`: `"2026-12-24"` → `date(2026,12,24)`
  - `test_non_riconosciuta` (parametrizzato `"5/12"`, `"prossima settimana"`, `""`, `"2026-13-01"`): solleva `DataNonRiconosciuta`
  - `test_oggi_roma_mezzanotte`: `oggi_roma(datetime(2026,12,5,23,30, tzinfo=timezone.utc)) == date(2026,12,6)`
- [ ] **Passo 2:** `.venv/Scripts/python -m pip install -e ./strumenti && .venv/Scripts/python -m pytest strumenti/tests/test_date_relative.py -v` → FALLISCE.
- [ ] **Passo 3:** implementare (accenti tolti con `unicodedata.normalize("NFKD", …)` scartando i caratteri combinanti; ISO con `date.fromisoformat`).
- [ ] **Passo 4:** stesso comando → PASSA.
- [ ] **Passo 5: commit** `"Task 2: risoluzione deterministica delle date relative"`.

### Task 3: Geocoding

**File:**
- Create: `strumenti/strumenti_fvg/geocoding.py`
- Test: `strumenti/tests/test_geocoding.py`

**Interfacce:**
- Produce:
  - `URL_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"`
  - `@dataclass(frozen=True) class Luogo: nome: str; latitudine: float; longitudine: float`
  - `class LocalitaNonTrovata(Exception)`, `class ServizioNonDisponibile(Exception)`
  - `trova_luogo(nome: str, client: httpx.Client) -> Luogo` — parametri `name=<nome ripulito da spazi>`, `count=10`, `language=it`, `countryCode=IT`, `format=json`; primo risultato con `admin1 == "Friuli Venezia Giulia"`; nessuno (o `results` assente) → `LocalitaNonTrovata`; `httpx.TimeoutException`, `httpx.TransportError`, stato ≥ 400 → `ServizioNonDisponibile`
  - `crea_client(timeout_s: float) -> httpx.Client` (timeout esplicito)

- [ ] **Passo 1: test che falliscono** con `httpx.Client(transport=httpx.MockTransport(gestore))`:
  - `test_sceglie_risultato_in_fvg`: risposta con primo risultato «Udine» in Veneto (admin1 «Veneto») e secondo in FVG (46.06093, 13.24124) → `Luogo("Udine", 46.06093, 13.24124)`
  - `test_parametri_della_richiesta`: il gestore registra la richiesta; `name == "Cividale del Friuli"` (spazi tolti da `"  Cividale del Friuli "`), `countryCode == "IT"`, `language == "it"`
  - `test_nessun_risultato_in_fvg`: solo risultati in Veneto → `LocalitaNonTrovata`; risposta `{}` senza `results` → `LocalitaNonTrovata`
  - `test_timeout`: gestore che solleva `httpx.ConnectTimeout` → `ServizioNonDisponibile`
  - `test_errore_http`: stato 500 → `ServizioNonDisponibile`
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest strumenti/tests/test_geocoding.py -v` → FALLISCE.
- [ ] **Passo 3:** implementare.
- [ ] **Passo 4:** stesso comando → PASSA.
- [ ] **Passo 5: commit** `"Task 3: geocoding Open-Meteo vincolato al FVG"`.

### Task 4: Strumento `distanza`

**File:**
- Create: `strumenti/strumenti_fvg/distanza.py`
- Test: `strumenti/tests/test_distanza.py`

**Interfacce:**
- Consuma: `trova_luogo`, `Luogo`, `LocalitaNonTrovata`, `ServizioNonDisponibile` (Task 3); `errore`, `CodiceErrore` (Task 1)
- Produce:
  - `RAGGIO_TERRA_KM = 6371.0`
  - `emisenoverso_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float`
  - `distanza(da: str, a: str, client: httpx.Client) -> dict` — riuscito: `{"ok": True, "da": <nome geocodificato>, "a": <nome geocodificato>, "km": round(x, 1), "tipo": "in linea d'aria"}`; errori: `LOCALITA_NON_TROVATA` con `dettagli={"localita": <nome non trovato>}`, `SERVIZIO_NON_DISPONIBILE`

- [ ] **Passo 1: test che falliscono** (geocoding finto con MockTransport che risponde in base a `name`: Trieste 45.64953, 13.77678; Udine 46.06093, 13.24124; Cividale del Friuli 46.09453, 13.43145):
  - `test_emisenoverso_trieste_udine`: `emisenoverso_km(45.64953, 13.77678, 46.06093, 13.24124)` ≈ 61.7 (`pytest.approx(61.7, abs=0.5)`). *(La spec diceva «≈ 64 ± 2 km» come stima; con le coordinate di Open-Meteo il valore è 61,7: il test fissa questo.)*
  - `test_distanza_riuscita`: `distanza("Cividale del Friuli", "Udine", client)` == `{"ok": True, "da": "Cividale del Friuli", "a": "Udine", "km": 15.1, "tipo": "in linea d'aria"}`
  - `test_stessa_localita`: `distanza("Udine", "Udine", client)["km"] == 0.0`
  - `test_localita_sconosciuta`: `distanza("Udine", "Atlantide", client)` → `errore.codice == "LOCALITA_NON_TROVATA"`, `dettagli == {"localita": "Atlantide"}`
  - `test_servizio_non_disponibile`: geocoding con timeout → `errore.codice == "SERVIZIO_NON_DISPONIBILE"`
  - ogni risultato di errore valida come `RispostaErrore`
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest strumenti/tests/test_distanza.py -v` → FALLISCE.
- [ ] **Passo 3:** implementare.
- [ ] **Passo 4:** stesso comando → PASSA.
- [ ] **Passo 5: commit** `"Task 4: strumento distanza in linea d'aria"`.

### Task 5: Strumento `meteo`

**File:**
- Create: `strumenti/strumenti_fvg/meteo.py`
- Test: `strumenti/tests/test_meteo.py`

**Interfacce:**
- Consuma: `risolvi_data`, `DataNonRiconosciuta`, `GIORNI` (Task 2); `trova_luogo` & eccezioni (Task 3); `errore`, `CodiceErrore` (Task 1)
- Produce:
  - `URL_PREVISIONI = "https://api.open-meteo.com/v1/forecast"`, `ORIZZONTE_GIORNI = 16`
  - `DESCRIZIONI_METEO: dict[int, str]` — tutti i codici WMO di Open-Meteo (0, 1, 2, 3, 45, 48, 51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 71, 73, 75, 77, 80, 81, 82, 85, 86, 95, 96, 99) in italiano; deve contenere `0: "sereno"` e `63: "pioggia moderata"`
  - `descrizione_meteo(codice: int | None) -> str` — sconosciuto o `None` → `"condizioni non disponibili"`
  - `meteo(localita: str, data: str, client: httpx.Client, oggi: date) -> dict` — ordine: risolvi data (`ARGOMENTI_NON_VALIDI` se non riconosciuta, con messaggio che elenca i formati accettati) → controlla `oggi <= giorno <= oggi + 15` (altrimenti `DATA_NON_VALIDA`, dettagli `{"data": iso, "oggi": iso}`) → geocoding → previsione con `latitude`, `longitude`, `daily=temperature_2m_min,temperature_2m_max,precipitation_probability_max,weather_code`, `timezone=Europe/Rome`, `start_date=end_date=<iso>`. Riuscito: `{"ok": True, "localita", "data", "giorno", "temperatura_min", "temperatura_max", "probabilita_precipitazione", "descrizione", "fonte": "Open-Meteo"}` come nella spec §7.3. Timeout/HTTP ≥ 400/JSON senza `daily` → `SERVIZIO_NON_DISPONIBILE`.

- [ ] **Passo 1: test che falliscono** (`oggi = date(2026, 12, 3)`, MockTransport che serve sia geocoding sia previsioni; risposta previsioni d'esempio: `{"daily": {"time": ["2026-12-05"], "temperature_2m_min": [2.1], "temperature_2m_max": [8.4], "precipitation_probability_max": [80], "weather_code": [63]}}`):
  - `test_meteo_sabato`: `meteo("Cividale del Friuli", "sabato", client, oggi)` == risultato atteso della spec (`"data": "2026-12-05"`, `"giorno": "sabato"`, `"descrizione": "pioggia moderata"`); la richiesta di previsione ha `start_date == end_date == "2026-12-05"` e `timezone == "Europe/Rome"`
  - `test_data_passata`: `"2026-12-02"` → `DATA_NON_VALIDA`, nessuna richiesta HTTP fatta
  - `test_oltre_orizzonte`: `"2026-12-18"` (oggi+15) riesce; `"2026-12-19"` (oggi+16) → `DATA_NON_VALIDA`
  - `test_formato_data_sbagliato`: `"5/12"` → `ARGOMENTI_NON_VALIDI`
  - `test_localita_non_trovata`: geocoding vuoto → `LOCALITA_NON_TROVATA`
  - `test_timeout_previsioni` e `test_errore_http_previsioni` (500) → `SERVIZIO_NON_DISPONIBILE`
  - `test_descrizioni`: `descrizione_meteo(0) == "sereno"`, `descrizione_meteo(63) == "pioggia moderata"`, `descrizione_meteo(42) == "condizioni non disponibili"`, `descrizione_meteo(None) == "condizioni non disponibili"`
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest strumenti/tests/test_meteo.py -v` → FALLISCE.
- [ ] **Passo 3:** implementare.
- [ ] **Passo 4:** stesso comando → PASSA.
- [ ] **Passo 5: commit** `"Task 5: strumento meteo con date relative e weather code"`.

### Task 6: `cerca_luoghi` finto e segnaposto per il RAG

**File:**
- Create: `strumenti/strumenti_fvg/cerca_luoghi.py`
- Test: `strumenti/tests/test_cerca_luoghi.py`

**Interfacce:**
- Consuma: `carica_esempio`, `errore`, `CodiceErrore`, `RisultatiCercaLuoghi` (Task 1)
- Produce:
  - `K_PREDEFINITO = 5`
  - `cerca_luoghi_finto(query: str, localita: str | None = None, sezione: str | None = None, k: int = K_PREDEFINITO) -> dict` — lavora sui passaggi di `cerca_luoghi_ok`; confronto di `localita`/`sezione` senza distinzione di maiuscole e spazi ai bordi; località non tra quelle degli esempi → `LOCALITA_NON_NEL_CORPUS` con `dettagli={"localita_disponibili": [...] ordinate}`; sezione sconosciuta → `SEZIONE_NON_VALIDA` con `dettagli={"sezioni_disponibili": [...]}`; filtro vuoto → `NESSUN_RISULTATO`; altrimenti i primi `k` (ordine già per punteggio). La `query` è ignorata (commento: «il finto non fa ricerca semantica»).
  - `cerca_luoghi(query, localita=None, sezione=None, k=K_PREDEFINITO) -> dict` — se `os.environ.get("CERCA_LUOGHI_FINTO", "1") == "1"` usa il finto; altrimenti restituisce `ERRORE_INTERNO` con messaggio «modulo RAG non ancora integrato» (segnaposto, si sostituisce al punto di integrazione col ruolo 2).

- [ ] **Passo 1: test che falliscono:**
  - `test_senza_filtri`: 5 risultati, valida come `RisultatiCercaLuoghi`
  - `test_filtro_localita_tollerante`: `localita=" cividale del friuli "` → 3 risultati, tutti con `localita == "Cividale del Friuli"`
  - `test_filtro_localita_e_sezione`: `localita="Udine", sezione="Cosa vedere"` → 1 risultato
  - `test_k`: `k=2` → 2 risultati
  - `test_localita_fuori_corpus`: `localita="Codroipo"` → `LOCALITA_NON_NEL_CORPUS`, `dettagli["localita_disponibili"] == ["Cividale del Friuli", "Udine"]`
  - `test_sezione_non_valida`: `sezione="Da vedere"` → `SEZIONE_NON_VALIDA`
  - `test_nessun_risultato`: `localita="Udine", sezione="Dove mangiare"` → `NESSUN_RISULTATO`
  - `test_segnaposto_reale` (monkeypatch `CERCA_LUOGHI_FINTO=0`): `cerca_luoghi("x")` → `ERRORE_INTERNO`
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest strumenti/tests/test_cerca_luoghi.py -v` → FALLISCE.
- [ ] **Passo 3:** implementare.
- [ ] **Passo 4:** stesso comando → PASSA.
- [ ] **Passo 5: commit** `"Task 6: cerca_luoghi finto conforme al contratto 1"`.

### Task 7: Server MCP

**File:**
- Create: `strumenti/strumenti_fvg/server.py`, `strumenti/Dockerfile`
- Test: `strumenti/tests/test_server.py`

**Interfacce:**
- Consuma: `meteo` (Task 5), `distanza` (Task 4), `cerca_luoghi` (Task 6), `crea_client` (Task 3), `oggi_roma` (Task 2)
- Produce:
  - `server: FastMCP` — `FastMCP("strumenti-fvg", host="0.0.0.0", port=8001)`, endpoint `/mcp` (Streamable HTTP)
  - tre strumenti registrati con `@server.tool(name=..., description=...)`, parametri tipizzati (`cerca_luoghi(query: str, localita: str | None = None, sezione: str | None = None, k: int = 5)`, `meteo(localita: str, data: str)`, `distanza(da: str, a: str)`), ognuno restituisce il `dict` dello strumento; ogni funzione registrata avvolge la chiamata in `try/except Exception` → `errore(ERRORE_INTERNO, ...)`
  - `crea_client_http() -> httpx.Client` — legge `TIMEOUT_HTTP_S` (predefinito 5) e chiama `crea_client`; i test la sostituiscono con monkeypatch
  - `main()` → `server.run(transport="streamable-http")`; script `strumenti-fvg = "strumenti_fvg.server:main"` in `pyproject.toml`
  - Descrizioni brevi e precise (testo a scelta del builder) che dicono: per `meteo` i valori ammessi di `data`; per `distanza` «in linea d'aria, non percorso stradale»; per `cerca_luoghi` i filtri facoltativi.
  - Dockerfile: `python:3.12-slim`, contesto = radice del repository, `pip install ./contratti ./strumenti`, `CMD ["strumenti-fvg"]`, `EXPOSE 8001`

- [ ] **Passo 1: test che falliscono** (async con `@pytest.mark.anyio`, sessione in memoria con `mcp.shared.memory.create_connected_server_and_client_session(server._mcp_server)`):
  - `test_elenco_strumenti`: nomi == `{"cerca_luoghi", "meteo", "distanza"}`; lo schema di `meteo` ha `required == ["localita", "data"]`
  - `test_chiamata_distanza`: monkeypatch di `crea_client_http` con MockTransport (coordinate del Task 4); `call_tool("distanza", {"da": "Cividale del Friuli", "a": "Udine"})` → JSON nel contenuto testuale con `km == 15.1`
  - `test_errore_interno`: monkeypatch di `strumenti_fvg.server.distanza` (la funzione importata) che solleva `RuntimeError` → risultato con `errore.codice == "ERRORE_INTERNO"`
  - `test_cerca_luoghi_via_mcp`: `call_tool("cerca_luoghi", {"query": "musei", "localita": "Udine"})` → 2 risultati
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest strumenti/tests/test_server.py -v` → FALLISCE.
- [ ] **Passo 3:** implementare server e Dockerfile. (Nota: gli strumenti sono sincroni; per un prototipo con un utente alla volta va bene, scriverlo in un commento.)
- [ ] **Passo 4:** `.venv/Scripts/python -m pytest strumenti/tests -v` → PASSA tutto il filone.
- [ ] **Passo 5: commit** `"Task 7: server MCP con i tre strumenti"`; merge su `dev`.

---

## Filone agente (container `agente`)

### Task 8: Verifica delle citazioni

**File:**
- Create: `agente/pyproject.toml` (nome `agente_fvg`, dipendenze `contratti`, `fastapi`, `uvicorn`, `openai`, `mcp`, `httpx`), `agente/agente_fvg/__init__.py`, `agente/agente_fvg/citazioni.py`
- Test: `agente/tests/test_citazioni.py`

**Interfacce:**
- Consuma: `Fonte` (Task 1)
- Produce:
  - `NOTA_CITAZIONE_RIMOSSA = "⚠️ Una citazione non verificabile è stata rimossa."`
  - `class RegistroFonti` (uno per turno):
    - `etichetta_risultato(risultato: dict) -> dict` — se `risultato["ok"]` ed è di `cerca_luoghi`, restituisce una **copia** con `"etichetta": "F<n>"` aggiunta a ogni passaggio; stesso `id` già visto → stessa etichetta; contatore progressivo nel turno
    - `verifica(testo: str) -> tuple[str, list[Fonte]]` — marcatori `[F1]`, `[F1, F2]`, `[F1,F2]`, `[F1][F2]`; etichette note → `Fonte` con dati presi dal passaggio registrato, in ordine di prima citazione, rinumerate `[1]`, `[2]`… (gruppo `[F3, F1]` → `[1, 2]` secondo le posizioni in `fonti`); etichette ignote tolte (gruppo che resta vuoto → marcatore tolto del tutto) e `"\n\n" + NOTA_CITAZIONE_RIMOSSA` aggiunta una sola volta in fondo

- [ ] **Passo 1: test che falliscono** (risultati costruiti dai passaggi di `carica_esempio("cerca_luoghi_ok")`):
  - `test_etichette_progressive`: due risultati con 2 e 3 passaggi → etichette `F1..F5`; l'originale non è modificato
  - `test_stesso_id_stessa_etichetta`: lo stesso passaggio in due ricerche → stessa etichetta, contatore non avanza
  - `test_errore_non_etichettato`: `{"ok": False, ...}` restituito invariato
  - `test_verifica_semplice`: testo `"Visita il Tempietto [F2]."` → `"Visita il Tempietto [1]."`, una fonte con `id/localita/sezione/url` del passaggio F2
  - `test_marcatori_multipli`: `"A [F3, F1]. B [F1][F3]. C [F1,F3]"` → fonti `[F3, F1]` nell'ordine, testo `"A [1, 2]. B [2][1]. C [2, 1]"`
  - `test_etichetta_inventata`: `"X [F9]. Y [F1, F9]."` → `"X. Y [1]."` (spazio prima del punto rimosso insieme al marcatore) + nota una sola volta; una fonte
  - `test_senza_citazioni`: testo invariato, `fonti == []`, nessuna nota
- [ ] **Passo 2:** `.venv/Scripts/python -m pip install -e ./agente && .venv/Scripts/python -m pytest agente/tests/test_citazioni.py -v` → FALLISCE.
- [ ] **Passo 3:** implementare con una regex per i gruppi `\[\s*F\d+(?:\s*,\s*F\d+)*\s*\]` e una funzione di sostituzione (commentata).
- [ ] **Passo 4:** stesso comando → PASSA.
- [ ] **Passo 5: commit** `"Task 8: verifica delle citazioni con etichette F1, F2…"`.

### Task 9: Modello e prompt di sistema

**File:**
- Create: `agente/agente_fvg/modello.py`, `agente/agente_fvg/prompt.py`, `agente/tests/finti.py`
- Test: `agente/tests/test_modello.py`, `agente/tests/test_prompt.py`

**Interfacce:**
- Produce:
  - `@dataclass class ChiamataRichiesta: id: str; nome: str; argomenti_grezzi: str` (stringa JSON così come arriva dal modello)
  - `@dataclass class RispostaModello: testo: str | None; chiamate: list[ChiamataRichiesta]`
  - `class ModelloNonRaggiungibile(Exception)`
  - `class Modello(Protocol): async def completa(self, messaggi: list[dict], strumenti: list[dict]) -> RispostaModello`
  - `class ModelloLMStudio` — `__init__(self, url: str, nome: str, temperatura: float, timeout_s: float)` crea `openai.AsyncOpenAI(base_url=url, api_key="lm-studio", timeout=timeout_s)`; `completa` chiama `chat.completions.create(model, messages, tools=strumenti or omesso, temperature)` e converte `choices[0].message`; `openai.APIConnectionError` e `openai.APITimeoutError` → `ModelloNonRaggiungibile`
  - in `tests/finti.py`: `class ModelloFinto` — `__init__(self, copione: list[RispostaModello | Exception])`; `completa` registra i `messaggi` ricevuti in `self.chiamate_ricevute` (copia) e restituisce il prossimo elemento del copione (se è un'eccezione la solleva)
  - `prompt_di_sistema(oggi: date) -> str` — contenuti della spec §6.4; include `oggi.isoformat()` e il nome del giorno (`GIORNI` ridefinito localmente in `prompt.py`, l'agente non importa `strumenti_fvg`)

- [ ] **Passo 1: test che falliscono:**
  - `test_conversione_risposta` (`ModelloLMStudio` con `httpx.MockTransport` passato come `http_client=httpx.AsyncClient(transport=...)` all'`AsyncOpenAI`; aggiungere il parametro facoltativo `http_client` al costruttore): risposta OpenAI con una `tool_call` `meteo` → `RispostaModello(testo=None, chiamate=[ChiamataRichiesta("call_1", "meteo", '{"localita":"Udine","data":"domani"}')])`; risposta solo testo → `chiamate == []`
  - `test_modello_spento`: transport che solleva `httpx.ConnectError` → `ModelloNonRaggiungibile`
  - `test_prompt_data`: `prompt_di_sistema(date(2026,12,5))` contiene `"2026-12-05"` e `"sabato"`
  - `test_prompt_regole`: contiene `"[F1]"`, `"linea d'aria"`, `"cerca_luoghi"`, `"meteo"`
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest agente/tests/test_modello.py agente/tests/test_prompt.py -v` → FALLISCE.
- [ ] **Passo 3:** implementare.
- [ ] **Passo 4:** stesso comando → PASSA.
- [ ] **Passo 5: commit** `"Task 9: client del modello LM Studio e prompt di sistema"`.

### Task 10: Client MCP lato agente

**File:**
- Create: `agente/agente_fvg/strumenti_mcp.py`
- Modify: `agente/tests/finti.py` (aggiunge `StrumentiFinti`)
- Test: `agente/tests/test_strumenti_mcp.py`

**Interfacce:**
- Consuma: `errore`, `CodiceErrore` (Task 1)
- Produce:
  - `class Strumenti(Protocol)`: `async def elenco(self) -> list[dict]` (formato OpenAI `{"type": "function", "function": {"name", "description", "parameters"}}`); `async def chiama(self, nome: str, argomenti: dict) -> dict`
  - `converti_strumento(strumento: mcp.types.Tool) -> dict`
  - `interpreta_risultato(risultato: mcp.types.CallToolResult) -> dict` — se `isError` → `errore(ARGOMENTI_NON_VALIDI, <testo del contenuto>)`; altrimenti JSON da `structuredContent` (se è un dict con `"ok"`, oppure dentro la chiave `"result"`) o dal primo contenuto testuale; JSON illeggibile → `errore(ERRORE_INTERNO, ...)`
  - `class StrumentiMCP` — `__init__(self, sessione: mcp.ClientSession)`; implementa `Strumenti`
  - `apri_strumenti_mcp(url: str) -> AsyncContextManager[StrumentiMCP]` (`@asynccontextmanager` con `streamablehttp_client(url)` + `ClientSession` + `initialize()`)
  - in `tests/finti.py`: `class StrumentiFinti` — `__init__(self, risposte: dict[str, list[dict]], elenco: list[dict] | None = None)`; `chiama` registra `(nome, argomenti)` in `self.chiamate` e restituisce la prossima risposta per quel nome; può contenere un'`Exception` da sollevare

- [ ] **Passo 1: test che falliscono:**
  - `test_converti_strumento`: `Tool(name="meteo", description="d", inputSchema={...})` → dict OpenAI atteso
  - `test_risultato_testo`: `CallToolResult(content=[TextContent(type="text", text='{"ok": true, "km": 1.0}')])` → `{"ok": True, "km": 1.0}`
  - `test_risultato_errore_mcp`: `isError=True` con testo `"validation error"` → `errore.codice == "ARGOMENTI_NON_VALIDI"`, messaggio contiene `"validation error"`
  - `test_risultato_illeggibile`: testo `"non json"` → `ERRORE_INTERNO`
  - `test_con_server_vero` (`@pytest.mark.anyio`; dipende dal Task 7, si aggiunge `strumenti` come dipendenza di test con `pip install -e ./strumenti`): sessione in memoria con `create_connected_server_and_client_session(strumenti_fvg.server.server._mcp_server)`, `StrumentiMCP(sessione).elenco()` contiene i tre nomi; `chiama("cerca_luoghi", {"query": "x", "localita": "Udine"})["ok"] is True`; `chiama("meteo", {"localita": "Udine"})` (manca `data`) → `ARGOMENTI_NON_VALIDI`
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest agente/tests/test_strumenti_mcp.py -v` → FALLISCE.
- [ ] **Passo 3:** implementare.
- [ ] **Passo 4:** stesso comando → PASSA.
- [ ] **Passo 5: commit** `"Task 10: client MCP dell'agente"`.

### Task 11: Ciclo dell'agente

**File:**
- Create: `agente/agente_fvg/ciclo.py`
- Test: `agente/tests/test_ciclo.py`

**Interfacce:**
- Consuma: `RichiestaChat`, `RispostaChat`, `ChiamataStrumento`, `Errore`, `CodiceErrore`, `errore` (Task 1); `RegistroFonti` (Task 8); `Modello`, `RispostaModello`, `ModelloNonRaggiungibile`, `prompt_di_sistema` (Task 9); `Strumenti` (Task 10)
- Produce:
  - `RISPOSTA_LIMITE: str` — testo fisso (spec §6.2.3)
  - `async def esegui_turno(richiesta: RichiestaChat, modello: Modello, strumenti: Strumenti, max_iterazioni: int, oggi: date) -> RispostaChat`
  - Comportamento:
    - messaggi = `system` (prompt) + cronologia (`utente`→`user`, `assistente`→`assistant`) + nuovo `user`
    - `elenco = await strumenti.elenco()` una volta per turno; nomi validi = nomi dell'elenco
    - a ogni iterazione: `risposta = await modello.completa(messaggi, elenco)`; se `risposta.chiamate` è vuoto → `testo, fonti = registro.verifica(risposta.testo or "")` → `RispostaChat(ok=True, risposta=testo, fonti=fonti, strumenti=..., arresto="risposta", errore=None)`
    - altrimenti aggiunge il messaggio `assistant` con `tool_calls` (formato OpenAI, `arguments` = stringa grezza) e per ogni chiamata: JSON non valido o non oggetto → risultato `ARGOMENTI_NON_VALIDI`, `argomenti={"grezzi": <stringa>}`; nome non in elenco → `ARGOMENTI_NON_VALIDI` senza chiamare; altrimenti `await strumenti.chiama(nome, argomenti)`; se il nome è `cerca_luoghi` passa il risultato da `registro.etichetta_risultato`; aggiunge messaggio `{"role": "tool", "tool_call_id", "content": json.dumps(risultato, ensure_ascii=False)}`; registra `ChiamataStrumento(nome, argomenti, "ok"/"errore", codice o None, durata_ms intero misurato con time.perf_counter)`
    - oltre `max_iterazioni` → `RispostaChat(ok=True, risposta=RISPOSTA_LIMITE, fonti=[], strumenti=..., arresto="limite_iterazioni")`
    - `ModelloNonRaggiungibile` → `RispostaChat(ok=False, ..., errore=Errore(MODELLO_NON_RAGGIUNGIBILE, ...))`; qualsiasi altra eccezione (anche da `strumenti.chiama`/`elenco`) → `ERRORE_INTERNO`

- [ ] **Passo 1: test che falliscono** (con `ModelloFinto` e `StrumentiFinti`, `oggi=date(2026,12,3)`, `max_iterazioni=6`):
  - `test_risposta_diretta`: copione = una risposta solo testo → `arresto == "risposta"`, `strumenti == []`; i messaggi ricevuti dal modello iniziano con `system` e finiscono con il messaggio utente; la cronologia è in mezzo con ruoli `user`/`assistant`
  - `test_sequenza_cividale`: copione = chiamata `meteo {"localita":"Cividale del Friuli","data":"sabato"}` → chiamate `cerca_luoghi {"query":"musei","localita":"Cividale del Friuli"}` **e** `distanza` nello stesso messaggio → testo finale `"Piove [F1]. Visita [F2]."` → `StrumentiFinti.chiamate` nell'ordine meteo, cerca_luoghi, distanza; `strumenti[0].argomenti == {"localita": "Cividale del Friuli", "data": "sabato"}`; `fonti` con 2 elementi; testo `"Piove [1]. Visita [2]."`; il contenuto `tool` di `cerca_luoghi` visto dal modello contiene `"etichetta": "F1"`
  - `test_testo_con_chiamate_non_e_finale`: prima risposta con `testo="Controllo il meteo"` **e** una chiamata → lo strumento viene eseguito e la risposta finale è quella della seconda iterazione
  - `test_errore_strumento_passato_al_modello`: `meteo` risponde `SERVIZIO_NON_DISPONIBILE` → `strumenti[0].esito == "errore"`, `codice_errore == "SERVIZIO_NON_DISPONIBILE"`, il modello riceve il JSON d'errore come messaggio `tool`, il turno prosegue
  - `test_argomenti_non_json`: `argomenti_grezzi="{rotto"` → nessuna chiamata allo strumento, `codice_errore == "ARGOMENTI_NON_VALIDI"`, `argomenti == {"grezzi": "{rotto"}`
  - `test_strumento_inesistente`: nome `"prenota_hotel"` → `ARGOMENTI_NON_VALIDI`, nessuna chiamata
  - `test_limite_iterazioni`: copione di 6 risposte con chiamate (max 6) → `arresto == "limite_iterazioni"`, `risposta == RISPOSTA_LIMITE`, `len(strumenti) == 6`, il modello è stato chiamato 6 volte
  - `test_modello_spento`: copione `[ModelloNonRaggiungibile()]` → `ok is False`, `errore.codice == "MODELLO_NON_RAGGIUNGIBILE"`
  - `test_strumenti_spenti`: `StrumentiFinti` la cui `chiama` solleva `ConnectionError` → `errore.codice == "ERRORE_INTERNO"`
  - ogni `RispostaChat` restituita passa `RispostaChat.model_validate(r.model_dump())`
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest agente/tests/test_ciclo.py -v` → FALLISCE.
- [ ] **Passo 3:** implementare (un solo `for` leggibile; commento sulla condizione di arresto e sul limite).
- [ ] **Passo 4:** stesso comando → PASSA.
- [ ] **Passo 5: commit** `"Task 11: ciclo dell'agente con arresto esplicito e limite di iterazioni"`.

### Task 12: Servizio HTTP dell'agente

**File:**
- Create: `agente/agente_fvg/config.py`, `agente/agente_fvg/app.py`, `agente/Dockerfile`
- Test: `agente/tests/test_app.py`

**Interfacce:**
- Consuma: `esegui_turno` (Task 11), `ModelloLMStudio` (Task 9), `apri_strumenti_mcp` (Task 10), `carica_esempio`, `RichiestaChat`, `RispostaChat` (Task 1)
- Produce:
  - `@dataclass(frozen=True) class Config` con i campi della spec §8 (`lmstudio_url`, `modello`, `temperatura`, `max_iterazioni`, `timeout_modello_s`, `mcp_url`, `agente_finto: bool`) e `carica_config(env: Mapping[str, str] = os.environ) -> Config` con i predefiniti della spec
  - `crea_app(config: Config, fabbrica_modello=None, fabbrica_strumenti=None) -> FastAPI` — le fabbriche servono ai test; predefinite: `ModelloLMStudio(...)` e `apri_strumenti_mcp(config.mcp_url)`
  - `POST /chat` (body `RichiestaChat`, risposta `RispostaChat`, sempre 200); con `agente_finto` → `carica_esempio("chat_risposta_ok")`; errore nell'apertura della connessione MCP → `ERRORE_INTERNO` con messaggio «Il server degli strumenti non è raggiungibile.»; `GET /salute` → `{"stato": "ok"}`
  - `app = crea_app(carica_config())` a livello di modulo solo dentro `main()` (`uvicorn.run(..., host="0.0.0.0", port=8000)`); script `agente-fvg = "agente_fvg.app:main"`
  - Dockerfile: `python:3.12-slim`, contesto radice del repository, `pip install ./contratti ./agente`, `CMD ["agente-fvg"]`, `EXPOSE 8000`

- [ ] **Passo 1: test che falliscono** (`fastapi.testclient.TestClient`):
  - `test_salute`: `GET /salute` → 200, `{"stato": "ok"}`
  - `test_chat_con_finti`: fabbriche con `ModelloFinto` (una risposta testo) e `StrumentiFinti` (come context manager asincrono) → 200, corpo valida come `RispostaChat`, `ok is True`
  - `test_agente_finto`: `Config(..., agente_finto=True)` → corpo == `carica_esempio("chat_risposta_ok")`
  - `test_mcp_giu`: fabbrica strumenti che solleva `OSError` all'apertura → 200, `errore.codice == "ERRORE_INTERNO"`
  - `test_richiesta_malformata`: body senza `messaggio` → 422
  - `test_config_predefinita`: `carica_config({})` ha `max_iterazioni == 6`, `mcp_url == "http://mcp:8001/mcp"`; `carica_config({"MAX_ITERAZIONI": "3", "AGENTE_FINTO": "1"})` → 3 e `True`
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest agente/tests/test_app.py -v` → FALLISCE.
- [ ] **Passo 3:** implementare.
- [ ] **Passo 4:** `.venv/Scripts/python -m pytest agente/tests -v` → PASSA tutto il filone.
- [ ] **Passo 5: commit** `"Task 12: servizio HTTP dell'agente e agente finto"`; merge su `dev`.

---

## Integrazione e valutazione

### Task 13: Compose provvisorio e documentazione degli strumenti

**File:**
- Create: `docker-compose.yml`, `.env.example`, `agente/tests/test_integrazione.py`
- Modify: `README.md` (sezioni Configurazione, Avvio, strumenti MCP), `docs/HANDOFF.md`

**Interfacce:**
- Consuma: tutto il precedente
- Produce: servizi `agente` (porta 8000, `env_file: .env`, `extra_hosts: ["host.docker.internal:host-gateway"]`, `depends_on: mcp`) e `mcp` (porta 8001, `env_file: .env`), `build.context: .` con `dockerfile: agente/Dockerfile` / `strumenti/Dockerfile`. `.env.example` con tutte le variabili della spec §8 e i predefiniti. Commento in testa al compose: «provvisorio, verrà sostituito dal compose completo del ruolo 3».

- [ ] **Passo 1: test di integrazione che fallisce** `test_turno_completo_in_memoria` (`@pytest.mark.anyio`): `esegui_turno` con `ModelloFinto` (chiamata `cerca_luoghi {"query":"musei","localita":"Udine"}` → testo `"Vedi [F1]"`) e `StrumentiMCP` collegato in memoria al server reale del Task 7 → `ok`, una fonte con `localita == "Udine"`, risposta conforme a `RispostaChat`.
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest agente/tests/test_integrazione.py -v` → se passa subito va bene (verifica l'integrazione dei pezzi già testati); se fallisce, usare superpowers:systematic-debugging.
- [ ] **Passo 3:** scrivere `docker-compose.yml`, `.env.example`; nel README: come configurare `.env`, `docker compose up --build`, tabella dei tre strumenti (nome, descrizione, parametri, risultato, errori) presa dalla spec §7, attribuzione CC BY-SA già presente.
- [ ] **Passo 4: verifica reale** (LM Studio **spento**): `cp .env.example .env && docker compose up --build -d`, poi
  `curl -s localhost:8000/salute` → `{"stato":"ok"}`;
  `curl -s -X POST localhost:8000/chat -H "Content-Type: application/json" -d '{"conversazione_id":"t","messaggio":"ciao","cronologia":[]}'` → `"codice":"MODELLO_NON_RAGGIUNGIBILE"`;
  con `AGENTE_FINTO=1` nel `.env` e riavvio → risposta d'esempio. `docker compose down`.
- [ ] **Passo 5:** test completi `.venv/Scripts/python -m pytest contratti/tests strumenti/tests agente/tests -v` → PASSA; aggiornare `docs/HANDOFF.md`; commit `"Task 13: compose provvisorio, .env.example e documentazione degli strumenti"`; merge su `dev`.

### Task 14: Script di valutazione end-to-end

**File:**
- Create: `agente/valutazione/__init__.py`, `agente/valutazione/casi.json`, `agente/valutazione/valuta.py`
- Test: `agente/tests/test_valutazione.py`

**Interfacce:**
- Consuma: contratto 2 via HTTP (`POST /chat` dell'agente)
- Produce:
  - `casi.json`: elenco di `{"id", "tipologia" (1–7), "messaggio", "strumenti_attesi": [nomi], "fonti_attese": bool, "nessuno_strumento": bool}`; almeno un caso per tipologia: 1 «Cosa vedere a Udine?» (`cerca_luoghi`, fonti); 2 «Che tempo fa domani a Trieste?» (`meteo`); 3 la richiesta di Cividale della traccia (`meteo`, `cerca_luoghi`, `distanza`); 4 «Ci sono parchi acquatici a Venzone?» (`cerca_luoghi`); 5 «Cosa vedere a Codroipo?» (`cerca_luoghi`, località fuori corpus); 6 «Che tempo farà?» (`nessuno_strumento`); 7 «Scrivimi una poesia sul calcio» (`nessuno_strumento`)
  - `valuta_caso(caso: dict, risposta: dict) -> dict` → `{"id", "controlli_superati": bool, "dettagli": [str]}`: controlla che `strumenti_attesi ⊆ nomi usati`, che le fonti ci siano se `fonti_attese`, che non ci siano strumenti se `nessuno_strumento`, che `risposta["ok"]` sia vero. Il giudizio sul contenuto (rifiuto motivato, chiarimento, assenza dichiarata) resta manuale nel rapporto: il campo `"da_valutare_a_mano": true` per le tipologie 4, 6, 7.
  - `main()`: legge `URL_AGENTE` (predefinito `http://localhost:8000`), per ogni caso fa `POST /chat` (timeout 300 s), salva in `agente/valutazione/risultati/<AAAA-MM-GG_HHMM>.json` la lista `{caso, risposta completa, valutazione}` e stampa una tabella riassuntiva. Avvio: `python -m valutazione.valuta` da `agente/`.

- [ ] **Passo 1: test che falliscono** (solo `valuta_caso`, nessuna rete):
  - `test_caso_superato`: caso tipologia 3 e risposta con strumenti meteo, cerca_luoghi, distanza e una fonte → `controlli_superati is True`
  - `test_strumento_mancante`: manca `distanza` → `False`, un dettaglio menziona `distanza`
  - `test_fonti_mancanti`: `fonti_attese` e `fonti == []` → `False`
  - `test_nessuno_strumento_violato`: tipologia 7 con uno strumento usato → `False`
  - `test_risposta_errore`: `ok == False` → `False`
  - `test_casi_file_valido`: `casi.json` ha almeno un caso per ogni tipologia 1–7
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest agente/tests/test_valutazione.py -v` → FALLISCE.
- [ ] **Passo 3:** implementare.
- [ ] **Passo 4:** stesso comando → PASSA; poi, **con LM Studio acceso e un modello caricato**, `docker compose up -d` e `cd agente && ../.venv/Scripts/python -m valutazione.valuta` → file di risultati creato. Riportare all'utente la tabella (la valutazione reale si ripete dopo l'integrazione col RAG).
- [ ] **Passo 5: commit** `"Task 14: script di valutazione end-to-end"`; merge su `dev`; aggiornare `docs/HANDOFF.md`.

---

## Fuori da questo piano (punti di integrazione successivi)

- **RAG reale (ruolo 2):** sostituire il segnaposto di `cerca_luoghi` con la chiamata a `rag_fvg`,
  installarlo nell'immagine `mcp`, montare l'indice, test di contratto sul risultato reale. Si pianifica
  quando sono concordati firma, indice e punti aperti del contratto 1 (spec §10).
- **Applicazione (ruolo 3):** il suo compose completo sostituisce quello provvisorio; verifica con la sua
  interfaccia contro l'agente reale.
- Estensioni facoltative (streaming, `salva_itinerario`) solo a fine lavoro.

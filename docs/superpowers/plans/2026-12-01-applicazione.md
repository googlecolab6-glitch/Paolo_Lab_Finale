# Applicazione (interfaccia, conversazioni, compose) – Piano di implementazione

> **Per chi esegue:** SOTTO-SKILL OBBLIGATORIA: superpowers:subagent-driven-development (scelta del `CLAUDE.md`).
> I passi usano le caselle (`- [ ]`) per tenere traccia dell'avanzamento.

**Obiettivo:** la pagina web con conversazioni persistenti che parla con l'agente tramite il contratto 2, più il
pacchetto condiviso `contratti/` e il `docker-compose.yml`.

**Architettura:** `contratti/` definisce in un solo punto i modelli Pydantic del contratto 2 (e l'errore unico degli
strumenti), gli esempi JSON e un agente finto HTTP. `app/` è una FastAPI che salva conversazioni e messaggi in
SQLite, chiama l'agente con `httpx` traducendo ogni guasto in una risposta del contratto, e serve una pagina
HTML/JS/CSS senza build. Sul branch il compose avvia `web` + `agente_finto`; dopo il merge dei colleghi diventa
completo.

**Stack:** Python ≥ 3.12 (immagini Docker `python:3.12-slim`), FastAPI, Pydantic v2, httpx, uvicorn, sqlite3,
pytest; `marked` + `DOMPurify` copiati nel repo.

**Spec:** `docs/superpowers/specs/2026-12-01-applicazione-design.md` (contratto: `docs/contratti.md`).

## Vincoli globali

- Lingua: codice, nomi, commenti, messaggi e commit in **italiano**; nomi degli strumenti esattamente
  `cerca_luoghi`, `meteo`, `distanza`, `salva_itinerario`.
- Codice spiegabile alla lavagna: niente magia, funzioni piccole e nominate, commenti dove la scelta non è ovvia.
- Test automatici **senza rete né LM Studio** (agente sostituito da `httpx.MockTransport`).
- Dipendenze: solo `pydantic`, `fastapi`, `uvicorn`, `httpx`, `pytest`; versioni **esatte** (`==`) nei
  `pyproject.toml`, quelle installate al Task 1 (stesso stile di `rag/pyproject.toml`).
- Modelli: campi in più **ignorati** (default Pydantic, niente `extra="forbid"`); `suggerimenti` facoltativo,
  default `[]`.
- Un contratto cambia solo con modifica esplicita di documento + modelli + esempi + test insieme.
- Codici d'errore del turno: `modello_non_raggiungibile`, `errore_interno`, `agente_non_raggiungibile`,
  `timeout_agente`.
- Variabili: `AGENTE_URL` (default `http://agente:8001`; sul branch, finché non c'è l'agente vero, il compose usa
  `http://agente_finto:8001`), `AGENTE_TIMEOUT_S=120`, `CRONOLOGIA_MAX_MESSAGGI=20`,
  `DB_PERCORSO=/dati/conversazioni.db`.
- Commit piccoli, uno per task; **push solo su conferma dell'utente**.

## Ambiente di sviluppo (una volta)

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows (Git Bash); su Linux/macOS: source .venv/bin/activate
pip install -e "./contratti[finto,test]" -e "./app[test]"   # app/ esiste dal Task 3
```

Test: `python -m pytest contratti/tests` e `python -m pytest app/tests`.

## Punti da rivedere (Review Focus)

1. **Messaggio di soli spazi** (`"   "`) → `422` dall'API dell'app e dall'agente finto, nessun messaggio salvato.
   Test nei Task 1 e 5.
2. **L'agente risponde 500 o una pagina HTML** (proxy, crash) → `agente_non_raggiungibile`, mai eccezione verso
   l'interfaccia. Test nel Task 4.
3. **L'agente aggiunge un campo nuovo** alla risposta → accettata normalmente. Test nei Task 1 e 4.
4. **Invio su una conversazione inesistente** (id cancellato o inventato) → `404` senza chiamare l'agente.
   Test nel Task 5.
5. **Markdown dell'agente con HTML/script** (`<img onerror=...>`) → non eseguito, ripulito da DOMPurify.
   Controllo manuale nel Task 6 (nessun test JS automatico, per non aggiungere strumenti).

---

### Task 1: Modelli ed esempi del contratto 2 in `contratti/`

**File:**
- Crea: `contratti/pyproject.toml`, `contratti/src/contratti_fvg/__init__.py`,
  `contratti/src/contratti_fvg/modelli.py`, `contratti/src/contratti_fvg/esempi.py`,
  `contratti/src/contratti_fvg/esempi/{richiesta,risposta_riuscita,risposta_errore_strumento,risposta_turno_fallito}.json`,
  `.gitignore` (radice: `.venv/`, `__pycache__/`, `*.egg-info/`, `.pytest_cache/`, `.env`, `dati/`)
- Test: `contratti/tests/test_modelli.py`

**Interfacce:**
- Produce (in `contratti_fvg.modelli`):
  - `Ruolo = Literal["utente", "assistente"]`
  - `NomeStrumento = Literal["cerca_luoghi", "meteo", "distanza", "salva_itinerario"]`
  - `CodiceErrore = Literal["modello_non_raggiungibile", "errore_interno", "agente_non_raggiungibile", "timeout_agente"]`
  - `TestoNonVuoto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]`
  - `MessaggioCronologia(ruolo: Ruolo, testo: str)`
  - `RichiestaChat(id_conversazione: str, messaggio: TestoNonVuoto, cronologia: list[MessaggioCronologia])`
  - `ErroreStrumento(errore: str, messaggio: str, suggerimenti: list[str] = [])`
  - `Fonte(numero: int (ge=1), id: str, documento: str, sezione: str, url: str)`
  - `ChiamataStrumento(nome: NomeStrumento, argomenti: dict[str, Any], esito: Literal["ok", "errore"], errore: ErroreStrumento | None = None, durata_ms: int (ge=0))`
  - `ErroreTurno(codice: CodiceErrore, messaggio: str)`
  - `RispostaChat(risposta: str, fonti: list[Fonte], strumenti: list[ChiamataStrumento], citazioni_scartate: list[str], errore: ErroreTurno | None)`
  - `risposta_di_errore(codice: CodiceErrore, messaggio: str) -> RispostaChat` (risposta `""`, liste vuote)
- Produce (in `contratti_fvg.esempi`): `carica_esempio(nome: str) -> dict` (legge `esempi/<nome>.json` con
  `importlib.resources`; gli esempi sono dati del pacchetto: `[tool.setuptools.package-data]`).
- `pyproject.toml`: nome `contratti_fvg`, `requires-python = ">=3.12"`, dipendenza `pydantic`; extra
  `finto = [fastapi, uvicorn]`, `test = [pytest, httpx]`; layout `src/` come `rag/`.

- [ ] **Passo 1: test che falliscono** in `contratti/tests/test_modelli.py`:

```python
import pytest
from pydantic import ValidationError
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import (ErroreStrumento, RichiestaChat, RispostaChat,
                                   risposta_di_errore)

@pytest.mark.parametrize("nome", ["risposta_riuscita", "risposta_errore_strumento",
                                  "risposta_turno_fallito"])
def test_esempi_di_risposta_rispettano_il_contratto(nome):
    RispostaChat.model_validate(carica_esempio(nome))

def test_esempio_di_richiesta_rispetta_il_contratto():
    r = RichiestaChat.model_validate(carica_esempio("richiesta"))
    assert [m.ruolo for m in r.cronologia] == ["utente", "assistente"]

@pytest.mark.parametrize("messaggio", ["", "   "])
def test_messaggio_vuoto_o_di_soli_spazi_rifiutato(messaggio):
    with pytest.raises(ValidationError):
        RichiestaChat(id_conversazione="x", messaggio=messaggio, cronologia=[])

def test_ruolo_sconosciuto_rifiutato():
    dati = carica_esempio("richiesta"); dati["cronologia"][0]["ruolo"] = "sistema"
    with pytest.raises(ValidationError):
        RichiestaChat.model_validate(dati)

def test_campi_in_piu_ignorati():
    dati = carica_esempio("risposta_riuscita"); dati["campo_nuovo"] = 1
    dati["fonti"][0]["extra"] = "x"
    RispostaChat.model_validate(dati)

def test_campo_obbligatorio_mancante_rifiutato():
    dati = carica_esempio("risposta_riuscita"); del dati["fonti"]
    with pytest.raises(ValidationError):
        RispostaChat.model_validate(dati)

def test_suggerimenti_facoltativi():
    assert ErroreStrumento(errore="servizio_non_disponibile", messaggio="m").suggerimenti == []

def test_codice_errore_sconosciuto_rifiutato():
    with pytest.raises(ValidationError):
        risposta_di_errore("boh", "m")

def test_risposta_di_errore():
    r = risposta_di_errore("timeout_agente", "Troppo lento")
    assert (r.risposta, r.fonti, r.strumenti, r.citazioni_scartate) == ("", [], [], [])
    assert r.errore.codice == "timeout_agente" and r.errore.messaggio == "Troppo lento"
```

- [ ] **Passo 2:** `python -m pytest contratti/tests -v` → FAIL (`ModuleNotFoundError: contratti_fvg`).
- [ ] **Passo 3:** crea `pyproject.toml`, i modelli, `carica_esempio` e i 4 JSON copiando **alla lettera** gli
  esempi di `docs/contratti.md` (richiesta; turno riuscito; errore di uno strumento; turno fallito). Installa con
  `pip install -e "./contratti[finto,test]"` e fissa nel `pyproject.toml` le versioni esatte installate
  (`pip show`). Docstring di modulo in `modelli.py` che rimanda a `docs/contratti.md`.
- [ ] **Passo 4:** `python -m pytest contratti/tests -v` → tutti PASS.
- [ ] **Passo 5: commit** `git add .gitignore contratti && git commit -m "Aggiunge i modelli e gli esempi del contratto 2"`

### Task 2: Agente finto e test di contratto HTTP

**File:**
- Crea: `contratti/src/contratti_fvg/agente_finto.py`, `contratti/Dockerfile`, `.dockerignore` (radice: `.git`,
  `.venv`, `**/__pycache__`, `dati`, `.env`)
- Test: `contratti/tests/test_agente_finto.py`

**Interfacce:**
- Consuma: `RichiestaChat`, `RispostaChat`, `carica_esempio` (Task 1).
- Produce: `contratti_fvg.agente_finto:app` (FastAPI) con `POST /chat` (body `RichiestaChat`, risposta
  `RispostaChat`, sempre 200; 422 se non valida) e `GET /health` → `{"stato": "ok"}`. Scelta della risposta sul
  messaggio in minuscolo: contiene `"errore"` → `risposta_turno_fallito`; contiene `"meteo"` →
  `risposta_errore_strumento`; altrimenti `risposta_riuscita`.
- Immagine: `python:3.12-slim`, build con `context: .`, `pip install "./contratti[finto]"`, ascolta su
  `0.0.0.0:8001` (`uvicorn contratti_fvg.agente_finto:app`).

- [ ] **Passo 1: test che falliscono** (`fastapi.testclient.TestClient(app)`):
  `test_health_risponde_ok` (200, `{"stato": "ok"}`);
  `test_chat_restituisce_turno_riuscito` (messaggio «Cosa vedere a Cividale?» → `RispostaChat.model_validate(...)`
  ok, `errore is None`, `fonti[0].id == "Cividale_del_Friuli#Cosa_vedere#3"`);
  `test_chat_con_meteo_restituisce_errore_di_strumento` (`strumenti[0].esito == "errore"`, `errore is None`);
  `test_chat_con_errore_restituisce_turno_fallito` (`errore.codice == "modello_non_raggiungibile"`, status 200);
  `test_richiesta_non_valida_riceve_422` (corpo `{"messaggio": "   "}` → 422).
- [ ] **Passo 2:** `python -m pytest contratti/tests/test_agente_finto.py -v` → FAIL (modulo mancante).
- [ ] **Passo 3:** scrivi `agente_finto.py` (commento in testa: «finto, solo per sviluppo e test; non è l'agente»),
  `Dockerfile`, `.dockerignore`.
- [ ] **Passo 4:** `python -m pytest contratti/tests -v` → PASS; `docker build -f contratti/Dockerfile -t agente_finto .`
  → build riuscita.
- [ ] **Passo 5: commit** `git commit -m "Aggiunge l'agente finto del contratto 2"`

> **Punto di sincronizzazione (non è codice).** Mandare al gruppo `docs/contratti.md` + `contratti/` e chiedere
> conferma (soprattutto al collega 1: cronologia solo testo, revisore che numera `[n]`, `/health` indipendente da
> LM Studio, campi in più ignorati, `suggerimenti` facoltativo). Con la conferma e **su consenso dell'utente**,
> portare `contratti/` + `docs/contratti.md` su `main` (merge o cherry-pick) e fare push. I Task 3–7 possono
> procedere intanto sul branch.

### Task 3: Configurazione e database delle conversazioni

**File:**
- Crea: `app/pyproject.toml` (nome `app_fvg`, dipendenze `contratti_fvg`, `fastapi`, `uvicorn`, `httpx`; extra
  `test = [pytest]`; versioni esatte), `app/src/app_fvg/__init__.py`, `app/src/app_fvg/config.py`,
  `app/src/app_fvg/schemi.py`, `app/src/app_fvg/db.py`
- Test: `app/tests/test_db.py`, `app/tests/conftest.py` (fixture `percorso_db(tmp_path) -> Path` =
  `tmp_path / "sotto" / "conversazioni.db"`, già inizializzato)

**Interfacce:**
- Consuma: `MessaggioCronologia`, `RispostaChat`, `Fonte`, `ChiamataStrumento` (Task 1).
- Produce:
  - `config.Impostazioni` (dataclass frozen: `agente_url: str`, `agente_timeout_s: float`,
    `cronologia_max_messaggi: int`, `db_percorso: Path`) con default dalle variabili d'ambiente come
    `rag/src/rag_fvg/config.py`.
  - `schemi.ConversazioneBreve(id: str, titolo: str, aggiornata_il: str)`;
    `schemi.MessaggioSalvato(id: int, tipo: Literal["utente","assistente","errore"], testo: str, fonti: list[Fonte] | None, strumenti: list[ChiamataStrumento] | None, citazioni_scartate: list[str] | None, creato_il: str)`;
    `schemi.Conversazione(id: str, titolo: str, creata_il: str, aggiornata_il: str, messaggi: list[MessaggioSalvato])`;
    `schemi.NuovoMessaggio(messaggio: TestoNonVuoto)`.
  - In `db.py` (ogni funzione apre e chiude la sua connessione con `PRAGMA foreign_keys = ON`):
    - `TITOLO_INIZIALE = "Nuova conversazione"`, `LUNGHEZZA_TITOLO = 50`
    - `titolo_da_messaggio(testo: str) -> str` – spazi ripuliti e compressi; se più lungo di 50 caratteri, i primi
      50 più «…»
    - `inizializza(percorso: Path) -> None` – crea la cartella e le tabelle (SQL esatto nella spec § 5)
    - `crea_conversazione(percorso) -> Conversazione` (uuid4, titolo iniziale, nessun messaggio)
    - `elenco_conversazioni(percorso) -> list[ConversazioneBreve]` – `ORDER BY aggiornata_il DESC, rowid DESC`
    - `leggi_conversazione(percorso, id_conversazione: str) -> Conversazione | None`
    - `leggi_cronologia(percorso, id_conversazione, max_messaggi: int) -> list[MessaggioCronologia]` – solo
      `utente`/`assistente`, gli ultimi `max_messaggi` in ordine cronologico
    - `salva_messaggio_utente(percorso, id_conversazione, testo) -> None` – se è il primo messaggio aggiorna il
      titolo; aggiorna `aggiornata_il`
    - `salva_risposta(percorso, id_conversazione, risposta: RispostaChat) -> None` – `errore is None` → tipo
      `assistente` con le tre colonne JSON (`json.dumps` di `model_dump`); altrimenti tipo `errore`,
      `testo = risposta.errore.messaggio`, colonne JSON `NULL`; aggiorna `aggiornata_il`
  - Date: `datetime.now(timezone.utc).isoformat()`.

- [ ] **Passo 1: test che falliscono** in `app/tests/test_db.py`:
  - `test_inizializza_crea_la_cartella_mancante` (la cartella `sotto/` esiste dopo la fixture)
  - `test_nuova_conversazione_ha_titolo_iniziale_e_nessun_messaggio`
  - `test_titolo_dal_primo_messaggio` – `titolo_da_messaggio("  Cosa   vedere a Cividale?  ") == "Cosa vedere a Cividale?"`;
    un testo di 60 `"a"` → 50 `"a"` + `"…"`; il titolo cambia solo al primo messaggio, non al secondo
  - `test_elenco_dalla_piu_recente` – crea A, B; messaggio in A → l'elenco è `[A, B]`
  - `test_risposta_riuscita_andata_e_ritorno` – `salva_risposta` con `carica_esempio("risposta_riuscita")` →
    `leggi_conversazione` restituisce `fonti`/`strumenti` uguali all'esempio
  - `test_turno_fallito_salvato_come_errore` – tipo `"errore"`, testo = `errore.messaggio`, `fonti is None`
  - `test_cronologia_esclude_errori_e_altre_conversazioni` – in A: utente, assistente, errore; in B: utente →
    cronologia di A = 2 messaggi `utente`, `assistente`
  - `test_cronologia_limitata_agli_ultimi_n` – 25 messaggi, `max_messaggi=20` → i 20 più recenti, il primo è il n. 6
  - `test_dati_presenti_dopo_riapertura` – nuova chiamata a `inizializza` sullo stesso file non cancella nulla
  - `test_conversazione_inesistente` – `leggi_conversazione(p, "no") is None`
- [ ] **Passo 2:** `pip install -e "./app[test]"`; `python -m pytest app/tests -v` → FAIL (import).
- [ ] **Passo 3:** implementa `config.py`, `schemi.py`, `db.py` con le firme sopra.
- [ ] **Passo 4:** `python -m pytest app/tests -v` → PASS.
- [ ] **Passo 5: commit** `git commit -m "Aggiunge configurazione e database delle conversazioni"`

### Task 4: Client dell'agente

**File:**
- Crea: `app/src/app_fvg/client_agente.py`
- Test: `app/tests/test_client_agente.py`

**Interfacce:**
- Consuma: `RichiestaChat`, `RispostaChat`, `risposta_di_errore` (Task 1).
- Produce: `chiedi(url_agente: str, richiesta: RichiestaChat, timeout_s: float, transport: httpx.BaseTransport | None = None) -> RispostaChat`
  – `httpx.Client(timeout=timeout_s, transport=transport)`, `POST {url_agente}/chat` con
  `richiesta.model_dump()`. **Non solleva mai eccezioni.** Testi esatti:
  - `MESSAGGIO_NON_RAGGIUNGIBILE = "L'assistente non è raggiungibile in questo momento. Riprova tra poco."`
  - `MESSAGGIO_TIMEOUT = "L'assistente non ha risposto in tempo. Riprova tra poco."`
  - Ordine dei casi: `httpx.TimeoutException` → `timeout_agente`; altri `httpx.HTTPError` →
    `agente_non_raggiungibile`; stato ≠ 200 → `agente_non_raggiungibile`; JSON non valido o
    `ValidationError` → `agente_non_raggiungibile`; altrimenti la `RispostaChat` dell'agente com'è (anche con
    `errore` valorizzato). Ogni guasto si registra con `logging.warning` (motivo tecnico nei log, frase
    semplice al turista).

- [ ] **Passo 1: test che falliscono**, ognuno con un `httpx.MockTransport(gestore)`:
  - `test_turno_riuscito_restituito_com_e` (gestore risponde `carica_esempio("risposta_riuscita")`; controlla
    anche che il corpo ricevuto sia la richiesta e il percorso `/chat`)
  - `test_errore_dell_agente_inoltrato` (esempio `risposta_turno_fallito` → `codice == "modello_non_raggiungibile"`)
  - `test_campo_in_piu_accettato` (esempio riuscito + `"novita": 1` → `errore is None`)
  - `test_connessione_rifiutata` (gestore solleva `httpx.ConnectError("x")` → `agente_non_raggiungibile`,
    `messaggio == MESSAGGIO_NON_RAGGIUNGIBILE`)
  - `test_timeout` (solleva `httpx.ReadTimeout("x")` → `timeout_agente`, `MESSAGGIO_TIMEOUT`)
  - `test_stato_500_con_html` (`httpx.Response(500, text="<html>")` → `agente_non_raggiungibile`)
  - `test_json_non_conforme` (`200` con `{"risposta": "ciao"}` → `agente_non_raggiungibile`)
- [ ] **Passo 2:** `python -m pytest app/tests/test_client_agente.py -v` → FAIL.
- [ ] **Passo 3:** implementa `chiedi` come sopra.
- [ ] **Passo 4:** `python -m pytest app/tests -v` → PASS.
- [ ] **Passo 5: commit** `git commit -m "Aggiunge il client HTTP dell'agente con gestione degli errori"`

### Task 5: API delle conversazioni

**File:**
- Crea: `app/src/app_fvg/principale.py`, `app/src/app_fvg/static/index.html` (segnaposto minimo, completato nel
  Task 6)
- Test: `app/tests/test_api.py`

**Interfacce:**
- Consuma: `Impostazioni` (Task 3), funzioni di `db` e `schemi` (Task 3), `chiedi` (Task 4).
- Produce: `crea_app(impostazioni: Impostazioni | None = None, transport: httpx.BaseTransport | None = None) -> FastAPI`
  (factory: senza argomenti legge l'ambiente; chiama `db.inizializza`; avvio con
  `uvicorn --factory app_fvg.principale:crea_app`). Endpoint ed esatti codici come nella spec § 6:
  `GET /` (file `static/index.html`), `/static` (`StaticFiles`), `GET /health`, `GET /api/conversazioni`,
  `POST /api/conversazioni` (201), `GET /api/conversazioni/{id}` (404 `"Conversazione non trovata"`),
  `POST /api/conversazioni/{id}/messaggi` (body `NuovoMessaggio`, risposta `RispostaChat`; flusso in 6 passi della
  spec § 6: cronologia letta **prima** di salvare il messaggio dell'utente). Endpoint `def` sincroni.

- [ ] **Passo 1: test che falliscono** con `TestClient(crea_app(Impostazioni(agente_url="http://agente", agente_timeout_s=5, cronologia_max_messaggi=20, db_percorso=tmp_path/"c.db"), transport=MockTransport(...)))`.
  Il gestore finto registra in una lista i corpi ricevuti:
  - `test_health`
  - `test_crea_e_elenca_conversazioni` (201; titolo `"Nuova conversazione"`; elenco con 1 elemento)
  - `test_turno_riuscito_salvato` – POST messaggio → risposta = esempio riuscito; `GET` conversazione → 2 messaggi
    (`utente`, `assistente` con `fonti[0].numero == 1`); titolo = messaggio
  - `test_cronologia_inviata_solo_della_conversazione` – due conversazioni A e B con un turno ciascuna; al secondo
    turno di A il corpo ricevuto ha `id_conversazione == A`, `messaggio` = nuovo testo, `cronologia` = i 2
    messaggi di A (senza il nuovo messaggio, senza B)
  - `test_agente_spento_salva_errore_e_risponde_200` – gestore solleva `ConnectError` → 200,
    `errore.codice == "agente_non_raggiungibile"`; conversazione = `utente`, `errore`; al turno dopo la
    cronologia inviata non contiene l'errore
  - `test_messaggio_di_soli_spazi_422` – `{"messaggio": "   "}` → 422, nessun messaggio salvato, agente non chiamato
  - `test_conversazione_inesistente_404` – GET e POST messaggi su `"inesistente"` → 404, agente non chiamato
  - `test_pagina_principale` – `GET /` → 200, `text/html`
- [ ] **Passo 2:** `python -m pytest app/tests/test_api.py -v` → FAIL.
- [ ] **Passo 3:** implementa `crea_app`.
- [ ] **Passo 4:** `python -m pytest app/tests -v` → PASS.
- [ ] **Passo 5: commit** `git commit -m "Aggiunge l'API delle conversazioni"`

### Task 6: Interfaccia web

**File:**
- Crea/Modifica: `app/src/app_fvg/static/index.html`, `static/app.js`, `static/stile.css`,
  `static/vendor/marked.min.js`, `static/vendor/purify.min.js`, `static/vendor/LEGGIMI.md` (versioni e licenze
  delle due librerie: MIT e Apache-2.0/MPL-2.0)
- Test: `app/tests/test_api.py` (aggiunta)

**Interfacce:**
- Consuma: API del Task 5.
- Produce: pagina come lo schizzo della spec § 8. `app.js` senza framework, funzioni: `caricaElenco()`,
  `apriConversazione(id)`, `nuovaConversazione()`, `mostraMessaggio(messaggio)`, `mostraFonti(fonti)`,
  `mostraStrumenti(strumenti, citazioniScartate)`, `inviaMessaggio()`, `impostaAttesa(attiva)`.
  Regole fissate dalla spec: si apre la conversazione più recente all'avvio; il messaggio dell'utente compare
  subito, poi a risposta arrivata si ricaricano conversazione ed elenco dal server; Markdown =
  `DOMPurify.sanitize(marked.parse(testo))`, link con `target="_blank" rel="noopener"`; fonti solo da `fonti`;
  `<details>` «Strumenti utilizzati (n)» con nome, argomenti (JSON), esito, `errore.messaggio`, durata in ms, e
  «Citazioni scartate dal controllo: n» se n > 0; Invio invia, Maiusc+Invio va a capo; durante l'attesa
  textarea e pulsante disabilitati e indicatore visibile, riabilitati in un blocco `finally`; messaggi `errore`
  con stile di avviso; piè di pagina «Contenuti tratti da Wikivoyage, licenza CC BY-SA 4.0» con link a
  `https://creativecommons.org/licenses/by-sa/4.0/` e a `https://it.wikivoyage.org/`.
  Librerie scaricate una volta da `https://cdn.jsdelivr.net/npm/marked@<versione>/marked.min.js` e
  `https://cdn.jsdelivr.net/npm/dompurify@<versione>/dist/purify.min.js` (ultima stabile) e committate.

- [ ] **Passo 1: test che falliscono** in `test_api.py`: `test_pagina_contiene_attribuzione_e_pulsante` (`GET /`
  contiene `"Nuova conversazione"` e `"CC BY-SA"`); `test_librerie_servite` (`/static/vendor/marked.min.js`,
  `/static/vendor/purify.min.js`, `/static/app.js`, `/static/stile.css` → 200).
- [ ] **Passo 2:** `python -m pytest app/tests -v` → FAIL.
- [ ] **Passo 3:** scrivi pagina, script, stile; scarica le librerie.
- [ ] **Passo 4:** `python -m pytest app/tests -v` → PASS.
- [ ] **Passo 5: controllo manuale** con l'agente finto in locale:
  `uvicorn contratti_fvg.agente_finto:app --port 8001` e, in un altro terminale,
  `AGENTE_URL=http://localhost:8001 DB_PERCORSO=dati/conversazioni.db uvicorn --factory app_fvg.principale:crea_app --port 8000`.
  Su `http://localhost:8000` verificare: requisiti 1–7 della traccia; tabella Markdown resa; fonti con link;
  pannello strumenti con l'errore di `meteo` (messaggio con «meteo»); messaggio con «errore» → avviso e invio
  riabilitato; agente finto fermato → avviso «non raggiungibile», pagina usabile; Review Focus 5: inserire
  temporaneamente in un esempio `<img src=x onerror="alert(1)">` → nessun alert (poi ripristinare l'esempio).
  Annotare l'esito nel messaggio di commit o nell'handoff.
- [ ] **Passo 6: commit** `git commit -m "Aggiunge l'interfaccia web"`

### Task 7: Docker Compose (fase 1), README e comandi

**File:**
- Crea: `app/Dockerfile`, `docker-compose.yml`, `.env.example`
- Modifica: `README.md` (sezioni Avvio, Configurazione, Contratti tra componenti, Verifica manuale, Fonti e
  licenze), `CLAUDE.md` (sezione «Comandi»), `docs/handoff_applicazione.md` (stato)

**Interfacce:**
- Consuma: immagine `contratti/Dockerfile` (Task 2), `crea_app` (Task 5).
- Produce:
  - `app/Dockerfile`: `python:3.12-slim`, `context: .`, installa `./contratti` e `./app`,
    `CMD ["uvicorn", "--factory", "app_fvg.principale:crea_app", "--host", "0.0.0.0", "--port", "8000"]`.
  - `docker-compose.yml` con due servizi:
    - `web`: build `app/Dockerfile`, `ports: ["8000:8000"]`, `volumes: ["conversazioni:/dati"]`, environment
      `AGENTE_URL: ${AGENTE_URL:-http://agente_finto:8001}`, `AGENTE_TIMEOUT_S: ${AGENTE_TIMEOUT_S:-120}`,
      `CRONOLOGIA_MAX_MESSAGGI: ${CRONOLOGIA_MAX_MESSAGGI:-20}`, `DB_PERCORSO: /dati/conversazioni.db`;
      healthcheck `python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"`;
      **nessun `depends_on`**.
    - `agente_finto`: build `contratti/Dockerfile`, healthcheck uguale sulla porta 8001.
    - Volume `conversazioni`. Nessun `env_file` obbligatorio: senza `.env` valgono i default (macchina pulita).
  - `.env.example` con le quattro variabili dell'app commentate in italiano.
  - README: «Contratti tra componenti» = sintesi del contratto 2 + rimando a `docs/contratti.md` (bozza da mandare
    ai colleghi); «Verifica manuale» = la lista del Task 6 passo 5 + persistenza dopo riavvio.

- [ ] **Passo 1: verifica che fallisce:** `docker compose config` → errore (file mancante).
- [ ] **Passo 2:** scrivi Dockerfile, compose, `.env.example`.
- [ ] **Passo 3: verifica:** `docker compose up --build -d`, poi `docker compose ps` → `web` e `agente_finto`
  `healthy`; su `http://localhost:8000` un turno con l'agente finto funziona.
- [ ] **Passo 4: persistenza:** `docker compose restart` (e poi `docker compose down` + `up`, senza `-v`) → la
  conversazione c'è ancora. `docker compose stop agente_finto` → messaggio d'errore in pagina, pagina usabile.
- [ ] **Passo 5:** aggiorna README, `CLAUDE.md` (comandi di test, avvio, agente finto) e handoff.
- [ ] **Passo 6:** `python -m pytest contratti/tests app/tests` → tutto PASS.
- [ ] **Passo 7: commit** `git commit -m "Aggiunge Docker Compose dell'applicazione e documentazione"`

### Task 8: Integrazione dopo il merge dei colleghi (fase 2)

Si esegue quando `rag/` e `agente/` sono su `main` con i loro Dockerfile. Si fissa allora la parte che oggi dipende
da loro (percorsi dei Dockerfile, comando di ingestion, variabili di LM Studio).

**File:** Modifica `docker-compose.yml`, `.env.example`, `README.md`.

**Interfacce:** servizi della spec § 9:
- `qdrant` (`qdrant/qdrant:<versione fissata>`, volume `qdrant_dati`);
- `mcp` (build dei colleghi, volume `modelli`, `depends_on: qdrant` avviato);
- `agente` (porta `8001:8001`, `LMSTUDIO_URL: ${LMSTUDIO_URL:-http://host.docker.internal:1234/v1}`,
  `extra_hosts: ["host.docker.internal:host-gateway"]`, `depends_on: mcp` sano);
- `ingestion` in `profiles: ["ingestion"]`;
- `agente_finto` spostato in `profiles: ["finto"]`;
- default `AGENTE_URL` riportato a `http://agente:8001`; `web` resta senza `depends_on`.

- [ ] **Passo 1:** `docker compose config` valido; `docker compose run --rm ingestion` termina senza errori.
- [ ] **Passo 2:** `docker compose up` con LM Studio acceso → la domanda d'esempio del README (Cividale, sabato,
  pioggia) riceve risposta con fonti e pannello strumenti.
- [ ] **Passo 3:** LM Studio spento → `modello_non_raggiungibile` mostrato in pagina, sistema non bloccato;
  `docker compose stop agente` → `agente_non_raggiungibile`.
- [ ] **Passo 4:** ripetere la verifica manuale del README; commit `"Completa Docker Compose con tutti i servizi"`.

## Calendario indicativo (consegna 16 dicembre)

| Giorni | Lavoro |
|---|---|
| 1–2 dic | Task 1–2, poi invio dei contratti al gruppo |
| 3–8 dic | Task 3–7 (in parallelo alla conferma del gruppo) |
| 9–12 dic | Task 8 appena i colleghi hanno fatto il merge; supporto allo script di valutazione |
| 13–15 dic | Estensioni facoltative (rinomina/eliminazione), rifiniture, margine |
| 16 dic | Consegna |

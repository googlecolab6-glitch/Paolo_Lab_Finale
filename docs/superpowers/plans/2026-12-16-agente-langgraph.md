# Agente con LangGraph — piano

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** sostituire il `for` di `_ciclo` con uno `StateGraph` di LangGraph, a comportamento identico.

**Architecture:** nuovo modulo `agente/agente_fvg/grafo.py` con lo stato del turno, quattro nodi (`modello`, `strumenti`, `verifica`, `limite`)
e gli archi condizionali; `ciclo._ciclo` costruisce lo stato iniziale e invoca il grafo. Gli helper restano in `ciclo.py`.

**Tech Stack:** Python 3.12 (Docker) / 3.13 (venv locale), `langgraph`, client OpenAI verso LM Studio come oggi.

**Spec:** `docs/superpowers/specs/2026-12-16-agente-langgraph-design.md`

## Global Constraints
- `esegui_turno` invariata nella firma e nel risultato; i test esistenti dell'agente passano senza modifiche.
- Niente `ChatOpenAI`, `ToolNode`, `create_react_agent`, adattatori MCP di LangChain; nessun checkpointer.
- Ordine degli eventi di streaming identico (testo del modello, `strumento_inizio`/`strumento_fine`), la riscrittura non si trasmette.
- Il grafo non deve fermarsi per `recursion_limit` prima dei `max_iterazioni` giri: `recursion_limit` ≥ 4 × `max_iterazioni` + 5.
- Commit solo su conferma esplicita dell'utente (CLAUDE.md): i passi "commit" sono proposte.

## Review Focus
- Limite di giri raggiunto durante la revisione → vale la bozza (oggi `return bozza` dopo il `for`).
- Giro di revisione all'ultimo giro → nessuna revisione, risposta finale (oggi `giro == max_iterazioni - 1`).
- `ModelloLento`/`ModelloNonRaggiungibile` lanciati dentro un nodo arrivano a `esegui_turno` senza essere avvolti da LangGraph.
- Helper chiamati attraverso il modulo `ciclo` (es. `ciclo._esegui`), così un monkeypatch in un test continua a valere.
- Un secondo lotto di strumenti dimenticati (g01) eseguito nello stesso nodo `strumenti`, prima di tornare al modello.

---

### Task 1: Grafo del turno

**Files:**
- Create: `agente/agente_fvg/grafo.py`
- Modify: `agente/agente_fvg/ciclo.py` (`_ciclo` diventa: stato iniziale + `await grafo.ainvoke(...)`)
- Modify: `agente/pyproject.toml` (`langgraph` nelle dipendenze; descrizione "ciclo agentico con LangGraph")
- Test: `agente/tests/test_grafo.py`

**Interfaces:**
- Produces: `costruisci_grafo() -> CompiledStateGraph` (compilato una volta, a livello di modulo: `GRAFO`);
  `StatoTurno(TypedDict, total=False)` con un campo per ogni variabile locale di oggi in `_ciclo` (`messaggi`, `elenco`, `nomi_validi`,
  `registro`, `km_ammessi`, `chiamati`, `passaggi_visti`, `note_da_riferire`, `bozza`, `residui_bozza`, `cerca_alla_bozza`, `cerca_chiamato`,
  `riprova_chiesta`, `testi_strumenti`, `cerca_senza_luogo`, `fuori_guida`, `localita_non_coperta`, `localita_cercata`, `vicina_trovata`,
  `completata`, `non_coperta_nel_turno`) più `giro: int`, `risposta: RispostaModello | None`, `finale: RispostaChat | None`, e gli ingressi
  `richiesta`, `modello`, `strumenti`, `max_iterazioni`, `oggi`, `eventi`, `revisione_bozza`.
- Nodi: `modello` (chiamata al modello + ricerca dimenticata A7, incrementa `giro`), `strumenti` (corpo del ramo con chiamate, lotti compresi),
  `verifica` (corpo del ramo senza chiamate: imposta `finale` oppure prepara la revisione), `limite` (bozza se c'è, altrimenti `RISPOSTA_LIMITE`).
- Archi: START → `modello` se `giro < max_iterazioni`; `modello` → `strumenti` se `risposta.chiamate`, altrimenti `verifica`;
  `strumenti` → `modello` se `giro < max_iterazioni`, altrimenti `limite`; `verifica` → END se `finale`, altrimenti `modello`/`limite` come sopra.

- [ ] **Step 1:** test in `test_grafo.py`: `test_grafo_ha_i_nodi` (nodi `{"modello","strumenti","verifica","limite"}` in `GRAFO.get_graph().nodes`),
  `test_ciclo_usa_langgraph` (con il modello finto di `tests/finti.py` che chiede uno strumento poi risponde, `esegui_turno` dà la stessa
  risposta di prima e `ciclo.GRAFO` / `grafo.GRAFO` è un grafo compilato), `test_limite_con_bozza` (revisione accesa, modello che chiede
  sempre strumenti dopo la bozza → risposta = bozza), `test_modello_lento_non_avvolto` (`ModelloLento` → codice `modello_non_raggiungibile`).
- [ ] **Step 2:** eseguirli: falliscono (`agente_fvg.grafo` non esiste).
- [ ] **Step 3:** scrivere `grafo.py` spostando il codice del `for` nei nodi così com'è (gli helper chiamati come `ciclo.X`, import del modulo);
  ogni nodo restituisce solo i campi che cambia; liste e `registro` mutabili possono essere aggiornati in posto e restituiti.
  `_ciclo` passa `config={"recursion_limit": 4 * max_iterazioni + 5}`.
- [ ] **Step 4:** `PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest contratti/tests agente/tests -q` → tutto verde (test esistenti invariati).
- [ ] **Step 5:** commit proposto: "agente con LangGraph: il ciclo for diventa un grafo".

### Task 2: Docker e prova vera
- [ ] `docker compose up -d --build agente`; 2–3 casi della batteria (`valutazione/batteria_integrazione.py --casi ...`) con LM Studio acceso,
  esito come nella batteria ridotta del 15-12.

### Task 3: Documenti
- [ ] README sezione "Agente" (riga "scritto a mano, senza LangGraph") e voce nelle scelte tecniche: problema, tecnica (grafo a stato
  esplicito, nodi e archi), perché, alternativa scartata (`create_react_agent`), limiti.
- [ ] `docs/claude/CLAUDE-agente-e-strumenti.md` riga 55; slide 17 in `presentazione/crea_presentazione.py` e nota in `presentazione/testi.py`;
  rigenerare la presentazione.

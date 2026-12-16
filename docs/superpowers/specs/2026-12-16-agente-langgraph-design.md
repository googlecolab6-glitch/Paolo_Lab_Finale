# Agente con LangGraph — design (2026-12-16, approvato dall'utente)

## Perché
Il ciclo dell'agente (`agente/agente_fvg/ciclo.py`, `_ciclo`) è un `for` scritto a mano. L'utente chiede che l'agente usi il
framework LangGraph invece del ciclo `for` (probabile requisito di consegna/valutazione). Consegna: oggi.

## Obiettivi
- `_ciclo` diventa uno `StateGraph` di LangGraph: lo stesso comportamento di oggi, turno per turno.
- Stato del grafo = le variabili del turno di oggi (`messaggi`, `chiamati`, `registro`, `km_ammessi`, `bozza`, `fuori_guida`, …) + contatore dei giri.
- Nodi: `modello` (chiama LM Studio, streaming), `strumenti` (chiamate MCP con le correzioni attuali e gli strumenti dimenticati),
  `verifica` (pulizie, citazioni, problemi della bozza), `limite` (risposta fissa a giri finiti). Il fuori tema resta un nodo iniziale opzionale.
- Archi condizionali: modello → strumenti / verifica; strumenti → modello; verifica → modello (revisione) / fine; → limite a giri finiti.

## Non obiettivi / anti-obiettivi
- Nessun cambio di comportamento: niente `create_react_agent`, `ToolNode`, `ChatOpenAI` o adattatori MCP di LangChain.
- Firma di `esegui_turno`, contratti, sito e streaming invariati; i test esistenti devono passare senza modifiche.

## Approcci
- **Scelto — grafo fedele:** il codice del `for` diviso in nodi, client del modello e MCP attuali. Stesse risposte, rischio basso.
- Scartato — `create_react_agent` + `ToolNode` + adattatori MCP: più idiomatico ma perde le correzioni misurate dalle batterie e cambia le risposte il giorno della consegna.

## Vincoli e verifiche
- Dipendenza `langgraph` nel `pyproject.toml` dell'agente; immagine `agente` da ricostruire.
- Test: tutti quelli esistenti + test sul grafo (nodi e archi); poi 2–3 casi veri della batteria col sistema avviato.
- Documenti: README "Agente" e scelta tecnica, `docs/claude/CLAUDE-agente-e-strumenti.md`, slide dell'agente.

## Lasciato al costruttore
Nomi esatti dei campi dello stato; come passare oggetti non serializzabili (registro, callback degli eventi, client) — basta
che il grafo giri senza checkpointer.

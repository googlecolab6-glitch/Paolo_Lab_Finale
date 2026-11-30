# Handoff – stato del lavoro

> Documento di passaggio di consegne: chi riprende il lavoro (un membro del gruppo o una nuova
> sessione di Claude) parte da qui. Aggiornarlo a ogni passo importante.

**Ultimo aggiornamento:** 2026-11-30
**Fase attuale:** design doc del ruolo 1 **approvato**; piano scritto in
`docs/superpowers/plans/2026-11-30-agente-e-strumenti.md` (14 task), **in attesa di revisione dell'utente**
(`docs/superpowers/specs/2026-11-30-agente-e-strumenti-design.md`).
**Codice scritto:** nessuno (per regola, nessun codice prima dell'approvazione del design doc).

## Divisione del lavoro (aggiornata 2026-11-30)
- **Il RAG non si fa in questo filone di lavoro:** il ruolo 2 *Documenti e retrieval* (acquisizione da
  Wikivoyage, pulizia, chunking, metadati, embedding, indice e strumento `cerca_luoghi`) è di un altro
  membro del gruppo, che lo sviluppa in autonomia.
- Qui ci si interfaccia con il RAG **solo tramite il contratto 1** (parametri e risultati di `cerca_luoghi`,
  formato di errore): il contratto va concordato con il collega e, finché il suo modulo non è pronto,
  si usa un `cerca_luoghi` finto che restituisce esempi conformi al contratto.
- In questo filone si segue **solo il ruolo 1 *Agente e strumenti*** (ciclo dell'agente, istruzioni di
  sistema, server MCP, strumenti `meteo` e `distanza`). Il ruolo 3 *Applicazione* (interfaccia, database
  conversazioni, Docker Compose) è di un altro membro: ci si interfaccia tramite il contratto 2, con
  un'interfaccia/client finto per i test.
- Scelte su database vettoriale, modello di embedding, chunking e dump vs API Wikivoyage: **decide il
  collega**, non vanno più discusse qui.

## Documenti di riferimento
- `docs/traccia.md`: testo completo della traccia e delle istruzioni di lavoro.
- `docs/contratti.md`: i due contratti approvati, con esempi JSON.
- `CLAUDE.md`: regole di lavoro per Claude (bozza, da completare dal gruppo).
- `README.md`: README iniziale (da completare man mano).

## Flusso di lavoro concordato
1. **Brainstorming** (superpowers:brainstorming), una decisione alla volta, nell'ordine:
   1. Stack ✅ approvato 2026-11-30
   2. Contratti tra componenti ✅ approvati 2026-11-30, in `docs/contratti.md`: (contratto 1 `cerca_luoghi`, contratto 2 interfaccia ↔ agente), con esempi JSON, da approvare
   3. ✅ Date relative; verifica delle citazioni nel codice (database vettoriale, embedding e dump vs API
      Wikivoyage non sono più di questo filone: li decide il collega del RAG)
2. **Design doc** in `docs/superpowers/specs/AAAA-MM-GG-<tema>-design.md`, da approvare.
3. **Piano** (superpowers:writing-plans): blocco comune → tre filoni paralleli (uno per ruolo, con finti
   componenti) → punti di integrazione.
4. **Esecuzione** con subagent-driven-development, TDD su ogni task, worktree, code review a fine blocco,
   verification-before-completion.

## Decisioni prese
| Decisione | Stato |
|---|---|
| Repository: `https://github.com/googlecolab6-glitch/Paolo_Lab_Finale`, branch `main` | ✅ fatto |
| Lingua: italiano per comunicazione e documenti; nomi strumenti come da traccia | ✅ dalla traccia |
| RAG (ruolo 2, incluso `cerca_luoghi`) affidato a un altro membro del gruppo | ✅ 2026-11-30 |
| Contratto 1 (`cerca_luoghi` + formato di errore unico `{ok:false, errore:{codice,messaggio,dettagli}}`), come proposto in conversazione; da mostrare al collega del RAG (formato `id`, nomi sezioni) | ✅ approvato 2026-11-30 |
| Contratto 2 (`POST /chat`, cronologia mandata dall'applicazione, agente senza stato) | ✅ approvato 2026-11-30 |
| Date relative (strada B): `meteo` accetta `data` ISO oppure `oggi`/`domani`/`dopodomani`/giorno della settimana; risolve il codice con fuso Europe/Rome; il risultato riporta data e giorno calcolati; data di oggi nel prompt solo come informazione. Regola: giorno della settimana = prossima occorrenza **incluso oggi** (sabato detto di sabato = oggi). Scartate: A (calcolo fatto dal modello, vietato dalla traccia), C (strumento `risolvi_data` in più) | ✅ approvato 2026-11-30 |
| Verifica citazioni (strada A): l'agente etichetta i risultati di `cerca_luoghi` del turno con `F1`, `F2`… (stesso id = stessa etichetta), il modello cita `[Fn]`, il codice tiene solo etichette esistenti, costruisce `fonti` dai risultati veri, rinumera in `[1]`, `[2]`… e rimuove le citazioni non verificabili aggiungendo una nota. Contratti invariati. Scartate: B (tutte le fonti del turno, anche non usate), C (risposta JSON, poco affidabile con modelli piccoli) | ✅ approvato 2026-11-30 |
| Modifica contratto 1: `SERVIZIO_NON_DISPONIBILE` anche per `distanza` (geocoding) — da segnalare al gruppo | ✅ approvata 2026-11-30 |
| Blocco comune (`contratti/` condiviso, esempi, test di contratto, compose provvisorio `agente`+`mcp`) a carico del ruolo 1 | ✅ approvato 2026-11-30 |
| Git: si lavora su `feature/agente-e-strumenti`, si porta su `dev` con merge; `main` non si tocca | ✅ 2026-11-30 |
| Design doc del ruolo 1 (`docs/superpowers/specs/2026-11-30-agente-e-strumenti-design.md`) | ✅ approvato 2026-11-30 |
| Stack (sotto), con `cerca_luoghi` integrato secondo la strada A | ✅ approvato 2026-11-30 |

## Decisione 1 – Stack (APPROVATA 2026-11-30)

**Integrazione del RAG (strada A, approvata):** il server MCP del ruolo 1 importa il pacchetto Python del
collega (`rag_fvg`) ed espone `cerca_luoghi` accanto a `meteo` e `distanza`: un solo server, un solo container
`mcp`. Il punto di contatto è una funzione Python che restituisce il formato del contratto 1.
Scartata la strada B (server MCP separato del collega, agente collegato a due server): un container e una
connessione in più senza vantaggi per un prototipo.


| Scelta | Proposta | Motivo |
|---|---|---|
| Linguaggio | Python 3.12 + FastAPI + Pydantic | Pydantic = modelli tipizzati dei contratti in un unico punto condiviso |
| Ciclo agente | Scritto a mano (~100 righe), no LangGraph | Spiegabile alla lavagna: `for` fino a `MAX_ITERAZIONI`, arresto quando il modello non chiede strumenti |
| Client modello | SDK `openai` con `base_url` di LM Studio da `.env` | API compatibile richiesta, una sola dipendenza |
| MCP | SDK ufficiale `mcp` (FastMCP), server in container separato, trasporto Streamable HTTP | Confine netto ruoli 1/2, si collega con compose. stdio scartato: obbligherebbe agente e server nello stesso container |
| Servizi | `web` (UI + API conversazioni) → `agente` (HTTP, contratto 2) → `mcp` (strumenti + indice) | Un container per ruolo; agente finto attivabile da `.env`; `web` gestisce l'agente non raggiungibile |
| Frontend | HTML + JS + CSS semplici serviti da FastAPI; Markdown con `marked` + `DOMPurify` copiati nel repo | Nessuna build. Streamlit scomodo per layout a due colonne e blocco invio; React eccessivo |
| DB conversazioni | SQLite su volume Docker, modulo `sqlite3` della libreria standard | Zero container in più, due tabelle |
| Streaming | No nel blocco base (estensione finale) | La verifica citazioni avviene a risposta completa; contratto 2 resta richiesta/risposta |

**Modelli LM Studio suggeriti** (buon tool calling): Qwen3 8B (prima scelta), Qwen2.5 7B Instruct,
Llama 3.1 8B Instruct; con GPU ≥ 16 GB: Qwen3 14B o Mistral Small.

**Se il tool calling è inaffidabile:** temperatura 0–0,2; descrizioni degli strumenti brevi e precise;
argomenti validati con Pydantic e, se invalidi, rimandati al modello come errore del contratto perché si
corregga; un solo nuovo tentativo poi risposta controllata; in ultima istanza cambiare modello
(lo script di valutazione serve anche a confrontarli).

## Ricognizione già fatta: pagine Wikivoyage (API, 2026-11-24)

> Solo materiale di riferimento da passare al collega del RAG: l'elenco definitivo delle località del
> corpus lo decide lui.

Dimensione del wikitesto in byte. Tutte esistono con contenuto utile salvo dove indicato.

| Pagina | Byte | Note |
|---|---|---|
| Trieste | 50 960 | |
| Gorizia | 43 247 | |
| Udine | 42 703 | |
| Forni di Sopra | 32 637 | |
| Grado (Italia) | 30 094 | «Grado» è una disambiguazione: usare «Grado (Italia)» |
| Aquileia | 29 384 | |
| Tarvisio | 22 727 | |
| Tolmezzo | 22 207 | |
| Gemona del Friuli | 20 989 | |
| Muggia | 20 370 | |
| Sappada | 19 757 | |
| Lignano Sabbiadoro | 18 984 | |
| Gradisca d'Isonzo | 18 680 | |
| Venzone | 17 805 | |
| Marano Lagunare | 13 057 | |
| Palmanova | 11 938 | |
| Spilimbergo | 9 965 | |
| Sacile | 9 568 | |
| San Daniele del Friuli | 9 318 | |
| Duino | 9 180 | «Duino-Aurisina» non esiste: usare «Duino» |
| Pordenone | 8 742 | |
| Cividale del Friuli | 8 223 | La più corta, ma sufficiente |

Riserve verificate: Monfalcone (25 485), Maniago (28 895), Cervignano del Friuli (17 440),
Villa Santina (13 281), Carnia (11 547, è una regione, non una località).
Non esistono: Codroipo, Cormons, Duino Aurisina.

## Problemi aperti
- **Push su GitHub rifiutato (403):** git su questo PC è autenticato come `GiacomoCapone`, che non ha
  permessi di scrittura sul repo di `googlecolab6-glitch`. Soluzioni: aggiungere `GiacomoCapone` come
  collaboratore del repo, oppure fare il push con le credenziali del proprietario.
  Finché non è risolto, i commit restano solo in locale.

## Prossimo passo
1. Mostrare `docs/contratti.md` ai colleghi: al ruolo 2 i punti «Da concordare» del contratto 1, al ruolo 3 il contratto 2.
2. Design doc del ruolo 1, poi piano.

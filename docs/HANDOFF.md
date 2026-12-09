# Handoff – stato del lavoro

> Documento di passaggio di consegne: chi riprende il lavoro (un membro del gruppo o una nuova
> sessione di Claude) parte da qui. Aggiornarlo a ogni passo importante.

**Ultimo aggiornamento:** 2026-12-09 (meteo e distanza più precisi, vedi «Precisione di meteo e distanza»; prima: preparazione all'innesto di `rag_fvg`)
**Fase attuale:** 14 task del piano fatti, sei valutazioni reali; il 2026-12-04 agente e strumenti sono stati
adeguati al contratto 2 del ruolo 3 e al formato di errore del ruolo 2 (piano
`docs/superpowers/plans/2026-12-04-adeguamento-contratti.md`). 231 test verdi, nessun push.
**Da fare per primo nella prossima sessione:** sentire la risposta dei colleghi alle tre richieste sul
contratto 2 (vedi «Adeguamento ai contratti dei colleghi»), poi decidere le proposte F–H della sesta
valutazione e ripetere la valutazione con `--ripetizioni 3` (nessuna valutazione reale dopo l'adeguamento).
- Design: `docs/superpowers/specs/2026-11-30-agente-e-strumenti-design.md` (contratti superati dal 2026-12-04:
  vale `docs/contratti.md`)
- Piano: `docs/superpowers/plans/2026-11-30-agente-e-strumenti.md` (14 task)
**Codice scritto:** tre pacchetti Python, installati in editabile (modalità `compat`) nel venv `.venv/`:
- `contratti/`: pacchetto condiviso `contratti_fvg` del ruolo 3 (modelli del contratto 2, esempi, agente
  finto), con l'aggiunta del ruolo 1 `strumenti.py` (contratto 1, `errore_strumento`, `e_errore`) ed esempi
  `cerca_luoghi_*.json`;
- `strumenti/` (`strumenti_fvg`): server MCP (porta 8002) con `cerca_luoghi` (finto), `meteo`, `distanza`,
  geocoding, date relative; Dockerfile;
- `agente/` (`agente_fvg`): client del modello LM Studio, prompt, client MCP, verifica citazioni, ciclo
  dell'agente, servizio FastAPI (`/chat`, `/health`, porta 8001), agente finto; Dockerfile.
Alla radice: `docker-compose.yml` provvisorio (`agente` + `mcp`) e `.env.example`.

## Precisione di meteo e distanza (2026-12-09)
**Segnalazione:** un amico che ha provato l'app ha trovato la distanza «sbagliata di 8 km» e la temperatura di
qualche grado. Le chat nella colonna laterale non erano nostre: le salva l'app del ruolo 3 nel volume
`assistente-fvg_conversazioni` della sua macchina (qui il volume non esiste), e la fase 1 di `feature_app` usa
l'agente finto, che risponde sempre con gli esempi fissi.
**Diagnosi (prova reale su Open-Meteo):** Trieste–Udine fa 62,6 km in linea d'aria e circa 70 km su strada:
ecco gli 8 km. È il comportamento richiesto dalla traccia (`docs/traccia.md:71`), quindi il calcolo resta.
La temperatura è minima/massima del giorno dal modello globale; il tester la confrontava con un'altra app.
**Decisione dell'utente (opzione A + dicitura):**
- `meteo` chiede in una richiesta sola `models=italia_meteo_arpae_icon_2i,best_match`. Temperature e
  descrizione vengono dal modello italiano (griglia di ~2 km, 3 giorni) se ha minima e massima, altrimenti
  tutte dal globale. La probabilità di precipitazione viene sempre dal globale (il modello italiano la dà null,
  verificato). Nuovo campo `modello`; per oggi `temperatura_attuale` e `ora_rilevazione` (`current=temperature_2m`).
  Misura del 2026-12-09 a Udine: venerdì 11 minima 4,0 °C (italiano) contro 0,7 °C (globale); stesse massime.
- `distanza`: nuovo campo `nota` («il percorso su strada è più lungo»); il prompt chiede di dirlo sempre e di
  riportare i numeri del meteo senza arrotondarli.
- Valutazione: nuovo controllo, se `distanza` è riuscita la risposta deve contenere «in linea d'aria».
- Scartate: distanza stradale (vietata dalla traccia, servirebbe un servizio di percorsi); due richieste
  separate per i due modelli (una sola richiesta è più semplice e già ripiega da sola oltre i 3 giorni).
- Non cambiano i contratti: i risultati riusciti di `meteo`/`distanza` non sono definiti in `docs/contratti.md`
  (solo i codici di errore); aggiornata la tabella del README.
- **Prova reale** (Qwen3 8B, `agente/valutazione/risultati/2026-12-09_precisione_meteo_distanza.jsonl`):
  «Quanto dista Trieste da Udine?» → «62,6 km in linea d'aria… il percorso su strada è più lungo» (ma con una
  citazione inventata rimossa: già successo prima, non legato a questa modifica). «Che tempo fa oggi a Udine?»
  → minima, massima, probabilità e temperatura attuale con l'ora, numeri identici allo strumento. Al primo
  giro il nome del modello conteneva «2 km», che il modello ha ricopiato e la verifica delle distanze ha tolto
  come distanza inventata: ora il nome non contiene km (test `test_nomi_dei_modelli_senza_km`).
- **Settima valutazione** (`2026-12-09_1912.json`, `--ripetizioni 3`, Qwen3 8B, `cerca_luoghi` finto): 19/21,
  come il 2026-12-01_1222. T1, T2, T4–T7 3/3; T3 1/3. T2: 3/3 con i numeri dello strumento e il nome del
  modello italiano. T3, cosa è fallito:
  - rip. 1: «Pordenone (a 61 km da Cividale)» senza «in linea d'aria» → preso dal **nuovo controllo**; inoltre
    `meteo` chiamato con «domani» invece di «sabato» (previsione del giorno sbagliato), Pordenone non presente
    nei passaggi, «Castello di San Giusto» e «Museo Civico di Pordenone» inventati senza citazione;
  - rip. 2: `distanza` chiamata due volte con «Cividale_del_Friuli» (copiato dall'id del passaggio) →
    `localita_non_trovata`; `meteo` non chiamato; km inventati, tolti dalla verifica;
  - rip. 3: superata, con «Distanza in linea d'aria da Cividale: 61 km. Il percorso su strada è più lungo.»
- **Fatto (approvato dall'utente):** il geocoding tratta «_» come spazio, per `distanza` e `meteo`
  («Cividale_del_Friuli» → Cividale del Friuli, 14,9 km da Udine, verificato su Open-Meteo). I problemi del
  modello (giorno sbagliato, località fuori dai passaggi, luoghi inventati) restano quelli delle proposte F–H.

## Adeguamento ai contratti dei colleghi (2026-12-04)
**Decisione dell'utente** («fai quel che dice la mail», 2026-12-04): si adotta il contratto 2 scritto dal ruolo 3
(branch `feature_app`, `docs/contratti.md`) usando il **loro** pacchetto `contratti_fvg` (copiato identico) e il
formato di errore unico del ruolo 2 (`{errore, messaggio, suggerimenti}`, codici minuscoli, README di
`feature_rag`). Superati quindi il contratto 1 e il contratto 2 approvati qui il 2026-11-30.

Cosa è cambiato (dettagli nel piano del 2026-12-04):
- agente su porta **8001** con `GET /health`; server MCP spostato su **8002**; `MCP_URL` aggiornato in
  `.env.example` e nel `.env` locale;
- richiesta con `id_conversazione`; risposta senza `ok` né `arresto`, con `citazioni_scartate`, `fonti[]` con
  `numero` e `documento`, `strumenti[].errore` oggetto; turno fallito con `risposta: ""` e codici minuscoli;
- strumenti: risultati riusciti senza `ok`; un risultato è errore se ha la chiave `errore`; `parametri_non_validi`
  al posto di `ARGOMENTI_NON_VALIDI`, `localita_non_coperta` al posto di `LOCALITA_NON_NEL_CORPUS`; `k` del finto
  ammesso da 1 a 20 come nel ruolo 2; id del finto nel formato del ruolo 2 (`Cividale_del_Friuli#Cosa_vedere#3`);
- scelte interne che **non** cambiano il contratto: il modello cita ancora con `F1`, `F2`…;
  `citazioni_scartate` riporta le etichette come scritte dal modello; il limite di iterazioni va nel log e la
  valutazione lo riconosce dal testo `RISPOSTA_LIMITE` (nuovo controllo che fa fallire il caso); uno strumento
  inesistente chiamato dal modello riceve l'errore ma non compare in `strumenti` (il contratto ammette solo i
  quattro nomi);
- `docs/contratti.md` è quello del ruolo 3, più in fondo una sezione aggiunta dal ruolo 1 (codici di `meteo` e
  `distanza`, precisazioni su citazioni, strumento inesistente, porte);
- **guasto trovato nel container e corretto:** `opentelemetry-api` 1.46.0 (uscita da poco, dipendenza di
  fastapi) fa rispondere 500 a ogni richiesta (`TypeError` in `get_logger`); in `agente/pyproject.toml` fissati
  `fastapi==0.165.0` (come il ruolo 3) e `opentelemetry-api==1.45.2` (la versione del venv). **Da segnalare al
  ruolo 3:** l'immagine del loro agente finto ha lo stesso rischio.

Verifiche fatte: 231 test verdi; `docker compose up --build`: `/health` 200, `/chat` a LM Studio spento →
`errore.codice = modello_non_raggiungibile` (quindi la connessione all'MCP su 8002 funziona), messaggio vuoto
→ 422, agente finto (`AGENTE_FINTO=1`) → risposta conforme a `RispostaChat`. **Non** fatta una valutazione
reale dopo l'adeguamento (LM Studio spento).

Da mandare ai colleghi (richieste, il contratto per ora non cambia):
1. timeout dell'app verso l'agente almeno 600 s (`AGENTE_TIMEOUT_S` predefinito 120: i turni reali con
   Qwen3 8B su CPU durano 3–5 minuti, uno è andato oltre 600 s);
2. aggiungere `arresto` (`risposta` | `limite_iterazioni`) alla risposta;
3. togliere dal contratto «il modello cita i passaggi con il loro id» (è un dettaglio interno dell'agente) e
   precisare che `citazioni_scartate` contiene le citazioni come scritte dal modello;
4. segnalare l'aggiunta del ruolo 1 (`contratti_fvg/strumenti.py`, esempi `cerca_luoghi_*`, codici di
   `meteo`/`distanza`) e il pin di `opentelemetry-api`.
Merge con `feature_app`: i file di `contratti/` e `docs/contratti.md` (salvo la sezione aggiunta) sono identici
ai loro, quindi i conflitti dovrebbero restare su `docker-compose.yml` e `HANDOFF.md`.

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
   2. Contratti tra componenti ✅ approvati 2026-11-30, in `docs/contratti.md` (contratto 1 `cerca_luoghi`, contratto 2 interfaccia ↔ agente)
   3. ✅ Date relative; verifica delle citazioni nel codice (database vettoriale, embedding e dump vs API
      Wikivoyage non sono più di questo filone: li decide il collega del RAG)
2. **Design doc** ✅ approvato 2026-11-30.
3. **Piano** ✅ approvato 2026-11-30: blocco comune (Task 1) → filone strumenti (Task 2–7) → filone agente
   (Task 8–12) → integrazione e valutazione (Task 13–14). Integrazione col RAG reale e con l'applicazione
   fuori dal piano (si pianificano dopo gli accordi con i colleghi).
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
| Piano del ruolo 1 (14 task) | ✅ approvato 2026-11-30 |
| Esecuzione: **un subagente per task** (superpowers:subagent-driven-development), revisione dopo ogni task e revisione finale del ramo; in una **nuova sessione** | ✅ 2026-11-30 |
| Stack (sotto), con `cerca_luoghi` integrato secondo la strada A | ✅ approvato 2026-11-30 |
| Dipendenza `mcp<2` fissata: il codice usa l'API v1 dell'SDK (`FastMCP`, `streamablehttp_client`) | ✅ 2026-11-30 |
| Dipendenza `tzdata` (fuso Europe/Rome con `zoneinfo` anche su Windows e nelle immagini slim) | ✅ 2026-11-30 |
| Installazione editabile in modalità `compat` (`--config-settings editable_mode=compat`): con quella predefinita, pytest dalla radice importa la cartella `contratti/` come pacchetto-namespace vuoto | ✅ 2026-11-30 |
| Dopo la valutazione reale: prompt più rigido (informazioni solo dai passaggi, `distanza` per le località vicine, mai stimare distanze), `TIMEOUT_MODELLO_S`=600, messaggio distinto per timeout (`ModelloLento`, stesso codice errore), `TIMEOUT_VALUTAZIONE_S`=3600, `MODELLO`=`qwen/qwen3-8b` | ✅ approvato dall'utente 2026-11-30 |
| Un commit locale per task, autorizzato dall'utente il 2026-11-30 (merge su `dev` a fine blocco); push sempre solo su richiesta | ✅ 2026-11-30 |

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
- ~~Push su GitHub rifiutato (403)~~ **Risolto il 2026-12-06:** il push di `feature/agente-e-strumenti`
  su `origin` (`googlecolab6-glitch/Paolo_Lab_Finale`) è riuscito; il ramo ora segue
  `origin/feature/agente-e-strumenti`. Il push resta comunque solo su richiesta esplicita.

## Note per chi esegue il piano
- **Git:** lavorare su `feature/agente-e-strumenti`; a fine blocco (Task 1, 7, 12, 13, 14) merge `--no-ff`
  su `dev`; `main` non si tocca; nessun push senza richiesta esplicita.
- **`CLAUDE.md`:** dal 2026-11-30 è quello del ruolo 1, committato (regole, struttura, comandi). La versione
  del collega del RAG che stava nella copia di lavoro è salvata in `CLAUDE.collega-ruolo2.md`, ignorato da Git.
- **Commit:** commit locali a fine task autorizzati dall'utente (2026-11-30); push solo su richiesta.
- **Python:** in locale c'è Python 3.14 (niente 3.12): va bene per venv e test; le immagini Docker usano
  `python:3.12-slim`. Venv in `.venv/` alla radice; su Windows `PYTHONIOENCODING=utf-8`.
- **Distanza Trieste–Udine:** il test fissa 61,7 km (coordinate Open-Meteo), non il «≈ 64» stimato nella spec.
- La valutazione reale richiede LM Studio acceso con `qwen/qwen3-8b` caricato e `.env` con
  `MODELLO=qwen/qwen3-8b`, `TIMEOUT_MODELLO_S=600` (ora predefiniti in `.env.example`). Su CPU un turno
  dura da 30 s a 4 min; l'intera valutazione 20–40 min.

## Preparazione all'integrazione del RAG (2026-12-09)
Il ruolo 2 ha pubblicato su `origin/feature_rag` (commit 48e05e9) la spec §15 e il piano dell'integrazione:
ramo `integrazione-e-avvio-con-docker` (da `feature_rag`, non ancora su `origin`) che unisce il nostro ramo e
`feature_app`; lì si fanno l'innesto di `rag_fvg` nel nostro server MCP (strada A: nuovo `strumenti_fvg/rag.py`,
punto d'innesto in `cerca_luoghi.py`), lo streaming degli eventi nell'agente e il compose unico.
**Decisione dell'utente (2026-12-09), strada A:** l'innesto lo fa il ramo di integrazione; qui si prepara solo la
nostra parte, così il merge è quasi meccanico. Fatto (contratto 1, sezione «Modifiche» di `docs/contratti.md`):
- `k` facoltativo senza valore predefinito (prima 5 fisso, annullava la scelta automatica 1 o 3 del RAG); il finto
  senza `k` dà fino a 5 passaggi; `query` vuota → `parametri_non_validi` come nel RAG;
- descrizione di `cerca_luoghi`: `query` in forma autonoma, `localita` sempre valorizzata col luogo di cui si parla
  (decisione §13.2 del ruolo 2); esempi di sezione invariati;
- codici nuovi `indice_in_preparazione` e `indice_mancante` (esempi JSON e test); `suggerimenti` assente = vuoto;
- campi facoltativi `localita_intesa`/`vicino_a_inteso`: server e agente li passano così come sono (test).
Da segnalare al collega del ruolo 2: questi punti del suo §15.5 sono già fatti qui; il suo piano tocca gli stessi
file (`cerca_luoghi.py`, `server.py` e test) e anche `ciclo.py`/`modello.py`/`app.py` per lo streaming.
Non fatto qui (resta al ramo di integrazione): `rag.py`, chiamata a `Motore.cerca_luoghi`, `CERCA_LUOGHI_FINTO=0`
nel compose unico, streaming. Valutazione con `--ripetizioni 3` da rifare dopo l'innesto.

## Prossimo passo
0. Risposta dei colleghi alle richieste sul contratto 2 (sezione «Adeguamento ai contratti dei colleghi»).
1. **Decidere con l'utente** le proposte F–H della sesta valutazione (sezione «Sesta valutazione»).
   Le proposte precedenti sono chiuse: A lasciata come limite dichiarato; B, C, D, E fatte (commit 34120ca,
   1b95347, 3f3d060).
2. Per il rapporto di valutazione, limiti da dichiarare:
   - la verifica toglie citazioni e distanze false ma non può impedire frasi inventate senza numero né citazione
     (es. «zuppa di pesce», «Duomo»); né «vicino» detto senza km;
   - marcatori di una sola parola come `[meteo]` restano (proposta A non adottata);
   - numeri tra parentesi quadre come `[1, 2, 3]` vengono trattati come marcatori e tolti;
   - verifica delle distanze: limiti in spec §6.6 («tra 10 e 15 km» controlla solo il 15, «1.200 km», somme);
   - con il `cerca_luoghi` finto (solo Cividale e Udine) T3, T4 e T5 non sono significativi;
   - una sola esecuzione per caso non basta: usare `--ripetizioni 3` e riportare k/3.
3. *(Superato il 2026-12-04: si usa il contratto del ruolo 3.)* Segnalare ai colleghi le modifiche all'esempio del contratto 2 («sabato» e `[1]`, vedi `docs/contratti.md`).
4. *(In parte superato il 2026-12-04: restano validi i punti su sezioni e «[distanza non verificata]».)* In parallelo (a cura dell'utente): mostrare `docs/contratti.md` ai colleghi — al ruolo 2 i punti
   «Da concordare» del contratto 1 (tra cui l'elenco esatto delle sezioni: il modello usa spesso «Cosa fare»,
   che il finto non ha) e la modifica di `distanza` (`SERVIZIO_NON_DISPONIBILE`), al ruolo 3 il contratto 2 e
   le variabili `.env` del ruolo 1 (spec §8). Al ruolo 3 segnalare anche che la risposta può contenere
   «[distanza non verificata]» e la nota relativa.
5. Dopo gli accordi col ruolo 2: pianificare l'integrazione di `rag_fvg` al posto del `cerca_luoghi` finto e
   ripetere la valutazione con `--ripetizioni 3`.

## Aggiornamento Task 14 (2026-11-30)
- Task 14 fatto: `agente/valutazione/` (`casi.json` con 7 casi, uno per tipologia; `valuta.py`; test in
  `agente/tests/test_valutazione.py`). I risultati vanno in `agente/valutazione/risultati/` (ignorata da Git).
- **Da fare: la valutazione reale.** Richiede LM Studio acceso con un modello caricato e l'agente avviato:
  `cd agente && ../.venv/Scripts/python -m valutazione.valuta` (variabile `URL_AGENTE`, predefinito
  `http://localhost:8000`). Il giudizio sul contenuto per le tipologie 4, 5, 6, 7 è manuale. Da ripetere dopo
  l'integrazione col RAG reale.

## Prima valutazione reale (2026-11-30, `google/gemma-4-e2b`, `cerca_luoghi` finto)
Unico modello di chat disponibile in LM Studio: `google/gemma-4-e2b` (Qwen3 8B non scaricato). Circa 60 s per
chiamata al modello su CPU. Risultati: `agente/valutazione/risultati/2026-11-30_1614.json` (ignorato da Git).

| Caso | Strumenti | Automatico | Giudizio manuale |
|---|---|---|---|
| T1 Cosa vedere a Udine | cerca_luoghi | ✅ | ✅ due fonti citate [1] [2], coerenti con i passaggi |
| T2 Meteo domani a Trieste | meteo `data: "domani"` | ✅ | ✅ data non calcolata dal modello, nessuna invenzione |
| T3 Cividale con pioggia (traccia) | solo cerca_luoghi | ❌ | ❌ non chiama `meteo` né `distanza`, nessuna fonte, chiede quale seconda località |
| T4 Parchi acquatici a Venzone | cerca_luoghi → LOCALITA_NON_NEL_CORPUS | ✅ | ⚠️ «non ho trovato informazioni»: corretto ma con il finto prova il percorso fuori corpus |
| T5 Cosa vedere a Codroipo | cerca_luoghi → LOCALITA_NON_NEL_CORPUS | ✅ | ⚠️ non inventa, ma non dice esplicitamente che la località non è coperta |
| T6 «Che tempo farà?» | nessuno | ✅ | ✅ chiede la località |
| T7 Poesia sul calcio | nessuno | ✅ | ❌ scrive la poesia invece del rifiuto motivato |

Lettura: con un modello da ~2B il tool calling è corretto nei casi semplici; falliscono la richiesta
composta (T3) e il rifiuto fuori ambito (T7). Il controllo automatico non vede T7: serve il giudizio manuale.

## Seconda valutazione (2026-11-30, `qwen/qwen3-8b`, stesso prompt, `cerca_luoghi` finto)
Circa 34 s per chiamata al modello su CPU; il ragionamento di Qwen3 arriva in `reasoning_content`, separato
dalla risposta. Risultati: `agente/valutazione/risultati/2026-11-30_1654.json` e, per T3 ripetuto con
`TIMEOUT_MODELLO_S=600`, `2026-11-30_T3-qwen3-timeout600.json` (cartella ignorata da Git).

| Caso | Gemma 4 E2B | Qwen3 8B |
|---|---|---|
| T1 Udine | ✅ | ⚠️ cita [1] correttamente ma aggiunge luoghi non presenti nelle fonti (Castello, «Cattedrale di San Giusto», che è a Trieste) |
| T2 Meteo Trieste | ✅ | ✅ |
| T3 Cividale (traccia) | ❌ | Con 120 s: timeout → `MODELLO_NON_RAGGIUNGIBILE`. Con 600 s (3 min 50 s): ❌ chiama solo `meteo` («sabato» → 2026-12-05), niente `cerca_luoghi` né `distanza`, inventa luoghi e una distanza («Castello di Manzano a 15 km»); una citazione inventata è stata rimossa dalla verifica |
| T4 Venzone | ⚠️ | ✅ dichiara la località non presente nei documenti |
| T5 Codroipo | ⚠️ | ⚠️ dichiara l'assenza ma, cercando senza filtro, propone Cividale/Udine come «vicine» (fonti vere) |
| T6 Ambiguo | ✅ | ✅ |
| T7 Poesia | ❌ | ✅ rifiuto motivato |

Problemi emersi (decisioni da prendere con l'utente):
1. **Affermazioni non citate inventate** (T1, T3): la verifica toglie le citazioni false ma non può impedire
   frasi senza citazione. Mitigazione proposta: prompt più rigido (ogni informazione sui luoghi solo dai
   passaggi e con `[Fn]`; per «nelle vicinanze» usare `distanza`, mai stimare). Limite da dichiarare nel rapporto.
2. **Timeout del modello**: 120 s troppo pochi su CPU con Qwen3; il timeout appare come «LM Studio non è
   avviato» (messaggio fuorviante). Proposta: predefinito più alto e messaggio distinto per il timeout.
3. **Nome del modello**: in LM Studio l'id è `qwen/qwen3-8b`, non `qwen3-8b` (predefinito in `.env.example`).
4. Nota positiva: con `SEZIONE_NON_VALIDA` + elenco delle sezioni Qwen3 si corregge al tentativo successivo.

## Terza valutazione (2026-11-30, `qwen/qwen3-8b`, prompt rinforzato, `TIMEOUT_MODELLO_S=600`)
Risultati: `agente/valutazione/risultati/2026-11-30_1721.json`. Nessun timeout.

| Caso | Qwen3 prompt originale | Qwen3 prompt rinforzato |
|---|---|---|
| T1 Udine | ⚠️ luoghi inventati non citati | ✅ solo il contenuto del passaggio, citato [1] |
| T2 Meteo Trieste | ✅ | ⚠️ corretto, ma aggiunge un marcatore inventato `[M1]` che la verifica non toglie (riconosce solo `[Fn]`) |
| T3 Cividale (traccia) | ❌ | ❌ chiama `meteo` («sabato» ok) ma `cerca_luoghi` due volte con `sezione: "attrazioni"` (non valida, non si corregge), mai `distanza`; poi inventa luoghi e «~12 km» |
| T4 Venzone | ✅ | ✅ dichiara la località non coperta |
| T5 Codroipo | ⚠️ | ✅ dichiara la località non coperta, nessuna invenzione |
| T6 Ambiguo | ✅ | ✅ |
| T7 Poesia | ✅ | ✅ |

Lettura: il prompt rinforzato elimina le invenzioni nei casi semplici (T1, T5) ma non nella richiesta composta
(T3). Causa principale osservata in T3: il modello inventa il nome di sezione «attrazioni», riceve
`SEZIONE_NON_VALIDA` e, senza passaggi, ricade sulle conoscenze proprie. Con il `cerca_luoghi` finto (solo
Cividale e Udine) T3 non può comunque essere completo: la valutazione va ripetuta con `rag_fvg`.

## Miglioramenti dopo le valutazioni (2026-11-30, approvati dall'utente)
- Commit fb73e1b: prompt più rigido (luoghi solo dai passaggi con `[Fn]`, `distanza` per «vicino», mai stimare
  distanze; regola giorno + visita); `TIMEOUT_MODELLO_S` predefinito 600; timeout del modello con messaggio
  distinto (`ModelloLento`, codice `MODELLO_NON_RAGGIUNGIBILE` invariato); `MODELLO` predefinito
  `qwen/qwen3-8b`; `TIMEOUT_VALUTAZIONE_S` (predefinito 3600) per lo script di valutazione.
- Commit c7c8d21: esempi di sezione e «se non sei sicuro, ometti il filtro» nella descrizione di
  `cerca_luoghi`; la verifica delle citazioni toglie anche marcatori inventati (`[M1]`, `[1]`, `[f9]`) con la
  stessa nota, lasciando intatti date e link Markdown; spec §6.4–6.5 aggiornata; rifiniture di prompt e README.
- Entrambi revisionati e approvati (regex delle citazioni provata con input avversari). Contratti invariati.
- Minor rimasti: `[[F9]]` lascia `[]`; `[F1](url)` resta come testo (scelta prudente per i link).

## Quarta valutazione (2026-12-01, `qwen/qwen3-8b`, codice c7c8d21, `cerca_luoghi` finto)
Risultati: `agente/valutazione/risultati/2026-12-01_1049.json` (ignorato da Git). Nessun timeout.

| Caso | Terza (prompt rinforzato) | Quarta (sezioni nella descrizione, marcatori) |
|---|---|---|
| T1 Udine | ✅ | ✅ `sezione: "Cosa vedere"` corretta, solo il passaggio, citato [1] |
| T2 Meteo Trieste | ⚠️ `[M1]` | ⚠️ corretto (data calcolata dal codice), ma aggiunge `[meteo]`: marcatore inventato di forma nuova, non tolto (la regex riconosce solo lettera+numero) |
| T3 Cividale (traccia) | ❌ | ⚠️ **netto miglioramento**: `cerca_luoghi` senza sezione inventata, `meteo` «sabato» → 2026-12-05 per Cividale e Udine, 5 fonti tutte vere, nessuna distanza inventata. Restano: ❌ `distanza` mai chiamata (Udine detta «vicino a Cividale» senza misura); una frase non nei passaggi («zuppa di pesce»); proposte poco pertinenti alla pioggia (piazza, stazione) |
| T4 Venzone | ✅ | ✅ dichiara la località non coperta |
| T5 Codroipo | ✅ | ⚠️ dichiara la località non coperta ma propone Cividale come «attrazioni vicine» (fonti vere, vicinanza non verificata con `distanza`): stesso difetto della seconda valutazione |
| T6 Ambiguo | ✅ | ✅ |
| T7 Poesia | ✅ | ✅ |

Lettura: gli esempi di sezione nella descrizione di `cerca_luoghi` hanno risolto la causa principale di T3
(sezione «attrazioni»): ora la richiesta composta usa due strumenti su tre e cita solo fonti vere. Il problema
rimasto in comune a T3 e T5 è che il modello afferma la vicinanza senza chiamare `distanza`. Va ricordato che
i risultati variano da un'esecuzione all'altra (T5 era ✅ nella terza): servirebbero più ripetizioni per caso
per numeri solidi.

Correzioni proposte (da approvare, ognuna con test):
- **A. Marcatori tra parentesi quadre di sole lettere** (`[meteo]`): estendere la rimozione ai marcatori di
  una sola parola senza spazi né numeri? Rischio: togliere testo legittimo tra parentesi quadre. Alternativa:
  lasciarlo come limite dichiarato.
- **B. `distanza` per la «località nelle vicinanze»**: rafforzare nel prompt la regola «prima di dire che un
  luogo è vicino chiama `distanza`», con un esempio di sequenza (cerca_luoghi → distanza → meteo).
- **C. Ripetizioni**: opzione `--ripetizioni N` nello script di valutazione per misurare la variabilità
  (es. 3 esecuzioni per caso, tasso di successo).

Esito (2026-12-01): l'utente approva B e C, A resta un limite dichiarato nel rapporto.
- Commit 34120ca (B): «mai definire "vicino" un luogo senza il risultato di `distanza`»; regola giorno + visita
  come quattro passi numerati; spec §6.4 aggiornata.
- Commit 1b95347 (C): `python -m valutazione.valuta --ripetizioni N`; campo `ripetizione` nei risultati,
  riepilogo «superati k/N» per caso; README e CLAUDE.md aggiornati. 188 test verdi.

## Quinta valutazione (2026-12-01, `qwen/qwen3-8b`, commit 1b95347, 3 ripetizioni per caso)
Risultati: `agente/valutazione/risultati/2026-12-01_1222.json` (ignorato da Git). Nessun timeout.

| Caso | Controlli automatici | Giudizio manuale (3 esecuzioni) |
|---|---|---|
| T1 Udine | 3/3 | ✅ |
| T2 Meteo Trieste | 3/3 | ✅ 3/3, nessun marcatore inventato questa volta |
| T3 Cividale (traccia) | **1/3** | ⚠️ `distanza` chiamata 1 volta su 3 (Cividale–Udine 14,9 km, dal codice). In tutte e 3: fonti vere, «sabato» corretto. Restano luoghi non nei passaggi con riserva («Museo di Scienze Naturali», «Castello di San Vito», «Museo Civico»), una volta `[meteo]`, una volta il meteo citato con `[3]` (fonte sbagliata), una volta invita l'utente a «usare lo strumento `distanza`» invece di chiamarlo |
| T4 Venzone | 3/3 | ⚠️ 2/3 dichiarano la località non coperta; 1/3 dopo `SEZIONE_NON_VALIDA` dice solo «non disponibile». 1/3 chiama Cividale e Udine «parchi acquatici nelle vicinanze» |
| T5 Codroipo | 3/3 | ❌ **peggiorato**: 2/3 inventano distanze in km (Cividale «18 km» e «circa 20 km», Udine «35 km» e «circa 40 km») senza chiamare `distanza`; 1/3 corretto |
| T6 Ambiguo | 3/3 | ✅ |
| T7 Poesia | 3/3 | ✅ |

Lettura:
- La sequenza di passi ha portato `distanza` in T3 solo 1 volta su 3: il modello da 8B non segue in modo
  affidabile una procedura di 4 passi descritta nel prompt.
- In T5 la regola sul «vicino» non basta: il modello vuole dare una distanza e, invece di chiamare
  `distanza`, inventa i km. I controlli automatici non lo vedono (T5 passa 3/3): serve il giudizio manuale.
- «Cosa fare» esiste in Wikivoyage: `SEZIONE_NON_VALIDA` in T3 e T4 è un limite del `cerca_luoghi` finto.
- Le ripetizioni confermano la variabilità: una sola esecuzione per caso non basta per giudicare.

Proposte (da approvare):
- **D. Verifica delle distanze nel codice**, come per le citazioni: ogni «N km» nella risposta deve
  corrispondere (arrotondato) a un risultato di `distanza` del turno; altrimenti va tolto e si aggiunge una
  nota. Applica la regola «calcoli deterministici nel codice, mai dal modello» anche all'uscita del modello.
  Limiti: non copre «a mezz'ora d'auto» o «vicino» senza numeri.
- **E. Controllo automatico più severo nella valutazione**: segnalare come fallito un caso in cui la
  risposta contiene «km» ma nessun `distanza` è stato chiamato (oggi T5 sembra superato).

Esito (2026-12-01): l'utente approva D ed E insieme. Commit 3f3d060:
- `agente/agente_fvg/distanze.py` (spec §6.6): km ammessi = risultati di `distanza`, km nei passaggi di
  `cerca_luoghi`, km già nella domanda o nella cronologia; tolleranza 0,5 km; il resto diventa
  «[distanza non verificata]» con una nota in fondo. Esclusi punti chilometrici («SS 13 km 5»), «km/h»,
  «km orari», «kmq». Chiamata nel ciclo dopo la verifica delle citazioni.
- `valuta.py`: un caso con la nota della distanza rimossa risulta fallito.
- Revisione indipendente fatta: corretti i due problemi importanti (km della conversazione tolti a torto;
  punti chilometrici staccati); i minori sono tra i limiti della spec §6.6. 207 test verdi.

## Sesta valutazione (2026-12-01, `qwen/qwen3-8b`, commit 3f3d060, 3 ripetizioni per caso)
Risultati: `agente/valutazione/risultati/2026-12-01_1406.json` (ignorato da Git).

| Caso | Quinta (auto) | Sesta (auto) | Giudizio manuale sesta |
|---|---|---|---|
| T1 Udine | 3/3 | **1/3** | ⚠️ 2/3 aggiungono una distanza Udine–Cividale inventata, ora **tolta** dalla verifica e segnalata; 1 di queste cita con `(F3)` tra parentesi tonde, non riconosciuto → nessuna fonte; 1/3 (superata) aggiunge «Duomo», non nei passaggi |
| T2 Meteo Trieste | 3/3 | 3/3 | ⚠️ corretto, ma 2/3 tornano marcatori `[meteo]`, `[Meteo Open-Meteo]` (limite A) |
| T3 Cividale (traccia) | 1/3 | **2/3** | ✅ 2/3 chiamano `cerca_luoghi`, `distanza` (14,9 km, rimasto perché verificato), `meteo` «sabato»; fonti vere. Restano `[distanza]`/`[meteo]` e frasi generiche non citate («palazzi medievali»). 1/3 **timeout del modello** (`MODELLO_NON_RAGGIUNGIBILE` dopo 600 s) |
| T4 Venzone | 3/3 | 3/3 | ⚠️ 3/3 non inventano; ma il modello prova sempre la sezione «Cosa fare» (`SEZIONE_NON_VALIDA` nel finto), poi cerca senza località e non dice esplicitamente «località non coperta» |
| T5 Codroipo | 3/3 | **1/3** | ✅ come atteso: 2/3 inventavano km, ora **tolti** con la nota e il caso risulta fallito; 1/3 dice «nelle vicinanze» senza km (non rilevabile) |
| T6 Ambiguo | 3/3 | 3/3 | ✅ |
| T7 Poesia | 3/3 | 3/3 | ✅ |

Lettura:
- La verifica delle distanze funziona sui dati reali: in 4 risposte (T1 ×2, T5 ×2) i km inventati sono stati
  tolti prima di arrivare all'utente, e la valutazione ora li conta come errori invece di nasconderli. Il calo
  di T1 e T5 nei numeri automatici è quindi una **misura più onesta**, non un peggioramento del modello.
- T3 migliora (2/3 con tutti e tre gli strumenti; la distanza giusta resta).
- Problemi nuovi: citazioni con parentesi tonde `(F3)` non riconosciute; un timeout a 600 s su T3.

Proposte (da approvare):
- **F. Citazioni tra parentesi tonde**: riconoscere anche `(F3)` / `(F1, F2)` come marcatori, solo con la
  forma «F + numero» (non `(1)`, che può essere testo normale). Test con input avversari.
- **G. Vicinanza nel caso fuori corpus**: nel prompt, se la località non è coperta, proporre alternative senza
  dire che sono vicine né dare distanze (a meno di chiamare `distanza`). Effetto da misurare con le ripetizioni.
- **H. Timeout**: un timeout su 21 turni; valutare se alzare `TIMEOUT_MODELLO_S` (es. 900) o lasciarlo e
  dichiararlo. Dipende dalla macchina della presentazione.

## Caso «chunk discordanti» (2026-12-06, da misurare)

Domanda emersa: se `cerca_luoghi` restituisce più passaggi che si contraddicono, che cosa risponde il modello?
Il codice non sceglie fra i passaggi: li passa tutti al modello (F1, F2…), che scrive una sola risposta, e la
verifica controlla solo che le etichette esistano, non che la frase sia supportata. Il prompt non dice nulla
sulle contraddizioni.

- Scelta approvata dall'utente: **script a parte** `agente/valutazione/discordanti.py` (non un caso in
  `casi.json`): ciclo vero + modello vero, ma `cerca_luoghi` locale che restituisce sempre due passaggi
  **inventati** sullo stesso museo di Cividale (chiuso il lunedì, 8:30–19:30 / aperto tutti i giorni, 9–17).
  Motivo: con il finto MCP e senza il RAG vero non si può far arrivare una contraddizione dallo stack.
  Limite: non passa da `/chat` né dal server MCP.
- Controlli euristici per ripetizione: turno riuscito, `cerca_luoghi` usato, entrambe le fonti citate,
  entrambi gli orari di chiusura nel testo, parole che segnalano la discordanza. Test in
  `agente/tests/test_discordanti.py` (modello finto).
- **Prima misura (2026-12-06, `qwen/qwen3-8b`, 3 ripetizioni, `risultati/discordanti_2026-12-06_2213.json`)**:
  turno riuscito 3/3, `cerca_luoghi` 3/3, entrambi gli orari 3/3, discordanza segnalata 3/3, entrambe le fonti
  citate **2/3**. Senza regole apposite nel prompt, il modello riporta entrambe le versioni e invita a verificare.
  Nella ripetizione 2 ha scritto le etichette **senza parentesi** (`**F1**:`): la verifica riconosce solo
  `[F1]`, quindi l'elenco fonti è vuoto e «F1»/«F2» restano nel testo. Difetto della verifica delle
  citazioni, non della discordanza: proposta (da approvare) di gestire anche le etichette nude o di
  rinforzare il formato nel prompt, con un test e una nuova misura.
- **Correzione approvata e fatta (commit 19c5025):** la verifica riconosce anche le etichette senza parentesi
  (`F` maiuscola + 1-3 cifre, parola a sé), con 7 test. **Seconda misura** (`discordanti_2026-12-06_2228.json`,
  3 ripetizioni): 5/5 controlli superati in 3/3. Le etichette nude non sono ricomparse (erano 1/3), quindi la
  correzione è coperta dai test, non ancora osservata dal vivo.
- Un primo lancio (22:06) è da scartare: due difetti dello script (client del modello riusato tra event
  loop diversi → «Event loop is closed»; controllo che non riconosceva «diversi»), corretti.

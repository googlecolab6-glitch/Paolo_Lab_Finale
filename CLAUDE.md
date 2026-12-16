# CLAUDE.md — Progetto finale: assistente di viaggio FVG

> Bozza (2026-12-16, PROGETTO CHIUSO il giorno della consegna, handoff §2; STATO ATTUALE: agente come grafo di LangGraph (`agente/agente_fvg/grafo.py`), 726 test, batteria 3/3, committato su `main`, handoff §2. 2026-12-15 MATTINA: test manuali veloci 7/10 (`valutazione/test_manuali_2026-12-15.md`, ko = allucinazioni del modello), codice lasciato così; 9580f6a pushato su gruppo `integrazione-e-avvio-con-docker` e su `main`; presentazione portata a 25 slide (allucinazioni nei limiti, slide 11 metadati e 16 alternative scartate) SOLO sul PC, non committata per scelta dell'utente; handoff §2. 2026-12-15 NOTTE: consegna il 16-12; batteria ridotta fatta 14/15 (`valutazione/risultati/batteria_ridotta_2026-12-15.*`), ko c02 corretto nell'agente e rifatto 2/2; presentazione fatta in `presentazione/` (23 slide per argomento, python-pptx, note in `testi.py`) e copiata sul Desktop; 718 + 76 + 51 test; committato e pushato su gruppo in ea0272d; handoff §2. 2026-12-14 SERA: deciso bge-m3 e 250 (parole), lunghezze misurate (`valutazione/misure_lunghezza_chunk.py`); test manuali 18/21, corretti A7 e S6 nell'agente; sito con «Sto pensando…», bozza formattata e «Mostra ragionamento»; 713 + 76 + 50 test; committato e pushato in 84a45a5; handoff §2. 2026-12-13 SERA: sito nuovo di Simone e meteo di Giacomo uniti e committati («unione di RAG, agente e sito nuovo»), pushato su gruppo (0e63cd1); filtro `al_coperto` offerto all'agente, cache del sito corretta, altri dettagli inventati tolti; 687 + 75 + 50 test, RAG identico su 318 domande; conversazioni fissate nel sito; prossimo: l'utente incolla le chat del giro `valutazione/test_manuali_2026-12-13.md`, correzioni, poi decide batteria (completa, ridotta o nessuna) e push; handoff §2. Prima, stesso giorno, IN CORSO: correzione dei punti ancora imperfetti, via dato dall'utente, in autonomia e in ordine: orari, k01/k03, g01, testo fisso generico, revisione e batteria completa finali; punti 1–4 scritti (`agente_fvg/orari.py`, `ricerche.py`, 645 test), prove vere quasi tutte giuste; la sera del 13: via il dettaglio inventato di g01, sito aggiornato del collega, immagini, test manuali dal sito; batteria completa il 14-12; stato e piano in cima a handoff §2. VINCOLO DELL'UTENTE: il RAG deve funzionare come prima, se una correzione lo peggiora non si fa: si lavora solo nell'agente. SOLO a lavoro finito e verificato recap e messaggio di commit consigliato; poi i test manuali. 2026-12-12, FINITO e NON committato, serve l'ok dell'utente; seconda parte: frasi con distanze o strade inventate, risposta fissa per i luoghi fuori guida, controllo della regione per `meteo`/`distanza`, ricerche vuote e località aggiunte; batteria completa 48/53, omonimi 12/12; handoff §2. Prima parte: «Sesto in Alto Adige» nel filtro e «a Legnano»/«a Cordova» nel testo e filtro della sezione (c01, margine 0,15) corretti nel codice (689 test veloci del RAG e 510 degli altri pacchetti verdi), immagine `mcp` ricostruita, misure prima/dopo e test lenti ok; batteria mirata: c01, Legnano, Cordova, o05 ok, KO Sesto 1/3 e o03 0/3 perché Qwen3 toglie la regione da `localita`; FATTO, approvato dall'utente: controllo in `agente/agente_fvg/ciclo.py` (`_con_la_zona`) che la rimette quando il RAG conferma che il luogo è fuori regione, «Sudtirolo» riconosciuto, immagini `mcp` e `agente` ricostruite; prove dal sistema vero: Sesto 3/3, Ronchi 3/3, gli altri ok tranne o05 (distanza inventata dal modello, tolta); posti inventati dopo «non coperta» tolti dal codice (`senza_esempi_inventati`, approvato dall'utente), immagine `agente` ricostruita 14:27; poi test manuali già pronti `valutazione/test_manuali_2026-12-11.md`, spec Task 12–13; dettagli handoff §2. Le decisioni aperte citate qui sotto sono quindi PRESE. FINE SESSIONE 2026-12-11: commit 1590b1b «controllo delle cause dei ko: principalmente derivati dal modello» pushato su gruppo/integrazione-e-avvio-con-docker; promemoria di allora, già svolto: ricordargli la decisione sul filtro della sezione (c01: rimedio con margine ~0,25 da misurare sui set) e su «Sesto in Alto Adige» nel filtro localita (richiesta dell'utente); poi a "test manuali" rimandare esattamente il giro già pronto `valutazione/test_manuali_2026-12-11.md` (richiesta dell'utente), raccogliere ok/ko, poi decisioni aperte (rimedio del filtro sezione per c01, «a Legnano»/«a Cordova» nel testo, «Sesto in Alto Adige» nel filtro localita) e spec dei Task 12–13 (§16) insieme; 2026-12-11 sera: correzioni A–F committate in faefd9c e pushate su gruppo/integrazione-e-avvio-con-docker (409 + 103 + 652 test, giro 8 7/9 casi e 19/21 turni, revisore: pronto); correzione G misurata e scartata; blocco 5: regola dei nomi di una parola nel testo ritarata con casi separati e LASCIATA SPENTA (2 parole vere su 433 diventano località, §14.11); blocco 6: soglia con filtro località misurata, resta 0,48; blocco 7: batteria completa 39/47 casi, 59/68 turni, omonimi 5/6 (2026-12-10: 42/47; ripetizioni: m03/o05 caso, c01 RAG sezione sistematico, g01 modello; README «Esiti della batteria»; rimedio della sezione proposto, non applicato); immagini ricostruite con A, B, C; piano del giorno a blocchi 1–7 in handoff §2: ripetizioni t02/c03 (t02 3/3, c03 2/3 → correzione D "seguito senza località" in prompt.py e ciclo.py, 360 test verdi, agente ricostruito), revisione indipendente A–D con correzioni fatte (378 test), giro 7 della batteria mirata a 12/15 (ko n02, o05 → B allargata e correzione E "vale la bozza se la riscrittura è peggiore"), verifiche → resoconto ~13:00 e ATTESA dell'utente per il commit; poi refusi nel testo, soglia Tolmezzo, batteria completa; spec dei Task 12–13 insieme all'utente. 2026-12-10: test manuali F1–F8 fatti, ko F2/F5 (RAG) e F4/F6 (agente) corretti sul ramo di integrazione: RAG, prompt (a) e filtro fuori tema (b) con secondo voto; batteria mirata giro 3 11/15, nessuna domanda giusta bloccata; Tarcento/Codroipo approvati; obiettivo: batteria mirata quasi senza errori: revisione della bozza nell'agente (giro 4 12/15), prompt del filtro senza la regione, giro 5 14/15 (ko t02: Ronchi in Piemonte rifiutato senza strumento con una frase che il controllo non riconosce, Cormons con passaggi vicini presentati come di Cormons), giro 6 13/15; commit 363dab1 pushato su gruppo/integrazione-e-avvio-con-docker; RIPRENDERE DA QUI (fermato dall'utente 2026-12-10 22:50): correzioni A (nota "la guida non descrive X" aggiunta dal codice se ancora non riferita), B (rifiuto "fuori regione" con altre parole senza cerca_luoghi → revisione), C (messaggio fuori FVG: non proporre omonimi del FVG) FATTE con TDD ma NON committate (ciclo.py, ricerca.py e i loro test; 346 + 101 + 652 verdi); immagini Docker NON ricostruite (build interrotta); prossimi passi: docker compose up -d --build, t02 e c03 ×3, poi giro completo della batteria mirata, recap, proposta di commit; c03 resta severa (decisione utente), handoff §2; comandi rapidi anche in ~/.claude/CLAUDE.md per tutti i progetti; 2026-12-09 sera: Task 10 finito, ramo di integrazione pushato su gruppo 3134702; test manuali dal sito a metà: prove 1–2 fatte (Lussari con orari/recapiti inventati dal modello → limite nel README), restano prova 3 e F1–F8 di valutazione/test_manuali_2026-12-09.md; aggiornata 2026-12-06: spec §13 del Task 8 approvata, piano del Task 8 riscritto in 8.1–8.7 e confermato; sotto-task 8.1–8.7 eseguite e riviste, revisione finale ok; decisioni dell'utente 2026-12-06 sera: ColBERT spento (prove a mano più avanti), etichette quanti approvate, coda 0,1 tenuta (prove a mano poi), proposta 'cividal' approvata; giro di correzioni finale fatto e rivisto (2026-12-07, solo minori, sistemati); Task 8.8 'cividal' fatto con due giri di correzioni, regola degli omonimi esteri ristretta con l'opzione (a), Stato accanto al nome (scelta dell'utente): quattro giri di correzioni, Task 8.8 pronto (384 test veloci, ultima riga del revisore fatta, prove sul corpus ok), Task 8 committato in 98ea611 su feature_rag e pushato su gruppo e origin; opzione (b) fatta e rivista (contenitori dal riquadro e dalle disambigue del dump: IsPartOf nel dump italiano non esiste), non committata, commit "task 8 bis" proposto; test manuali solo parte D (ko corretto: Stato scartato tolto dal testo); secondo giro solo sulla (b): 4 frasi sbagliate trovate da me sul corpus e corrette (frase che continua, nome senza preposizione, nelle/nei/negli, nessun passaggio per un omonimo estero), due revisioni ok, 442 test, misure identiche, batteria fatta dall'utente il 2026-12-08: 20/20 ok; prova_a_mano.py rinominato esplorazione/sistema_rag.py (modalità interattiva ora con k automatico, prima k=5 fisso); poi test finali embedding × chunk; handoff §6a-undecies. Commit 7bc2821 "task 8 bis" (omonimi esteri), pushato su gruppo/feature_rag; Task 9 (2026-12-08): spec §14 approvata, piano 9.1–9.5 confermato, esecuzione con subagenti in corso (9.1–9.4 fatte e approvate dal revisore; 9.5 fatta ma revisione ❌: soglia (A) = 0 non regge nel testo; decisione dell'utente, spec §14.10: regola dei nomi di una parola SPENTA nel testo, che torna come prima del Task 9, filtro con protezione leggera, "gado" tolto da parole_it; ritaratura con casi separati dopo i Task 10–11 e prima dei 12–13; errori rimasti nel filtro corretti (parola usata dalla guida o abitanti → incerta; alias di 3 lettere solo incerti); revisione finale ❌, seconda verifica ❌ solo documenti, terza verifica ✅ (tolto il controllo 'luogo esterno' nel testo: toglieva refusi veri); ultimo giro di misure confermato; Task 9 committato in 94947f7 e pushato su gruppo/feature_rag; Task 10 = integrazione e avvio con Docker, spec §15 approvata; 2026-12-09: 10.1–10.5, 10.6(a) e file della 10.8 fatti e approvati sul ramo integrazione-e-avvio-con-docker (ultimo e84abad, niente push); 10.6(b) verificata in Docker e 10.7 documenti (README unico) fatte; batteria finita: 42/45 casi, 57/60 turni, omonimi esteri 6/6 (correzioni di cerca_luoghi dalla batteria in f40fbbf, 193faa6, a325f90, ae0cae5; esiti in 5c35c2c; verifiche lente delle 16:48 ok; revisione finale fatta e corretta); prompt.py di Giacomo resta com'è; restano i test manuali sul sito con l'utente; feature_rag pushato fino a 48e05e9; promemoria: ricordare all'utente il push del ramo di integrazione su gruppo dopo la verifica con Docker; handoff §2), handoff §6a-duodecies; test modelli × chunk per ULTIMI (Task 12–13, dopo un prodotto di base funzionante), handoff §2), da aggiornare quando si definiscono struttura del repo, linguaggio e comandi.

## Il progetto

Prototipo di assistente agentico per il turismo in Friuli Venezia Giulia (traccia B del documento
`PF_ARTI_Assistente_agentico_con_recupero_doc.pdf`). Componenti: LLM locale via LM Studio (API compatibile OpenAI),
strumenti esposti via MCP (`cerca_luoghi`, `meteo`, `distanza`), RAG su Wikivoyage italiano, interfaccia web con
database delle conversazioni. Tutto si avvia con `docker compose up`. Consegna: **16 dicembre 2026**.

L'utente con cui lavori ha il ruolo **Documenti e retrieval**: acquisizione, pulizia, chunking, metadati, embedding,
indicizzazione, strumento `cerca_luoghi`. Le parti degli altri membri (agente, MCP, `meteo`, `distanza`, UI,
compose) vanno toccate solo se l'utente lo chiede.

## Dove trovare cosa

- `docs/claude/` — i `CLAUDE.md` dei colleghi (Agente e strumenti, Applicazione), spostati qui nell'unione dei rami (Task 10.1):
  valgono per le loro cartelle (`agente/`, `strumenti/`, `contratti/`, `app/`).
- `agente/` (ruolo 1, Giacomo): servizio FastAPI dell'agente (`POST /chat`, `POST /chat/stream`), ciclo, citazioni, `valutazione/valuta.py`.
  `strumenti/` (ruolo 1): server MCP con `cerca_luoghi` (innesto del RAG in `strumenti_fvg/rag.py`), `meteo`, `distanza`; immagine anche dell'ingestion.
- `app/` (ruolo 3, Simone): sito FastAPI + pagina statica + SQLite. `contratti/`: pacchetto `contratti_fvg` (modelli dei contratti 1 e 2,
  esempi, agente finto); descrizione in `docs/contratti.md`.
- `docker-compose.yml` + `.env.example` (Task 10.6): compose unico; `rag/indice/` = indice pronto del prodotto (montato in `mcp`).
- `presentazione/` — **fuori da Git dal 2026-12-15 (solo sul PC, in `.gitignore`)**; presentazione finale: `crea_presentazione.py` (python-pptx, installato in `C:\Users\EliaMezzasalma\venv`, non in `.venv`) genera `presentazione_assistente_FVG.pptx` (25 slide); note in `testi.py`, numeri delle slide 20–22 in `numeri.py`, PDF con `esporta.ps1`.
- `valutazione/batteria_integrazione.py` (+ `.yaml`, risultati in `valutazione/risultati/batteria_integrazione.*`) e
  `valutazione/prova_integrazione.md`: batteria del sistema intero e giro dal sito (Task 10.8).

- `handoff.md` — stato del lavoro, decisioni prese con i motivi, prossimi passi. **Leggilo a inizio sessione e
  aggiornalo a fine sessione.**
- `README.md` — documento di consegna: prerequisiti, configurazione, ingestion, avvio, formato concordato tra i
  componenti, **scelte tecniche e motivazioni** (una voce per scelta), limiti noti, elenco delle località.
- `PF_ARTI_Assistente_agentico_con_recupero_doc.pdf` — requisiti ufficiali. In caso di dubbio vale questo.
- `data/raw/` — dump `itwikivoyage-20261101-pages-articles.xml.bz2` (~51 MB, da non mettere su Git).
- `data/interim/` — risultati intermedi dell'esplorazione (pagine candidate, panoramica, redirect).
- `esplorazione/` — script di ricognizione del corpus (non codice di prodotto).
- `valutazione/domande.yaml` — set di valutazione (68 domande): domande, filtri, esito e passaggi attesi/accettabili.
  q54–q68 sono "senza risposta nel corpus", verificate con `esplorazione/verifica_negative.py` sulle candidate in
  `valutazione/candidate_negative.yaml`. Il primo giro salva i chunk in `data/interim/chunk_base.pkl`. Nei YAML le
  regex vanno tra apici singoli: tra virgolette doppie `\b` diventa un carattere di controllo.
- `esplorazione/sistema_rag.py` — prova di `cerca_luoghi` con l'indice in memoria (interattiva, `--bozza`, `--conversazioni`); guida
  in `valutazione/prova_a_mano.md`, dati in `valutazione/domande_bozza_2.yaml` (50 domande approvate, separate dal set
  ufficiale perché più facili) e `valutazione/conversazioni.yaml` (bozza, 7 conversazioni).
- `valutazione/misure_pipeline.py` — misure di qualità dei passaggi della pipeline (Task 1–6) sul dump vero; report in
  `valutazione/risultati/misure_pipeline.md`; campioni etichettati e approvati dall'utente in `valutazione/campioni/`
  (varianti dei nomi, al_coperto, eventi). Rilanciarlo dopo ogni modifica alla pipeline (prima/dopo).
- `docs/superpowers/specs/2026-11-28-modulo-rag-design.md` — spec approvata del modulo RAG (autorità di riferimento).
- `docs/superpowers/plans/2026-11-28-modulo-rag.md` — piano di implementazione in 13 task (esecuzione con subagenti).
- `rag/` — pacchetto Python `rag_fvg` (in costruzione secondo il piano): finora `dump`, `wikitext`, `geo`, `corpus`,
  `arricchimento`, `chunking`, `dedup` (Task 1–6), `embedding` (Task 7: bge-m3 denso + sparso, reranker con calcolo veloce, cache dei vettori),
  `domanda` (refusi, località, mesi e sezione ricavati dal testo) e `ricerca` (`Motore.cerca_luoghi`, indice in memoria).
- `valutazione/prova_a_mano_2.md` — scheda della seconda prova a mano (60 domande, 5 conversazioni), da `domande_bozza_3.yaml` e
  `conversazioni_3.yaml`, ancora da approvare; esito automatico con `sistema_rag.py --bozza3`.
- `valutazione/prova_a_mano_3.md` — terza prova a mano (40 domande, 4 conversazioni, quasi tutte senza "@"), da `domande_bozza_4.yaml` e
  `conversazioni_4.yaml`, da approvare; esito automatico con `sistema_rag.py --bozza4`.
- `valutazione/cache_corpus.py` — `corpus_e_chunk()`: corpus e chunk salvati in `data/interim/cache_corpus/`, ricostruiti solo se
  cambiano dump, codice di `rag_fvg`, `rag/dati/` o parametri. Usarlo negli script di prova e misura invece di rileggere il dump.
- `esplorazione/confronta_corpus.py` — `salva FILE` / `confronta FILE`: verifica che un'ottimizzazione non cambi corpus e chunk.
- `rag/dati/luoghi_esterni.txt.gz` — luoghi senza pagina nel corpus ("Bibione"); si rigenera con `esplorazione/crea_luoghi.py`, che aggiunge
  la lista a mano `rag/dati/luoghi_confine.txt` (Bovec/Plezzo, Villach…). Prove veloci: `valutazione/scheda_N.yaml` con guida `prova_a_mano_N.md`.
- `rag/dati/contenitori_esterni.txt.gz` — per ogni luogo esterno gli Stati e le regioni che lo contengono (dal dump), scritto da
  `esplorazione/crea_luoghi.py`; serve all'opzione (b) degli omonimi esteri ("in Veneto ad Arta" resta Arta Terme)
- `rag/dati/aree_esterne.txt.gz` — Stati e regioni esterni (dal dump, QuickbarCountry/Region), scritto da `esplorazione/crea_luoghi.py`
  insieme a `luoghi_esterni.txt.gz`; serve agli omonimi esteri ("in Grecia ad Arta").
- `esplorazione/nomi_esterni_stato.py`, `nomi_esterni_varianti.py` — luoghi esterni corretti in nostre località e nomi + area esterna (solo
  regole, veloci); `sezione_filtro_margine.py` (margine sui set) e `sezione_filtro_verifica.py` (domande nuove) — filtro della sezione.
- `esplorazione/localita_prima_parola.py` — conta le località riconosciute dalla regola "prima parola con refuso" (Task 8.8) sui set e,
  con `--stress N`, su N versioni con refusi casuali (~5 min).
- `valutazione/misure_ricerca.py` — confronto delle configurazioni della ricerca; rilanciarlo dopo ogni modifica a `domanda.py` o
  `ricerca.py`. `rag/dati/parole_it.txt.gz` (vocabolario dei refusi) si rigenera con `esplorazione/crea_parole.py`.
- `C:\Users\EliaMezzasalma\modelli_hf` — modelli bge-m3 e bge-reranker-v2-m3 (~4,3 GB), cartella condivisa fuori dal
  progetto (riuso in altri progetti): impostare `RAG_CARTELLA_MODELLI` su questo percorso per test lenti e misure.
- `data/rag/` — cache dei vettori dei chunk per modello (ignorata da Git).
- `valutazione/misure_embedding.py` — misure del Task 7 (token veri, latenze, ingestion, anteprima recall/MRR); report
  in `valutazione/risultati/misure_embedding.md`. `valutazione/diagnosi_reranker.py` → `misure_reranker.md`: prove dei
  rimedi al reranking lento (padding, thread, candidati, lunghezza massima, qualità). `rag/dati/` contiene dati versionati da OpenStreetMap (ODbL): confine FVG e comuni FVG.
- `.superpowers/sdd/2026-11-28-modulo-rag/progress.md` — registro dell'esecuzione del piano (fuori da Git).
- `cosa_mi_serve(agente_e_tool).md` — richieste al collega "Agente e strumenti" (formato `cerca_luoghi`, MCP,
  citazioni, comuni condivisi, domande aperte). **Escluso da Git** (`.gitignore`): non deve finire nella repo.

## Come lavorare

- **Lingua:** italiano per conversazione, documentazione e messaggi all'utente.
- **Profondità:** l'utente deve saper difendere ogni scelta in presentazione. Per ogni tecnica spiega il perché,
  le alternative scartate e i limiti; valuta i risultati con numeri e casi concreti, non fermarti a "funziona".
- **Decisioni:** proponi, non imporre. Le scelte di design (chunking, embedding, retrieval, formati) le approva
  l'utente. Quando ci sono varianti da confrontare, prevedi il test e misura.
- **Remoti Git:** `gruppo` = https://github.com/googlecolab6-glitch/Paolo_Lab_Finale (repo del gruppo, **pubblica**:
  il lavoro va sul ramo `feature_rag`; dal 2026-12-15 il `main` del gruppo è il ramo di integrazione, `9580f6a`, pushato su richiesta dell'utente); `origin` = repo privata
  temporanea `eliafilippomezzasalma/rag_agente_gruppo_6` (copia).
- **Git:** commit e push **solo su conferma esplicita** dell'utente, anche a task finito. Proponi il messaggio
  (stile "task N: …"), poi aspetta. `CLAUDE.md` rientra in **ogni** commit quando è modificato e non va mai messo nel
  `.gitignore` (richiesta dell'utente 2026-12-01).
- **Comando "fai il push"** (2026-12-08): solo `git push gruppo feature_rag`; niente push su `origin`, mai su `main`. Sul ramo `integrazione-e-avvio-con-docker` (scelta dell'utente 2026-12-10): `git push gruppo integrazione-e-avvio-con-docker`.
- **Ramo `integrazione-e-avvio-con-docker`** (2026-12-08): unisce i tre rami del gruppo per l'avvio con un solo `docker compose up` (spec §15).
  Per il Task 10 l'utente ha dato autonomia fino ai risultati (commit locali compresi, niente push). Il lavoro RAG successivo torna su `feature_rag`.
- **Scelte nel README:** ogni scelta tecnica approvata va aggiunta subito al `README.md`, sezione "Scelte
  tecniche e motivazioni": problema, tecnica, perché, alternative scartate, risultato misurato, limiti.
- **Comando "test manuali":** quando l'utente scrive "test manuali", preparare un giro di prove a mano sempre diverso dai precedenti:
  domande, conversazioni e frasi in catena che coprano ogni dettaglio (anche la memoria delle domande precedenti), con l'esito atteso
  per ognuna; durata fra 20 e 30 minuti; dal giro della prossima task anche frasi senza senso ("dkuawhduadka") e domande fuori tema
  ("quanto fa 2+2", "continua la canzone: ..."), e ricontrollo dei casi delle task precedenti (omonimi esteri del Task 8 bis: nemmeno un errore).
- **Comando "controlla tutto"** (2026-12-08): non dare il risultato finale finché tutto non è verificato corretto, a posto e funzionante (test, misure, casi sul corpus, revisione, documenti coerenti).
- **Comando "aggiorna":** quando l'utente scrive "aggiorna", aggiornare insieme la memoria di Claude, `CLAUDE.md`,
  `handoff.md`, `README.md` e `cosa_mi_serve(agente_e_tool).md` con stato e decisioni correnti (senza committare).
- **Prima di ogni task del piano:** definire con l'utente le specifiche del task (nuova sezione della spec) e fargli
  le domande aperte; implementare solo dopo il suo ok (Task 8 = §13, approvata 2026-12-06; Task 9 = §14, approvata 2026-12-08; Task 10 integrazione e avvio con Docker = §15, approvata 2026-12-08; ogni task nuovo = nuova sezione della spec, il prossimo §16).
- **Ritmo:** un task del piano alla volta; finito un task (revisione compresa) ti fermi e riferisci.
- **Errori della prova a mano:** corretti il 2026-12-04/05 (handoff §6a-quinquies, scelte approvate il 2026-12-05, §6a-sexies–octies); restano all'agente
  il contesto fra i turni e le fonti in contraddizione.
- **Domande scritte male:** requisito dell'utente; ogni modifica alla ricerca va misurata anche sul gruppo "refusi".
- **Refusi nei nomi di una parola (2026-12-08):** nel testo la regola del Task 9 è spenta (`NOMI_DI_UNA_PAROLA_NEL_TESTO`) e vale la correzione di prima del Task 9, refusi scritti nella guida compresi; ritarata il 2026-12-11 con casi separati (`esplorazione/ritaratura_refusi_testo.py`, spec §14.11): resta spenta, (A) = 2 sulla metà di misura. Misure: `valutazione/misure_prodotto.py --refusi` (misure 3–6, ~25 min).
- **Top-k (aggiornato 2026-12-06, spec §13):** k automatico deciso dal RAG (1 = cosa precisa, 3 = scegliere in una categoria, dubbio 3;
  un k passato dall'agente vince); misura principale R@1; la coda taglia i fuori tema; R@1 (giusta al primo posto) si misura sempre in
  `misure_ricerca.py`; il primo posto si migliora al Task 8 (ColBERT) e con la griglia, non ritoccando a mano i singoli casi.
- **Prove a mano dell'utente:** brevi e veloci (modalità `--scheda`: una riga per domanda con la posizione del risultato atteso), più
  5–10 domande libere sue.
- **Promemoria** (vedi handoff §6a-ter e §6b): top-k scelto (automatico 1/3, vedi sopra); più avanti applicare anche la strada a
  del reranker (su tutte le combinazioni); ColBERT da misurare al Task 8 (deciso); dopo il RAG streaming della risposta
  e strumenti chiamati visibili nell'interfaccia.
- **Reranker:** spento di default nel sistema (troppo lento su CPU), attivabile; nella griglia strada b.
- **Test modelli × chunk per ultimi (deciso 2026-12-08):** prima il prodotto di base (Task 9–11) con bge-m3 e chunk attuali, poi
  Task 12–13; modello e lunghezza dei chunk come parametri, non fissati nel codice.
- **Ordine dei test degli embedding (deciso 2026-12-01):** sviluppo con bge-m3; poi altri modelli a chunk fissi 250
  (prima EmbeddingGemma-300m contro MiniLM, poi gli altri), poi le lunghezze; tutte le combinazioni se c'è tempo.
- **File durevoli:** script, dati derivati e risultati dei test stanno nel progetto, non in cartelle temporanee
  (gli script di ricognizione del 27-11 sono andati persi così).
- **Dati scaricati** (dump Wikivoyage ecc.): in `data/raw/`, ignorata da Git.
- **Set di valutazione:** le domande e i passaggi attesi li approva l'utente; ogni modifica va verificata sul corpus.
- **Nomi delle sezioni:** Wikivoyage usa "Cosa vedere" (non "Da vedere" come nell'esempio della consegna).

## Vincoli dalla consegna da non dimenticare

- `cerca_luoghi`: parametri `query`, `localita` e `sezione` (filtri facoltativi), `k`. Risultato: elenco di passaggi
  con testo, località, sezione, URL, punteggio. Errori gestiti: nessun risultato, località non presente nel corpus.
- Metadati minimi per chunk: località, sezione, URL. Filtri per località e per sezione obbligatori.
- Ogni informazione dai documenti cita la fonte, e la fonte deve essere nei risultati restituiti da `cerca_luoghi`.
- Orari, prezzi e recapiti solo se presenti nei passaggi recuperati, con l'avvertenza che possono non essere aggiornati.
- Località fuori corpus dichiarate come non coperte.
- Licenza CC BY-SA di Wikivoyage: citazione della fonte obbligatoria.
- Il corpus comprende almeno 20 località, elencate nel README.

## Ambiente

Windows 11, portatile senza GPU NVIDIA (embedding e reranking su CPU), Docker, LM Studio.

## Comandi

Esplorazione (Python 3.12, solo libreria standard + PyYAML; impostare `PYTHONIOENCODING=utf-8` su Windows):

```bash
python -I esplorazione/estrai_pagine.py data/raw/itwikivoyage-20261101-pages-articles.xml.bz2 data/interim/pagine_candidate.jsonl
python -I esplorazione/panoramica.py data/interim/pagine_candidate.jsonl data/interim/panoramica.json
python -I esplorazione/verifica_domande.py valutazione/domande.yaml data/interim/panoramica.json data/interim/pagine_candidate.jsonl
```

`verifica_domande.py` va rilanciato dopo ogni modifica a `domande.yaml`: controlla che località, sezioni, schede e
frasi attese esistano nel corpus.

Test del pacchetto RAG (da `rag/`, con il venv del progetto):

```bash
PYTHONIOENCODING=utf-8 ../.venv/Scripts/python -m pytest -m "not lento"   # veloci, nessun modello né dump
PYTHONIOENCODING=utf-8 ../.venv/Scripts/python -m pytest -m lento          # dump e modelli veri, ~6,5 min
```

Per i test lenti con i modelli: `RAG_CARTELLA_MODELLI=C:\Users\EliaMezzasalma\modelli_hf`.

Misure degli embedding (dalla cartella del progetto; la prima volta ~15 min di codifica, poi `--riusa-cache`):

```bash
PYTHONIOENCODING=utf-8 RAG_CARTELLA_MODELLI="C:\Users\EliaMezzasalma\modelli_hf" .venv/Scripts/python valutazione/misure_embedding.py --riusa-cache
```

Prova a mano della ricerca (caricamento ~15 s grazie a `valutazione/cache_corpus.py`; si esce con `esci` o Ctrl+C):

```bash
.venv/Scripts/python esplorazione/sistema_rag.py                  # oppure --bozza, --conversazioni
.venv/Scripts/python esplorazione/sistema_rag.py --scheda 5       # prova veloce: una riga per domanda (valutazione/scheda_5.yaml)
```

Verifica delle regole di arricchimento sui dati veri: `python -I esplorazione/verifica_arricchimento.py` (~4 min).

Misure di qualità della pipeline (dalla cartella del progetto, ~3–5 min):

```bash
PYTHONIOENCODING=utf-8 .venv/Scripts/python valutazione/misure_pipeline.py
```

Avvio (ramo `integrazione-e-avvio-con-docker`, Task 10; verificato in Docker il 2026-12-09, tempi nel README "Avvio"):

```bash
docker compose up -d --build         # sito http://localhost:8000 (senza --build se il codice non è cambiato); LM Studio acceso sull'host (porta 1234, qwen/qwen3-8b, contesto >= 8192)
docker compose ps                    # stato; log: docker compose logs -f mcp
docker compose down                  # MAI -v: cancella conversazioni, bge-m3 scaricato e collezione di Qdrant
docker compose run --rm ingestion                                                   # indice di prova in data/rag/
docker compose run --rm ingestion python -m rag_fvg.ingestion --scarica --pubblica  # indice del prodotto in rag/indice/
docker compose restart mcp           # dopo ogni ingestion (dopo un cambio di variabili nel .env: docker compose up -d)
AGENTE_URL=http://agente_finto:8001 docker compose --profile finto up -d            # sito con l'agente finto
```

Test di tutti i pacchetti (dalla radice; colleghi installati con `--config-settings editable_mode=compat`):

```bash
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest contratti/tests strumenti/tests agente/tests -q   # 726
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest app/tests -q                                       # 76
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest valutazione/test_batteria_integrazione.py -q       # 51
```

Test del RAG: vedi sopra (da `rag/`). Valutazione dell'agente di Giacomo: `cd agente && ../.venv/Scripts/python -m valutazione.valuta`.

Batteria dell'integrazione (servizi avviati, LM Studio acceso, 1–3 h): `PYTHONIOENCODING=utf-8 .venv/Scripts/python valutazione/batteria_integrazione.py`
(`--casi ID...`, `--solo-falliti valutazione/risultati/batteria_integrazione.json`, `--rigiudica valutazione/risultati/batteria_integrazione.json`
per ricalcolare gli esiti con i controlli attuali senza agente); giro dal sito: `valutazione/prova_integrazione.md`.

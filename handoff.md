# Handoff — Progetto finale: assistente di viaggio FVG (parte RAG)

Ultimo aggiornamento: 2026-11-28 (pomeriggio)

Questo file serve a riprendere il lavoro da una sessione all'altra. Contiene lo stato attuale, le decisioni prese
con i motivi e i passi successivi. Va aggiornato alla fine di ogni sessione.

## 1. Contesto

- Progetto finale di gruppo (ITS Alto Adriatico), **traccia B: assistente di viaggio per il Friuli Venezia Giulia**.
- Consegna **entro il 16 dicembre 2026** tramite repository Git (vedi `PF_ARTI_Assistente_agentico_con_recupero_doc.pdf`).
- Gruppo di tre persone. Il mio ruolo è **Documenti e retrieval**: acquisizione, pulizia, chunking, metadati,
  embedding, indicizzazione e strumento `cerca_luoghi`.
- Gli altri ruoli sono "Agente e strumenti" (grafo, MCP, `meteo`, `distanza`) e "Applicazione" (UI web, DB conversazioni,
  Docker Compose).
- In presentazione ognuno deve saper spiegare anche le parti degli altri. Per questo ogni scelta va motivata
  con le alternative scartate e con misure.

## 2. Stato attuale

- **Git (2026-11-28):** repo locale nella cartella del progetto; remoto privato temporaneo
  `https://github.com/eliafilippomezzasalma/rag_agente_gruppo_6` (la repo definitiva del gruppo non esiste ancora).
  `main` = commit iniziale 9916718; tutto il lavoro sul ramo **`feature_rag`**. **Ogni commit, push e init va
  approvato dall'utente prima di eseguirlo.** Il PDF della consegna e `data/` sono esclusi da `.gitignore`.
  `gh` installato (C:\Program Files\GitHub CLI\gh.exe), login fatto.

- **Fase (aggiornata 2026-12-01):** implementazione con subagenti, un task alla volta. Su `feature_rag` (pushati su `gruppo` e `origin`): Task 1–6, misure `76dac75`, correzioni `ddf9d60`. **Task 7 in corso** (spec §12 approvata, implementato, giro di correzione 1 approvato, decisione A+B sul reranking; calcolo veloce del reranker fatto: 20×1024 mediana 7,6 s, p95 19,5 s, contro 35,5/74,5 con FlagReranker; punteggi identici, differenza massima 3,5e-7; 157 test veloci e lenti ok. La revisione mirata l'ha approvato, con 2 correzioni al test lento: domande vere del set e una query lunga per esercitare il troncamento. Più tre ritocchi minori: overflow della sigmoide, `dtype`, lambda. Correzioni in esecuzione dalle 15:27; poi controllo veloce e commit su ok; niente committato): vedi §6a-ter. Set di valutazione ora di **68 domande** (q54–q68 senza risposta). Brainstorming del Task 8 avviato e sospeso fino alla chiusura del Task 7 (scelta dell'utente: un passaggio alla volta).
- Dump scaricato in `data/raw/`; script di esplorazione in `esplorazione/` (estrai_pagine, panoramica,
  verifica_domande); risultati intermedi in `data/interim/`.
- La cartella contiene: PDF della consegna, `handoff.md`, `CLAUDE.md` e `README.md` (bozze), `valutazione/domande.yaml`.
- Gli script di ricognizione del 27-11 sono andati persi (erano in una cartella temporanea). I numeri al §4 restano validi.
  D'ora in poi gli script vanno nel repo.

## 3. Decisioni prese

### 3.1 Corpus
- **Fonte:** dump `itwikivoyage` del 01-11-2026 (13.891 articoli, 2.512 redirect). Si usa il dump, non l'API, per avere
  il corpus completo e riproducibile.
- **Regola di inclusione:** pagine che dichiarano FVG (footer o quickbar "Regione") ∪ pagine con coordinate dentro il
  **poligono reale** del FVG senza un'altra regione o stato dichiarati. Il rettangolo delle coordinate non basta perché
  prende Veneto, Slovenia e Austria.
- **Esclusi:** Dolomiti e Val Visdende (pagine miste, da rivedere se creano problemi).
- I quartieri di Trieste (Centro, Periferia est/nord, Opicina, Prosecco, Contovello...) sono località collegate a Trieste.
- **Alias** dai redirect (Trst, Lignano, Magredi...) e dai nomi locali, per normalizzare la località nei filtri.

### 3.2 Pulizia e metadati
- Pulizia del wikitext, sezioni vuote tolte.
- Metadati minimi richiesti: località, sezione, URL. In più: sottosezione, coordinate (lat/lon), flag coordinate
  approssimative, mese (per gli eventi), tipo di chunk, "citata in".
- **Eventi:** granularità al mese (Wikivoyage non ha date precise). Gli eventi della pagina regionale sono attribuiti al
  paese che nominano.

### 3.3 Chunk di due tipi
- **Schede (listing):** un chunk per scheda, intera, con coordinate proprie. Le schede povere si tengono tutte: il testo
  indicizzato è composto dai campi (nome + sezione + località + zona + indirizzo...).
- Le schede senza coordinate (38%) prendono quelle del paese con il flag "approssimative" (la distanza diventa "circa").
- **Dedup:** stessa scheda = nome normalizzato uguale **e** coordinate entro ~100 m. Si tiene una sola copia con il
  metadato "citata in". Mai dedup solo per nome: "Castello" compare 15 volte con 10 coordinate diverse.
- **Testo libero:** ~250 token (≈900 caratteri), taglio su paragrafo e poi su frase, overlap 15%, intestazione
  "Località › Sezione › Sottosezione", mai a cavallo tra due sezioni. Coordinate del paese.
- **Griglia di test chunking:** 150 / 250 / 350 / 700 / 1000 token, con e senza overlap.

### 3.4 Embedding
- **Base:** bge-m3 (dense + sparse), in container, su CPU (il portatile non ha GPU NVIDIA).
- **Varianti da confrontare:** multilingual-e5, Qwen3-Embedding-0.6B, EmbeddingGemma-300m, MiniLM come base debole.
  Il test a 1000 token si fa solo con i modelli a contesto lungo.

### 3.5 Retrieval
- **Database vettoriale:** Qdrant (filtro `geo_radius` nativo, dense e sparse nella stessa collezione).
- **Pipeline:** filtri (località con alias, sezione, raggio geografico, mese) → ricerca ibrida dense+sparse →
  reranking dei primi ~20 (es. bge-reranker-v2-m3) → soglia sul punteggio per decidere "nessun risultato".
- **"Vicino a":** `cerca_luoghi` accetta posizione + raggio e filtra i chunk per coordinate. Il calcolo della distanza
  in km resta nel tool `distanza` (altro membro).
- **Tempo massimo:** 10 s per la risposta completa, da ritarare con i test su attesa e precisione.

### 3.6 Formato di `cerca_luoghi` (approvato 2026-11-28, da confermare col gruppo)
- **Autonomia:** ogni tool funziona da solo; il RAG non dipende da `distanza` né viceversa. I collegamenti si
  aggiungono alla fine come miglioramento.
- **Parametri:** `query`; facoltativi `localita` (con alias), `sezione` (elenco chiuso), `vicino_a` + `raggio_km`
  (predefinito 10, coordinate prese dal corpus), `mese` (1–12), `k` (predefinito 5, max 20).
- **Risultato:** `id` stabile (`Località#Sezione#n`), `tipo` (scheda/testo), `nome`, `testo`, `localita`, `sezione`,
  `sottosezione`, `url`, `punteggio`, `lat`/`lon`, `coordinate_approssimative`, `info` (solo campi presenti),
  `citata_in`.
- **Errori strutturati:** `localita_non_coperta` (con suggerimenti), `nessun_risultato`, `sezione_non_valida`,
  `parametri_non_validi`.
- **Grafo immaginato dall'utente:** START → router → agente → revisore → END; RAG e tool collegati all'agente.
  Il **revisore** controlla che le fonti citate siano nei risultati: l'agente cita per `id`, il revisore fa un
  confronto esatto. Dettagli completi nel README (§ Strumenti MCP e § Interfacce).

### 3.7 Metadato `al_coperto` (approvato 2026-11-28)
- Ogni scheda riceve `al_coperto` = sì / no / non so, ricavato in ingestion dal tipo di luogo (museo, chiesa,
  castello, parco...). Motivo: la pioggia è nell'esempio ufficiale e in 2 delle 4 domande dell'utente, ma Wikivoyage
  non segna cosa è al chiuso.
- **Nei test si confrontano le due strade:** filtro `al_coperto` vs solo retrieval semantico ("piove" → musei/chiese).
- Da decidere nel dettaglio: regole di classificazione e se `al_coperto` diventa un parametro di `cerca_luoghi`.

### 3.8 Set di valutazione (in corso)
- Domande dell'utente: (1) cosa visitare a Cividale se piove sabato; (2) domani in giornata a Udine, attività carine;
  (3) eventi Pordenone 10 luglio; (4) oggi piove a Trieste, che faccio.
- Cosa testano: (1)(4) pioggia → al chiuso, (4) anche volume di Trieste + quartieri; (2) domanda vaga → varietà dei
  risultati; (3) filtro mese + sezione eventi, giorno esatto non disponibile.
- Due livelli: **retrieval** (passaggi attesi per domanda → recall@k, MRR, latenza, sulla griglia chunking × embedding)
  e **risposta completa** (tabella casi di prova della consegna).
- **Bozza pronta (2026-11-28), DA RIVEDERE dall'utente:** `valutazione/domande.yaml`, 53 domande (38 corte, 9 medie,
  6 lunghe; 16 con contesto, 7 con esempi; alias, inglese, refusi, nomi esatti; 3 località non coperte, 2 ambigue,
  1 fuori ambito, 1 senza informazione). Passaggi attesi indipendenti dal chunking (località + sezione + scheda o frase),
  divisi in `attesi` (recall) e `accettabili` (precisione). Verificati sul corpus con `esplorazione/verifica_domande.py`.
- **Revisione in corso a gruppi di 10 in chat:** TUTTE le 53 domande APPROVATE senza modifiche (2026-11-28). Prossimo: spec del modulo RAG. (Storico: revisione a gruppi delle
  correzioni. Poi q11–q20, q21–q30, q31–q40, q41–q53. Applicare le correzioni a `domande.yaml` e rilanciare
  `verifica_domande.py` dopo ogni gruppo.
- **Scelta mia (da confermare):** nel test di retrieval la query è la domanda grezza dell'utente (caso peggiore);
  una seconda variante applica anche i `filtri` indicati per domanda.
- **Scoperte dalla preparazione:** i musei di Cividale non hanno scheda (solo testo); la pagina Trieste ha "Cosa
  vedere" quasi vuoto (tutto in Centro di Trieste, Miramare in Periferia nord): i quartieri sono indispensabili;
  Pordenone non ha "Dove mangiare"; la sezione si chiama "Cosa vedere", non "Da vedere"; molte schede di ristoranti
  hanno solo il nome.

### 3.9 Cosa vede l'utente per ogni posto
Nome, distanza, descrizione, info (orari, prezzo...). La fonte (località, sezione, URL) è sempre presente nei risultati
e sotto la risposta, come chiede la consegna.

## 4. Numeri dalla ricognizione (27-11)

- Categoria "Friuli-Venezia Giulia": 126 pagine (97 città, 17 aree, 4 sentieri, 4 parchi, 2 acque, 1 itinerario,
  1 monte); 67 abbozzi. La categoria è incompleta (es. Opicina manca).
- Dal dump: 134 pagine dichiarano FVG (10 in più della categoria). Sfuggono a entrambi i criteri: la pagina
  regionale, Collio, 6 pagine "Stazione di …", Pozze smeraldine.
- Testo per città: mediana ~2,7k caratteri; Trieste 30k; Centro di Trieste ~59k; Polcenigo 0,6k.
- 2.123 schede: 62% con coordinate, 196 con orari, 19 con prezzo.
- 3 aeroporti (FVG, Venezia, Verona) copiati in ~57 pagine ciascuno = 171 schede duplicate.
- "Eventi e feste": 298 voci in 56 pagine, 220 con il mese esplicito (78 nella pagina regionale).
- Intorno a Maniago: 9 pagine entro 10 km, 32 entro 25 km, 100 schede con coordinate entro 10 km.
- Senza pagina: Cormons, Tarcento, Codroipo, Osoppo.

## 5. Macchina di sviluppo

Portatile i7-1355U (10 core / 12 thread), Intel Iris Xe, 47,7 GB RAM, ~29 GB liberi su C:, Docker 29.5.
LM Studio con bge-m3 Q8, gemma-4 E2B/E4B, Qwen3.5-9B. Deploy locale (docker + LM Studio); online forse in futuro.

## 6. Prossimi passi

1. ~~Formato di `cerca_luoghi`~~ — fatto (§3.6, README). Resta da **presentarlo al gruppo** e confermarlo.
2. **Set di valutazione** (bozza fatta, §3.8: manca la revisione dell'utente): domande di prova con risposte attese, metriche (recall@k, MRR, latenza). Serve per la
   griglia chunking × embedding e per la tabella dei casi di prova della consegna.
3. **Spec scritta** del modulo RAG (fatta, §6a; manca l'approvazione), poi piano di implementazione.
4. Inizializzare il repo Git e la struttura delle cartelle.
5. Implementazione: download e parsing del dump → filtro FVG → pulizia → chunking → embedding → indicizzazione in
   Qdrant → `cerca_luoghi` → valutazione.

## 6a. Spec del modulo RAG (2026-11-28)

- `docs/superpowers/specs/2026-11-28-modulo-rag-design.md`: scritta, passata al builder check (revisore), integrata.
- **Decise dall'utente dopo il check:** riproducibilità (dump fisso da archivio storico con URL+checksum, `latest`
  solo ripiego; modelli scaricati al primo avvio in volume Docker; ingestion = comando separato); tetto 2 s al p95 per
  `cerca_luoghi`, scelta finale = recall@5 più alta sotto il tetto, parità → MRR.
- **Scelte mie scritte nella spec:** cerca_luoghi non estrae la località dalla query (errori valutati solo con filtri;
  chiarimento/fuori_ambito/e2e fuori dal livello retrieval); filtro località su `localita` + `citata_in`; eventi
  regionali di paesi senza pagina restano regionali (coperte = solo località con pagina); `localita_madre` per
  distretti/frazioni, non aree; `al_coperto` parametro facoltativo subito; runner e2e = lavoro di gruppo.
- **Spec APPROVATA dall'utente (2026-11-28).**
- **Piano scritto:** `docs/superpowers/plans/2026-11-28-modulo-rag.md`, 13 task (dump → wikitext → corpus → arricchimento
  → chunking → dedup → embedding → indice Qdrant → cerca_luoghi → ingestion → server MCP/Docker → banco di prova →
  esecuzione griglia). Piano APPROVATO; metodo scelto: **subagent-driven** (un implementatore + un revisore per task, revisione finale complessiva). Avanzamento nel ledger `.superpowers/sdd/…/progress.md` (creato all'avvio).
  Ogni commit e il `git init` solo con l'ok dell'utente.

## 6a-bis. Esecuzione del piano (in corso)

- **Registro di avanzamento (ledger):** `.superpowers/sdd/2026-11-28-modulo-rag/progress.md` (fuori da Git). Contiene
  il pre-flight scan, le decisioni prese durante l'esecuzione ("Ruling") e una riga per ogni task completato.
  **Dopo una pausa o una sessione nuova, ripartire da lì**, senza rilanciare i task già segnati come completi.
- **Flusso per ogni task:** implementatore (subagente) → modifiche lasciate NON committate → revisore sul diff
  (`git add -N` + `git diff BASE`) → eventuali correzioni → ok dell'utente → commit su `feature_rag`.
- **Decisioni prese all'avvio:** `git init` già fatto (il passo del Task 1 si salta); modelli scaricati in
  `data/modelli/` (fuori da Git); dati del RAG in `data/rag/`.
- **Stato (2026-11-30):**
  - Task 1 `e7a6414` "task 1: inizializzazione della struttura" (messaggio corretto dall'utente con amend).
  - Task 2 `94d1d4c` "task 2: parsing delle sezioni": `wikitext.py` (sezioni, schede contando le graffe, pulizia,
    coordinate anche in gradi/primi/secondi come nel quickbar di Gorizia).
  - Task 3 `36cc091` "task 3: selezione del corpus": `geo.py` + `corpus.py`; **135 località** (133 regione dichiarata,
    1 poligono = Collio (territorio), 1 pagina regionale); confine OSM 317 vertici; esclusi stati esteri (es. Nova
    Gorica); `risolvi`: esatto → alias (16) → prefisso a parola intera ≥4 lettere se unico ("Cividale") → fuzzy 0,85;
    8 località madre, `figlie()` transitiva (Opicina → Periferia est → Trieste); aree mai madri.
  - Task 4 `80ca9a1` "task 4: arricchimento del testo": mesi, `al_coperto`, eventi regionali, con le 6 regole
    approvate dall'utente (stagione ignorata se c'è un mese; Carnevale=2, aggettivi stagionali; località dal titolo
    solo con nomi esatti; "e" non è più connettivo; conflitto sì/no → non so; chiesetta/cappella/pieve sì, cimitero no).
    Dati veri: al_coperto 1134 sì / 141 no / 1065 non so su 2340 schede; eventi regionali 56/78 con località, 11 senza mese.
  - Task 4 bis `62b1b2d` "task 4 bis: comuni e posizioni degli eventi": prefissi accorciati dei nomi solo su titoli
    esatti/alias; `rag/dati/comuni_fvg.json` (215 comuni da OSM) per i paesi senza pagina: coordinate vere + dettaglio
    "Osoppo (UD), a 25 km da Udine, a 3 km da Trasaghis" (località vicina = solo comuni del corpus, senza madre);
    `.gitignore` esclude `cosa_mi_serve(agente_e_tool).md`.
  - Task 5 `8248111` "task 5: chunking a 250 tk": schede intere + testo libero 250 token, overlap 15–30% (tetto dopo la
    revisione), mai a cavallo di sezioni, `id` stabili; `dettaglio_posizione` accodato agli eventi regionali. Dump:
    3.597 chunk (2.340 schede, 1.257 testo), mediana del testo 30 parole → **lasciati così per decisione dell'utente**,
    da rivedere se la griglia mostra problemi. Conteggio token ancora finto (1 parola = 1 token) fino al Task 7.
  - Task 6 `0cfa01c` "task 6: dedup delle schede" (commit riscritto con amend per includere la documentazione):
    record linkage deterministico (nome normalizzato + ≤100 m dall'ancora; senza coordinate solo stessa località);
    schede 2.340 → 2.110, 50 gruppi; aeroporti 59/57/55 copie (copia tenuta FVG a Laguna di Marano: le pagine più
    vicine non contengono la scheda); 13 "Castello" separati. Nel commit anche README (sezione "Scelte tecniche e
    motivazioni", 14 voci, e "Limiti noti"), spec §11, CLAUDE.md.
  - Push: `feature_rag` a `0cfa01c` su `gruppo` (https://github.com/googlecolab6-glitch/Paolo_Lab_Finale, pubblica, ok
    dell'utente; il suo `main` ha storia separata, non toccarlo) e su `origin` (repo privata temporanea).
  - URL dump = mirror Wikimedia ftp.acc.umu.se (archive.org non ha il dump completo): conservare data/raw.
- **Decisioni del 2026-11-30 sera (spec §11):** misure di qualità per ogni task, anche a ritroso per i Task 1–6
  (`valutazione/misure_pipeline.py`; campione etichettato di ~50 schede + ~30 eventi da far approvare all'utente;
  conteggio dei "quasi doppioni"); latenza misurata al Task 7; misura anticipata sulle 53 domande dopo il Task 9 con
  taratura della soglia `nessun_risultato`; varianti nella griglia: località di riserva dalla domanda e al_coperto
  "sì + non so".
- **Comando "aggiorna" (dall'utente, 2026-11-30):** aggiornare insieme memoria di Claude, `CLAUDE.md`, `handoff.md`,
  `README.md` e `cosa_mi_serve(agente_e_tool).md`; non comporta commit.
- **Regole di lavoro (dall'utente):** un task alla volta, a fine task ci si ferma e si riferisce; commit e push solo
  su sua conferma esplicita (lui sceglie il messaggio, stile "task N: …"); ogni scelta tecnica va subito nel README
  (sezione "Scelte tecniche e motivazioni"); prima dei test embedding elencare e descrivere i modelli.
- **Misure Task 1–6 (2026-11-30):** `valutazione/misure_pipeline.py` → `valutazione/risultati/misure_pipeline.md`;
  campioni etichettati e **approvati dall'utente** in `valutazione/campioni/` (34 varianti di nomi, 50 schede per
  al_coperto stratificate sul valore previsto, 30 eventi con mesi e località). Commit `76dac75` "task 6 bis: misure dal
  task 1 al 6", pushato su gruppo e origin. Le predizioni dei campioni si ricalcolano dal codice attuale per id.
  Esiti iniziali: dump ok (16.403 pagine); schede 2.340/2.342 (2 errori nella fonte: Tramonti di Sopra, Lignano
  Pineta → markup in 3 chunk); coordinate 1.987/1.993; varianti nomi 31/34 (**"Venezia" → "Venezia Giulia"** via
  prefisso, Malborghetto e Fusine non risolti); al_coperto precisione sì 17/17, no 15/16; mesi recall 0,92; località
  eventi regionali 15/15; passaggi attesi interi 70/70 a ogni dimensione (misura poco discriminante: quasi tutti
  schede); dedup 0 doppioni esatti, 5 quasi doppioni veri + 1 falso (pizzerie di Grado a 78 m), 158 chunk con corpo
  identico.
- **Task 6 tris, correzioni (decise dall'utente; commit `ddf9d60`, pushato):** (a) prefisso mai verso aree/pagina regionale,
  trattino come separatore, `suggerisci` mette prima i nomi che iniziano così (aree comprese); testa geografica
  (Lago/Laghi/Monte/Val/Valle/Sella/Passo/Foresta/Bosco + nome: "Fusine", "Zoncolan"), solo se nessun prefisso; scartata
  la regola "qualsiasi fine di titolo" ("Terme" → Arta Terme). (d) "pinacoteca" al chiuso, nome valutato prima di
  " con ". (e) mesi riga per riga nei chunk di testo degli eventi; refusi su mesi/feste ≥7 lettere con una sola
  lettera sbagliata o mancante (scartata la somiglianza difflib: "naturale" → Natale 192 volte). Esiti: varianti
  **34/34**, al_coperto sì 18/18 e no 15/15 ("non so" = 9 no, 4 sì, 4 incerti), mesi **30/30** (P=R=1,0). Test: 149
  veloci + 4 lenti ok. Revisione (giro 1, a+d+e): Approved, solo Minor (frase spezzata su due righe fuori elenco;
  test mancanti); Fusine e refusi non rivisti dal revisore. README aggiornato (scelte + limiti noti).
  **Non si correggono (limiti nel README):** (b) schede non chiuse nella fonte, (c) 4 formati di coordinate, (f) dedup
  per nomi simili.
- **Commit:** misure `76dac75` "task 6 bis: misure dal task 1 al 6"; correzioni `ddf9d60` "task 6 tris: correzioni nomi,
  al coperto e mesi" (messaggio dell'utente). Entrambi pushati su `gruppo` e `origin`.
- **Prossimo (chiesto dall'utente a fine sessione 2026-11-30): definire le specifiche del Task 7 prima di
  implementarlo**, come nuova sezione della spec, e chiedere all'utente:
  1. se vuole subito l'**elenco descritto dei modelli di embedding** candidati (bge-m3, multilingual-e5,
     Qwen3-Embedding-0.6B, EmbeddingGemma-300m, MiniLM come base debole: architettura, dimensioni, contesto, lingue,
     denso/sparso, costo su CPU) o al Task 12;
  2. dopo la misura dei **token veri** col tokenizer di bge-m3: rifare il chunking contando token veri (250 = 250 token
     bge-m3) oppure tenere il conteggio a parole e dichiararlo nel README;
  3. le misure del Task 7: latenza su CPU di codifica della query, reranking di 20 candidati e ingestion dei 3.367
     chunk (tetto 2 s al p95 per `cerca_luoghi`); download dei modelli (~4 GB) in `data/modelli/`.
  **Decisione 2026-12-01 (domanda 1 chiusa):** si sviluppa con bge-m3 di default. Dopo, prova degli altri modelli con
  chunk fissi a 250: prima EmbeddingGemma-300m, confrontato subito con paraphrase-multilingual-MiniLM-L12-v2 (base
  debole). Scelto il modello, test sulle lunghezze dei chunk; **se i tempi lo permettono, tutte le combinazioni**
  modello × lunghezza. Domanda 2: chunk restano a 250, al Task 7 si misurano i token veri, altre lunghezze solo nei test.
  Domanda 3: download accettato (34 GB liberi prima, circa 29 dopo). **Spec del Task 7 = §12, APPROVATA 2026-12-01**;
  piano Task 7 con Step 4b; modelli in `C:\Users\EliaMezzasalma\modelli_hf` (condivisa, riuso nel progetto aziendale);
  anteprima recall densa in memoria approvata. README aggiornato (tabella modelli, ordine dei test; BM25 comune per i
  modelli senza sparso = proposta da decidere al Task 12).

## 6a-ter. Task 7 — embedding e reranker (2026-12-01, IN CORSO, non committato)

- **Fatto dall'implementatore (subagente):** `rag/src/rag_fvg/embedding.py` (`Embedder`, `Vettori`, `BgeM3`,
  `BgeReranker`, finti, `crea_embedder`, download mirato in `RAG_CARTELLA_MODELLI`, cache dei vettori in
  `data/rag/vettori_bge-m3.npz`), `rag/tests/test_embedding.py`, fixture `cartella_modelli` in `conftest.py`,
  `valutazione/misure_embedding.py` → `valutazione/risultati/misure_embedding.md`. In `misure_pipeline.py` estratte
  `indice_per_localita` e `chunk_corrispondenti` (riusate dall'anteprima; risultati identici, cambiano solo i tempi:
  verificato). Modelli in `C:\Users\EliaMezzasalma\modelli_hf` (~4,3 GB). Test: 156 veloci + 7 lenti ok.
- **Misure (primo giro):** token veri bge-m3 mediana 35, p95 321, max 1.448, ~1,7 token/parola, 0 troncati; query
  p95 0,56 s; **reranking di 20: mediana 42 s, p95 83 s (tetto 2 s superato)**; ingestion 14,4 min (3,9 chunk/s, RAM
  5,9 GB); anteprima 43 domande senza filtri: denso R@5 0,589 R@10 0,655 MRR 0,532; + rerank 0,620 / 0,698 / 0,554.
  "Cosa fare se piove" è più vicino a spiaggia che a museo con bge-m3 vero.
- **Revisione:** Needs fixes. I1 latenza del reranking non spiegata (1,7–128 s, nessuna diagnostica); I2 `data/rag/`
  non in `.gitignore`; I3 "un thread" falso nel report. Minor rimandati nel registro.
- **Decisioni del controller (registro):** query del test semantico cambiata in "musei a Trieste" accettata, più un test
  xfail sul caso pioggia; nel giro di correzione si misurano le alternative del reranking (candidati 5/10/20 ×
  max_length 256/512/1024, thread 4/8/10), senza cambiare i default.
- **Giro di correzione 1 (in esecuzione dalle 11:25):** `.gitignore` con `data/rag/` fatto; xfail aggiunto; script di
  misura con diagnostica rieseguito (12:03): reranking di 20 **mediana 35,5 s, p95 74,5 s** con riscaldamento su
  domande vere. **Causa trovata: il padding dei batch.** La latenza correla 0,87 con il candidato più lungo e solo 0,53
  con i token totali: q08 ha 1.691 token reali che diventano 9.968 con il riempimento (98 s). Velocità circa 190
  token/s, quindi anche senza padding una domanda tipica (~2.000 token) richiede circa 10 s. Dalle 12:03 gira
  `valutazione/diagnosi_reranker.py` → `valutazione/risultati/misure_reranker.md`: A varianti di calcolo (padding,
  ordinamento, batch) su 8 domande; B thread 4/8/10 su 6; C candidati 5/10/20 × max_length 256/512/1024 su 8; D
  qualità (R@5, MRR) con reranking a 5/10/20 su 43. Fine prevista verso le 13:00–13:30. L'utente ha scelto di lasciarlo
  girare tutto.
- **Esito:** giro di correzione 1 approvato dalla revisione mirata (4/4, nessuna rottura). Calcolo a mano ordinato
  con batch piccolo: p95 3,0 s (5×256), 10,7 s (20×256), 16,3 s (20×1024), mai sotto 2 s; con rerank a 256 la qualità
  non migliora il solo denso. **Decisione utente (2026-12-01): A = niente reranking di default (ibrida + RRF, soglia sui
  punteggi della ricerca), B = ColBERT di bge-m3 da misurare al Task 8.** Scritta in spec §12.4 e README.
- **Prossimo:** commit del Task 7 su ok dell'utente (messaggio proposto "task 7: embedding bge-m3 e reranker, con
  misure"; include CLAUDE.md, handoff, README, spec, piano, .gitignore); intanto ragionamento sulle tecniche del Task 8.
- **Task 8, decisioni del brainstorming (2026-12-01, da mettere nella spec §13):**
  - soglia = misto coseno denso (decide se c'è qualcosa di pertinente) + fusione DBSF (ordinamento e taglio della coda),
    confrontata con RRF;
  - errore preferito: meglio un passaggio in più che un falso "nessun risultato", quindi soglia permissiva (respinge al
    massimo 1–2 domande con risposta);
  - **FATTO: 15 domande "senza risposta nel corpus" approvate e aggiunte come q54–q68** (`valutazione/domande.yaml` ora
    68 domande, `verifica_domande.py`: 0 problemi). Verifica severa con `esplorazione/verifica_negative.py` su
    `valutazione/candidate_negative.yaml`. Tipi: 3 sezioni assenti (n01–n03, come q45), 8 servizi assenti, 4
    trabocchetti (n12–n15: funivia a Grado, spiagge a Tolmezzo, cioccolato a Udine, mercatini a Lignano Pineta);
    forme: inglese, refusi, lunga;
  - mie proposte ancora da discutere: ColBERT come riordino finale sui ~50 candidati senza indice HNSW e compresso;
    ricerca esatta; Qdrant incorporato per la griglia e server per il compose; misura per modo, con e senza filtri.
  - **Promemoria: far scegliere all'utente il top-k.**
- **Reranker (decisioni utente 2026-12-01, spec §12.4):** calcolo veloce nel Task 7 prima del commit (in corso); nella
  griglia strada b (reranker per lunghezza con bge-m3 + 3 finalisti); **promemoria: più avanti applicare anche la strada
  a** (tutte le combinazioni, 3–4 h). Lunghezza dei chunk da scegliere più avanti, bilancio velocità/precisione.

## 6b. Promemoria per dopo il RAG

- **ColBERT per il reranking** (richiesto dall'utente il 2026-12-01): quando si sceglie il rimedio al reranking lento
  (cross-encoder 42 s mediana / 83 s p95 per 20 candidati su CPU), chiedere all'utente se usare la late interaction
  ColBERT di bge-m3 (multi-vettore per token calcolato in ingestion; in Qdrant un terzo vettore nominato multivector).

- **Streaming della risposta** (richiesto dall'utente il 2026-11-28): una volta finito il RAG, ricordare all'utente di
  implementare la visualizzazione progressiva della risposta. È un'estensione facoltativa della consegna (§5.3 del
  PDF) e tocca agente e interfaccia (ruoli "Agente e strumenti" e "Applicazione"): va concordata col gruppo.
- **Tool chiamati visibili nell'interfaccia** (richiesto dall'utente il 2026-11-30): quando il modello restituisce la
  risposta, l'interfaccia web deve mostrare se sono stati chiamati strumenti e quali (es. `cerca_luoghi`, `meteo`,
  `distanza`, eventualmente con i parametri). Serve che l'agente passi all'interfaccia l'elenco delle chiamate del
  turno. Tocca agente e interfaccia: da concordare col gruppo insieme allo streaming.
- **Modelli di embedding** (richiesto dall'utente il 2026-11-30): prima dei test sugli embedding (Task 12–13), elencare
  tutti i modelli candidati con una descrizione e cosa cambia rispetto agli altri (architettura, dimensione dei vettori,
  contesto massimo, lingue, dense/sparse, costo su CPU), così l'utente sa cosa sta testando prima di lanciarlo.

## 7. Questioni aperte

- Nomi e ruoli degli altri due membri, repo condiviso: da inserire.
- Framework dell'agente e lingua del codice (Python?): da concordare col gruppo.
- Elenco delle ≥20 località da riportare nel README: si genera dal corpus finale.
- **Documento per il collega "Agente e strumenti"** (2026-11-30): `cosa_mi_serve(agente_e_tool).md` (formato cerca_luoghi, MCP A/B, filtri, citazioni, comuni condivisi, compose, 6 domande aperte). In attesa delle sue risposte.
- **Da proporre al collega del tool `distanza`** (2026-11-30): usare `rag/dati/comuni_fvg.json` (comuni FVG da OSM con coordinate e provincia) come prima fonte del suo tool, così trova anche paesi poco noti senza rete e dà le stesse coordinate del RAG.

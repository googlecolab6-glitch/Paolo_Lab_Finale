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

- **Fase (aggiornata 2026-11-30, notte):** implementazione con subagenti, un task alla volta. Committati e caricati su `feature_rag` (remoti `gruppo` e `origin`) i Task 1–6 e le misure (`76dac75`). Le correzioni del **Task 6 bis** sono fatte e verificate ma **non ancora committate** (attesa conferma del messaggio e del push). Poi Task 7.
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
- **Task 6 bis, correzioni (decise dall'utente, NON committate):** (a) prefisso mai verso aree/pagina regionale,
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
- **Messaggio proposto:** `task 6 bis: correzioni nomi, al coperto e mesi` (in attesa dell'ok dell'utente; poi push?).
- **Prossimo:** commit 6 bis → Task 7 (embedding, con latenza e token veri; prima elenco descritto dei modelli).

## 6b. Promemoria per dopo il RAG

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

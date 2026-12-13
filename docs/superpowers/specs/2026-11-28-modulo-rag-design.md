# Modulo RAG — design

Data: 2026-11-28 · Stato: rivista dal builder check, in attesa dell'approvazione dell'utente · Autore della parte:
ruolo "Documenti e retrieval"

## 1. Scopo e perché

Il modulo RAG fornisce all'agente di viaggio per il Friuli Venezia Giulia (traccia B del progetto finale) lo strumento
`cerca_luoghi`: dato un testo e alcuni filtri, restituisce i passaggi di Wikivoyage in italiano più pertinenti, ognuno
con la sua fonte (località, sezione, URL) e le coordinate.

Conta per due motivi:
- **Requisiti della consegna** (`PF_ARTI_Assistente_agentico_con_recupero_doc.pdf`, §1.1 e §3): chunk con metadati
  in un database vettoriale, filtri per località e sezione, fonte citata e presente nei risultati, errori espliciti
  per "nessun risultato" e "località non coperta", ingestion riproducibile dal README.
- **Presentazione:** chi ha questo ruolo deve saper motivare ogni scelta (chunking, embedding, retrieval) con le
  alternative scartate e con misure. Per questo il modulo include un banco di prova che confronta le varianti.

## 2. Obiettivi, non-obiettivi, anti-obiettivi

**Obiettivi**
1. Corpus completo e riproducibile delle località FVG da un dump fisso di Wikivoyage.
2. `cerca_luoghi` con filtri per località (con alias e quartieri), sezione, vicinanza geografica, mese, al coperto.
3. Risultati che bastano al revisore dell'agente per verificare le citazioni con un confronto esatto sull'`id`.
4. Banco di prova che misura recall@k, MRR e latenza sulla griglia chunking × embedding × strategia di retrieval,
   usando il set di domande approvato.
5. Tutto avviabile con `docker compose up` insieme al resto del sistema; ingestion lanciabile con un comando.

**Non-obiettivi**
- Calcolare distanze in km da mostrare all'utente: è compito del tool `distanza` (altro membro).
- Meteo, interfaccia web, database delle conversazioni, grafo dell'agente: altri ruoli.
- Aggiornamento continuo del corpus dall'API di Wikivoyage: si usa un dump fisso.
- Date precise degli eventi: Wikivoyage riporta al massimo il mese.

**Anti-obiettivi** (cose che renderebbero il lavoro un fallimento anche se "funziona")
- Restituire passaggi senza fonte verificabile, o fonti che l'agente possa citare senza averle ricevute.
- Inventare dati assenti dalla fonte (orari, prezzi, telefoni, coordinate presentate come esatte).
- Rispondere con passaggi di altre località quando la località chiesta non è nel corpus.
- Scegliere la configurazione finale senza numeri che la giustifichino.
- Dipendere dagli altri tool per funzionare: il modulo deve funzionare da solo.

## 3. Vincoli

- **Hardware:** portatile i7-1355U, 47,7 GB RAM, nessuna GPU NVIDIA. Embedding e reranking girano su CPU.
- **Tempo:** risposta completa dell'agente entro **10 s** (valore iniziale, da ritarare con i test attesa/precisione);
  la quota del retrieval va misurata dentro questo budget.
- **Consegna:** 16 dicembre 2026, repo Git, `docker compose up` su macchina pulita.
- **LLM:** locale via LM Studio (API compatibile OpenAI). Il modulo RAG non deve dipendere da LM Studio per funzionare
  (vedi §6.2 sulla scelta del runtime degli embedding).
- **Licenza:** CC BY-SA; ogni risultato porta l'URL della pagina; il README cita la fonte.
- **Principio di autonomia (deciso):** ogni tool funziona da solo; i collegamenti tra tool sono miglioramenti successivi.

## 4. Corpus (deciso)

- **Fonte:** `itwikivoyage-20261101-pages-articles.xml.bz2` (13.891 articoli, 2.512 redirect), salvato in `data/raw/`.
- **Inclusione:** pagine del namespace principale, non redirect, che
  (a) dichiarano il FVG nel quickbar (`Regione = [[Friuli-Venezia Giulia]]`) o nel footer (`Regione nazionale* =
  Friuli-Venezia Giulia`), **oppure**
  (b) hanno coordinate dentro il **poligono reale** del FVG e non dichiarano un'altra regione o stato.
  Più la pagina regionale `Friuli-Venezia Giulia`. Dalla ricognizione: 132–134 pagine con (a); la (b) recupera casi
  come Collio, le pagine "Stazione di …", Pozze smeraldine.
- **Esclusi:** Dolomiti, Val Visdende (pagine miste; da rivedere se creano problemi).
- **Quartieri di Trieste** (Centro di Trieste, Periferia nord, Periferia est, Opicina, Prosecco, Contovello, …) sono
  località a sé ma collegate a Trieste: un filtro `localita = Trieste` li include. Motivo misurato: la pagina
  "Trieste" ha "Cosa vedere" quasi vuoto, i musei sono in "Centro di Trieste" e Miramare in "Periferia nord".
- **Alias:** dai 2.512 redirect che puntano a pagine del corpus (Trst, Lignano, Magredi, …) più nomi locali; servono
  a normalizzare `localita` e `vicino_a`. Anche il titolo senza disambiguazione ("Grado" → "Grado (Italia)").
- **Elenco delle località** (≥ 20) generato dal corpus finale e scritto nel README.

## 5. Pulizia, chunk e metadati (deciso)

### 5.1 Pulizia
Wikitext → testo: via commenti HTML, template di servizio, immagini, gallerie; link resi come testo; sezioni vuote
tolte. Le sezioni hanno i nomi di Wikivoyage ("Cosa vedere", non "Da vedere").

### 5.2 Due tipi di chunk
- **Scheda** (template `see`, `do`, `eat`, `drink`, `sleep`, `buy`, `go`, `listing`): un chunk per scheda, intera.
  Testo indicizzato composto dai campi: `Località › Sezione › Sottosezione` + nome + alt + descrizione + indirizzo
  + orari + prezzo (quelli presenti). Le schede povere (solo nome) si tengono tutte.
  - Coordinate proprie se presenti; altrimenti quelle della località con `coordinate_approssimative = true` (≈38% delle
    schede).
  - `info`: solo i campi presenti nella fonte (orari, prezzo, telefono, sito, email, indirizzo).
- **Testo libero:** il resto della sezione. Base **~250 token (≈900 caratteri)**, taglio su paragrafo e poi su
  frase, **overlap 15%**, intestazione `Località › Sezione › Sottosezione` in testa a ogni chunk, mai a cavallo tra
  due sezioni. Coordinate della località.

### 5.3 Dedup delle schede
Stessa scheda = nome normalizzato uguale **e** coordinate entro ~100 m. Si tiene una copia con `citata_in` (le altre
pagine). Mai dedup solo per nome ("Castello": 15 schede, 10 posizioni diverse). Caso noto: i 3 aeroporti copiati in
~57 pagine ciascuno. Schede senza coordinate proprie: dedup solo se nome uguale **e** stessa località.

**Copia tenuta e filtri** (scelta mia, dopo il builder check): si tiene la copia della pagina la cui località è più
vicina alle coordinate della scheda (a parità, la prima nell'ordine del dump); `localita`, `id` e `url` sono quelli
di quella copia. Il filtro per località confronta **sia `localita` sia `citata_in`** (campo multivalore nel payload):
così con `localita = Aquileia, sezione = Come arrivare` l'aeroporto esce anche se la copia tenuta è altrove.

### 5.4 Metadati per chunk
`id`, `tipo` (scheda | testo), `nome` (schede), `localita`, `localita_madre` (es. Trieste per i quartieri),
`sezione`, `sottosezione`, `url`, `lat`, `lon`, `coordinate_approssimative`, `mesi` (eventi), `al_coperto`
(schede), `info`, `citata_in`, `testo`.

- **`id`** stabile e leggibile: `<Località>#<Sezione>#<n>` con spazi → `_` (es. `Cividale_del_Friuli#Cosa_vedere#3`).
  Deve restare uguale tra due ingestion dello stesso dump con la stessa configurazione.
- **`mesi`** (eventi): ricavati dal campo `orari` o dal testo ("luglio", "seconda metà di agosto", "tra giugno e
  luglio" → [6, 7]). Gli eventi della pagina regionale sono attribuiti al paese che nominano **solo se quel paese è
  nel corpus** (`localita` = paese, `url` = pagina regionale, campo `fonte_pagina` = Friuli-Venezia Giulia). Se il
  paese non ha pagina (Cormons, Tarcento, Codroipo, Osoppo) il chunk resta della pagina regionale con un campo
  `luoghi_citati`: le località coperte sono **solo quelle con una pagina** (scelta mia; coerente con q21).
  **Aggiornamento 2026-11-30 (deciso dall'utente):** per i paesi citati senza pagina si usa un elenco statico dei
  comuni FVG (`rag/dati/comuni_fvg.json`, da OpenStreetMap, ODbL, scaricato una volta e versionato) con coordinate e
  sigla di provincia (UD/PN/GO/TS). L'evento resta della pagina regionale (`localita` vuota, filtro per nome invariato)
  ma: (1) prende le coordinate vere del paese, con `coordinate_approssimative = false`, così `vicino_a` lo trova;
  (2) riceve un dettaglio di posizione aggiunto al testo, es. "Osoppo (UD), a 25 km da Udine, a 3 km da Trasaghis" (capoluogo della provincia + località del corpus più vicina, distanze in linea d'aria arrotondate al km).
  Lo stesso file è proposto al gruppo come fonte comune per il tool `distanza`, così i due componenti danno le stesse
  coordinate. I prefissi accorciati dei nomi di luogo si confrontano solo con titoli esatti e alias.
- **`localita_madre`** (scelta mia): regola generale, non un elenco fisso. Una pagina è figlia se è un distretto o una
  frazione dichiarata di un'altra pagina del corpus (intro "è un distretto/una frazione di X" o footer con il livello
  inferiore della gerarchia). Le **aree** (Carso triestino, Collio, Carnia…) non sono madri dei paesi che contengono:
  per le aree si usa `vicino_a`. Il filtro `localita = X` include X e le sue figlie.
- **`al_coperto`** (deciso): sì / no / non so per ogni scheda, dal tipo di luogo (museo, chiesa, teatro → sì; parco,
  sentiero, lago, spiaggia → no; altrimenti non so). Motivo: la pioggia è nell'esempio ufficiale e in 2 delle 4
  domande dell'utente, ma Wikivoyage non segna cosa è al chiuso.

## 6. Indicizzazione e retrieval (deciso)

### 6.1 Database vettoriale
**Qdrant** in container: filtro `geo_radius` nativo, vettori dense e sparse nella stessa collezione, filtri sui
payload. Una collezione per ogni configurazione della griglia di test.

### 6.2 Embedding
- **Base: bge-m3** (dense + sparse dallo stesso modello), eseguito **in container** su CPU, così il modulo non
  dipende da LM Studio.
- **Varianti da confrontare:** multilingual-e5, Qwen3-Embedding-0.6B, EmbeddingGemma-300m, MiniLM (base debole).
  Il chunk da 1000 token si prova solo con modelli a contesto lungo.

### 6.3 Pipeline di `cerca_luoghi`
1. **Validazione e normalizzazione** dei parametri (alias, maiuscole, refusi lievi sulla località).
2. **Filtri:** località (con quartieri), sezione, `vicino_a` + `raggio_km` (geo_radius sulle coordinate della
   località, prese dal corpus), mese, al coperto.
3. **Ricerca ibrida** dense + sparse (bge-m3), fusione dei punteggi.
4. **Reranking** dei primi ~20 con un cross-encoder (es. bge-reranker-v2-m3).
5. **Soglia** sul punteggio: sotto soglia → `nessun_risultato`.
6. Restituzione dei primi `k`.

## 7. Interfaccia di `cerca_luoghi` (decisa, da confermare col gruppo)

Formato completo nel README (§ Strumenti MCP). In sintesi:

- **Parametri:** `query` (obbligatorio); `localita`, `sezione` (elenco chiuso), `vicino_a`, `raggio_km` (default 10),
  `mese` (1–12), `k` (automatico, 1 o 3, se non passato; 1–20 se passato: spec §13.2, §13.5).
- **Risultato:** `{"risultati": [ {id, tipo, nome, testo, localita, sezione, sottosezione, url, punteggio, lat, lon,
  coordinate_approssimative, info, citata_in} ]}`.
- **Errori** come risposta strutturata `{errore, messaggio, suggerimenti?}`: `localita_non_coperta` (con nomi simili),
  `nessun_risultato`, `sezione_non_valida` (con l'elenco; *tolto al Task 10.8, §15.14: la sezione è una preferenza*), `parametri_non_validi`.
- **Citazioni:** l'agente cita per `id`; il revisore del grafo (START → router → agente → revisore → END) verifica
  che ogni `id` citato sia tra i risultati del turno.
- **Distinzione da rispettare:** località presente ma informazione assente (es. "ristoranti a Pordenone", la pagina
  non ha "Dove mangiare") → `nessun_risultato`, non `localita_non_coperta`.

## 8. Valutazione (decisa)

- **Set:** `valutazione/domande.yaml`, 53 domande approvate dall'utente. Ogni domanda ha filtri attesi, esito atteso,
  passaggi `attesi` (recall) e `accettabili` (precisione), descritti come località + sezione + scheda o frase, quindi
  validi per qualsiasi chunking. q31 usa un criterio geometrico. Verifica sul corpus: `esplorazione/verifica_domande.py`.
- **Livello retrieval** (domande con `livello` retrieval o entrambi): recall@k (k = 5, 10), MRR, latenza
  (mediana e p95), precisione su attesi ∪ accettabili. Esiti speciali: le domande con `localita_non_coperta` /
  `nessun_risultato` contano come corrette solo se il tool restituisce quell'errore.
- **Query:** in una variante la domanda grezza dell'utente (caso peggiore), nell'altra anche i `filtri` indicati.
  `cerca_luoghi` **non** estrae la località dal testo della query: è l'agente che la passa come filtro. Per questo
  (scelta mia) le domande con esito `localita_non_coperta` si valutano solo nella variante con filtri; quelle con
  esito `chiarimento` e `fuori_ambito` (q24, q25, q44) e le `e2e` non entrano nel livello retrieval: valgono solo
  per la risposta completa, dove decide l'agente.
- **Griglia:** chunk 150 / 250 / 350 / 700 / 1000 token, con e senza overlap × modelli di embedding (§6.2) ×
  strategie (solo dense, solo sparse, ibrida, ibrida + reranking) × `al_coperto` come filtro vs solo semantica.
  Non serve il prodotto cartesiano completo: si fissa una dimensione alla volta partendo dalla base.
- **Regola di scelta della configurazione finale** (decisa dall'utente): tetto di **2 s al p95** per una chiamata a
  `cerca_luoghi` (all'LLM restano ~8 s dei 10); tra le configurazioni sotto il tetto vince la **recall@5 più alta**,
  a parità decide l'**MRR**. Le varianti sopra il tetto si riportano comunque nella tabella, come confronto.
- **Livello risposta completa:** le domande con `caso` compilano la tabella dei casi di prova della consegna (§6.2 del
  PDF) a sistema integrato. Il modulo RAG fornisce le domande e i passaggi attesi; lo strumento che le esegue contro
  l'agente è lavoro di gruppo e **non** fa parte di questo piano (scelta mia).
- **Uscite:** tabella dei risultati salvata nel repo, usata nel rapporto di valutazione e in presentazione.

## 8b. Riproducibilità su macchina pulita (decisa dall'utente)

- **Dump:** il file fisso del 01-11-2026 si scarica da un archivio dei dump vecchi (archive.org o mirror Wikimedia),
  con URL fisso e checksum scritti nel README e nello script di download. `latest` solo come ripiego dichiarato:
  cambia il corpus e quindi gli `id`.
- **Modelli** (bge-m3, reranker): scaricati al primo avvio e conservati in un **volume Docker**; immagini leggere.
- **Ingestion:** **comando separato** documentato nel README (download dump → filtro → pulizia → chunking → embedding
  → indicizzazione in Qdrant, su un volume). `docker compose up` avvia i servizi; se l'indice manca, `cerca_luoghi`
  risponde con un errore chiaro che rimanda al comando di ingestion.

## 9. Lasciato a chi costruisce

- Linguaggio e librerie (Python è l'ipotesi naturale), struttura delle cartelle, nomi dei moduli.
- Parser del wikitext (libreria o regex), tokenizzatore usato per misurare i token.
- Metodo di fusione dense/sparse (es. RRF) e valore iniziale della soglia, purché misurati sul set.
- Regole precise di `al_coperto` e di estrazione dei mesi, purché documentate e verificate su campioni.
- Come si espone il modulo all'agente nel dettaglio (vedi §10).

## 10. Questioni aperte

- **Chi espone `cerca_luoghi` via MCP:** un server MCP del modulo RAG oppure il server MCP dell'agente che importa il
  modulo. Da concordare col membro "Agente e strumenti".
- **`al_coperto` come parametro di `cerca_luoghi`** (scelta mia): si aggiunge subito come parametro **facoltativo**
  (`sì` | `no`; assente = nessun filtro). È retrocompatibile: chi non lo usa non vede differenze. Va segnalato al
  gruppo insieme al resto del formato.
- **Formato dei messaggi interfaccia ↔ agente:** di competenza del gruppo, non di questo modulo.

## 11. Aggiornamento 2026-11-30 (decisioni dell'utente dopo il Task 6)

- **Misure per ogni fase:** oltre al banco di prova finale, ogni task ha una misura di qualità. Per i Task 1–6, fatte
  a ritroso in `valutazione/misure_pipeline.py` → `valutazione/risultati/misure_pipeline.md`: integrità del dump;
  schede estratte / schede presenti nel testo grezzo; copertura delle località del set e riconoscimento di ~30
  varianti di nomi; precisione di `al_coperto` e dei mesi su un campione etichettato a mano (approvato dall'utente);
  passaggi attesi del set rimasti interi dopo il chunking (anche per 150/350/700/1000); doppioni rimasti e "quasi
  doppioni" (nomi simili entro 100 m) dopo il dedup. Dal Task 7 in poi ogni task porta la sua misura.
- **Latenza** di embedding e reranking misurata già al Task 7 (non solo nel Task 13).
- **Misura anticipata** sulle 53 domande con la configurazione base subito dopo il Task 9; lì si tara anche la
  **soglia** di `nessun_risultato` (domande senza risposta vs con risposta), ritarata per configurazione nel Task 13.
- **Varianti in più nella griglia:** (a) *località di riserva*: se l'agente non passa `localita`, `cerca_luoghi`
  cerca nella domanda i nomi esatti delle località del corpus e li usa come filtro; (b) `al_coperto` "sì + non so"
  (esclude solo i "no", i "sì" davanti) accanto a filtro "sì" e solo semantica.
- **Chunk di testo corti** (mediana 30 parole) lasciati così; si correggono solo se la griglia mostra un peggioramento.
- **Limiti noti** e **scelte tecniche con motivazioni** documentati nel README, aggiornati a ogni nuova scelta.

## 12. Task 7: embedding e reranker (APPROVATA dall'utente 2026-12-01)

### 12.1 Decisioni dell'utente (2026-12-01)
- **Modello di default: bge-m3**, usato per tutto lo sviluppo (Task 7–11).
- **Ordine dei test dopo il RAG base:** prima gli altri modelli con chunk fissi a 250. Si parte da **EmbeddingGemma-300m**,
  confrontato subito con **paraphrase-multilingual-MiniLM-L12-v2** (base debole), poi multilingual-e5-large e
  Qwen3-Embedding-0.6B. Poi le lunghezze dei chunk. **Se i tempi lo permettono si prova il prodotto completo
  modello × lunghezza** (questo modifica §8 "non serve il prodotto cartesiano completo").
- **Chunk a 250:** non si rifà il chunking adesso. Al Task 7 si misurano i **token veri** di bge-m3 e le altre lunghezze
  arrivano solo nella fase di test.
- **Download:** circa 4,6 GB (bge-m3 + reranker) accettati. I modelli verranno riusati in un progetto aziendale futuro.

### 12.2 Cosa si costruisce
- `rag/src/rag_fvg/embedding.py` con l'interfaccia del piano (Task 7): `Vettori`, protocollo `Embedder`
  (`codifica_documenti`, `codifica_query`, `conta_token`, `nome`, `dim`, `max_token`, `ha_sparse`), protocollo
  `Reranker` (`punteggi` in 0–1), `EmbedderFinto` e `RerankerFinto` per i test veloci, `BgeM3`, `BgeReranker` e
  `crea_embedder` (per ora solo i nomi `"finto"` e `"bge-m3"`).
- **bge-m3:** FlagEmbedding, fp32 su CPU (`use_fp16=False`), vettore denso da 1024 **normalizzato** (coseno) e sparso
  come `{id_token: peso}`, il formato che Qdrant accetta direttamente al Task 8. Il troncamento è al limite del modello e il
  numero di chunk troncati va nella misura (atteso 0).
- **Reranker:** bge-reranker-v2-m3 con `normalize=True` (punteggi 0–1, servono per la soglia di `nessun_risultato`).
- **Download solo dei file necessari** (niente copia ONNX né altri formati), nella cartella di `RAG_CARTELLA_MODELLI`.
  **Approvato:** cartella condivisa fuori dal progetto, `C:\Users\EliaMezzasalma\modelli_hf`, così il progetto aziendale
  la riusa. Il default nel codice resta `data/modelli`; il percorso si imposta con la variabile d'ambiente. Nel container resta il volume Docker (§8b).
- **Cache dei vettori (scelta mia):** i vettori dei chunk si salvano su disco in `data/rag/`, legati a modello + `id` del
  chunk + hash del testo. Così il Task 8 e la griglia non ricodificano tutto a ogni prova.

### 12.3 Misure del Task 7 (→ `valutazione/risultati/misure_embedding.md`)
1. **Token veri bge-m3** sui 3.367 chunk: min / mediana / p90 / p95 / max, separati tra schede e testo libero, e
   rapporto token/parole. Dice quanti token veri sono i "250" contati a parole.
2. **Latenza della query** (denso + sparso) sulle 53 domande, dopo un riscaldamento: mediana e p95.
3. **Latenza del reranking di 20 candidati** per domanda: mediana e p95.
4. **Ingestion:** tempo totale per codificare tutti i chunk, chunk/s, picco di RAM.
5. **Bilancio rispetto al tetto di 2 s al p95** (§8): query + reranking + stima per Qdrant. Se si supera, si riporta e
   si propongono rimedi (meno candidati, quantizzazione/ONNX) da decidere con l'utente. Non si cambia nulla da soli.
6. **Anteprima di qualità (approvata):** recall@5/10 e MRR **solo densi**, calcolati in memoria su tutti i
   chunk (senza Qdrant né filtri), riusando la mappa passaggi attesi → chunk delle misure del Task 5. Più una variante
   denso + reranking dei primi 20. È un primo numero di riferimento, da non confondere con i risultati della griglia.
- Test: veloci con i finti; lenti (`-m lento`) con i modelli veri, come nel piano (dimensione 1024, sparso non vuoto,
  semantica minima "piove" → museo > spiaggia, reranker che ordina).

### 12.4 Esito delle misure e decisione sul reranking (decisa dall'utente 2026-12-01)
- **Misure** (portatile in uso, un giro, indicative): reranking con cross-encoder (bge-reranker-v2-m3, fp32, CPU) di 20
  candidati mediana 35,5 s e p95 74,5 s con FlagReranker. Le cause sono tre:
  - il padding dei batch (la latenza correla 0,87 con i token calcolati col riempimento e 0,53 con i token reali);
  - un forward di prova sul primo batch, pagato due volte;
  - un throughput di circa 190 token/s.

  Con il calcolo a mano (ordinato, batch piccolo) gli stessi punteggi richiedono, al p95: 3,0 s (5×256), 10,7 s
  (20×256), 16,3 s (20×1024). **Nessuna combinazione sta sotto i 2 s.** Qualità (43 domande, senza filtri):

  | strategia | recall@5 | recall@10 | MRR |
  |---|---|---|---|
  | solo denso | 0,589 | 0,655 | 0,532 |
  | top-20 + rerank a 256 | 0,597 | 0,686 | 0,526 |
  | top-20 + rerank a 1024 | 0,620 | 0,698 | 0,554 |

  Dettagli in `valutazione/risultati/misure_embedding.md` e `misure_reranker.md`.
- **Decisione:**
  - **(A) di default niente reranking:** la ricerca ibrida denso + sparso con RRF fa da ordinamento finale; la soglia
    di `nessun_risultato` si tara sui punteggi della ricerca. Il reranker resta nel codice (`BgeReranker`), attivabile
    ma spento di default; nel Task 9 `Motore` accetta già `reranker=None`.
  - **(B) al Task 8 si misura il reranking late interaction ColBERT di bge-m3** (multi-vettore per token, calcolato in
    ingestion; in Qdrant un terzo vettore nominato multivector). Si confronta con A sulle domande del set, con e senza
    filtri.
  - Il cross-encoder resta come riferimento di qualità nella griglia.
- **Aggiunte dell'utente (2026-12-01):**
  - **Calcolo veloce del reranker nel Task 7:** `BgeReranker` calcola i punteggi a mano, con le coppie tokenizzate come
    FlagReranker (`only_second`, `max_length`), ordinate per lunghezza, in batch piccoli, senza il forward di prova, con
    la sigmoide. I punteggi sono identici a FlagReranker (verificato con un test lento) e il tempo scende di 3–6 volte.
  - **Reranker nella griglia, strada b (per ora):** reranker su ogni lunghezza dei chunk con bge-m3 (5 prove), più sulle
    3 configurazioni migliori della griglia senza reranker. **Più avanti va applicata anche la strada a**: reranker su
    tutte le combinazioni modello × lunghezza, circa 3–4 h.
  - **Lunghezza dei chunk:** si sceglie più avanti cercando un bilancio tra velocità e precisione della risposta.

### 12.5 Fuori dal Task 7
- Altri modelli (Task 12), indice Qdrant (Task 8), fusione dense/sparse (Task 8–9).

## 13. Task 8: indice Qdrant, ColBERT, quanti risultati (approvata 2026-12-06; esiti in §13.9)

### 13.1 Perché
Le prove a mano (schede 5 e 6: 15/15) mostrano che la risposta giusta di solito c'è, ma l'ordine non sempre: in
"vorrei mangiare a cividal" i posti 3–5 sono Come arrivare e Cenni storici con punteggio 0,80 e la coda non li taglia.
L'utente vuole che **il primo risultato sia sempre quello giusto** e che i fuori tema spariscano. Base di partenza
(`valutazione/risultati/misure_ricerca.md`, configurazione "finale"): R@1 **0,581** (ufficiale, domanda grezza), **0,628**
(ufficiale, con i filtri), 0,929 (bozza 2), 0,871 (bozza 2 con refusi), 0,964 (conversazioni); tempo p95 0,43 s.

### 13.2 Decisioni dell'utente (2026-12-06)
- **Obiettivo:** il passaggio giusto al **primo posto**. La misura principale del Task 8 (e poi della griglia, §8)
  diventa **R@1**; recall@k e MRR restano come misure secondarie.
- **Quanti risultati (k automatico):** `cerca_luoghi` restituisce
  - **1** se la domanda chiede **una cosa precisa e già nominata** (un orario, un prezzo, come arrivare, un luogo
    per nome: "orari del museo archeologico di Aquileia", "quanto costa la telecabina del Lussari");
  - **3** se chiede **di scegliere in una categoria** (dove mangiare, cosa vedere, dove dormire, eventi, "qualche…",
    plurali): "vorrei mangiare a cividal" e "dimmi qualche ristorante" → 3;
  - nei **casi dubbi 3**.
  Per ora **lo decide il RAG** leggendo la domanda (il lavoro del collega sull'agente non c'è ancora); più avanti
  potrà deciderlo l'agente passando `k`. Il k = 5 di default sparisce.
- **Taglio della coda più severo:** i fuori tema escono anche se restano meno di k risultati (meglio 2 giusti che 3
  con uno sbagliato). La soglia di `nessun_risultato` **resta permissiva** come deciso il 2026-12-01 (al massimo 1–2
  domande con risposta respinte).
- **Ordinamento:** si parte dalla **somma pesata** attuale (coseno + 0,3 lessicale + 0,2 parole importanti + preferenze).
  DBSF e RRF **non** sono nel Task 8: test successivi, se serviranno.
- **ColBERT di bge-m3 nel Task 8:** si integra e si misura come riordino (§13.4).
- **Memoria della conversazione:** resta dell'agente (deciso 2026-12-05, `cosa_mi_serve(agente_e_tool).md` §3).
  **Al Task 11** la descrizione MCP di `cerca_luoghi` dirà esplicitamente di passare sempre la località di cui si sta
  parlando, anche se l'utente non la ripete, e di riscrivere la domanda in forma autonoma.

### 13.3 Indice Qdrant
- `rag/src/rag_fvg/indice.py`: `IndiceQdrant` prende il posto di `IndiceMemoria` dietro **la stessa interfaccia usata da
  `Motore`**; `IndiceMemoria` resta per i test veloci e come riferimento. **Criterio di accettazione:** con ColBERT spento,
  `IndiceQdrant` dà **gli stessi risultati** (stesso ordine, punteggi uguali a meno di 1e-4) di `IndiceMemoria` su tutti i
  gruppi di `misure_ricerca.py` e sulle schede 5 e 6; ogni differenza va spiegata prima di procedere.
- Collezione con tre vettori nominati: `dense` (1024, coseno), `sparse` (pesi lessicali bge-m3), `colbert`
  (multivettore, confronto MaxSim). Payload = metadati del chunk; indici payload su località (incluse `citata_in` e
  località madre), sezione, mesi, `al_coperto`, posizione (geo). Point id = UUID5 dell'`id` del chunk.
- **Ricerca esatta** (scelta mia): niente indice approssimato (HNSW) o ricerca con `exact=True`; con ~3.400 chunk è
  veloce comunque e non si perdono risultati per strada. Per `colbert` nessun HNSW (serve solo a riordinare).
- **Due forme** (scelta mia): **incorporato** (`QdrantClient(path=...)` in `data/rag/qdrant/`) per sviluppo, misure e
  griglia; **server** nel docker compose al Task 11. Stesso codice, cambia solo l'indirizzo (variabile d'ambiente).
  Test veloci con `QdrantClient(":memory:")` e `EmbedderFinto`.
- **Ruolo di Qdrant (scelta mia, dopo il builder check):** Qdrant fa **filtri e somiglianze** (denso, sparso, ColBERT);
  `Motore` continua a caricare corpus e chunk dai file prodotti dall'ingestion (`cache_corpus`, nel container lo stesso
  volume dell'indice) e tiene correttore, `ParoleEsatte`, citazioni, ricchezza, preferenze, elenchi, doppioni e tipi
  ripetuti. Qdrant restituisce i punteggi di **tutti** i chunk che passano i filtri (sono al massimo poche centinaia per
  località; senza filtri ~3.400, va misurato il tempo), così le preferenze forti (`pref_data` = 3,0) possono ancora
  promuovere un chunk e l'equivalenza con `IndiceMemoria` regge. Se il tempo senza filtri supera il tetto, si passa ai
  primi N candidati e si riporta la differenza. Il payload completo resta comunque in Qdrant (consultabile, utile al
  Task 11). Il tetto è di 2 s al p95 (§8).
- **Ingestion:** i vettori `dense` e `sparse` si riusano dalla cache del Task 7 (`data/rag/vettori_bge-m3.npz`); i
  vettori `colbert` si calcolano una volta (bge-m3 con `return_colbert_vecs=True`, `colbert_linear.pt` è già scaricato)
  e si mettono in una cache a parte, con lo stesso criterio (modello + id + hash del testo).

### 13.4 ColBERT come riordino
- Si applica ai **primi N candidati** della somma pesata (N da misurare: 10, 20, 50) e mai alle domande respinte dalla
  soglia: la soglia di `nessun_risultato` resta sui punteggi attuali (scelta mia: non si ritara la soglia due volte).
- Varianti da misurare: **(a)** ordine solo per punteggio ColBERT tra gli N; **(b)** somma pesata + w × ColBERT
  (w = 0,3 / 0,5 / 1,0); nessun ColBERT come riferimento. Negli elenchi generici (`elenco`, ordinati per descrizione e
  citazioni) ColBERT si misura a parte: lì l'ordine oggi non dipende dalla somiglianza.
- **Costi da misurare:** tempo di calcolo dei multivettori in ingestion, spazio su disco e RAM (stima mia: 0,5–1 GB in
  fp32 per ~3.400 chunk; se troppo, float16 o quantizzazione di Qdrant), tempo aggiunto per ricerca (mediana, p95).
- **Punteggio (scelta mia):** coda e campo `punteggio` si calcolano sul punteggio che **ordina** davvero: nella variante
  (b) la somma con ColBERT, nella (a) il punteggio ColBERT con una sua coda tarata a parte. La soglia di
  `nessun_risultato` invece resta sulla somma pesata senza ColBERT.
- Si accende di default solo se migliora R@1 senza peggiorare negative/respinte e restando sotto i 2 s al p95;
  altrimenti resta nel codice spento, come il cross-encoder. La decisione è dell'utente sui numeri.

### 13.5 Quanti risultati e taglio della coda
- `analizza_domanda` aggiunge all'`Analisi` il campo `quanti` (1 o 3) secondo §13.2, con le regole costruite sui segnali
  che l'analisi ha già (`generica`, `sezione`, `ATTRIBUTI`, nomi di schede nella domanda, plurali, "qualche/alcuni/dei").
  Domande in inglese/tedesco e scritte male: nel dubbio 3.
- `cerca_luoghi(k=None)`: `None` = automatico; un `k` passato esplicitamente **vince** (scelta mia: così il passaggio
  all'agente non tocca il RAG). Limiti di `k` invariati (1–20).
- **Etichette per misurarlo (scelta mia):** ogni domanda dei set (ufficiale, bozza 2, schede 5 e 6, conversazioni)
  riceve `quanti: 1|3` scritto da me e **approvato dall'utente** prima delle misure, come per i campioni del Task 6.
  Misura: accuratezza della regola su queste etichette.
- **Coda:** prima si fa la **diagnosi** di "vorrei mangiare a cividal" (perché non è un elenco della sezione Dove
  mangiare? perché la coda di 0,2 non taglia?), poi una regola generale. Vietato correggere i singoli casi a mano. Nuova
  misura **"fuori tema mostrati"**: per le domande con k = 3, risultati mostrati la cui sezione non è fra quelle dei
  passaggi attesi (scelta mia; i passaggi attesi non sono esaustivi, quindi si guarda la sezione, non il passaggio).

### 13.6 Misure del Task 8 (→ `valutazione/risultati/misure_indice.md`)
Estensione di `misure_ricerca.py`, stessi gruppi più schede 5 e 6, per ogni configurazione: memoria (attuale) /
Qdrant / Qdrant + ColBERT (varianti §13.4), con k automatico. Colonne: R@1, MRR, colpite, negative, respinte,
risultati medi, fuori tema mostrati, accuratezza di `quanti`, tempo mediana e p95. In più: ingestion (tempo, RAM,
disco) con e senza ColBERT. **Due letture (scelta mia, dopo il builder check):** con **k = 5 fisso** per confrontarsi con
le misure di oggi (colpite, recall@5: le schede 5 e 6 devono restare 15/15 e 5/5 con `sistema_rag.py --scheda`, criterio
di non regressione) e con **k automatico**, che è il comportamento nuovo: lì una riga della scheda è giusta solo se il
passaggio atteso è fra i risultati mostrati (con k = 1, solo se è primo). Il punteggio delle schede col k automatico
è l'obiettivo del Task 8, non una condizione per chiuderlo.

### 13.7 Quando una variante vince (decisi dall'utente 2026-12-06, dopo il builder check)
- **Scelta:** vince la variante (ColBERT, N, peso, taglio della coda) con **R@1 più alto sulle 43 domande ufficiali con
  risposta**; poi va **confermata sui refusi** (bozza 2 con refusi, requisito "domande scritte male"): lì R@1 **non deve
  scendere** rispetto a oggi (0,871).
- **Respinte:** le domande con risposta finite in `nessun_risultato` **non devono aumentare in nessun gruppo**.
- **Coda più severa:** accettata al massimo **1 domanda colpita in meno su 43** nell'ufficiale (k = 5 fisso) e
  **nessuna** in meno su refusi e conversazioni; in cambio i fuori tema mostrati devono calare in modo netto.
- A parità di questi criteri si preferisce la variante più veloce (p95) e più semplice (ColBERT spento batte ColBERT
  acceso se i numeri sono uguali).

### 13.8 Fuori dal Task 8
DBSF e RRF (test successivi); cross-encoder (resta spento); altri modelli e lunghezze (Task 12–13); `k` deciso
dall'agente (dopo, col collega); descrizione MCP (Task 11); streaming e tool visibili in UI (§6b dell'handoff). Il piano
del Task 8 (`docs/superpowers/plans/2026-11-28-modulo-rag.md`) va riscritto su questa sezione dopo l'approvazione:
l'interfaccia `Indice.cerca(modo=...)` con RRF lì descritta è superata.

### 13.9 Esiti (2026-12-06)
Misure in `valutazione/risultati/misure_indice.md` (`valutazione/misure_indice.py`; `--finale` rifà solo la sezione 8.7),
`misure_ricerca.md`, `misure_colbert_indice.md`, `diagnosi_coda.md`. Niente committato. Decisioni dell'utente del 2026-12-06 in
fondo.
- **Qdrant (§13.3):** `IndiceQdrant` dà **0 differenze** da `IndiceMemoria` su 542 ricerche (8 gruppi, scarto dei punteggi
  ≤ 1,2e-7), anche con la coda 0,1. Ricerca senza filtri, vettori già calcolati: incorporato mediana 0,07 s, p95 0,23 s (memoria
  0,003 / 0,07 s; misura 8.3 con k = 5; nella tabella 8.7, con k automatico e un altro run, il p95 è 0,205 s). Codifica della
  domanda: 0,18 s di mediana. Collezione senza ColBERT: 7,7 s, 40 MB.
- **Ingestion:** denso + sparso 14,4 min (Task 7, 5,9 GB di RAM); ColBERT 29,4 min in più (5,15 GiB), cache 543 MiB in float16;
  collezione con ColBERT 46 s e 2,5 GiB su disco.
- **k automatico (§13.5):** accuratezza di `quanti` 132/146 (90,4%). Tutti gli errori sono 1 → 3: nomi nudi di una cosa,
  "rifugio", "sagra ... quando?", domande straniere.
- **Coda:** diagnosi del caso Cividale in `diagnosi_coda.md`. `Parametri.coda` passa da 0,2 a **0,1**: fuori tema mostrati 32 → 23,
  refusi 48 → 33, nessuna colpita persa a k = 5, R@1 invariato. `coda_sezione` provata e lasciata spenta (−6% e perde q34). La coda
  0,05 perde 7 domande (q34, b32 nella bozza 2 e nelle 5 versioni con refusi). Margine stretto, tarata sugli stessi set.
- **Refuso nella prima parola (Task 8.8, 2026-12-07):** "a cividal" → Cividale del Friuli (`domanda._prima_parola_con_refuso`): misure
  e schede invariate, nessuna località nuova nei set, 22 parole giuste e nessuna falsa su 4956 testi con refusi, mai sopra un luogo
  esterno né vicino a uno ("Merano" resta esterno, "maiano" non è Marano). Nuovo gruppo "luogo nel testo con refusi": R@1 0,905 con e
  senza la regola (nessun guadagno misurato). Omonimi esteri (`_omonimo_estero`, `rag/dati/aree_esterne.txt.gz` dal dump): "in Grecia
  ad Arta" → luogo esterno solo se lo Stato o la regione sta accanto al nome (opzione (a) dell'utente: "in Grecia ad Arta", "ad Arta in
  Grecia", "ad Arta, (in) Grecia" e "ad Arta (Grecia)", sempre con lo Stato in chiusura di frase; `; : -` e la virgola prima del nome non legano);
  "vivo in Austria, vorrei andare ad Arta" e "siamo in Carinzia, a Moggio cosa vedere?" restano FVG. Opzione (b) (dopo il commit
  98ea611, prima del Task 9): lo Stato o la regione accanto al nome deve anche contenere un omonimo secondo il dump
  (`rag/dati/contenitori_esterni.txt.gz`: campi Stato/Regione/Territorio del riquadro risaliti fino in cima e righe delle
  disambigue; il dump di it.wikivoyage non ha IsPartOf né breadcrumb). "in Veneto ad Arta", "in Austria ad Arta" e "a Ronchi in
  Slovenia!" restano FVG; "a San Vito in Veneto" resta esterno, perché nel Veneto ci sono davvero dei San Vito. Dopo i test manuali
  della (b): uno Stato che contiene l'omonimo vale anche se la frase continua ("ad Arta in Grecia cosa vedere") e anche senza
  preposizione prima del nome ("Moggio, Lombardia"); "nelle/nei/negli" sono preposizioni di luogo; per un omonimo estero la ricerca
  non restituisce passaggi (quelli che lo nominano parlano della località FVG) e risponde "località non coperta".
- **ColBERT (§13.4):**
  - *Variante a:* R@1 ufficiale 0,581 → 0,512 (grezza) e 0,628 → 0,535 (filtri), quindi peggiora.
  - *Variante b (w 0,3/0,5):* R@1 ufficiale invariato, refusi 0,871 → 0,919/0,924 (da b24, b36 e b15/2). Fa uscire dai primi 5 alcune
    risposte giuste (con w = 0,5: q34, q46, b32 e b17/3): sui refusi −6 colpite a k = 5, sull'ufficiale fino a −2. Le colpite sono informative,
    non un criterio per ColBERT.
  - *w = 1,0* abbassa l'ufficiale.
  - *N = 10/20/50:* R@1 identico ovunque e righe della b identiche; nella a le colpite cambiano di 1–2 (refusi 205 / 204 / 203 per N = 10 / 20 / 50).
  - *Elenchi con ColBERT:* nessun guadagno.
  - *Tempi:* Qdrant incorporato con ColBERT ~1,3 s fissi (p95 2,0–2,2 s, sopra il tetto), perché il client locale calcola il MaxSim su
    tutti i punti prima del filtro (misurato). In memoria il costo è di millesimi, più 0,18 s di codifica della query ColBERT. Che il
    server Qdrant filtri prima del MaxSim è **atteso** dall'architettura, **non misurato**.
- **Scelta §13.7** (criteri per ColBERT: R@1 ufficiale più alto, R@1 dei refusi che non scende, respinte che non aumentano; a parità,
  più veloce e poi più semplice): la variante b (w 0,3/0,5) **rispetta** i criteri ma non alza R@1 ufficiale e perde allo spareggio.
  Vince la configurazione **senza ColBERT** (memoria = Qdrant).
- **Schede 5 e 6** (`sistema_rag.py --scheda`, due letture): con k = 5, 15/15 e 15/15 al primo posto, 5/5 e 5/5 senza risposta;
  con k automatico, 15/15 e 15/15 con l'atteso fra i mostrati.

**Decisioni dell'utente (2026-12-06):**
- **ColBERT resta spento** (`colbert_n = 0`) per ora; più avanti l'utente lo proverà a mano e deciderà con un altro test manuale
  (candidata: b, w = 0,5, N = 10, coda 0,15, MaxSim in memoria o con Qdrant server, non incorporato).
- **Etichette `quanti` approvate** così come sono. Requisito: con più risultati, l'agente li presenta in **un solo messaggio**
  (`cerca_luoghi` restituisce già un unico elenco).
- **Coda 0,1 tenuta**; dopo prove a mano l'utente deciderà se alzarla, abbassarla o tenerla.
- **Proposta "cividal"** (`diagnosi_coda.md` §6) approvata: la implementa un task successivo.

## 14. Task 9: `cerca_luoghi` come prodotto e località scritte male (da approvare, 2026-12-08)

### 14.1 Perché
`cerca_luoghi` esiste già (`rag/src/rag_fvg/ricerca.py`, Task 7–8): validazione, filtri, k automatico, soglia, coda, errori.
Però il `Motore` nasce solo dagli script di misura (`valutazione/cache_corpus.py`), che ricostruiscono corpus e chunk dal dump,
e `apri_indice` ricrea la collezione se non corrisponde. Il server MCP (Task 11) e l'ingestion (Task 10) hanno bisogno di un motore
che parta da **dati salvati**, senza dump e senza ricostruire nulla. Inoltre il sistema deve reggere le **località scritte male**
(requisito dell'utente del 2026-12-02), che oggi si perdono in due casi:
- **filtro dell'agente con refuso:** `localita="cividal"` → `localita_non_coperta` **senza suggerimenti** (`risolvi` e `suggerisci`
  confrontano "cividal" con il nome intero "cividale del friuli"); la regola 8.8 vale solo per il testo della domanda;
- **nomi di una parola sola con refuso** ("Travisio", "Gado", "Ude", "Venzno"): nel gruppo "luogo nel testo con refusi" 40 domande
  su 305 perdono la località (handoff §6b). `difflib` è troppo severo sui nomi corti, la regola delle lettere scambiate copre
  "Gardo" ma non una lettera mancante o in più, la regola 8.8 guarda solo la prima parola dei nomi di più parole.

### 14.2 Decisioni dell'utente (2026-12-08)
- Il Task 9 comprende la **chiusura di prodotto** (dati salvati, costruzione del motore, `indice_mancante`, README), il **refuso nel
  filtro** e i **refusi nei nomi di una parola sola**.
- **Correzione sicura → si cerca subito** nella località corretta e la risposta lo segnala all'agente (campo `localita_intesa`), così
  l'agente può dire "ho inteso Cividale del Friuli". **Correzione incerta → `localita_non_coperta` con suggerimenti** utili.
- I refusi di una parola sono **importanti** per l'utente; le correzioni **false** sono il rischio principale: meglio recuperarne meno
  che correggere un nome giusto in un altro posto.
- Restano dopo: comando di ingestion (Task 10), server MCP con descrizione e Docker (Task 11), modelli × lunghezze dei chunk (Task
  12–13, per ultimi). Modello di embedding e parametri dei chunk restano **parametri di configurazione**.

### 14.3 Dati salvati e costruzione del motore
- `Corpus.salva(percorso)` / `Corpus.da_file(percorso)` → `localita.json`; `salva_chunk(chunks, percorso)` / `carica_chunk(percorso)`
  → `chunks.jsonl` (un chunk per riga, tutti i campi di `Chunk`), in `Impostazioni.cartella_dati`. Ida e ritorno senza perdite:
  `da_file(salva(c))` risolve, suggerisce e trova le figlie come `c`; i chunk riletti sono uguali campo per campo.
- In `localita.json` (o in un file accanto) vanno anche i **parametri con cui è stato fatto l'indice**: modello di embedding, token,
  overlap, nome della collezione, data del dump. Il motore li confronta con la configurazione: se non coincidono → `indice_mancante`
  con un messaggio che dice cosa non torna (es. "indice fatto con bge-m3 / 250 token, configurazione chiede ...").
- `crea_motore(impostazioni) -> Motore`: legge i file, apre Qdrant (server se `RAG_QDRANT_URL`, altrimenti incorporato in
  `RAG_QDRANT_PERCORSO`), carica l'embedder del modello configurato. **Non crea né ricrea mai la collezione** (lo fa solo l'ingestion).
- **Stato "indice mancante":** se mancano i file, la collezione, o la collezione non contiene esattamente quei chunk (stesso
  controllo di `IndiceQdrant.valida`, se non è troppo lento all'avvio: altrimenti controllo del numero di punti più un campione),
  `crea_motore` restituisce comunque un oggetto su cui `cerca_luoghi` risponde
  `{"errore": "indice_mancante", "messaggio": "... esegui l'ingestion: <comando>"}`. Il server deve poter partire lo stesso (Task 11).
- Per provarlo subito, uno script scrive `localita.json` e `chunks.jsonl` dalla cache attuale (`corpus_e_chunk`) e usa la collezione
  Qdrant incorporata già esistente. Dal Task 10 li scriverà l'ingestion.
- Gli script di prova e misura (`esplorazione/sistema_rag.py`, `valutazione/misure_ricerca.py`) restano come sono; `sistema_rag.py`
  può passare a `crea_motore` se i file ci sono (scelta del costruttore).

### 14.4 Località scritte male: una sola regola
Una funzione unica (in `domanda.py` o `corpus.py`, scelta del costruttore) decide se una parola o un gruppo di parole è una
località del corpus scritta male; la usano sia il testo della domanda sia i filtri `localita` e `vicino_a`.
- **Casi coperti:** prima parola di un nome di più parole (regola 8.8, invariata); **nome di una parola sola** con una lettera
  mancante, in più, sbagliata o due vicine scambiate ("gado", "travisio", "venzno"); nel filtro anche il nome intero o
  abbreviato con refuso ("cividal", "cividale del friul").
- **Protezioni (tutte):** la parola non è una parola italiana o comune (`Correttore.italiana`, `COMUNI`); non è un luogo esterno né
  vicina quanto la correzione a un luogo esterno (`luoghi_esterni`, `_esterno_vicino`); **un solo** candidato alla distanza minima
  (due località ugualmente vicine → incerta); distanza massima ammessa più stretta sui nomi corti (il costruttore la sceglie e la
  documenta; "ude" → "udine" sono due lettere su tre). Nel testo vale solo dopo una preposizione di luogo, come oggi.
  Nel filtro la parola è per definizione una località, quindi la protezione "parola italiana" può essere più leggera (scelta
  del costruttore, da misurare).
- **Esito nel filtro:**
  - correzione sicura → ricerca su quella località, risposta `{"risultati": [...], "localita_intesa": "Cividale del Friuli"}`
    (anche `vicino_a_inteso` per `vicino_a`). Il campo c'è **solo** quando il nome passato non era già un nome o alias esatto;
  - correzione incerta → `localita_non_coperta`, `suggerimenti` = i candidati (al massimo 3), messaggio "La località 'X' non è
    nel corpus. Forse: A, B.";
  - luogo esterno (Villaco, Lubiana) → come oggi, `localita_non_coperta` senza suggerimenti.
- **Esito nel testo:** come oggi (la località trovata diventa filtro); nessun campo nuovo nella risposta (scelta mia: l'agente vede
  già la `localita` di ogni risultato).

### 14.5 Misure del Task 9 (→ `valutazione/risultati/misure_prodotto.md`)
1. **Motore da file = motore di oggi:** stesse risposte (id, ordine, punteggi entro 1e-6) sulle ricerche dei gruppi di
   `misure_indice.py` (542). Atteso: 0 differenze **prima** delle regole nuove sui refusi.
2. **Avvio:** tempo di `crea_motore` (file + Qdrant + modello), e tempo di una chiamata a `cerca_luoghi` (mediana e p95) sotto il
   tetto di 2 s.
3. **Refusi nel testo:** nel gruppo "luogo nel testo con refusi" (305) quante domande trovano la località giusta, quante una
   sbagliata, quante nessuna — prima e dopo; R@1 del gruppo prima e dopo. Obiettivo: recuperare le 40 senza località sbagliate.
4. **Refusi nel filtro:** per ogni località del corpus, varianti con un errore (lettera tolta, aggiunta, cambiata, scambiata; seme
   fisso) passate come `localita`: corrette giuste / sbagliate / incerte / perse.
5. **Correzioni false:** sui gruppi senza refusi (ufficiale, bozza 2, conversazioni, luogo nel testo) e sui testi "senza refusi"
   delle frasi con parole comuni vicine a nomi ("vado", "udire", ...): **0 località sbagliate** è il criterio per accendere la
   regola. Le misure R@1 dei gruppi esistenti non devono scendere; schede 5 e 6 invariate.
Se la regola dei nomi di una parola dà anche una sola correzione falsa che non si riesce a escludere, si riporta all'utente con i
casi prima di accenderla.

### 14.6 Fuori dal Task 9
Comando di ingestion e scrittura dei file in produzione (Task 10); descrizione del tool, server MCP, Docker (Task 11); modelli e
lunghezze dei chunk (Task 12–13); ColBERT, coda, DBSF/RRF (decisioni già rimandate); refusi nei nomi di più parole oltre la prima
parola ("cividale del frili" nel testo) se non vengono gratis dalla regola unica.

### 14.7 Dopo il builder check (2026-12-08): scelte mie, da controllare
- **`risolvi` e la regola unica** (precisato nel piano: la regola vale per domande e filtri; l'arricchimento in ingestion continua a
  usare il vecchio `risolvi`, così chunk e `id` non cambiano; domande e filtri usano il nuovo `risolvi_esatto`): `risolvi_esatto` tiene solo nome esatto, alias, prefisso unico ("Cividale") e testa geografica
  ("Fusine"); la sua parte di correzione (`difflib` ≥ 0,85 e lettere scambiate, oggi senza protezioni) passa nella regola unica
  del §14.4, con le stesse protezioni. Così "una sola regola" è vero. Il cambio si misura: R@1 dei gruppi esistenti non scende,
  schede 5 e 6 invariate.
- **Ordine delle misure:** la misura 1 (0 differenze) si fa **prima** di toccare le regole dei refusi; le misure 3–5 dopo.
- **`localita_intesa`:** c'è ogni volta che il nome canonico usato è diverso da quello passato e quello passato non è un alias
  (quindi anche "Cividale" → "Cividale del Friuli" e "Gardo" → "Grado"); per un alias ("Trst", "Lignano") no.
- **Set della misura 5:** lo genero io in automatico, senza approvazione a mano: (a) i 4956 testi della prova di stress del
  Task 8.8; (b) ogni parola italiana o comune del corpus (`Correttore`) che dista una lettera da un nome di località di una
  parola, messa in frasi tipo "vado a X", "X a Udine", "cosa vedere X" (dopo e senza preposizione).
- **Configurazione:** `RAG_MODELLO_EMBEDDING` usa il nome breve accettato da `crea_embedder` ("bge-m3"); nuove `RAG_TOKEN` (250) e
  `RAG_OVERLAP` (0,15); la collezione è `fvg_<modello>` come oggi (`RAG_COLLEZIONE` = prefisso "fvg"). I nomi vanno nel README e
  nel documento per il collega.

### 14.8 Soglie decise dall'utente (2026-12-08)
- **(A) Parola giusta trasformata in località** ("vado a Udine" → Gado/Grado): **zero**, senza eccezioni, su tutto il set della
  misura 5. Una sola (A) blocca la regola.
- **(B) Refuso vero corretto nella località sbagliata:** **sotto l'1%** delle correzioni (misure 3 e 4); i casi si riportano
  all'utente prima di accendere la regola.
- **Frasi con un nome giusto e un refuso vicino** (es. "gado a udine"): un nome già esatto non si corregge mai ("udine" resta Udine,
  mai "dudine" o altro), e la correzione tocca solo la parola sbagliata. Nell'esempio "gado" non segue una preposizione di luogo,
  quindi non diventa Grado (è più probabilmente "vado"): la località è Udine. Va nei test come caso fisso, insieme a "a gado"
  (→ Grado) e "vado a gado" (→ Grado, "vado" resta verbo).

### 14.9 Esiti (Task 9.5, 2026-12-08)
Misure in `valutazione/risultati/misure_prodotto.md` (`valutazione/misure_prodotto.py --refusi`, codice in
`valutazione/misure_refusi.py`); "prima" = `domanda.py` del commit 7bc2821.
- **Soglie §14.8 rispettate con la regola accesa, sui set usati per tarare (misura circolare, revisione del 9.5):** (A) = 0 sulla misura 5 (6269 testi dei set e della prova di stress,
  462 frasi delle 77 parole italiane vicine a un nome, 25 390 frasi delle 2539 parole rare della guida, 4144 frasi di 259 nomi
  propri, di locali e di abitanti, 911 forme flesse fuori vocabolario; prima del Task 9: 370 + 96 + 50); (B) = 0 su 615 correzioni
  delle misure 3 e 4 (0%). Restano 3 (B) su 1437 nella prova di stress ("Firuli Venezia Giuulia" → Friuli).
- **Taratura (regole generali, solo nel testo):** correzione solo dopo a/ad/in/nel/nella/verso/presso/al/alla; mai una parola che
  la guida usa (anche una volta), un'altra forma di una parola italiana (vocale finale o/a, o/i, a/e, e/i, a/i), il nome degli
  abitanti (radice + -ano/-ese/-ino…), una parola italiana più vicina della località; un refuso che il correttore porta su una
  parola italiana non è un luogo esterno ("aquilae"); un luogo esterno che la guida usa come nome comune e vicino a una nostra
  località ("aquila", "latina") non è né nostro né esterno; prima parola corretta + parole seguenti = nome esatto → nome intero
  ("Lignaon Pineta"). Distanze invariate (1 fino a 5 lettere, 2 oltre): la distanza 2 solo da 8 lettere, provata, recuperava 1
  domanda invece di 7 senza togliere altre correzioni false.
- **Misura 3:** 243/305 località giuste (prima 245); recuperate 7 delle 60 perse prima, perse 9 (varianti scritte dalla guida
  "Sapada", "Goriza", "Lgnano", "Ligano"; "Duno"). **Misura 4:** 510/516 giuste (prima 488), 5 incerte con la giusta fra i
  suggerimenti, 0 sbagliate, 0 perse (prima 26).
- **Non regressione:** `misure_ricerca.py` con R@1 identico in tutti i gruppi (luogo nel testo con refusi 0,905); schede 5 e 6
  15/15 e 5/5; test veloci e lenti verdi. `cerca_luoghi`: p95 nella sezione "Motore da file" di `misure_prodotto.md`.
- **Interruttore:** `domanda.NOMI_DI_UNA_PAROLA_NEL_TESTO` (acceso) spegne la regola dei nomi di una parola nel testo; resta acceso
  solo con l'ok dell'utente (§14.5).

### 14.10 Dopo la revisione del 9.5: decisioni dell'utente (2026-12-08)
La revisione del 9.5 ha bocciato "(A) = 0" nel testo (frasi nuove: Ravel→Raveo, Muggio→Muggia, Undine→Udine; misura 5 circolare;
saldo 7 recuperate / 9 perse). Decisioni dell'utente:
- **Testo della domanda: regola dei nomi di una parola SPENTA** (`NOMI_DI_UNA_PAROLA_NEL_TESTO = False`). Nel testo torna la
  correzione di prima del Task 9 (`Corpus.risolvi` + regola 8.8, `domanda._parola_scritta_male_come_prima`), compresi i refusi che la
  guida stessa contiene ("a Sapada", "a Goriza", "a Duno": richiesta esplicita, il RAG deve riconoscerli e rispondere con il nome
  giusto). Restano due protezioni del 9.5 che non tolgono refusi veri: abitanti ("goriziani") e parola italiana più vicina ("gradne");
  e il nome intero dopo la prima parola corretta ("a Sapada Vecchia" → Sappada Vecchia).
- **Ritaratura** della regola nel testo con casi di prova separati da quelli di misura: dopo i Task 10–11, prima dei Task 12–13. La
  regola resta nel codice (interruttore e test con `regola_accesa`).
- **Filtro: correzione tenuta, con una protezione leggera** (revisione I3): una parola italiana o comune passata come `localita`
  ("officina", "latina", "triste") non si corregge in silenzio, resta incerta con la località fra i suggerimenti ("Forse: Opicina").
  Allargata (stessa sera, richiesta dell'utente "correggi gli errori rimasti nel filtro"): anche una parola che la guida usa almeno una
  volta ("oreste", "conconello", "terst"; anche refusi scritti nella guida come "triest", "udin") e il nome degli abitanti ("udinesi").
  Sonda: parole rare della guida e nomi corretti in silenzio da 80 a 0; refusi veri della misura 4 resi incerti 4 (con "dino").
- **Vocabolario (proposta (d)):** "gado" tolto da `parole_it` (`esplorazione/crea_parole.py`, `NON_ITALIANE`: veniva solo da
  "gado-gado"). Così "vado a gado" → Grado nel testo e "gado" → Grado nel filtro, come chiedeva la §14.8.

Esiti (`valutazione/misure_prodotto.py --refusi`, nuova misura 6 per (A) nel filtro):
- **Misura 3 (testo):** 246/305 giuste, prima 246: identico al codice di prima, 0 recuperate e 0 perse.
- **Misura 4 (filtro):** 504/516 giuste (prima 488), 11 incerte con la giusta fra i suggerimenti, 0 sbagliate (prima 1), 0 perse
  (prima 26). (B) misure 3+4: 0 su 608.
- **Misura 5 (testo):** in ogni insieme dopo ≤ prima: (a) A 34/34 (refusi scritti apposta nei set), B 17 (prima 22), C 58 (63),
  giuste 1428 (1423); (d) parole rare 300 (prima 370:
  restano i refusi della guida, voluti); nomi e abitanti 24 (96); (e) forme flesse 41 (50).
- **Misura 6 (filtro, 59 275 parole: 56 626 italiane o comuni, 2649 rare della guida o nomi):** (A) 0 (prima 101), 639 incerte. Lo 0
  vale per costruzione (la protezione usa gli stessi insiemi). Su parole nuove fuori da vocabolario e guida la correzione resta sicura
  ("zoppo" → Toppo, "ravel" → Raveo, "undine" → Udine): limite dichiarato; la regola "parola italiana più vicina" anche nel filtro è stata
  provata e scartata (2 di 14 protette, 29 refusi veri della misura 4 resi incerti). Un alias di 3 lettere ("trs") dà nel filtro solo
  correzioni incerte (`LUNGHEZZA_MAX_ALIAS_CORTO`): "tris" → "Forse: Aeroporto…"; escluderlo del tutto perdeva "tsr", "tts", "ts".
- **Revisione finale (2026-12-08 sera):** ❌ con 3 importanti e 6 minori, tutti sistemati. Dichiarato (I1): a regola spenta i luoghi
  esterni nel testo usano il codice del Task 9 (`risolvi_esatto`, nomi comuni, refusi su parole italiane): "in Carinzia", "Legnano",
  "a Dignano" (comune FVG senza pagina) → `localita_non_coperta` come chiede la consegna, "hotel a oriente" non più esterno; test
  `test_spento_nel_testo_luoghi_esterni_dichiarati`. Equivalenza del testo con il 7bc2821 verificata dal revisore su ~7200 frasi nuove:
  differenze solo nelle protezioni dichiarate e nei luoghi esterni. Seconda verifica ❌ (numeri della misura 4, alias corti) e terza
  verifica ✅: alias di 3 lettere solo correzioni incerte; scartato un controllo "luogo esterno → niente correzione" nel testo, perché
  toglieva refusi veri ("a Saris", "a Vivario", "a Sonico") contro la richiesta dell'utente di correggerli come prima.

### 14.11 Ritaratura nel testo con casi separati (2026-12-11, blocco 5; autonomia dell'utente anche sul metodo)
- **Metodo:** regola dei nomi di una parola provata come ripiego dopo la correzione di prima (nessuna correzione di oggi si perde). (A)
  su parole del dump intero (freq ≥ 3, non comuni né italiane, mai nella guida, vicine a un nome: 883, tre frasi ciascuna); recuperi e
  (B) su quattro varianti di ogni nome di una parola (296, seme 20261211). Metà fisse con md5: taratura T e misura M.
  Script: `esplorazione/ritaratura_refusi_testo.py`.
- **Esiti:** regola com'è: (A) +187 / +218 parole, da scartare. Variante stretta (distanza 1 ed errore plausibile sulla tastiera),
  tarata su T: T 15 recuperati, 0 (B), 6 (A); **M 14 recuperati su 152, 0 (B), 2 (A)** ("trat" → Trieste, "usine" → Udine).
- **Decisione (criterio §14.8, (A) = 0):** la regola resta **spenta** nel testo; niente cambia nel codice di prodotto.
- **Da portare all'utente:** la correzione di oggi nel testo trasforma già parole vere del dump in località (47 + 37), soprattutto
  luoghi esterni noti ("a Legnano" → Lignano Sabbiadoro, "a Cordova" → Cordovado), coerente con la decisione §14.10 di correggere come
  prima ("a Sonico", "a Saris"); il filtro `localita` invece li dichiara non coperti.

### 14.12 Luoghi esterni nel testo (richiesta dell'utente 2026-12-12; sostituisce §14.10 e §14.11 su "a Legnano" e "a Cordova")
- Un luogo esterno noto dopo una preposizione si corregge solo se dista un errore da tastiera (`errore_da_tastiera`): "a Saris", "a
  Vivario", "a Sonico" come prima, "a Legnano" e "a Cordova" non coperte. Misura: 13 nomi su 5833 toccati, 9 fermati.
- Filtro: nome da noi abbreviato e sconosciuto altrove nel dump + area esterna ("Sesto in Alto Adige") → non coperta, senza invito a riprovare.
- "Sudtirolo" e "Sud Tirolo" valgono come area esterna (nel dump solo "sudtirol").
- Agente (`ciclo.py`): se il modello toglie la zona scritta dall'utente si prova il nome completo, tenuto solo se il RAG conferma che è fuori regione.

## 15. Integrazione e avvio con Docker (sostituisce i Task 10–11; APPROVATA dall'utente 2026-12-08)

### 15.1 Perché
Il RAG funziona da solo (Task 1–9), ma il sistema completo non esiste ancora: l'agente di Giacomo (`feature/agente-e-strumenti`)
usa un `cerca_luoghi` finto, il sito di Simone (`feature_app`) parla con un agente finto, e ognuno dei due rami ha un
`docker-compose.yml` provvisorio. La traccia (punto 8) chiede che tutto parta con `docker compose up` su una macchina senza
configurazioni preesistenti, con LM Studio come unico prerequisito esterno. L'utente vuole che il RAG sia sempre funzionante e che per
usare il programma basti avviare Docker e aprire il sito.

### 15.2 Decisioni dell'utente (2026-12-08)
- **Un solo comando:** `docker compose up` avvia sito, agente, server MCP (con `cerca_luoghi` vero, `meteo`, `distanza`) e Qdrant; poi
  si apre http://localhost:8000 e funziona.
- **LM Studio resta** sull'host, come chiede la traccia ("se necessario"): è l'unico programma da avere acceso. Nessun modello di chat
  dentro Docker.
- **Avvio veloce:** l'ingestion non fa parte dell'avvio. L'indice arriva pronto con la repo e all'avvio si carica in Qdrant in pochi
  secondi. Risultati e precisione invariati (Task 9.2: 0 differenze su 827 ricerche fra motore da file e motore dal dump). Dal secondo
  avvio, sotto il minuto; al primo si aggiungono solo i download una tantum (immagini Docker, bge-m3).
- **Ingestion:** resta un comando separato, solo per ricostruire l'indice (dump nuovo, altro modello di embedding o altra lunghezza
  dei chunk, correzioni alla pulizia).
- **Ramo:** `integrazione-e-avvio-con-docker` (creato da `feature_rag`, 94947f7), che unisce `feature/agente-e-strumenti` e
  `feature_app`. `main` e i rami dei colleghi non si toccano; ai colleghi lo comunica l'utente. **Il lavoro successivo del RAG**
  (ritaratura dei refusi, Task 12–13) **torna su `feature_rag`** (decisione dell'utente 2026-12-08); quando serve, `feature_rag` si
  unisce di nuovo nel ramo di integrazione. Pubblicazione del ramo su `gruppo` e passaggio su `main` per la consegna: non decisi, fuori
  dal piano; push solo su ordine esplicito dell'utente (la regola "fai il push" vale per ora solo per `feature_rag`).
- **Cambio di modello:**
  - modello di LM Studio: si carica in LM Studio, si cambia `MODELLO` nel `.env`, `docker compose up -d` riavvia solo l'agente;
    conversazioni intatte;
  - modello di embedding del prodotto: `docker compose down` (mai `-v`), comando di ingestion con il nuovo modello e l'opzione che
    lo rende l'indice del prodotto (§15.12), `docker compose up`. Se si cambia il modello nel `.env` senza ingestion, `cerca_luoghi`
    risponde `indice_mancante` (dal `manifesto.json`) e il sito resta usabile.
- **Tempo di risposta:** non è un criterio di questa sezione (il collo di bottiglia è il modello dell'agente su CPU: Qwen3 8B da 30 s
  a 4 min per turno, misure di Giacomo; RAG ~0,6 s). I tempi si misurano e si riportano nel giro di prova.
- **Streaming e strumenti visibili:** sì, in questo ramo. Mentre l'agente lavora il sito mostra in diretta i passi (strumento chiamato,
  con i parametri, poi esito e durata) e il testo **parola per parola**; a fine turno il testo viene **sostituito dalla versione
  verificata** (citazioni controllate e rinumerate, fonti). L'utente accetta che per un attimo si veda una citazione poi tolta.
- **Verifica finale:** batteria completa automatica da riga di comando, poi un giro come quelli del comando "test manuali" fatto
  dal sito vero in 30 minuti al massimo (vedi §15.8).

### 15.3 Servizi e avvio
| servizio | da | porta | note |
|---|---|---|---|
| `web` | `feature_app` | 8000 (pubblicata) | volume `conversazioni`; non aspetta l'agente: con agente o LM Studio giù la pagina si apre e mostra l'errore |
| `agente` | `feature/agente-e-strumenti` | 8001 (pubblicata, §15.12) | `LMSTUDIO_URL` predefinito `http://host.docker.internal:1234/v1`, `extra_hosts: host-gateway` |
| `mcp` | `feature/agente-e-strumenti` + `rag_fvg` | 8002 (pubblicata, §15.12) | volume `modelli` (bge-m3, scaricato al primo avvio); `cerca_luoghi` vero |
| `qdrant` | nuovo | 6333 (solo rete interna) | immagine con versione fissata, volume `qdrant_dati` |
| `ingestion` | nuovo | — | profilo `ingestion`: parte solo con `docker compose run --rm ingestion`, mai con `up` |

- **Nessun `.env` obbligatorio:** il compose ha valori predefiniti per tutto (come fa già `feature_app`); `.env.example` documenta cosa
  si può cambiare. Un `env_file` obbligatorio farebbe fallire `up` su una macchina pulita.
- **Nome del progetto fisso** (`assistente-fvg`, già in `feature_app`), così volumi e conversazioni non dipendono dalla cartella.
- **`CERCA_LUOGHI_FINTO` predefinito 0** nel compose unico (il finto resta attivabile per i test e per sviluppare senza indice).
- **Carico dell'indice all'avvio:** all'avvio del servizio `mcp`, se in Qdrant la collezione indicata dal `manifesto.json` manca o non
  non corrisponde ai file pronti (`valida()`: id, testo e posizione di ogni punto, §15.12), si crea e si carica dai file pronti (vettori densi e sparsi già calcolati, nessuna codifica). Se c'è già
  ed è uguale, non si tocca. Poi `crea_motore` come nel Task 9.
- **Primo avvio senza modello:** finché bge-m3 non è scaricato e caricato, `cerca_luoghi` risponde con l'errore unico e un messaggio
  chiaro (codice `indice_in_preparazione`, "ricerca nei documenti in preparazione, riprova tra poco"); il server MCP e quindi
  l'agente rispondono comunque.
- **Healthcheck** con Python (le immagini slim non hanno curl), come già nei rami dei colleghi.
- **Timeout allineati:** il timeout del sito verso l'agente non può essere più corto di un turno lento dell'agente
  (`TIMEOUT_MODELLO_S` = 600 s per chiamata); con lo streaming conta il tempo **fra un evento e il successivo**, non la durata totale.

### 15.4 L'indice pronto
- Nella repo, in una cartella versionata (non `data/`, che è ignorata): `localita.json`, `chunks.jsonl`, `manifesto.json` e i vettori
  densi e sparsi di bge-m3 (`vettori_bge-m3.npz`, ~31 MB; ~34 MB in tutto). Niente cache ColBERT (543 MiB, spento di default) né la
  cartella di Qdrant incorporato.
- Attribuzione CC BY-SA di Wikivoyage nel README e in un file accanto ai dati (i chunk sono testo di Wikivoyage).
- Il comando di ingestion ricostruisce collezione e file; questa cartella la sovrascrive solo con l'opzione esplicita del §15.12
  (cambio della configurazione del prodotto), e allora si committano i file nuovi.
- **Un indice solo per volta:** vale per il modello e la lunghezza dei chunk scritti nel manifesto. Se le impostazioni del servizio
  chiedono un'altra configurazione, risposta `indice_mancante` col comando da lanciare, mai risultati di un indice sbagliato.

### 15.5 `cerca_luoghi` vero nel server MCP di Giacomo
- "Strada A" già concordata nel gruppo: il server MCP di Giacomo importa `rag_fvg` e al punto d'innesto di
  `strumenti/strumenti_fvg/cerca_luoghi.py` chiama `Motore.cerca_luoghi`. Il server MCP di `rag_fvg` previsto nel vecchio Task 11 non si
  fa (avrebbe usato la porta 8001 dell'agente).
- **Parametri esposti all'agente:** `query`, `localita`, `sezione`, `k` (contratto 1). **`k` senza valore predefinito**: se l'agente non
  lo passa decide il RAG (1 o 3, spec §13); oggi lo strumento di Giacomo mette 5 fisso, che annullerebbe la scelta automatica.
- **Descrizione dello strumento** (decisione §13.2): passare sempre in `localita` il luogo di cui si sta parlando anche se l'utente non lo
  ripete, e riscrivere la domanda in forma autonoma (il tool non ha memoria). Restano gli esempi di sezione di Giacomo.
- La risposta del RAG passa all'agente così com'è (campi facoltativi `localita_intesa`, `vicino_a_inteso` compresi).
- **Dipendenze:** `rag_fvg` chiede `mcp==2.3.0`, gli strumenti di Giacomo `mcp<2`. Senza il server MCP del vecchio Task 11 `rag_fvg`
  non usa `mcp`: si toglie dalle sue dipendenze. torch nella versione CPU (l'immagine con CUDA pesa GB in più senza motivo).

### 15.6 Streaming
- **Agente:** nuovo endpoint accanto a `POST /chat` (che resta identico: test e script di valutazione di Giacomo lo usano), che manda gli
  eventi man mano in formato standard per lo streaming HTTP (server-sent events). Eventi:
  1. `strumento_inizio`: nome e argomenti;
  2. `strumento_fine`: esito, durata, eventuale errore;
  3. `testo`: un pezzo di testo scritto dal modello;
  4. `fine`: la `RispostaChat` completa del contratto 2 (testo verificato, fonti, strumenti, citazioni scartate, errore).
  Il testo di un giro del modello che poi chiama uno strumento non è la risposta: il sito lo cancella quando arriva `strumento_inizio`.
  Il ragionamento di Qwen3 (`reasoning_content`) non si mostra.
- **Sito:** nuovo endpoint che inoltra gli eventi al browser e, all'evento `fine`, salva nel database **solo** la versione finale
  (come oggi). Se lo streaming si interrompe, il turno diventa un messaggio di errore salvato, come un agente non raggiungibile.
- **Pagina:** riquadro dei passi in diretta ("Cerco nella guida: ristoranti a Cividale…" → fatto, 0,6 s); testo che si scrive parola
  per parola; all'evento `fine` il testo è sostituito da quello verificato con le fonti, e resta il riquadro "Strumenti utilizzati" che
  esiste già. Durante l'attesa la pagina resta usabile come oggi (stessa gestione degli errori).
- **Contratto 2:** gli eventi si aggiungono a `docs/contratti.md` come estensione, senza cambiare `POST /chat`.

### 15.7 Unione dei tre rami
- Si uniscono `feature/agente-e-strumenti` e `feature_app` nel ramo di integrazione con merge (la storia dei colleghi resta visibile).
- File in conflitto attesi: `docker-compose.yml` (si riscrive come §15.3), `README.md`, `CLAUDE.md`, `.gitignore`, `.env.example`,
  `HANDOFF.md`/`handoff.md`, `contratti/` (quello di Giacomo ha in più `strumenti.py` e gli esempi `cerca_luoghi_*`). Regola: non si
  perde il contenuto di nessuno; il README diventa unico con una parte per ruolo e una parte comune (prerequisiti, avvio, `.env`,
  località, attribuzione, contratti).
- `cosa_mi_serve(agente_e_tool).md` resta fuori da Git.

### 15.8 Verifica
1. Test automatici di tutti e tre i pacchetti verdi (RAG veloci e lenti, agente, strumenti, sito, contratti), più i nuovi:
   - agente: sequenza di eventi dello streaming con un modello finto che segue uno script (strumento, testo, fine); `fine` uguale alla
     risposta di `POST /chat` per lo stesso script;
   - sito: inoltro degli eventi e salvataggio della sola versione finale; streaming interrotto → errore salvato;
   - strumenti: `cerca_luoghi` vero su un motore finto (parametri, `k` assente, errori nel formato unico).
2. Avvio da zero: `docker compose down -v` di una copia pulita, poi `docker compose up --build`; tempi annotati (primo avvio, secondo
   avvio). Al secondo avvio, sito pronto e `cerca_luoghi` funzionante in meno di 1 minuto.
3. Con LM Studio spento: messaggio di errore nella conversazione, pagina usabile. Conversazioni presenti dopo `down` + `up`.
4. Prima del giro manuale, **la batteria completa da riga di comando** contro i servizi veri (con LM Studio): domande singole su ogni
   dettaglio, conversazioni in più turni (memoria), frasi in catena, domande scritte male, frasi senza senso e fuori tema, casi delle task
   precedenti (omonimi esteri del Task 8 bis: nessun errore), `meteo` e `distanza`, fonti uguali ai risultati. Gira da sola (con Qwen3 8B
   su CPU 1–3 ore; si può partire dallo script di valutazione di Giacomo, `agente/valutazione/valuta.py`), registra per ogni prova domanda, strumenti chiamati, risposta, esito e tempo; si corregge ciò che non va prima del
   giro manuale.
5. **Giro "test manuali" dal sito, 30 minuti al massimo** (decisione dell'utente 2026-12-08, opzione b): le prove più importanti scelte
   dalla batteria del punto 4 (almeno una per tipo: singola, conversazione con memoria, refuso, fuori tema o senza senso, omonimo estero,
   `meteo`, `distanza`), più ciò che solo il sito mostra: passi e testo in diretta, sostituzione con la versione verificata, fonti con
   link, LM Studio spento, conversazioni dopo il riavvio. Esito atteso per ogni prova, tempo di ogni risposta annotato.

### 15.9 README
Prerequisiti (Docker, LM Studio con un modello che supporta il tool calling), avvio (`docker compose up`), indirizzo del sito, cosa
succede al primo avvio e quanto dura, `.env.example`, cambio del modello di LM Studio, cambio del modello di embedding con ingestion,
`docker compose down` senza `-v`, elenco delle località, attribuzione CC BY-SA, contratti, scelte tecniche (una voce per ogni scelta di
questa sezione).

### 15.10 Fuori da questa sezione
Tempo di risposta del modello dell'agente (scelta del modello di LM Studio: lavoro di Giacomo, eventualmente dopo); ritaratura dei refusi
nel testo (dopo questa sezione, prima dei Task 12–13); modelli × lunghezze dei chunk (Task 12–13); filtri in più (`vicino_a`, `mese`,
`al_coperto`) esposti all'agente.

### 15.11 Lasciato a chi costruisce
Nomi dei nuovi endpoint e della cartella dell'indice pronto; formato esatto degli eventi; come il modello di LM Studio si legge in
streaming (anche le chiamate agli strumenti arrivano a pezzi); disegno dei passi nella pagina, nello stile esistente; ordine dei merge.

### 15.12 Dopo il builder check (2026-12-08): scelte mie, da controllare
- **Storie separate:** `feature_rag` non ha commit in comune con i rami dei colleghi né con `gruppo/main` (`git merge-base` vuoto);
  i due rami dei colleghi partono entrambi da `main` (9f0eab2). Il merge si fa con `--allow-unrelated-histories` e porta conflitti add/add su ogni file con lo
  stesso nome: si risolvono con la regola del §15.7. Lo streaming del testo contraddice la decisione 2 di Simone ("mai streaming dei
  token", per le citazioni poi scartate): decisione dell'utente consapevole, da comunicare a Simone prima del merge.
- **Indice pronto = sempre e solo la configurazione del prodotto** (oggi bge-m3, chunk 250, overlap 0,15). L'ingestion scrive di default
  in `data/rag/` (locale, ignorata da Git); solo con un'opzione esplicita sovrascrive la cartella dell'indice pronto, insieme al valore
  predefinito del modello nel compose. Gli indici sperimentali dei Task 12–13 restano locali. Così chi clona senza `.env` non trova mai
  un indice diverso dalla configurazione predefinita.
- **La cartella dell'indice pronto è montata** dalla repo nel servizio `mcp` (non copiata nell'immagine): dopo un'ingestion basta `up`,
  senza `--build`.
- **Collezione "uguale"**: stesso nome dal manifesto e `IndiceQdrant.valida()`, che esiste già dal Task 8 e controlla per ogni punto
  id, hash del testo e posizione (0,03–0,07 s sul corpus vero), non il solo conteggio. Nessun campo nuovo nel manifesto.
- **bge-m3 in background:** il server MCP parte subito e carica il modello in un thread; nel frattempo `cerca_luoghi` dà l'errore unico
  con codice `indice_in_preparazione`. Si aggiunge ai codici del contratto 1.
- **Porte 8001 e 8002 pubblicate** sull'host, per gli script da riga di comando (valutazione di Giacomo, prove del §15.8 punto 4).
- torch CPU, `mcp` tolto dalle dipendenze di `rag_fvg` (§15.5).

### 15.13 Esiti
Verifica in Docker (Task 10.6(b), 2026-12-09; portatile i7-1355U, solo CPU, Docker 29.5.3, LM Studio con `qwen/qwen3-8b`,
contesto 8192):
- `docker compose config` ok; build delle immagini 191 s (strumenti/mcp 2,57 GB, agente 297 MB, web 221 MB).
- **Primo avvio:** sito pronto (`/health`) in 10 s; `cerca_luoghi` pronto in 94 s, compreso il download di bge-m3 (2,2 GB nel volume
  `modelli`); nel frattempo `cerca_luoghi` risponde `indice_in_preparazione`. Prima ricerca: Tempietto longobardo al primo posto.
- **Riavvio** (`down` + `up`): sito 3 s, `cerca_luoghi` 21 s; collezione Qdrant già presente, non ricaricata. Criterio del §15.8
  punto 2 (sotto il minuto) rispettato.
- **Collezione alterata** (3350 punti invece di 3351): ricaricata al riavvio (3351), 21 s.
- **Risposte di Qwen3 8B su CPU** con un solo strumento: `distanza` 113 s, `meteo` 186 s, `cerca_luoghi` 242 s; primo testo dopo
  97–165 s. Passi in diretta, testo a pezzi, sostituzione finale con la versione verificata, database uguale alla versione finale.
- **Guasti:** LM Studio non raggiungibile → "Il modello linguistico non risponde. Verifica che LM Studio sia avviato." nella
  conversazione, pagina usabile; agente fermo → "L'assistente non è raggiungibile in questo momento." (con e senza streaming);
  conversazioni conservate dopo `down` + `up`.
- **Osservazioni:** righe `ClosedResourceError` nel log di `mcp` a ogni chiusura di sessione MCP (SDK `mcp` 1.30, innocue); nessun log
  "presente/caricata" nel server `mcp`; con Cividale del Friuli schede povere (Ponte del Diavolo, Duomo: solo il nome) ai posti 2–3 e
  Qwen3 che aggiunge descrizioni non presenti nei passaggi (da analizzare con la batteria).
- README unico scritto al Task 10.7 con questi tempi.

Esito finale del 2026-12-09 (Qwen3 8B su CPU, LM Studio sull'host, stack Docker sul commit `ae0cae5` per gli ultimi casi):
**42 casi ok su 45, 57 turni ok su 60; omonimi esteri 6/6** (nessun errore ammesso). Tempo per turno: mediana 148 s, 90° percentile
226 s, 95° percentile 250,5 s (il riepilogo `batteria_integrazione.md` dà il p95 in minuti: 4,2 min), massimo 1298 s (conversazione Cividale con pioggia, più strumenti).

| Categoria | Ok | Categoria | Ok |
|---|---|---|---|
| singola | 6/7 | meteo | 3/3 |
| scritte male | 4/4 | distanza | 3/3 |
| conversazione | 3/3 | combinati | 3/3 |
| catena (più turni con cambi di luogo) | 1/3 | omonimi esteri | 6/6 |
| senza senso | 3/3 | non coperta | 3/3 |
| fuori tema | 3/3 | senza risposta | 3/3 |
| ambigua | 1/1 | | |

**Come ci si è arrivati.** Primo giro (13 casi, poi fermato per memoria scarsa): 5 ko, tutti filtri sbagliati del modello senza nuovo
tentativo → correzioni di `cerca_luoghi` approvate dall'utente (sezione come preferenza, regione = nessun filtro, "Carso", messaggi che
dicono come riprovare; vedi la scelta tecnica "Filtri di `cerca_luoghi` più tolleranti"). Secondo giro (37 casi): 27 ok; 7 ko erano
risposte giuste non riconosciute dal controllo automatico (segni di assenza e di chiarimento mancanti, corretti e ricalcolati con
`--rigiudica`), 1 era un difetto vero introdotto dalle correzioni ("musei a Ronchi in Veneto" → invito a riprovare → il modello
presentava Ronchi dei Legionari: ora "fuori dal Friuli Venezia Giulia", senza invito). Terzo giro sugli 8 casi toccati: 5 ok (anche
Tarcento→Venzone, grazie all'esempio nella descrizione dello strumento).

**Cosa non è stato rifatto sul codice finale.** I casi ok dei primi due giri non sono stati rieseguiti dopo le ultime correzioni: 8 casi
del primo giro (08:39–09:23, prima di `f40fbbf`) e 25 casi del secondo (13:14–14:52, sulle immagini di `f40fbbf`, prima di
`fuori_dal_fvg` in `a325f90`/`ae0cae5`). I messaggi di `n02` (Klagenfurt) e `n03` (Portogruaro) sono cambiati: ricontrollati dal vivo su
`cerca_luoghi` (messaggio neutro, senza invito a riprovare), non con l'agente. Una batteria completa sul codice finale va rifatta
quando c'è tempo e memoria.

**I 3 ko rimasti, classificati:**
- `k01` Duino → Monfalcone → "qualche festival a giugno?" (catena): al terzo turno Qwen3 passa `localita="Friuli Venezia Giulia"` invece
  di Monfalcone. **Modello** (la descrizione dice di ripetere il paese, con un esempio; ha funzionato per Venzone, non qui).
- `s02` "Quando è aperta la casa di Primo Carnera?": Qwen3 indovina `localita="Udine"` (Villa Carnera è a Sequals), riceve
  `nessun_risultato` con l'invito a riprovare senza località e non riprova. **Modello, non deterministico**: nel secondo giro lo
  stesso caso era ok (aveva riprovato e trovato `Sequals#Cosa_vedere#1`).
- `k03` Udine → "no scusa, sono a Tolmezzo" (catena): la ricerca "Musei sulle tradizioni friulane a Tolmezzo" con filtro Tolmezzo dà
  `nessun_risultato` perché il passaggio giusto (Palazzo Campeis, Museo carnico "Gortani") ha punteggio puro 0,476, appena sotto la
  soglia 0,48; senza "friulane" fa 0,544 e passa. **RAG, al limite della soglia** tarata al Task 8: non ritoccata a mano (cambierebbe le
  misure); da rivedere con la griglia o con una soglia diversa quando c'è il filtro località, misurando i falsi "trovato" sulle domande
  senza risposta. Nella stessa risposta il modello ha proposto il "Museo Civico di Cividale del Friuli" con un link a Wikipedia (non
  dalla guida) e una distanza inventata, tolta dalla verifica delle distanze ("Una distanza non verificata è stata rimossa"); al primo
  turno (museo egizio a Udine, assenza giusta) aveva suggerito il "Museo delle Culture del Vicino Oriente" a Trieste con un URL
  inventato (vedi i limiti noti).

Altre osservazioni (non contate come ko): con schede che hanno solo il nome (Cividale: Ponte del Diavolo, Duomo) Qwen3 può aggiungere
descrizioni non presenti nei passaggi; in `o02` (Arta in Grecia) in un giro ha scritto che Arta "si trova in Sicilia" pur rifiutando
correttamente; in `o01` ha scritto "San Vito di Cadore… della regione" (è in Veneto) e in `o05` "nel FVG non esiste Moggio" dopo
aver citato Moggio Udinese: ok per il controllo automatico (assenza e fonti giuste), imprecise nel testo. Risultati completi: `valutazione/risultati/batteria_integrazione.md` e `.json`.

### 15.14 Correzioni dalla batteria (Task 10.8, 2026-12-09; correzioni approvate dall'utente)
**Problema.** Nella batteria con Qwen3 8B (13 casi su 45, 5 ko) l'agente passava a `cerca_luoghi` filtri sbagliati, riceveva un errore
o `nessun_risultato` e non riprovava mai:
1. "Quanto costa la telecabina del Monte Lussari?" → `sezione="Costo"` → `sezione_non_valida`;
2. "Quando è aperta la casa di Primo Carnera?" → `localita="Casa di Primo Carnera"` → `localita_non_coperta` (la scheda è Villa
   Carnera, `Sequals#Cosa_vedere#1`);
3. "Qual è il vino tipico del Carso?" → `localita="Carso"` → `localita_non_coperta` (l'area è "Carso triestino");
4. "quado si fa la barcollana" → `localita="Friuli Venezia Giulia"`, `sezione="eventi"` → `nessun_risultato` (il nome porta sulla pagina
   regionale e il filtro esclude Trieste, dove sta la Barcolana);
5. "e lì si può anche dormire?" (Bordano) → `sezione="Dove dormire"` → `nessun_risultato`. **Causa:** "Dove dormire" è anche il titolo
   vero di 5 passaggi in poche pagine; `self.sezioni` (titoli) veniva prima di `SEZIONI_ALIAS` ("dove dormire" → "Dove alloggiare"),
   quindi il filtro teneva solo quei 5 passaggi (`SEZIONI_EQUIVALENTI` ha la chiave "Dove alloggiare", non "Dove dormire") e a Bordano
   la maschera era vuota. Né errore né soglia: filtro vuoto.

**Correzioni** (`rag/src/rag_fvg/ricerca.py`, `Motore.cerca_luoghi`; il finto `strumenti/strumenti_fvg/cerca_luoghi.py` fa lo stesso):
1. **Sezione come preferenza.** L'alias vince sul titolo ("Dove dormire" → "Dove alloggiare", che comprende "Dove dormire"). Se la sezione
   non esiste, o con la sezione non c'è nessun risultato, si cerca senza sezione; la risposta ha `sezione_ignorata` e `nota`. Con una
   sezione valida che dà risultati, risposta identica a prima. Il codice `sezione_non_valida` non c'è più (contratto 1 aggiornato).
2. **La regione come `localita` = nessun filtro** (`NOMI_REGIONE`: "friuli venezia giulia", "friuli venezia", "fvg", ... senza
   punteggiatura e senza "regione (autonoma)" davanti, più ogni nome che `risolvi_esatto` porta sulla pagina regionale e il nome intero
   con al massimo due lettere sbagliate, "Friuli Venezia Giula": la correzione dei refusi esistente non ci arriva perché esclude aree e
   pagina regionale dai bersagli): `localita_ignorata` e `nota`. La pagina regionale
   resta nel corpus come fonte. Non vale per `vicino_a` (serve un punto; non esposto all'agente).
3. **Alias scritti a mano del solo filtro** (`rag/dati/alias_filtro.txt`, `alias_del_filtro()`): "Carso" → "Carso triestino", con
   `localita_intesa`. Un alias e non una regola: la forma breve univoca di `risolvi_esatto` esclude le aree (per "Venezia" → "Venezia
   Giulia") e "carso" è una parola italiana, quindi né la forma breve né la correzione dei refusi possono prenderla. Scorse tutte le
   aree: le altre prime parole uniche sono parole comuni ("arco", "pianura", "valli") o già esatte ("Collio"); "dolomiti friulane" è
   ambiguo (area e parco). Il test sul corpus vero controlla che ogni alias punti a una località, non sia già un nome o alias e non sia un
   luogo esterno. Corpus, chunk, indice e testo della domanda non cambiano.
4. **Messaggi e descrizione che dicono come riprovare.** `localita_non_coperta` (tranne per i luoghi esterni, davvero fuori dalla
   guida) finisce con "Se è il nome di un luogo (museo, monumento, locale) e non di un paese, ripeti la ricerca senza «localita» con il
   nome nella «query»."; `nessun_risultato` con un filtro `localita` aggiunge "Se può trovarsi in un'altra località, riprova senza
   «localita»." La descrizione dello strumento dice che `localita` è un paese, una città o una zona (non un museo o un locale, che va
   nella `query`), che per tutta la regione si omette e che dopo un errore si riprova correggendo i parametri.
   **Scartata (facoltativa):** cercare da soli senza filtro quando `localita` non è coperta e non è un luogo esterno. Non si può
   garantire "località fuori corpus dichiarate non coperte" per i paesi che non sono né nel corpus né fra i luoghi esterni del dump
   (un paese senza pagina Wikivoyage): l'agente presenterebbe passaggi di altri posti come risposta. Resta il messaggio.

**Esiti (2026-12-09).** I 5 casi con gli stessi argomenti sbagliati del modello, attraverso il server MCP con l'indice pronto:
1 → `Sentiero_del_Pellegrino_(Monte_Lussari)#Introduzione#2` (telecabina, "Prezzo: 14 € andata e ritorno"), `sezione_ignorata: Costo`;
2 → `localita_non_coperta` con l'invito a riprovare senza `localita`; `{"query": "Casa di Primo Carnera orari"}` → `Sequals#Cosa_vedere#1`
primo; 3 → `Carso_triestino#Dove_mangiare#3` (Terrano), `localita_intesa: Carso triestino`; 4 → `Trieste#Eventi_e_feste#8` (Barcolana),
`localita_ignorata`; 5 → `Bordano#Dove_alloggiare#1`. Milano, Venezia, Lubiana → `localita_non_coperta` senza invito a riprovare.
`misure_ricerca.py`: numeri identici a prima (solo il tempo cambia: usa `Motore.cerca`, non toccato); schede 5 e 6: 15/15 e 5/5.
`misure_prodotto.py --refusi` misura `risolvi_esatto` e `localita_scritta_male`, non toccate (l'alias "Carso" e la regione stanno solo
in `cerca_luoghi`). Test: RAG 574 veloci, colleghi 291, sito 56, batteria 31 (a fine Task 10.8, dopo tutte le revisioni: RAG 640, colleghi 294, batteria 41). Resta da rilanciare la batteria con l'agente.
**Revisione (correzioni, 2026-12-09):** il finto ha un innesco documentato per `nessun_risultato` (query con "nessun risultato"); prefisso
"regione autonoma", "friuli venezia" e refusi del nome intero della regione; campi segnalati anche negli errori di `vicino_a` e dei luoghi
esterni nel testo; riga senza "=" in `alias_filtro.txt` saltata con un avviso; la ricerca senza sezione riusa i vettori della domanda
(`Motore._codifica`, ultime 32 domande; prima la ricodificava, tempo doppio su CPU). **Limite:** l'invito a riprovare senza `localita`
c'è anche per un paese fuori regione che non è fra i luoghi esterni del dump: il modello potrebbe presentare passaggi di altri posti.
**Giro 2 (dalla batteria in corso, 2026-12-09):** caso o03, "musei a Ronchi in Veneto" → `localita="Ronchi in Veneto"` →
`localita_non_coperta` con l'invito a riprovare → il modello rifaceva "musei a Ronchi" e presentava Ronchi dei Legionari (errore
negli omonimi esteri, dove non ne sono ammessi). Rimedio: `domanda.fuori_dal_fvg` (area esterna da `aree_esterne`; luogo esterno che
non è un comune FVG; "nome + area" in fondo, con il nostro nome solo se l'area ne contiene uno omonimo secondo `contenitori_esterni`)
→ "è fuori dal Friuli Venezia Giulia, la guida copre solo il FVG.", senza invito e senza suggerimenti, anche prima della correzione
dei refusi ("Arta, Grecia" non diventa "Forse: Arta Terme"). Controllati: nessun titolo o alias del corpus vero preso per fuori; Ronchi
dei Legionari, Arta Terme, San Vito al Tagliamento, Venezia Giulia, Dignano, "Udine centro" restano nostri o non fuori; "Casa di Primo
Carnera" ha ancora l'invito. Descrizione: esempio della località sottintesa (Venzone, non la regione; casi c03/k01). Batteria: segni di
assenza "non menziona", "non e possibile fornire", "non include", "non posso fornire" e opzione `--rigiudica` (ricalcola gli esiti dei
turni salvati senza chiamare l'agente).
**Giro 3 (revisione di a325f90):** `fuori_dal_fvg` prendeva per fuori nomi del FVG ("Fiume Veneto": "fiume" + area "veneto"; "Piano
d'Arta": "arta" è anche un'area greca) e diceva "fuori dal FVG" per luoghi esterni del dump che sono anche posti del FVG senza pagina
(Camporosso, Santa Croce, Sant'Andrea, Pozzuolo, Colloredo). Ora: mai un comune del FVG; "nome + area" solo con un separatore vero
(preposizione di luogo, virgola, parentesi, trattino); "fuori dal FVG" solo per aree esterne e "nome + area"; un singolo luogo esterno
ha un messaggio neutro ("non è nella guida, che copre solo il Friuli Venezia Giulia."), senza invito né suggerimenti. Test sul corpus
vero allargato ai comuni FVG (nessuno fuori). **Incoerenza accettata filtro/testo:** nel testo della domanda gli omonimi esteri
riconoscono anche lo Stato senza preposizione quando chiude la frase ("Arta Grecia" no, ma "Moggio, Lombardia" e "ad Arta (Grecia)"
sì, Task 8 bis), mentre nel filtro "Arta Grecia" (solo spazio) non è fuori: per un valore di filtro si preferisce il falso negativo
(invito a riprovare) al falso positivo. Batteria: `vietate` negli omonimi esteri (o03 "Legionari", o02 "Arta Terme" e "Carnia", o01
"Tagliamento"), così "non include" fra i segni di assenza non fa passare una risposta con l'omonimo nostro; `--rigiudica` lascia com'è
un caso se il testo di una domanda è cambiato e aggiorna la categoria dal YAML.
**Revisione finale del Task 10:** un comune del FVG senza pagina (nome in `carica_comuni()`: Codroipo, Fiume Veneto, Tarcento) riceveva
"non è nella guida, che copre solo il Friuli Venezia Giulia", che fa pensare a un posto fuori regione. Ora: "'X' è un comune del Friuli
Venezia Giulia che la guida non descrive.", con l'invito a cercarlo senza «localita» se veniva da un filtro (altre pagine possono
nominarlo; senza filtro la ricerca tiene solo i passaggi che lo nominano) e senza invito se viene dal testo della domanda.

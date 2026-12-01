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
  `mese` (1–12), `k` (default 5, max 20).
- **Risultato:** `{"risultati": [ {id, tipo, nome, testo, localita, sezione, sottosezione, url, punteggio, lat, lon,
  coordinate_approssimative, info, citata_in} ]}`.
- **Errori** come risposta strutturata `{errore, messaggio, suggerimenti?}`: `localita_non_coperta` (con nomi simili),
  `nessun_risultato`, `sezione_non_valida` (con l'elenco), `parametri_non_validi`.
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

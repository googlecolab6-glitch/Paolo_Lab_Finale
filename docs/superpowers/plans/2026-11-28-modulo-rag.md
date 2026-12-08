# Modulo RAG (cerca_luoghi) — Piano di implementazione

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Costruire l'ingestion di Wikivoyage FVG in Qdrant e lo strumento MCP `cerca_luoghi`, con un banco di prova che sceglie la configurazione con dei numeri.

**Architecture:** Un pacchetto Python `rag_fvg` in `rag/` con un modulo per responsabilità: lettura del dump → selezione del corpus → parsing del wikitext → arricchimento (mesi, al coperto, eventi regionali) → chunking → dedup → embedding → indice Qdrant → ricerca. La ricerca è una funzione pura (`cerca_luoghi`) esposta da un server MCP sottile. La valutazione riusa ingestion e ricerca con configurazioni diverse, una collezione Qdrant per configurazione.

**Tech Stack:** Python 3.12, pytest, qdrant-client (Qdrant in Docker; modalità `:memory:` nei test), FlagEmbedding (bge-m3 dense+sparse, bge-reranker-v2-m3), sentence-transformers (varianti di embedding), transformers (tokenizer per contare i token), shapely (poligono FVG), mcp (FastMCP), PyYAML, Docker Compose.

**Spec:** `docs/superpowers/specs/2026-11-28-modulo-rag-design.md` (leggerla prima di ogni task).

## Global Constraints

- Lingua di codice, identificatori, messaggi e documentazione: **italiano** (come gli script in `esplorazione/`).
- **Commit solo con l'ok esplicito dell'utente.** Gli step "Commit" propongono il comando e il messaggio; si eseguono solo dopo il suo via. Lo stesso vale per `git init`.
- Dump fisso: `itwikivoyage-20261101-pages-articles.xml.bz2`, sha256 `18c89b359819cf36d0ceb82934d9f1853464d478a6048dd0adfb63cbe2c081fc`.
- `data/raw/`, `data/interim/`, modelli e volumi **non** vanno su Git.
- Su Windows i comandi Python vanno con `PYTHONIOENCODING=utf-8`.
- Nomi delle sezioni come in Wikivoyage ("Cosa vedere"); "Da vedere" è solo un alias accettato in input.
- `id` chunk: `<Località>#<Sezione>#<n>` con spazi → `_`, `n` da 1 in ordine di documento per (località, sezione); stabile tra due ingestion dello stesso dump e della stessa configurazione.
- `cerca_luoghi`: `k` automatico (1 o 3, spec §13) se non passato, altrimenti 1–20; `raggio_km` default 10; `mese` 1–12; reranker cross-encoder spento di default (spec §12.4); tetto latenza **2 s al p95**.
- Testo libero: base 250 token, overlap 15%, taglio paragrafo → frase, intestazione `Località › Sezione › Sottosezione`, mai a cavallo di sezioni.
- Dedup: nome normalizzato uguale **e** distanza ≤ 100 m (senza coordinate proprie: nome uguale **e** stessa località).
- Errori di `cerca_luoghi` come dizionario `{"errore", "messaggio", "suggerimenti"?}`, mai eccezioni verso l'agente.
- Unit test veloci (niente modelli veri, Qdrant `:memory:`); i test che caricano modelli o il dump vero sono marcati `@pytest.mark.lento`.

## Review Focus

1. **Località scritta male o in forma diversa** ("trieste", "Trst", "Grado" senza "(Italia)", "gorizzia", "Cividale") → ricondotta alla località giusta; se ambigua o assente → `localita_non_coperta` con suggerimenti. Test in Task 3 e Task 9.
2. **Wikitext irregolare nelle schede** (link con pipe `[[a|b]]` dentro un campo, `{{Simbolo|UNESCO}}` prima del template, nome `[[Laghi di Fusine]]`, schede commentate `<!-- -->`) → campi corretti e nome pulito, nessuna scheda fantasma. Test in Task 2.
3. **Coordinate mancanti o malformate** (`Lat=` vuoto, virgola decimale `46,09`, quickbar senza `Long`) → nessun crash, coordinate del paese con `coordinate_approssimative = true`, oppure niente filtro geo se mancano anche quelle. Test in Task 2 e Task 5.
4. **Filtri validi che insieme danno zero risultati** (es. `localita=Pordenone, sezione=Dove mangiare`) → `nessun_risultato`, non `localita_non_coperta`. Test in Task 9.
5. **Parametri fuori intervallo o vuoti** (`query` vuota o solo spazi, `k=0`, `k=50`, `mese=13`, `raggio_km<=0`) → `parametri_non_validi` con messaggio che dice quale parametro. Test in Task 9.

---

## Struttura dei file

```
rag/
  pyproject.toml                  # pacchetto rag_fvg, dipendenze, marker pytest "lento"
  Dockerfile
  src/rag_fvg/
    config.py                     # Impostazioni da variabili d'ambiente
    dump.py                       # download con checksum + lettura pagine dal .bz2
    wikitext.py                   # sezioni, schede, pulizia del testo
    geo.py                        # haversine, poligono FVG
    corpus.py                     # selezione pagine FVG, alias, località madre, coordinate località
    arricchimento.py              # mesi, al_coperto, eventi della pagina regionale
    chunking.py                   # Chunk, chunk di schede e di testo, id
    dedup.py                      # fusione schede duplicate (citata_in)
    embedding.py                  # interfaccia Embedder + implementazioni
    indice.py                     # Qdrant: collezione, upsert, ricerca con filtri
    ricerca.py                    # cerca_luoghi: validazione, filtri, ibrida, rerank, soglia, errori
    ingestion.py                  # CLI: python -m rag_fvg.ingestion
    server_mcp.py                 # server MCP che espone cerca_luoghi
  dati/fvg_confine.geojson        # poligono regionale semplificato (versionato)
  tests/ ...                      # un file di test per modulo
valutazione/
  domande.yaml                    # già esistente, approvato
  valuta.py                       # griglia di configurazioni → metriche
  griglia.yaml                    # configurazioni da provare
  risultati/                      # tabelle prodotte
docker-compose.yml                # qdrant + rag-mcp (da fondere col compose del gruppo)
.env.example, .gitignore
```

---

### Task 1: Scheletro del pacchetto e lettura del dump

**Files:**
- Create: `.gitignore`, `rag/pyproject.toml`, `rag/src/rag_fvg/__init__.py`, `rag/src/rag_fvg/config.py`, `rag/src/rag_fvg/dump.py`
- Test: `rag/tests/test_dump.py`, `rag/tests/conftest.py`

**Interfaces:**
- Produces: `Pagina(titolo: str, testo: str, redirect_a: str | None)` (dataclass frozen); `leggi_pagine(percorso: Path) -> Iterator[Pagina]` (solo namespace 0); `scarica_dump(destinazione: Path, url: str, sha256: str) -> Path` (non riscarica se il file c'è e il checksum torna; `ValueError` se il checksum non torna); `Impostazioni` con `qdrant_url`, `collezione`, `cartella_dati`, `cartella_modelli`, `modello_embedding`, `modello_reranker`, `soglia`, letti da env con default.

- [ ] **Step 1: Chiedere all'utente l'ok per `git init`** nella cartella del progetto. Poi creare `.gitignore` con `data/raw/`, `data/interim/`, `.venv/`, `__pycache__/`, `.env`, `valutazione/risultati/*.jsonl`.
- [ ] **Step 2: Creare il venv e il pacchetto.** `python -m venv .venv`; `pyproject.toml` con dipendenze `qdrant-client`, `FlagEmbedding`, `sentence-transformers`, `transformers`, `shapely`, `mcp`, `pyyaml`, `pytest`; versioni risolte ora e fissate con `==`. Marker pytest `lento` registrato.
- [ ] **Step 3: Scrivere i test che falliscono** in `test_dump.py`: una fixture crea un `.xml.bz2` minuscolo con 3 pagine (una normale ns 0, un redirect verso "Trieste", una ns 2).
  ```python
  def test_leggi_pagine_salta_namespace_diversi(dump_piccolo):
      titoli = [p.titolo for p in leggi_pagine(dump_piccolo)]
      assert titoli == ["Cividale del Friuli", "Trst"]
  def test_redirect(dump_piccolo):
      p = {p.titolo: p for p in leggi_pagine(dump_piccolo)}
      assert p["Trst"].redirect_a == "Trieste" and p["Cividale del Friuli"].redirect_a is None
  def test_scarica_dump_checksum_sbagliato(tmp_path, dump_piccolo):
      with pytest.raises(ValueError):
          scarica_dump(tmp_path / "x.bz2", dump_piccolo.as_uri(), sha256="0" * 64)
  ```
- [ ] **Step 4: Eseguire** `cd rag && pytest tests/test_dump.py -v` → FAIL (modulo mancante).
- [ ] **Step 5: Implementare `dump.py` e `config.py`.** `leggi_pagine` con `bz2.open` + `xml.etree.ElementTree.iterparse` e `el.clear()` (come `esplorazione/estrai_pagine.py`); `scarica_dump` con `urllib.request` (accetta anche `file://`) e `hashlib.sha256`.
- [ ] **Step 6: Eseguire** i test → PASS.
- [ ] **Step 7: Trovare l'URL d'archivio del dump** (archive.org, collezione dei dump Wikimedia, oppure un mirror Wikimedia che conserva i dump vecchi), scaricarlo e verificare che lo sha256 sia quello dei Global Constraints. Scrivere l'URL come default `URL_DUMP` in `config.py`. Se nessun archivio lo conserva: fermarsi e avvisare l'utente (ripiego `latest` dichiarato).
- [ ] **Step 8: Commit** (con ok): `git add .gitignore rag/ && git commit -m "feat(rag): scheletro del pacchetto e lettura del dump"`

### Task 2: Parsing del wikitext (sezioni, schede, pulizia)

**Files:**
- Create: `rag/src/rag_fvg/wikitext.py`
- Test: `rag/tests/test_wikitext.py`, `rag/tests/fixtures/cividale.wiki` (copia ridotta della pagina vera: quickbar, Da sapere, Cosa vedere con 3 schede di cui una con `{{Simbolo|UNESCO}}`, Dove mangiare con una scheda commentata, footer)

**Interfaces:**
- Produces: `Scheda(tipo: str, nome: str, campi: dict[str, str], lat: float | None, lon: float | None)`; `Blocco(sezione: str, sottosezione: str | None, testo: str, schede: list[Scheda])`; `analizza_pagina(testo: str) -> list[Blocco]` (blocchi in ordine, vuoti scartati); `pulisci(testo: str) -> str`; `coordinate_quickbar(testo: str) -> tuple[float, float] | None`; `regioni_dichiarate(testo: str) -> set[str]` (da quickbar `Regione` e footer `Regione nazionale*`); `numero(s: str) -> float | None` (accetta virgola decimale, vuoto → None).

- [ ] **Step 1: Scrivere i test che falliscono.**
  ```python
  def test_sezioni_e_sottosezioni(cividale):
      b = analizza_pagina(cividale)
      assert [(x.sezione, x.sottosezione) for x in b][:3] == [("Introduzione", None), ("Da sapere", None), ("Da sapere", "Cenni storici")]
  def test_scheda_dopo_simbolo_unesco(cividale):
      vedere = [s for x in analizza_pagina(cividale) if x.sezione == "Cosa vedere" for s in x.schede]
      t = next(s for s in vedere if s.nome == "Tempietto longobardo")
      assert t.tipo == "see" and t.lat == pytest.approx(46.093577) and t.campi["alt"] == "Oratorio di Santa Maria in Valle"
  def test_link_con_pipe_dentro_un_campo():
      s = analizza_pagina("== Cosa vedere ==\n* {{see | nome=X | descrizione=Iscritto ai [[Siti longobardi|siti]] UNESCO }}")[0].schede[0]
      assert s.campi["descrizione"] == "Iscritto ai siti UNESCO"
  def test_nome_con_link_viene_pulito():
      s = analizza_pagina("== Cosa vedere ==\n* {{see | nome=[[Laghi di Fusine]] | lat= }}")[0].schede[0]
      assert s.nome == "Laghi di Fusine" and s.lat is None
  def test_schede_commentate_ignorate(cividale):
      mangiare = [s.nome for x in analizza_pagina(cividale) if x.sezione == "Dove mangiare" for s in x.schede]
      assert mangiare == ["Al Campanile", "Taverna Longobarda"]
  def test_coordinate_quickbar_e_virgola():
      assert coordinate_quickbar("{{QuickbarCity | Lat = 46,0905 | Long = 13.435 }}") == (46.0905, 13.435)
      assert coordinate_quickbar("{{QuickbarCity | Lat = | Long = }}") is None
  def test_regioni_dichiarate(cividale):
      assert "Friuli-Venezia Giulia" in regioni_dichiarate(cividale)
  def test_pulisci_toglie_file_template_e_grassetti():
      assert pulisci("'''Duomo''' [[File:x.jpg|thumb|y]] {{-}} di [[Udine]]") == "Duomo di Udine"
  ```
- [ ] **Step 2: Eseguire** `pytest tests/test_wikitext.py -v` → FAIL.
- [ ] **Step 3: Implementare `wikitext.py`.** Togliere prima i commenti `<!-- -->`; trovare i template scheda contando le graffe annidate (non con una regex non-greedy, che si ferma al primo `}}` interno); dividere i campi sui `|` di primo livello (fuori da `[[ ]]` e `{{ }}`); applicare `pulisci` ai valori; `lat`/`lon` dai campi `lat`/`long` con `numero`.
- [ ] **Step 4: Eseguire** i test → PASS.
- [ ] **Step 5: Test lento sul dump vero** (`@pytest.mark.lento`): su tutte le pagine candidate FVG nessuna eccezione, ≥ 2000 schede con nome, e Gorizia ha coordinate quickbar entro 0,1° da (45.94, 13.62). Eseguire `pytest -m lento tests/test_wikitext.py` → PASS.
- [ ] **Step 6: Commit** (con ok): `feat(rag): parsing di sezioni e schede del wikitext`

### Task 3: Selezione del corpus, alias, località madre

**Files:**
- Create: `rag/src/rag_fvg/geo.py`, `rag/src/rag_fvg/corpus.py`, `rag/dati/fvg_confine.geojson`
- Test: `rag/tests/test_geo.py`, `rag/tests/test_corpus.py`

**Interfaces:**
- Consumes: `Pagina`, `leggi_pagine` (Task 1); `coordinate_quickbar`, `regioni_dichiarate` (Task 2).
- Produces: `distanza_km(a: tuple[float, float], b: tuple[float, float]) -> float` (haversine); `dentro_fvg(lat: float, lon: float) -> bool`; `Localita(nome: str, url: str, lat: float | None, lon: float | None, madre: str | None)`; `Corpus(pagine: dict[str, Pagina], localita: dict[str, Localita], alias: dict[str, str])` con metodi `risolvi(nome: str) -> str | None` (nome canonico o None) e `suggerisci(nome: str, n: int = 3) -> list[str]` e `figlie(nome: str) -> set[str]`; `costruisci_corpus(pagine: Iterable[Pagina]) -> Corpus`; `normalizza(s: str) -> str` (minuscole, senza accenti, spazi compressi).

- [ ] **Step 1: Procurare il poligono.** Scaricare una volta il confine amministrativo del FVG da OpenStreetMap (relazione della regione, via Nominatim `polygon_geojson=1`, con User-Agent generico), semplificarlo con shapely (`simplify(0.005)`) e salvarlo in `rag/dati/fvg_confine.geojson`. Annotare fonte e licenza ODbL in testa al README del modulo.
- [ ] **Step 2: Scrivere i test che falliscono.**
  ```python
  def test_dentro_fvg():
      assert dentro_fvg(46.0905, 13.435)          # Cividale
      assert not dentro_fvg(45.4375, 12.3358)     # Venezia
      assert not dentro_fvg(46.3683, 14.1146)     # Bled
  def test_distanza():
      assert distanza_km((46.0905, 13.435), (46.0667, 13.2333)) == pytest.approx(15.8, abs=0.5)
  def test_selezione(corpus_piccolo):
      assert set(corpus_piccolo.localita) >= {"Cividale del Friuli", "Trieste", "Centro di Trieste", "Friuli-Venezia Giulia"}
      assert "Venezia" not in corpus_piccolo.localita and "Dolomiti" not in corpus_piccolo.localita
  def test_pagina_senza_regione_ma_nel_poligono_entra(corpus_piccolo):
      assert "Collio" in corpus_piccolo.localita
  def test_risolvi_alias_e_varianti(corpus_piccolo):
      r = corpus_piccolo.risolvi
      assert r("Trst") == r("trieste") == "Trieste"
      assert r("Grado") == "Grado (Italia)"
      assert r("gorizzia") == "Gorizia"
      assert r("Cormons") is None and r("Bled") is None
  def test_suggerimenti(corpus_piccolo):
      assert "Gorizia" in corpus_piccolo.suggerisci("Goriza")
  def test_figlie_di_trieste(corpus_piccolo):
      assert {"Centro di Trieste", "Opicina"} <= corpus_piccolo.figlie("Trieste")
      assert "Duino" not in corpus_piccolo.figlie("Carso triestino")
  ```
  La fixture `corpus_piccolo` costruisce pagine sintetiche minime (quickbar/footer/coordinate e intro "è un distretto della città di [[Trieste]]") per: Cividale, Trieste, Centro di Trieste, Opicina ("frazione di Trieste"), Gorizia, Grado (Italia), Collio (solo coordinate nel FVG, nessuna regione), Venezia (Regione Veneto), Dolomiti, Carso triestino (area), Duino, la pagina regionale; più redirect "Trst"→Trieste e "Grado"→"Grado (Italia)".
- [ ] **Step 3: Eseguire** `pytest tests/test_geo.py tests/test_corpus.py -v` → FAIL.
- [ ] **Step 4: Implementare `geo.py` e `corpus.py`.** Regola di inclusione della spec §4: regione dichiarata FVG, **oppure** coordinate nel poligono e nessuna altra regione/stato dichiarati; più la pagina regionale; esclusi `{"Dolomiti", "Val Visdende"}`. `url` = `https://it.wikivoyage.org/wiki/` + titolo con `_`. Alias = redirect verso pagine incluse + titolo senza parentesi di disambiguazione, chiavi normalizzate. `risolvi`: esatto normalizzato → alias → `difflib.get_close_matches(cutoff=0.85)` solo se il risultato è unico. `suggerisci`: cutoff 0.6. `madre`: intro che contiene "distretto"/"frazione"/"quartiere" + link a una pagina del corpus; le aree non sono madri.
- [ ] **Step 5: Eseguire** → PASS.
- [ ] **Step 6: Test lento sul dump vero:** il corpus ha tra 130 e 160 località; contiene Opicina, Centro di Trieste, Collio; non contiene Venezia né Dolomiti; `figlie("Trieste")` contiene Centro di Trieste e Periferia nord di Trieste. → PASS.
- [ ] **Step 7: Commit** (con ok): `feat(rag): selezione del corpus FVG, alias e località madre`

### Task 4: Arricchimento (mesi, al coperto, eventi regionali)

**Files:**
- Create: `rag/src/rag_fvg/arricchimento.py`
- Test: `rag/tests/test_arricchimento.py`

**Interfaces:**
- Consumes: `Scheda`, `Blocco` (Task 2); `Corpus.risolvi` (Task 3).
- Produces: `estrai_mesi(testo: str) -> list[int]` (ordinati, senza duplicati); `classifica_al_coperto(scheda: Scheda) -> Literal["sì", "no", "non so"]`; `EventoRegionale(testo: str, localita: str | None, luoghi_citati: list[str], mesi: list[int])`; `dividi_eventi_regionali(blocco: Blocco, corpus: Corpus) -> list[EventoRegionale]` (una voce per riga dell'elenco puntato).

- [ ] **Step 1: Scrivere i test che falliscono.**
  ```python
  @pytest.mark.parametrize("testo,mesi", [
      ("durante il mese di luglio", [7]),
      ("Secondo e terzo fine settimana di luglio", [7]),
      ("seconda metà di agosto", [8]),
      ("tra giugno e luglio", [6, 7]),
      ("da giugno a settembre", [6, 7, 8, 9]),
      ("in primavera", [3, 4, 5]),
      ("la prima domenica dopo Ferragosto", [8]),
      ("per l'Epifania", [1]),
      ("IN OTTOBRE", [10]),
      ("guigno a settembre", [9]),       # refuso nella fonte: si prende solo ciò che si riconosce
      ("", []),
  ])
  def test_estrai_mesi(testo, mesi):
      assert estrai_mesi(testo) == mesi
  @pytest.mark.parametrize("tipo,nome,atteso", [
      ("see", "Museo Revoltella", "sì"), ("see", "Duomo di Venzone", "sì"),
      ("see", "Grotta Gigante", "sì"), ("eat", "Trattoria Alla Laguna", "sì"),
      ("see", "Ponte del Diavolo", "no"), ("see", "Lago del Predil", "no"),
      ("do", "Sentiero dei Bambini", "no"), ("see", "Palazzo Pretorio", "non so"),
  ])
  def test_al_coperto(tipo, nome, atteso):
      assert classifica_al_coperto(Scheda(tipo, nome, {}, None, None)) == atteso
  def test_eventi_regionali(corpus_piccolo):
      b = Blocco("Eventi e feste", None, "* Mittelfest - A [[Cividale del Friuli]] (UD) in luglio.\n* Festa Provinciale dell'Uva - A Cormons (GO) in settembre.", [])
      cividale, cormons = dividi_eventi_regionali(b, corpus_piccolo)
      assert (cividale.localita, cividale.mesi) == ("Cividale del Friuli", [7])
      assert cormons.localita is None and cormons.luoghi_citati == ["Cormons"] and cormons.mesi == [9]
  ```
- [ ] **Step 2: Eseguire** → FAIL.
- [ ] **Step 3: Implementare.** Mesi: dizionario dei 12 nomi + "primavera/estate/autunno/inverno", "ferragosto"→8, "epifania"→1, "natale"→12; intervalli "da X a Y" e "tra X e Y" inclusivi; confronto su testo normalizzato. Al coperto: tipi `eat/drink/sleep/buy` → sì; altrimenti parole chiave nel nome normalizzato (sì: museo, chiesa, duomo, cattedrale, basilica, santuario, oratorio, battistero, sinagoga, tempio, teatro, cinema, biblioteca, grotta, terme, acquario, aquario, mummie; no: parco, giardino, sentiero, lago, laghi, spiaggia, ponte, monte, riserva, piazza, porta, cascata, passeggiata, percorso, pista, falesia, orrido, foresta, diga, baia, molo, anello, escursione); altrimenti "non so". Eventi: località = primo link o nome che `corpus.risolvi` riconosce; `luoghi_citati` = nomi dopo "A "/"ad " non risolti.
- [ ] **Step 4: Eseguire** → PASS.
- [ ] **Step 5: Commit** (con ok): `feat(rag): mesi, al_coperto ed eventi regionali`

### Task 5: Chunking e id

**Files:**
- Create: `rag/src/rag_fvg/chunking.py`
- Test: `rag/tests/test_chunking.py`

**Interfaces:**
- Consumes: `Blocco`, `Scheda` (Task 2); `Corpus`, `Localita` (Task 3); funzioni di Task 4.
- Produces: dataclass `Chunk(id: str, tipo: Literal["scheda", "testo"], localita: str, localita_madre: str | None, sezione: str, sottosezione: str | None, url: str, testo: str, nome: str | None, lat: float | None, lon: float | None, coordinate_approssimative: bool, mesi: list[int], al_coperto: str | None, info: dict[str, str], citata_in: list[str], fonte_pagina: str, luoghi_citati: list[str])` con `payload() -> dict`; `ParametriChunk(token: int = 250, overlap: float = 0.15)`; `chunk_pagina(titolo: str, blocchi: list[Blocco], corpus: Corpus, contatore: Callable[[str], int], parametri: ParametriChunk) -> list[Chunk]`; `chunk_corpus(corpus: Corpus, contatore, parametri) -> list[Chunk]` (include gli eventi regionali divisi, Task 4); `assegna_id(chunks: list[Chunk]) -> list[Chunk]`.

- [ ] **Step 1: Scrivere i test che falliscono** (contatore finto: 1 token = 1 parola).
  ```python
  def test_una_scheda_un_chunk_con_intestazione(chunks_cividale):
      t = next(c for c in chunks_cividale if c.nome == "Tempietto longobardo")
      assert t.tipo == "scheda" and t.testo.startswith("Cividale del Friuli › Cosa vedere\n")
      assert "Oratorio di Santa Maria in Valle" in t.testo and t.coordinate_approssimative is False
  def test_scheda_senza_coordinate_prende_quelle_del_paese(chunks_cividale):
      c = next(c for c in chunks_cividale if c.nome == "Al Campanile")
      assert (c.lat, c.lon) == (46.0905, 13.435) and c.coordinate_approssimative
      assert c.info == {"sito": "http://alcampanile.com", "indirizzo": "Via G. B. Candotti 4"}
  def test_testo_libero_rispetta_lunghezza_e_sezioni(chunks_lunghi):
      testi = [c for c in chunks_lunghi if c.tipo == "testo"]
      assert all(len(c.testo.split()) <= 250 + 12 for c in testi)   # 12 = intestazione
      assert len({(c.sezione, c.sottosezione) for c in testi}) == len({c.testo.split("\n")[0] for c in testi})
  def test_overlap(chunks_lunghi):
      a, b = [c for c in chunks_lunghi if c.tipo == "testo" and c.sezione == "Da sapere"][:2]
      corpo_a, corpo_b = a.testo.split("\n", 1)[1], b.testo.split("\n", 1)[1]
      ultima_frase_a = re.split(r"(?<=[.!?])\s+", corpo_a)[-1]
      assert corpo_b.startswith(ultima_frase_a)                      # il chunk B riparte dalle ultime frasi di A
      assert len(ultima_frase_a.split()) <= 0.15 * 250 * 2           # overlap dell'ordine del 15%, non di più
  def test_id_stabili_e_unici(chunks_cividale):
      ids = [c.id for c in chunks_cividale]
      assert len(ids) == len(set(ids)) and "Cividale_del_Friuli#Cosa_vedere#1" in ids
      assert ids == [c.id for c in rifai_chunks_cividale()]
  def test_evento_regionale_attribuito(chunks_regione):
      m = next(c for c in chunks_regione if "Mittelfest" in c.testo)
      assert m.localita == "Cividale del Friuli" and m.fonte_pagina == "Friuli-Venezia Giulia" and m.mesi == [7]
      assert m.url.endswith("/Friuli-Venezia_Giulia")
  def test_quartiere_ha_localita_madre(chunks_centro_trieste):
      assert all(c.localita_madre == "Trieste" for c in chunks_centro_trieste)
  ```
  La fixture `chunks_lunghi` usa una sezione "Da sapere" di ~600 parole in frasi da ~20 parole, senza righe vuote.
- [ ] **Step 2: Eseguire** → FAIL.
- [ ] **Step 3: Implementare.** Testo della scheda = intestazione + campi in ordine `nome, alt, descrizione, indirizzo, orari, prezzo`; `info` = campi presenti fra `orari, prezzo, tel, email, sito, indirizzo`. Testo libero: split su righe vuote (paragrafi), poi su `(?<=[.!?])\s+` se un paragrafo supera il limite; accumulo fino a `token`; il chunk successivo riparte dalle ultime frasi che coprono ≥ `overlap × token`. `al_coperto` solo per le schede; `mesi` solo per la sezione "Eventi e feste". La sezione "Introduzione" della pagina regionale e dei paesi è testo libero normale.
- [ ] **Step 4: Eseguire** → PASS.
- [ ] **Step 5: Commit** (con ok): `feat(rag): chunk di schede e testo libero con id stabili`

### Task 6: Dedup delle schede

**Files:**
- Create: `rag/src/rag_fvg/dedup.py`
- Test: `rag/tests/test_dedup.py`

**Interfaces:**
- Consumes: `Chunk` (Task 5), `distanza_km` (Task 3), `Corpus`.
- Produces: `deduplica(chunks: list[Chunk], corpus: Corpus) -> list[Chunk]` (stesso ordine relativo; ri-assegna gli id con `assegna_id`).

- [ ] **Step 1: Scrivere i test che falliscono.**
  ```python
  def test_aeroporto_in_tre_pagine_diventa_uno(corpus_piccolo):
      out = deduplica([scheda("Aeroporto Friuli-Venezia Giulia", loc, 45.8275, 13.4722) for loc in ("Sauris", "Venzone", "Aquileia")], corpus_piccolo)
      assert len(out) == 1 and sorted([out[0].localita] + out[0].citata_in) == ["Aquileia", "Sauris", "Venzone"]
  def test_copia_tenuta_e_la_pagina_piu_vicina(corpus_piccolo):
      out = deduplica([scheda("Grotta Gigante", "Carso triestino", 45.7093, 13.7640), scheda("Grotta Gigante", "Borgo Grotta Gigante", 45.7093, 13.7640)], corpus_piccolo)
      assert out[0].localita == "Borgo Grotta Gigante" and out[0].citata_in == ["Carso triestino"]
  def test_stesso_nome_lontano_non_si_fonde(corpus_piccolo):
      out = deduplica([scheda("Castello", "Udine", 46.0656, 13.2384), scheda("Castello", "Gorizia", 45.9440, 13.6290)], corpus_piccolo)
      assert len(out) == 2
  def test_senza_coordinate_proprie_solo_stessa_localita(corpus_piccolo):
      a = scheda("Poste italiane", "Sauris", None, None); b = scheda("Poste italiane", "Venzone", None, None)
      assert len(deduplica([a, b], corpus_piccolo)) == 2
  ```
- [ ] **Step 2: Eseguire** → FAIL.
- [ ] **Step 3: Implementare.** Raggruppare per `normalizza(nome)`; dentro il gruppo unire le schede con coordinate proprie entro 0,1 km (e quelle senza coordinate proprie solo se della stessa località). Copia tenuta: la località con le coordinate più vicine alla scheda; a parità, la prima. Unire `info` prendendo i campi mancanti dalle altre copie. Solo i chunk `tipo == "scheda"`.
- [ ] **Step 4: Eseguire** → PASS.
- [ ] **Step 5: Commit** (con ok): `feat(rag): dedup delle schede con citata_in`

### Task 7: Embedding

**Files:**
- Create: `rag/src/rag_fvg/embedding.py`
- Test: `rag/tests/test_embedding.py`

**Interfaces:**
- Produces: `Vettori(dense: list[float], sparse: dict[int, float] | None)`; protocollo `Embedder` con `nome: str`, `dim: int`, `max_token: int`, `ha_sparse: bool`, `codifica_documenti(testi: list[str]) -> list[Vettori]`, `codifica_query(testo: str) -> Vettori`, `conta_token(testo: str) -> int`; `EmbedderFinto(dim: int = 16)` (deterministico, sparse = conteggio parole hashate; per i test); `BgeM3(cartella_modelli: Path)`; `crea_embedder(nome: str, cartella_modelli: Path) -> Embedder`; protocollo `Reranker` con `punteggi(query: str, testi: list[str]) -> list[float]` (0–1); `RerankerFinto`; `BgeReranker(cartella_modelli: Path)`.

- [ ] **Step 1: Scrivere i test che falliscono.**
  ```python
  def test_finto_deterministico():
      e = EmbedderFinto()
      assert e.codifica_query("lago") == e.codifica_query("lago") and len(e.codifica_query("lago").dense) == 16
  @pytest.mark.lento
  def test_bge_m3_dense_e_sparse(cartella_modelli):
      e = crea_embedder("bge-m3", cartella_modelli)
      v = e.codifica_query("musei a Trieste")
      assert len(v.dense) == 1024 and v.sparse and e.max_token == 8192
  @pytest.mark.lento
  def test_semantica_minima(cartella_modelli):
      e = crea_embedder("bge-m3", cartella_modelli)
      q = e.codifica_query("cosa fare se piove")
      museo, spiaggia = e.codifica_documenti(["Museo d'arte al chiuso", "Spiaggia all'aperto"])
      assert coseno(q.dense, museo.dense) > coseno(q.dense, spiaggia.dense)
  @pytest.mark.lento
  def test_reranker_ordina(cartella_modelli):
      r = BgeReranker(cartella_modelli)
      a, b = r.punteggi("orari della Grotta Gigante", ["Grotta Gigante: aperta mar-dom", "Pizzeria a Grado"])
      assert 0 <= b < a <= 1
  ```
- [ ] **Step 2: Eseguire** `pytest tests/test_embedding.py -v` → FAIL; poi `-m lento` → FAIL.
- [ ] **Step 3: Implementare.** `BgeM3` con `FlagEmbedding.BGEM3FlagModel("BAAI/bge-m3", use_fp16=False)`, `return_dense=True, return_sparse=True`, `cache_folder` = cartella modelli; `conta_token` col suo tokenizer. `BgeReranker` con `FlagReranker("BAAI/bge-reranker-v2-m3")` e `normalize=True`. Nomi accettati da `crea_embedder` in questo task: `"finto"`, `"bge-m3"` (le varianti arrivano in Task 12).
- [ ] **Step 4: Eseguire** entrambi → PASS (il primo `-m lento` scarica i modelli, ~4 GB).
- [ ] **Step 4b (aggiunto 2026-12-01, spec §12):** download solo dei file necessari in `RAG_CARTELLA_MODELLI`
  (`C:\Users\EliaMezzasalma\modelli_hf`); cache dei vettori dei chunk in `data/rag/` (modello + id + hash del testo);
  misure in `valutazione/misure_embedding.py` → `valutazione/risultati/misure_embedding.md`: token veri bge-m3 (schede /
  testo, rapporto token/parole), latenza query e reranking di 20 (mediana, p95), ingestion (tempo, chunk/s, RAM),
  bilancio sul tetto di 2 s, anteprima recall@5/10 e MRR solo densa e densa + reranking dei primi 20 (in memoria).
- [ ] **Step 5: Commit** (con ok): `feat(rag): embedding bge-m3 e reranker`

### Task 8: Indice Qdrant, ColBERT, quanti risultati (riscritto 2026-12-06 sulla spec §13)

Il vecchio Task 8 (`Indice.cerca(modo=...)` con RRF) è superato: la ricerca vive già in `Motore` (`ricerca.py`) con
`IndiceMemoria`; Qdrant entra **dietro la stessa interfaccia** e porta i vettori ColBERT. Sette sotto-task, uno alla volta,
ognuno chiuso da revisione e ok dell'utente. Comandi da `rag/` con il `.venv` del progetto e `PYTHONIOENCODING=utf-8`.

**Interfacce del Task 8 (tutte le sotto-task le usano con questi nomi):**
- `embedding.py`: nel protocollo `Embedder` si aggiungono `ha_colbert: bool`, `codifica_colbert(testi: list[str]) -> list[np.ndarray]`
  (una matrice `float32` (n_token, dim) per testo, righe normalizzate), `codifica_colbert_query(testo: str) -> np.ndarray`;
  `maxsim(q: np.ndarray, d: np.ndarray) -> float` = media sui token della query del massimo prodotto scalare (in [-1, 1]);
  `colbert_con_cache(embedder, elementi: list[tuple[str, str]], cartella: Path) -> list[np.ndarray]` (file
  `colbert_<nome>.npz`, stesso criterio di `codifica_con_cache`: id + hash del testo).
- `indice.py` (nuovo): `IndiceQdrant(client: QdrantClient, collezione: str, chunks: list[Chunk])` con
  `classmethod costruisci(client, collezione, chunks, vettori: list[Vettori], colbert: list[np.ndarray] | None, ricrea: bool = False) -> IndiceQdrant`,
  `esiste() -> bool`, `conta() -> int`, `somiglianze(v: Vettori, ammessi: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]`,
  `colbert(q: np.ndarray, candidati: list[int]) -> np.ndarray`; `apri_indice(chunks, vettori, colbert, nome_embedder: str, percorso: Path | None = None, url: str | None = None) -> IndiceQdrant`
  (collezione `fvg_<nome_embedder>`, ricreata se `conta() != len(chunks)` o se gli id non coincidono).
- `ricerca.py`: `IndiceMemoria(chunks, vettori, colbert: list[np.ndarray] | None = None)` con le stesse
  `somiglianze(v, ammessi=None)` e `colbert(q, candidati)`; `Motore.cerca(..., k: int | None = None)` e
  `Motore.cerca_luoghi(..., k: int | None = None)` (`None` = automatico, un intero 1–20 vince); nuovi `Parametri`:
  `colbert_n: int = 0` (0 = spento), `colbert_peso: float | None = None` (None = variante a, solo ColBERT; numero = variante b),
  `coda_colbert: float = 0.1`, `colbert_elenchi: bool = False`.
- `domanda.py`: `Analisi.quanti: int = 3` (1 o 3).
- Etichette nei YAML: campo `quanti: 1` o `quanti: 3` su ogni domanda con risposta.

**Review Focus del Task 8** (oltre a quello generale; ogni riga ha il suo test nella sotto-task indicata):
1. **Collezione vecchia** (chunk cambiati dopo una correzione, collezione Qdrant di prima) → `apri_indice` la ricrea, mai risultati
   da chunk che non esistono più. Test in 8.3.
2. **Filtri che non ammettono nessun chunk** (maschera tutta `False`) → `nessun_risultato`, nessuna chiamata a Qdrant con un elenco
   di id vuoto. Test in 8.3.
3. **Domanda senza parole** ("???", solo spazi dopo la località) → nessun crash in ColBERT (matrice della query vuota = punteggio 0).
   Test in 8.2 e 8.5.
4. **Qdrant incorporato già aperto da un altro processo** (prova a mano e misure insieme) → messaggio chiaro che dice di chiudere
   l'altro, non un traceback di portalocker. Test in 8.3.
5. **`k` passato dall'agente** (anche 1 per una domanda "generica", 5 per una precisa) → vince sempre sul k automatico; `k=0`/`k=21`
   ancora `parametri_non_validi`. Test in 8.4.

---

#### Task 8.1: Etichette `quanti` (da approvare dall'utente)

**Files:** Modify: `valutazione/domande.yaml`, `valutazione/domande_bozza_2.yaml`, `valutazione/scheda_5.yaml`,
`valutazione/scheda_6.yaml`, `valutazione/conversazioni.yaml` (per turno); `esplorazione/verifica_domande.py`.

- [ ] **Step 1:** aggiungere `quanti: 1|3` a ogni domanda (o turno) con risposta, con la regola della spec §13.2: 1 = una cosa precisa
  e già nominata (orario, prezzo, come arrivare, un luogo per nome); 3 = scegliere in una categoria (dove mangiare, cosa vedere,
  dormire, eventi, "qualche…", plurali); dubbio = 3. Le domande `nessun_risultato` non hanno etichetta.
- [ ] **Step 2:** `verifica_domande.py` controlla che ogni domanda con risposta abbia `quanti` in {1, 3}. Eseguire → 0 problemi.
- [ ] **Step 3:** mostrare all'utente l'elenco a gruppi (una riga: id, domanda, etichetta), prima i casi dubbi; correggere secondo le
  sue risposte. **Nessuna misura con `quanti` prima della sua approvazione.**
- [ ] **Step 4: Commit** (con ok): `task 8.1: etichette quanti nei set di domande`

#### Task 8.2: Vettori ColBERT di bge-m3

**Files:** Modify: `rag/src/rag_fvg/embedding.py`; Test: `rag/tests/test_embedding.py`.

- [ ] **Step 1: Test che falliscono.**
  ```python
  def test_finto_colbert_una_riga_per_parola():
      e = EmbedderFinto()
      m = e.codifica_colbert(["museo del vino"])[0]
      assert e.ha_colbert and m.shape == (3, 16) and np.allclose(np.linalg.norm(m, axis=1), 1)
  def test_maxsim_testo_uguale_vale_uno():
      e = EmbedderFinto()
      assert maxsim(e.codifica_colbert_query("museo"), e.codifica_colbert(["museo"])[0]) == pytest.approx(1.0)
  def test_maxsim_query_vuota():
      assert maxsim(np.zeros((0, 16), np.float32), np.ones((2, 16), np.float32)) == 0.0
  def test_cache_colbert_identica(tmp_path):
      e, el = EmbedderFinto(), [("a", "museo"), ("b", "spiaggia di Grado")]
      prima = colbert_con_cache(e, el, tmp_path)
      dopo = colbert_con_cache(e, el, tmp_path)
      assert all(np.array_equal(x, y) for x, y in zip(prima, dopo))
  @pytest.mark.lento
  def test_bge_m3_colbert(cartella_modelli):
      e = crea_embedder("bge-m3", cartella_modelli)
      q = e.codifica_colbert_query("musei a Trieste")
      museo, spiaggia = e.codifica_colbert(["Museo Revoltella, galleria d'arte a Trieste", "Spiaggia libera di Grado"])
      assert q.shape[1] == 1024 and maxsim(q, museo) > maxsim(q, spiaggia)
  ```
- [ ] **Step 2:** `pytest tests/test_embedding.py -v` → FAIL (anche `-m lento`).
- [ ] **Step 3: Implementare.** `BgeM3`: `encode(..., return_colbert_vecs=True)` (solo nelle due funzioni ColBERT, così la codifica
  densa/sparsa resta identica a oggi); righe già normalizzate da FlagEmbedding, da verificare e normalizzare se non lo sono.
  `EmbedderFinto`: una riga per parola (il vettore pseudo-casuale della parola, normalizzato). Cache in `float16` sul disco
  (scelta per lo spazio, §13.4), restituita come `float32`; la differenza va sotto 1e-3 nei punteggi `maxsim` (test lento).
- [ ] **Step 4:** test veloci e lenti → PASS; misurare e annotare tempo, RAM e dimensione del file della cache ColBERT su tutti i chunk.
- [ ] **Step 5: Commit** (con ok): `task 8.2: vettori ColBERT di bge-m3 con cache`

#### Task 8.3: `IndiceQdrant` equivalente a `IndiceMemoria`

**Files:** Create: `rag/src/rag_fvg/indice.py`, `rag/tests/test_indice.py`; Modify: `rag/src/rag_fvg/ricerca.py` (`IndiceMemoria`
con `ammessi` e `colbert`; `Motore` passa la maschera a `somiglianze`), `rag/src/rag_fvg/config.py` (`RAG_QDRANT_PERCORSO`, default
`data/rag/qdrant`; `RAG_QDRANT_URL`, default vuoto = incorporato).

- [ ] **Step 1: Test che falliscono** (`QdrantClient(":memory:")`, `EmbedderFinto`, i chunk sintetici di `test_ricerca.py`, da
  spostare in una fixture di `conftest.py`).
  ```python
  def test_somiglianze_uguali_alla_memoria(chunks_finti, vettori_finti):
      q = IndiceQdrant.costruisci(QdrantClient(":memory:"), "t", chunks_finti, vettori_finti, None)
      m = IndiceMemoria(chunks_finti, vettori_finti)
      v = EmbedderFinto().codifica_query("museo a Cividale")
      for a, b in zip(q.somiglianze(v), m.somiglianze(v)):
          assert np.allclose(a, b, atol=1e-4)
  def test_ammessi_limita_i_chunk(...):       # fuori dalla maschera il punteggio è 0, dentro uguale alla memoria
  def test_maschera_vuota_non_chiama_qdrant(...):  # ammessi tutto False -> due array di zeri, nessuna query
  def test_colbert_uguale_a_maxsim(...):      # q.colbert(mq, [0, 2]) == [maxsim(mq, colbert[0]), maxsim(mq, colbert[2])]
  def test_apri_indice_ricrea_se_i_chunk_cambiano(tmp_path, ...):  # chunk tolto -> conta() == nuovi, id vecchio assente
  def test_motore_con_qdrant_stessi_risultati(...):  # i test di test_ricerca.py ripetuti con IndiceQdrant (parametrize)
  def test_percorso_gia_in_uso(tmp_path, ...):  # secondo apri_indice sullo stesso percorso -> RuntimeError col messaggio "già aperto"
  ```
- [ ] **Step 2:** `pytest tests/test_indice.py tests/test_ricerca.py -v` → FAIL.
- [ ] **Step 3: Implementare.** Vettori nominati `dense` (coseno), `sparse` (`SparseVectorParams`), `colbert` (multivettore
  `MultiVectorComparator.MAX_SIM`, `hnsw_config=HnswConfigDiff(m=0)`), point id = UUID5 dell'`id` del chunk, payload =
  `Chunk.payload()` più `n` (posizione nella lista) e indici payload su località (con `citata_in` e madre), sezione, mesi,
  `al_coperto`, posizione (geo). `somiglianze`: due `query_points` esatti (`SearchParams(exact=True)`), su `dense` e `sparse`,
  `limit` = numero di chunk ammessi, filtro `HasIdCondition` con gli id ammessi (omesso se la maschera è tutta vera); i punteggi tornano
  negli array per posizione `n`. Il filtro per id garantisce l'equivalenza con `_maschera` (scelta del piano; i filtri per
  payload restano disponibili per il Task 11). `colbert`: `query_points` su `colbert` con `HasIdCondition` sui candidati, punteggio
  diviso per il numero di righe della query (così coincide con `maxsim`). Upsert a lotti di 64.
- [ ] **Step 4:** test → PASS; tutti i test veloci → PASS.
- [ ] **Step 5: Equivalenza sul corpus vero.** `valutazione/misure_indice.py` (nuovo, riusa `prove()` e `valuta()` di
  `misure_ricerca.py`): stessi risultati, stesso ordine, punteggi entro 1e-4 fra `IndiceMemoria` e `IndiceQdrant` (incorporato) su
  tutti i gruppi e sulle schede 5 e 6, con `Parametri()` attuali e k = 5. Atteso: 0 differenze; ognuna va spiegata prima di
  andare avanti. Annotare tempo per ricerca (mediana, p95) con e senza filtri: se il p95 senza filtri supera 2 s, fermarsi e
  riferire (spec §13.3, primi N candidati).
- [ ] **Step 6:** `sistema_rag.py` e `misure_ricerca.py` usano `apri_indice` (incorporato); `--scheda 5` e `--scheda 6` → ancora
  15/15 e 5/5.
- [ ] **Step 7: Commit** (con ok): `task 8.3: indice Qdrant equivalente all'indice in memoria`

#### Task 8.4: k automatico

**Files:** Modify: `rag/src/rag_fvg/domanda.py`, `rag/src/rag_fvg/ricerca.py`; Test: `rag/tests/test_domanda.py`, `rag/tests/test_ricerca.py`.

- [ ] **Step 1: Test che falliscono.**
  ```python
  @pytest.mark.parametrize("domanda,quanti", [
      ("orari del museo archeologico di Aquileia", 1), ("quanto costa la telecabina del Lussari", 1),
      ("è a pagamento la Risiera?", 1), ("come arrivo a Valvasone in treno?", 1),
      ("vorrei mangiare a cividal", 3), ("dimmi qualche ristorante", 3), ("cosa vedere a Maniago", 3),
      ("eventi a Pordenone a luglio", 3), ("csa è da vedr a manniago", 3), ("Wo kann man im Winter langlaufen?", 3)])
  def test_quanti(corpus_piccolo, domanda, quanti): ...   # analizza_domanda(...).quanti == quanti
  def test_k_automatico_limita_i_risultati(motore):        # domanda precisa -> al massimo 1; generica -> al massimo 3
  def test_k_esplicito_vince(motore):                     # cerca_luoghi(domanda precisa, k=5) puo' dare piu' di 1; k=1 su generica -> 1
  def test_k_fuori_intervallo(motore):                    # k=0 e k=21 -> parametri_non_validi (k=None valido)
  ```
- [ ] **Step 2:** → FAIL.
- [ ] **Step 3: Implementare** `quanti` in `analizza_domanda` coi segnali che l'analisi ha già (`generica`, `sezione`, `ATTRIBUTI`,
  plurali, "qualche/alcuni/alcune/dei/delle/degli/quali/consigli", `straniera`): 1 solo con un segnale di cosa precisa e nessun
  segnale di categoria, altrimenti 3. `Motore.cerca` usa `k if k is not None else a.quanti`. Il `k` di default diventa `None`
  anche in `cerca_luoghi`; aggiornare la riga di `k` nei vincoli globali e il formato nel README.
- [ ] **Step 4:** test → PASS; tutti i veloci → PASS.
- [ ] **Step 5:** in `misure_indice.py` accuratezza di `quanti` sulle etichette approvate in 8.1 (per gruppo, con l'elenco delle
  domande sbagliate). Le regole si correggono per categorie di errore, mai per una domanda singola.
- [ ] **Step 6: Commit** (con ok): `task 8.4: quanti risultati deciso dalla domanda`

#### Task 8.5: ColBERT come riordino

**Files:** Modify: `rag/src/rag_fvg/ricerca.py`; Test: `rag/tests/test_ricerca.py`.

- [ ] **Step 1: Test che falliscono** (con `EmbedderFinto` e `IndiceMemoria(..., colbert=...)`).
  ```python
  def test_colbert_spento_risultati_identici(...):   # colbert_n=0 -> stessi risultati e punteggi di oggi
  def test_colbert_variante_a_ordina_per_maxsim(...): # colbert_n=10, colbert_peso=None -> ordine = maxsim decrescente fra i primi 10
  def test_colbert_variante_b_somma(...):            # colbert_peso=0.5 -> ordine per punti + 0.5*maxsim
  def test_colbert_non_salva_le_respinte(...):       # domanda sotto soglia -> nessun risultato anche con colbert acceso
  def test_colbert_non_tocca_gli_elenchi(...):       # colbert_elenchi=False -> elenco generico uguale a colbert spento
  def test_colbert_domanda_senza_parole(...):        # "???" con colbert acceso -> nessun crash
  ```
- [ ] **Step 2:** → FAIL.
- [ ] **Step 3: Implementare** in `Motore._ordina`/`cerca`: dopo la soglia, i primi `colbert_n` per `punti` ricevono `maxsim` della
  query **corretta** (`a.corretto`); il resto esce. Ordine e coda sul punteggio che ordina: variante a `maxsim` con coda
  `coda_colbert`, variante b `punti + colbert_peso * maxsim` con `coda`. La soglia resta su `pura`. `punteggio` restituito: in b diviso
  per `1 + colbert_peso` (resta in 0–1 come oggi), in a `maxsim`.
- [ ] **Step 4:** test → PASS; tutti i veloci → PASS.
- [ ] **Step 5: Commit** (con ok): `task 8.5: riordino ColBERT (spento di default)`

#### Task 8.6: Diagnosi del caso Cividale e coda più severa

**Files:** Create: `esplorazione/diagnosi_coda.py`; Modify: `rag/src/rag_fvg/ricerca.py`; Test: `rag/tests/test_ricerca.py`.

- [ ] **Step 1: Diagnosi** (`diagnosi_coda.py`, corpus vero): per "vorrei mangiare a cividal" e per tutte le domande con
  `quanti: 3` dei set, stampare analisi (`generica`, `sezione`, `localita`), se si entra in modalità `elenco`, i primi 8 con `punti`,
  `pura`, sezione, e quali sono "fuori tema" (sezione non fra quelle degli attesi). Domande da rispondere: perché "vorrei mangiare"
  non diventa un elenco di Dove mangiare; perché la coda di 0,2 non taglia i 0,80; quante altre domande hanno lo stesso schema.
- [ ] **Step 2: Riferire all'utente** cause e una regola generale proposta (con i numeri attesi), **senza implementare**. Si va avanti
  solo con il suo ok.
- [ ] **Step 3:** test che fallisce con un caso sintetico dello stesso schema (non la domanda di Cividale copiata), poi
  implementare la regola approvata, test → PASS, tutti i veloci → PASS.
- [ ] **Step 4:** in `misure_indice.py` la colonna **fuori tema mostrati** (domande con k = 3: risultati la cui sezione non è fra
  quelle degli attesi) e il controllo dei criteri §13.7: colpite ufficiali al massimo −1 su 43 con k = 5, nessuna in meno su refusi e
  conversazioni, respinte mai in aumento.
- [ ] **Step 5: Commit** (con ok): `task 8.6: coda piu' severa per i fuori tema`

#### Task 8.7: Misure finali e scelta di ColBERT

**Files:** Modify: `valutazione/misure_indice.py` → `valutazione/risultati/misure_indice.md`; `esplorazione/sistema_rag.py`;
`README.md` (Scelte tecniche e motivazioni), spec §13 (esiti), `handoff.md`.

- [ ] **Step 1:** ingestion completa con ColBERT su Qdrant incorporato: tempo, RAM di picco, spazio su disco, con e senza `colbert`.
- [ ] **Step 2:** tabella §13.6 per ogni gruppo e configurazione: memoria / Qdrant / Qdrant + ColBERT (a; b con w = 0,3 / 0,5 / 1,0;
  N = 10 / 20 / 50; elenchi con e senza), tutte con k automatico e la coda di 8.6; colonne R@1, MRR, colpite (lette con k = 5),
  negative, respinte, risultati medi, fuori tema mostrati, accuratezza di `quanti`, tempo mediana e p95. La coda della variante a
  (`coda_colbert`) si tara sull'ufficiale e si verifica sugli altri gruppi.
- [ ] **Step 3:** `sistema_rag.py --scheda` stampa due letture (k = 5 e k automatico). Schede 5 e 6 con k = 5 → ancora 15/15 e 5/5.
- [ ] **Step 4: Scelta coi criteri §13.7** (R@1 più alto sulle 43 ufficiali; refusi R@1 ≥ 0,871; respinte mai in aumento; a parità,
  più veloce e più semplice) e tetto 2 s al p95. Presentare all'utente la tabella e la variante che vince; **ColBERT si accende di
  default solo con il suo ok**. Poi README (scelta, alternative, numeri, limiti), spec §13 (esiti), handoff.
- [ ] **Step 5: Commit** (con ok): `task 8.7: misure del task 8 e scelta del riordino`

### Task 9: `cerca_luoghi` come prodotto e località scritte male (riscritto 2026-12-08 sulla spec §14)

Il vecchio Task 9 è in gran parte superato: `Motore.cerca_luoghi` esiste già (`ricerca.py`, Task 7–8) con validazione, filtri,
k automatico, soglia, coda ed errori. Restano: motore che parte da **dati salvati** (spec §14.3), errore `indice_mancante`, e le
**località scritte male** nel filtro e nei nomi di una parola sola (§14.4), con le misure §14.5 e le soglie §14.8. Cinque sotto-task,
in ordine; comandi da `rag/` con il `.venv` del progetto e `PYTHONIOENCODING=utf-8`. **Niente commit né push senza l'ok
dell'utente** (alla fine si propone un commit unico o per sotto-task: decide lui).

**Interfacce del Task 9 (tutte le sotto-task le usano con questi nomi):**
- `corpus.py`: `Corpus.salva(percorso: Path) -> None`, `classmethod Corpus.da_file(percorso: Path) -> Corpus`;
  `Corpus.risolvi_esatto(nome: str) -> str | None` = `risolvi` senza la parte di correzione (`difflib` e lettere scambiate): nome
  esatto, alias, prefisso unico, testa geografica. `risolvi` resta com'è e lo usa **solo l'arricchimento** (ingestion: i chunk e gli
  `id` non cambiano); domanda, filtri e `figlie` passano a `risolvi_esatto` + regola dei refusi.
- `chunking.py`: `salva_chunk(chunks: list[Chunk], percorso: Path) -> None`, `carica_chunk(percorso: Path) -> list[Chunk]` (JSON
  Lines, un `Chunk.payload()` per riga, UTF-8).
- `prodotto.py` (nuovo): `Manifesto(modello: str, token: int, overlap: float, collezione: str, dump: str, chunk: int)` (dataclass,
  file `manifesto.json` accanto agli altri); `scrivi_dati(cartella: Path, corpus: Corpus, chunks: list[Chunk], manifesto: Manifesto) -> None`;
  `crea_motore(impostazioni: Impostazioni | None = None, embedder: Embedder | None = None) -> Motore | MotoreMancante`;
  `MotoreMancante(messaggio: str)` con `cerca_luoghi(**kw) -> dict` che restituisce sempre
  `{"errore": "indice_mancante", "messaggio": messaggio}`; `COMANDO_INGESTION = "python -m rag_fvg.ingestion --scarica --ricrea"`.
- `indice.py`: `IndiceQdrant.apri(client: QdrantClient, collezione: str, chunks: list[Chunk]) -> IndiceQdrant` (solo apertura;
  `ValueError` con il motivo se la collezione manca o non contiene quei chunk; **mai** `costruisci`).
- `config.py`: `Impostazioni.modello_embedding` default `"bge-m3"` (nome breve di `crea_embedder`), nuovi `token: int` (`RAG_TOKEN`,
  250) e `overlap: float` (`RAG_OVERLAP`, 0.15); `collezione` resta il prefisso (`"fvg"`), la collezione è `f"{collezione}_{modello}"`.
- `domanda.py`: `Correzione(localita: str | None, candidati: list[str])` (frozen dataclass; `localita` valorizzata = correzione
  sicura; `None` con candidati = incerta; `None` senza candidati = niente); `localita_scritta_male(nome: str, corpus: Corpus,
  correttore: Correttore, nel_filtro: bool) -> Correzione` — **l'unica** funzione che corregge un nome di località.
- `ricerca.py`: risposta di `cerca_luoghi` con chiavi facoltative `localita_intesa` e `vicino_a_inteso` (solo se il canonico usato,
  normalizzato, è diverso dal nome passato normalizzato e il nome passato non è un alias).

**Review Focus del Task 9** (ogni riga ha il suo test nella sotto-task indicata):
1. **Nome esatto con maiuscole, accenti o spazi diversi** (`localita="udine"`, `"  CIVIDALE DEL FRIULI "`) → nessuna correzione e nessun
   `localita_intesa`. Test in 9.4.
2. **Luogo esterno scritto male nel filtro** (`localita="Villacco"`, `"Lubbiana"`) → mai corretto in una località FVG;
   `localita_non_coperta` senza suggerimenti FVG. Test in 9.3.
3. **File di dati vuoti, troncati o di un'altra versione** (`chunks.jsonl` vuoto, `localita.json` non JSON, `manifesto.json` assente) →
   `indice_mancante` con il motivo, mai un traceback all'avvio. Test in 9.2.
4. **Qdrant incorporato già aperto da un altro processo** all'avvio del motore → `MotoreMancante` con il messaggio "chiudi l'altro
   programma" di `apri_indice`, il server non cade. Test in 9.2.
5. **Due filtri scritti male insieme** (`localita="cividal"`, `vicino_a="udin"`) → entrambi corretti, `localita_intesa` e
   `vicino_a_inteso` tutti e due presenti. Test in 9.4.

---

#### Task 9.1: Dati salvati (corpus, chunk, manifesto)

**Files:** Modify: `rag/src/rag_fvg/corpus.py`, `rag/src/rag_fvg/chunking.py`; Create: `rag/src/rag_fvg/prodotto.py` (solo
`Manifesto` e `scrivi_dati`), `esplorazione/scrivi_dati_prodotto.py`; Test: `rag/tests/test_corpus.py`, `rag/tests/test_chunking.py`,
`rag/tests/test_prodotto.py`.

- [ ] **Step 1: Test che falliscono.**
  ```python
  def test_corpus_andata_e_ritorno(corpus_piccolo, tmp_path):
      corpus_piccolo.salva(tmp_path / "localita.json")
      c = Corpus.da_file(tmp_path / "localita.json")
      for nome in ("Cividale", "Trst", "gorizzia", "Fusine", "Venezia"):
          assert c.risolvi(nome) == corpus_piccolo.risolvi(nome) and c.suggerisci(nome) == corpus_piccolo.suggerisci(nome)
      assert c.figlie("Trieste") == corpus_piccolo.figlie("Trieste") and c._aree == corpus_piccolo._aree
  def test_chunk_andata_e_ritorno(chunks_finti, tmp_path):
      salva_chunk(chunks_finti, tmp_path / "chunks.jsonl")
      assert carica_chunk(tmp_path / "chunks.jsonl") == chunks_finti   # dataclass uguali campo per campo, accenti compresi
  def test_scrivi_dati_tre_file(corpus_finto, chunks_finti, tmp_path):
      scrivi_dati(tmp_path, corpus_finto, chunks_finti, Manifesto("bge-m3", 250, 0.15, "fvg_bge-m3", "itwikivoyage-20261101", len(chunks_finti)))
      assert {p.name for p in tmp_path.iterdir()} == {"localita.json", "chunks.jsonl", "manifesto.json"}
  ```
- [ ] **Step 2:** eseguire → FAIL.
- [ ] **Step 3: Implementare.** `Corpus.salva` scrive tutto ciò che serve a ricostruire l'oggetto senza le pagine del dump
  (località con coordinate, madre, url, tipo/area, alias; eventuali tabelle derivate si ricalcolano in `da_file`); se il costruttore
  di `Corpus` richiede le pagine, `da_file` usa un costruttore alternativo, non pagine finte. `scrivi_dati` scrive i tre file in modo
  atomico (file `.tmp` poi `replace`).
- [ ] **Step 4:** eseguire → PASS; tutti i test veloci → PASS.
- [ ] **Step 5:** `esplorazione/scrivi_dati_prodotto.py`: da `corpus_e_chunk(*BASE)` scrive i tre file in `data/rag/` con il manifesto
  della configurazione attuale (bge-m3, 250, 0,15, `fvg_bge-m3`). Eseguirlo; annotare dimensioni dei file.

#### Task 9.2: `crea_motore`, `indice_mancante`, configurazione

**Files:** Modify: `rag/src/rag_fvg/prodotto.py`, `rag/src/rag_fvg/indice.py`, `rag/src/rag_fvg/config.py`, `README.md` (§ Strumenti MCP,
§ Configurazione); Create: `valutazione/misure_prodotto.py` → `valutazione/risultati/misure_prodotto.md`; Test: `rag/tests/test_prodotto.py`,
`rag/tests/test_indice.py`.

- [ ] **Step 1: Test che falliscono** (Qdrant incorporato in `tmp_path`, `EmbedderFinto`, chunk finti).
  ```python
  def test_crea_motore_da_file(dati_e_qdrant):          # file scritti + collezione costruita con gli stessi chunk
      m = crea_motore(dati_e_qdrant.impostazioni, EmbedderFinto(dim=DIM_FINTA))
      assert isinstance(m, Motore) and m.cerca_luoghi("tempietto longobardo", localita="Cividale")["risultati"]
  @pytest.mark.parametrize("guasto", ["senza_file", "chunks_vuoto", "localita_non_json", "senza_manifesto", "senza_collezione",
                                      "collezione_diversa", "modello_diverso", "token_diversi"])
  def test_indice_mancante(dati_e_qdrant, guasto):
      m = crea_motore(dati_e_qdrant.guasta(guasto), EmbedderFinto(dim=DIM_FINTA))
      r = m.cerca_luoghi("musei")
      assert r["errore"] == "indice_mancante" and COMANDO_INGESTION in r["messaggio"]
  def test_modello_diverso_dice_cosa_non_torna(dati_e_qdrant):
      r = crea_motore(dati_e_qdrant.guasta("modello_diverso"), EmbedderFinto(dim=DIM_FINTA)).cerca_luoghi("musei")
      assert "bge-m3" in r["messaggio"]
  def test_qdrant_gia_aperto(dati_e_qdrant):          # Review Focus 4: un altro client tiene aperta la cartella
      r = crea_motore(dati_e_qdrant.impostazioni_con_qdrant_occupato(), EmbedderFinto(dim=DIM_FINTA)).cerca_luoghi("musei")
      assert r["errore"] == "indice_mancante" and "altro" in r["messaggio"]
  def test_apri_non_ricrea_mai(qdrant_tmp, chunks_finti):
      with pytest.raises(ValueError):
          IndiceQdrant.apri(qdrant_tmp, "fvg_inesistente", chunks_finti)
      assert not qdrant_tmp.collection_exists("fvg_inesistente")
  def test_impostazioni_nuove(monkeypatch):
      monkeypatch.setenv("RAG_TOKEN", "350"); monkeypatch.setenv("RAG_OVERLAP", "0")
      i = Impostazioni(); assert (i.token, i.overlap, i.modello_embedding) == (350, 0.0, "bge-m3")
  ```
- [ ] **Step 2:** eseguire → FAIL.
- [ ] **Step 3: Implementare.** `crea_motore`: legge manifesto, località, chunk (ogni errore di lettura → `MotoreMancante` col motivo);
  confronta manifesto e `Impostazioni` (modello, token, overlap: messaggio "indice fatto con X, la configurazione chiede Y");
  apre Qdrant come `apri_indice` (server se `qdrant_server`, altrimenti incorporato) e `IndiceQdrant.apri`; se l'apertura fallisce
  (cartella occupata compresa) → `MotoreMancante` col messaggio; solo alla fine carica l'embedder (`crea_embedder(modello,
  cartella_modelli)` se non passato). `IndiceQdrant.apri` usa `valida()` se costa meno di 1 s sul corpus vero, altrimenti
  `conta() == len(chunks)` più gli id di 50 chunk a passo fisso: misurarlo nello Step 5 e scrivere la scelta nel docstring.
  Ogni messaggio finisce con "Esegui l'ingestion: " + `COMANDO_INGESTION`.
- [ ] **Step 4:** eseguire → PASS; tutti i veloci → PASS.
- [ ] **Step 5: Misure 1 e 2** (`misure_prodotto.py`, sezione "Motore da file"): con i file del 9.1 e la collezione `fvg_bge-m3`
  esistente, confrontare `crea_motore()` con il motore di `sistema_rag.py` (cache + `apri_indice`) sulle stesse ricerche di
  `misure_indice.py` (542): id, ordine e punteggi entro 1e-6 → **atteso 0 differenze**; tempo di `crea_motore` (file, Qdrant, modello
  separati) e di `cerca_luoghi` (mediana, p95 ≤ 2 s). Se ci sono differenze: fermarsi e riferire, non andare al 9.3.
- [ ] **Step 6: README**: errore `indice_mancante` con le cause, variabili `RAG_MODELLO_EMBEDDING`, `RAG_TOKEN`, `RAG_OVERLAP`,
  `RAG_COLLEZIONE` (prefisso), `RAG_CARTELLA_DATI`; i tre file di dati.

#### Task 9.3: Una sola regola per le località scritte male (anche nomi di una parola)

**Files:** Modify: `rag/src/rag_fvg/domanda.py`, `rag/src/rag_fvg/corpus.py`; Test: `rag/tests/test_domanda.py`, `rag/tests/test_corpus.py`.

- [ ] **Step 1: Test che falliscono** (corpus finto arricchito con Grado, Tarvisio, Venzone, Udine, Marano Lagunare, Cividale del
  Friuli, Sappada, Sappada Vecchia; luoghi esterni "majano", "villaco", "lubiana", "merano" già nei file di `rag/dati/`).
  ```python
  @pytest.mark.parametrize("domanda,attesa", [
      ("cosa vedere a gado", "Grado"), ("musei a travisio", "Tarvisio"), ("cosa fare a venzno", "Venzone"),
      ("vorrei mangiare a cividal", "Cividale del Friuli"),           # regola 8.8 invariata
      ("gado a udine", "Udine"),                                      # §14.8: "gado" senza preposizione non e' Grado; "udine" intatto
      ("vado a gado", "Grado"), ("vado a udine", "Udine"),            # "vado" resta verbo
      ("andiamo a maiano", None), ("andiamo a merano", None)])        # incerta / luogo esterno
  def test_localita_scritte_male_nel_testo(domanda, attesa, corpus, correttore):
      a = analizza_domanda(domanda, corpus, correttore)
      assert (a.localita[0] if a.localita else None) == attesa
  def test_correzione_nel_filtro(corpus, correttore):
      f = lambda n: localita_scritta_male(n, corpus, correttore, nel_filtro=True)
      assert f("cividal").localita == "Cividale del Friuli" and f("gado").localita == "Grado"
      assert f("cividale del friul").localita == "Cividale del Friuli"
      assert f("maiano") == Correzione(None, ["Marano Lagunare"])      # incerta: c'e' anche Majano (esterno) -> candidati solo FVG
      assert f("villacco") == Correzione(None, []) and f("lubbiana") == Correzione(None, [])   # Review Focus 2
  def test_risolvi_esatto_non_corregge(corpus):
      assert corpus.risolvi_esatto("Gardo") is None and corpus.risolvi("Gardo") == "Grado"   # risolvi: solo ingestion
      assert corpus.risolvi_esatto("Cividale") == "Cividale del Friuli" and corpus.risolvi_esatto("Trst") == "Trieste"
  ```
  Aggiungere anche un test che passa già oggi per ogni caso coperto da `risolvi` con `difflib` nelle domande (lettere scambiate
  "gardo" dopo preposizione → Grado), perché il trasloco non lo perda.
- [ ] **Step 2:** eseguire → FAIL.
- [ ] **Step 3: Implementare `localita_scritta_male`.** Ordine: (1) `risolvi_esatto` → se trovato non è un refuso (`Correzione(loc, [])`
  ma il chiamante lo tratta come esatto); (2) luogo esterno o nome esterno con refuso (`_nome_esterno`) → niente; (3) candidati =
  località (titoli e alias, aree escluse come oggi) a distanza `distanza_lettere` minima dal nome, contando lettera tolta, aggiunta,
  cambiata e due vicine scambiate; per i nomi di più parole anche la regola 8.8 sulla prima parola e il confronto del nome intero;
  (4) distanza massima: 1 per nomi fino a 7 lettere, 2 oltre (valore di partenza, da tarare nel 9.5); (5) **protezioni** §14.4:
  nel testo la parola non è nota al correttore come parola italiana o comune (`Correttore.italiana`, `COMUNI`), nel filtro questa
  protezione si salta (§14.4: "nel filtro la parola è per definizione una località"); `_esterno_vicino(parola, d)` oppure più di un
  candidato alla distanza minima → incerta, con i soli candidati FVG (max 3): nel testo nessuna località, nel filtro suggerimenti. `_localita_nel_testo` chiama `localita_scritta_male(...,
  nel_filtro=False)` **solo dopo una preposizione di luogo** e **mai** su una parola che è già un nome esatto; `_prima_parola_con_refuso`
  diventa un passo interno della funzione unica (stesso comportamento). Le chiamate a `risolvi` di `domanda.py` (righe ~247, 270, 274,
  358, 360) e `Corpus.figlie` passano a `risolvi_esatto` + `localita_scritta_male` dove serve la correzione.
- [ ] **Step 4:** eseguire → PASS; tutti i veloci (oggi 442) → PASS, **nessun test esistente modificato** senza dirlo nel resoconto.

#### Task 9.4: Il filtro usa la regola, `localita_intesa`

**Files:** Modify: `rag/src/rag_fvg/ricerca.py`, `README.md` (§ Strumenti MCP: campi nuovi e regola); Test: `rag/tests/test_ricerca.py`.

- [ ] **Step 1: Test che falliscono** (motore finto con le località del 9.3).
  ```python
  def test_filtro_con_refuso_sicuro(motore):
      r = motore.cerca_luoghi("tempietto longobardo", localita="cividal")
      assert r["risultati"] and r["localita_intesa"] == "Cividale del Friuli"
  def test_filtro_abbreviato_ha_localita_intesa(motore):
      assert motore.cerca_luoghi("tempietto longobardo", localita="Cividale")["localita_intesa"] == "Cividale del Friuli"
  @pytest.mark.parametrize("nome", ["Cividale del Friuli", "  CIVIDALE DEL FRIULI ", "Trst"])   # Review Focus 1 + alias
  def test_nessuna_localita_intesa_se_esatto_o_alias(motore, nome):
      assert "localita_intesa" not in motore.cerca_luoghi("musei", localita=nome)
  def test_filtro_incerto_con_suggerimenti(motore):
      r = motore.cerca_luoghi("musei", localita="maiano")
      assert r["errore"] == "localita_non_coperta" and r["suggerimenti"] == ["Marano Lagunare"] and "Forse: Marano Lagunare" in r["messaggio"]
  def test_due_filtri_scritti_male(motore):                       # Review Focus 5
      r = motore.cerca_luoghi("cosa vedere", localita="cividal", vicino_a="udin", raggio_km=30)
      assert r.get("localita_intesa") == "Cividale del Friuli" and r.get("vicino_a_inteso") == "Udine"
  def test_luogo_esterno_nel_filtro_resta_senza_suggerimenti(motore):
      assert "suggerimenti" not in motore.cerca_luoghi("musei", localita="Villaco")
  ```
  Il campo resta anche quando la risposta è `nessun_risultato` (la località è stata capita, manca l'informazione).
- [ ] **Step 2:** eseguire → FAIL.
- [ ] **Step 3: Implementare** in `cerca_luoghi`: `risolvi_esatto` → altrimenti `localita_scritta_male(nome, ..., nel_filtro=True)`;
  sicura → si cerca e si aggiunge il campo; incerta → `localita_non_coperta` con `suggerimenti` = candidati e messaggio
  "La località 'X' non è nel corpus. Forse: A, B."; niente → come oggi (`suggerisci`, vuoto per i luoghi esterni).
- [ ] **Step 4:** eseguire → PASS; tutti i veloci → PASS.

#### Task 9.5: Misure dei refusi, soglie dell'utente, chiusura

**Files:** Modify: `valutazione/misure_prodotto.py` → `valutazione/risultati/misure_prodotto.md`, `valutazione/misure_ricerca.py`
(rilancio), `README.md` (Scelte tecniche e motivazioni, Limiti), spec §14 (esiti), `handoff.md`.

- [ ] **Step 1: Misura 3** (testo): gruppo "luogo nel testo con refusi" (305, stesso seme di `misure_ricerca.py`): località trovata
  giusta / sbagliata / nessuna, **prima** (codice del 9.2) e **dopo**; R@1 del gruppo prima e dopo; elenco delle 40 perse oggi con
  l'esito nuovo.
- [ ] **Step 2: Misura 4** (filtro): per ogni titolo e alias del corpus, quattro varianti con seme fisso 20261208 (lettera tolta,
  aggiunta, cambiata con una vicina sulla tastiera, due vicine scambiate; posizione casuale, mai la prima lettera per la "tolta"
  se il nome ha 4 lettere): corrette giuste / sbagliate / incerte / perse, per lunghezza del nome (≤ 5, 6–7, ≥ 8).
- [ ] **Step 3: Misura 5** (correzioni false, tipo (A)): (a) i 4956 testi della prova di stress del Task 8.8 senza refusi; (b) ogni
  parola che il `Correttore` considera italiana o comune e che dista una lettera da un nome di località di una parola, in sei frasi
  ("vado a {parola}", "{parola} a Udine", "cosa vedere {parola}", "{parola} e poi Trieste",
  "a {parola} di sera", "con {parola} a Grado"); (c) i gruppi ufficiale, bozza 2, conversazioni, luogo nel testo. Conta le località
  apparse che non c'erano prima. **Criterio §14.8: (A) = 0.**
- [ ] **Step 4: Taratura.** Se (A) > 0 o (B) ≥ 1% (sbagliate / corrette, misure 3 e 4 insieme): restringere (distanza massima,
  lunghezza minima, protezioni) e rifare 1–3. Mai regole su un caso singolo: una regola generale, motivata, con il suo test.
- [ ] **Step 5: Non regressione:** `misure_ricerca.py` (R@1 dei gruppi esistenti non scende), `sistema_rag.py --scheda 5` e `--scheda 6`
  (15/15 e 5/5), tutti i test veloci e i lenti.
- [ ] **Step 6: Riferire all'utente prima di accendere la regola** (§14.5/§14.8): tabella delle misure 3–5, tutti i casi (B) e
  l'eventuale (A) non eliminabile. La regola dei nomi di una parola resta accesa solo col suo ok.
- [ ] **Step 7:** README (scelta, alternative, numeri, limiti: "Ude" → Udine non coperto se la distanza resta 1, ecc.), spec §14
  (esiti), handoff; proporre il commit (unico "task 9: ..." o per sotto-task) e attendere l'ok.

### Task 10: Ingestion da riga di comando

**Files:**
- Create: `rag/src/rag_fvg/ingestion.py`
- Test: `rag/tests/test_ingestion.py`

**Interfaces:**
- Consumes: tutto quanto sopra.
- Produces: `esegui_ingestion(dump: Path, impostazioni: Impostazioni, embedder: Embedder, parametri: ParametriChunk, collezione: str, ricrea: bool) -> Statistiche`; `Statistiche(pagine: int, localita: int, schede: int, chunk_testo: int, duplicati_fusi: int, secondi: float)`; CLI `python -m rag_fvg.ingestion [--scarica] [--embedding bge-m3] [--token 250] [--overlap 0.15] [--collezione fvg] [--ricrea]`, che scrive anche `localita.json` e `chunks.jsonl` in `cartella_dati` e stampa le statistiche e l'elenco delle località.

- [ ] **Step 1: Scrivere il test che fallisce** sul dump piccolo del Task 1 arricchito (Cividale, Trieste, Centro di Trieste, pagina regionale), `EmbedderFinto`, Qdrant in memoria: dopo l'ingestion `conta()` è uguale a `schede + chunk_testo - duplicati_fusi`, `localita.json` contiene Cividale, e una seconda ingestion con `ricrea=True` produce gli stessi id.
- [ ] **Step 2: Eseguire** → FAIL.
- [ ] **Step 3: Implementare** `esegui_ingestion` (leggi_pagine → costruisci_corpus → analizza_pagina → chunk_corpus → deduplica → crea/carica) e la CLI con `argparse`.
- [ ] **Step 4: Eseguire** → PASS.
- [ ] **Step 5: Ingestion vera** (Qdrant da Docker: `docker run -p 6333:6333 qdrant/qdrant` oppure il compose del Task 11): `python -m rag_fvg.ingestion --scarica --ricrea`. Atteso: 130–160 località, ≥ 1500 schede dopo il dedup, durata annotata. Copiare l'elenco delle località nel README (§ Località comprese) e i comandi nel README (§ Ingestion).
- [ ] **Step 6: Commit** (con ok): `feat(rag): comando di ingestion`

### Task 11: Server MCP e Docker

**Files:**
- Create: `rag/src/rag_fvg/server_mcp.py`, `rag/Dockerfile`, `docker-compose.yml`, `.env.example`
- Test: `rag/tests/test_server_mcp.py`

**Interfaces:**
- Consumes: `Motore.cerca_luoghi` (Task 9), `Impostazioni`.
- Produces: tool MCP `cerca_luoghi` con gli stessi parametri e la stessa risposta di `Motore.cerca_luoghi`; trasporto streamable HTTP su `0.0.0.0:8001`; servizi compose `qdrant` (volume `qdrant_dati`) e `rag-mcp` (volumi `modelli`, `dati_rag`, bind di `data/raw`).

- [ ] **Step 1: Scrivere il test che fallisce:** con il client MCP in memoria dell'SDK, la lista dei tool contiene `cerca_luoghi` con descrizione in italiano e schema con `query` obbligatorio; una chiamata con `query="musei"` su un motore finto restituisce il dizionario del motore senza modifiche.
- [ ] **Step 2: Eseguire** → FAIL.
- [ ] **Step 3: Implementare `server_mcp.py`** con `FastMCP("rag-fvg")`; la descrizione del tool dice cosa cerca, i filtri, e che le fonti vanno citate con `id`; **dice anche (decisione utente 2026-12-06, spec §13.2) di passare sempre in `localita` il luogo di cui si sta parlando, anche se l'utente non lo ripete, e di riscrivere la domanda in forma autonoma** (il tool non ha memoria); il test dello Step 1 controlla che la descrizione contenga "localita" e "autonoma". Il motore usa `IndiceQdrant` sul server Qdrant del compose (`RAG_QDRANT_URL`). Il motore si costruisce all'avvio; se la collezione manca il server parte lo stesso e il tool risponde `indice_mancante`.
- [ ] **Step 4: Eseguire** → PASS.
- [ ] **Step 5: Dockerfile e compose.** Immagine `python:3.12-slim`, `HF_HOME=/modelli`, torch CPU. Il compose avvia `qdrant` e `rag-mcp`; l'ingestion si lancia con `docker compose run --rm rag-mcp python -m rag_fvg.ingestion --scarica`. Verifica: `docker compose up -d`, poi uno script di prova (client MCP) chiama `cerca_luoghi("tempietto longobardo")` e ottiene il Tempietto primo; poi `docker compose down && docker compose up -d` e la stessa chiamata funziona ancora (volumi persistenti).
- [ ] **Step 6: README:** prerequisiti, `.env.example`, comandi di avvio e ingestion, nota che il compose va fuso con quello del gruppo.
- [ ] **Step 7: Commit** (con ok): `feat(rag): server MCP e docker compose`

### Task 12: Banco di prova

**Files:**
- Create: `valutazione/valuta.py`, `valutazione/griglia.yaml`
- Modify: `rag/src/rag_fvg/embedding.py` (varianti)
- Test: `rag/tests/test_valuta.py`

**Interfaces:**
- Consumes: `esegui_ingestion` (Task 10), `Motore` (Task 9), `crea_embedder` (Task 7), `distanza_km`.
- Produces: `corrisponde(risultato: dict, atteso: dict) -> bool`; `metriche(domande: list[dict], esegui: Callable[[dict], tuple[dict, float]], k: list[int]) -> dict` con `recall@5`, `recall@10`, `mrr`, `precisione@5`, `latenza_p50`, `latenza_p95`, `esiti_corretti`; CLI `python valutazione/valuta.py --griglia valutazione/griglia.yaml` che per ogni configurazione fa ingestion in una collezione propria (`fvg_<nome>`), esegue le domande nelle due varianti (domanda grezza / con filtri) e scrive `valutazione/risultati/<data>.md` (tabella) e `.jsonl` (dettaglio per domanda).

- [ ] **Step 1: Scrivere i test che falliscono** su `corrisponde` e `metriche` con dati sintetici.
  ```python
  def test_corrisponde_scheda_e_citata_in():
      r = {"localita": "Borgo Grotta Gigante", "citata_in": ["Carso triestino"], "sezione": "Cosa vedere", "nome": "Grotta Gigante", "testo": "..."}
      assert corrisponde(r, {"localita": "Carso triestino", "sezione": "Cosa vedere", "scheda": "Grotta Gigante"})
  def test_corrisponde_contiene_e_criterio_geo():
      assert corrisponde({"localita": "Cividale del Friuli", "citata_in": [], "sezione": "Da sapere", "nome": None, "testo": "… il Museo Cristiano …"}, {"localita": "Cividale del Friuli", "sezione": "Da sapere", "contiene": "Museo Cristiano"})
  def test_mrr_e_recall():
      m = metriche([domanda(attesi=[A, B])], esegui=lambda d: ({"risultati": [X, A, Y, B]}, 0.1), k=[5])
      assert m["recall@5"] == 1.0 and m["mrr"] == 0.5
  def test_domande_escluse_dal_retrieval():
      ds = [domanda(livello="e2e"), domanda(esito="chiarimento"), domanda(esito="fuori_ambito"), domanda(esito="localita_non_coperta"), domanda(attesi=[A])]
      assert len(seleziona(ds, variante="grezza")) == 1
      assert len(seleziona(ds, variante="filtri")) == 2
  def test_esito_errore_corretto_solo_se_il_tool_lo_restituisce():
      d = domanda(esito="localita_non_coperta")
      assert metriche([d], esegui=lambda d: ({"errore": "localita_non_coperta"}, 0.1), k=[5])["esiti_corretti"] == 1.0
      assert metriche([d], esegui=lambda d: ({"risultati": [X]}, 0.1), k=[5])["esiti_corretti"] == 0.0
  def test_criterio_geo_q31():
      vicino, lontano = ris(lat=46.17, lon=12.71, sezione="Cosa vedere"), ris(lat=46.40, lon=12.71, sezione="Cosa vedere")
      assert soddisfa_criterio([vicino], centro_maniago, 10) and not soddisfa_criterio([vicino, lontano], centro_maniago, 10)
  ```
  Aggiungere a **Produces**: `seleziona(domande: list[dict], variante: Literal["grezza", "filtri"]) -> list[dict]` e `soddisfa_criterio(risultati: list[dict], centro: tuple[float, float], raggio_km: float) -> bool` (tutti entro il raggio e almeno uno di sezione "Cosa vedere"). `domanda(...)`, `ris(...)`, `A`, `X` sono helper del file di test.
- [ ] **Step 2: Eseguire** → FAIL.
- [ ] **Step 3: Implementare** `valuta.py` e le varianti in `crea_embedder`: `"multilingual-e5"` (`intfloat/multilingual-e5-large`, prefissi `query: `/`passage: `), `"qwen3-0.6b"` (`Qwen/Qwen3-Embedding-0.6B`, prompt di query del modello), `"embeddinggemma"` (`google/embeddinggemma-300m`, prompt del modello), `"minilm"` (`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`). Queste non hanno sparse: con loro i modi ammessi sono `dense` e `dense`+reranker.
- [ ] **Step 4: Eseguire** → PASS.
- [ ] **Step 5: `griglia.yaml`** con la sequenza "una dimensione alla volta" della spec §8, partendo dalla base (bge-m3, 250 token, overlap 15%, ibrida + rerank):
  1. strategia: dense / sparse / ibrida / ibrida + rerank;
  2. lunghezza: 150 / 250 / 350 / 700 / 1000 token (1000 solo con modelli a contesto lungo), con e senza overlap;
  3. modello: le 5 varianti;
  4. `al_coperto` come filtro (passato per q01, q04, q05, q43) vs solo semantica.
  A ogni passo si fissa il vincitore secondo la regola di scelta prima di passare alla dimensione successiva.
- [ ] **Step 6: Commit** (con ok): `feat(valutazione): banco di prova chunking × embedding × retrieval`

### Task 13: Esecuzione della griglia e scelta della configurazione

**Files:**
- Create: `valutazione/risultati/<data>.md`, `valutazione/risultati/<data>.jsonl`
- Modify: `rag/src/rag_fvg/config.py` (default = configurazione vincente, soglia tarata), `README.md` (§ Valutazione, § Limiti noti), `handoff.md`

**Interfaces:**
- Consumes: Task 12.
- Produces: configurazione di default motivata dai numeri.

- [ ] **Step 1: Eseguire** `python valutazione/valuta.py --griglia valutazione/griglia.yaml` (lungo: annotare la durata).
- [ ] **Step 2: Scegliere** la configurazione: recall@5 massima tra quelle con `latenza_p95 ≤ 2 s`, parità → MRR. Se nessuna sta sotto il tetto, fermarsi e portare i numeri all'utente.
- [ ] **Step 3: Tarare la soglia** sulla configurazione scelta: il valore che massimizza gli esiti corretti delle domande con `nessun_risultato` senza far scendere la recall@5 delle altre; scriverlo in `config.py`.
- [ ] **Step 4: Verificare** che i test unitari passino ancora (`pytest`) e che `docker compose up` usi i nuovi default.
- [ ] **Step 5: Scrivere** nel README la tabella riassuntiva (una riga per variante), la scelta con il motivo, e i limiti emersi domanda per domanda (es. negazioni in q53, schede povere in q36). Aggiornare `handoff.md`.
- [ ] **Step 6: Commit** (con ok): `docs(valutazione): risultati della griglia e configurazione scelta`
- [ ] **Step 7: Ricordare all'utente** il promemoria dello streaming della risposta (handoff §6b).

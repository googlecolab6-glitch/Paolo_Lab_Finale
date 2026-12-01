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
- `cerca_luoghi`: `k` default 5, max 20; `raggio_km` default 10; `mese` 1–12; reranking sui primi 20; tetto latenza **2 s al p95**.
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

### Task 8: Indice Qdrant

**Files:**
- Create: `rag/src/rag_fvg/indice.py`
- Test: `rag/tests/test_indice.py`

**Interfaces:**
- Consumes: `Chunk` (Task 5), `Embedder`, `Vettori` (Task 7).
- Produces: `Filtri(localita: set[str] | None = None, sezione: str | None = None, centro: tuple[float, float] | None = None, raggio_km: float | None = None, mese: int | None = None, al_coperto: str | None = None)`; `Indice(client: QdrantClient, collezione: str)` con `crea(embedder: Embedder, ricrea: bool = False) -> None`, `carica(chunks: list[Chunk], embedder: Embedder, lotto: int = 32) -> None`, `esiste() -> bool`, `conta() -> int`, `cerca(vettori: Vettori, filtri: Filtri, limite: int, modo: Literal["dense", "sparse", "ibrida"]) -> list[tuple[dict, float]]` (payload, punteggio).

- [ ] **Step 1: Scrivere i test che falliscono** (client `QdrantClient(":memory:")`, `EmbedderFinto`, 6 chunk sintetici).
  ```python
  def test_filtro_localita_usa_anche_citata_in(indice_pieno):
      ris = indice_pieno.cerca(q("aeroporto"), Filtri(localita={"Aquileia"}, sezione="Come arrivare"), 5, "ibrida")
      assert [p["nome"] for p, _ in ris] == ["Aeroporto Friuli-Venezia Giulia"]
  def test_filtro_geo(indice_pieno):
      ris = indice_pieno.cerca(q("cosa vedere"), Filtri(centro=(46.0905, 13.435), raggio_km=5), 10, "dense")
      assert {p["localita"] for p, _ in ris} == {"Cividale del Friuli"}
  def test_filtro_mese(indice_pieno):
      ris = indice_pieno.cerca(q("eventi"), Filtri(localita={"Pordenone"}, mese=7), 10, "dense")
      assert [p["nome"] for p, _ in ris] == ["Pordenone Blues Festival"]
  def test_filtro_al_coperto(indice_pieno):
      ris = indice_pieno.cerca(q("visita"), Filtri(localita={"Cividale del Friuli"}, al_coperto="sì"), 10, "dense")
      assert "Ponte del Diavolo" not in [p["nome"] for p, _ in ris]
  def test_ricrea_e_conta(indice_pieno):
      assert indice_pieno.esiste() and indice_pieno.conta() == 6
  ```
- [ ] **Step 2: Eseguire** → FAIL.
- [ ] **Step 3: Implementare.** Vettori nominati `dense` (coseno, `dim` dell'embedder) e `sparse` (solo se `ha_sparse`). Payload = `Chunk.payload()` con `localite_filtro = [localita] + citata_in + ([localita_madre] if madre)` e `posizione = {"lat", "lon"}`; indici payload su `localite_filtro`, `sezione`, `mesi`, `al_coperto` (keyword/integer) e `posizione` (geo). Filtri: `MatchAny` su `localite_filtro`, `GeoRadius` in metri, `MatchValue` su `mesi`. `ibrida` = Query API con due `Prefetch` (dense e sparse, `limit = limite`) e `FusionQuery(fusion=Fusion.RRF)`. Point id = UUID5 dell'`id` del chunk.
- [ ] **Step 4: Eseguire** → PASS.
- [ ] **Step 5: Commit** (con ok): `feat(rag): indice Qdrant con filtri e ricerca ibrida`

### Task 9: `cerca_luoghi`

**Files:**
- Create: `rag/src/rag_fvg/ricerca.py`
- Test: `rag/tests/test_ricerca.py`

**Interfaces:**
- Consumes: `Corpus.risolvi/suggerisci/figlie` (Task 3), `Indice`, `Filtri` (Task 8), `Embedder`, `Reranker` (Task 7).
- Produces: `Motore(indice: Indice, corpus: Corpus, embedder: Embedder, reranker: Reranker | None, soglia: float, modo: str = "ibrida", candidati: int = 20)` con `cerca_luoghi(query: str, localita: str | None = None, sezione: str | None = None, vicino_a: str | None = None, raggio_km: float = 10, mese: int | None = None, al_coperto: str | None = None, k: int = 5) -> dict`; `SEZIONI: dict[str, str]` (nome normalizzato o alias → nome canonico, include `"da vedere" → "Cosa vedere"`). Il `Corpus` serve solo i dati delle località, salvati dall'ingestion in `localita.json` e ricaricati con `Corpus.da_file(percorso: Path) -> Corpus` (aggiungere qui `Corpus.salva(percorso)` / `da_file`).

- [ ] **Step 1: Scrivere i test che falliscono** (motore con `EmbedderFinto`, `RerankerFinto`, indice in memoria con i chunk sintetici del Task 8 + Trieste/Centro di Trieste).
  ```python
  def test_risultato_ha_tutti_i_campi(motore):
      r = motore.cerca_luoghi("tempietto longobardo", localita="Cividale")["risultati"][0]
      assert set(r) == {"id", "tipo", "nome", "testo", "localita", "sezione", "sottosezione", "url", "punteggio", "lat", "lon", "coordinate_approssimative", "info", "citata_in"}
  def test_localita_non_coperta_con_suggerimenti(motore):
      assert motore.cerca_luoghi("cosa vedere", localita="gorizzia")["risultati"][0]["localita"] == "Gorizia"
      r = motore.cerca_luoghi("musei", localita="Venezia")
      assert r["errore"] == "localita_non_coperta" and "Venezia" in r["messaggio"]
      assert "Gorizia" in motore.cerca_luoghi("x", localita="Goriza a")["suggerimenti"]
  def test_filtri_validi_senza_risultati_e_nessun_risultato(motore):
      assert motore.cerca_luoghi("ristoranti", localita="Pordenone", sezione="Dove mangiare")["errore"] == "nessun_risultato"
  def test_sezione_alias_e_sezione_sconosciuta(motore):
      assert "risultati" in motore.cerca_luoghi("chiese", sezione="Da vedere")
      r = motore.cerca_luoghi("x", sezione="Spiagge")
      assert r["errore"] == "sezione_non_valida" and "Cosa vedere" in r["messaggio"]
  @pytest.mark.parametrize("kw,param", [({"query": "  "}, "query"), ({"k": 0}, "k"), ({"k": 21}, "k"), ({"mese": 13}, "mese"), ({"raggio_km": 0, "vicino_a": "Udine"}, "raggio_km"), ({"al_coperto": "forse"}, "al_coperto")])
  def test_parametri_non_validi(motore, kw, param):
      r = motore.cerca_luoghi(**({"query": "musei"} | kw))
      assert r["errore"] == "parametri_non_validi" and param in r["messaggio"]
  def test_trieste_include_i_quartieri(motore):
      ris = motore.cerca_luoghi("musei", localita="Trst", k=10)["risultati"]
      assert any(x["localita"] == "Centro di Trieste" for x in ris)
  def test_vicino_a_usa_coordinate_del_corpus(motore):
      ris = motore.cerca_luoghi("cosa vedere", vicino_a="Cividale del Friuli", raggio_km=5, k=20)["risultati"]
      assert ris and all(distanza_km((x["lat"], x["lon"]), (46.0905, 13.435)) <= 5 for x in ris)
  def test_soglia(motore_soglia_alta):
      assert motore_soglia_alta.cerca_luoghi("xyz qwerty")["errore"] == "nessun_risultato"
  def test_indice_mancante(motore_senza_indice):
      r = motore_senza_indice.cerca_luoghi("musei")
      assert r["errore"] == "indice_mancante" and "ingestion" in r["messaggio"]
  ```
- [ ] **Step 2: Eseguire** → FAIL.
- [ ] **Step 3: Implementare.** Ordine: validazione → risoluzione di `localita` (canonico + `figlie`) e `vicino_a` (coordinate dal corpus; se la località non ha coordinate, quelle della madre; se non ci sono → `parametri_non_validi`) → `Filtri` → `indice.cerca(..., limite=candidati)` → reranker sui candidati (punteggio = reranker; senza reranker = punteggio di ricerca) → scarto sotto `soglia` → primi `k`. Messaggi in italiano, rivolti all'agente (es. "La località 'Venezia' non è nel corpus. Località simili: …"). `indice_mancante` si aggiunge ai quattro errori della spec per il caso "ingestion non eseguita" (§8b).
- [ ] **Step 4: Eseguire** → PASS.
- [ ] **Step 5: Aggiornare il README** (§ Strumenti MCP): parametro `al_coperto`, errore `indice_mancante`.
- [ ] **Step 6: Commit** (con ok): `feat(rag): cerca_luoghi con filtri, rerank, soglia ed errori`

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
- [ ] **Step 3: Implementare `server_mcp.py`** con `FastMCP("rag-fvg")`; la descrizione del tool dice cosa cerca, i filtri, e che le fonti vanno citate con `id`. Il motore si costruisce all'avvio; se la collezione manca il server parte lo stesso e il tool risponde `indice_mancante`.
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

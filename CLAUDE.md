# CLAUDE.md — Progetto finale: assistente di viaggio FVG

> Bozza (aggiornata 2026-12-01, Task 7 in corso), da aggiornare quando si definiscono struttura del repo, linguaggio e comandi.

## Il progetto

Prototipo di assistente agentico per il turismo in Friuli Venezia Giulia (traccia B del documento
`PF_ARTI_Assistente_agentico_con_recupero_doc.pdf`). Componenti: LLM locale via LM Studio (API compatibile OpenAI),
strumenti esposti via MCP (`cerca_luoghi`, `meteo`, `distanza`), RAG su Wikivoyage italiano, interfaccia web con
database delle conversazioni. Tutto si avvia con `docker compose up`. Consegna: **16 dicembre 2026**.

L'utente con cui lavori ha il ruolo **Documenti e retrieval**: acquisizione, pulizia, chunking, metadati, embedding,
indicizzazione, strumento `cerca_luoghi`. Le parti degli altri membri (agente, MCP, `meteo`, `distanza`, UI,
compose) vanno toccate solo se l'utente lo chiede.

## Dove trovare cosa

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
- `valutazione/misure_pipeline.py` — misure di qualità dei passaggi della pipeline (Task 1–6) sul dump vero; report in
  `valutazione/risultati/misure_pipeline.md`; campioni etichettati e approvati dall'utente in `valutazione/campioni/`
  (varianti dei nomi, al_coperto, eventi). Rilanciarlo dopo ogni modifica alla pipeline (prima/dopo).
- `docs/superpowers/specs/2026-11-28-modulo-rag-design.md` — spec approvata del modulo RAG (autorità di riferimento).
- `docs/superpowers/plans/2026-11-28-modulo-rag.md` — piano di implementazione in 13 task (esecuzione con subagenti).
- `rag/` — pacchetto Python `rag_fvg` (in costruzione secondo il piano): finora `dump`, `wikitext`, `geo`, `corpus`,
  `arricchimento`, `chunking`, `dedup` (Task 1–6), `embedding` (Task 7, in revisione).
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
  il lavoro va sul ramo `feature_rag`; il `main` del gruppo ha una storia sua, non toccarlo); `origin` = repo privata
  temporanea `eliafilippomezzasalma/rag_agente_gruppo_6` (copia).
- **Git:** commit e push **solo su conferma esplicita** dell'utente, anche a task finito. Proponi il messaggio
  (stile "task N: …"), poi aspetta.
- **Scelte nel README:** ogni scelta tecnica approvata va aggiunta subito al `README.md`, sezione "Scelte
  tecniche e motivazioni": problema, tecnica, perché, alternative scartate, risultato misurato, limiti.
- **Comando "aggiorna":** quando l'utente scrive "aggiorna", aggiornare insieme la memoria di Claude, `CLAUDE.md`,
  `handoff.md`, `README.md` e `cosa_mi_serve(agente_e_tool).md` con stato e decisioni correnti (senza committare).
- **Prima di ogni task del piano:** definire con l'utente le specifiche del task (nuova sezione della spec) e fargli
  le domande aperte; implementare solo dopo il suo ok (Task 7 in corso, vedi handoff §6a-ter; spec nella §12, ogni
  task nuovo = nuova sezione della spec).
- **Ritmo:** un task del piano alla volta; finito un task (revisione compresa) ti fermi e riferisci.
- **Promemoria** (vedi handoff §6a-ter e §6b): far scegliere all'utente il top-k; più avanti applicare anche la strada a
  del reranker (su tutte le combinazioni); ColBERT da misurare al Task 8 (deciso); dopo il RAG streaming della risposta
  e strumenti chiamati visibili nell'interfaccia.
- **Reranker:** spento di default nel sistema (troppo lento su CPU), attivabile; nella griglia strada b.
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
PYTHONIOENCODING=utf-8 ../.venv/Scripts/python -m pytest -m lento          # dump e modelli veri, ~8 min
```

Per i test lenti con i modelli: `RAG_CARTELLA_MODELLI=C:\Users\EliaMezzasalma\modelli_hf`.

Misure degli embedding (dalla cartella del progetto; la prima volta ~15 min di codifica, poi `--riusa-cache`):

```bash
PYTHONIOENCODING=utf-8 RAG_CARTELLA_MODELLI="C:\Users\EliaMezzasalma\modelli_hf" .venv/Scripts/python valutazione/misure_embedding.py --riusa-cache
```

Verifica delle regole di arricchimento sui dati veri: `python -I esplorazione/verifica_arricchimento.py` (~4 min).

Misure di qualità della pipeline (dalla cartella del progetto, ~3–5 min):

```bash
PYTHONIOENCODING=utf-8 .venv/Scripts/python valutazione/misure_pipeline.py
```

_Ingestion e avvio: da definire (Task 10–11 del piano)._

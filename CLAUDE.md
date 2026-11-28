# CLAUDE.md — Progetto finale: assistente di viaggio FVG

> Bozza (aggiornata 2026-11-28), da aggiornare quando si definiscono struttura del repo, linguaggio e comandi.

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
  componenti, elenco delle località.
- `PF_ARTI_Assistente_agentico_con_recupero_doc.pdf` — requisiti ufficiali. In caso di dubbio vale questo.
- `data/raw/` — dump `itwikivoyage-20261101-pages-articles.xml.bz2` (~51 MB, da non mettere su Git).
- `data/interim/` — risultati intermedi dell'esplorazione (pagine candidate, panoramica, redirect).
- `esplorazione/` — script di ricognizione del corpus (non codice di prodotto).
- `valutazione/domande.yaml` — set di valutazione: domande, filtri, esito e passaggi attesi/accettabili.
- `docs/superpowers/specs/2026-11-28-modulo-rag-design.md` — spec approvata del modulo RAG (autorità di riferimento).
- `docs/superpowers/plans/2026-11-28-modulo-rag.md` — piano di implementazione in 13 task (esecuzione con subagenti).
- `rag/` — pacchetto Python `rag_fvg` (in costruzione secondo il piano).

## Come lavorare

- **Lingua:** italiano per conversazione, documentazione e messaggi all'utente.
- **Profondità:** l'utente deve saper difendere ogni scelta in presentazione. Per ogni tecnica spiega il perché,
  le alternative scartate e i limiti; valuta i risultati con numeri e casi concreti, non fermarti a "funziona".
- **Decisioni:** proponi, non imporre. Le scelte di design (chunking, embedding, retrieval, formati) le approva
  l'utente. Quando ci sono varianti da confrontare, prevedi il test e misura.
- **Git:** commit e push **solo su richiesta esplicita** dell'utente. Puoi proporre il messaggio di commit.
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

_Ingestion, avvio e test: da definire quando esiste il codice._

# Indice pronto del RAG

Questa cartella contiene l'indice di `cerca_luoghi` già costruito, così il sistema parte con un solo `docker compose up`, senza
scaricare il dump e senza codificare nulla: all'avvio i file si caricano in Qdrant (`rag_fvg.pronto.carica_in_qdrant`).

## Contenuto

| File | Che cos'è |
|---|---|
| `manifesto.json` | modello di embedding (`bge-m3`), token per chunk (250), overlap (0,15), nome della collezione (`fvg_bge-m3`), dump di origine, numero di chunk |
| `localita.json` | località del corpus (134), alias dei nomi, aree: serve a riconoscere i nomi nelle domande |
| `chunks.jsonl` | i 3351 passaggi con testo e metadati (località, sezione, URL, mesi, coordinate...) |
| `vettori_bge-m3.npz` | vettori bge-m3 (denso a 1024 dimensioni e sparso) dei soli 3351 chunk, con l'hash del testo di ciascuno (~31 MB) |

I file sono coerenti fra loro: se il manifesto non coincide con la configurazione (`RAG_MODELLO_EMBEDDING`, `RAG_TOKEN`,
`RAG_OVERLAP`) o se un vettore non corrisponde al testo del suo chunk, il caricamento si ferma con il motivo.

## Origine

Dump di Wikivoyage in italiano `itwikivoyage-20261101-pages-articles.xml.bz2` (sha256 in `rag_fvg/config.py`), chunking da 250 token
(misurati come parole separate da spazi) con overlap 0,15, deduplica delle schede, embedding bge-m3 (BAAI/bge-m3).

## Come si rigenera

Dalla radice del progetto, con il dump in `data/raw/` (o con `--scarica`) e i modelli in `RAG_CARTELLA_MODELLI`:

```bash
python -m rag_fvg.ingestion --scarica --pubblica
```

I vettori già calcolati si riusano dalla cache `data/rag/` (si codifica solo ciò che è nuovo o cambiato); id dei chunk e ordine sono
stabili, quindi una seconda esecuzione dà gli stessi file. Se il modello è cambiato, aggiornare `RAG_MODELLO_EMBEDDING` nel
compose, poi committare questa cartella. In Docker: `docker compose run --rm ingestion`.

## Licenza e attribuzione

I testi dei passaggi sono tratti da [Wikivoyage in italiano](https://it.wikivoyage.org/) e sono rilasciati con licenza
[Creative Commons Attribuzione - Condividi allo stesso modo 3.0 (CC BY-SA 3.0)](https://creativecommons.org/licenses/by-sa/3.0/deed.it).
Ogni passaggio riporta l'URL della pagina d'origine, dove si trovano l'elenco degli autori e la cronologia delle modifiche. I testi
sono stati suddivisi in passaggi e arricchiti di metadati; chi li riutilizza deve citare la fonte e mantenere la stessa licenza.

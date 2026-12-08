"""Misure del Task 9: il prodotto `cerca_luoghi` parte dai dati salvati (spec §14).

Sezione "Motore da file" (9.2): `crea_motore()` (file di `data/rag/` + collezione `fvg_bge-m3` esistente + bge-m3) da' le stesse
ricerche del motore di `sistema_rag.py` (corpus e chunk dalla cache + `apri_indice`)? 827 ricerche: tutti i gruppi di
`misure_ricerca.prove()` piu' le schede 5 e 6 (`misure_indice.schede()`), con la chiamata di `misure_indice.cerca` (k = 5); id,
doppioni e ordine uguali, punteggi entro 1e-6 -> atteso 0 differenze (la spec §14.5 diceva 542: il numero vero e' 827).
Poi tempi: `crea_motore` (file, Qdrant, modello) e `cerca_luoghi` (mediana e p95, con k automatico e modello vero).
Qdrant incorporato: un solo processo alla volta (prima il riferimento, chiuso, poi il prodotto).

Sezione "Località scritte male" (9.5, misure 3-5 della spec §14.5; niente modello ne' Qdrant): `--refusi`, codice in
`valutazione/misure_refusi.py`.

Uso, dalla cartella del progetto:  .venv/Scripts/python valutazione/misure_prodotto.py [--refusi]
Scrive `valutazione/risultati/misure_prodotto.md` (sostituisce solo la sezione misurata).
"""
import dataclasses
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("RAG_CARTELLA_MODELLI", r"C:\Users\EliaMezzasalma\modelli_hf")
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")

import numpy as np  # noqa: E402
from cache_corpus import corpus_e_chunk  # noqa: E402
from misure_embedding import CARTELLA_CACHE  # noqa: E402
from misure_indice import cerca, schede  # noqa: E402
from misure_pipeline import BASE  # noqa: E402
from misure_ricerca import ConCache, indice_qdrant, prove  # noqa: E402

from rag_fvg.chunking import carica_chunk  # noqa: E402
from rag_fvg.config import Impostazioni  # noqa: E402
from rag_fvg.embedding import codifica_con_cache, crea_embedder  # noqa: E402
from rag_fvg.indice import IndiceQdrant, apri_client  # noqa: E402
from rag_fvg.prodotto import _leggi, crea_motore  # noqa: E402
from rag_fvg.ricerca import Motore  # noqa: E402

REPORT = RADICE / "valutazione" / "risultati" / "misure_prodotto.md"
TOLLERANZA = 1e-6
SEZIONE = "## Motore da file (Task 9.2)"


def firma(risultati) -> list[tuple]:
    return [(r.chunk.id, tuple(r.doppioni), r.punteggio) for r in risultati]


def main() -> None:
    corpus, chunks = corpus_e_chunk(*BASE)
    domande = [q for gruppo in (prove() | schede()).values() for q in gruppo]
    cfg = dataclasses.replace(Impostazioni(), cartella_dati=RADICE / "data" / "rag", qdrant_percorso=RADICE / "data" / "rag" / "qdrant")

    # 1. riferimento: stesso motore di sistema_rag.py (cache + apri_indice), poi chiuso
    emb = ConCache()
    vettori = codifica_con_cache(emb.emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)
    riferimento = Motore(indice_qdrant(chunks, vettori), corpus, emb)
    attese = [firma(cerca(riferimento, q)) for q in domande]
    riferimento.indice.chiudi()
    print(f"riferimento: {len(attese)} ricerche", file=sys.stderr)

    # 2. costo del controllo `valida()` e tempi di avvio, un pezzo alla volta
    t = time.perf_counter()
    _, corpus_file, chunks_file = _leggi(cfg.cartella_dati, cfg)
    t_file = time.perf_counter() - t
    uguali_chunk = chunks_file == chunks
    t = time.perf_counter()
    client = apri_client(cfg.qdrant_percorso)
    t_apri = time.perf_counter() - t
    indice = IndiceQdrant(client, "fvg_bge-m3", chunks_file)
    t = time.perf_counter()
    valida_ok = indice.valida()
    t_valida = time.perf_counter() - t
    client.close()
    t = time.perf_counter()
    crea_embedder(cfg.modello_embedding, cfg.cartella_modelli)
    t_modello = time.perf_counter() - t
    t = time.perf_counter()
    prodotto = crea_motore(cfg)
    t_totale = time.perf_counter() - t
    assert isinstance(prodotto, Motore), prodotto.messaggio

    # 3. confronto con lo stesso criterio di misure_indice (k = 5) e tempi di cerca_luoghi (k automatico, modello vero)
    differenze, scarto_max = [], 0.0
    for q, a in zip(domande, attese):
        b = firma(cerca(prodotto, q))
        scarto = max((abs(x[2] - y[2]) for x, y in zip(a, b)), default=0.0)
        scarto_max = max(scarto_max, scarto)
        if [x[:2] for x in a] != [y[:2] for y in b] or len(a) != len(b) or scarto > TOLLERANZA:
            differenze.append(f"- {q['id']}: «{q['domanda']}» riferimento {[x[0] for x in a]} / prodotto {[y[0] for y in b]} (scarto {scarto:.2e})")
    tempi = []
    for q in domande:
        f = {k: v for k, v in q["filtri"].items() if k in ("localita", "vicino_a", "sezione", "mese", "raggio_km")}
        inizio = time.perf_counter()
        prodotto.cerca_luoghi(q["domanda"], **f)
        tempi.append(time.perf_counter() - inizio)
    prodotto.indice.chiudi()

    righe = [SEZIONE, "",
             f"Dati: `data/rag/` (localita.json, chunks.jsonl, manifesto.json) + collezione `fvg_bge-m3`; {len(domande)} ricerche "
             f"(tutti i gruppi di `misure_ricerca.prove()` più le schede 5 e 6, chiamate come in `misure_indice.cerca`), k = 5, "
             f"tolleranza {TOLLERANZA:g}.", "",
             f"- chunk letti dal file uguali ai chunk della cache: **{uguali_chunk}**; `valida()` sulla collezione vera: **{valida_ok}**",
             f"- **differenze con il motore di `sistema_rag.py`: {len(differenze)}** su {len(domande)} ricerche (scarto massimo dei punteggi {scarto_max:.2e})",
             "", "| fase di `crea_motore` | tempo |", "|---|---|",
             f"| leggere manifesto, località e chunk (file) | {t_file:.2f} s |",
             f"| aprire Qdrant incorporato | {t_apri:.2f} s |",
             f"| `IndiceQdrant.valida()` (3.351 chunk) | {t_valida:.3f} s |",
             f"| caricare bge-m3 | {t_modello:.2f} s |",
             f"| **`crea_motore()` intero** (con il costo di `Motore.__init__`) | **{t_totale:.2f} s** |", "",
             f"`cerca_luoghi` (modello vero, k automatico, filtri della domanda): mediana {np.median(tempi) * 1000:.0f} ms, "
             f"p95 {np.percentile(tempi, 95) * 1000:.0f} ms, massimo {max(tempi) * 1000:.0f} ms (criterio: p95 <= 2 s).", ""]
    if differenze:
        righe += ["### Differenze", "", *differenze, ""]
    scrivi_sezione(SEZIONE, "\n".join(righe))


def scrivi_sezione(sezione: str, testo: str) -> None:
    """Sostituisce (o aggiunge in fondo) la sezione `sezione` di `misure_prodotto.md`, lasciando le altre come sono."""
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    if REPORT.exists() and sezione in REPORT.read_text(encoding="utf-8"):
        vecchio = REPORT.read_text(encoding="utf-8")
        prima, _, dopo = vecchio.partition(sezione)
        resto = dopo.split("\n## ", 1)
        testo = prima + testo + ("\n## " + resto[1] if len(resto) > 1 else "")
    elif REPORT.exists():
        testo = REPORT.read_text(encoding="utf-8").rstrip() + "\n\n" + testo
    else:
        testo = "# Misure del prodotto\n\n" + testo
    REPORT.write_text(testo, encoding="utf-8")
    print(testo)


if __name__ == "__main__":
    if "--refusi" in sys.argv:
        import misure_refusi
        scrivi_sezione(misure_refusi.SEZIONE, misure_refusi.misure())
    else:
        main()

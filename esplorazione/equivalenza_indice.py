"""Task 10.2, passo 6: l'indice pronto (`rag/indice/`) da' le stesse ricerche dell'indice di riferimento?

Riferimento: stesso motore di `valutazione/misure_prodotto.py` (corpus e chunk dalla cache, vettori dalla cache di `data/rag/`,
Qdrant di `data/rag/qdrant`). Prodotto: `carica_in_qdrant` con `cartella_dati = rag/indice` in un Qdrant incorporato in una cartella
temporanea, poi `crea_motore`. Le 827 ricerche sono quelle di `misure_prodotto` (k = 5); atteso: 0 differenze. Poi ogni risposta di
`cerca_luoghi` (k automatico, filtri della domanda) deve passare `RisultatiCercaLuoghi` (riuscite) o `ErroreStrumento` (errori).

Uso, dalla cartella del progetto:  .venv/Scripts/python esplorazione/equivalenza_indice.py
"""
import dataclasses
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("RAG_CARTELLA_MODELLI", r"C:\Users\EliaMezzasalma\modelli_hf")
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")

from cache_corpus import corpus_e_chunk  # noqa: E402
from contratti_fvg.modelli import ErroreStrumento  # noqa: E402
from contratti_fvg.strumenti import RisultatiCercaLuoghi  # noqa: E402
from misure_embedding import CARTELLA_CACHE  # noqa: E402
from misure_indice import cerca, schede  # noqa: E402
from misure_pipeline import BASE  # noqa: E402
from misure_prodotto import TOLLERANZA, firma  # noqa: E402
from misure_ricerca import ConCache, indice_qdrant, prove  # noqa: E402

from rag_fvg.config import Impostazioni  # noqa: E402
from rag_fvg.embedding import codifica_con_cache  # noqa: E402
from rag_fvg.pronto import carica_in_qdrant  # noqa: E402
from rag_fvg.prodotto import crea_motore  # noqa: E402
from rag_fvg.ricerca import Motore  # noqa: E402


def main() -> None:
    corpus, chunks = corpus_e_chunk(*BASE)
    domande = [q for gruppo in (prove() | schede()).values() for q in gruppo]
    emb = ConCache()
    vettori = codifica_con_cache(emb.emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)
    riferimento = Motore(indice_qdrant(chunks, vettori), corpus, emb)
    attese = [firma(cerca(riferimento, q)) for q in domande]
    riferimento.indice.chiudi()
    print(f"riferimento: {len(attese)} ricerche", file=sys.stderr)

    with tempfile.TemporaryDirectory() as tmp:
        cfg = dataclasses.replace(Impostazioni(), cartella_dati=RADICE / "rag" / "indice", qdrant_percorso=Path(tmp) / "qdrant",
                                  qdrant_server="")
        print("carica_in_qdrant:", carica_in_qdrant(cfg), "-", carica_in_qdrant(cfg), file=sys.stderr)
        prodotto = crea_motore(cfg)
        assert isinstance(prodotto, Motore), prodotto.messaggio
        differenze, scarto_max = [], 0.0
        for q, a in zip(domande, attese):
            b = firma(cerca(prodotto, q))
            scarto = max((abs(x[2] - y[2]) for x, y in zip(a, b)), default=0.0)
            scarto_max = max(scarto_max, scarto)
            if [x[:2] for x in a] != [y[:2] for y in b] or len(a) != len(b) or scarto > TOLLERANZA:
                differenze.append(q["id"])
        riuscite = errori = 0
        non_validi = []
        for q in domande:
            f = {k: v for k, v in q["filtri"].items() if k in ("localita", "vicino_a", "sezione", "mese", "raggio_km")}
            r = prodotto.cerca_luoghi(q["domanda"], **f)
            try:
                if "errore" in r:
                    ErroreStrumento.model_validate(r)
                    errori += 1
                else:
                    RisultatiCercaLuoghi.model_validate(r)
                    riuscite += 1
            except Exception as e:
                non_validi.append((q["id"], str(e)[:200]))
        prodotto.indice.chiudi()
    print(f"ricerche: {len(domande)}; differenze: {len(differenze)} {differenze[:10]}; scarto massimo punteggi: {scarto_max:.2e}")
    print(f"contratti: riuscite valide {riuscite}, errori validi {errori}, non validi {len(non_validi)} {non_validi[:5]}")
    sys.exit(1 if differenze or non_validi else 0)


if __name__ == "__main__":
    main()

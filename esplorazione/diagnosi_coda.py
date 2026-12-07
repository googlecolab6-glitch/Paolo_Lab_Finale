"""Task 8.6: diagnosi della coda ("vorrei mangiare a cividal": posti 3-5 fuori tema con 0,80) e misura dei fuori tema mostrati.

Uso, dalla cartella del progetto:
  .venv/Scripts/python esplorazione/diagnosi_coda.py [--tutte] [domanda ...]
Per ogni domanda: analisi (`generica`, `sezione`, `localita`), se si entra in modalita' `elenco`, i primi 8 per `punti` con
`pura`, sezione, "FUORI" se la sezione non e' fra quelle degli attesi, e dove taglierebbe la coda di oggi. Con `--tutte`
lo stesso per tutte le domande con `quanti: 3` dei set (ufficiale, bozza 2, conversazioni, schede 5 e 6), poi il riassunto
degli schemi. Indice in memoria (uguale a Qdrant, Task 8.3); vettori delle domande in `data/interim/vettori_domande.pkl`.
"""
import os
import sys
from collections import Counter
from pathlib import Path

os.environ.setdefault("RAG_CARTELLA_MODELLI", r"C:\Users\EliaMezzasalma\modelli_hf")
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")

import numpy as np  # noqa: E402
from cache_corpus import corpus_e_chunk  # noqa: E402
from misure_embedding import CARTELLA_CACHE  # noqa: E402
from misure_indice import CACHE_DOMANDE, schede, sezioni_attese  # noqa: E402
from misure_pipeline import BASE, indice_per_localita  # noqa: E402
from misure_ricerca import ConCache, prove  # noqa: E402

from rag_fvg.embedding import codifica_con_cache  # noqa: E402
from rag_fvg.ricerca import IndiceMemoria, Motore  # noqa: E402

class Spia:
    """Ricorda l'ultimo `_ordina` del motore: punti, pura e se la ricerca era un elenco."""

    def __init__(self, motore: Motore):
        self.motore, self.originale = motore, motore._ordina
        motore._ordina = self

    def __call__(self, a, maschera, elenco):
        self.punti, self.pura = self.originale(a, maschera, elenco)
        self.elenco, self.analisi = elenco, a
        return self.punti, self.pura


def prepara() -> tuple[Motore, ConCache]:
    corpus, chunks = corpus_e_chunk(*BASE)
    emb = ConCache(CACHE_DOMANDE)
    vettori = codifica_con_cache(emb.emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)
    return Motore(IndiceMemoria(chunks, vettori), corpus, emb), emb


def cerca(motore: Motore, q: dict, k: int | None):
    f = dict(q.get("filtri") or {})
    loc = motore.corpus.risolvi(f["localita"]) if f.get("localita") else None
    vic = motore.corpus.risolvi(f["vicino_a"]) if f.get("vicino_a") else None
    if f.get("localita") and loc is None:
        return []
    return motore.cerca(q["domanda"], loc, f.get("sezione"), vic, f.get("raggio_km"), f.get("mese"), k=k)[0]


def mostra(motore: Motore, spia: Spia, q: dict, sezioni: set[str] | None) -> dict:
    """Stampa la diagnosi di una domanda e restituisce i numeri per il riassunto."""
    risultati = cerca(motore, q, None)
    a = spia.analisi
    p = motore.parametri
    print(f"\n=== {q.get('gruppo', '')} {q.get('id', '')}: «{q['domanda']}» filtri={q.get('filtri') or {}}")
    print(f"    corretto={a.corretto!r} generica={a.generica} sezione={a.sezione} localita={a.localita} citate={a.citate} "
          f"quanti={a.quanti} elenco={spia.elenco} | attese: {sorted(sezioni) if sezioni else '?'}")
    punti, pura = spia.punti, spia.pura
    massimo = punti.max()
    for n, i in enumerate(np.argsort(-punti, kind="stable")[:8], 1):
        if not np.isfinite(punti[i]):
            break
        c = motore.chunks[i]
        fuori = sezioni is not None and c.sezione not in sezioni
        tagliato = not spia.elenco and (punti[i] < massimo - p.coda or pura[i] < p.soglia)
        print(f"    {n}. punti={punti[i]:.3f} pura={pura[i]:.3f} {'FUORI' if fuori else '     '} {'(coda)' if tagliato else '      '} "
              f"{c.sezione} | {c.nome or c.testo.splitlines()[-1][:60]}")
    mostrati = [r.chunk.sezione for r in risultati]
    fuori = [s for s in mostrati if sezioni is not None and s not in sezioni]
    print(f"    mostrati (k automatico = {a.quanti}): {mostrati} -> fuori tema {len(fuori)}")
    # schema del caso Cividale: si chiede una sezione (a.sezione) ma i fuori tema mostrati sono di un'altra sezione
    return {"mostrati": len(mostrati), "fuori": len(fuori), "elenco": spia.elenco, "sezione": a.sezione, "generica": a.generica,
            "fuori_sezioni": fuori, "con_localita": bool(a.localita or (q.get("filtri") or {}).get("localita"))}


def main() -> None:
    motore, emb = prepara()
    spia = Spia(motore)
    indice = indice_per_localita(motore.chunks)
    domande = [a for a in sys.argv[1:] if not a.startswith("--")]
    for d in domande:
        mostra(motore, spia, {"domanda": d}, None)
    if "--tutte" in sys.argv:
        gruppi = prove() | schede()
        schemi, totale = Counter(), Counter()
        for g in ("ufficiale, con i filtri", "bozza 2", "conversazioni", "scheda 5", "scheda 6"):
            for q in gruppi[g]:
                if q.get("quanti") != 3 or not q["attesi"]:
                    continue
                sezioni = sezioni_attese(indice, q["attesi"])
                if sezioni is None:
                    totale["escluse (sezione non ricavabile)"] += 1
                    continue
                m = mostra(motore, spia, {**q, "gruppo": g}, sezioni)
                totale["domande"] += 1
                totale["mostrati"] += m["mostrati"]
                totale["fuori tema mostrati"] += m["fuori"]
                if m["fuori"]:
                    chiave = ("elenco" if m["elenco"] else "non elenco") + (", sezione nota" if m["sezione"] else ", sezione ignota") \
                        + (", generica" if m["generica"] else ", con contenuto")
                    schemi[chiave] += 1
        print("\n=== Riassunto (k automatico, domande con quanti: 3 e attesi)")
        for c, v in totale.items():
            print(f"    {c}: {v}")
        print("    domande con fuori tema, per schema:")
        for c, v in schemi.most_common():
            print(f"      {c}: {v}")
    emb.salva()


if __name__ == "__main__":
    main()

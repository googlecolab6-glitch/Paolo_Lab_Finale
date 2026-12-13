"""Stato di partenza (2026-12-12) di due decisioni: aree nel filtro («Sesto in Alto Adige») e luoghi esterni corretti nel testo
(«a Legnano»). Solo regole, nessun modello. Uso: .venv/Scripts/python esplorazione/nomi_esterni_stato.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")
from cache_corpus import corpus_e_chunk
from rag_fvg import domanda as D

corpus, chunks = corpus_e_chunk()[:2]
corr = D.Correttore(c.testo for c in chunks)
print("aree esterne", len(D.aree_esterne()), [a for a in sorted(D.aree_esterne()) if any(x in a for x in ("adige", "tirol", "trentino", "aosta", "carinzia", "istria"))])
print("tutte:", "; ".join(sorted(D.aree_esterne())))
for n in ("sesto", "san candido", "moggio", "legnano", "cordova"):
    print(n, "| esatto:", corpus.risolvi_esatto(n), "| esterno:", n in D.luoghi_esterni(), "| contenitori:", sorted(D.contenitori_esterni().get(n, ())))
for n in ("Sesto in Alto Adige", "Sesto, Alto Adige", "Sesto (Alto Adige)", "Sesto in Trentino-Alto Adige", "Sesto in Sudtirolo", "Moggio in Lombardia"):
    print(n, "->", D.fuori_dal_fvg(n, corpus))
for q in ("cosa vedere a Sesto in Alto Adige", "cosa vedere a Sesto", "cosa vedere a Legnano", "cosa vedere a Cordova"):
    a = D.analizza_domanda(q, corpus, corr)
    print(q, "->", a.localita, a.esterna, a.omonimo, repr(a.testo))
from rag_fvg.domanda import _parola_scritta_male_come_prima as vecchia
casi = []
for n in sorted(D.luoghi_esterni()):
    if len(n) >= 4 and n.isalpha() and n not in D.COMUNI and corpus.risolvi_esatto(n) is None:
        loc = vecchia(n, corpus, corr)
        if loc: casi.append((n, loc))
print("luoghi esterni di una parola:", sum(n.isalpha() for n in D.luoghi_esterni()), "corretti in nostri:", len(casi))
print("; ".join(f"{a}->{b}{sorted(D.contenitori_esterni().get(a, ()))[:3]}" for a, b in casi))

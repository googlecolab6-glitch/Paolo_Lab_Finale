"""Verifica su campioni del dump reale delle regole di arricchimento (al_coperto, mesi, eventi regionali).

Uso: python -I esplorazione/verifica_arricchimento.py data/raw/itwikivoyage-20261101-pages-articles.xml.bz2
(serve rag/src nel percorso: lo script lo aggiunge da solo; lettura del dump ~3-4 minuti).
"""
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rag" / "src"))

from rag_fvg.arricchimento import classifica_al_coperto, dividi_eventi_regionali, estrai_mesi  # noqa: E402
from rag_fvg.corpus import PAGINA_REGIONALE, costruisci_corpus, normalizza  # noqa: E402
from rag_fvg.dump import leggi_pagine  # noqa: E402
from rag_fvg.geo import carica_comuni  # noqa: E402
from rag_fvg.wikitext import analizza_pagina  # noqa: E402


def main(percorso: str) -> None:
    pagine = list(leggi_pagine(percorso))
    corpus = costruisci_corpus(pagine)
    print(f"localita nel corpus: {len(corpus.localita)}")
    esiti: dict[str, list[tuple[str, str, str]]] = {"sì": [], "no": [], "non so": []}
    comuni = carica_comuni()
    righe_eventi = []
    regionali = []
    for titolo, p in corpus.pagine.items():
        for b in analizza_pagina(p.testo):
            for s in b.schede:
                esiti[classifica_al_coperto(s)].append((titolo, s.tipo, s.nome))
            if b.sezione == "Eventi e feste" and titolo != PAGINA_REGIONALE:
                for riga in b.testo.splitlines():
                    if riga.lstrip().startswith("*"):
                        righe_eventi.append((titolo, riga.strip()))
            if b.sezione == "Eventi e feste" and titolo == PAGINA_REGIONALE:
                regionali += dividi_eventi_regionali(b, corpus, comuni)
    tot = sum(len(v) for v in esiti.values())
    print(f"\n== al_coperto su {tot} schede ==")
    for k, v in esiti.items():
        print(f"{k}: {len(v)} ({100 * len(v) / tot:.1f}%)")
    prime = Counter()
    for _, _, nome in esiti["non so"]:
        parole = normalizza(nome).split()
        if parole:
            prime[parole[0]] += 1
    print("\n20 prime parole piu' frequenti tra i 'non so':")
    for parola, n in prime.most_common(20):
        print(f"  {parola}: {n}")
    rng = random.Random(0)
    for k in ("sì", "no"):
        print(f"\n15 esempi casuali '{k}':")
        for t, tipo, nome in rng.sample(esiti[k], min(15, len(esiti[k]))):
            print(f"  [{tipo}] {nome}  ({t})")
    con = [r for r in righe_eventi if estrai_mesi(r[1])]
    senza = [r for r in righe_eventi if not estrai_mesi(r[1])]
    print(f"\n== righe 'Eventi e feste' delle pagine locali: {len(righe_eventi)}; con >=1 mese: {len(con)}; senza: {len(senza)} ==")
    print("10 esempi senza mese:")
    for t, r in rng.sample(senza, min(10, len(senza))):
        print(f"  ({t}) {r[:160]}")
    print(f"\n== pagina regionale: {len(regionali)} eventi ==")
    con_loc = [e for e in regionali if e.localita]
    print(f"con localita: {len(con_loc)}; solo luoghi_citati: {len(regionali) - len(con_loc)}; senza mesi: {sum(not e.mesi for e in regionali)}")
    for e in regionali:
        print(f"  loc={e.localita!r} citati={e.luoghi_citati} mesi={e.mesi} | {e.testo[:110]}")
    print()
    print("== eventi regionali senza localita': dettaglio di posizione ==")
    for e in regionali:
        if e.localita is None:
            print(f"  {e.dettaglio_posizione or 'nessun comune'}  | {e.testo[:80]}")


if __name__ == "__main__":
    main(sys.argv[1])

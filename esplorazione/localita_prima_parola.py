"""Task 8.8: quali parole la regola "refuso nella prima parola di un nome" ("cividal" -> Cividale del Friuli) trasforma in localita'.

Fa girare `analizza_domanda` con e senza la regola nuova su tutte le domande dei set (ufficiale, bozze, conversazioni, schede,
"luogo nel testo" e refusi di `misure_ricerca.py`) e elenca ogni parola riconosciuta dalla regola e ogni analisi che cambia.
Con `--stress N` aggiunge N versioni con refusi casuali (come `misure_ricerca.rovina`) di tutte le domande di tutti i set.

Uso, dalla cartella del progetto:  .venv/Scripts/python esplorazione/localita_prima_parola.py [--stress 5]
"""
import argparse
import random
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")

import yaml  # noqa: E402
from cache_corpus import corpus_e_chunk  # noqa: E402
from misure_ricerca import prove, rovina, separa  # noqa: E402

from rag_fvg import domanda  # noqa: E402
from rag_fvg.domanda import Correttore, analizza_domanda  # noqa: E402

SET = ["domande", "domande_bozza_2", "domande_bozza_3", "domande_bozza_4", "conversazioni", "conversazioni_3", "conversazioni_4",
       "scheda_5", "scheda_6"]


def testi_dei_set() -> list[tuple[str, str]]:
    """(origine, domanda) per ogni domanda e turno; con "@Luogo" anche la forma "... a Luogo" (come in misure_ricerca)."""
    fuori = []
    for nome in SET:
        for n, x in enumerate(yaml.safe_load((RADICE / f"valutazione/{nome}.yaml").read_text(encoding="utf-8")), 1):
            for m, t in enumerate(x.get("turni", [x]), 1):
                for campo in ("domanda", "utente", "riscritta"):
                    if t.get(campo):
                        d, loc = separa(t[campo])
                        ident = f"{nome}:{x.get('id', n)}" + (f".{m}" if "turni" in x else "")
                        fuori.append((ident, d))
                        if loc:
                            fuori.append((ident + " (a luogo)", f"{d.rstrip('?')} a {loc}"))
    return fuori


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stress", type=int, default=0, help="versioni con refusi casuali di tutte le domande")
    args = ap.parse_args()
    corpus, chunks = corpus_e_chunk()[:2]
    correttore = Correttore(c.testo for c in chunks)
    testi = testi_dei_set()
    testi += [(f"misure_ricerca:{g}:{q['id']}", q["domanda"]) for g, qs in prove().items() for q in qs]
    rnd = random.Random(8_8)
    base = list(testi)
    testi += [(f"stress{n}:{i}", rovina(d, rnd)) for n in range(1, args.stress + 1) for i, d in base]
    testi = list(dict.fromkeys(testi))  # niente doppioni (origine, testo)

    # un testo uguale con origini diverse si analizza una volta sola
    origini: dict[str, list[str]] = {}
    for ident, d in testi:
        origini.setdefault(d, []).append(ident)
    veri = {d for d, ids in origini.items() if not all(i.startswith("stress") for i in ids)}

    cache_parola: dict[str, str] = {}
    parola_vera = correttore.parola
    correttore.parola = lambda p: cache_parola[p] if p in cache_parola else cache_parola.setdefault(p, parola_vera(p))

    originale = domanda._prima_parola_con_refuso
    riconosciute: dict[tuple[str, str], list[str]] = {}
    trovate_qui: list[tuple[str, str]] = []

    def registra(parola, corpus_, correttore_):
        loc = originale(parola, corpus_, correttore_)
        if loc is not None:
            trovate_qui.append((parola, loc))
        return loc

    campi = ("localita", "citate", "vicino_a", "esterna", "sezione", "generica", "quanti")
    cambiate = []
    try:
        for d, ids in origini.items():
            trovate_qui.clear()
            domanda._prima_parola_con_refuso = registra
            dopo = analizza_domanda(d, corpus, correttore)
            if not trovate_qui:  # la regola non ha riconosciuto nulla: l'analisi e' quella di prima
                continue
            for chiave in trovate_qui:
                riconosciute.setdefault(chiave, []).extend(ids)
            domanda._prima_parola_con_refuso = lambda *a: None
            prima = analizza_domanda(d, corpus, correttore)
            diff = {c: (getattr(prima, c), getattr(dopo, c)) for c in campi if getattr(prima, c) != getattr(dopo, c)}
            if diff:
                cambiate.append((ids[0], d, diff))
    finally:
        domanda._prima_parola_con_refuso = originale
        correttore.parola = parola_vera

    print(f"Testi distinti analizzati: {len(origini)} (dei set: {len(veri)}, solo dalla prova di stress: {len(origini) - len(veri)})")
    print(f"\nParole riconosciute dalla regola nuova: {len(riconosciute)}")
    for (parola, loc), dove in sorted(riconosciute.items()):
        nei_set = any(not i.startswith("stress") for i in dove)
        print(f"- {parola!r} -> {loc}: {len(dove)} volte{' (ANCHE NEI SET)' if nei_set else ''}, es. {', '.join(dict.fromkeys(dove[:3]))}")
    print(f"\nAnalisi cambiate (testi distinti): {len(cambiate)}")
    for ident, d, diff in cambiate:
        print(f"- {ident}: {d!r} -> {diff}")

if __name__ == "__main__":
    main()

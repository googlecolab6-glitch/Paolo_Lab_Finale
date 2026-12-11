"""Soglia di "nessun risultato" con il filtro localita' (blocco 6 del 2026-12-11, caso Tolmezzo della batteria, `k03`).

Domanda: con `localita` i candidati sono gia' pochi e giusti di luogo; una soglia piu' bassa recupererebbe "Musei sulle tradizioni
friulane a Tolmezzo" (0,476 contro 0,48) senza far passare le domande senza risposta? Per ogni valore, solo sulle domande dei
gruppi di `misure_ricerca.prove()` che hanno il filtro localita': respinte (con risposta finite in nessun risultato), negative
(senza risposta riconosciute) e R@1; piu' i casi della batteria e i trabocchetti (quanti risultati restano).
Taratura come al Task 8 sul gruppo ufficiale con i filtri; gli altri gruppi verificano.

Uso: python esplorazione/soglia_con_filtro.py  (modello bge-m3 e Qdrant incorporato, ~15 minuti con la cache dei vettori).
"""
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.path.insert(0, str(RADICE / "esplorazione"))
import misure_ricerca as mr  # noqa: E402

from rag_fvg.ricerca import Motore, Parametri  # noqa: E402

VALORI = [0.48, 0.47, 0.46, 0.45, 0.44, 0.43, 0.42, 0.40]
EXTRA = [("Musei sulle tradizioni friulane", "Tolmezzo", True), ("museo sulle tradizioni friulane", "Tolmezzo", True),
         ("museo egizio", "Udine", False), ("spiagge", "Tolmezzo", False), ("funivia", "Grado", False),
         ("cioccolato", "Udine", False), ("mercatini", "Lignano Pineta", False), ("escape room", "Trieste", False)]


def main() -> None:
    corpus, chunks, vettori, emb = mr.prepara()
    indice, gruppi = mr.indice_qdrant(chunks, vettori), mr.prove()
    print("| soglia | gruppo | domande | respinte | negative | R@1 |\n|---|---|---|---|---|---|")
    extra = {}
    for v in VALORI:
        p = Parametri(soglia=v)
        for g, dom in gruppi.items():
            con = [q for q in dom if q["filtri"].get("localita")]
            if con:
                m = mr.valuta(Motore(indice, corpus, emb, p), con)
                print(f"| {v} | {g} | {len(con)} | {len(m['respinte'])} | {m['negative']} | {m['r@1']:.3f} |")
        mot = Motore(indice, corpus, emb, p)
        extra[v] = [len(mot.cerca(d, corpus.risolvi(loc), k=5)[0]) for d, loc, _ in EXTRA]
    print("\nRisultati dei casi della batteria e dei trabocchetti (0 = nessun risultato):")
    print("| caso | ha risposta | " + " | ".join(map(str, VALORI)) + " |")
    for i, (d, loc, ha) in enumerate(EXTRA):
        print(f"| {d} @{loc} | {'sì' if ha else 'no'} | " + " | ".join(str(extra[v][i]) for v in VALORI) + " |")


if __name__ == "__main__":
    main()

"""Misure di `Motore` (ricerca.py) su quattro gruppi di domande, per confrontare le configurazioni.

Uso, dalla cartella del progetto:  .venv/Scripts/python valutazione/misure_ricerca.py
Scrive `valutazione/risultati/misure_ricerca.md`. Gruppi:
- ufficiale: valutazione/domande.yaml, come le scrive l'utente e con i filtri che passerebbe l'agente (serve a tarare);
- bozza 2 e conversazioni (turni in forma autonoma): usate solo come verifica, non per tarare;
- luogo nel testo: tutte le domande con "@Udine" riscritte con "a Udine", senza filtro;
- refusi: le domande della bozza 2 con errori di battitura generati a caso (seme fisso, cinque versioni di ognuna);
- luogo nel testo con refusi (Task 8.8): le domande di "luogo nel testo" con gli stessi errori casuali (altro seme fisso, cinque
  versioni), che qui possono cadere anche sul nome della localita' ("a Gemoa"). Una riga in piu' rifa' "finale" senza la regola
  della prima parola con refuso (`domanda._prima_parola_con_refuso`, tolta con un monkeypatch solo qui), per vederne il guadagno.
"""
import os
import pickle
import random
import sys
import time
from pathlib import Path

os.environ.setdefault("RAG_CARTELLA_MODELLI", r"C:\Users\EliaMezzasalma\modelli_hf")
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")

import numpy as np  # noqa: E402
import yaml  # noqa: E402
from cache_corpus import corpus_e_chunk  # noqa: E402
from misure_embedding import CARTELLA_CACHE, domande_incluse  # noqa: E402
from misure_pipeline import BASE, DOMANDE, DUMP, chunk_corrispondenti, indice_per_localita, parole  # noqa: E402

from rag_fvg import domanda as domanda_mod  # noqa: E402
from rag_fvg.chunking import ParametriChunk, chunk_corpus  # noqa: E402
from rag_fvg.config import Impostazioni  # noqa: E402
from rag_fvg.corpus import costruisci_corpus  # noqa: E402
from rag_fvg.dedup import deduplica  # noqa: E402
from rag_fvg.dump import leggi_pagine  # noqa: E402
from rag_fvg.embedding import codifica_con_cache, crea_embedder  # noqa: E402
from rag_fvg.geo import carica_comuni  # noqa: E402
from rag_fvg.indice import IndiceQdrant, apri_indice  # noqa: E402
from rag_fvg.ricerca import Motore, Parametri  # noqa: E402

SEME = 20261204
GIRI_REFUSI = 5  # versioni con errori casuali diversi: una sola dipenderebbe troppo dal caso
REPORT = RADICE / "valutazione" / "risultati" / "misure_ricerca.md"


class ConCache:
    """Embedder che ricorda i vettori delle domande: confrontare configurazioni non ricodifica nulla."""

    def __init__(self, percorso: Path | None = None):
        self.percorso = percorso
        self.voci = pickle.loads(percorso.read_bytes()) if percorso and percorso.exists() else {}
        self._emb = None

    @property
    def emb(self):
        if self._emb is None:
            self._emb = crea_embedder("bge-m3", Impostazioni().cartella_modelli)
        return self._emb

    def codifica_query(self, testo: str):
        if testo not in self.voci:
            self.voci[testo] = self.emb.codifica_query(testo)
        return self.voci[testo]

    def salva(self):
        if self.percorso:
            self.percorso.write_bytes(pickle.dumps(self.voci))


def separa(testo: str) -> tuple[str, str | None]:
    domanda, _, loc = testo.partition("@")
    return domanda.strip(), loc.strip() or None


def rovina(testo: str, rnd: random.Random) -> str:
    """Un errore di battitura (lettera tolta, doppia, scambiata) in circa meta' delle parole di almeno 4 lettere."""
    fuori = []
    for p in testo.split():
        if len(p) >= 4 and p.isalpha() and rnd.random() < 0.5:
            i = rnd.randrange(1, len(p) - 1)
            p = rnd.choice([p[:i] + p[i + 1:], p[:i] + p[i] + p[i:], p[:i] + p[i + 1] + p[i] + p[i + 2:]])
        fuori.append(p)
    return " ".join(fuori)


def prove() -> dict[str, list[dict]]:
    """{gruppo: [{id, domanda, filtri, attesi, esito}]}; `attesi` vuoto = ci si aspetta nessun risultato."""
    ufficiali = yaml.safe_load(DOMANDE.read_text(encoding="utf-8"))
    incluse = domande_incluse(ufficiali)
    negative = [q for q in ufficiali if q["esito"] == "nessun_risultato"]
    voce = lambda q, f, d=None: {"id": q["id"], "domanda": d or q["domanda"], "filtri": f, "attesi": q.get("attesi") or [],
                                 "quanti": q.get("quanti")}
    bozza = []
    for q in yaml.safe_load((RADICE / "valutazione/domande_bozza_2.yaml").read_text(encoding="utf-8")):
        d, loc = separa(q["domanda"])
        bozza.append(voce(q, {"localita": loc} if loc else {}, d))
    rnd = random.Random(SEME)
    conv = []
    for c in yaml.safe_load((RADICE / "valutazione/conversazioni.yaml").read_text(encoding="utf-8")):
        for n, t in enumerate(c["turni"], 1):
            d, loc = separa(t.get("riscritta") or t["utente"])
            conv.append({"id": f"{c['id']}.{n}", "domanda": d, "filtri": {"localita": loc} if loc else {}, "attesi": t["attesi"],
                         "quanti": t.get("quanti")})
    nel_testo = []  # "parcheggio @Udine" -> "parcheggio a Udine": il luogo c'e', ma chi chiama non usa il filtro
    for nome in ("domande_bozza_2", "domande_bozza_3", "conversazioni", "conversazioni_3"):
        for x in yaml.safe_load((RADICE / f"valutazione/{nome}.yaml").read_text(encoding="utf-8")):
            for n, t in enumerate(x.get("turni", [x]), 1):
                d, loc = separa(t.get("riscritta") or t.get("utente") or t["domanda"])
                if loc:
                    nel_testo.append({"id": x["id"] + (f".{n}" if "turni" in x else ""), "domanda": f"{d.rstrip('?')} a {loc}",
                                      "filtri": {}, "attesi": t["attesi"]})
    return {
        "ufficiale, domanda grezza": [voce(q, {}) for q in incluse + negative],
        "ufficiale, con i filtri": [voce(q, q["filtri"]) for q in incluse + negative],
        "bozza 2": bozza,
        "bozza 2 con refusi": [{**q, "id": f"{q['id']}/{n}", "domanda": rovina(q["domanda"], rnd)}
                               for n in range(1, GIRI_REFUSI + 1) for q in bozza if q["attesi"]],
        "conversazioni": conv,
        "luogo nel testo invece che nel filtro": nel_testo,
        # seme a parte: i gruppi di prima restano identici. Qui il refuso puo' cadere anche sul nome della localita' ("a Gemoa")
        "luogo nel testo con refusi": [{**q, "id": f"{q['id']}/{n}", "domanda": rovina(q["domanda"], rnd_luogo)}
                                       for rnd_luogo in [random.Random(SEME + 1)] for n in range(1, GIRI_REFUSI + 1)
                                       for q in nel_testo if q["attesi"]],
    }


def valuta(motore: Motore, domande: list[dict]) -> dict:
    indice = indice_per_localita(motore.chunks)
    r5, rr, r1, negative_ok, perse, n_ris, errori, prime = [], [], [], [], [], [], [], []
    for q in domande:
        f = dict(q["filtri"])
        loc, vic = (motore.corpus.risolvi(f[c]) if f.get(c) else None for c in ("localita", "vicino_a"))
        attesi = [a for a in q["attesi"] if "localita" in a]
        if f.get("localita") and loc is None:
            risultati = []
        else:
            risultati, _ = motore.cerca(q["domanda"], loc, f.get("sezione"), vic, f.get("raggio_km"), f.get("mese"), k=5)
        if not attesi:
            negative_ok.append(not risultati)
            if risultati:
                errori.append((q["id"], "doveva dire 'nessun risultato'", q["domanda"], risultati[0]))
            continue
        n_ris.append(len(risultati))
        ids = [{r.chunk.id, *r.doppioni} for r in risultati]
        insiemi = [{c.id for c in chunk_corrispondenti(indice, a)} for a in attesi]
        r5.append(sum(any(s & x for x in ids) for s in insiemi) / len(insiemi))
        unione = set().union(*insiemi)
        primo = next((n for n, x in enumerate(ids, 1) if x & unione), None)
        rr.append(1 / primo if primo else 0.0)
        r1.append(primo == 1)
        if primo == 1:
            prime.append(q["id"])
        if not risultati:
            perse.append(q["id"])
        if primo is None:
            errori.append((q["id"], "atteso assente", q["domanda"], risultati[0] if risultati else None))
    return {"n": len(r5), "recall@5": float(np.mean(r5)), "r@1": float(np.mean(r1)), "mrr": float(np.mean(rr)), "colpite": sum(x > 0 for x in rr),
            "negative": f"{sum(negative_ok)}/{len(negative_ok)}", "respinte": perse,
            "risultati_medi": float(np.mean(n_ris)), "errori": errori, "prime": prime}


def indice_qdrant(chunks, vettori) -> IndiceQdrant:
    """Indice Qdrant dei chunk (Task 8.3): incorporato in `data/rag/qdrant/` (o `RAG_QDRANT_PERCORSO`), server se c'e'
    `RAG_QDRANT_URL`. La collezione si ricostruisce da sola se i chunk sono cambiati. Un solo processo alla volta."""
    cfg = Impostazioni()
    percorso = cfg.qdrant_percorso if cfg.qdrant_percorso.is_absolute() else RADICE / cfg.qdrant_percorso
    return apri_indice(chunks, vettori, None, "bge-m3", percorso=percorso, url=cfg.qdrant_server or None)


def prepara():
    corpus, chunks = corpus_e_chunk(*BASE)
    emb = ConCache()
    vettori = codifica_con_cache(emb.emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)
    return corpus, chunks, vettori, emb


CONFIGURAZIONI = {
    "prima (solo denso, domanda grezza)": Parametri(peso_parole=0, peso_sparse=0, interpreta=False, doppioni=False, soglia=-1, coda=9),
    "denso + parole esatte": Parametri(interpreta=False, doppioni=False, soglia=-1, coda=9),
    "finale": Parametri(),
}


def main() -> None:
    corpus, chunks, vettori, emb = prepara()
    indice, gruppi = indice_qdrant(chunks, vettori), prove()
    out = ["# Misure della ricerca", "",
           "Generato da `valutazione/misure_ricerca.py`. R@1 = quota delle domande con risposta che hanno un passaggio atteso al primo posto. "
           "Colpite = domande con almeno un passaggio atteso fra i 5 mostrati. "
           "Negative = domande senza risposta in cui la ricerca lo dice. Respinte = domande con risposta finite in "
           "'nessun risultato'. Il gruppo ufficiale serve a tarare, gli altri a verificare.", "",
           "| gruppo | configurazione | R@1 | recall@5 | MRR | colpite | negative | respinte | risultati medi |", "|---|---|---|---|---|---|---|---|---|"]
    dettagli = []
    for g, domande in gruppi.items():
        for nome, p in CONFIGURAZIONI.items():
            m = valuta(Motore(indice, corpus, emb, p), domande)
            out.append(f"| {g} | {nome} | {m['r@1']:.3f} | {m['recall@5']:.3f} | {m['mrr']:.3f} | {m['colpite']}/{m['n']} | {m['negative']} | "
                       f"{len(m['respinte'])} | {m['risultati_medi']:.1f} |")
        if g == "luogo nel testo con refusi":  # guadagno della regola del Task 8.8: "finale" senza di essa, solo in questa misura
            originale = domanda_mod._prima_parola_con_refuso
            try:
                domanda_mod._prima_parola_con_refuso = lambda *a: (domanda_mod.NIENTE, None)  # firma del Task 9.3
                s = valuta(Motore(indice, corpus, emb, Parametri()), domande)
            finally:
                domanda_mod._prima_parola_con_refuso = originale
            out.append(f"| {g} | finale senza la regola 8.8 (prima parola con refuso) | {s['r@1']:.3f} | {s['recall@5']:.3f} | {s['mrr']:.3f} | "
                       f"{s['colpite']}/{s['n']} | {s['negative']} | {len(s['respinte'])} | {s['risultati_medi']:.1f} |")
        dettagli += ["", f"## Errori rimasti: {g}", ""]
        for i, tipo, d, r in m["errori"]:
            dettagli.append(f"- {i} ({tipo}): {d}" + (f" → {r.chunk.id}, {r.punteggio:.3f}" if r else " → nessun risultato"))
    motore, tempi = Motore(indice, corpus, emb), []
    for q in gruppi["bozza 2"]:
        emb.voci.clear()
        t = time.perf_counter()
        motore.cerca(q["domanda"], k=5)
        tempi.append(time.perf_counter() - t)
    out += ["", f"Tempo per ricerca (codifica compresa): mediana {np.median(tempi):.2f} s, p95 {np.percentile(tempi, 95):.2f} s."]
    REPORT.write_text("\n".join(out + dettagli) + "\n", encoding="utf-8")
    print("\n".join(out + dettagli))


if __name__ == "__main__":
    main()

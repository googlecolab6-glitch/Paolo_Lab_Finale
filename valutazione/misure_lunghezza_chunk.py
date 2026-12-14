"""Confronto delle lunghezze dei passaggi (Task 12-13, ridotto) con bge-m3: 150/250/350/500/700/1000 parole e 250 senza sovrapposizione.

Uso, dalla cartella del progetto:  .venv/Scripts/python valutazione/misure_lunghezza_chunk.py
La codifica gira in un contenitore temporaneo (`codifica_testi.py`, immagine `assistente-fvg-strumenti`, senza rete): su questo
Windows una regola di sicurezza blocca una DLL di pyarrow. Non tocca l'indice del prodotto: ricerca in memoria (equivalente a Qdrant, misure_indice.md), vettori nuovi in
`data/interim/lunghezza_chunk/`. Si ricodificano solo i passaggi il cui testo non esiste gia' a 250.
Le domande sono i gruppi di `misure_ricerca.py` piu' quelle del giro di test manuali del 2026-12-13, riscritte in forma autonoma e
passate a `cerca_luoghi` (solo RAG, senza il modello che scrive la risposta).
Scrive `valutazione/risultati/misure_lunghezza_chunk.md` e `.json`.
"""
import json
import pickle
import subprocess
import sys
import time

import misure_ricerca as mr  # imposta percorsi, UTF-8 e cartella dei modelli
import numpy as np
from cache_corpus import corpus_e_chunk
from misure_embedding import CARTELLA_CACHE
from misure_pipeline import parole

from rag_fvg.chunking import ParametriChunk, chunk_corpus
from rag_fvg.dedup import deduplica
from rag_fvg.embedding import Vettori, _leggi_cache, hash_testo
from rag_fvg.geo import carica_comuni
from rag_fvg.ricerca import IndiceMemoria, Motore, Parametri

BASE = (250, 0.15)
LUNGHEZZE = [(150, 0.15), BASE, (250, 0.0), (350, 0.15), (500, 0.15), (700, 0.15), (1000, 0.15)]
CARTELLA = mr.RADICE / "data" / "interim" / "lunghezza_chunk"
REPORT = mr.RADICE / "valutazione" / "risultati" / "misure_lunghezza_chunk.md"
CONFIGURAZIONI = {
    "prodotto": Parametri(),
    "prodotto senza soglia": Parametri(soglia=-1),
    "solo denso": Parametri(peso_parole=0, peso_sparse=0, interpreta=False, doppioni=False, soglia=-1, coda=9),
}
# (prova, query, localita, testi attesi: ne basta uno; None = ci si aspetta un errore, nessun passaggio)
MANUALI = [
    ("A1", "cosa vedere", "gorizzia", ["Castello", "Sant'Ignazio"]),
    ("A2", "castello orari", "Gorizia", ["Borgo Castello"]),
    ("A3", "dove mangiare", "Gorizia", ["Trattoria da Gianni"]),
    ("A7", "cosa vedere al coperto se piove", "Grado", ["Santa Maria delle Grazie", "Battistero"]),
    ("A8", "feste ed eventi", "Gorizia", ["Amidei", "Folklore", "Gusti di frontiera"]),
    ("B1", "cosa vedere", "Venezia", None),
    ("B2", "cosa vedere", "Muggia", ["Castello", "Duomo", "Muggia Vecchia"]),
    ("B3", "pizzeria", "Muggia", ["Aquila", "Alla Mamola", "Alla Tappa"]),
    ("B4", "pizzeria", "Tricesimo", None),
    ("B5", "cosa vedere", "San Vito di Cadore", None),
    ("S1", "pncejabceh", None, None),
    ("S2", "risiera di san sabba orari e prezzo", None, ["Palatucci"]),
    ("S3", "grotta gigante prezzo bambino di 8 anni", None, ["8,00"]),
    ("S4", "cosa fare al coperto se piove", "Trieste", ["Trieste"]),
    ("S5", "casinò", "Sauris", None),
    ("S6", "piatti tipici friulani", None, ["frico", "Frico", "jota", "Jota", "gnocchi"]),
]


class Domande:
    """Vettori gia' calcolati; i testi che mancano si annotano e si codificano tutti insieme, poi si rifanno le ricerche."""

    def __init__(self, segnaposto: Vettori):
        self.voci, self.mancanti, self.segnaposto = {}, set(), segnaposto

    def codifica_query(self, testo: str) -> Vettori:
        if testo not in self.voci:
            self.mancanti.add(testo)
            return self.segnaposto
        return self.voci[testo]


def codifica(voci: list[tuple[str, str]]) -> dict[tuple[str, str], Vettori]:
    file = CARTELLA / "vettori.pkl"
    fatti = pickle.loads(file.read_bytes()) if file.exists() else {}
    if any(v not in fatti for v in voci):
        (CARTELLA / "da_codificare.json").write_text(json.dumps(voci, ensure_ascii=False), encoding="utf-8")
        subprocess.run(["docker", "run", "--rm", "--network", "none", "--cpus", "5", "-e", "HF_HUB_OFFLINE=1", "-e", "PYTHONDONTWRITEBYTECODE=1",
                        "-v", "assistente-fvg_modelli:/modelli:ro", "-v", f"{CARTELLA}:/lavoro",
                        "-v", f"{mr.RADICE / 'valutazione' / 'codifica_testi.py'}:/codifica_testi.py:ro",
                        "--entrypoint", "python", "assistente-fvg-strumenti:latest", "/codifica_testi.py"], check=True)
        fatti = pickle.loads(file.read_bytes())
    return {v: Vettori(*fatti[v]) for v in voci}


def manuali(motore: Motore) -> dict[str, dict]:
    fuori = {}
    for prova, query, localita, attesi in MANUALI:
        r = motore.cerca_luoghi(query, localita)
        voci = r.get("risultati", [])
        tutto = "\n".join(v["testo"] + json.dumps(v["info"], ensure_ascii=False) for v in voci)
        ok = not voci if attesi is None else any(a in tutto for a in attesi)
        fuori[prova] = {"ok": ok, "errore": r.get("errore"), "ids": [v["id"] for v in voci], "testi": [v["testo"] for v in voci],
                        "parole": parole(tutto)}
    return fuori


def prova_tutto(tagli, noti, gruppi, corpus, emb, t0) -> dict:
    esiti: dict = {}
    for l in LUNGHEZZE:
        chunks = tagli[l]
        indice = IndiceMemoria(chunks, [noti[hash_testo(c.testo)] for c in chunks])
        e = {"chunk": len(chunks), "gruppi": {}}
        for nome, p in CONFIGURAZIONI.items():
            motore = Motore(indice, corpus, emb, p)
            if nome == "prodotto":
                e["manuali"] = manuali(motore)
            lunghe: list[int] = []

            def contata(*a, _cerca=motore.cerca, _lunghe=lunghe, **kw):
                r = _cerca(*a, **kw)
                _lunghe.append(sum(parole(x.chunk.testo) for x in r[0]))
                return r

            motore.cerca = contata
            for g, domande in gruppi.items():
                lunghe.clear()
                m = mr.valuta(motore, domande)
                mancate = {x[0] for x in m["errori"]}
                m["colpite_id"] = [q["id"] for q in domande if any("localita" in a for a in q["attesi"]) and q["id"] not in mancate]
                m["parole_medie"], m["parole_max"] = float(np.mean(lunghe)), max(lunghe)
                m["errori"] = [[x[0], x[1], x[2], x[3].chunk.id if x[3] else None] for x in m["errori"]]
                e["gruppi"].setdefault(g, {})[nome] = m
        esiti[l] = e
        print(f"{l} fatto ({time.time() - t0:.0f} s)", flush=True)
    return esiti


def main() -> None:
    t0 = time.time()
    corpus, _ = corpus_e_chunk(*BASE)
    comuni = carica_comuni()
    tagli = {l: deduplica(chunk_corpus(corpus, parole, ParametriChunk(*l), comuni), corpus) for l in LUNGHEZZE}
    noti = {h: v for f in (CARTELLA_CACHE, mr.RADICE / "rag" / "indice") for h, v in _leggi_cache(f / "vettori_bge-m3.npz").values()}
    CARTELLA.mkdir(parents=True, exist_ok=True)
    gruppi = mr.prove()
    nuovi = {hash_testo(c.testo): c.testo for ch in tagli.values() for c in ch if hash_testo(c.testo) not in noti}
    print(f"da codificare: {len(nuovi)} testi, {sum(map(parole, nuovi.values()))} parole", flush=True)
    campione = [c.testo for c in tagli[BASE][::170]]  # controllo: il contenitore deve dare gli stessi vettori dell'indice
    vettori = codifica([("documento", t) for t in [*campione, *nuovi.values()]])
    minimo = min(float(np.dot(vettori["documento", t].dense, noti[hash_testo(t)].dense)) for t in campione)
    print(f"controllo: coseno minimo con i vettori dell'indice su {len(campione)} passaggi = {minimo:.6f}", flush=True)
    assert minimo > 0.9999, "i vettori del contenitore non coincidono con quelli dell'indice"
    noti |= {h: vettori["documento", t] for h, t in nuovi.items()}
    emb = Domande(noti[hash_testo(campione[0])])
    while True:
        esiti = prova_tutto(tagli, noti, gruppi, corpus, emb, t0)
        if not emb.mancanti:
            break
        voci = [("domanda", t) for t in sorted(emb.mancanti)]
        print(f"domande da codificare: {len(voci)}", flush=True)
        emb.voci |= {t: v for (_, t), v in codifica(voci).items()}
        emb.mancanti.clear()

    base = esiti[BASE]
    out = ["# Lunghezza dei passaggi: confronto con bge-m3", "",
           "Generato da `valutazione/misure_lunghezza_chunk.py`. Lunghezze in parole (1 parola = circa 1,7 token di bge-m3). «+a −b» = domande "
           "guadagnate e perse rispetto a 250/0,15.", "",
           "| lunghezza | sovrapposizione | passaggi | ricodificati |", "|---|---|---|---|"]
    testi_base = {c.testo for c in tagli[BASE]}
    out += [f"| {l[0]} | {l[1]} | {len(tagli[l])} | {sum(c.testo not in testi_base for c in tagli[l])} |" for l in LUNGHEZZE]
    for nome in CONFIGURAZIONI:
        out += ["", f"## Configurazione: {nome}", "",
                "| gruppo | lunghezza | R@1 | recall@5 | MRR | colpite | negative | respinte | prime | colpite +/− | parole medie | parole max |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for g in gruppi:
            b = base["gruppi"][g][nome]
            for l in LUNGHEZZE:
                m = esiti[l]["gruppi"][g][nome]
                diff = lambda k: f"+{len(set(m[k]) - set(b[k]))} −{len(set(b[k]) - set(m[k]))}"
                out.append(f"| {g} | {l[0]}/{l[1]} | {m['r@1']:.3f} | {m['recall@5']:.3f} | {m['mrr']:.3f} | {m['colpite']}/{m['n']} | {m['negative']} "
                           f"| {len(m['respinte'])} | {diff('prime')} | {diff('colpite_id')} | {m['parole_medie']:.0f} | {m['parole_max']} |")
    out += ["", "## Domande del giro manuale (solo RAG)", "", "| lunghezza | ok | ko | prove con passaggi diversi da 250/0,15 |", "|---|---|---|---|"]
    for l in LUNGHEZZE:
        m, b = esiti[l]["manuali"], base["manuali"]
        out.append(f"| {l[0]}/{l[1]} | {sum(x['ok'] for x in m.values())}/{len(m)} | {', '.join(k for k, x in m.items() if not x['ok']) or '–'} "
                   f"| {', '.join(k for k in m if m[k]['testi'] != b[k]['testi']) or 'nessuna'} |")
    REPORT.write_text("\n".join(out) + "\n", encoding="utf-8")
    REPORT.with_suffix(".json").write_text(json.dumps({f"{l[0]}/{l[1]}": e for l, e in esiti.items()}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(out))
    print(f"FINITO in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    sys.exit(main())

"""Misure del Task 8: indice Qdrant (8.3), `quanti` (8.4), coda (8.6), configurazioni finali e ColBERT (8.7).

Task 8.3: `IndiceQdrant` (incorporato) da' gli stessi risultati di `IndiceMemoria`? E quanto tempo costa?

Uso, dalla cartella del progetto:  .venv/Scripts/python valutazione/misure_indice.py
Scrive `valutazione/risultati/misure_indice.md`. Criterio (spec §13.3): con `Parametri()` attuali, k = 5 e ColBERT spento,
stessi passaggi, stesso ordine, punteggi entro 1e-4 su tutti i gruppi di `misure_ricerca.py` e sulle schede 5 e 6.
Tempi: mediana e p95 per ricerca, con e senza filtri, con i vettori delle domande gia' calcolati (solo indice + `Motore`)
e, a parte, la sola chiamata all'indice senza maschera (il caso peggiore: tutti i ~3.400 chunk).
Qdrant incorporato in `data/rag/qdrant/` (chiudere prima la prova a mano: un solo processo alla volta).
Task 8.6: le varianti della coda (criteri §13.7 con k = 5, fuori tema mostrati con k automatico); solo quelle con
`--coda`, sostituite nel report esistente.
Task 8.7: tabella §13.6 per gruppo e configurazione (memoria, Qdrant, ColBERT varianti a e b), k automatico; solo quella con
`--finale` (~60 min), sostituita nel report esistente. La qualita' di ColBERT si misura con `IndiceMemoria(colbert=...)`
(stesso MaxSim di `IndiceQdrant.colbert`, provato nei test); i tempi di Qdrant incorporato con ColBERT vengono dal Task 8.5
(`misure_colbert_indice.py`). Le query ColBERT delle domande si ricordano in `data/interim/colbert_domande.pkl`.
"""
import os
import pickle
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
from misure_embedding import CARTELLA_CACHE  # noqa: E402
from misure_pipeline import BASE, chunk_corrispondenti, indice_per_localita  # noqa: E402
from misure_ricerca import ConCache, prepara, prove, separa, valuta  # noqa: E402

from rag_fvg.embedding import codifica_con_cache, colbert_con_cache  # noqa: E402

from rag_fvg.domanda import analizza_domanda  # noqa: E402
from rag_fvg.indice import apri_indice  # noqa: E402
from rag_fvg.ricerca import SEZIONI_EQUIVALENTI, IndiceMemoria, Motore, Parametri  # noqa: E402

TOLLERANZA = 1e-4
K = 5
PERCORSO = RADICE / "data" / "rag" / "qdrant"
REPORT = RADICE / "valutazione" / "risultati" / "misure_indice.md"


def schede() -> dict[str, list[dict]]:
    """Schede 5 e 6 come le usa `prova_a_mano.py --scheda`: domanda senza filtri."""
    out = {}
    for n in ("5", "6"):
        voci = yaml.safe_load((RADICE / "valutazione" / f"scheda_{n}.yaml").read_text(encoding="utf-8"))
        out[f"scheda {n}"] = [{"id": f"s{n}.{i}", "domanda": q["domanda"], "filtri": {}, "attesi": q.get("attesi") or [],
                               "quanti": q.get("quanti")} for i, q in enumerate(voci, 1)]
    return out


def cerca(motore: Motore, q: dict, k: int | None = K):
    """Stessa chiamata di `misure_ricerca.valuta` (k = None: automatico)."""
    f = dict(q["filtri"])
    loc, vic = (motore.corpus.risolvi(f[c]) if f.get(c) else None for c in ("localita", "vicino_a"))
    if f.get("localita") and loc is None:
        return []
    risultati, _ = motore.cerca(q["domanda"], loc, f.get("sezione"), vic, f.get("raggio_km"), f.get("mese"), k=k)
    return risultati


def confronta(a: list, b: list) -> tuple[str | None, float]:
    """(differenza o None, scarto massimo dei punteggi)."""
    ida, idb = [(r.chunk.id, tuple(r.doppioni)) for r in a], [(r.chunk.id, tuple(r.doppioni)) for r in b]
    scarto = max((abs(x.punteggio - y.punteggio) for x, y in zip(a, b)), default=0.0)
    if ida != idb:
        return f"ordine diverso: memoria {[x for x, _ in ida]} / qdrant {[x for x, _ in idb]}", scarto
    if scarto > TOLLERANZA:
        return f"punteggi diversi (scarto {scarto:.2e})", scarto
    return None, scarto


def tempi(funzione, voci) -> tuple[float, float, list[float]]:
    t = []
    for v in voci:
        inizio = time.perf_counter()
        funzione(v)
        t.append(time.perf_counter() - inizio)
    return float(np.median(t)), float(np.percentile(t, 95)), t


def etichette_quanti() -> dict[str, list[dict]]:
    """Domande con risposta e `quanti` (etichette del Task 8.1), per gruppo. La query e' quella che l'agente passerebbe:
    la riscritta se c'e' (conversazioni), senza "@Localita'", che diventa il filtro."""
    leggi = lambda nome: yaml.safe_load((RADICE / "valutazione" / f"{nome}.yaml").read_text(encoding="utf-8"))
    gruppi: dict[str, list[dict]] = {}
    voce = lambda id_, testo, quanti, filtro=None: {"id": id_, "domanda": testo, "quanti": quanti, "filtro": filtro}
    gruppi["ufficiale"] = [voce(q["id"], q["domanda"], q["quanti"], (q.get("filtri") or {}).get("localita") or (q.get("filtri") or {}).get("vicino_a"))
                           for q in leggi("domande") if "quanti" in q]
    for nome, gruppo in (("domande_bozza_2", "bozza 2"), ("scheda_5", "scheda 5"), ("scheda_6", "scheda 6")):
        voci = []
        for i, q in enumerate(leggi(nome), 1):
            if "quanti" in q:
                d, loc = separa(q["domanda"])
                voci.append(voce(q.get("id", f"{nome[-1]}.{i}"), d, q["quanti"], loc))
        gruppi[gruppo] = voci
    gruppi["conversazioni"] = []
    for c in leggi("conversazioni"):
        for n, t in enumerate(c["turni"]):
            if "quanti" in t:
                d, loc = separa(t.get("riscritta") or t["utente"])
                gruppi["conversazioni"].append(voce(f"{c['id']}.{n}", d, t["quanti"], loc))
    return gruppi


def misura_quanti(motore: Motore) -> list[str]:
    """Accuratezza di `Analisi.quanti` contro le etichette, per gruppo, con le domande sbagliate. Solo l'analisi: nessuna ricerca."""
    righe = ["", "## Quanti risultati: accuratezza di `quanti` (Task 8.4)", "",
             "Etichette del Task 8.1 (non ancora approvate dall'utente; regola in `valutazione/etichette_quanti.md`). "
             "Solo `analizza_domanda`, con il filtro di località quando la domanda ne ha uno.", "",
             "| gruppo | domande | giuste | accuratezza | 1 dato 1 | 3 dato 3 | 1 dato 3 (dà troppo poco) | 3 dato 1 (dà troppo) |",
             "|---|---|---|---|---|---|---|---|"]
    sbagliate, totale, giuste = [], 0, 0
    for gruppo, voci in etichette_quanti().items():
        c = {(e, d): 0 for e in (1, 3) for d in (1, 3)}  # (atteso, dato)
        for q in voci:
            dato = analizza_domanda(q["domanda"], motore.corpus, motore.correttore, cerca_localita=not q["filtro"]).quanti
            c[(q["quanti"], dato)] += 1
            if dato != q["quanti"]:
                sbagliate.append(f"- {gruppo} / {q['id']}: «{q['domanda']}» atteso {q['quanti']}, dato {dato}")
        n, ok = len(voci), c[(1, 1)] + c[(3, 3)]
        totale, giuste = totale + n, giuste + ok
        righe.append(f"| {gruppo} | {n} | {ok} | {ok / n:.1%} | {c[(1, 1)]}/{c[(1, 1)] + c[(1, 3)]} | {c[(3, 3)]}/{c[(3, 3)] + c[(3, 1)]} "
                     f"| {c[(1, 3)]} | {c[(3, 1)]} |")
    righe.append(f"| **tutti** | {totale} | {giuste} | {giuste / totale:.1%} | | | | |")
    return righe + ["", f"### Domande sbagliate ({len(sbagliate)})", "", *sbagliate]


# ---------------------------------------------------------------- Task 8.6: fuori tema mostrati e criteri della coda

GRUPPI_FUORI_TEMA = ("ufficiale, con i filtri", "bozza 2", "bozza 2 con refusi", "conversazioni", "scheda 5", "scheda 6")
CACHE_DOMANDE = RADICE / "data" / "interim" / "vettori_domande.pkl"


def sezioni_attese(indice, attesi: list[dict]) -> set[str] | None:
    """Sezioni dei passaggi attesi; per un atteso senza `sezione` quelle dei chunk che lo soddisfano. None = non ricavabile."""
    out: set[str] = set()
    for a in attesi:
        if "localita" not in a:
            return None
        trovate = {a["sezione"]} if "sezione" in a else {c.sezione for c in chunk_corrispondenti(indice, a)}
        if not trovate:
            return None
        for s in trovate:
            out |= next((v for v in SEZIONI_EQUIVALENTI.values() if s in v), {s})
    return out


def fuori_tema(motore: Motore, domande: list[dict]) -> dict:
    """Domande con `quanti: 3` e attesi, k automatico: risultati mostrati, di cui fuori tema (sezione non fra quelle degli
    attesi), e domande con un atteso fra i mostrati. Escluse le domande la cui sezione attesa non si ricava."""
    indice = indice_per_localita(motore.chunks)
    n = mostrati = fuori = giuste = escluse = 0
    for q in domande:
        if q.get("quanti") != 3 or not q["attesi"]:
            continue
        sezioni = sezioni_attese(indice, q["attesi"])
        if sezioni is None:
            escluse += 1
            continue
        f = dict(q["filtri"])
        loc, vic = (motore.corpus.risolvi(f[c]) if f.get(c) else None for c in ("localita", "vicino_a"))
        risultati = [] if f.get("localita") and loc is None else \
            motore.cerca(q["domanda"], loc, f.get("sezione"), vic, f.get("raggio_km"), f.get("mese"))[0]
        attesi = set().union(*({c.id for c in chunk_corrispondenti(indice, a)} for a in q["attesi"]))
        n += 1
        mostrati += len(risultati)
        fuori += sum(r.chunk.sezione not in sezioni for r in risultati)
        giuste += any({r.chunk.id, *r.doppioni} & attesi for r in risultati)
    return {"domande": n, "mostrati": mostrati, "fuori": fuori, "giuste": giuste, "escluse": escluse}


PRIMA_CODA = "prima (coda 0,2)"  # il default fino al Task 8.5: il riferimento dei criteri
VARIANTI_CODA = {
    PRIMA_CODA: Parametri(coda=0.2, coda_sezione=False),
    "A: coda_sezione": Parametri(coda=0.2, coda_sezione=True),
    "B: coda 0,15": Parametri(coda=0.15, coda_sezione=False),
    "C: coda 0,1 (default dal Task 8.6)": Parametri(coda=0.1, coda_sezione=False),
    "D: coda_sezione + coda 0,1": Parametri(coda=0.1, coda_sezione=True),
    "E: coda 0,05": Parametri(coda=0.05, coda_sezione=False),
}
CONTROLLO = ("ufficiale, domanda grezza", "ufficiale, con i filtri", "bozza 2 con refusi", "conversazioni")


def misura_coda() -> list[str]:
    """Varianti della coda: criteri §13.7 con k = 5 e fuori tema mostrati con k automatico. Indice in memoria (uguale a Qdrant)."""
    corpus, chunks = corpus_e_chunk(*BASE)
    emb = ConCache(CACHE_DOMANDE)
    vettori = codifica_con_cache(emb.emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)
    memoria = IndiceMemoria(chunks, vettori)
    gruppi = prove() | schede()
    misure: dict[str, dict] = {}
    for nome, p in VARIANTI_CODA.items():
        motore = Motore(memoria, corpus, emb, p)
        misure[nome] = {"k5": {g: valuta(motore, d) for g, d in gruppi.items()},
                        "ft": {g: fuori_tema(motore, gruppi[g]) for g in GRUPPI_FUORI_TEMA}}
        print(nome, "fatto", file=sys.stderr)
    emb.salva()
    base = misure[PRIMA_CODA]
    righe = ["", "## Coda più severa (Task 8.6)", "",
             "Diagnosi e regola in `valutazione/risultati/diagnosi_coda.md`. Indice in memoria (uguale a Qdrant). "
             "**k = 5 fisso:** R@1, colpite, respinte, negative per gruppo (criteri §13.7: colpite ufficiali al massimo −1 su 43, "
             "nessuna in meno su refusi e conversazioni, respinte mai in aumento). **k automatico:** fuori tema mostrati = risultati "
             "delle domande con `quanti: 3` la cui sezione non è fra quelle dei passaggi attesi.", "",
             "### k = 5 fisso", "", "| gruppo | " + " | ".join(VARIANTI_CODA) + " |", "|---|" + "---|" * len(VARIANTI_CODA)]
    for g in gruppi:
        celle = []
        for nome in VARIANTI_CODA:
            m = misure[nome]["k5"][g]
            celle.append(f"R@1 {m['r@1']:.3f} · colpite {m['colpite']}/{m['n']} · resp. {len(m['respinte'])} · neg. {m['negative']} "
                         f"· ris. {m['risultati_medi']:.1f}")
        righe.append(f"| {g} | " + " | ".join(celle) + " |")
    righe += ["", "### k automatico: fuori tema mostrati (domande con `quanti: 3`)", "",
              "| gruppo | " + " | ".join(VARIANTI_CODA) + " |", "|---|" + "---|" * len(VARIANTI_CODA)]
    tot = {nome: {"fuori": 0, "mostrati": 0, "giuste": 0, "domande": 0} for nome in VARIANTI_CODA}
    for g in GRUPPI_FUORI_TEMA:
        celle = []
        for nome in VARIANTI_CODA:
            f = misure[nome]["ft"][g]
            if g != "bozza 2 con refusi":
                for c in tot[nome]:
                    tot[nome][c] += f[c]
            celle.append(f"fuori {f['fuori']}/{f['mostrati']} · con atteso {f['giuste']}/{f['domande']}")
        righe.append(f"| {g} (escluse {misure[PRIMA_CODA]['ft'][g]['escluse']}) | " + " | ".join(celle) + " |")
    righe.append("| **totale senza refusi** | " + " | ".join(
        f"**fuori {t['fuori']}/{t['mostrati']}** · con atteso {t['giuste']}/{t['domande']}" for t in tot.values()) + " |")
    righe += ["", "### Criteri §13.7 rispetto alla coda 0,2", "", "| variante | colpite ufficiali (grezza / filtri) | refusi | conversazioni "
              "| respinte in aumento | fuori tema (senza refusi) | rispetta |", "|---|---|---|---|---|---|---|"]
    for nome in VARIANTI_CODA:
        k5 = misure[nome]["k5"]
        d = {g: k5[g]["colpite"] - base["k5"][g]["colpite"] for g in CONTROLLO}
        aumento = [g for g in gruppi if len(k5[g]["respinte"]) > len(base["k5"][g]["respinte"])]
        ok = min(d["ufficiale, domanda grezza"], d["ufficiale, con i filtri"]) >= -1 and d["bozza 2 con refusi"] >= 0 \
            and d["conversazioni"] >= 0 and not aumento
        f0, f1 = tot[PRIMA_CODA]["fuori"], tot[nome]["fuori"]
        righe.append(f"| {nome} | {d['ufficiale, domanda grezza']:+d} / {d['ufficiale, con i filtri']:+d} | {d['bozza 2 con refusi']:+d} | "
                     f"{d['conversazioni']:+d} | {', '.join(aumento) or 'no'} | {f0} → {f1} ({(f1 - f0) / f0:+.0%}) | "
                     f"{'sì' if ok else 'no'} |")
    perse = []
    for nome in list(VARIANTI_CODA)[1:]:
        for g in gruppi:
            prima = {e[0] for e in base["k5"][g]["errori"]}
            nuove = [e for e in misure[nome]["k5"][g]["errori"] if e[0] not in prima]
            perse += [f"- {nome} / {g} / {i}: {d} ({t})" for i, t, d, _ in nuove]
    righe += ["", "### Domande che peggiorano rispetto alla coda 0,2 (k = 5)", "", *(perse or ["nessuna"])]
    return righe


# ---------------------------------------------------------------- Task 8.7: configurazioni finali e ColBERT

CACHE_COLBERT_DOMANDE = RADICE / "data" / "interim" / "colbert_domande.pkl"
CODE_COLBERT = (0.02, 0.05, 0.1)
NUMERI_COLBERT = (10, 20, 50)
PESI_COLBERT = (0.3, 0.5, 1.0)
# Task 8.5 (`misure_colbert_indice.md`): Qdrant incorporato con ColBERT, 20 domande ufficiali con filtri, mediana / p95 per N
QDRANT_COLBERT_8_5 = {10: (1.322, 2.209), 20: (1.290, 2.037), 50: (1.326, 2.021)}
UFFICIALI = ("ufficiale, domanda grezza", "ufficiale, con i filtri")


class DomandeColbert:
    """Embedder delle misure: vettori densi/sparsi da `ConCache`, query ColBERT ricordate su disco (si codificano una volta)."""

    def __init__(self, base: ConCache, percorso: Path = CACHE_COLBERT_DOMANDE):
        self.base, self.percorso = base, percorso
        self.voci = pickle.loads(percorso.read_bytes()) if percorso.exists() else {}

    def codifica_query(self, testo: str):
        return self.base.codifica_query(testo)

    def codifica_colbert_query(self, testo: str):
        if testo not in self.voci:
            self.voci[testo] = self.base.emb.codifica_colbert_query(testo)
        return self.voci[testo]

    def salva(self) -> None:
        self.percorso.write_bytes(pickle.dumps(self.voci))
        self.base.salva()


def configurazioni_finali() -> dict[str, Parametri]:
    """Riferimento senza ColBERT, variante a (N x coda_colbert) e variante b (peso x N), elenchi esclusi."""
    c = {"memoria (default)": Parametri()}
    for n in NUMERI_COLBERT:
        for coda in CODE_COLBERT:
            c[f"a, N={n}, coda_colbert {coda:g}"] = Parametri(colbert_n=n, coda_colbert=coda)
    for w in PESI_COLBERT:
        for n in NUMERI_COLBERT:
            c[f"b, w={w:g}, N={n}"] = Parametri(colbert_n=n, colbert_peso=w)
    return c


def valuta_auto(motore: Motore, domande: list[dict]) -> dict:
    """k automatico: risultati mostrati in media, domande con un atteso fra i mostrati (con k = 1: primo), fuori tema mostrati
    nelle domande con `quanti: 3` (come `fuori_tema`)."""
    indice = indice_per_localita(motore.chunks)
    n = mostrati = giuste = 0
    ft = {"domande": 0, "mostrati": 0, "fuori": 0}
    for q in domande:
        attesi = [a for a in q["attesi"] if "localita" in a]
        if not attesi:
            continue
        risultati = cerca(motore, q, None)
        buoni = set().union(*({c.id for c in chunk_corrispondenti(indice, a)} for a in attesi))
        n += 1
        mostrati += len(risultati)
        giuste += any({r.chunk.id, *r.doppioni} & buoni for r in risultati)
        if q.get("quanti") == 3:
            sezioni = sezioni_attese(indice, q["attesi"])
            if sezioni is not None:
                ft["domande"] += 1
                ft["mostrati"] += len(risultati)
                ft["fuori"] += sum(r.chunk.sezione not in sezioni for r in risultati)
    return {"n": n, "medi": mostrati / n if n else 0.0, "giuste": giuste, "ft": ft}


def misura_configurazione(motore: Motore, gruppi: dict[str, list[dict]], cronometrate: list[dict]) -> dict:
    out = {"k5": {g: valuta(motore, d) for g, d in gruppi.items()}, "auto": {g: valuta_auto(motore, d) for g, d in gruppi.items()}}
    for q in cronometrate:  # riscaldamento (vettori gia' in cache, prima passata)
        cerca(motore, q, None)
    mediana, p95, _ = tempi(lambda q: cerca(motore, q, None), cronometrate)
    out["tempo"] = (mediana, p95)
    return out


def rispetta(m: dict, base: dict, coda: bool = False) -> tuple[bool, str]:
    """Criteri §13.7 rispetto al riferimento, per tipo di variante.
    Per ColBERT (e ogni riordino): R@1 dei refusi non sotto il riferimento, respinte mai in aumento (R@1 ufficiale non e' un
    vincolo ma l'ordine di `migliore`). Per una coda piu' severa (`coda=True`) in piu': colpite (k = 5) ufficiali al massimo -1,
    nessuna in meno su refusi e conversazioni. Le colpite delle varianti ColBERT si riportano solo come informazione."""
    note = []
    aumento = [g for g in m["k5"] if len(m["k5"][g]["respinte"]) > len(base["k5"][g]["respinte"])]
    if aumento:
        note.append("respinte in aumento: " + ", ".join(aumento))
    if m["k5"]["bozza 2 con refusi"]["r@1"] < base["k5"]["bozza 2 con refusi"]["r@1"] - 1e-9:
        note.append("R@1 refusi in calo")
    if coda:
        for g in UFFICIALI:
            if m["k5"][g]["colpite"] < base["k5"][g]["colpite"] - 1:
                note.append(f"colpite {g}")
        for g in ("bozza 2 con refusi", "conversazioni"):
            if m["k5"][g]["colpite"] < base["k5"][g]["colpite"]:
                note.append(f"colpite {g}")
    return not note, "; ".join(note) or "sì"


def fuori_totale(m: dict) -> tuple[int, int]:
    gruppi = [g for g in GRUPPI_FUORI_TEMA if g != "bozza 2 con refusi"]
    return sum(m["auto"][g]["ft"]["fuori"] for g in gruppi), sum(m["auto"][g]["ft"]["mostrati"] for g in gruppi)


def r1_ufficiale(m: dict) -> float:
    return sum(m["k5"][g]["r@1"] for g in UFFICIALI) / len(UFFICIALI)


def migliore(misure: dict[str, dict], nomi: list[str], base: dict, criteri: bool = True) -> str | None:
    """§13.7: fra le configurazioni che rispettano i criteri, R@1 ufficiale piu' alto (media di grezza e filtri); a parita' la
    piu' veloce (p95, al centesimo), poi la piu' semplice (ColBERT spento), poi R@1 dei refusi, poi meno fuori tema.
    `criteri=False`: fra tutte (per scegliere le righe di controllo)."""
    valide = [n for n in nomi if not criteri or rispetta(misure[n], base)[0]]
    if not valide:
        return None
    return max(valide, key=lambda n: (round(r1_ufficiale(misure[n]), 6), -round(misure[n]["tempo"][1], 2), n.startswith("memoria"),
                                      round(misure[n]["k5"]["bozza 2 con refusi"]["r@1"], 6), -fuori_totale(misure[n])[0]))


def sostituisci_sezione(testo: str, titolo: str, righe: list[str]) -> str:
    """Rimpiazza la sezione `## titolo` (fino al prossimo `## `) con `righe`, o la aggiunge in fondo."""
    nuovo = "\n".join(righe).strip("\n")
    inizio = testo.find(f"\n## {titolo}")
    if inizio < 0:
        return testo.rstrip("\n") + "\n\n" + nuovo + "\n"
    fine = testo.find("\n## ", inizio + 1)
    return testo[:inizio].rstrip("\n") + "\n\n" + nuovo + "\n" + (testo[fine:] if fine >= 0 else "")


TITOLO_FINALE = "Configurazioni finali e ColBERT (Task 8.7)"


def misura_finale(qdrant=None) -> list[str]:
    """Tabella §13.6 per gruppo e configurazione, k automatico (colpite e MRR lette con k = 5). Qualita' di ColBERT con
    `IndiceMemoria(colbert=...)`; la riga Qdrant (senza ColBERT) controlla che i numeri coincidano e da' i suoi tempi."""
    corpus, chunks = corpus_e_chunk(*BASE)
    base_emb = ConCache(CACHE_DOMANDE)
    emb = DomandeColbert(base_emb)
    vettori = codifica_con_cache(base_emb.emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)
    colbert = colbert_con_cache(base_emb.emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)
    memoria = IndiceMemoria(chunks, vettori, colbert)
    gruppi = prove() | schede()
    cronometrate = gruppi["ufficiale, domanda grezza"] + gruppi["bozza 2"] + gruppi["scheda 5"] + gruppi["scheda 6"]
    solo = os.environ.get("MISURE_SOLO")  # per provare lo script: "memoria (default)|a, N=10, coda_colbert 0.1"
    configurazioni = configurazioni_finali()
    if solo:
        configurazioni = {n: p for n, p in configurazioni.items() if n in solo.split("|")}
    misure: dict[str, dict] = {}
    for nome, p in configurazioni.items():
        t = time.perf_counter()
        misure[nome] = misura_configurazione(Motore(memoria, corpus, emb, p), gruppi, cronometrate)
        print(f"{nome}: {time.perf_counter() - t:.0f} s", file=sys.stderr)
        emb.salva()
    base = misure["memoria (default)"]
    # righe aggiunte sulle migliori (fra quelle che rispettano i criteri o, se nessuna, per R@1): elenchi riordinati anche loro;
    # per la b la coda di prima (0,2) e la coda 0,1 riportata sulla scala della somma (0,1 x (1 + w)): con ColBERT i punti
    # crescono fino a 1 + w volte e la stessa coda assoluta taglia di piu'
    scelte = {v: migliore(misure, [n for n in misure if n.startswith(v + ",")], base)
              or migliore(misure, [n for n in misure if n.startswith(v + ",")], base, criteri=False) for v in ("a", "b")}
    for variante, nome in scelte.items():
        if nome is None:
            continue
        p = configurazioni[nome]
        extra = {f"{nome}, con elenchi": Parametri(**{**p.__dict__, "colbert_elenchi": True})}
        if variante == "b":
            extra[f"{nome}, coda 0,2"] = Parametri(**{**p.__dict__, "coda": 0.2})
            if abs(0.1 * (1 + p.colbert_peso) - 0.2) > 1e-9:
                extra[f"{nome}, coda {0.1 * (1 + p.colbert_peso):g} (0,1 sulla scala della somma)"] = \
                    Parametri(**{**p.__dict__, "coda": 0.1 * (1 + p.colbert_peso)})
        for n2, p2 in extra.items():
            misure[n2] = misura_configurazione(Motore(memoria, corpus, emb, p2), gruppi, cronometrate)
            print(f"{n2}: fatto", file=sys.stderr)
    emb.salva()
    if qdrant is not None:
        misure["qdrant (default)"] = misura_configurazione(Motore(qdrant, corpus, emb, Parametri()), gruppi, cronometrate)
    # costo della codifica della domanda con bge-m3, da aggiungere ai tempi della ricerca
    fresche = [q["domanda"] + " ?" for q in cronometrate[:40]]
    for t in fresche[:3]:
        base_emb.emb.codifica_query(t), base_emb.emb.codifica_colbert_query(t)
    cod_denso = tempi(lambda t: base_emb.emb.codifica_query(t), fresche)
    cod_colbert = tempi(lambda t: base_emb.emb.codifica_colbert_query(t), fresche)

    vincente = migliore(misure, [n for n in misure if n != "qdrant (default)"], base)
    ordine = ["memoria (default)"] + (["qdrant (default)"] if "qdrant (default)" in misure else []) + \
        [n for n in misure if n not in ("memoria (default)", "qdrant (default)")]
    righe = ["", f"## {TITOLO_FINALE}", "",
             "Spec §13.6. Ogni configurazione con i `Parametri()` attuali (coda 0,1) salvo quanto indicato. **R@1** (giusta al primo "
             "posto: non dipende da k), **MRR** e **colpite** lette con k = 5 (confronto con le misure di prima); **risultati medi**, "
             "**con atteso** (domande con un passaggio atteso fra i mostrati; con k = 1 solo se è primo) e **fuori tema** (domande con "
             "`quanti: 3`, sezione non fra quelle degli attesi) con il k automatico. Negative e respinte non dipendono da k. "
             "ColBERT misurato con `IndiceMemoria(colbert=...)`: stesso MaxSim di `IndiceQdrant.colbert` (test di 8.5), quindi "
             "stessa qualità; i tempi di Qdrant incorporato con ColBERT sono quelli del Task 8.5. Tempi: ricerca con k automatico, "
             f"vettori delle domande già calcolati, {len(cronometrate)} domande (ufficiale grezza, bozza 2, schede 5 e 6).", "",
             f"Codifica della domanda con bge-m3, da aggiungere: denso + sparso mediana {cod_denso[0]:.3f} s, p95 {cod_denso[1]:.3f} s "
             f"(una o due per ricerca: domanda scritta e corretta); query ColBERT (passata in più del modello, solo con ColBERT acceso) "
             f"mediana {cod_colbert[0]:.3f} s, p95 {cod_colbert[1]:.3f} s.", "",
             "### Riassunto (criteri §13.7 rispetto a «memoria (default)»)", "",
             "| configurazione | R@1 uff. grezza | R@1 uff. filtri | R@1 refusi | R@1 bozza 2 | R@1 conv. | R@1 schede 5/6 | "
             "respinte (tutti i gruppi) | §13.7 (R@1 refusi non in calo, respinte non in aumento) | colpite k=5, informativa "
             "(uff. grezza/filtri · refusi · conv.) | fuori tema (senza refusi) | tempo ricerca mediana / p95 | "
             "Qdrant incorporato mediana / p95 |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    qd = misure.get("qdrant (default)")
    for nome in ordine:
        m, k5 = misure[nome], misure[nome]["k5"]
        ok, nota = rispetta(m, base)
        f, mo = fuori_totale(m)
        p = configurazioni_finali().get(nome) or next((configurazioni[x] for x in configurazioni if nome.startswith(x)), None)
        if nome == "qdrant (default)":
            tq = f"{m['tempo'][0]:.3f} / {m['tempo'][1]:.3f} s"
        elif p is not None and p.colbert_n:
            a, b = QDRANT_COLBERT_8_5[p.colbert_n]
            tq = f"~{a:.2f} / {b:.2f} s (8.5)"
        else:
            tq = f"{qd['tempo'][0]:.3f} / {qd['tempo'][1]:.3f} s" if qd else "–"
        segno = "**" if nome == vincente else ""
        righe.append(f"| {segno}{nome}{segno} | {k5['ufficiale, domanda grezza']['r@1']:.3f} | {k5['ufficiale, con i filtri']['r@1']:.3f} | "
                     f"{k5['bozza 2 con refusi']['r@1']:.3f} | {k5['bozza 2']['r@1']:.3f} | {k5['conversazioni']['r@1']:.3f} | "
                     f"{k5['scheda 5']['r@1']:.3f} / {k5['scheda 6']['r@1']:.3f} | "
                     f"{sum(len(x['respinte']) for x in k5.values())} | {'sì' if ok else 'no: ' + nota} | "
                     f"{k5['ufficiale, domanda grezza']['colpite']}/{k5['ufficiale, con i filtri']['colpite']} · "
                     f"{k5['bozza 2 con refusi']['colpite']} · {k5['conversazioni']['colpite']} | "
                     f"{f}/{mo} | {m['tempo'][0]:.3f} / {m['tempo'][1]:.3f} s | {tq} |")
    nome_vincente = "senza ColBERT (memoria = Qdrant)" if vincente == "memoria (default)" else vincente
    righe += ["", f"Vincente secondo §13.7 (R@1 ufficiale più alto fra quelle che rispettano i criteri; a parità più veloce e più "
                  f"semplice): **{nome_vincente}**. Migliore variante a: {scelte['a']} (criteri: {rispetta(misure[scelte['a']], base)[1]}); "
                  f"migliore variante b: {scelte['b']} (criteri: {rispetta(misure[scelte['b']], base)[1]})."]
    for g in gruppi:
        quante = len(gruppi[g])
        righe += ["", f"### {g} ({quante} domande)", "",
                  "| configurazione | R@1 | MRR (k=5) | colpite (k=5) | negative | respinte | risultati medi (k auto) | "
                  "con atteso (k auto) | fuori tema (k auto, quanti 3) |", "|---|---|---|---|---|---|---|---|---|"]
        for nome in ordine:
            k5, au = misure[nome]["k5"][g], misure[nome]["auto"][g]
            ft = f"{au['ft']['fuori']}/{au['ft']['mostrati']}" if au["ft"]["domande"] else "–"
            righe.append(f"| {nome} | {k5['r@1']:.3f} | {k5['mrr']:.3f} | {k5['colpite']}/{k5['n']} | {k5['negative']} | "
                         f"{len(k5['respinte'])} | {au['medi']:.2f} | {au['giuste']}/{au['n']} | {ft} |")
    # domande che cambiano al primo posto (e fra i 5) con le migliori a e b
    domande = {g: {q["id"]: q["domanda"] for q in d} for g, d in gruppi.items()}
    for nome in dict.fromkeys(x for x in (vincente, scelte["a"], scelte["b"]) if x and x != "memoria (default)"):
        cambi = []
        for g in gruppi:
            prima, dopo = set(base["k5"][g]["prime"]), set(misure[nome]["k5"][g]["prime"])
            cambi += [f"- {g} / {i} perde il primo posto: {domande[g][i]}" for i in sorted(prima - dopo)]
            cambi += [f"- {g} / {i} guadagna il primo posto: {domande[g][i]}" for i in sorted(dopo - prima)]
            assenti_prima = {e[0] for e in base["k5"][g]["errori"] if e[1] == "atteso assente"}
            assenti_dopo = {e[0] for e in misure[nome]["k5"][g]["errori"] if e[1] == "atteso assente"}
            cambi += [f"- {g} / {i} esce dai primi 5: {domande[g][i]}" for i in sorted(assenti_dopo - assenti_prima)]
            cambi += [f"- {g} / {i} entra nei primi 5: {domande[g][i]}" for i in sorted(assenti_prima - assenti_dopo)]
        righe += ["", f"### Domande che cambiano con «{nome}» rispetto al default", "", *(cambi or ["nessuna"])]
    return righe


def main() -> None:
    for opzione, titolo, funzione in (("--coda", "Coda più severa (Task 8.6)", misura_coda), ("--finale", TITOLO_FINALE, misura_finale)):
        if opzione in sys.argv:  # solo questa sezione, sostituita nel report esistente
            righe = funzione()
            testo = REPORT.read_text(encoding="utf-8") if REPORT.exists() else ""
            REPORT.write_text(sostituisci_sezione(testo, titolo, righe), encoding="utf-8")
            print("\n".join(righe))
            return
    if "--solo-quanti" in sys.argv:  # senza Qdrant né ricerche: solo l'analisi delle domande etichettate
        corpus, chunks, vettori, emb = prepara()
        righe = misura_quanti(Motore(IndiceMemoria(chunks, vettori), corpus, emb, Parametri()))
        print("\n".join(righe))
        return
    corpus, chunks, vettori, emb = prepara()
    memoria = IndiceMemoria(chunks, vettori)
    t = time.perf_counter()
    qdrant = apri_indice(chunks, vettori, None, "bge-m3", percorso=PERCORSO)
    apertura = time.perf_counter() - t
    print(f"Qdrant incorporato: {qdrant.conta()} punti, apertura (con eventuale costruzione) {apertura:.1f} s", file=sys.stderr)
    p = Parametri()
    mm, mq = Motore(memoria, corpus, emb, p), Motore(qdrant, corpus, emb, p)
    gruppi = prove() | schede()
    out = ["# Misure del Task 8: indice Qdrant, quanti risultati, coda, ColBERT", "",
           "Generato da `valutazione/misure_indice.py`. Sezioni: equivalenza e tempi dell'indice Qdrant (8.3), accuratezza di `quanti` "
           "(8.4), coda più severa (8.6), configurazioni finali e ColBERT (8.7).", "",
           "## Equivalenza di `IndiceQdrant` e `IndiceMemoria` (Task 8.3)", "",
           "`IndiceMemoria` contro `IndiceQdrant` (Qdrant incorporato, ricerca esatta), "
           f"`Parametri()` attuali (coda 0,1 dal Task 8.6), k = {K}, ColBERT spento. Uguale = stessi passaggi, stessi doppioni, stesso "
           f"ordine e punteggi entro {TOLLERANZA:g}.", "", f"Apertura dell'indice (con eventuale costruzione della collezione): {apertura:.1f} s.", "",
           "| gruppo | domande | uguali | differenze | scarto massimo dei punteggi | R@1 memoria | R@1 qdrant | colpite memoria | colpite qdrant |",
           "|---|---|---|---|---|---|---|---|---|"]
    dettagli, totale_diff = [], 0
    for g, domande in gruppi.items():
        diff, scarti = [], []
        for q in domande:
            d, s = confronta(cerca(mm, q), cerca(mq, q))
            scarti.append(s)
            if d:
                diff.append((q, d))
        totale_diff += len(diff)
        a, b = valuta(mm, domande), valuta(mq, domande)
        out.append(f"| {g} | {len(domande)} | {len(domande) - len(diff)} | {len(diff)} | {max(scarti):.1e} | {a['r@1']:.3f} | "
                   f"{b['r@1']:.3f} | {a['colpite']}/{a['n']} | {b['colpite']}/{b['n']} |")
        dettagli += [f"- {g} / {q['id']}: {q['domanda']} → {d}" for q, d in diff]
        print(out[-1], file=sys.stderr)
    out += ["", f"**Differenze in totale: {totale_diff}.**"]
    if dettagli:
        out += ["", "## Differenze", "", *dettagli]

    # ---------------------------------------------------------------- tempi
    senza = gruppi["ufficiale, domanda grezza"] + gruppi["bozza 2"] + gruppi["scheda 5"] + gruppi["scheda 6"]
    con = gruppi["ufficiale, con i filtri"]
    con = [q for q in con if q["filtri"]]
    for q in senza + con:  # vettori delle domande gia' in memoria: si misura solo la ricerca
        for m in (mm, mq):
            cerca(m, q)
    righe = ["", "## Tempi per ricerca (vettori delle domande già calcolati)", "",
             "| caso | domande | memoria mediana | memoria p95 | qdrant mediana | qdrant p95 |", "|---|---|---|---|---|---|"]
    for nome, voci in (("senza filtri (domanda com'è scritta)", senza), ("con i filtri dell'agente", con)):
        a, b = tempi(lambda q: cerca(mm, q), voci), tempi(lambda q: cerca(mq, q), voci)
        righe.append(f"| {nome} | {len(voci)} | {a[0]:.3f} s | {a[1]:.3f} s | {b[0]:.3f} s | {b[1]:.3f} s |")
    vettori_domande = [emb.codifica_query(q["domanda"]) for q in senza]
    a = tempi(lambda v: memoria.somiglianze(v), vettori_domande)
    b = tempi(lambda v: qdrant.somiglianze(v), vettori_domande)
    righe.append(f"| solo `somiglianze`, nessuna maschera ({len(chunks)} chunk) | {len(vettori_domande)} | {a[0]:.3f} s | {a[1]:.3f} s | "
                 f"{b[0]:.3f} s | {b[1]:.3f} s |")
    codifica = ConCache()
    codifica._emb = emb.emb
    c = tempi(lambda q: codifica.codifica_query(q["domanda"] + " "), senza[:40])  # testo nuovo: codifica vera con bge-m3
    righe += ["", f"Codifica della domanda con bge-m3 (da aggiungere, una o due per ricerca): mediana {c[0]:.3f} s, p95 {c[1]:.3f} s."]
    out += righe
    out += misura_quanti(mm)
    out += misura_coda()
    out += misura_finale(qdrant)
    REPORT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    qdrant.chiudi()


if __name__ == "__main__":
    main()

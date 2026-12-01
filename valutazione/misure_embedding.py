"""Misure del Task 7 (spec §12.3): token veri di bge-m3, latenza di query e reranking, ingestion, anteprima di qualita'.

Uso (dalla cartella del progetto, con il venv; i modelli stanno in RAG_CARTELLA_MODELLI):
    RAG_CARTELLA_MODELLI='C:\\Users\\EliaMezzasalma\\modelli_hf' PYTHONIOENCODING=utf-8 \\
        .venv/Scripts/python valutazione/misure_embedding.py [--riusa-cache]

Scrive `valutazione/risultati/misure_embedding.md` (+ `.json`). Senza `--riusa-cache` ricodifica tutti i chunk (e' la
misura dell'ingestion, decine di minuti su CPU) e riscrive la cache in `data/rag/`; con il flag usa i vettori in cache
e salta le misure di ingestion. Chunk: configurazione base 250/0.15 dopo il dedup, contatore "1 parola = 1 token".

L'anteprima di qualita' e' in memoria: nessun Qdrant, nessun filtro, query = domanda grezza. Non e' il risultato
della griglia di valutazione.
"""
import json
import statistics
import sys
import threading
import time
from pathlib import Path

import numpy as np
import psutil
import torch
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from misure_pipeline import BASE, DOMANDE, DUMP, RISULTATI, chunk_corrispondenti, indice_per_localita, parole  # noqa: E402

from rag_fvg.chunking import Chunk, ParametriChunk, chunk_corpus  # noqa: E402
from rag_fvg.config import Impostazioni  # noqa: E402
from rag_fvg.corpus import costruisci_corpus  # noqa: E402
from rag_fvg.dedup import deduplica  # noqa: E402
from rag_fvg.dump import leggi_pagine  # noqa: E402
from rag_fvg.embedding import BgeReranker, codifica_con_cache, crea_embedder  # noqa: E402
from rag_fvg.geo import carica_comuni  # noqa: E402

RADICE = Path(__file__).resolve().parents[1]
CARTELLA_CACHE = RADICE / "data" / "rag"
ESITI_ESCLUSI = {"localita_non_coperta", "nessun_risultato", "chiarimento", "fuori_ambito"}
N_CANDIDATI = 20
TETTO_S = 2.0
RISCALDAMENTO = ["dove dormire a Trieste", "castelli del Friuli", "cosa mangiare a Udine"]


def stat(v: list[float], dec: int = 3) -> dict:
    a = np.array(v, dtype=float)
    return {"n": len(v), "min": round(float(a.min()), dec), "mediana": round(float(np.median(a)), dec),
            "p90": round(float(np.percentile(a, 90)), dec), "p95": round(float(np.percentile(a, 95)), dec),
            "max": round(float(a.max()), dec)}


class PiccoRam:
    """Campiona l'RSS del processo ogni 0,5 s in un thread e tiene il massimo."""

    def __init__(self):
        self._p = psutil.Process()
        self.picco = self._p.memory_info().rss
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._giro, daemon=True)

    def _giro(self):
        while not self._stop.wait(0.5):
            self.picco = max(self.picco, self._p.memory_info().rss)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *a):
        self._stop.set()
        self._t.join()
        self.picco = max(self.picco, self._p.memory_info().rss)


def corpo(c: Chunk) -> str:
    return c.testo.split("\n", 1)[-1]


# ---------------------------------------------------------------- token veri

def misura_token(emb, chunks: list[Chunk]) -> dict:
    tok = [emb.conta_token(c.testo) for c in chunks]
    out = {"limite_modello": emb.max_token, "troncati_8192": sum(t > emb.max_token for t in tok),
           "sopra_512": sum(t > 512 for t in tok), "sopra_1024": sum(t > 1024 for t in tok)}
    for nome, tipo in (("schede", "scheda"), ("testo", "testo"), ("tutti", None)):
        sel = [(c, t) for c, t in zip(chunks, tok) if tipo is None or c.tipo == tipo]
        tt = [t for _, t in sel]
        pp = [max(parole(c.testo), 1) for c, _ in sel]
        out[nome] = {**stat(tt, 0), "parole_mediana": statistics.median(pp),
                     "rapporto_aggregato": round(sum(tt) / sum(pp), 3),
                     "rapporto_mediano": round(statistics.median(t / p for t, p in zip(tt, pp)), 3)}
    return out


# ---------------------------------------------------------------- diagnostica del reranking

def lunghezze_coppie(rer, query: str, testi: list[str]) -> list[int]:
    """Token di ogni coppia (query + passaggio) come li vede il reranker (passaggio troncato a max_length)."""
    tok = rer._tok
    return [len(tok(query, t, truncation="only_second", max_length=rer.max_length)["input_ids"]) for t in testi]


def token_padded(lunghezze: list[int], batch: int) -> int:
    """Token calcolati davvero: Le coppie si ordinano per lunghezza e ogni batch si riempie fino alla piu' lunga."""
    s = sorted(lunghezze, reverse=True)
    return sum(s[i] * len(s[i:i + batch]) for i in range(0, len(s), batch))


def diagnosi_rerank(righe: list[dict]) -> dict:
    lat = np.array([x["secondi"] for x in righe])
    corr = lambda k: round(float(np.corrcoef(lat, [x[k] for x in righe])[0, 1]), 3)
    ordine = sorted(righe, key=lambda x: x["token_totali"])
    terzi = [ordine[i * len(ordine) // 3:(i + 1) * len(ordine) // 3] for i in range(3)]
    return {"correlazione": {"token_totali": corr("token_totali"), "token_max": corr("token_max"),
                             "token_padded": corr("token_padded")},
            "fasce": [{"token_totali": f"{f[0]['token_totali']}-{f[-1]['token_totali']}", "n": len(f),
                       "latenza_mediana": round(float(np.median([x["secondi"] for x in f])), 2)} for f in terzi],
            "token_al_secondo_mediano": round(float(np.median([x["token_padded"] / x["secondi"] for x in righe])), 1),
            "piu_lente": sorted(righe, key=lambda x: -x["secondi"])[:5]}


# ---------------------------------------------------------------- qualita'

def domande_incluse(domande: list[dict]) -> list[dict]:
    return [q for q in domande
            if q.get("livello") in ("retrieval", "entrambi") and q["esito"] not in ESITI_ESCLUSI
            and any("localita" in a for a in q.get("attesi") or [])]


def valuta(ordine: list[list[int]], domande: list[dict], chunks: list[Chunk], indice: dict) -> dict:
    """`ordine[i]` = indici dei chunk in ordine di rango per la domanda i (almeno i primi 20)."""
    pos = {c.id: n for n, c in enumerate(chunks)}
    r5, r10, rr, zero = [], [], [], []
    attesi_senza_chunk = 0
    for q, rango in zip(domande, ordine):
        attesi = [a for a in q["attesi"] if "localita" in a]
        insiemi = [{pos[c.id] for c in chunk_corrispondenti(indice, a)} for a in attesi]
        attesi_senza_chunk += sum(not s for s in insiemi)
        top = rango[:N_CANDIDATI]
        copre = lambda k: sum(bool(s & set(top[:k])) for s in insiemi) / len(insiemi)
        r5.append(copre(5))
        r10.append(copre(10))
        unione = set().union(*insiemi)
        primo = next((i + 1 for i, c in enumerate(top) if c in unione), None)
        rr.append(1 / primo if primo else 0.0)
        if r10[-1] == 0:
            zero.append({"id": q["id"], "domanda": q["domanda"]})
    return {"recall@5": round(float(np.mean(r5)), 3), "recall@10": round(float(np.mean(r10)), 3),
            "mrr": round(float(np.mean(rr)), 3), "recall10_zero": zero, "attesi_senza_chunk": attesi_senza_chunk,
            "per_domanda": [{"id": q["id"], "r5": round(a, 3), "r10": round(b, 3), "rr": round(c, 3)}
                            for q, a, b, c in zip(domande, r5, r10, rr)]}


# ---------------------------------------------------------------- report

def report(m: dict) -> str:
    t, i, qu, rk, bil, qa = m["token"], m["ingestion"], m["latenza_query"], m["latenza_rerank"], m["bilancio"], m["qualita"]
    dg = m["diagnosi_rerank"]
    r = ["# Misure del Task 7: embedding e reranker", "",
         f"Generato da `valutazione/misure_embedding.py` il {time.strftime('%Y-%m-%d %H:%M')}. Modelli: bge-m3 e "
         f"bge-reranker-v2-m3, fp32 su CPU. Chunk: configurazione base {BASE[0]}/{BASE[1]} dopo il dedup "
         f"({m['n_chunk']} chunk; \"250\" = 250 parole).", "",
         f"Macchina: {m['ambiente']['cpu']} CPU logiche, `torch.get_num_threads()` = {m['ambiente']['torch_threads']}, "
         f"torch {m['ambiente']['torch']}.", "",
         "## 1. Token veri di bge-m3 (testo con intestazione, token speciali inclusi)", "",
         "| gruppo | n | min | mediana | p90 | p95 | max | parole (mediana) | token/parola (aggregato) | token/parola (mediano) |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for g in ("schede", "testo", "tutti"):
        x = t[g]
        r.append(f"| {g} | {x['n']} | {x['min']:.0f} | {x['mediana']:.0f} | {x['p90']:.0f} | {x['p95']:.0f} | {x['max']:.0f} | "
                 f"{x['parole_mediana']:.0f} | {x['rapporto_aggregato']} | {x['rapporto_mediano']} |")
    r += ["", f"- chunk oltre il limite del modello ({t['limite_modello']} token), cioe' troncati: **{t['troncati_8192']}**",
          f"- chunk oltre 512 token: {t['sopra_512']}; oltre 1024 (lunghezza massima usata per il reranker, troncati li'): "
          f"{t['sopra_1024']}", ""]
    r += ["## 2. Latenza della query (denso + sparso)", "",
          f"{qu['n']} domande del set, dopo {len(RISCALDAMENTO)} query di riscaldamento, una query alla volta, "
          f"{m['ambiente']['torch_threads']} thread torch.", "",
          f"- mediana **{qu['mediana']} s**, p95 **{qu['p95']} s** (min {qu['min']}, max {qu['max']})", ""]
    r += [f"## 3. Latenza del reranking di {N_CANDIDATI} candidati", "",
          f"Candidati = primi {N_CANDIDATI} per coseno denso; testo del chunk con intestazione; lunghezza massima "
          f"{m['reranker']['max_length']}, batch {m['reranker']['batch']}.", "",
          "**Calcolo a mano, coppie ordinate per lunghezza, batch piccoli (default di `BgeReranker` dal Task 7 bis).** "
          "Riferimento, prima della correzione (`FlagReranker.compute_score`, batch 16, stesse domande): mediana 35,5 s, "
          "p95 74,5 s, min 1,9, max 100,2 s.", "",
          f"- mediana **{rk['mediana']} s**, p95 **{rk['p95']} s** (min {rk['min']}, max {rk['max']})",
          f"- riscaldamento: {m['riscaldamento_rerank']} domande vere del set (scartate dalla misura)",
          f"- carico CPU di sistema prima dell'avvio (3 s): {m['ambiente']['cpu_prima_pct']}%. Il portatile era in uso "
          "dall'utente: i tempi sono indicativi (un solo giro, nessuna ripetizione).", "",
          "Latenza in funzione dei token delle 20 coppie (query + passaggio, passaggio troncato a "
          f"{m['reranker']['max_length']}):", "",
          f"- correlazione di Pearson con la latenza: token totali **{dg['correlazione']['token_totali']}**, "
          f"token del piu' lungo {dg['correlazione']['token_max']}, token calcolati con il riempimento dei batch "
          f"{dg['correlazione']['token_padded']}",
          f"- velocita' mediana: {dg['token_al_secondo_mediano']} token/s (riempimento compreso)", "",
          "| fascia (terzile) per token totali | n | latenza mediana (s) |", "|---|---|---|"]
    r += [f"| {f['token_totali']} | {f['n']} | {f['latenza_mediana']} |" for f in dg["fasce"]]
    r += ["", "Le 5 domande piu' lente:", "", "| domanda | s | token totali | token max | token con riempimento |",
          "|---|---|---|---|---|"]
    r += [f"| {x['id']} | {x['secondi']} | {x['token_totali']} | {x['token_max']} | {x['token_padded']} |"
          for x in dg["piu_lente"]]
    r += ["", "Dettaglio e prove di rimedio (thread, batch, candidati, max_length) in "
          "`valutazione/risultati/misure_reranker.md` (`valutazione/diagnosi_reranker.py`).", ""]
    r += ["## 4. Ingestion (codifica di tutti i chunk)", ""]
    if i:
        if m["riusa_cache"]:
            r.append("- numeri del giro precedente (cache riusata in questo giro, `--riusa-cache`):")
        r += [f"- tempo totale: **{i['secondi']} s** ({i['secondi'] / 60:.1f} min) per {m['n_chunk']} chunk = "
              f"**{i['chunk_al_secondo']} chunk/s** (scrittura della cache inclusa)",
              f"- picco di RAM del processo (RSS, campionato ogni 0,5 s, include i due modelli caricati): "
              f"**{i['picco_ram_gb']} GB**",
              f"- batch di codifica: {i['batch']}; thread torch: {m['ambiente']['torch_threads']}; ordinamento per lunghezza "
              f"interno a FlagEmbedding"]
    else:
        r.append("- non misurata (nessun giro precedente): vettori letti dalla cache (`--riusa-cache`).")
    r += ["", "## 5. Bilancio rispetto al tetto di 2 s al p95", "",
          f"| voce | p95 (s) |", "|---|---|",
          f"| query (denso + sparso) | {qu['p95']} |", f"| reranking di {N_CANDIDATI} | {rk['p95']} |",
          f"| somma dei due p95 | {bil['somma_p95']} |",
          f"| p95 del totale per domanda (query + reranking, stessa domanda) | {bil['p95_totale_per_domanda']} |",
          f"| Qdrant (ricerca ibrida) | non misurato qui (Task 8) |", "",
          f"- tetto {TETTO_S} s: **{'SUPERATO' if bil['somma_p95'] > TETTO_S else 'rispettato'}** dalla sola somma query + "
          f"reranking ({bil['somma_p95']} s), senza Qdrant e senza il tempo del processo MCP.",
          f"- margine rimasto per tutto il resto: {round(TETTO_S - bil['somma_p95'], 3)} s.", ""]
    if bil["somma_p95"] > TETTO_S:
        r += ["Rimedi da decidere con l'utente (non applicati): meno candidati al reranker, lunghezza massima del reranker "
              "piu' bassa, quantizzazione/ONNX, modello piu' piccolo.", ""]
    r += ["## 6. Anteprima di qualita' (NON e' il risultato della griglia)", "",
          "In memoria, senza Qdrant, senza filtri, query = domanda grezza (nessun filtro dei `filtri` del set), su tutti "
          f"i {m['n_chunk']} chunk. Il passaggio atteso e' coperto da un chunk se corrisponde per localita'/sezione/"
          "sottosezione e scheda o frase (stessa logica di `misure_pipeline.py`).", "",
          "Definizioni: **recall@k** = media per domanda della quota di attesi coperti da almeno un chunk nei primi k; "
          "**MRR** = media di 1/rango del primo chunk che corrisponde a un qualsiasi atteso (0 se nessuno nei primi "
          f"{N_CANDIDATI}).", "",
          f"Domande incluse: **{qa['n_domande']}** (livello retrieval o entrambi, con almeno un atteso con `localita`; "
          f"escluse quelle con esito {sorted(ESITI_ESCLUSI)} e le `e2e`). Attesi senza alcun chunk corrispondente "
          f"(persi gia' al chunking): {qa['solo_denso']['attesi_senza_chunk']}.", "",
          "| strategia | recall@5 | recall@10 | MRR |", "|---|---|---|---|"]
    for nome, k in (("solo denso (coseno su tutti i chunk)", "solo_denso"),
                    (f"denso top-{N_CANDIDATI} + reranking", "denso_rerank")):
        x = qa[k]
        r.append(f"| {nome} | {x['recall@5']} | {x['recall@10']} | {x['mrr']} |")
    r.append("")
    for nome, k in (("solo denso", "solo_denso"), ("denso + reranking", "denso_rerank")):
        z = qa[k]["recall10_zero"]
        r.append(f"Domande con recall@10 = 0 ({nome}): **{len(z)}**")
        for x in z:
            r.append(f"- {x['id']}: {x['domanda']}")
        r.append("")
    r.append(f"Tempo totale dello script: {m['secondi_totali']} s.")
    return "\n".join(r) + "\n"


# ---------------------------------------------------------------- main

def prepara() -> tuple[list[Chunk], list[dict]]:
    """Chunk base (250/0.15, dopo il dedup) e domande del set."""
    corpus = costruisci_corpus(list(leggi_pagine(DUMP)))
    chunks = deduplica(chunk_corpus(corpus, parole, ParametriChunk(*BASE), carica_comuni()), corpus)
    return chunks, yaml.safe_load(DOMANDE.read_text(encoding="utf-8"))


def main() -> None:
    t0 = time.perf_counter()
    cpu_prima = psutil.cpu_percent(interval=3)
    riusa = "--riusa-cache" in sys.argv
    cfg = Impostazioni()
    print(f"cartella modelli: {cfg.cartella_modelli}", file=sys.stderr)
    chunks, domande = prepara()
    print(f"{len(chunks)} chunk, {len(domande)} domande", file=sys.stderr)

    emb = crea_embedder("bge-m3", cfg.cartella_modelli)
    rer = BgeReranker(cfg.cartella_modelli)
    m = {"n_chunk": len(chunks), "riusa_cache": riusa,
         "ambiente": {"cpu": psutil.cpu_count(), "torch_threads": torch.get_num_threads(), "torch": torch.__version__, "cpu_prima_pct": cpu_prima},
         "reranker": {"max_length": rer.max_length, "batch": rer.batch}}
    m["token"] = misura_token(emb, chunks)
    print("token misurati", file=sys.stderr)

    elementi = [(c.id, c.testo) for c in chunks]
    cache = CARTELLA_CACHE / f"vettori_{emb.nome}.npz"
    if riusa and cache.exists():
        vecchio = RISULTATI / "misure_embedding.json"  # ingestion non rifatta: si tengono i numeri del giro precedente
        m["ingestion"] = json.loads(vecchio.read_text(encoding="utf-8")).get("ingestion") if vecchio.exists() else None
        vettori = codifica_con_cache(emb, elementi, CARTELLA_CACHE)
    else:
        cache.unlink(missing_ok=True)
        with PiccoRam() as ram:
            ti = time.perf_counter()
            vettori = codifica_con_cache(emb, elementi, CARTELLA_CACHE)
            dt = time.perf_counter() - ti
        m["ingestion"] = {"secondi": round(dt, 1), "chunk_al_secondo": round(len(chunks) / dt, 2),
                          "picco_ram_gb": round(ram.picco / 1e9, 2), "batch": emb.batch}
    print(f"ingestion: {m['ingestion']}", file=sys.stderr)
    D = np.array([v.dense for v in vettori])

    for q in RISCALDAMENTO:
        emb.codifica_query(q)
    n_risc = 3  # riscaldamento del reranker su domande vere (le stesse prime 3 del set, risultati scartati)
    for q in domande[:n_risc]:
        c0 = np.argsort(-(D @ np.array(emb.codifica_query(q["domanda"]).dense)))[:N_CANDIDATI]
        rer.punteggi(q["domanda"], [chunks[j].testo for j in c0])
    m["riscaldamento_rerank"] = n_risc
    t_query, t_rank, top20, rerank_ord, righe = [], [], [], [], []
    for q in domande:
        a = time.perf_counter()
        v = emb.codifica_query(q["domanda"])
        t_query.append(time.perf_counter() - a)
        cand = list(np.argsort(-(D @ np.array(v.dense)))[:N_CANDIDATI])
        top20.append([int(x) for x in cand])
        a = time.perf_counter()
        pt = rer.punteggi(q["domanda"], [chunks[j].testo for j in cand])
        t_rank.append(time.perf_counter() - a)
        lung = lunghezze_coppie(rer, q["domanda"], [chunks[j].testo for j in cand])
        righe.append({"id": q["id"], "secondi": round(t_rank[-1], 2), "token_totali": sum(lung), "token_max": max(lung),
                      "token_padded": token_padded(lung, rer.batch)})
        rerank_ord.append([int(cand[j]) for j in np.argsort(-np.array(pt), kind="stable")])
    m["latenza_query"] = stat(t_query)
    m["latenza_rerank"] = stat(t_rank)
    m["diagnosi_rerank"] = {**diagnosi_rerank(righe), "per_domanda": righe}
    m["bilancio"] = {"somma_p95": round(m["latenza_query"]["p95"] + m["latenza_rerank"]["p95"], 3),
                     "p95_totale_per_domanda": round(float(np.percentile(np.array(t_query) + np.array(t_rank), 95)), 3)}

    indice = indice_per_localita(chunks)
    idx = [n for n, q in enumerate(domande) if q in domande_incluse(domande)]
    inc = [domande[n] for n in idx]
    m["qualita"] = {"n_domande": len(inc),
                    "solo_denso": valuta([top20[n] for n in idx], inc, chunks, indice),
                    "denso_rerank": valuta([rerank_ord[n] for n in idx], inc, chunks, indice)}
    m["secondi_totali"] = round(time.perf_counter() - t0, 1)
    RISULTATI.mkdir(parents=True, exist_ok=True)
    (RISULTATI / "misure_embedding.json").write_text(json.dumps(m, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    (RISULTATI / "misure_embedding.md").write_text(report(m), encoding="utf-8")
    print(f"scritto {RISULTATI / 'misure_embedding.md'} in {m['secondi_totali']} s", file=sys.stderr)


if __name__ == "__main__":
    main()

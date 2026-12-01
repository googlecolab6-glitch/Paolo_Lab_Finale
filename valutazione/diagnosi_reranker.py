"""Diagnosi della latenza del reranker (Task 7, giro di correzione 1). Solo misure: i default del codice non cambiano.

Uso (dalla cartella del progetto; richiede la cache dei vettori di `misure_embedding.py`):
    RAG_CARTELLA_MODELLI='C:\\Users\\EliaMezzasalma\\modelli_hf' PYTHONIOENCODING=utf-8 \\
        .venv/Scripts/python valutazione/diagnosi_reranker.py

Scrive `valutazione/risultati/misure_reranker.md` (+ `.json`). Esperimenti:
  A. varianti di calcolo a parita' di coppie (20 candidati, max_length 1024): `FlagReranker.compute_score` (batch 16),
     lo stesso calcolo fatto "a mano" con batch 16 ordinato per lunghezza, batch 8, batch 4 e batch 16 NON ordinato;
  B. thread torch 4 / 8 / 10 (5 domande, 20 candidati, max_length 512, calcolo a mano batch 8);
  C. griglia candidati {5, 10, 20} x max_length {256, 512, 1024}: latenza con `FlagReranker` (come nel codice) e con il
     calcolo a mano batch 8, su un sottoinsieme fisso di domande;
  D. qualita' (recall@5/10, MRR, denso + reranking) per candidati {5, 10, 20} a max_length 256 e calcolo a mano batch 8,
     su tutte le domande incluse nell'anteprima.
Il calcolo "a mano" usa gli stessi pesi e lo stesso tokenizer; la sua uguaglianza coi punteggi di FlagReranker si verifica
e si riporta (differenza massima).
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import psutil
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from misure_embedding import (CARTELLA_CACHE, N_CANDIDATI, RISULTATI, RADICE, domande_incluse, prepara,  # noqa: E402
                              valuta, stat)
from misure_pipeline import indice_per_localita  # noqa: E402

from rag_fvg.config import Impostazioni  # noqa: E402
from rag_fvg.embedding import BgeReranker, codifica_con_cache, crea_embedder  # noqa: E402

PASSO_SOTTOINSIEME = 7  # domande[::7] = 8 domande fisse per le prove lunghe (A e C)
PASSO_THREAD = 10       # domande[::10] = 6 domande per la prova dei thread (B)


class Calcolo:
    """Punteggio del reranker fatto a mano: tokenizza la coppia (solo il passaggio e' troncato), ordina per lunghezza
    (opzionale), calcola per batch di `batch` coppie e applica la sigmoide."""

    def __init__(self, rer: BgeReranker):
        self.tok = rer._tok
        self.modello = rer._modello

    def punteggi(self, query: str, testi: list[str], max_length: int, batch: int, ordina: bool = True) -> list[float]:
        enc = [self.tok(query, t, truncation="only_second", max_length=max_length) for t in testi]
        idx = list(np.argsort([-len(e["input_ids"]) for e in enc])) if ordina else list(range(len(enc)))
        out = np.zeros(len(enc))
        with torch.no_grad():
            for i in range(0, len(idx), batch):
                sel = idx[i:i + batch]
                x = self.tok.pad([enc[j] for j in sel], return_tensors="pt")
                logit = self.modello(**x, return_dict=True).logits.view(-1).float().numpy()
                out[sel] = 1 / (1 + np.exp(-logit))
        return out.tolist()


def tempo(f) -> tuple[float, object]:
    a = time.perf_counter()
    r = f()
    return time.perf_counter() - a, r


def main() -> None:
    t0 = time.perf_counter()
    cfg = Impostazioni()
    chunks, domande = prepara()
    emb = crea_embedder("bge-m3", cfg.cartella_modelli)
    bge = BgeReranker(cfg.cartella_modelli)
    calc = Calcolo(bge)
    # riferimento: FlagReranker originale (non piu' nel prodotto dal Task 7, aggiunta "reranker veloce")
    from FlagEmbedding import FlagReranker

    class _Ref:
        max_length, batch = 1024, 16

        def __init__(self):
            self.m = FlagReranker(str(Path(cfg.cartella_modelli) / "bge-reranker-v2-m3"), use_fp16=False)

        def punteggi(self, q, t):
            return self.m.compute_score([[q, x] for x in t], batch_size=self.batch, max_length=self.max_length, normalize=True)

    rer = _Ref()
    vettori = codifica_con_cache(emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)
    D = np.array([v.dense for v in vettori])
    top = [[int(x) for x in np.argsort(-(D @ np.array(emb.codifica_query(q["domanda"]).dense)))[:N_CANDIDATI]]
           for q in domande]
    testi = lambda n, k: [chunks[j].testo for j in top[n][:k]]
    m = {"ambiente": {"cpu": psutil.cpu_count(), "torch_threads_iniziali": torch.get_num_threads(),
                      "cpu_sistema_prima_pct": psutil.cpu_percent(interval=3)}}
    sotto = list(range(0, len(domande), PASSO_SOTTOINSIEME))
    m["sottoinsieme"] = [domande[n]["id"] for n in sotto]

    # riscaldamento su domande vere (non nel sottoinsieme di misura)
    for n in (1, 2):
        rer.punteggi(domande[n]["domanda"], testi(n, 20))
        calc.punteggi(domande[n]["domanda"], testi(n, 20), 1024, 8)
    print("riscaldato", file=sys.stderr)

    # equivalenza dei punteggi
    n = sotto[0]
    a, b = rer.punteggi(domande[n]["domanda"], testi(n, 20)), calc.punteggi(domande[n]["domanda"], testi(n, 20), 1024, 16)
    m["equivalenza_max_diff"] = round(float(np.max(np.abs(np.array(a) - np.array(b)))), 6)

    # A. varianti di calcolo
    varianti = {"FlagReranker.compute_score (batch 16)": lambda q, t: rer.punteggi(q, t),
                "a mano, ordinato, batch 16": lambda q, t: calc.punteggi(q, t, 1024, 16),
                "a mano, ordinato, batch 8": lambda q, t: calc.punteggi(q, t, 1024, 8),
                "a mano, ordinato, batch 4": lambda q, t: calc.punteggi(q, t, 1024, 4),
                "a mano, NON ordinato, batch 16": lambda q, t: calc.punteggi(q, t, 1024, 16, ordina=False)}
    m["A_varianti"] = {}
    for nome, f in varianti.items():
        ts = [tempo(lambda: f(domande[n]["domanda"], testi(n, 20)))[0] for n in sotto]
        m["A_varianti"][nome] = stat(ts, 2)
        print("A", nome, m["A_varianti"][nome], file=sys.stderr)

    # B. thread
    m["B_thread"] = {}
    piccolo = list(range(0, len(domande), PASSO_THREAD))
    iniziali = torch.get_num_threads()
    for nt in (4, 8, iniziali):
        torch.set_num_threads(nt)
        ts = [tempo(lambda: calc.punteggi(domande[n]["domanda"], testi(n, 20), 512, 8))[0] for n in piccolo]
        m["B_thread"][nt] = stat(ts, 2)
        print("B", nt, m["B_thread"][nt], file=sys.stderr)
    torch.set_num_threads(iniziali)

    # C. griglia candidati x max_length
    m["C_griglia"] = []
    for k in (5, 10, 20):
        for ml in (256, 512, 1024):
            rer.max_length = ml
            t_flag = [tempo(lambda: rer.punteggi(domande[n]["domanda"], testi(n, k)))[0] for n in sotto]
            t_mano = [tempo(lambda: calc.punteggi(domande[n]["domanda"], testi(n, k), ml, 8))[0] for n in sotto]
            riga = {"candidati": k, "max_length": ml, "flag": stat(t_flag, 2), "a_mano_batch8": stat(t_mano, 2)}
            m["C_griglia"].append(riga)
            print("C", k, ml, riga["flag"]["mediana"], riga["a_mano_batch8"]["mediana"], file=sys.stderr)
    rer.max_length = 1024

    # D. qualita'
    inc = domande_incluse(domande)
    idx = [domande.index(q) for q in inc]
    indice = indice_per_localita(chunks)
    m["D_qualita"] = {"n_domande": len(inc), "solo_denso": {k: v for k, v in valuta([top[n] for n in idx], inc, chunks, indice).items()
                                                            if k in ("recall@5", "recall@10", "mrr")}}
    for k in (5, 10, 20):
        ordine = []
        for n in idx:
            p = calc.punteggi(domande[n]["domanda"], testi(n, k), 256, 8)
            ordine.append([top[n][j] for j in np.argsort(-np.array(p), kind="stable")])
        v = valuta(ordine, inc, chunks, indice)
        m["D_qualita"][f"rerank_{k}_ml256"] = {x: v[x] for x in ("recall@5", "recall@10", "mrr")}
        print("D", k, m["D_qualita"][f"rerank_{k}_ml256"], file=sys.stderr)
    m["secondi_totali"] = round(time.perf_counter() - t0, 1)
    RISULTATI.mkdir(parents=True, exist_ok=True)
    (RISULTATI / "misure_reranker.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    (RISULTATI / "misure_reranker.md").write_text(report(m), encoding="utf-8")
    print("scritto misure_reranker.md", file=sys.stderr)


def report(m: dict) -> str:
    e = m["ambiente"]
    r = ["# Diagnosi della latenza del reranker (Task 7, giro di correzione 1)", "",
         f"Generato da `valutazione/diagnosi_reranker.py` il {time.strftime('%Y-%m-%d %H:%M')}. bge-reranker-v2-m3, fp32 su CPU, "
         f"{e['cpu']} CPU logiche, thread torch {e['torch_threads_iniziali']}. **Il portatile era in uso** (carico CPU di sistema "
         f"prima dell'avvio: {e['cpu_sistema_prima_pct']}%), un solo giro: tempi indicativi. Candidati = primi N per coseno denso. "
         f"Sottoinsieme fisso per le prove A e C: {len(m['sottoinsieme'])} domande ({', '.join(m['sottoinsieme'])}).", "",
         f"Equivalenza: differenza massima tra i punteggi di `FlagReranker` e del calcolo a mano = {m['equivalenza_max_diff']}.", "",
         "## A. Varianti di calcolo (20 candidati, max_length 1024), latenza in s", "",
         "| variante | mediana | p95 | max |", "|---|---|---|---|"]
    r += [f"| {k} | {v['mediana']} | {v['p95']} | {v['max']} |" for k, v in m["A_varianti"].items()]
    r += ["", "## B. Thread torch (20 candidati, max_length 512, a mano batch 8)", "", "| thread | mediana (s) | p95 (s) |", "|---|---|---|"]
    r += [f"| {k} | {v['mediana']} | {v['p95']} |" for k, v in m["B_thread"].items()]
    r += ["", "## C. Candidati x max_length: latenza mediana / p95 in s", "",
          "| candidati | max_length | FlagReranker (come nel codice) | a mano, batch 8 |", "|---|---|---|---|"]
    r += [f"| {x['candidati']} | {x['max_length']} | {x['flag']['mediana']} / {x['flag']['p95']} | "
          f"{x['a_mano_batch8']['mediana']} / {x['a_mano_batch8']['p95']} |" for x in m["C_griglia"]]
    q = m["D_qualita"]
    r += ["", f"## D. Qualita' con reranking a max_length 256 ({q['n_domande']} domande, anteprima senza filtri)", "",
          "| strategia | recall@5 | recall@10 | MRR |", "|---|---|---|---|",
          f"| solo denso | {q['solo_denso']['recall@5']} | {q['solo_denso']['recall@10']} | {q['solo_denso']['mrr']} |"]
    r += [f"| denso top-{k} + reranking | {q[f'rerank_{k}_ml256']['recall@5']} | {q[f'rerank_{k}_ml256']['recall@10']} | "
          f"{q[f'rerank_{k}_ml256']['mrr']} |" for k in (5, 10, 20)]
    r += ["", f"Tempo totale: {m['secondi_totali']} s."]
    return "\n".join(r) + "\n"


if __name__ == "__main__":
    main()

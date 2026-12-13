"""Margine del rimedio per il filtro `sezione` (caso c01), misurato sui set (2026-12-12).

Per ogni domanda con risposta attesa rifa' la ricerca senza sezione e con ognuna delle sezioni principali. Sezione GIUSTA = quella di un
passaggio atteso (il rimedio non deve peggiorare), SBAGLIATA = le altre (il rimedio deve recuperare). Rimedio: se i due primi passaggi
distano piu' del margine, vale la ricerca senza sezione. Fuori le domande generiche ("cosa vedere"), dove il voto non e' una somiglianza.
Uso: .venv/Scripts/python esplorazione/sezione_filtro_margine.py"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "valutazione"))
import misure_ricerca as mr
from rag_fvg.ricerca import Motore
SEZ = ["Cosa vedere", "Cosa fare", "Dove mangiare", "Dove alloggiare", "Eventi e feste", "Come arrivare", "Acquisti"]
corpus, chunks, vettori, emb = mr.prepara()
m = Motore(mr.indice_qdrant(chunks, vettori), corpus, emb)
idx = mr.indice_per_localita(m.chunks)
righe = []
for g, dom in mr.prove().items():
    if g in ("ufficiale, domanda grezza", "luogo nel testo con refusi"): continue
    for q in dom:
        att = [a for a in q["attesi"] if "localita" in a]
        if not att: continue
        unione = {c.id for a in att for c in mr.chunk_corrispondenti(idx, a)}
        giuste = {c.sezione for c in m.chunks if c.id in unione}
        f = {k: v for k, v in q["filtri"].items() if k != "sezione"}
        loc, vic = (corpus.risolvi(f[c]) if f.get(c) else None for c in ("localita", "vicino_a"))
        def cerca(s):
            r, a = m.cerca(q["domanda"], loc, s, vic, f.get("raggio_km"), f.get("mese"), k=3)
            return (r[0].punteggio if r else None, bool(r) and bool({r[0].chunk.id, *r[0].doppioni} & unione), a.generica)
        p0, ok0, gen = cerca(None)
        if gen or p0 is None: continue
        for s in SEZ:
            p, ok, _ = cerca(s)
            if p is None: continue  # la sezione vuota si allarga gia' oggi
            righe.append({"g": g, "id": q["id"], "q": q["domanda"], "s": s, "giusta": s in giuste, "p": p, "ok": ok, "p0": p0, "ok0": ok0})
(R / "data/interim/sezione_filtro_margine.json").write_text(json.dumps(righe, ensure_ascii=False), encoding="utf-8")
G, S = [r for r in righe if r["giusta"]], [r for r in righe if not r["giusta"]]
print(f"sezione giusta: {len(G)} ricerche, prime giuste oggi {sum(r['ok'] for r in G)}; sbagliata: {len(S)}, prime giuste oggi {sum(r['ok'] for r in S)}, recuperabili {sum(r['ok0'] for r in S)}")
for x in (0, .03, .05, .08, .1, .12, .15, .2, .25, .3, .35):
    sc = lambda r: r["p0"] - r["p"] > x
    print(f"margine {x:.2f} | giusta: scatta {sum(map(sc, G)):3} perse {sum(sc(r) and r['ok'] and not r['ok0'] for r in G):2} guadagnate {sum(sc(r) and not r['ok'] and r['ok0'] for r in G):2}"
          f" | sbagliata: scatta {sum(map(sc, S)):4} recuperate {sum(sc(r) and r['ok0'] for r in S):4} scatta a vuoto {sum(sc(r) and not r['ok0'] for r in S):3}")
print("giusta, distacchi maggiori:")
for r in sorted(G, key=lambda r: r["p"] - r["p0"])[:14]:
    print(f"  {r['p0']-r['p']:.3f} {r['g'][:14]} {r['id']} {r['s']}: {r['q']} ok={r['ok']} ok0={r['ok0']}")
e = json.loads((R / "data/interim/sezione_filtro_esiti.json").read_text(encoding="utf-8"))
d = sorted(((x["senza"][0][1] - x["con"][0][1], x["arg"]) for x in e if x["con"] and x["senza"] and not x["ignorata"]), key=lambda t: -t[0])
print("chiamate vere dell'agente:", len(d), [(round(a, 3), b) for a, b in d[:5]])

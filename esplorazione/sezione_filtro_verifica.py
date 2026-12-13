"""Verifica del margine scelto in sezione_filtro_margine.py su domande non usate per sceglierlo: bozza 3, bozza 4, schede 5 e 6 (tolte
le frasi gia' viste). Stampa anche le uscite attuali per i nomi «Sesto in Alto Adige». Uso: .venv/Scripts/python esplorazione/sezione_filtro_verifica.py"""
import json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "valutazione"))
import yaml
import misure_ricerca as mr
from rag_fvg.ricerca import Motore
SEZ = ["Cosa vedere", "Cosa fare", "Dove mangiare", "Dove alloggiare", "Eventi e feste", "Come arrivare", "Acquisti"]
corpus, chunks, vettori, emb = mr.prepara()
m = Motore(mr.indice_qdrant(chunks, vettori), corpus, emb)
idx = mr.indice_per_localita(m.chunks)
viste = {mr.separa(r["q"])[0].lower() for r in json.loads((R / "data/interim/sezione_filtro_margine.json").read_text(encoding="utf-8"))}
G, S, n = [], [], set()
for f in ("domande_bozza_3", "domande_bozza_4", "scheda_5", "scheda_6"):
    dati = yaml.safe_load((R / f"valutazione/{f}.yaml").read_text(encoding="utf-8"))
    dati = dati if isinstance(dati, list) else [x for v in dati.values() if isinstance(v, list) for x in v]
    for x in dati:
        d, loc = mr.separa(x.get("domanda") or "")
        att = [a for a in (x.get("attesi") or []) if isinstance(a, dict) and "localita" in a]
        if not d or not att or d.lower() in viste: continue
        u = {c.id for a in att for c in mr.chunk_corrispondenti(idx, a)}
        giuste = {c.sezione for c in m.chunks if c.id in u}
        l = corpus.risolvi(loc) if loc else None
        def cerca(s):
            r, a = m.cerca(d, l, s, k=3)
            return (r[0].punteggio if r else None), bool(r) and bool({r[0].chunk.id, *r[0].doppioni} & u), a.generica
        p0, ok0, gen = cerca(None)
        if gen or p0 is None: continue
        n.add(d)
        for s in SEZ:
            p, ok, _ = cerca(s)
            if p is not None: (G if s in giuste else S).append((p0 - p, ok, ok0, s, d))
print(len(n), "domande nuove; sezione giusta", len(G), "ricerche, sbagliata", len(S), "recuperabili", sum(x[2] for x in S))
for x in (.1, .12, .15, .2, .25):
    print(f"margine {x}: giusta scatta {sum(r[0] > x for r in G)} perse {sum(r[0] > x and r[1] and not r[2] for r in G)} guadagnate {sum(r[0] > x and r[2] and not r[1] for r in G)} | sbagliata recuperate {sum(r[0] > x and r[2] for r in S)} a vuoto {sum(r[0] > x and not r[2] for r in S)}")
for r in sorted(G, reverse=True)[:8]: print("  ", r)
for kw in ({"query": "cosa vedere", "localita": "Sesto in Alto Adige"}, {"query": "cosa vedere a Sesto in Alto Adige"}, {"query": "Sesto in Alto Adige"},
           {"query": "cosa vedere", "localita": "Cividale in Slovenia"}, {"query": "cosa vedere", "localita": "Ronchi in Austria"},
           {"query": "cosa vedere", "localita": "Udine in Veneto"}, {"query": "cosa vedere in Alto Adige", "localita": "Sesto"}):
    r = m.cerca_luoghi(**kw)
    print(kw, "->", r.get("messaggio") or [(v["id"], v["punteggio"]) for v in r["risultati"]])

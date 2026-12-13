"""Varianti per i luoghi esterni nel testo («a Legnano») e per "nome + area" nel filtro («Sesto in Alto Adige»), 2026-12-12.
Solo regole, nessun modello. Uso: .venv/Scripts/python esplorazione/nomi_esterni_varianti.py"""
import sys, string
from collections import Counter
from pathlib import Path
R = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(R / "valutazione"), str(R / "esplorazione")]
sys.stdout.reconfigure(encoding="utf-8")
from cache_corpus import corpus_e_chunk
from ritaratura_refusi_testo import plausibile
from rag_fvg import domanda as D
from rag_fvg.corpus import normalizza
corpus, chunks = corpus_e_chunk()[:2]
corr = D.Correttore(c.testo for c in chunks)
est = D.luoghi_esterni()
chiavi = {}
for k, l in corpus._chiavi().items(): chiavi.setdefault(l, []).append(k)
print("== 1. nomi esterni corretti nel testo: errore da tastiera?")
for n in sorted(est):
    if len(n) < 4 or n in D.COMUNI or corpus.risolvi_esatto(n): continue
    a = D.analizza_domanda(f"cosa vedere a {n}", corpus, corr)
    if a.localita:
        print(f"  {n} -> {a.localita} tastiera={any(plausibile(n, k) for l in a.localita for k in chiavi.get(l, ()))}")
print("== 2. refusi di una lettera dei nostri nomi che sono anche luoghi esterni")
lett = string.ascii_lowercase
for k in sorted({k for k in corpus._chiavi() if k.isalpha() and len(k) >= 4}):
    v = {k[:i]+k[i+1:] for i in range(len(k))} | {k[:i]+c+k[i:] for i in range(len(k)+1) for c in lett} | \
        {k[:i]+c+k[i+1:] for i in range(len(k)) for c in lett} | {k[:i]+k[i+1]+k[i]+k[i+2:] for i in range(len(k)-1)}
    for x in sorted(v & est):
        if corpus.risolvi_esatto(x) is None:
            print(f"  {k} <- {x} tastiera={plausibile(x, k)} oggi={D.analizza_domanda('cosa vedere a '+x, corpus, corr).localita}")
print("== 3. nomi abbreviati (prefisso unico): alias della guida? conosciuti altrove?")
brevi = {}
for n in corpus.localita:
    p = normalizza(n).split()
    for i in range(1, len(p)):
        b = " ".join(p[:i])
        l = corpus.risolvi_esatto(b)
        if l and b != normalizza(l): brevi[b] = l
for b, l in sorted(brevi.items()):
    print(f"  {b} -> {l} alias={b in corpus.alias} contenitori={len(D.contenitori_esterni().get(b, ()))}")
vic = ["veneto", "alto adige", "austria", "slovenia", "lombardia"]
print("fuori_dal_fvg su abbreviati x", vic, Counter((b in corpus.alias, b in D.contenitori_esterni(), D.fuori_dal_fvg(f"{b} in {a}", corpus)) for b in brevi for a in vic), "(alias, noto altrove, fuori)")

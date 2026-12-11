"""Ritaratura della regola dei nomi di una parola nel testo della domanda (blocco 5 del 2026-12-11, spec §14.10-§14.11).

La regola (`domanda.localita_scritta_male` con `NOMI_DI_UNA_PAROLA_NEL_TESTO`) e' spenta dal 2026-12-08: con frasi nuove
trasformava parole giuste in localita' (Ravel -> Raveo). Qui si prova come RIPIEGO dopo la correzione di prima
(`_parola_scritta_male_come_prima`), cosi' nessuna correzione di oggi si perde, su casi separati da quelli usati per tarare:

- PAROLE (per (A), parola giusta diventata localita'): parole del dump intero di it.wikivoyage (anche le pagine fuori dal FVG) viste
  almeno 3 volte, di almeno 4 lettere, che non sono comuni ne' italiane, che la guida del FVG non usa mai, che non sono un nome
  esatto e che sono abbastanza vicine a una localita' da poter essere corrette. Tre frasi per parola ("cosa vedere a X"...).
- REFUSI (per i recuperi e per (B), localita' sbagliata): ogni nome di una parola del corpus con le quattro varianti di
  `misure_refusi.varianti` (lettera tolta, aggiunta, cambiata con una vicina sulla tastiera, due scambiate), seme 20261211.
Ogni parola e ogni localita' va in una meta' fissa (md5 pari = taratura T, dispari = misura M): si guarda T per scegliere la
variante, M solo per misurarla.

Varianti: "ripiego" = la regola com'e' (distanza 1 fino a 5 lettere, 2 oltre); "stretta" = solo distanza 1 e solo un errore
plausibile sulla tastiera (tasto vicino, due lettere scambiate, una lettera tolta, una lettera ripetuta o vicina aggiunta).

Uso: python esplorazione/ritaratura_refusi_testo.py [--prova]   (crea data/interim/vocabolario_dump.pkl la prima volta, ~1 minuto;
poi ~10 minuti). Esiti in data/interim/ritaratura_refusi.json e a video.
"""
import bz2
import collections
import hashlib
import json
import pickle
import random
import re
import sys
import unicodedata
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
import misure_refusi as mr  # noqa: E402

from rag_fvg import domanda as D  # noqa: E402
from rag_fvg.config import NOME_DUMP  # noqa: E402

VOCABOLARIO = RADICE / "data" / "interim" / "vocabolario_dump.pkl"
ESITI = RADICE / "data" / "interim" / "ritaratura_refusi.json"
SEME = 20261211
FRASI = ["cosa vedere a {}", "vado in {}", "hotel a {}"]
RIGHE = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
POS = {c: (r, i) for r, riga in enumerate(RIGHE) for i, c in enumerate(riga)}


def vocabolario() -> collections.Counter:
    if VOCABOLARIO.exists():
        return pickle.loads(VOCABOLARIO.read_bytes())
    cont, buf, dentro = collections.Counter(), [], False
    with bz2.open(RADICE / "data" / "raw" / NOME_DUMP, "rt", encoding="utf-8") as f:
        for riga in f:
            dentro = dentro or "<text" in riga
            if dentro:
                buf.append(riga)
            if dentro and "</text>" in riga:
                t = unicodedata.normalize("NFKD", "".join(buf).lower())
                cont.update(re.findall(r"[a-z]{4,}", "".join(c for c in t if not unicodedata.combining(c))))
                buf, dentro = [], False
    VOCABOLARIO.write_bytes(pickle.dumps(cont))
    return cont


def meta(s: str) -> str:
    return "T" if int(hashlib.md5(s.encode()).hexdigest(), 16) % 2 == 0 else "M"


def vicini(x: str, y: str) -> bool:
    if x not in POS or y not in POS or x == y:
        return False
    (r1, i1), (r2, i2) = POS[x], POS[y]
    return abs(r1 - r2) <= 1 and abs(i1 - i2) <= 1


def plausibile(a: str, b: str) -> bool:
    """`a` (scritta) viene da `b` (giusta) con un errore da tastiera."""
    if len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        if len(d) == 1:
            return vicini(a[d[0]], b[d[0]])
        return len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]]
    if len(a) == len(b) - 1:
        return any(a == b[:i] + b[i + 1:] for i in range(len(b)))
    if len(a) == len(b) + 1:
        for i in range(len(a)):
            if a[:i] + a[i + 1:] == b and any(a[i] == a[j] or vicini(a[i], a[j]) for j in (i - 1, i + 1) if 0 <= j < len(a)):
                return True
    return False


def main() -> None:
    b = mr.Banco()
    corpus, corr = b.corpus, b.moduli["dopo"][1]
    prima = D._parola_scritta_male_come_prima
    chiavi = collections.defaultdict(list)
    for k, loc in corpus._chiavi().items():
        chiavi[loc].append(k)

    def regola(nome, distanza_lunga):
        vecchia = D.DISTANZA_MAX_NOME_LUNGO
        D.NOMI_DI_UNA_PAROLA_NEL_TESTO, D.DISTANZA_MAX_NOME_LUNGO = True, distanza_lunga
        try:
            return D.localita_scritta_male(nome, corpus, corr, nel_filtro=False).localita
        finally:
            D.NOMI_DI_UNA_PAROLA_NEL_TESTO, D.DISTANZA_MAX_NOME_LUNGO = False, vecchia

    def ripiego(nome, c_, k_):
        loc = prima(nome, c_, k_)
        return loc if loc is not None or k_.nota(nome) else regola(nome, vecchia_lunga)

    def stretta(nome, c_, k_):
        loc = prima(nome, c_, k_)
        if loc is not None or k_.nota(nome):
            return loc
        loc = regola(nome, 1)
        return loc if loc and any(plausibile(nome, k) for k in chiavi[loc]) else None

    vecchia_lunga = D.DISTANZA_MAX_NOME_LUNGO
    varianti = {"prima": prima, "ripiego": ripiego, "stretta": stretta}

    def trova(testo, v):
        D._parola_scritta_male_come_prima = varianti[v]
        try:
            return D.analizza_domanda(testo, corpus, corr).localita
        finally:
            D._parola_scritta_male_come_prima = prima

    prova = "--prova" in sys.argv  # poche parole e pochi nomi: solo per controllare che lo script giri
    voc = vocabolario()
    parole = sorted(w for w, n in voc.items() if n >= 3 and len(w) >= 4 and w not in D.COMUNI and not corr.italiana(w)
                    and corr.frequenze[w] == 0 and corpus.risolvi_esatto(w) is None and D._vicino_a_una_localita(w, corpus))
    esiti = {"parole": [], "refusi": []}
    for w in parole[:40] if prova else parole:
        for f in FRASI:
            t = f.format(w)
            esiti["parole"].append({"m": meta(w), "w": w, "t": t, **{v: trova(t, v) for v in varianti}})
    rnd = random.Random(SEME)
    nomi = sorted({k for k in corpus._chiavi() if " " not in k and "-" not in k and len(k) >= 4})
    for k in nomi[:20] if prova else nomi:
        loc = corpus.risolvi_esatto(k)
        for tipo, v in mr.varianti(k, rnd).items():
            if v != k and corpus.risolvi_esatto(v) is None:
                t = f"cosa vedere a {v}"
                esiti["refusi"].append({"m": meta(loc), "v": v, "tipo": tipo, "attesa": loc, **{x: trova(t, x) for x in varianti}})
    if not prova:
        ESITI.write_text(json.dumps(esiti, ensure_ascii=False), encoding="utf-8")

    for m in "TM":
        print(f"== meta' {'di taratura' if m == 'T' else 'di misura'}")
        P = [x for x in esiti["parole"] if x["m"] == m]
        R = [x for x in esiti["refusi"] if x["m"] == m]
        for v in varianti:
            a = sorted({(x["w"], x[v][0]) for x in P if x[v] and not x["prima"]}) if v != "prima" else \
                sorted({(x["w"], x[v][0]) for x in P if x[v]})
            c = collections.Counter("giusta" if x[v] == [x["attesa"]] else ("nessuna" if not x[v] else "B") for x in R)
            print(f"  {v:<8} parole {len({x['w'] for x in P})}: (A){' in piu' if v != 'prima' else ''} {len(a)} {a[:8]}; "
                  f"refusi {len(R)}: giuste {c['giusta']}, (B) {c['B']}, nessuna {c['nessuna']}")


if __name__ == "__main__":
    main()

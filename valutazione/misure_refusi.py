"""Misure 3, 4 e 5 del Task 9 (spec §14.5 e §14.8): localita' scritte male, prima e dopo la regola unica.

Si lancia da `misure_prodotto.py --refusi` (scrive la sezione "Località scritte male" di `misure_prodotto.md`). Niente modello e
niente Qdrant: conta solo le localita' che `domanda.py` ricava dal testo o dal filtro. Dati: `data/rag/` (localita.json, chunks.jsonl).
"Prima" = `domanda.py` del commit 7bc2821 (codice del 9.2, letto con `git show`), "dopo" = codice attuale.

- **Misura 3 (testo):** gruppo "luogo nel testo con refusi" di `misure_ricerca.prove()` (305 domande, stesso seme). Localita' attesa =
  quella dopo "@" nel set, risolta con `Corpus.risolvi`; esito giusta / sbagliata / nessuna, prima e dopo, e le perse di prima.
- **Misura 4 (filtro):** ogni titolo e alias del corpus (aree escluse: non sono bersagli di una correzione), quattro varianti con seme
  20261208 (lettera tolta, aggiunta, cambiata con una vicina sulla tastiera, due vicine scambiate); come `cerca_luoghi`:
  `risolvi_esatto`, poi `localita_scritta_male(nel_filtro=True)` (prima: `Corpus.risolvi`).
- **Misura 5 (correzioni false):** (a) le domande e i turni di tutti i set, i gruppi di `misure_ricerca.prove()` e 5 versioni con
  refusi casuali di ognuno (prova di stress del Task 8.8); (b) le parole italiane o comuni a una lettera da un nome di localita' di
  una parola, in sei frasi; (d) le parole rare della guida che il correttore non conosce (la lista del revisore del 9.3) e i nomi
  propri, di locali e di abitanti di `valutazione/nomi_misura_refusi.txt`, in dieci frasi "da X", "a X", "in X"...; (e) forme
  flesse generate (vocale finale cambiata come fra maschile, femminile, singolare e plurale: o/a, o/i, a/e, e/i, a/i) di parole
  italiane, assenti dal vocabolario e vicine a un nome: non tutte sono parole vere, servono a vedere il rischio delle parole che il
  vocabolario non conosce ("amavo", "agonie", "avvezzo").
  Ogni localita' trovata nel testo che non e' un nome esatto e' una correzione. Si confronta con il testo pulito da cui viene:
  giusta (la parola pulita e' quella localita'), (B) localita' sbagliata per un refuso di una localita', (A) parola giusta diventata
  localita', (C) refuso di una parola che non e' un luogo diventato localita'. Per i testi senza testo pulito (le domande dei set) ogni
  correzione e' (A) **da controllare a mano**: i set contengono refusi scritti apposta ("a Udin", "a Sapada").
"""
import random
import re
import subprocess
import sys
import types
from collections import Counter, defaultdict
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.path.insert(0, str(RADICE / "esplorazione"))

from localita_prima_parola import testi_dei_set  # noqa: E402
from misure_ricerca import prove, rovina  # noqa: E402

from rag_fvg import domanda as nuovo  # noqa: E402
from rag_fvg.chunking import carica_chunk  # noqa: E402
from rag_fvg.corpus import Corpus, normalizza  # noqa: E402

SEZIONE = "## Località scritte male (Task 9.5)"
COMMIT_PRIMA = "7bc2821"  # ultimo commit prima del Task 9: domanda.py del 9.2
SEME_FILTRO = 20261208
SEME_STRESS = 8_8  # come esplorazione/localita_prima_parola.py
GIRI_STRESS = 5
NOMI = RADICE / "valutazione" / "nomi_misura_refusi.txt"
TASTIERA = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
PAROLA = re.compile(r"[a-z0-9]+")


def norm(t: str) -> str:
    return normalizza(t).replace("’", "'")


def domanda_prima():
    """Il modulo `domanda.py` del commit COMMIT_PRIMA, caricato a parte (usa il `corpus.py` di oggi: `risolvi` e' invariato)."""
    src = subprocess.run(["git", "show", f"{COMMIT_PRIMA}:rag/src/rag_fvg/domanda.py"], cwd=RADICE, capture_output=True,
                         check=True).stdout.decode("utf-8")
    mod = types.ModuleType("domanda_prima")
    mod.__file__ = str(RADICE / "rag" / "src" / "rag_fvg" / "domanda.py")  # per i percorsi di rag/dati
    exec(compile(src, "domanda_prima", "exec"), mod.__dict__)
    return mod


class Banco:
    def __init__(self):
        d = RADICE / "data" / "rag"
        self.corpus = Corpus.da_file(d / "localita.json")
        testi = [c.testo for c in carica_chunk(d / "chunks.jsonl")]
        self.prima = domanda_prima()
        self.moduli = {"prima": (self.prima, self.prima.Correttore(testi)), "dopo": (nuovo, nuovo.Correttore(testi))}

    def correzioni(self, chi: str, testo: str) -> list[tuple[int, str, str]]:
        """(indice della parola, parola, localita') delle localita' trovate nel testo che non sono un nome esatto."""
        mod, corr = self.moduli[chi]
        t = norm(testo)
        inizi = {m.start(): j for j, m in enumerate(PAROLA.finditer(t))}
        return [(inizi[i], t[i:f], loc) for i, f, loc, _ in mod._localita_nel_testo(t, self.corpus, corr)
                if self.corpus.risolvi_esatto(t[i:f]) is None]

    def luoghi(self, testo: str) -> dict[int, str]:
        """{indice di parola: localita'} dei nomi esatti del testo pulito (codice di oggi)."""
        mod, corr = self.moduli["dopo"]
        t = norm(testo)
        parole = list(PAROLA.finditer(t))
        inizi, fini = {m.start(): j for j, m in enumerate(parole)}, {m.end(): j for j, m in enumerate(parole)}
        return {j: loc for i, f, loc, _ in mod._localita_nel_testo(t, self.corpus, corr) for j in range(inizi[i], fini[f] + 1)}

    def classifica(self, chi: str, testo: str, base: str) -> list[tuple[str, str, str, str]]:
        parole_base = PAROLA.findall(norm(base))
        luoghi_base = self.luoghi(base) if base != testo else {}
        out = []
        for j, w, loc in self.correzioni(chi, testo):
            bw = parole_base[j] if j < len(parole_base) else ""
            if j in luoghi_base:
                out.append(("giusta" if luoghi_base[j] == loc else "B", w, loc, bw))
            else:
                out.append(("A" if bw == w else "C", w, loc, bw))
        return out


# ---------------------------------------------------------------- misura 3
def misura_3(b: Banco) -> tuple[list[str], dict]:
    g = prove()
    pulite = {q["id"]: q["domanda"] for q in g["luogo nel testo invece che nel filtro"]}
    esiti = {"prima": {}, "dopo": {}}
    for q in g["luogo nel testo con refusi"]:
        pulita = pulite[q["id"].split("/")[0]]
        attesa = b.corpus.risolvi(pulita.rsplit(" a ", 1)[1])
        refuso_sul_nome = PAROLA.findall(norm(pulita))[-len(PAROLA.findall(norm(attesa))):] !=             PAROLA.findall(norm(q["domanda"]))[-len(PAROLA.findall(norm(attesa))):]
        for chi, (mod, corr) in b.moduli.items():
            trovate = mod.analizza_domanda(q["domanda"], b.corpus, corr).localita
            esito = "giusta" if trovate == [attesa] else ("nessuna" if not trovate else "sbagliata")
            esiti[chi][q["id"]] = (esito, q["domanda"], attesa, trovate, refuso_sul_nome)
    conta = {chi: Counter(e[0] for e in v.values()) for chi, v in esiti.items()}
    righe = ["### Misura 3: località nel testo con refusi (305 domande)", "",
             "| codice | giusta | sbagliata | nessuna |", "|---|---|---|---|"]
    righe += [f"| {chi} | {c['giusta']} | {c['sbagliata']} | {c['nessuna']} |" for chi, c in conta.items()]
    perse = [i for i, e in esiti["prima"].items() if e[0] != "giusta"]
    recuperate = [i for i in perse if esiti["dopo"][i][0] == "giusta"]
    peggiorate = [i for i, e in esiti["prima"].items() if e[0] == "giusta" and esiti["dopo"][i][0] != "giusta"]
    righe += ["", f"Perse prima: {len(perse)}; recuperate dopo: **{len(recuperate)}**; giuste prima e perse dopo: **{len(peggiorate)}**.",
              "", "| id | domanda | attesa | prima | dopo |", "|---|---|---|---|---|"]
    for i in perse + peggiorate:
        e1, e2 = esiti["prima"][i], esiti["dopo"][i]
        righe.append(f"| {i} | {e1[1]} | {e1[2]} | {', '.join(e1[3]) or '–'} | {', '.join(e2[3]) or '–'} |")
    sbagliate = [(i, e) for i, e in esiti["dopo"].items() if e[0] == "sbagliata"]
    corrette = [e for e in esiti["dopo"].values() if e[4] and e[3]]  # refuso sul nome e una localita' trovata
    righe.insert(4 + len(conta), "")
    righe.insert(5 + len(conta), f"Con il refuso sul nome della località: {sum(e[4] for e in esiti['dopo'].values())} domande; "
                 f"dopo, località trovata (corretta) in {len(corrette)}, sbagliata in {len(sbagliate)}.")
    return righe, {"corrette": len(corrette), "sbagliate": sbagliate}


# ---------------------------------------------------------------- misura 4
def _vicine(ch: str) -> list[str]:
    for r, riga in enumerate(TASTIERA):
        if ch in riga:
            c = riga.index(ch)
            return sorted({TASTIERA[rr][cc] for rr in (r - 1, r, r + 1) if 0 <= rr < 3
                           for cc in (c - 1, c, c + 1) if 0 <= cc < len(TASTIERA[rr])} - {ch})
    return []


def varianti(nome: str, rnd: random.Random) -> dict[str, str]:
    lettere = [i for i, ch in enumerate(nome) if ch.isalpha()]
    out = {}
    i = rnd.choice([j for j in lettere if not (len(nome) == 4 and j == 0)])
    out["tolta"] = nome[:i] + nome[i + 1:]
    i = rnd.choice(lettere + [len(nome)])
    out["aggiunta"] = nome[:i] + rnd.choice("abcdefghilmnoprstuvz") + nome[i:]
    i = rnd.choice([j for j in lettere if _vicine(nome[j])])
    out["cambiata"] = nome[:i] + rnd.choice(_vicine(nome[i])) + nome[i + 1:]
    coppie = [j for j in lettere if j + 1 < len(nome) and nome[j + 1].isalpha() and nome[j] != nome[j + 1]]
    if coppie:
        i = rnd.choice(coppie)
        out["scambiate"] = nome[:i] + nome[i + 1] + nome[i] + nome[i + 2:]
    return out


def misura_4(b: Banco) -> tuple[list[str], dict]:
    rnd = random.Random(SEME_FILTRO)
    chiavi = b.corpus.chiavi_localita()
    prove_ = [(k, chiavi[k], t, v) for k in sorted(chiavi) for t, v in varianti(k, rnd).items()]
    fascia = lambda n: "≤ 5" if n <= 5 else ("6–7" if n <= 7 else "≥ 8")
    classi = ["giusta", "sbagliata", "incerta (giusta fra i suggerimenti)", "incerta (giusta assente)", "persa", "altro nome esatto"]
    conta, casi = {}, {}
    _, corr = b.moduli["dopo"]
    for chi in ("prima", "dopo"):
        c, sb = Counter(), []
        for k, can, _, v in prove_:
            trovata = b.corpus.risolvi_esatto(v)
            if trovata is not None:
                cl = "giusta" if trovata == can else "altro nome esatto"
            elif chi == "prima":
                trovata = b.corpus.risolvi(v)
                cl = "persa" if trovata is None else ("giusta" if trovata == can else "sbagliata")
            else:
                r = nuovo.localita_scritta_male(v, b.corpus, corr, nel_filtro=True)
                trovata = r.localita
                if r.localita is not None:
                    cl = "giusta" if r.localita == can else "sbagliata"
                elif r.candidati:
                    cl = classi[2] if can in r.candidati else classi[3]
                else:
                    cl = "persa"
            if cl in ("sbagliata", "altro nome esatto"):
                sb.append((v, k, trovata))
            c[(fascia(len(k)), cl)] += 1
            c[("tutte", cl)] += 1
        conta[chi], casi[chi] = c, sb
    righe = ["### Misura 4: località nel filtro con un refuso", "",
             f"{len(chiavi)} titoli e alias (aree escluse), {len(prove_)} varianti (seme {SEME_FILTRO}).", "",
             "| codice | lunghezza del nome | " + " | ".join(classi) + " |", "|---|---|" + "---|" * len(classi)]
    for chi in ("prima", "dopo"):
        for f in ("≤ 5", "6–7", "≥ 8", "tutte"):
            righe.append(f"| {chi} | {f} | " + " | ".join(str(conta[chi][(f, cl)]) for cl in classi) + " |")
    for chi in ("prima", "dopo"):
        righe.append(f"\nSbagliate o altro nome esatto ({chi}): " + ("; ".join(f"{v} (da {k}) → {r}" for v, k, r in casi[chi]) or "nessuna"))
    c = conta["dopo"]
    return righe, {"corrette": c[("tutte", "giusta")] + c[("tutte", "sbagliata")], "sbagliate": c[("tutte", "sbagliata")]}


# ---------------------------------------------------------------- misura 5
def testi_dei_set_e_stress() -> list[tuple[str, str, str]]:
    """(testo, testo pulito, gruppo): domande dei set, gruppi di misure_ricerca (con il testo pulito dei gruppi con refusi) e la
    prova di stress (5 versioni con refusi casuali di ogni testo)."""
    out = [(d, d, "set") for _, d in testi_dei_set()]
    g = prove()
    pulite = {("bozza 2 con refusi", q["id"]): q["domanda"] for q in g["bozza 2"]}
    pulite |= {("luogo nel testo con refusi", q["id"]): q["domanda"] for q in g["luogo nel testo invece che nel filtro"]}
    for nome, qs in g.items():
        for q in qs:
            out.append((q["domanda"], pulite.get((nome, q["id"].split("/")[0]), q["domanda"]), "set"))
    rnd = random.Random(SEME_STRESS)
    base = list(out)
    out += [(rovina(t, rnd), pulita, "stress") for _ in range(GIRI_STRESS) for t, pulita, _ in base]
    return list(dict.fromkeys(out))


def frasi_b(w: str) -> list[str]:
    return [f"vado a {w}", f"{w} a Udine", f"cosa vedere {w}", f"{w} e poi Trieste", f"a {w} di sera", f"con {w} a Grado"]


def frasi_d(w: str) -> list[str]:
    return [f"cena da {w}", f"pranzo da {w}", f"vado a {w}", f"andiamo da {w} a Udine", f"in {w} cosa vedere", f"verso {w}",
            f"cosa vedere a {w}", f"dormire presso {w}", f"al {w} di sera", f"nel {w}"]


def insiemi_misura_5(b: Banco) -> dict[str, list[tuple[str, str, str]]]:
    _, corr = b.moduli["dopo"]
    una = {k for k in b.corpus.chiavi_localita() if " " not in k and "-" not in k}
    parole_b = sorted(w for w in corr._italiane | nuovo.COMUNI if len(w) >= 3 and b.corpus.risolvi_esatto(w) is None
                      and any(abs(len(w) - len(k)) <= 1 and nuovo.distanza_lettere(w, k, 1) <= 1 for k in una))
    rare = sorted(w for w in corr.frequenze if len(w) >= 4 and not corr.nota(w) and not w.isdigit() and b.corpus.risolvi_esatto(w) is None)
    righe = [r for r in NOMI.read_text(encoding="utf-8").splitlines() if not r.startswith("#")]
    nomi = sorted({normalizza(w) for r in righe for w in r.split()} - {w for w in una})
    nomi = [w for w in nomi if b.corpus.risolvi_esatto(w) is None]
    gen = {w[:-1] + v for w in corr._italiane if len(w) >= 5 and w[-1] in "aeio" for v in nuovo._VOCALI_FLESSIONE[w[-1]]}
    per = b.corpus.chiavi_per_lunghezza()
    gen = sorted(g for g in gen if g not in corr._italiane and g not in nuovo.COMUNI and corr.frequenze[g] == 0
                 and b.corpus.risolvi_esatto(g) is None
                 and any(nuovo.distanza_lettere(g, k, 2) <= 2 for n in range(len(g) - 2, len(g) + 3) for k, _ in per.get(n, ())))
    return {
        "(a) set e prova di stress": testi_dei_set_e_stress(),
        f"(b) {len(parole_b)} parole italiane o comuni a una lettera da un nome, 6 frasi": [(f, f, w) for w in parole_b for f in frasi_b(w)],
        f"(d) {len(rare)} parole rare della guida, 10 frasi": [(f, f, w) for w in rare for f in frasi_d(w)],
        f"(d) {len(nomi)} nomi propri, di locali e di abitanti, 16 frasi": [(f, f, w) for w in nomi for f in frasi_d(w) + frasi_b(w)],
        f"(e) {len(gen)} forme flesse generate fuori vocabolario, 1 frase": [(f"vado a {w}", f"vado a {w}", w) for w in gen],
    }


def misura_5(b: Banco) -> tuple[list[str], dict]:
    insiemi = insiemi_misura_5(b)
    righe = ["### Misura 5: correzioni false", "",
             "Correzioni = località trovate nel testo che non sono un nome esatto. (A) parola giusta diventata località; (B) refuso di "
             "una località portato su un'altra; (C) refuso di una parola che non è un luogo diventato località.", "",
             "| insieme | testi | codice | giuste | (A) | (B) | (C) |", "|---|---|---|---|---|---|---|"]
    dettagli, esito = [], {}
    for nome, testi in insiemi.items():
        for chi in ("prima", "dopo"):
            c, casi = Counter(), defaultdict(set)
            for t, pulita, _ in testi:
                for cl, w, loc, bw in b.classifica(chi, t, pulita):
                    c[cl] += 1
                    casi[cl].add((w, loc, bw))
            righe.append(f"| {nome} | {len(testi)} | {chi} | {c['giusta']} | {c['A']} | {c['B']} | {c['C']} |")
            esito[(nome, chi)] = (c, casi)
            for cl in ("A", "B", "C"):
                if casi[cl]:
                    elenco = "; ".join(f"{w} → {loc}" + (f" (da «{bw}»)" if bw != w else "") for w, loc, bw in sorted(casi[cl]))
                    dettagli.append(f"- {nome}, {chi}, ({cl}) {len(casi[cl])} parole: {elenco}")
    righe += ["", "Parole corrette fuori dalle giuste (le (A) del gruppo (a) vengono da refusi scritti apposta nei set: da "
              "controllare a mano):", "", *dettagli]
    return righe, esito


# ---------------------------------------------------------------- misura 6
def misura_6(b: Banco) -> tuple[list[str], dict]:
    """(A) nel filtro (revisione 9.5, I3): ogni parola italiana o comune (vocabolario del correttore + COMUNI, almeno 3 lettere, non
    un nome esatto), ogni parola rara della guida e ogni nome di `NOMI` passati come `localita`. Prima = `Corpus.risolvi` (filtro del 7bc2821); dopo = `risolvi_esatto` e
    `localita_scritta_male(nel_filtro=True)`, con la protezione leggera (parola italiana o comune -> incerta con suggerimenti)."""
    _, corr = b.moduli["dopo"]
    italiane = sorted(w for w in corr._italiane | nuovo.COMUNI if len(w) >= 3 and b.corpus.risolvi_esatto(w) is None)
    # anche le parole rare della guida e i nomi propri, di locali e di abitanti della misura 5 (d): "oreste", "conconello", "udinesi"
    rare = {w for w in corr.frequenze if len(w) >= 4 and not corr.nota(w) and not w.isdigit()}
    righe_nomi = [r for r in NOMI.read_text(encoding="utf-8").splitlines() if not r.startswith("#")]
    nomi = {normalizza(w) for r in righe_nomi for w in r.split()}
    altre = sorted(w for w in (rare | nomi) - set(italiane) if b.corpus.risolvi_esatto(w) is None)
    parole = italiane + altre
    conta, esempi = {"prima": Counter(), "dopo": Counter()}, {"prima": [], "dopo": []}
    for w in parole:
        p = b.corpus.risolvi(w)
        conta["prima"]["sicura" if p else "nessuna"] += 1
        if p:
            esempi["prima"].append(f"{w} → {p}")
        r = nuovo.localita_scritta_male(w, b.corpus, corr, nel_filtro=True)
        cl = "sicura" if r.localita else ("incerta" if r.candidati else "nessuna")
        conta["dopo"][cl] += 1
        if r.localita:
            esempi["dopo"].append(f"{w} → {r.localita}")
    righe = ["### Misura 6: parole vere passate come filtro `localita` ((A) nel filtro)", "",
             f"{len(parole)} parole: {len(italiane)} italiane o comuni, {len(altre)} rare della guida o nomi propri, di locali e di "
             "abitanti (insiemi (d) della misura 5). Sicura = si cerca in quella località senza dirlo all'utente (correzione falsa); incerta = "
             "\"località non coperta\" con la località fra i suggerimenti; nessuna = \"località non coperta\".", "",
             "| codice | sicura (A) | incerta | nessuna |", "|---|---|---|---|"]
    righe += [f"| {chi} | {c['sicura']} | {c['incerta']} | {c['nessuna']} |" for chi, c in conta.items()]
    for chi in ("prima", "dopo"):
        righe.append(f"\nEsempi di (A) ({chi}, primi 30): " + ("; ".join(esempi[chi][:30]) or "nessuno"))
    return righe, {"A": conta["dopo"]["sicura"]}


def misure() -> str:
    b = Banco()
    r3, e3 = misura_3(b)
    r4, e4 = misura_4(b)
    r5, _ = misura_5(b)
    r6, _ = misura_6(b)
    corrette, sbagliate = e3["corrette"] + e4["corrette"], len(e3["sbagliate"]) + e4["sbagliate"]
    righe = [SEZIONE, "", "Generato da `valutazione/misure_prodotto.py --refusi` (codice in `valutazione/misure_refusi.py`). "
             f"Prima = `domanda.py` del commit {COMMIT_PRIMA} (Task 9.2), dopo = codice attuale.", "",
             f"**(B) misure 3 e 4 insieme, dopo: {sbagliate} sbagliate su {corrette} correzioni "
             f"({100 * sbagliate / max(corrette, 1):.2f}%)** (criterio §14.8: sotto l'1%).", "",
             *r3, "", *r4, "", *r5, "", *r6, ""]
    return "\n".join(righe)

"""Misure di qualita' dei Task 1-6 (spec §11): dump, schede, localita', al_coperto e mesi, chunking, dedup.

Uso (dalla cartella del progetto, con il venv):
    .venv/Scripts/python valutazione/misure_pipeline.py

Scrive `valutazione/risultati/misure_pipeline.md` (+ `.json` con i numeri). Al primo giro crea anche i campioni da
etichettare a mano in `valutazione/campioni/` (al_coperto, mesi/localita' degli eventi): finche' il campo `atteso`
e' vuoto la precisione non si calcola. Le varianti dei nomi stanno in `valutazione/campioni/varianti_nomi.yaml`.

Il conteggio dei token e' quello della pipeline attuale (1 parola = 1 token) fino al Task 7.
"""
import difflib
import hashlib
import json
import random
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from rag_fvg.chunking import SEZIONE_EVENTI, Chunk, ParametriChunk, chunk_corpus
from rag_fvg.config import NOME_DUMP, SHA256_DUMP
from rag_fvg.corpus import CUTOFF_RISOLVI, PAGINA_REGIONALE, Corpus, costruisci_corpus, normalizza
from rag_fvg.dedup import SOGLIA_KM, deduplica
from rag_fvg.dump import Pagina, leggi_pagine
from rag_fvg.geo import carica_comuni, distanza_km
from rag_fvg.wikitext import TIPI_SCHEDA, analizza_pagina, numero

RADICE = Path(__file__).resolve().parents[1]
DUMP = RADICE / "data" / "raw" / NOME_DUMP
DOMANDE = RADICE / "valutazione" / "domande.yaml"
CAMPIONI = RADICE / "valutazione" / "campioni"
RISULTATI = RADICE / "valutazione" / "risultati"
SEME = 20261130
DIMENSIONI = [(150, 0.15), (250, 0.15), (250, 0.0), (350, 0.15), (700, 0.15), (1000, 0.15)]
BASE = (250, 0.15)
SOGLIA_SIMILI = 0.8  # somiglianza dei nomi per i "quasi doppioni"

_COMMENTI = re.compile(r"<!--.*?-->", re.DOTALL)
_APERTURA_SCHEDA = re.compile(r"\{\{\s*(" + "|".join(TIPI_SCHEDA) + r")\s*(?=\||\}\})", re.IGNORECASE)
_LAT_GREZZA = re.compile(r"\|\s*lat\s*=\s*([^|}\n]*)", re.IGNORECASE)
_RESIDUI = {
    "template {{ }}": re.compile(r"\{\{|\}\}"),
    "link [[ ]]": re.compile(r"\[\[|\]\]"),
    "tag html": re.compile(r"</?[a-zA-Z][^>]{0,40}>"),
    "grassetto/corsivo ''": re.compile(r"''"),
    "titolo ==": re.compile(r"^={2,}[^=\n]+={2,}\s*$", re.MULTILINE),
    "tabella {| |}": re.compile(r"\{\||\|\}"),
    "entita' &...;": re.compile(r"&[a-z]+;"),
}
_SPAZI = re.compile(r"\s+")
_FRASI = re.compile(r"(?<=[.!?])\s+")
_PUNTO = re.compile(r"^\s*\*+\s*")


def parole(t: str) -> int:
    return len(t.split())


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def quantili(v: list[int]) -> dict:
    if not v:
        return {}
    s = sorted(v)
    return {"min": s[0], "mediana": statistics.median(s), "p95": s[int(0.95 * (len(s) - 1))], "max": s[-1], "n": len(s)}


# ---------------------------------------------------------------- M1 dump

def misura_dump(pagine: list[Pagina], secondi: float) -> dict:
    redirect = sum(p.redirect_a is not None for p in pagine)
    vuote = sum(p.redirect_a is None and not p.testo.strip() for p in pagine)
    titoli = Counter(p.titolo for p in pagine)
    return {
        "sha256_ok": sha256(DUMP) == SHA256_DUMP,
        "pagine_ns0": len(pagine),
        "articoli": len(pagine) - redirect,
        "redirect": redirect,
        "articoli_vuoti": vuote,
        "titoli_duplicati": sum(1 for k in titoli.values() if k > 1),
        "secondi_lettura": round(secondi, 1),
    }


# ---------------------------------------------------------------- M2 schede e pulizia

def misura_schede(corpus: Corpus, chunks: list[Chunk]) -> dict:
    grezze_tot = estratte_tot = 0
    differenze = []
    lat_scritte = lat_lette = 0
    lat_non_lette = []
    for titolo, p in corpus.pagine.items():
        grezzo = _COMMENTI.sub("", p.testo)
        grezze = len(_APERTURA_SCHEDA.findall(grezzo))
        schede = [s for b in analizza_pagina(p.testo) for s in b.schede]
        grezze_tot += grezze
        estratte_tot += len(schede)
        if grezze != len(schede):
            differenze.append({"pagina": titolo, "nel_grezzo": grezze, "estratte": len(schede)})
        for m in _LAT_GREZZA.finditer(grezzo):
            v = m.group(1).strip()
            if v:
                lat_scritte += 1
                if numero(v) is not None:
                    lat_lette += 1
                elif len(lat_non_lette) < 15:
                    lat_non_lette.append({"pagina": titolo, "valore": v})
    residui = {}
    esempi_residui = {}
    for nome, rx in _RESIDUI.items():
        colpiti = [c for c in chunks if rx.search(c.testo)]
        residui[nome] = len(colpiti)
        esempi_residui[nome] = [
            {"id": c.id, "estratto": _contesto(c.testo, rx)} for c in colpiti[:5]
        ]
    return {
        "schede_nel_grezzo": grezze_tot,
        "schede_estratte": estratte_tot,
        "pagine_con_differenze": differenze,
        "lat_scritte": lat_scritte,
        "lat_lette": lat_lette,
        "lat_non_lette_esempi": lat_non_lette,
        "chunk_con_residui": residui,
        "esempi_residui": esempi_residui,
        "chunk_totali": len(chunks),
    }


def _contesto(testo: str, rx: re.Pattern, larghezza: int = 50) -> str:
    m = rx.search(testo)
    a, b = max(0, m.start() - larghezza), min(len(testo), m.end() + larghezza)
    return _SPAZI.sub(" ", testo[a:b])


# ---------------------------------------------------------------- M3 localita'

def _come_risolve(corpus: Corpus, nome: str) -> str:
    k = normalizza(nome)
    if k in corpus._canonici:
        return "esatto"
    if k in corpus.alias:
        return "alias"
    chiavi = corpus._chiavi()
    if len(corpus.prefissati(nome)) == 1:
        return "prefisso"
    if not corpus.prefissati(nome) and len(corpus.senza_testa_geografica(nome)) == 1:
        return "testa geografica"
    vicini = {chiavi[c] for c in difflib.get_close_matches(k, chiavi, n=3, cutoff=CUTOFF_RISOLVI)}
    return "somiglianza" if len(vicini) == 1 else "nessuno"


def misura_localita(corpus: Corpus, domande: list[dict]) -> dict:
    attese = sorted({a["localita"] for q in domande for t in ("attesi", "accettabili")
                     for a in (q.get(t) or []) if "localita" in a})
    mancanti = [l for l in attese if l not in corpus.localita]
    filtri = []
    for q in domande:
        f = q.get("filtri") or {}
        for campo in ("localita", "vicino_a"):
            if campo in f:
                r = corpus.risolvi(str(f[campo]))
                atteso_coperto = q["esito"] != "localita_non_coperta"
                filtri.append({"id": q["id"], "valore": f[campo], "risolto": r, "via": _come_risolve(corpus, str(f[campo])),
                               "esito_domanda": q["esito"], "ok": (r is not None) == atteso_coperto})
    varianti_file = CAMPIONI / "varianti_nomi.yaml"
    varianti = yaml.safe_load(varianti_file.read_text(encoding="utf-8")) if varianti_file.exists() else []
    righe = []
    for v in varianti:
        r = corpus.risolvi(v["variante"])
        righe.append({**v, "risolto": r, "via": _come_risolve(corpus, v["variante"]), "ok": r == v.get("atteso"),
                      "suggerimenti": corpus.suggerisci(v["variante"]) if r is None else []})
    return {"localita_corpus": len(corpus.localita), "localita_nel_set": len(attese), "mancanti": mancanti,
            "filtri_del_set": filtri, "varianti": righe}


# ---------------------------------------------------------------- M4 al_coperto e mesi (campioni etichettati)

def _scrivi_se_assente(percorso: Path, intestazione: str, voci: list[dict]) -> bool:
    if percorso.exists():
        return False
    percorso.parent.mkdir(parents=True, exist_ok=True)
    corpo = yaml.safe_dump(voci, allow_unicode=True, sort_keys=False, width=110)
    percorso.write_text(intestazione + corpo, encoding="utf-8")
    return True


def crea_campioni(corpus: Corpus, chunks: list[Chunk]) -> list[str]:
    rnd = random.Random(SEME)
    schede = [c for c in chunks if c.tipo == "scheda"]
    gruppi = {
        "sì dal tipo": [c for c in schede if c.al_coperto == "sì" and _tipo_scheda(corpus, c) in {"eat", "drink", "sleep", "buy"}],
        "sì dal nome": [c for c in schede if c.al_coperto == "sì" and _tipo_scheda(corpus, c) not in {"eat", "drink", "sleep", "buy"}],
        "no": [c for c in schede if c.al_coperto == "no"],
        "non so": [c for c in schede if c.al_coperto == "non so"],
    }
    quote = {"sì dal tipo": 8, "sì dal nome": 9, "no": 16, "non so": 17}
    voci = []
    for g, quanti in quote.items():
        for c in rnd.sample(gruppi[g], min(quanti, len(gruppi[g]))):
            voci.append({"id": c.id, "nome": c.nome, "sezione": c.sezione, "gruppo": g, "predetto": c.al_coperto,
                         "testo": _SPAZI.sub(" ", c.testo.split("\n", 1)[-1])[:300], "atteso": None, "nota": None})
    creati = []
    if _scrivi_se_assente(CAMPIONI / "campione_al_coperto.yaml",
                          "# Campione per al_coperto (seme %d). atteso: sì | no | ambiguo (luogo misto o non deducibile).\n"
                          "# Stratificato sul valore predetto: la precisione si legge per classe.\n" % SEME, voci):
        creati.append("campione_al_coperto.yaml")

    eventi = [c for c in chunks if c.sezione == SEZIONE_EVENTI]
    regionali = [c for c in eventi if c.fonte_pagina == PAGINA_REGIONALE]
    locali = [c for c in eventi if c.fonte_pagina != PAGINA_REGIONALE]
    voci = []
    for origine, lista, quanti in (("regionale", regionali, 15), ("locale", locali, 15)):
        for c in rnd.sample(lista, min(quanti, len(lista))):
            v = {"id": c.id, "origine": origine, "tipo": c.tipo,
                 "testo": _SPAZI.sub(" ", c.testo.split("\n", 1)[-1])[:400], "mesi_predetti": c.mesi, "mesi_attesi": None}
            if origine == "regionale":
                v["localita_predetta"] = c.localita if c.localita != PAGINA_REGIONALE else None
                v["localita_attesa"] = None
            v["nota"] = None
            voci.append(v)
    if _scrivi_se_assente(CAMPIONI / "campione_eventi.yaml",
                          "# Campione eventi (seme %d). mesi_attesi: lista di mesi 1-12 ([] se il testo non ne indica).\n"
                          "# localita_attesa (solo regionali): localita' del corpus dove si svolge, null se nessuna del corpus.\n"
                          % SEME, voci):
        creati.append("campione_eventi.yaml")
    return creati


_TIPI: dict[tuple[str, str], str] = {}


def _tipo_scheda(corpus: Corpus, c: Chunk) -> str:
    """Tipo del template (see, eat...) riletto dalla pagina: il chunk non lo conserva."""
    if not _TIPI:
        for titolo, p in corpus.pagine.items():
            for b in analizza_pagina(p.testo):
                for s in b.schede:
                    _TIPI.setdefault((titolo, normalizza(s.nome)), s.tipo)
    return _TIPI.get((c.localita, normalizza(c.nome or "")), "?")


def _aggiorna_predizioni(voci: list[dict], chunks: list[Chunk], eventi: bool) -> int:
    """Rimette nelle voci i valori prodotti dal codice ATTUALE (per id): le etichette restano, le predizioni no.
    Restituisce quante voci non hanno piu' un chunk con quell'id (restano con la predizione salvata)."""
    per_id = {c.id: c for c in chunks}
    mancanti = 0
    for v in voci:
        c = per_id.get(v["id"])
        if c is None:
            mancanti += 1
        elif eventi:
            v["mesi_predetti"] = c.mesi
            if "localita_predetta" in v:
                v["localita_predetta"] = c.localita if c.localita != PAGINA_REGIONALE else None
        else:
            v["predetto"] = c.al_coperto
    return mancanti


def misura_campioni(chunks: list[Chunk]) -> dict:
    out = {}
    f = CAMPIONI / "campione_al_coperto.yaml"
    voci = yaml.safe_load(f.read_text(encoding="utf-8")) if f.exists() else []
    out["id_non_trovati"] = _aggiorna_predizioni(voci, chunks, eventi=False)
    etichettate = [v for v in voci if v.get("atteso")]
    if etichettate:
        per_classe = defaultdict(Counter)
        for v in etichettate:
            per_classe[v["predetto"]][v["atteso"]] += 1
        out["al_coperto"] = {
            "etichettate": len(etichettate), "su": len(voci),
            "matrice": {k: dict(v) for k, v in per_classe.items()},
            "precisione": {k: round(v[k] / sum(v.values()), 3) for k, v in per_classe.items() if k != "non so"},
            "errori": [v for v in etichettate if v["predetto"] != "non so" and v["atteso"] != v["predetto"]],
        }
    f = CAMPIONI / "campione_eventi.yaml"
    voci = yaml.safe_load(f.read_text(encoding="utf-8")) if f.exists() else []
    out["id_non_trovati"] += _aggiorna_predizioni(voci, chunks, eventi=True)
    etichettate = [v for v in voci if v.get("mesi_attesi") is not None]
    if etichettate:
        esatti = sum(set(v["mesi_predetti"]) == set(v["mesi_attesi"]) for v in etichettate)
        tp = sum(len(set(v["mesi_predetti"]) & set(v["mesi_attesi"])) for v in etichettate)
        fp = sum(len(set(v["mesi_predetti"]) - set(v["mesi_attesi"])) for v in etichettate)
        fn = sum(len(set(v["mesi_attesi"]) - set(v["mesi_predetti"])) for v in etichettate)
        reg = [v for v in etichettate if v["origine"] == "regionale" and "localita_attesa" in v]
        out["mesi"] = {
            "etichettati": len(etichettate), "insieme_esatto": esatti,
            "precisione_mesi": round(tp / (tp + fp), 3) if tp + fp else None,
            "recall_mesi": round(tp / (tp + fn), 3) if tp + fn else None,
            "errori": [v for v in etichettate if set(v["mesi_predetti"]) != set(v["mesi_attesi"])],
        }
        if reg:
            out["localita_eventi"] = {
                "etichettati": len(reg), "corretti": sum(v["localita_predetta"] == v["localita_attesa"] for v in reg),
                "errori": [v for v in reg if v["localita_predetta"] != v["localita_attesa"]],
            }
    return out


# ---------------------------------------------------------------- M5 passaggi attesi interi dopo il chunking

def _norm(t: str) -> str:
    return _SPAZI.sub(" ", t).strip()


def _frasi_con(corpus: Corpus, localita: str, sezione: str | None, frase: str) -> list[str]:
    """Frasi (testo pulito della pagina) che contengono `frase`: l'unita' che il chunking dovrebbe tenere intera."""
    pagina = corpus.pagine.get(localita)
    if pagina is None:
        return []
    trovate = []
    for b in analizza_pagina(pagina.testo):
        if sezione and b.sezione != sezione:
            continue
        for par in re.split(r"\n\s*\n", b.testo):
            for riga in par.splitlines():  # le voci di un elenco puntato sono unita' separate
                for f in _FRASI.split(_PUNTO.sub("", riga)):
                    if frase in f:
                        trovate.append(_norm(f))
    return trovate


def indice_per_localita(chunks: list[Chunk]) -> dict[str, list[Chunk]]:
    indice = defaultdict(list)
    for c in chunks:
        # anche la pagina di origine: gli eventi regionali attribuiti a un paese restano passaggi della regionale
        for l in {c.localita, c.fonte_pagina, *c.citata_in}:
            indice[l].append(c)
    return indice


def chunk_corrispondenti(indice: dict[str, list[Chunk]], a: dict) -> list[Chunk]:
    """Chunk che corrispondono a un passaggio atteso (localita', sezione, sottosezione, scheda | contiene)."""
    candidati = [c for c in indice[a["localita"]]
                 if ("sezione" not in a or c.sezione == a["sezione"])
                 and ("sottosezione" not in a or c.sottosezione == a["sottosezione"])]
    if "scheda" in a:
        return [c for c in candidati if c.tipo == "scheda" and c.nome and normalizza(c.nome) == normalizza(a["scheda"])]
    if "contiene" in a:
        return [c for c in candidati if a["contiene"] in c.testo]
    return candidati


def misura_attesi(corpus: Corpus, chunks: list[Chunk], domande: list[dict]) -> dict:
    indice = indice_per_localita(chunks)
    esiti = Counter()
    dettagli = []
    for q in domande:
        for a in q.get("attesi") or []:
            if "localita" not in a:
                continue
            con = chunk_corrispondenti(indice, a)
            if "scheda" in a:
                esito = "intero" if con else "perso"
            elif "contiene" in a:
                frasi = _frasi_con(corpus, a["localita"], a.get("sezione"), a["contiene"])
                if not con:
                    esito = "perso"
                elif not frasi or any(any(f in _norm(c.testo) for f in frasi) for c in con):
                    esito = "intero"
                else:
                    esito = "spezzato"
            else:
                esito = "intero" if con else "perso"
            esiti[esito] += 1
            if esito != "intero":
                dettagli.append({"domanda": q["id"], "atteso": a, "esito": esito})
    return {"esiti": dict(esiti), "non_interi": dettagli}


def statistiche_chunk(chunks: list[Chunk]) -> dict:
    testo = [c for c in chunks if c.tipo == "testo"]
    schede = [c for c in chunks if c.tipo == "scheda"]
    corpo = lambda c: c.testo.split("\n", 1)[-1]
    return {"totali": len(chunks), "schede": len(schede), "testo": len(testo),
            "parole_testo": quantili([parole(corpo(c)) for c in testo]),
            "parole_schede": quantili([parole(corpo(c)) for c in schede]),
            "testo_sotto_20_parole": sum(parole(corpo(c)) < 20 for c in testo)}


# ---------------------------------------------------------------- M6 doppioni dopo il dedup

def misura_dedup(prima: list[Chunk], dopo: list[Chunk]) -> dict:
    schede = [c for c in dopo if c.tipo == "scheda" and c.nome and c.lat is not None and not c.coordinate_approssimative]
    esatti, simili, stesso_nome_vicini = [], [], []
    for i, a in enumerate(schede):
        na = normalizza(a.nome)
        for b in schede[i + 1:]:
            d = distanza_km((a.lat, a.lon), (b.lat, b.lon))
            if d > 0.5:
                continue
            nb = normalizza(b.nome)
            if na == nb:
                (esatti if d <= SOGLIA_KM else stesso_nome_vicini).append((a, b, d))
            elif d <= SOGLIA_KM and difflib.SequenceMatcher(None, na, nb).ratio() >= SOGLIA_SIMILI:
                simili.append((a, b, d))
    testi = Counter(_norm(c.testo.split("\n", 1)[-1]) for c in dopo)
    riga = lambda t: {"a": f"{t[0].nome} ({t[0].localita})", "b": f"{t[1].nome} ({t[1].localita})", "km": round(t[2], 3)}
    return {
        "schede_prima": sum(c.tipo == "scheda" for c in prima), "schede_dopo": sum(c.tipo == "scheda" for c in dopo),
        "doppioni_esatti_rimasti": [riga(t) for t in esatti],
        "quasi_doppioni_nome_simile": [riga(t) for t in simili],
        "stesso_nome_100_500_m": [riga(t) for t in stesso_nome_vicini],
        "corpi_identici": sum(k - 1 for k in testi.values() if k > 1),
        "esempi_corpi_identici": [t[:120] for t, k in testi.most_common(5) if k > 1],
    }


# ---------------------------------------------------------------- report

def report(m: dict) -> str:
    r = ["# Misure di qualità dei Task 1–6", "",
         f"Generato da `valutazione/misure_pipeline.py` il {time.strftime('%Y-%m-%d %H:%M')}. "
         "Token = parole (contatore provvisorio fino al Task 7).", ""]
    d = m["dump"]
    r += ["## 1. Dump (Task 1)", "",
          f"- sha256 uguale a quello in `config.py`: **{'sì' if d['sha256_ok'] else 'NO'}**",
          f"- pagine ns0: {d['pagine_ns0']} = {d['articoli']} articoli + {d['redirect']} redirect; "
          f"articoli vuoti: {d['articoli_vuoti']}; titoli duplicati: {d['titoli_duplicati']}",
          f"- lettura in streaming: {d['secondi_lettura']} s", ""]
    s = m["schede"]
    r += ["## 2. Schede e pulizia (Task 2)", "",
          f"- schede nel wikitext grezzo delle pagine del corpus: {s['schede_nel_grezzo']}; estratte dal parser: "
          f"**{s['schede_estratte']}** ({len(s['pagine_con_differenze'])} pagine con differenze)"]
    for x in s["pagine_con_differenze"][:20]:
        r.append(f"  - {x['pagina']}: grezzo {x['nel_grezzo']}, estratte {x['estratte']}")
    r += [f"- coordinate `lat` scritte nelle schede: {s['lat_scritte']}, lette come numero: **{s['lat_lette']}**"]
    for x in s["lat_non_lette_esempi"]:
        r.append(f"  - non letta: {x['pagina']}: `{x['valore']}`")
    r += [f"- chunk (base {BASE[0]}/{BASE[1]}, dopo il dedup) con residui di markup, su {s['chunk_totali']}:"]
    for k, v in s["chunk_con_residui"].items():
        r.append(f"  - {k}: {v}")
        for e in s["esempi_residui"][k][:3]:
            r.append(f"    - `{e['id']}`: «{e['estratto']}»")
    r.append("")
    l = m["localita"]
    r += ["## 3. Località (Task 3)", "",
          f"- località nel corpus: {l['localita_corpus']}; località citate nei passaggi del set: {l['localita_nel_set']}, "
          f"mancanti nel corpus: **{len(l['mancanti'])}** {l['mancanti'] or ''}",
          "- filtri `localita`/`vicino_a` del set (ok = risolta se la domanda si aspetta una località coperta, "
          "non risolta se si aspetta `localita_non_coperta`):", "",
          "| domanda | valore | risolto | via | esito atteso | ok |", "|---|---|---|---|---|---|"]
    for f in l["filtri_del_set"]:
        r.append(f"| {f['id']} | {f['valore']} | {f['risolto']} | {f['via']} | {f['esito_domanda']} | {'✓' if f['ok'] else '✗'} |")
    if l["varianti"]:
        ok = sum(v["ok"] for v in l["varianti"])
        r += ["", f"- varianti dei nomi (`campioni/varianti_nomi.yaml`): **{ok}/{len(l['varianti'])}** corrette", "",
              "| variante | atteso | risolto | via | ok | suggerimenti |", "|---|---|---|---|---|---|"]
        for v in l["varianti"]:
            r.append(f"| {v['variante']} | {v.get('atteso')} | {v['risolto']} | {v['via']} | {'✓' if v['ok'] else '✗'} | "
                     f"{', '.join(v['suggerimenti'])} |")
    r.append("")
    r += ["## 4. al_coperto e mesi (Task 4) — campioni etichettati a mano", ""]
    c = m["campioni"]
    r.append(f"Predizioni ricalcolate dal codice attuale; voci senza chunk con lo stesso id: {c.get('id_non_trovati', 0)}.")
    if "al_coperto" not in c and "mesi" not in c:
        r.append("Campioni non ancora etichettati (`valutazione/campioni/`).")
    if "al_coperto" in c:
        a = c["al_coperto"]
        r += [f"- al_coperto: {a['etichettate']}/{a['su']} etichettate; precisione per classe predetta: {a['precisione']}",
              f"- matrice predetto → atteso: {a['matrice']}"]
        for e in a["errori"]:
            r.append(f"  - errore: {e['nome']} ({e['id']}): predetto {e['predetto']}, atteso {e['atteso']}")
    if "mesi" in c:
        a = c["mesi"]
        r += [f"- mesi: {a['etichettati']} eventi; insieme esatto {a['insieme_esatto']}; "
              f"precisione {a['precisione_mesi']}, recall {a['recall_mesi']}"]
        for e in a["errori"]:
            r.append(f"  - `{e['id']}`: predetti {e['mesi_predetti']}, attesi {e['mesi_attesi']}")
    if "localita_eventi" in c:
        a = c["localita_eventi"]
        r.append(f"- località degli eventi regionali: {a['corretti']}/{a['etichettati']} corrette")
        for e in a["errori"]:
            r.append(f"  - `{e['id']}`: predetta {e['localita_predetta']}, attesa {e['localita_attesa']}")
    r.append("")
    r += ["## 5. Chunking (Task 5): passaggi attesi rimasti interi", "",
          "Scheda: esiste un chunk-scheda con quel nome nella località (o in `citata_in`) e sezione. "
          "Frase (`contiene`): la frase che la contiene sta intera in un chunk della località e sezione.", "",
          "| token | overlap | chunk | testo | mediana parole testo | p95 | interi | spezzati | persi |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k, v in m["chunking"].items():
        st, es = v["statistiche"], v["attesi"]["esiti"]
        r.append(f"| {v['token']} | {v['overlap']} | {st['totali']} | {st['testo']} | {st['parole_testo'].get('mediana')} | "
                 f"{st['parole_testo'].get('p95')} | {es.get('intero', 0)} | {es.get('spezzato', 0)} | {es.get('perso', 0)} |")
    for k, v in m["chunking"].items():
        for x in v["attesi"]["non_interi"]:
            r.append(f"- {k}: {x['domanda']} {x['esito']}: {x['atteso']}")
    r.append("")
    dd = m["dedup"]
    r += ["## 6. Dedup (Task 6)", "",
          f"- schede prima/dopo: {dd['schede_prima']} → {dd['schede_dopo']}",
          f"- doppioni esatti rimasti (stesso nome, ≤{int(SOGLIA_KM * 1000)} m): **{len(dd['doppioni_esatti_rimasti'])}**",
          f"- quasi doppioni (nome simile ≥{SOGLIA_SIMILI}, ≤{int(SOGLIA_KM * 1000)} m): **{len(dd['quasi_doppioni_nome_simile'])}**"]
    for x in dd["quasi_doppioni_nome_simile"][:40]:
        r.append(f"  - {x['a']} ~ {x['b']} ({x['km']} km)")
    r.append(f"- stesso nome a 100–500 m (appena oltre la soglia): **{len(dd['stesso_nome_100_500_m'])}**")
    for x in dd["stesso_nome_100_500_m"][:40]:
        r.append(f"  - {x['a']} ~ {x['b']} ({x['km']} km)")
    r.append(f"- chunk con corpo identico a un altro: {dd['corpi_identici']}")
    for e in dd["esempi_corpi_identici"]:
        r.append(f"  - «{e}»")
    r.append("")
    r.append(f"Tempo totale: {m['secondi_totali']} s.")
    return "\n".join(r) + "\n"


def main() -> None:
    t0 = time.perf_counter()
    pagine = list(leggi_pagine(DUMP))
    m = {"dump": misura_dump(pagine, time.perf_counter() - t0)}
    corpus = costruisci_corpus(pagine)
    comuni = carica_comuni()
    domande = yaml.safe_load(DOMANDE.read_text(encoding="utf-8"))
    contatore = parole
    m["chunking"] = {}
    base_prima = base_dopo = None
    for token, overlap in DIMENSIONI:
        prima = chunk_corpus(corpus, contatore, ParametriChunk(token, overlap), comuni)
        dopo = deduplica(prima, corpus)
        m["chunking"][f"{token}/{overlap}"] = {"token": token, "overlap": overlap,
                                              "statistiche": statistiche_chunk(dopo),
                                              "attesi": misura_attesi(corpus, dopo, domande)}
        if (token, overlap) == BASE:
            base_prima, base_dopo = prima, dopo
        print(f"chunking {token}/{overlap}: {len(dopo)} chunk", file=sys.stderr)
    m["schede"] = misura_schede(corpus, base_dopo)
    m["localita"] = misura_localita(corpus, domande)
    m["campioni_creati"] = crea_campioni(corpus, base_dopo)
    m["campioni"] = misura_campioni(base_dopo)
    m["dedup"] = misura_dedup(base_prima, base_dopo)
    m["secondi_totali"] = round(time.perf_counter() - t0, 1)
    RISULTATI.mkdir(parents=True, exist_ok=True)
    (RISULTATI / "misure_pipeline.json").write_text(json.dumps(m, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    (RISULTATI / "misure_pipeline.md").write_text(report(m), encoding="utf-8")
    print(f"scritto {RISULTATI / 'misure_pipeline.md'} in {m['secondi_totali']} s; campioni creati: {m['campioni_creati']}",
          file=sys.stderr)


if __name__ == "__main__":
    main()

"""Chunking: una scheda = un chunk; il testo libero si taglia per paragrafo e poi per frase, con overlap.

Ordine e id (deterministici): `chunk_corpus` percorre le pagine nell'ordine del corpus (= ordine del dump); i
chunk della pagina regionale attribuiti a una localita' vengono messi in coda a tutti gli altri, nell'ordine
della pagina regionale. `assegna_id` numera da 1 in ordine di lista per (localita', sezione): gli eventi
regionali di una localita' seguono quindi i chunk "Eventi e feste" della sua pagina.
"""
import json
import re
from collections import defaultdict
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Literal

from rag_fvg.arricchimento import classifica_al_coperto, dividi_eventi_regionali, estrai_mesi
from rag_fvg.corpus import PAGINA_REGIONALE, URL_BASE, Corpus
from rag_fvg.geo import Comune, carica_comuni
from rag_fvg.wikitext import Blocco, Scheda, analizza_pagina

SEZIONE_EVENTI = "Eventi e feste"
CAMPI_TESTO_SCHEDA = ("nome", "alt", "descrizione", "indirizzo", "orari", "prezzo")
ETICHETTE_SCHEDA = {"indirizzo": "Indirizzo", "orari": "Orari", "prezzo": "Prezzo"}
CAMPI_INFO = ("orari", "prezzo", "tel", "email", "sito", "indirizzo")

_PARAGRAFI = re.compile(r"\n\s*\n")
_FRASI = re.compile(r"(?<=[.!?])\s+")
_PUNTO_ELENCO = re.compile(r"^\s*\*+\s*")


@dataclass
class Chunk:
    id: str
    tipo: Literal["scheda", "testo"]
    localita: str
    localita_madre: str | None
    sezione: str
    sottosezione: str | None
    url: str
    testo: str
    nome: str | None
    lat: float | None
    lon: float | None
    coordinate_approssimative: bool
    mesi: list[int] = field(default_factory=list)
    al_coperto: str | None = None
    info: dict[str, str] = field(default_factory=dict)
    citata_in: list[str] = field(default_factory=list)
    fonte_pagina: str = ""
    luoghi_citati: list[str] = field(default_factory=list)

    def payload(self) -> dict:
        return asdict(self)


def salva_chunk(chunks: list[Chunk], percorso: Path) -> None:
    """JSON Lines UTF-8, un `Chunk.payload()` per riga, nell'ordine della lista."""
    percorso = Path(percorso)
    tmp = percorso.with_name(percorso.name + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        for c in chunks:
            f.write(json.dumps(c.payload(), ensure_ascii=False) + "\n")
    tmp.replace(percorso)


def carica_chunk(percorso: Path) -> list[Chunk]:
    """Inverso di `salva_chunk`."""
    with Path(percorso).open(encoding="utf-8") as f:
        return [Chunk(**json.loads(riga)) for riga in f if riga.strip()]


@dataclass(frozen=True)
class ParametriChunk:
    token: int = 250
    overlap: float = 0.15


def _intestazione(localita: str, sezione: str, sottosezione: str | None) -> str:
    return " › ".join([localita, sezione] + ([sottosezione] if sottosezione else []))


def _spezza_parole(frase: str, limite: int, contatore: Callable[[str], int]) -> list[str]:
    """Ultima risorsa per una frase sola piu' lunga del limite: pezzi di parole."""
    pezzi: list[str] = []
    corrente: list[str] = []
    for parola in frase.split():
        if corrente and contatore(" ".join(corrente + [parola])) > limite:
            pezzi.append(" ".join(corrente))
            corrente = []
        corrente.append(parola)
    if corrente:
        pezzi.append(" ".join(corrente))
    return pezzi


def _unita(testo: str, limite: int, contatore: Callable[[str], int]) -> list[tuple[str, bool]]:
    """(testo, fine_paragrafo): paragrafi interi, o frasi se il paragrafo supera il limite."""
    unita: list[tuple[str, bool]] = []
    for par in (p.strip() for p in _PARAGRAFI.split(testo)):
        if not par:
            continue
        if contatore(par) <= limite:
            unita.append((par, True))
            continue
        pezzi: list[str] = []
        for frase in (f.strip() for f in _FRASI.split(par) if f.strip()):
            pezzi.extend([frase] if contatore(frase) <= limite else _spezza_parole(frase, limite, contatore))
        unita.extend((p, False) for p in pezzi)
        unita[-1] = (unita[-1][0], True)
    return unita


def _unisci(unita: list[tuple[str, bool]]) -> str:
    out = ""
    for i, (t, fine) in enumerate(unita):
        out += t + (("\n\n" if fine else " ") if i < len(unita) - 1 else "")
    return out


def _coda(testo: str, fine: bool, obiettivo: float, tetto: float, contatore: Callable[[str], int]):
    """Ultime frasi intere di un'unita' troppo lunga per essere ripetuta tutta: coprono `obiettivo` se possibile, mai
    oltre `tetto`. Una frase che non ci sta non si riprende a pezzi: il passaggio inizierebbe a meta' frase."""
    pezzi = [f.strip() for f in _FRASI.split(testo) if f.strip()]
    scelti: list[str] = []
    for frase in reversed(pezzi):
        corrente = contatore(" ".join(scelti)) if scelti else 0
        if corrente + contatore(frase) <= tetto:
            scelti.insert(0, frase)
        else:
            break
        if contatore(" ".join(scelti)) >= obiettivo:
            break
    return [(t, False) for t in scelti[:-1]] + [(scelti[-1], fine)] if scelti else []


def _corpi_testo(testo: str, p: ParametriChunk, contatore: Callable[[str], int]) -> list[str]:
    """Corpi dei chunk di testo libero: accumulo fino a `token`; il successivo riparte dalla coda del
    precedente (ultime unita', o ultime frasi intere di un'unita' lunga) che copre circa `overlap * token`
    e al massimo il doppio, senza mai ripetere tutto il chunk; nessuna ripetizione se l'ultima frase e' troppo lunga."""
    unita = _unita(testo, p.token, contatore)
    tok = [contatore(t) for t, _ in unita]
    corpi: list[str] = []
    i = 0
    riporto: list[tuple[str, bool, int]] = []  # (testo, fine_paragrafo, token) da ripetere in testa al successivo
    while i < len(unita):
        while riporto and sum(r[2] for r in riporto) + tok[i] > p.token:
            riporto.pop(0)
        corrente = [(t, f) for t, f, _ in riporto]
        totale = sum(r[2] for r in riporto)
        nuove = 0
        while i < len(unita) and (nuove == 0 or totale + tok[i] <= p.token):
            corrente.append(unita[i])
            totale += tok[i]
            i += 1
            nuove += 1
        corpi.append(_unisci(corrente))
        riporto = []
        if p.overlap <= 0:
            continue
        tetto = min(2 * p.overlap * p.token, totale - 1)  # mai ripetere tutto il chunk
        obiettivo = min(p.overlap * p.token, tetto)
        if tetto <= 0:
            continue
        somma = 0
        for t, f in reversed(corrente):
            k = contatore(t)
            if somma + k <= tetto:
                riporto.insert(0, (t, f, k))
                somma += k
                if somma >= obiettivo:
                    break
            else:
                for tt, ff in reversed(_coda(t, f, obiettivo - somma, tetto - somma, contatore)):
                    riporto.insert(0, (tt, ff, contatore(tt)))
                break
    return corpi


def _mesi_per_riga(testo: str) -> list[int]:
    """Unione dei mesi di ogni riga: la regola "stagione ignorata se c'e' un mese" vale dentro la riga (un evento
    dell'elenco), non per tutto il chunk ("Sagre estive" non sparisce perche' un'altra riga dice "dicembre")."""
    return sorted({m for riga in testo.splitlines() for m in estrai_mesi(riga)})


def _testo_scheda(s: Scheda) -> str:
    righe = []
    for campo in CAMPI_TESTO_SCHEDA:
        v = (s.nome if campo == "nome" else s.campi.get(campo, "")).strip()
        if v:
            righe.append(f"{ETICHETTE_SCHEDA[campo]}: {v}" if campo in ETICHETTE_SCHEDA else v)
    return "\n".join(righe)


def _chunk_scheda(s: Scheda, blocco: Blocco, base: dict, coord_pagina: tuple[float | None, float | None]) -> Chunk:
    corpo = _testo_scheda(s)
    if s.lat is not None and s.lon is not None:
        lat, lon, approssimate = s.lat, s.lon, False
    else:
        (lat, lon), approssimate = coord_pagina, coord_pagina[0] is not None
    mesi = []
    if blocco.sezione == SEZIONE_EVENTI:
        mesi = estrai_mesi(s.campi.get("orari", "")) or estrai_mesi(corpo)
    return Chunk(
        **base, tipo="scheda", sezione=blocco.sezione, sottosezione=blocco.sottosezione,
        testo=f"{_intestazione(base['localita'], blocco.sezione, blocco.sottosezione)}\n{corpo}",
        nome=s.nome or None, lat=lat, lon=lon, coordinate_approssimative=approssimate, mesi=mesi,
        al_coperto=classifica_al_coperto(s), info={k: s.campi[k] for k in CAMPI_INFO if s.campi.get(k)},
    )


def _chunk_evento(ev, blocco: Blocco, titolo: str, corpus: Corpus, coord_pagina) -> Chunk:
    """Evento della pagina regionale: della localita' se attribuito; altrimenti resta della pagina regionale
    (con le coordinate del comune citato, se note, altrimenti quelle della pagina)."""
    if ev.localita is not None:
        loc = corpus.localita[ev.localita]
        localita, madre, lat, lon = loc.nome, loc.madre, loc.lat, loc.lon
        approssimate = lat is not None
    elif ev.lat is not None:
        localita, madre, lat, lon, approssimate = titolo, None, ev.lat, ev.lon, False
    else:
        localita, madre, (lat, lon) = titolo, None, coord_pagina
        approssimate = lat is not None
    corpo = ev.testo + (f"\n{ev.dettaglio_posizione}" if ev.dettaglio_posizione else "")
    return Chunk(
        id="", tipo="testo", localita=localita, localita_madre=madre, sezione=blocco.sezione,
        sottosezione=blocco.sottosezione, url=corpus.localita[titolo].url,
        testo=f"{_intestazione(localita, blocco.sezione, blocco.sottosezione)}\n{corpo}",
        nome=None, lat=lat, lon=lon, coordinate_approssimative=approssimate, mesi=list(ev.mesi),
        fonte_pagina=titolo, luoghi_citati=list(ev.luoghi_citati),
    )


def chunk_pagina(
    titolo: str, blocchi: list[Blocco], corpus: Corpus, contatore: Callable[[str], int],
    parametri: ParametriChunk = ParametriChunk(), comuni: dict[str, Comune] | None = None,
) -> list[Chunk]:
    """Chunk di una pagina, in ordine di documento (per blocco: prima le schede, poi il testo libero).

    Nella pagina regionale la sezione "Eventi e feste" e' divisa in eventi (Task 4): un chunk per evento. Gli
    id restano vuoti: li assegna `assegna_id`."""
    loc = corpus.localita[titolo]
    coord_pagina = (loc.lat, loc.lon)
    base = dict(
        id="", localita=titolo, localita_madre=loc.madre, url=loc.url or URL_BASE + titolo.replace(" ", "_"),
        fonte_pagina=titolo,
    )
    chunks: list[Chunk] = []
    for blocco in blocchi:
        for s in blocco.schede:
            chunks.append(_chunk_scheda(s, blocco, base, coord_pagina))
        testo = blocco.testo
        if titolo == PAGINA_REGIONALE and blocco.sezione == SEZIONE_EVENTI:
            for ev in dividi_eventi_regionali(blocco, corpus, comuni):
                chunks.append(_chunk_evento(ev, blocco, titolo, corpus, coord_pagina))
            testo = "\n".join(r for r in blocco.testo.splitlines() if not _PUNTO_ELENCO.match(r))
        if not testo.strip():
            continue
        intest = _intestazione(titolo, blocco.sezione, blocco.sottosezione)
        for corpo in _corpi_testo(testo, parametri, contatore):
            chunks.append(Chunk(
                **base, tipo="testo", sezione=blocco.sezione, sottosezione=blocco.sottosezione,
                testo=f"{intest}\n{corpo}", nome=None, lat=coord_pagina[0], lon=coord_pagina[1],
                coordinate_approssimative=coord_pagina[0] is not None,
                mesi=_mesi_per_riga(corpo) if blocco.sezione == SEZIONE_EVENTI else [],
            ))
    return chunks


def assegna_id(chunks: list[Chunk]) -> list[Chunk]:
    """`<Localita>#<Sezione>#<n>` (spazi -> `_`), n da 1 in ordine di lista per (localita', sezione)."""
    contatori: dict[tuple[str, str], int] = defaultdict(int)
    nuovi = []
    for c in chunks:
        contatori[(c.localita, c.sezione)] += 1
        n = contatori[(c.localita, c.sezione)]
        nuovi.append(replace(c, id=f"{c.localita}#{c.sezione}#{n}".replace(" ", "_")))
    return nuovi


def chunk_corpus(
    corpus: Corpus, contatore: Callable[[str], int], parametri: ParametriChunk = ParametriChunk(),
    comuni: dict[str, Comune] | None = None,
) -> list[Chunk]:
    """Tutti i chunk del corpus con id, senza dedup delle schede (Task 6). `comuni`: default `carica_comuni()`."""
    if comuni is None:
        comuni = carica_comuni()
    chunks: list[Chunk] = []
    attribuiti: list[Chunk] = []  # eventi regionali di una localita': in coda, dopo i chunk della sua pagina
    for titolo, pagina in corpus.pagine.items():
        for c in chunk_pagina(titolo, analizza_pagina(pagina.testo), corpus, contatore, parametri, comuni):
            regionale_attribuito = c.fonte_pagina == PAGINA_REGIONALE and c.localita != PAGINA_REGIONALE
            (attribuiti if regionale_attribuito else chunks).append(c)
    return assegna_id(chunks + attribuiti)

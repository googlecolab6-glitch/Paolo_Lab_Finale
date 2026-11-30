"""Parsing del wikitext di Wikivoyage: sezioni, schede (listing) e pulizia del testo."""
import html
import re
from dataclasses import dataclass, field

TIPI_SCHEDA = {"see", "do", "eat", "drink", "sleep", "buy", "go", "listing"}

_COMMENTI = re.compile(r"<!--.*?-->", re.DOTALL)
_TAG_CON_CONTENUTO = re.compile(
    r"<(gallery|ref|references|imagemap|timeline)\b[^>]*?(?:/>|>.*?</\1\s*>)", re.DOTALL | re.IGNORECASE
)
_TAG = re.compile(r"</?[A-Za-z][^>]*>")
_TABELLE = re.compile(r"\{\|.*?\|\}", re.DOTALL)
_LINK = re.compile(r"\[\[(?:[^\[\]|]*\|)*([^\[\]|]*)\]\]")
_LINK_ESTERNO = re.compile(r"\[(?:https?:)?//\S+(?:\s+([^\]]*))?\]")
_TITOLO = re.compile(r"^(={2,})[ \t]*(.*?)[ \t]*\1[ \t]*$", re.MULTILINE)
_LINK_FILE = re.compile(r"\[\[\s*(?:file|immagine|image|categoria|category)\s*:", re.IGNORECASE)
_NUMERO = re.compile(r"[-+]?\d+(?:\.\d+)?")
_SESSAGESIMALE = re.compile(
    r"(\d+)\s*°\s*(?:(\d+(?:[.,]\d+)?)\s*[′']\s*)?(?:(\d+(?:[.,]\d+)?)\s*(?:″|\"|'')\s*)?([NSEWO])?", re.IGNORECASE
)


@dataclass(frozen=True)
class Scheda:
    tipo: str
    nome: str
    campi: dict[str, str] = field(default_factory=dict)
    lat: float | None = None
    lon: float | None = None


@dataclass(frozen=True)
class Blocco:
    sezione: str
    sottosezione: str | None
    testo: str
    schede: list[Scheda]


def numero(s: str) -> float | None:
    """Converte una stringa in numero (virgola decimale, o gradi°primi′secondi″); vuoto o non numerico -> None."""
    s = (s or "").strip()
    m = _SESSAGESIMALE.fullmatch(s)
    if m:
        gradi, primi, secondi, emisfero = m.groups()
        valore = (
            float(gradi)
            + float((primi or "0").replace(",", ".")) / 60
            + float((secondi or "0").replace(",", ".")) / 3600
        )
        return -valore if emisfero and emisfero.upper() in ("S", "W", "O") else valore
    s = s.replace(",", ".")
    return float(s) if _NUMERO.fullmatch(s) else None


def _fine_blocco(testo: str, inizio: int, apri: str, chiudi: str) -> int | None:
    """Indice dopo il delimitatore di chiusura che pareggia quello aperto in `inizio` (annidamento)."""
    profondita = 0
    i = inizio
    while i < len(testo) - 1:
        due = testo[i:i + 2]
        if due == apri:
            profondita += 1
            i += 2
        elif due == chiudi:
            profondita -= 1
            i += 2
            if profondita == 0:
                return i
        else:
            i += 1
    return None


def _template_primo_livello(testo: str) -> list[tuple[int, int]]:
    """Intervalli (inizio, fine) dei template `{{...}}` non annidati in altri."""
    spans = []
    i = 0
    while True:
        i = testo.find("{{", i)
        if i < 0:
            return spans
        fine = _fine_blocco(testo, i, "{{", "}}")
        if fine is None:
            return spans
        spans.append((i, fine))
        i = fine


def _togli_template(testo: str) -> str:
    out, pos = [], 0
    for a, b in _template_primo_livello(testo):
        out.append(testo[pos:a])
        pos = b
    out.append(testo[pos:])
    return "".join(out)


def _togli_file(testo: str) -> str:
    """Toglie i link File:/Immagine:/Categoria: anche con link annidati nella didascalia."""
    out, pos = [], 0
    while True:
        m = _LINK_FILE.search(testo, pos)
        if m is None:
            out.append(testo[pos:])
            return "".join(out)
        out.append(testo[pos:m.start()])
        fine = _fine_blocco(testo, m.start(), "[[", "]]")
        if fine is None:
            return "".join(out)
        pos = fine


def pulisci(testo: str) -> str:
    """Wikitext -> testo semplice: via commenti, template, immagini, tabelle, tag; link come testo."""
    testo = _COMMENTI.sub("", testo)
    testo = _TAG_CON_CONTENUTO.sub("", testo)
    testo = _togli_template(testo)
    testo = _togli_file(testo)
    testo = _TABELLE.sub("", testo)
    testo = _LINK.sub(r"\1", testo)
    testo = _LINK_ESTERNO.sub(lambda m: m.group(1) or "", testo)
    testo = re.sub(r"<br\s*/?>", " ", testo, flags=re.IGNORECASE)
    testo = _TAG.sub("", testo)
    testo = html.unescape(testo).replace("\xa0", " ")
    testo = testo.replace("'''", "").replace("''", "")
    righe = []
    for riga in testo.split("\n"):
        riga = re.sub(r"[ \t]+", " ", riga).strip()
        if re.fullmatch(r"[*#:;]+", riga):
            continue
        righe.append(riga)
    testo = "\n".join(righe)
    return re.sub(r"\n{3,}", "\n\n", testo).strip()


def _campi_template(template: str) -> tuple[str, dict[str, str]]:
    """Nome e campi grezzi (chiave minuscola) di un template, dividendo sui `|` di primo livello."""
    corpo = template[2:-2]
    parti, corrente, profondita, i = [], [], 0, 0
    while i < len(corpo):
        due = corpo[i:i + 2]
        if due in ("[[", "{{"):
            profondita += 1
            corrente.append(due)
            i += 2
        elif due in ("]]", "}}"):
            profondita -= 1
            corrente.append(due)
            i += 2
        elif corpo[i] == "|" and profondita == 0:
            parti.append("".join(corrente))
            corrente = []
            i += 1
        else:
            corrente.append(corpo[i])
            i += 1
    parti.append("".join(corrente))
    campi = {}
    for p in parti[1:]:
        if "=" in p:
            chiave, valore = p.split("=", 1)
            campi[chiave.strip().lower()] = valore.strip()
    return parti[0].strip(), campi


def _scheda(tipo: str, campi_grezzi: dict[str, str]) -> Scheda:
    campi = {k: pulisci(v) for k, v in campi_grezzi.items()}
    return Scheda(
        tipo=tipo,
        nome=campi.get("nome", ""),
        campi=campi,
        lat=numero(campi_grezzi.get("lat", "")),
        lon=numero(campi_grezzi.get("long", "")),
    )


def _schede_e_testo(corpo: str) -> tuple[str, list[Scheda]]:
    """Separa i template scheda dal resto del corpo di una sezione; il resto viene pulito."""
    schede, resto, pos = [], [], 0
    for a, b in _template_primo_livello(corpo):
        nome, campi = _campi_template(corpo[a:b])
        if nome.lower() in TIPI_SCHEDA:
            schede.append(_scheda(nome.lower(), campi))
            resto.append(corpo[pos:a])
            pos = b
    resto.append(corpo[pos:])
    return pulisci("".join(resto)), schede


def analizza_pagina(testo: str) -> list[Blocco]:
    """Divide la pagina in blocchi (sezione, sottosezione) con testo pulito e schede; scarta i vuoti."""
    testo = _COMMENTI.sub("", testo)
    titoli = list(_TITOLO.finditer(testo))
    tratti = [("Introduzione", None, testo[:titoli[0].start()] if titoli else testo)]
    sezione, sottosezione = "Introduzione", None
    for i, m in enumerate(titoli):
        nome = pulisci(m.group(2))
        if len(m.group(1)) == 2:
            sezione, sottosezione = nome, None
        else:
            sottosezione = nome
        fine = titoli[i + 1].start() if i + 1 < len(titoli) else len(testo)
        tratti.append((sezione, sottosezione, testo[m.end():fine]))
    blocchi = []
    for sez, sotto, corpo in tratti:
        pulito, schede = _schede_e_testo(corpo)
        if pulito or schede:
            blocchi.append(Blocco(sez, sotto, pulito, schede))
    return blocchi


def _template_chiamato(testo: str, prefisso: str) -> dict[str, str]:
    """Campi grezzi del primo template di primo livello il cui nome inizia per `prefisso` ({} se assente)."""
    testo = _COMMENTI.sub("", testo)
    for a, b in _template_primo_livello(testo):
        nome, campi = _campi_template(testo[a:b])
        if nome.lower().startswith(prefisso):
            return campi
    return {}


def coordinate_quickbar(testo: str) -> tuple[float, float] | None:
    """(lat, lon) dal quickbar della pagina, o None se mancano."""
    campi = _template_chiamato(testo, "quickbar")
    lat, lon = numero(campi.get("lat", "")), numero(campi.get("long", ""))
    return (lat, lon) if lat is not None and lon is not None else None


def regioni_dichiarate(testo: str) -> set[str]:
    """Regioni dichiarate nel quickbar (`Regione`) e nel footer (`Regione nazionale*`)."""
    regioni = set()
    for k, v in _template_chiamato(testo, "quickbar").items():
        if k == "regione":
            regioni.add(pulisci(v))
    for k, v in _template_chiamato(testo, "quickfooter").items():
        if k.startswith("regione nazionale"):
            regioni.add(pulisci(v))
    regioni.discard("")
    return regioni


def stati_dichiarati(testo: str) -> set[str]:
    """Stati dichiarati nel quickbar (`Stato`) e nel footer (`Stato`, `Stato2`, ...); non `Stato federato`."""
    stati = set()
    for prefisso in ("quickbar", "quickfooter"):
        for k, v in _template_chiamato(testo, prefisso).items():
            if re.fullmatch(r"stato\d*", k):
                stati.add(pulisci(v))
    stati.discard("")
    return stati


def tipo_quickbar(testo: str) -> str | None:
    """Nome (minuscolo) del template quickbar della pagina, es. "quickbarcity", "quickbarregion"; None se assente."""
    testo = _COMMENTI.sub("", testo)
    for a, b in _template_primo_livello(testo):
        nome = _campi_template(testo[a:b])[0].lower()
        if nome.startswith("quickbar"):
            return nome
    return None

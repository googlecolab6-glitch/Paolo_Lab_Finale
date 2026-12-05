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
_CAMPO_VUOTO = re.compile(r"\s+(?:alt|sito|email|indirizzo|lat|long|indicazioni|tel|fax|orari|prezzo)=\s*$")  # "nome=La befana alt= |"
_GRAFFA_SOLA = re.compile(r"^\}[ \t]*$", re.MULTILINE)  # scheda chiusa con "}" invece di "}}"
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
    """Indice dopo il delimitatore di chiusura che pareggia quello aperto in `inizio` (annidamento).

    Salta da un delimitatore al successivo con `str.find` invece di avanzare un carattere alla volta: stesso risultato,
    ma la costruzione del corpus passa da ~190 s a pochi secondi (misura del 2026-12-05)."""
    profondita = 0
    i = inizio
    while True:
        c = testo.find(chiudi, i)
        if c < 0:
            return None
        a = testo.find(apri, i, c)
        if a >= 0:
            profondita += 1
            i = a + 2
        else:
            profondita -= 1
            i = c + 2
            if profondita == 0:
                return i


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


def _elemento(nome: str, descrizione: str, alt: str = "") -> str:
    """Riga di elenco "* Nome (alt) — descrizione"; "" senza descrizione (un nome da solo non informa)."""
    nome, descrizione, alt = pulisci(nome), pulisci(descrizione), pulisci(alt)
    if not nome or not descrizione:
        return ""
    return f"* {nome}{f' ({alt})' if alt else ''} — {descrizione}"


def _numerati(campi: dict[str, str], chiave: re.Pattern) -> list[tuple[int, str]]:
    """Campi numerati ("1", "region2name") in ordine di numero, non di scrittura."""
    return sorted((int(m.group(1)), v) for k, v in campi.items() if (m := chiave.fullmatch(k)))


def _misure(campi: dict[str, str], voci: tuple[tuple[str, str, str], ...]) -> list[str]:
    """["Dislivello: 700 m", ...] dai campi presenti; l'unita' si aggiunge solo ai numeri senza unita'."""
    parti = []
    for chiave, etichetta, unita in voci:
        if v := pulisci(campi.get(chiave, "")):
            parti.append(f"{etichetta}: {v}{f' {unita}' if unita and re.fullmatch(r'[0-9.,]+', v) else ''}")
    return parti


def _testo_sentiero(campi: dict[str, str]) -> str:
    """Dati del sentiero e tappe in ordine; le tappe senza contenuto si saltano."""
    righe = []
    titolo, numero_sentiero = pulisci(campi.get("titolo", "")), pulisci(campi.get("numero", ""))
    testa = titolo + (f" (n. {numero_sentiero})" if numero_sentiero else "")
    dati = _misure(campi, (("lunghezza", "Lunghezza", "km"), ("dislivello", "Dislivello", "m"),
                           ("difficolta", "Difficoltà", ""), ("tempo", "Tempo", "")))
    if dati:
        righe.append(". ".join(([testa] if testa else []) + dati) + ".")
    for n, valore in _numerati(campi, re.compile(r"(\d+)")):
        spans = _template_primo_livello(valore)
        if not spans:
            continue
        tappa = _campi_template(valore[spans[0][0]:spans[0][1]])[1]
        estremi = " – ".join(x for k in ("partenzatappa", "arrivotappa") if (x := pulisci(tappa.get(k, ""))))
        parti = [x for x in (estremi, *_misure(tappa, (("dislivellotappa", "Dislivello", "m"), ("tempotappa", "Tempo", ""))),
                             pulisci(tappa.get("descrizionetappa", "")).rstrip(".")) if x]
        if parti:
            righe.append(f"* Tappa {n}: " + ". ".join(parti) + ".")
    return "\n".join(righe)


def _testo_blocco(nome: str, campi: dict[str, str]) -> str:
    """Testo dei template a blocco che contengono informazioni per il viaggiatore; "" per tutti gli altri
    (avvisi di servizio, mappe, citazioni, tabelle del clima)."""
    if nome in ("citylist", "destinationlist"):
        righe = []
        for _, valore in _numerati(campi, re.compile(r"(\d+)")):
            for a, b in _template_primo_livello(valore):
                c = _campi_template(valore[a:b])[1]
                righe.append(_elemento(c.get("nome", ""), c.get("descrizione", ""), c.get("alt", "")))
        return "\n\n".join(r for r in righe if r)  # un paragrafo per voce: il chunking non le spezza a meta'
    if nome == "regionlist":
        return "\n\n".join(r for n, v in _numerati(campi, re.compile(r"region(\d+)name"))
                         if (r := _elemento(v, campi.get(f"region{n}description", ""))))
    if nome == "nota":
        titolo, contenuto = pulisci(campi.get("titolo", "")), pulisci(campi.get("contenuto", ""))
        return f"{titolo}: {contenuto}" if titolo and contenuto else contenuto
    if nome == "sentiero":
        return _testo_sentiero(campi)
    return ""


def _testo_template(template: str) -> str:
    """Testo che un template mostra al lettore: dentro una frase (nome del marker, sigla IATA, strada) o come blocco a
    se' (`_testo_blocco`, separato da righe vuote); "" per tutti gli altri."""
    nome, campi = _campi_template(template)
    nome = nome.lower()
    if nome == "marker":
        return campi.get("nome", "")
    if nome == "iata":
        return template[2:-2].split("|")[-1].strip()
    if nome == "strada":  # {{strada|IT|A|4}} -> A4
        return "".join(x.strip() for x in template[2:-2].split("|")[2:])
    blocco = _testo_blocco(nome, campi)
    return f"\n\n{blocco}\n\n" if blocco else ""


def _togli_template(testo: str) -> str:
    """Toglie i template, tenendo il testo di quelli usati dentro le frasi (`_testo_template`)."""
    out, pos = [], 0
    for a, b in _template_primo_livello(testo):
        out.append(testo[pos:a])
        out.append(_testo_template(testo[a:b]))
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
        if re.fullmatch(r"[*#:;][^\w]*|\.", riga):  # punto di elenco svuotato dalla pulizia ("*", "* ()", "* ,")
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
    campi = {k: pulisci(_TITOLO.sub(r"\2", _CAMPO_VUOTO.sub("", v))) for k, v in campi_grezzi.items()}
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
            prima = corpo[pos:a]
            riga = prima.rsplit("\n", 1)[-1]
            if re.search(r"\w", riga) and re.match(r"[ \t]+[a-z\[]", corpo[b:]):  # "servito dall'* {{listing|nome=ATAP}} di Pordenone"
                prima = re.sub(r"(')?\s*\*\s*$", lambda m: m.group(1) or " ", prima) + schede[-1].nome
            resto.append(prima)
            pos = b
    resto.append(corpo[pos:])
    return pulisci("".join(resto)), schede


def _etichetta(corpo: str, pulito: str) -> bool:
    """True se il testo rimasto accanto alle schede e' solo una riga in grassetto che le introduce ("'''Farmacie'''")."""
    return bool(
        pulito and "\n" not in pulito and len(pulito.split()) <= 4 and not pulito.startswith("*")
        and re.search(r"'''\s*" + re.escape(pulito.rstrip(":")) + r"\s*:?\s*'''", corpo)
    )


def analizza_pagina(testo: str) -> list[Blocco]:
    """Divide la pagina in blocchi (sezione, sottosezione) con testo pulito e schede; scarta i vuoti."""
    testo = _GRAFFA_SOLA.sub("}}", _COMMENTI.sub("", testo))
    template = _template_primo_livello(testo)
    titoli = [m for m in _TITOLO.finditer(testo) if not any(a < m.start() < b for a, b in template)]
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
        if schede and _etichetta(corpo, pulito):
            sotto, pulito = sotto or pulito.rstrip(":"), ""
        if pulito or schede:
            blocchi.append(Blocco(sez, sotto, pulito, schede))
    return blocchi


def _template_chiamato(testo: str, prefisso: str) -> dict[str, str]:
    """Campi grezzi del primo template di primo livello il cui nome inizia per `prefisso` ({} se assente)."""
    testo = _COMMENTI.sub("", testo)
    for a, b in _template_primo_livello(testo):
        if not testo[a + 2:b].lstrip().lower().startswith(prefisso):
            continue  # il nome sta all'inizio: si evita di dividere in campi i template che non c'entrano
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

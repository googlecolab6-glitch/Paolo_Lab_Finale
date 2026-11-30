"""Arricchimento dei metadati: mesi degli eventi, luoghi al coperto, eventi della pagina regionale.

Le regole sono volutamente semplici ed esplicite (parole intere sul testo normalizzato) e vanno verificate
su campioni del corpus reale con `esplorazione/verifica_arricchimento.py`.
"""
import re
from dataclasses import dataclass, field
from typing import Literal

from rag_fvg.corpus import PAGINA_REGIONALE, Corpus, _e_area, normalizza
from rag_fvg.geo import CAPOLUOGHI, Comune, distanza_km
from rag_fvg.wikitext import Blocco, Scheda, pulisci

_MESI = {
    "gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6,
    "luglio": 7, "agosto": 8, "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12,
}
_STAGIONI = {"primavera": [3, 4, 5], "estate": [6, 7, 8], "autunno": [9, 10, 11], "inverno": [12, 1, 2]}
_AGGETTIVI_STAGIONE = {  # forme aggettivali -> stagione
    "estivo": "estate", "estiva": "estate", "estivi": "estate", "estive": "estate",
    "primaverile": "primavera", "primaverili": "primavera",
    "autunnale": "autunno", "autunnali": "autunno",
    "invernale": "inverno", "invernali": "inverno",
}
_FESTE = {"ferragosto": 8, "epifania": 1, "natale": 12, "carnevale": 2}

_NOMI_MESI = "|".join(_MESI)
_MIN_LUNGHEZZA_REFUSO = 7  # sotto questa lunghezza un errore di una lettera cambia parola ("marzo"/"mazzo")
_INTERVALLO = re.compile(rf"\b(?:da|tra|fra)\s+({_NOMI_MESI})\s+(?:a|ad|al|e)\s+({_NOMI_MESI})\b")
_PAROLA_MESE = re.compile(
    rf"\b(?:{_NOMI_MESI}|{'|'.join(_STAGIONI)}|{'|'.join(_AGGETTIVI_STAGIONE)}|{'|'.join(_FESTE)})\b"
)

TIPI_AL_CHIUSO = {"eat", "drink", "sleep", "buy"}
PAROLE_AL_CHIUSO = {
    "museo", "chiesa", "chiesetta", "cappella", "pieve", "duomo", "cattedrale", "basilica", "santuario", "oratorio", "battistero", "sinagoga",
    "tempio", "teatro", "cinema", "biblioteca", "grotta", "terme", "acquario", "aquario", "mummie", "pinacoteca",
}
PAROLE_ALL_APERTO = {
    "parco", "giardino", "sentiero", "lago", "laghi", "spiaggia", "ponte", "monte", "riserva", "piazza",
    "porta", "cascata", "passeggiata", "percorso", "pista", "falesia", "orrido", "foresta", "diga", "baia",
    "molo", "anello", "escursione", "cimitero",
}
_PAROLE = re.compile(r"[a-z0-9]+")
_CON = re.compile(r"\s+con\s+")

_PUNTO_ELENCO = re.compile(r"^\s*\*+\s*")
_LINK_GREZZO = re.compile(r"\[\[(?!\s*(?:file|immagine|image|categoria|category)\s*:)([^\[\]|#]+)(?:#[^\[\]|]*)?(?:\|[^\[\]]*)?\]\]", re.IGNORECASE)
_MAIUSC = "A-ZÀ-ÖØ-Þ"
# Il punto e' ammesso solo in un'abbreviazione di una lettera seguita da una parola maiuscola ("S. Daniele");
# in coda al nome ("a B.", "a N. 5.") non viene mai catturato.
_PAROLA_NOME = rf"(?:[{_MAIUSC}]\.(?=\s+[{_MAIUSC}])|[{_MAIUSC}][\w'’-]*)"
_CONNETTIVO = r"(?:del|della|dello|dei|degli|delle|di|d'|al|sul|sulla|in)"
_NOME = rf"{_PAROLA_NOME}(?:\s+(?:{_CONNETTIVO}\s+)?{_PAROLA_NOME})*"
_SEPARATORE_ELENCO = r"(?:\s*,\s*|\s+e\s+)"
_DOPO_A = re.compile(rf"\b(?:[Aa]|[Aa]d)\s+({_NOME}(?:{_SEPARATORE_ELENCO}{_NOME})*)")
_SPEZZA_ELENCO = re.compile(_SEPARATORE_ELENCO)
_SEPARATORE_TITOLO = re.compile(r"\s[-\u2013\u2014]\s")
_PAROLE_TITOLO = re.compile(r"[\w'\u2019-]+")
_MAX_PAROLE_NOME = 4
_MIN_LUNGHEZZA_PAROLA_SOLA = 4
_CONNETTIVI = {"del", "della", "dello", "dei", "degli", "delle", "di", "d'", "al", "sul", "sulla", "in"}



def estrai_mesi(testo: str) -> list[int]:
    """Mesi (1-12, ordinati, senza duplicati) citati nel testo: nomi dei mesi, feste, intervalli e stagioni.

    Se c'e' almeno un mese o una festa espliciti le stagioni si ignorano ("Invito di Primavera - A Gorizia in
    marzo" -> [3]): spesso la stagione e' solo nel nome dell'evento."""
    t = normalizza(testo)
    espliciti: set[int] = set()
    stagionali: set[int] = set()
    for m in _INTERVALLO.finditer(t):
        a, b = _MESI[m.group(1)], _MESI[m.group(2)]
        espliciti.update(range(a, b + 1) if a <= b else [*range(a, 13), *range(1, b + 1)])  # "da novembre a febbraio"
    for m in _PAROLA_MESE.finditer(t):
        p = m.group(0)
        if p in _MESI:
            espliciti.add(_MESI[p])
        elif p in _FESTE:
            espliciti.add(_FESTE[p])
        else:
            stagionali.update(_STAGIONI[_AGGETTIVI_STAGIONE.get(p, p)])
    espliciti.update(_mesi_con_refusi(t))
    return sorted(espliciti or stagionali)


def _mesi_con_refusi(t: str) -> set[int]:
    """Mesi e feste con un errore di battitura ("Carnavale", "Carneval", "febraio"): parole di almeno 7 lettere, non
    piu' lunghe della parola giusta, che ne differiscono per una sola lettera sbagliata o mancante.

    Niente somiglianza generica: sul dump trasformerebbe "naturale" in Natale (192 volte) e "maggiore" in maggio (121);
    escludere le parole piu' lunghe toglie anche "maggior" e "omaggio"."""
    noti = {**_MESI, **_FESTE}
    trovati = set()
    for parola in set(_PAROLE.findall(t)):
        if len(parola) < _MIN_LUNGHEZZA_REFUSO or parola in noti or parola in _STAGIONI or parola in _AGGETTIVI_STAGIONE:
            continue
        for giusta, mese in noti.items():
            if len(parola) <= len(giusta) and _una_lettera(parola, giusta):
                trovati.add(mese)
    return trovati


def _una_lettera(a: str, b: str) -> bool:
    """True se `a` si ottiene da `b` cambiando o togliendo una sola lettera (len(a) <= len(b))."""
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) == len(b) - 1:
        return any(b[:i] + b[i + 1:] == a for i in range(len(b)))
    return False


def classifica_al_coperto(scheda: Scheda) -> Literal["sì", "no", "non so"]:
    """Dal tipo di scheda e dalle parole intere del nome, prima di un eventuale " con " ("Palazzo X con parco" guarda
    solo "Palazzo X"). Parole "sì" e "no" insieme ("Piazza del Duomo") -> "non so"."""
    if scheda.tipo in TIPI_AL_CHIUSO:
        return "sì"
    nome = normalizza(scheda.nome)
    principale = _CON.split(nome, maxsplit=1)[0]  # "Palazzo X con parco": il parco e' un accessorio del palazzo
    parole = set(_PAROLE.findall(principale or nome))
    al_chiuso, all_aperto = parole & PAROLE_AL_CHIUSO, parole & PAROLE_ALL_APERTO
    if al_chiuso and not all_aperto:
        return "sì"
    if all_aperto and not al_chiuso:
        return "no"
    return "non so"


@dataclass(frozen=True)
class EventoRegionale:
    testo: str
    localita: str | None
    luoghi_citati: list[str] = field(default_factory=list)
    mesi: list[int] = field(default_factory=list)
    lat: float | None = None
    lon: float | None = None
    dettaglio_posizione: str | None = None


def _nomi_esatti(corpus: Corpus) -> set[str]:
    """Titoli di pagina e alias normalizzati: senza prefissi unici ne' somiglianza ("Valli", "Monte" no)."""
    return {normalizza(n) for n in corpus.localita} | set(corpus.alias)


def _risolvi_con_prefissi(nome: str, corpus: Corpus) -> str | None:
    """Il nome intero (con `risolvi`), poi i prefissi di parole dal piu' lungo ("Opicina sul Carso" -> "Opicina").

    I prefissi accorciati valgono solo se sono titoli o alias esatti: se "Monte" non e' una localita' e' un
    attributo del nome, non un luogo."""
    parole = nome.split()
    risolto = corpus.risolvi(nome)
    if risolto is not None:
        return risolto
    esatti = _nomi_esatti(corpus)
    for n in range(len(parole) - 1, 0, -1):
        if parole[n - 1].lower() in _CONNETTIVI:
            continue  # un prefisso non finisce con un connettivo ("Torre di")
        prefisso = " ".join(parole[:n])
        if normalizza(prefisso) in esatti:
            return corpus.risolvi(prefisso)
    return None


def _localita_dal_titolo(testo: str, corpus: Corpus) -> str | None:
    """Localita' nominata nel titolo dell'evento (testo prima di " - "), solo se ce n'e' una sola distinta.

    Valgono solo i nomi esatti (titolo o alias di pagina), non le risoluzioni per prefisso o somiglianza, che su
    parole comuni darebbero falsi positivi. Si cercano sequenze di parole maiuscole dalla piu' lunga alla piu' corta, senza sovrapposizioni."""
    titolo = _SEPARATORE_TITOLO.split(testo, maxsplit=1)[0]
    esatti = _nomi_esatti(corpus)
    parole = _PAROLE_TITOLO.findall(titolo)
    trovate: set[str] = set()
    i = 0
    while i < len(parole):
        for n in range(min(_MAX_PAROLE_NOME, len(parole) - i), 0, -1):
            gruppo = parole[i:i + n]
            if not gruppo[0][0].isupper() or (n == 1 and len(gruppo[0]) < _MIN_LUNGHEZZA_PAROLA_SOLA):
                continue
            nome = " ".join(gruppo)
            risolto = corpus.risolvi(nome) if normalizza(nome) in esatti else None
            if risolto is not None and risolto != PAGINA_REGIONALE:
                trovate.add(risolto)
                i += n - 1
                break
        i += 1
    return trovate.pop() if len(trovate) == 1 else None


def _citta_di_riferimento(corpus: Corpus, comuni: dict[str, Comune]) -> list[tuple[str, tuple[float, float]]]:
    """Localita' del corpus con coordinate che sono comuni FVG (anche via alias: "Grado (Italia)"), non la
    regione, ne' un'area, ne' una frazione (con madre). Le coordinate sono quelle della pagina."""
    nomi_comuni = {corpus.alias.get(k, "") for k in comuni} | {n for n in corpus.localita if normalizza(n) in comuni}
    return [
        (nome, (loc.lat, loc.lon)) for nome, loc in corpus.localita.items()
        if nome in nomi_comuni and loc.lat is not None and loc.lon is not None and loc.madre is None
        and nome != PAGINA_REGIONALE and not _e_area(corpus.pagine[nome])
    ]


def _dettaglio_posizione(comune: Comune, corpus: Corpus, comuni: dict[str, Comune]) -> str:
    """"Osoppo (UD), a 28 km da Udine, a 5 km da Gemona del Friuli": capoluogo + citta' del corpus piu' vicina."""
    punto = (comune.lat, comune.lon)
    capoluogo = CAPOLUOGHI[comune.provincia]
    parti = [f"{comune.nome} ({comune.provincia})"]
    c = comuni.get(normalizza(capoluogo))
    if c is not None:
        parti.append(f"a {round(distanza_km(punto, (c.lat, c.lon)))} km da {capoluogo}")
    citta = _citta_di_riferimento(corpus, comuni)
    if citta:
        vicina, coord = min(citta, key=lambda t: distanza_km(punto, t[1]))
        if normalizza(vicina) != normalizza(capoluogo):
            parti.append(f"a {round(distanza_km(punto, coord))} km da {vicina}")
    return ", ".join(parti)


def dividi_eventi_regionali(
    blocco: Blocco, corpus: Corpus, comuni: dict[str, Comune] | None = None
) -> list[EventoRegionale]:
    """Una voce per riga dell'elenco puntato.

    `localita`: il primo link o nome dopo "A"/"ad" che il corpus riconosce (anche come prefisso: "Opicina sul
    Carso" -> Opicina; un elenco "A Cormons e Gorizia" si spezza se il nome intero non si riconosce); se manca,
    la localita' unica nominata nel titolo. I nomi dopo "A"/"ad" non riconosciuti restano in `luoghi_citati`.
    Se `localita` e' vuota e un nome citato e' un comune di `comuni` (chiavi normalizzate, da `carica_comuni`),
    l'evento riceve le coordinate del comune e `dettaglio_posizione`; il testo non cambia."""
    eventi = []
    for riga in blocco.testo.splitlines():
        if not _PUNTO_ELENCO.match(riga):
            continue
        grezza = _PUNTO_ELENCO.sub("", riga).strip()
        testo = pulisci(grezza)
        if not testo:
            continue
        localita = None
        for nome in (m.group(1).strip() for m in _LINK_GREZZO.finditer(grezza)):
            localita = localita or corpus.risolvi(nome)
        citati: list[str] = []
        for m in _DOPO_A.finditer(testo):
            intero = m.group(1).strip()
            risolto = corpus.risolvi(intero)  # "Erto e Casso" e' una localita' con la "e" nel nome
            nomi = [intero] if risolto else _SPEZZA_ELENCO.split(intero)
            for nome in nomi:
                risolto = risolto or _risolvi_con_prefissi(nome, corpus)
                if risolto is not None:
                    localita = localita or risolto
                elif nome not in citati:
                    citati.append(nome)
                risolto = None
        if localita is None:
            localita = _localita_dal_titolo(testo, corpus)
        lat = lon = dettaglio = None
        comune = None
        if localita is None and comuni:
            comune = next((comuni[normalizza(n)] for n in citati if normalizza(n) in comuni), None)
        if comune is not None:
            lat, lon, dettaglio = comune.lat, comune.lon, _dettaglio_posizione(comune, corpus, comuni)
        eventi.append(EventoRegionale(testo, localita, citati, estrai_mesi(testo), lat, lon, dettaglio))
    return eventi

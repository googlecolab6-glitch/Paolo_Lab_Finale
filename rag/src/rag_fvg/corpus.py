"""Selezione delle pagine del corpus FVG, alias dei nomi e localita' madre dei quartieri."""
import difflib
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field

from rag_fvg.dump import Pagina
from rag_fvg.geo import dentro_fvg
from rag_fvg.wikitext import coordinate_quickbar, regioni_dichiarate, stati_dichiarati, tipo_quickbar

PAGINA_REGIONALE = "Friuli-Venezia Giulia"
ESCLUSE = {"Dolomiti", "Val Visdende"}
URL_BASE = "https://it.wikivoyage.org/wiki/"
CUTOFF_RISOLVI = 0.85
CUTOFF_SUGGERISCI = 0.6
LUNGHEZZA_MIN_PREFISSO = 4
ITALIA = "italia"

_SEPARATORI_REGIONI = re.compile(r"\s*(?:,|;|/|&)\s*|\s+(?:e|-)\s+")
_PARENTESI_FINALE = re.compile(r"\s*\([^)]*\)\s*$")
_TIPO_MADRE = re.compile(r"\b(?:distretto|frazione|quartiere)\b", re.IGNORECASE)
_LINK = re.compile(r"\[\[([^\[\]|#]+)(?:#[^\[\]|]*)?(?:\|[^\[\]]*)?\]\]")
_TITOLO_SEZIONE = re.compile(r"^=+", re.MULTILINE)
_TEMPLATE_INTERNO = re.compile(r"\{\{[^{}]*\}\}")
_COMMENTO = re.compile(r"<!--.*?-->", re.DOTALL)


def normalizza(s: str) -> str:
    """Minuscole, senza accenti, spazi compressi."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


@dataclass(frozen=True)
class Localita:
    nome: str
    url: str
    lat: float | None
    lon: float | None
    madre: str | None


@dataclass
class Corpus:
    pagine: dict[str, Pagina]
    localita: dict[str, Localita]
    alias: dict[str, str]  # chiave normalizzata -> nome canonico
    _canonici: dict[str, str] = field(init=False, repr=False)

    def __post_init__(self):
        self._canonici = {normalizza(n): n for n in self.localita}

    def _chiavi(self) -> dict[str, str]:
        return {**self.alias, **self._canonici}  # il titolo esatto vince sull'alias

    def risolvi(self, nome: str) -> str | None:
        """Nome canonico della localita' (esatto, alias, o variante ortografica non ambigua), o None."""
        chiavi = self._chiavi()
        k = normalizza(nome)
        if k in chiavi:
            return chiavi[k]
        if len(k) >= LUNGHEZZA_MIN_PREFISSO:  # "Cividale" -> "Cividale del Friuli", se unico
            prefissati = {n for c, n in chiavi.items() if c.startswith(k + " ")}
            if len(prefissati) == 1:
                return prefissati.pop()
        vicini = {chiavi[c] for c in difflib.get_close_matches(k, chiavi, n=3, cutoff=CUTOFF_RISOLVI)}
        return vicini.pop() if len(vicini) == 1 else None

    def suggerisci(self, nome: str, n: int = 3) -> list[str]:
        """Fino a `n` nomi canonici simili a `nome`, dal piu' simile."""
        chiavi = self._chiavi()
        risultato: list[str] = []
        for c in difflib.get_close_matches(normalizza(nome), chiavi, n=n * 3, cutoff=CUTOFF_SUGGERISCI):
            if chiavi[c] not in risultato:
                risultato.append(chiavi[c])
        return risultato[:n]

    def figlie(self, nome: str) -> set[str]:
        """Localita' discendenti di `nome` tramite la madre (Trieste -> Periferia est -> Opicina)."""
        madre = self.risolvi(nome)
        trovate: set[str] = set()
        da_visitare = [madre] if madre is not None else []
        while da_visitare:
            corrente = da_visitare.pop()
            for n, loc in self.localita.items():
                if loc.madre == corrente and n not in trovate and n != madre:
                    trovate.add(n)
                    da_visitare.append(n)
        return trovate


def _regioni(valori: set[str]) -> set[str]:
    """Spezza i valori con piu' regioni ("A, B", "A e B", "A/B") e li normalizza."""
    return {normalizza(r) for v in valori for r in _SEPARATORI_REGIONI.split(v) if r.strip()}


_FVG = {normalizza("Friuli-Venezia Giulia"), normalizza("Friuli Venezia Giulia")}


def _appartiene(p: Pagina) -> bool:
    if p.titolo in ESCLUSE:
        return False
    if p.titolo == PAGINA_REGIONALE:
        return True
    regioni = _regioni(regioni_dichiarate(p.testo))
    if regioni & _FVG:
        return True
    stati = _regioni(stati_dichiarati(p.testo))
    if regioni or (stati and ITALIA not in stati):  # un'altra regione, o solo stati esteri
        return False
    coord = coordinate_quickbar(p.testo)
    return coord is not None and dentro_fvg(*coord)


def _senza_template(testo: str) -> str:
    """Toglie i template, anche annidati, dal piu' interno verso l'esterno."""
    while True:
        nuovo = _TEMPLATE_INTERNO.sub("", testo)
        if nuovo == testo:
            return testo
        testo = nuovo


def _e_area(p: Pagina) -> bool:
    """Le pagine di area/regione (template QuickbarRegion) non sono mai madri di una localita'."""
    return tipo_quickbar(p.testo) == "quickbarregion"


def _madre(p: Pagina, incluse: dict[str, Pagina]) -> str | None:
    """Pagina madre dall'introduzione ("distretto/frazione/quartiere ... [[Madre]]"), se e' nel corpus."""
    intro = _TITOLO_SEZIONE.split(p.testo, maxsplit=1)[0]
    intro = _senza_template(_COMMENTO.sub("", intro))
    for frase in re.split(r"(?<=\.)\s|\n", intro):
        t = _TIPO_MADRE.search(frase)
        if not t:
            continue
        for m in _LINK.finditer(frase, t.end()):
            titolo = m.group(1).strip()
            if titolo in incluse and titolo != p.titolo and not _e_area(incluse[titolo]):
                return titolo
    return None


def costruisci_corpus(pagine: Iterable[Pagina]) -> Corpus:
    """Applica la regola di inclusione (spec §4) e costruisce alias e localita' madre."""
    tutte = list(pagine)
    incluse = {p.titolo: p for p in tutte if p.redirect_a is None and _appartiene(p)}
    titoli = set(incluse)
    localita = {}
    for t, p in incluse.items():
        coord = coordinate_quickbar(p.testo)
        localita[t] = Localita(
            nome=t,
            url=URL_BASE + t.replace(" ", "_"),
            lat=coord[0] if coord else None,
            lon=coord[1] if coord else None,
            madre=_madre(p, incluse),
        )
    alias: dict[str, str] = {}
    senza_parentesi: dict[str, set[str]] = {}
    for t in titoli:
        base = _PARENTESI_FINALE.sub("", t)
        if base != t:
            senza_parentesi.setdefault(normalizza(base), set()).add(t)
    for k, ts in senza_parentesi.items():
        if len(ts) == 1:  # se ambiguo ("X (a)" e "X (b)") non si sceglie
            alias[k] = next(iter(ts))
    for p in tutte:
        if p.redirect_a is not None:
            destinazione = p.redirect_a.split("#")[0].strip()
            if destinazione in titoli:
                alias.setdefault(normalizza(p.titolo), destinazione)
    return Corpus(pagine=incluse, localita=localita, alias=alias)

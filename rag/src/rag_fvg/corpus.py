"""Selezione delle pagine del corpus FVG, alias dei nomi e localita' madre dei quartieri."""
import difflib
import json
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path

from rag_fvg.dump import Pagina
from rag_fvg.geo import dentro_fvg
from rag_fvg.wikitext import coordinate_quickbar, regioni_dichiarate, stati_dichiarati, tipo_quickbar

PAGINA_REGIONALE = "Friuli-Venezia Giulia"
# pagine miste: dichiarano anche il FVG ma descrivono il Veneto (la strada delle malghe ha il footer solo "Veneto")
ESCLUSE = {"Dolomiti", "Val Visdende", "Strada delle malghe in Val Visdende"}
URL_BASE = "https://it.wikivoyage.org/wiki/"
CUTOFF_RISOLVI = 0.85
CUTOFF_SUGGERISCI = 0.6
LUNGHEZZA_MIN_PREFISSO = 4
ITALIA = "italia"

_SEPARATORI_REGIONI = re.compile(r"\s*(?:,|;|/|&)\s*|\s+(?:e|-)\s+")
_PARENTESI_FINALE = re.compile(r"\s*\([^)]*\)\s*$")
# Testa geografica generica: "Laghi di Fusine" si chiama anche solo "Fusine", "Monte Zoncolan" solo "Zoncolan"
_TESTA_GEOGRAFICA = re.compile(
    r"^(?:lago|laghi|monte|monti|val|valle|sella|passo|foresta|bosco)\s+(?:(?:di|del|della|dei|degli|delle)\s+|d')?"
)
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
    _aree: set[str] = field(init=False, repr=False)

    def __post_init__(self):
        self._canonici = {normalizza(n): n for n in self.localita}
        # aree e pagina regionale: raggiungibili per nome intero o alias, mai per prefisso ("Venezia" -> "Venezia Giulia")
        self._aree = {n for n, p in self.pagine.items() if n == PAGINA_REGIONALE or _e_area(p)}

    def salva(self, percorso: Path) -> None:
        """Scrive su file (JSON, UTF-8) quanto serve a ricostruire il corpus senza le pagine del dump."""
        dati = {
            "localita": [asdict(loc) for loc in self.localita.values()],  # nell'ordine del corpus
            "alias": dict(sorted(self.alias.items())),  # ordine stabile: l'insieme da cui nasce varia fra un avvio e l'altro
            "aree": sorted(self._aree),
        }
        percorso = Path(percorso)
        tmp = percorso.with_name(percorso.name + ".tmp")
        with tmp.open("w", encoding="utf-8", newline="\n") as f:  # sempre LF, anche su Windows
            f.write(json.dumps(dati, ensure_ascii=False, indent=1))
        tmp.replace(percorso)

    @classmethod
    def da_file(cls, percorso: Path) -> "Corpus":
        """Corpus ricostruito da `salva`: `pagine` resta vuoto (il prodotto non rilegge il dump)."""
        dati = json.loads(Path(percorso).read_text(encoding="utf-8"))
        corpus = cls.__new__(cls)  # costruttore alternativo: niente pagine finte
        corpus.pagine = {}
        corpus.localita = {d["nome"]: Localita(**d) for d in dati["localita"]}
        corpus.alias = dict(dati["alias"])
        corpus._canonici = {normalizza(n): n for n in corpus.localita}
        corpus._aree = set(dati["aree"])
        return corpus

    def _chiavi(self) -> dict[str, str]:
        return {**self.alias, **self._canonici}  # il titolo esatto vince sull'alias

    def chiavi_localita(self) -> dict[str, str]:
        """Titoli e alias normalizzati -> nome canonico, senza aree ne' pagina regionale: i bersagli di una correzione."""
        return {c: n for c, n in self._chiavi().items() if n not in self._aree}

    def chiavi_per_lunghezza(self) -> dict[int, list[tuple[str, str]]]:
        """`chiavi_localita` raggruppate per lunghezza, calcolate una volta sola: una correzione confronta il nome scritto solo
        con le chiavi di lunghezza vicina (Task 9.5: prima si ricostruiva e si scorreva tutto a ogni parola)."""
        per = self.__dict__.get("_per_lunghezza")
        if per is None:
            per = {}
            for c, n in self.chiavi_localita().items():
                per.setdefault(len(c), []).append((c, n))
            self.__dict__["_per_lunghezza"] = per
        return per

    def risolvi_esatto(self, nome: str) -> str | None:
        """Nome canonico senza correzioni: nome esatto, alias, prefisso unico ("Cividale"), testa geografica ("Fusine"), o None.

        Lo usano domande e filtri (Task 9.3): i refusi li corregge solo `domanda.localita_scritta_male`, con le sue protezioni."""
        chiavi = self._chiavi()
        k = normalizza(nome)
        if k in chiavi:
            return chiavi[k]
        prefissati = self.prefissati(k)
        if len(prefissati) == 1:  # "Cividale" -> "Cividale del Friuli", se unico
            return prefissati.pop()
        senza_testa = self.senza_testa_geografica(k)
        if not prefissati and len(senza_testa) == 1:  # "Fusine" -> "Laghi di Fusine", se unico
            return senza_testa.pop()
        return None

    def risolvi(self, nome: str) -> str | None:
        """Nome canonico della localita' (esatto, alias, o variante ortografica non ambigua), o None.

        Per l'arricchimento in ingestion (chunk e `id` restano quelli di prima) e, con la regola dei nomi di una parola spenta nel
        testo (`domanda.NOMI_DI_UNA_PAROLA_NEL_TESTO`, 2026-12-08), per il testo della domanda come prima del Task 9; i filtri usano
        `risolvi_esatto` e `domanda.localita_scritta_male`."""
        esatto = self.risolvi_esatto(nome)
        if esatto is not None:
            return esatto
        chiavi = self._chiavi()
        k = normalizza(nome)
        vicini = {chiavi[c] for c in difflib.get_close_matches(k, chiavi, n=3, cutoff=CUTOFF_RISOLVI)}
        if not vicini:  # due lettere vicine scambiate ("Gardo" -> "Grado"): su un nome corto la somiglianza non basta
            vicini = {chiavi[x] for i in range(len(k) - 1) if (x := k[:i] + k[i + 1] + k[i] + k[i + 2:]) in chiavi}
        return vicini.pop() if len(vicini) == 1 else None

    def prefissati(self, nome: str) -> set[str]:
        """Localita' (non aree) il cui nome inizia con `nome` a parola intera ("Malborghetto" -> "Malborghetto-Valbruna")."""
        k = normalizza(nome)
        if len(k) < LUNGHEZZA_MIN_PREFISSO:
            return set()
        return {n for c, n in self._chiavi().items()
                if (c.startswith(k + " ") or c.startswith(k + "-")) and n not in self._aree}

    def e_nome(self, nome: str) -> bool:
        """Il nome (normalizzato) e' un titolo o un alias del corpus, intero ("grado", "cividale del friuli", non "cividale")."""
        k = normalizza(nome)
        return k in self._canonici or k in self.alias

    def prime_parole(self) -> set[str]:
        """Prime parole dei nomi di piu' parole, aree comprese ("cividale", "lignano", "laguna"): servono a riconoscere un
        refuso nella prima parola ("cividal") e a capire se e' ambiguo."""
        return {p[0] for c in self._chiavi() if len(p := re.split(r"[ -]", c, maxsplit=1)) == 2}

    def senza_testa_geografica(self, nome: str) -> set[str]:
        """Localita' (non aree) il cui titolo e' "Lago/Monte/Val... (di) <nome>" ("Fusine" -> "Laghi di Fusine").

        Solo dopo una testa geografica: una parola comune in fondo a un titolo ("Terme" in "Arta Terme", "Pineta" in
        "Lignano Pineta") non basta a indicare una localita'."""
        k = normalizza(nome)
        if len(k) < LUNGHEZZA_MIN_PREFISSO:
            return set()
        return {n for c, n in self._canonici.items()
                if n not in self._aree and _TESTA_GEOGRAFICA.match(c) and _TESTA_GEOGRAFICA.sub("", c, count=1) == k}

    def suggerisci(self, nome: str, n: int = 3) -> list[str]:
        """Fino a `n` nomi canonici simili a `nome`: prima quelli che iniziano con `nome` a parola intera, aree
        comprese ("Carso" -> "Carso triestino", che `risolvi` non sceglie da solo), poi i piu' simili."""
        chiavi = self._chiavi()
        k = normalizza(nome)
        risultato: list[str] = sorted({
            n for c, n in chiavi.items() if len(k) >= LUNGHEZZA_MIN_PREFISSO and (c.startswith(k + " ") or c.startswith(k + "-"))
        })
        for c in difflib.get_close_matches(normalizza(nome), chiavi, n=n * 3, cutoff=CUTOFF_SUGGERISCI):
            if chiavi[c] not in risultato:
                risultato.append(chiavi[c])
        return risultato[:n]

    def figlie(self, nome: str) -> set[str]:
        """Localita' discendenti di `nome` tramite la madre (Trieste -> Periferia est -> Opicina). Nessuna correzione dei refusi:
        chi chiama passa un nome gia' risolto."""
        madre = self.risolvi_esatto(nome)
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

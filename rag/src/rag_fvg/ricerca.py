"""`cerca_luoghi`: interpreta la domanda, filtra, ordina, toglie i doppioni e decide quando non c'e' risposta.

Punteggio di un passaggio = coseno denso (bge-m3) + `peso_sparse` * sovrapposizione lessicale, piu' piccole preferenze
esplicite (`Parametri`). La soglia di "nessun risultato" guarda invece solo denso e lessicale, senza preferenze.
L'indice da' solo le somiglianze (`somiglianze`, `colbert`): `IndiceMemoria` (ricerca esatta in memoria, il riferimento e
l'indice dei test) o `IndiceQdrant` (indice.py, Task 8.3), con gli stessi numeri; `Motore` gli passa la maschera dei filtri.
"""
import difflib
import logging
import re
from functools import cache
from pathlib import Path
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import numpy as np

from rag_fvg.chunking import SEZIONE_EVENTI, Chunk
from rag_fvg.corpus import PAGINA_REGIONALE, Corpus, normalizza
from rag_fvg.domanda import (POCO_INDICATIVE, VUOTE, Analisi, Correttore, analizza_domanda, area_indicata, distanza_lettere, fuori_dal_fvg,
                              localita_scritta_male, luoghi_esterni, straniera)
from rag_fvg.embedding import Embedder, Vettori, maxsim
from rag_fvg.geo import carica_comuni, distanza_km

if TYPE_CHECKING:
    from rag_fvg.indice import IndiceQdrant

SEZIONI_ALIAS = {
    "da vedere": "Cosa vedere", "da fare": "Cosa fare", "mangiare": "Dove mangiare", "dormire": "Dove alloggiare",
    "dove dormire": "Dove alloggiare", "eventi": SEZIONE_EVENTI, "feste": SEZIONE_EVENTI, "arrivare": "Come arrivare",
}
SEZIONI_EQUIVALENTI = {"Dove alloggiare": {"Dove alloggiare", "Dove dormire"}}
# Task 10.8 (spec §15.14): il nome della regione come filtro `localita` vuol dire "tutta la guida" (la guida e' tutta FVG); senza
# punteggiatura e senza "regione (autonoma)" davanti. Vale anche ogni nome che `risolvi_esatto` porta sulla pagina regionale, e il nome
# intero con al massimo due lettere sbagliate ("Friuli Venezia Giula", "Fruili Venezia Giulia"): a quella distanza non c'e' nessun altro
# nome di localita' (la correzione dei refusi esistente non ci arriva: esclude le aree e la pagina regionale dai bersagli)
NOMI_REGIONE = frozenset({"friuli venezia giulia", "friuli venezia", "fvg", "f v g", "friuli vg", "friuli v g"})
_NOME_REGIONE = "friuli venezia giulia"
MAX_CODIFICHE = 32  # vettori delle ultime domande ricordati dal Motore (la ricerca senza sezione dopo quella con la sezione)
_log = logging.getLogger(__name__)
ALIAS_FILTRO = Path(__file__).resolve().parents[2] / "dati" / "alias_filtro.txt"  # alias scritti a mano, solo per il filtro
# Batteria mirata, giro 6 (t02): con "Ronchi in Piemonte" il modello proponeva Ronchi dei Legionari; l'utente ha indicato
# un'altra regione, quindi l'omonimo del FVG non e' quello che cerca.
FUORI_DAL_FVG = ("è fuori dal Friuli Venezia Giulia, la guida copre solo il FVG. Non proporre località del Friuli Venezia Giulia "
                 "con un nome simile: l'utente ne ha indicata una di un'altra regione o di un altro Stato.")
# 2026-12-12: "Sesto in Alto Adige" (da noi solo Sesto al Reghena, il dump non conosce altri Sesto): vero anche se l'area e' sbagliata
IN_UN_AREA_ESTERNA = ("non è nella guida: l'utente l'ha indicata in «{area}», mentre la guida copre solo il Friuli Venezia Giulia. "
                      "Non proporre località del Friuli Venezia Giulia con un nome simile.")
NON_NELLA_GUIDA = "non è nella guida, che copre solo il Friuli Venezia Giulia."
COMUNE_SENZA_PAGINA = "è un comune del Friuli Venezia Giulia che la guida non descrive."
RIPROVA_COMUNE = " Altre pagine possono nominarlo: ripeti la ricerca senza «{campo}» con il nome nella «query»."
RIPROVA_SENZA = " Se è il nome di un luogo (museo, monumento, locale) e non di un paese, ripeti la ricerca senza «{campo}» con il nome nella «query»."
TIPI_RIPETUTI = {"chiesa", "chiesetta", "palazzo", "villa", "piazza", "porta", "museo", "parco", "casa", "stazione", "cappella"}
SEZIONI_CHIUSE = {"Dove mangiare", "Dove alloggiare", SEZIONE_EVENTI}  # chieste in blocco e assenti = nessun risultato
SOGLIA_COPIA = 0.5
K_MAX = 20
RAGGIO_PREDEFINITO_KM = 10.0
RAGGIO_VICINO_KM = 25.0  # "vicino a X" scritto nel testo, senza chilometri
_PAROLE = re.compile(r"[a-z0-9]+")
_MAIUSCOLE = re.compile(r"\b(?!(?:d|di|del|della|dei|degli|delle|dell|in|sul)\b)[a-z]")  # "cortina d'ampezzo" -> "Cortina d'Ampezzo"
_GRATIS = re.compile(r"\b(?:gratis|gratuit[oaie]|ingresso libero|entrata libera)\b")
_A_PAGAMENTO = re.compile(r"(?:€|\beuro\b)")


@cache
def alias_del_filtro(percorso: Path = ALIAS_FILTRO) -> dict[str, str]:
    """Alias scritti a mano per il filtro `localita` ("carso" -> "Carso triestino"): nome normalizzato -> nome canonico."""
    alias = {}
    for n, riga in enumerate(percorso.read_text(encoding="utf-8").splitlines(), 1):
        if riga.strip() and not riga.lstrip().startswith("#"):
            nome, uguale, canonico = riga.partition("=")
            if not uguale or not nome.strip() or not canonico.strip():  # una riga scritta male non blocca l'avvio del server
                _log.warning("%s, riga %d: attesa 'nome = località', riga saltata: %r", percorso.name, n, riga)
                continue
            alias[normalizza(nome)] = canonico.strip()
    return alias


def _righe_che_nominano(testo: str, nome: str) -> str:
    """Batteria 2026-12-10 (n01): di un passaggio a elenco che nomina un comune senza pagina restano l'intestazione e le voci che lo
    nominano ("Villa Manin a Passariano di Codroipo" si', Aquileia e Cividale dello stesso elenco no). Se nessuna voce lo nomina
    (solo nei `luoghi_citati` di un evento) il testo resta intero."""
    intestazione, _, corpo = testo.partition("\n")
    voci = [v.strip() for v in re.split(r"\n+|\s(?=\*\s)", corpo) if v.strip()]
    tenute = [v for v in voci if re.search(rf"\b{re.escape(nome)}\b", normalizza(v))]
    return intestazione + "\n" + "\n".join(tenute) if tenute and len(tenute) < len(voci) else testo


def e_la_regione(nome: str, corpus: Corpus) -> bool:
    """Il nome indica tutta la regione ("Friuli Venezia Giulia", "FVG", "Regione autonoma Friuli-Venezia Giulia", "Friuli Venezia Giula")."""
    k = re.sub(r"^regione (?:autonoma )?", "", re.sub(r"[^a-z0-9]+", " ", normalizza(nome)).strip())
    return (k in NOMI_REGIONE or distanza_lettere(k, _NOME_REGIONE) <= 2
            or corpus.risolvi_esatto(nome) == PAGINA_REGIONALE)


@dataclass(frozen=True)
class Parametri:
    peso_sparse: float = 0.3         # parole pesate da bge-m3
    peso_parole: float = 0.2         # quota delle parole importanti della domanda presenti nel passaggio (`ParoleEsatte`)
    pref_localita: float = 0.08      # localita' nominata senza "a/in" ("telecabina del Monte Lussari")
    pref_sezione: float = 0.08       # la domanda nomina il tipo di cosa ("campeggio" -> Dove alloggiare)
    pref_descrizione: float = 0.04   # una scheda con una descrizione vale piu' di una con il solo nome
    pref_descrizione_generica: float = 1.0  # "cosa vedere": la somiglianza non distingue, conta la descrizione
    pref_citazioni: float = 1.0      # ... e quante volte il luogo e' nominato altrove nella citta' e nelle pagine d'area
    pref_gratis: float = 0.10
    pref_al_coperto: float = 0.10
    pref_data: float = 3.0           # piu' di descrizione + citazioni: il giorno esatto vince sempre
    soglia: float = 0.48             # sotto: nessun risultato
    soglia_assenti: float = 0.04     # la soglia sale fino a tanto se la guida non contiene le parole della domanda
    stesso_tipo: int = 2             # in un elenco generico, al massimo 2 chiese, 2 palazzi, ...
    # scarta i risultati che distano piu' di cosi' dal primo, anche se poi sono meno di k (spec §13.2: meglio 2 giusti che 3 con
    # uno sbagliato). Task 8.6: era 0,2; con 0,1 i fuori tema mostrati scendono da 32 a 23 senza perdere domande colpite
    # (0,05 ne perde: valutazione/risultati/misure_indice.md). Rimettere 0.2 per il comportamento di prima.
    coda: float = 0.1
    # Task 8.6, spenta: se la domanda chiede una sezione ("vorrei mangiare", "campeggio") e non e' un elenco, un passaggio di
    # un'altra sezione resta solo se e' piu' simile alla domanda (somiglianza pura) del migliore della sezione chiesta.
    # Misurata: fuori tema solo -6% e una colpita persa (q34: "rifugio" indica Dove alloggiare, la scheda e' in Dove mangiare).
    coda_sezione: bool = False
    # La sezione passata dall'agente cede se senza sezione il primo passaggio la supera di tanto (2026-12-12, batteria c01). 0,15: con la
    # sezione giusta nessuna risposta persa (a 0,10 una), con quella sbagliata 290 recuperate su 342, con 0,25 solo 200
    # (esplorazione/sezione_filtro_margine.py; confermato su domande nuove da sezione_filtro_verifica.py)
    margine_sezione: float = 0.15
    colbert_n: int = 0               # ColBERT riordina i primi N (0 = spento)
    colbert_peso: float | None = None  # None = variante a (solo MaxSim); numero = variante b (punti + peso * MaxSim)
    coda_colbert: float = 0.1        # la coda, nella variante a (la scala del MaxSim e' diversa da quella dei punti)
    colbert_elenchi: bool = False    # True = riordina anche gli elenchi generici
    interpreta: bool = True          # False = solo la domanda grezza (per i confronti)
    doppioni: bool = True


@dataclass
class Risultato:
    chunk: Chunk
    punteggio: float  # serve a ordinare i risultati di una stessa ricerca, non a confrontare ricerche diverse
    doppioni: list[str] = field(default_factory=list)  # id dei passaggi uguali, non mostrati


class IndiceMemoria:
    """Ricerca esatta in memoria: il riferimento per `IndiceQdrant` (indice.py) e l'indice dei test veloci."""

    def __init__(self, chunks: list[Chunk], vettori: list[Vettori], colbert: list[np.ndarray] | None = None):
        self.chunks = chunks
        self._dense = np.array([v.dense for v in vettori])
        voci: dict[int, list[tuple[int, float]]] = defaultdict(list)
        for i, v in enumerate(vettori):
            for k, p in (v.sparse or {}).items():
                voci[k].append((i, p))
        self._sparse = {k: (np.array([i for i, _ in x]), np.array([p for _, p in x])) for k, x in voci.items()}
        self._colbert = colbert

    def somiglianze(self, v: Vettori, ammessi: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
        """(coseno denso, prodotto dei pesi lessicali) della domanda con ogni passaggio; 0 fuori da `ammessi`."""
        lessicale = np.zeros(len(self.chunks))
        for k, p in (v.sparse or {}).items():
            if k in self._sparse:
                i, pesi = self._sparse[k]
                lessicale[i] += p * pesi
        denso = self._dense @ np.array(v.dense)
        if ammessi is not None:
            denso, lessicale = np.where(ammessi, denso, 0.0), np.where(ammessi, lessicale, 0.0)
        return denso, lessicale

    def colbert(self, q: np.ndarray, candidati: list[int]) -> np.ndarray:
        """MaxSim (embedding.maxsim) della query ColBERT con i `candidati` (posizioni), nello stesso ordine."""
        if self._colbert is None:
            raise ValueError("Indice senza vettori ColBERT: passare `colbert` all'indice.")
        return np.array([maxsim(q, self._colbert[i]) for i in candidati], dtype=float)


def corpo(c: Chunk) -> str:
    """Testo senza la riga di intestazione "Localita' › Sezione"."""
    return c.testo.split("\n", 1)[-1]


def _ricchezza(c: Chunk) -> float:
    """0-1: quante parole ha oltre al nome (40 bastano)."""
    nome = set(_PAROLE.findall(normalizza(c.nome or "")))
    return min(sum(p not in nome for p in _PAROLE.findall(normalizza(corpo(c)))), 40) / 40


def _parole_utili(t: str) -> set[str]:
    return {p for p in _PAROLE.findall(normalizza(t)) if p not in VUOTE and len(p) > 2}


def radice(p: str) -> str:
    """Parola senza le vocali finali: "castelli", "castello" -> "castell" (singolare e plurale contano come uguali)."""
    return p.rstrip("aeio") if len(p) > 4 else p


class ParoleEsatte:
    """Quota delle parole importanti della domanda presenti in ogni passaggio (0-1), pesate per rarita'.

    Una parola mai vista nel corpus pesa piu' di tutte e non e' coperta da nessun passaggio: "escape room" resta a zero."""

    def __init__(self, testi: list[str]):
        self.n = len(testi)
        voci: dict[str, list[int]] = defaultdict(list)
        for i, t in enumerate(testi):
            for p in {radice(x) for x in _parole_utili(t)}:
                voci[p].append(i)
        self._voci = {p: np.array(v) for p, v in voci.items()}
        self._trovate: dict[str, np.ndarray] = {}

    def passaggi(self, parola: str) -> np.ndarray:
        """Passaggi con la parola o, se e' lunga, con una che inizia cosi' ("mosaic" -> "mosaicist")."""
        if parola not in self._trovate:
            if len(parola) >= 6:
                trovati = [v for p, v in self._voci.items() if p.startswith(parola)]
                self._trovate[parola] = np.unique(np.concatenate(trovati)) if trovati else np.array([], dtype=int)
            else:
                self._trovate[parola] = self._voci.get(parola, np.array([], dtype=int))
        return self._trovate[parola]

    def peso(self, parola: str) -> float:
        return float(np.log(1 + self.n / (1 + len(self.passaggi(parola)))))

    def copertura(self, domanda: str) -> np.ndarray:
        c = np.zeros(self.n)
        parole = {radice(p) for p in _parole_utili(domanda) - POCO_INDICATIVE}
        totale = sum(self.peso(p) for p in parole)
        for p in parole:
            c[self.passaggi(p)] += self.peso(p) / totale
        return c


    def quota_assente(self, domanda: str, vera: Callable[[str], bool]) -> float:
        """0-1: peso delle parole importanti che esistono in italiano (`vera`) ma in nessun passaggio ("museo egizio": 0,7).

        Refusi e parole straniere non contano: che manchino dal corpus non dice nulla."""
        parole = {radice(p): p for p in _parole_utili(domanda) - POCO_INDICATIVE}
        totale = sum(self.peso(r) for r in parole)
        return sum(self.peso(r) for r, p in parole.items() if not len(self.passaggi(r)) and vera(p)) / totale if totale else 0.0


def _titolo_evento(c: Chunk) -> str:
    t = c.nome or re.split(r"\s[-–—]\s", corpo(c), maxsplit=1)[0]
    return " ".join(p for p in _PAROLE.findall(normalizza(t)) if len(p) > 3)  # via articoli e preposizioni


def stesso_evento(a: Chunk, b: Chunk) -> bool:
    """Lo stesso evento della stessa localita', scritto nella sua pagina e in quella regionale."""
    if a.sezione == b.sezione == SEZIONE_EVENTI and a.localita == b.localita and a.fonte_pagina != b.fonte_pagina:
        if not a.mesi or not b.mesi or set(a.mesi) & set(b.mesi):
            if difflib.SequenceMatcher(None, _titolo_evento(a), _titolo_evento(b)).ratio() >= 0.8:
                return True
    return False


def stesso_contenuto(a: Chunk, b: Chunk) -> bool:
    """Stesso evento, o testo quasi copiato da una pagina all'altra.

    Per il testo contano le parole in comune sul totale delle due: un testo breve contenuto in uno lungo (la scheda di un
    caffe' e il paragrafo sui caffe' della citta') non e' un doppione."""
    if stesso_evento(a, b):
        return True
    pa, pb = _parole_utili(corpo(a)), _parole_utili(corpo(b))
    return min(len(pa), len(pb)) >= 8 and len(pa & pb) / len(pa | pb) >= SOGLIA_COPIA


class Motore:
    def __init__(self, indice: "IndiceMemoria | IndiceQdrant", corpus: Corpus, embedder: Embedder, parametri: Parametri = Parametri()):
        self.indice, self.corpus, self.embedder, self.parametri = indice, corpus, embedder, parametri
        self.chunks = indice.chunks
        self.correttore = Correttore(c.testo for c in self.chunks)
        self.sezioni = {normalizza(c.sezione): c.sezione for c in self.chunks}
        self.alias_filtro = {k: n for k, n in alias_del_filtro().items() if n in corpus.localita}
        self._codifiche: dict[str, Vettori] = {}
        self.parole = ParoleEsatte([c.testo for c in self.chunks])
        self._ricchezza = np.array([_ricchezza(c) for c in self.chunks])
        testi = [normalizza(corpo(c)) for c in self.chunks]
        self._testi = testi
        self._citazioni = self._conta_citazioni(testi)
        self._gratis = np.array([bool(_GRATIS.search(t)) for t in testi])
        self._pagamento = np.array([bool(_A_PAGAMENTO.search(t)) for t in testi])

    def _conta_citazioni(self, testi: list[str]) -> np.ndarray:
        """0-1 per ogni scheda: in quanti altri passaggi della stessa citta' o delle pagine d'area compare il suo nome
        (4 bastano). "Castello di Udine" vale anche come "castello" nei testi di Udine, non altrove."""
        parole = [" " + " ".join(_PAROLE.findall(t)) + " " for t in testi]
        famiglia: dict[str, list[int]] = defaultdict(list)
        for i, c in enumerate(self.chunks):
            famiglia[c.localita_madre or c.localita].append(i)
        aree = [i for i, c in enumerate(self.chunks) if c.localita in self.corpus._aree]
        valori = np.zeros(len(self.chunks))
        for i, c in enumerate(self.chunks):
            nome = _PAROLE.findall(normalizza(c.nome or ""))
            luogo = {*_PAROLE.findall(normalizza(c.localita)), "di", "del", "della"}
            while len(nome) > 1 and nome[-1] in luogo:
                nome.pop()
            if not nome:
                continue
            cercato = " " + " ".join(nome) + " "
            dove = famiglia[c.localita_madre or c.localita] + (aree if len(nome) >= 2 else [])
            valori[i] = min(sum(cercato in parole[j] for j in set(dove) - {i}), 4) / 4
        return valori

    # ------------------------------------------------------------ filtri

    def _maschera(self, localita, sezione, vicino_a, raggio_km, mesi, al_coperto) -> np.ndarray:
        m = np.ones(len(self.chunks), dtype=bool)
        if localita:
            nomi = {n for l in localita for n in (l, *self.corpus.figlie(l))}
            m &= np.array([bool(nomi & {c.localita, *c.citata_in}) for c in self.chunks])
        if sezione:
            ammesse = SEZIONI_EQUIVALENTI.get(sezione, {sezione})
            m &= np.array([c.sezione in ammesse for c in self.chunks])
        if vicino_a:
            loc = self.corpus.localita[vicino_a]
            m &= np.array([c.lat is not None and distanza_km((loc.lat, loc.lon), (c.lat, c.lon)) <= raggio_km
                           for c in self.chunks])
        if mesi:
            m &= np.array([bool(set(mesi) & set(c.mesi)) for c in self.chunks])
        if al_coperto:
            m &= np.array([c.al_coperto == al_coperto for c in self.chunks])
        return m

    # ------------------------------------------------------------ ordinamento

    def _ordina(self, a: Analisi, maschera: np.ndarray, ordina_per_ricchezza: bool) -> tuple[np.ndarray, np.ndarray]:
        """(punteggio con le preferenze, somiglianza pura): il massimo fra domanda com'e' scritta e domanda corretta."""
        p = self.parametri
        pura = np.full(len(self.chunks), -1.0)
        for testo in dict.fromkeys((a.testo, a.corretto)):
            denso, lessicale = self.indice.somiglianze(self._codifica(testo), None if maschera.all() else maschera)
            pura = np.maximum(pura, denso + p.peso_sparse * lessicale + p.peso_parole * self.parole.copertura(testo))
        punti = pura.copy()
        if p.interpreta:
            if ordina_per_ricchezza:
                punti += p.pref_descrizione_generica * self._ricchezza + p.pref_citazioni * self._citazioni
            else:
                punti += p.pref_descrizione * self._ricchezza
            if a.citate:
                nomi = {n for l in a.citate for n in (l, *self.corpus.figlie(l))}
                punti += p.pref_localita * np.array([c.localita in nomi for c in self.chunks])
            if a.sezione:
                punti += p.pref_sezione * np.array([c.sezione in SEZIONI_EQUIVALENTI.get(a.sezione, {a.sezione}) for c in self.chunks])
            if a.gratis:
                punti += p.pref_gratis * (self._gratis.astype(float) - (self._pagamento & ~self._gratis))
            if a.data:
                punti += p.pref_data * np.array([f" {a.data} " in f" {' '.join(_PAROLE.findall(t))} " for t in self._testi])
            if a.pioggia:
                punti += p.pref_al_coperto * np.array([{"sì": 1.0, "no": -1.0}.get(c.al_coperto, 0.0) for c in self.chunks])
        return np.where(maschera, punti, -np.inf), np.where(maschera, pura, -np.inf)

    def _codifica(self, testo: str) -> Vettori:
        """Vettori della domanda, ricordati per le ultime `MAX_CODIFICHE` (Task 10.8): la ricerca senza sezione che segue quella con
        la sezione non ricodifica (su CPU e' la parte lenta). Stessi risultati: la codifica e' deterministica."""
        v = self._codifiche.get(testo)
        if v is None:
            if len(self._codifiche) >= MAX_CODIFICHE:
                self._codifiche.clear()
            v = self.embedder.codifica_query(testo)
            self._codifiche[testo] = v
        return v

    def _riordina_colbert(self, a: Analisi, punti: np.ndarray, pura: np.ndarray, elenco: bool) -> tuple[np.ndarray, float, float]:
        """I primi `colbert_n` per `punti` (che superano la soglia) ricevono il MaxSim della domanda corretta; gli altri escono.
        (nuovi punti, coda da usare, divisore del voto). Variante a: solo MaxSim; variante b: `punti + peso * MaxSim`."""
        p = self.parametri
        valido = np.isfinite(punti) & (True if elenco else pura >= p.soglia)
        candidati = [int(i) for i in np.argsort(-np.where(valido, punti, -np.inf), kind="stable")[:p.colbert_n] if valido[i]]
        if not candidati:
            return punti, p.coda, 1.0
        ms = self.indice.colbert(self.embedder.codifica_colbert_query(a.corretto), candidati)
        nuovi = np.full(len(punti), -np.inf)
        if p.colbert_peso is None:
            nuovi[candidati] = ms
            return nuovi, p.coda_colbert, 1.0 / (p.pref_descrizione_generica + p.pref_citazioni + 1) if elenco else 1.0
        nuovi[candidati] = punti[candidati] + p.colbert_peso * ms
        return nuovi, p.coda, 1.0 + p.colbert_peso

    def _fuori_sezione(self, voluta: str | None, punti: np.ndarray, pura: np.ndarray) -> np.ndarray | None:
        """Passaggi da togliere con `coda_sezione`: di un'altra sezione e meno simili alla domanda del migliore della sezione
        chiesta (fra quelli che passano la soglia). None se la domanda non chiede una sezione o la sezione non ha candidati."""
        if not voluta:
            return None
        ammesse = SEZIONI_EQUIVALENTI.get(voluta, {voluta})
        nella = np.array([c.sezione in ammesse for c in self.chunks])
        candidati = nella & np.isfinite(punti) & (pura >= self.parametri.soglia)
        if not candidati.any():
            return None
        return ~nella & (pura < pura[candidati].max())

    def cerca(self, query: str, localita: str | None = None, sezione: str | None = None, vicino_a: str | None = None,
              raggio_km: float | None = None, mese: int | None = None, al_coperto: str | None = None, k: int | None = None
              ) -> tuple[list[Risultato], Analisi]:
        """Ricerca con parametri gia' validi e nomi canonici. Lista vuota = nessun risultato."""
        p = self.parametri
        if not p.interpreta:
            a = Analisi(query, query)
        else:
            a = analizza_domanda(query, self.corpus, self.correttore, cerca_localita=not (localita or vicino_a))
        k = k if k is not None else a.quanti  # un k passato dall'agente vince sempre sul k automatico
        luoghi = [localita] if localita else a.localita
        if not vicino_a and a.vicino_a and self.corpus.localita[a.vicino_a].lat is not None:
            vicino_a, raggio_km = a.vicino_a, a.raggio_km or RAGGIO_VICINO_KM
        mesi = [mese] if mese else a.mesi
        maschera = self._maschera(luoghi, sezione, vicino_a, raggio_km or RAGGIO_PREDEFINITO_KM, mesi, al_coperto)
        if a.esterna:  # luogo senza pagina: valgono solo i passaggi che lo nominano (o, per "feste a Cormons", i suoi eventi)
            if a.omonimo:  # omonimo estero ("musei a Ronchi in Veneto", "chiese a San Vito in Sicilia"): i passaggi che nominano
                return [], a  # "Ronchi" o "San Vito" parlano dei nostri (Ronchi dei Legionari, Resia), non di lui
            if a.generica and a.sezione == SEZIONE_EVENTI:
                maschera &= np.array([a.esterna in map(normalizza, c.luoghi_citati) for c in self.chunks])
            elif a.generica:
                # test manuali 2026-12-10 (F5): un comune del FVG senza pagina ("cosa vedere a Cormons") da' i passaggi che lo
                # nominano (eventi della pagina regionale, "Nei dintorni"); cerca_luoghi aggiunge la nota che la guida non lo
                # descrive. Un luogo fuori regione (Bibione) resta senza passaggi
                if normalizza(a.esterna) not in carica_comuni():
                    return [], a
                maschera &= np.array([a.esterna in map(normalizza, c.luoghi_citati) or bool(re.search(rf"\b{re.escape(a.esterna)}\b", t))
                                      for c, t in zip(self.chunks, self._testi)])
            else:
                maschera &= np.array([bool(re.search(rf"\b{re.escape(a.esterna)}\b", t)) for t in self._testi])
        elenco = False  # domanda generica dentro una localita': si elenca la sezione, dalle schede piu' descritte
        if a.generica and (luoghi or vicino_a or a.esterna):
            voluta = sezione or a.sezione or "Cosa vedere"
            solo_sezione = maschera & self._maschera(None, voluta, None, None, None, None)
            if solo_sezione.any():
                maschera, elenco = solo_sezione, True
                if a.pioggia:
                    riparati = maschera & np.array([c.al_coperto != "no" for c in self.chunks])
                    maschera = riparati if riparati.any() else maschera
            elif a.sezione in SEZIONI_CHIUSE:
                return [], a  # "ristoranti a Pordenone": la pagina non ha "Dove mangiare"
            elif a.esterna:
                elenco = True  # comune senza pagina: i passaggi che lo nominano, senza soglia sulla somiglianza con "cosa vedere"
        if not maschera.any():
            return [], a
        punti, pura = self._ordina(a, maschera, elenco)
        assenti = self.parole.quota_assente(a.corretto, self.correttore.italiana) if p.interpreta and not straniera(query) else 0.0
        if not elenco and pura.max() < p.soglia + p.soglia_assenti * assenti:
            return [], a
        coda, divisore = p.coda, 1.0
        if p.colbert_n > 0 and (not elenco or p.colbert_elenchi):
            punti, coda, divisore = self._riordina_colbert(a, punti, pura, elenco)
        risultati: list[Risultato] = []
        tipi: dict[str, int] = defaultdict(int)
        saltati: list[Risultato] = []  # servono solo se l'elenco resta corto
        massimo = punti.max()
        fuori_sezione = self._fuori_sezione(sezione or a.sezione, punti, pura) if p.coda_sezione and not elenco else None
        # negli elenchi generici il voto riassume descrizione e citazioni, non la somiglianza con la domanda
        scala = p.pref_descrizione_generica + p.pref_citazioni + 1 if elenco else 1.0
        voto = lambda i: float(punti[i]) / (scala * divisore)
        for i in np.argsort(-punti, kind="stable"):
            if not np.isfinite(punti[i]) or (not elenco and (punti[i] < massimo - coda or pura[i] < p.soglia)):
                break
            if fuori_sezione is not None and fuori_sezione[i]:
                continue
            c = self.chunks[i]
            uguale = next((r for r in risultati if stesso_contenuto(r.chunk, c)), None) if p.doppioni else None
            if uguale is not None:
                uguale.doppioni.append(c.id)
                if stesso_evento(uguale.chunk, c) and len(corpo(c)) > len(corpo(uguale.chunk)):  # la versione piu' completa
                    uguale.doppioni[-1], uguale.chunk = uguale.chunk.id, c
                continue
            if len(risultati) == k:
                break
            if elenco and c.nome:
                tipo = _PAROLE.findall(normalizza(c.nome))[:1]
                if tipo and tipo[0] in TIPI_RIPETUTI:
                    if tipi[tipo[0]] >= p.stesso_tipo:
                        saltati.append(Risultato(c, voto(i)))
                        continue
                    tipi[tipo[0]] += 1
            risultati.append(Risultato(c, voto(i)))
        return (risultati + saltati)[:k], a

    # ------------------------------------------------------------ strumento

    def _voce(self, r: Risultato, localita: str | None) -> dict:
        c = r.chunk
        nome_loc, url, testo = c.localita, c.url, c.testo
        if localita:
            nomi = {localita, *self.corpus.figlie(localita)}
            citata = sorted(nomi & set(c.citata_in), key=lambda n: (n != localita, n))
            if c.localita not in nomi and citata:  # scheda copiata in piu' pagine: si mostra quella chiesta
                nome_loc = citata[0]
                url = self.corpus.localita[nome_loc].url
                testo = " › ".join([nome_loc, c.sezione] + ([c.sottosezione] if c.sottosezione else [])) + "\n" + corpo(c)
        fonte = c.fonte_pagina if nome_loc == c.localita else nome_loc
        return {"id": c.id, "tipo": c.tipo, "nome": c.nome, "testo": testo, "localita": nome_loc, "sezione": c.sezione,
                "sottosezione": c.sottosezione, "fonte": fonte, "url": url, "punteggio": round(min(max(r.punteggio, 0.0), 1.0), 3),
                "lat": c.lat, "lon": c.lon, "coordinate_approssimative": c.coordinate_approssimative, "mesi": c.mesi, "al_coperto": c.al_coperto,
                "info": c.info, "citata_in": c.citata_in}

    def cerca_luoghi(self, query: str, localita: str | None = None, sezione: str | None = None, vicino_a: str | None = None,
                     raggio_km: float = RAGGIO_PREDEFINITO_KM, mese: int | None = None, al_coperto: str | None = None,
                     k: int | None = None) -> dict:
        def errore(codice: str, messaggio: str, suggerimenti: list[str] | None = None) -> dict:
            return {"errore": codice, "messaggio": messaggio, **({"suggerimenti": suggerimenti} if suggerimenti else {})}

        if not query or not query.strip():
            return errore("parametri_non_validi", "Il parametro query è vuoto.")
        if k is not None and not 1 <= k <= K_MAX:
            return errore("parametri_non_validi", f"Il parametro k deve essere tra 1 e {K_MAX}.")
        if mese is not None and not 1 <= mese <= 12:
            return errore("parametri_non_validi", "Il parametro mese deve essere tra 1 e 12.")
        if raggio_km <= 0:
            return errore("parametri_non_validi", "Il parametro raggio_km deve essere maggiore di 0.")
        if al_coperto not in (None, "sì", "no"):
            return errore("parametri_non_validi", "Il parametro al_coperto accetta solo 'sì' o 'no'.")
        def non_coperta(nome: str, campo: str | None = "localita") -> dict:
            # un luogo che esiste fuori dalla guida (Villaco, Lubiana) non e' un refuso: i nomi simili sarebbero solo rumore, e
            # non si invita a riprovare senza filtro (e' davvero fuori dalla guida). Altrimenti puo' essere il nome di un museo o
            # di un locale passato come localita' (Task 10.8, "Casa di Primo Carnera"): il messaggio dice come riprovare
            # Giro 2 (caso o03): un nome fuori dal FVG ("Ronchi in Veneto", "Arta, Grecia", Milano) lo dice e non invita a riprovare
            # senza filtro, che riportava sull'omonimo nostro (Ronchi dei Legionari)
            # (Stato o regione esterni, "nome + area"). Un singolo luogo esterno del dump puo' essere anche un posto del FVG senza
            # pagina (Camporosso, Santa Croce; giro 3): messaggio neutro, ma sempre senza invito e senza suggerimenti
            if fuori_dal_fvg(nome, self.corpus):
                return errore("localita_non_coperta", f"La località '{nome}' non è nel corpus: {FUORI_DAL_FVG}")
            if area := area_indicata(nome, self.corpus):
                area = _MAIUSCOLE.sub(lambda m: m.group(0).upper(), area)
                return errore("localita_non_coperta", f"La località '{nome}' {IN_UN_AREA_ESTERNA.format(area=area)}")
            # Revisione finale: un comune del FVG senza pagina (Codroipo, Tarcento) non e' fuori regione, e altre pagine possono
            # citarlo ("Nei dintorni", eventi della pagina regionale): lo si dice e, se veniva da un filtro, si invita a cercarlo
            # senza filtro (nel testo la ricerca senza filtro tiene solo i passaggi che lo nominano). `campo` None = nome dal testo
            if normalizza(nome) in carica_comuni():
                return errore("localita_non_coperta", f"'{nome}' {COMUNE_SENZA_PAGINA}"
                              + (RIPROVA_COMUNE.format(campo=campo) if campo else ""))
            if normalizza(nome) in luoghi_esterni():
                return errore("localita_non_coperta", f"La località '{nome}' {NON_NELLA_GUIDA}")
            simili = self.corpus.suggerisci(nome)
            return errore("localita_non_coperta", f"La località '{nome}' non è nel corpus."
                          + (f" Nomi simili: {', '.join(simili)}." if simili else "") + RIPROVA_SENZA.format(campo=campo), simili)

        # Task 10.8 (spec §15.14, batteria dell'integrazione): il nome della regione come `localita` non filtra (tutta la guida e'
        # FVG; prima diventava la pagina regionale e il filtro escludeva Trieste per la Barcolana). Solo per `localita`: `vicino_a`
        # ha bisogno di un punto. La risposta lo segnala con `localita_ignorata` e `nota`
        note: list[str] = []
        segnalati: dict[str, str] = {}
        if localita and e_la_regione(localita, self.corpus):
            segnalati["localita_ignorata"] = localita
            note.append(f"«{localita}» è tutta la regione della guida: ho cercato in tutte le località.")
            localita = None

        # Filtri scritti male (Task 9.4, spec §14.4): nome esatto, alias o forma breve (`risolvi_esatto`), altrimenti la regola unica
        # dei refusi. Correzione sicura -> si cerca e la risposta dice quale localita' si e' intesa; incerta -> "non coperta" con i
        # candidati come suggerimenti; niente -> come prima (nomi simili, nessuno per un luogo esterno come Villaco)
        risolte: dict[str, str | None] = {"localita": None, "vicino_a": None}
        intese: dict[str, str] = {}
        for campo, chiave, nome in (("localita", "localita_intesa", localita), ("vicino_a", "vicino_a_inteso", vicino_a)):
            if not nome:
                continue
            canonico = self.corpus.risolvi_esatto(nome)
            if canonico is None and campo == "localita":
                canonico = self.alias_filtro.get(normalizza(nome))  # "Carso" -> "Carso triestino" (rag/dati/alias_filtro.txt)
            if canonico is None and (fuori_dal_fvg(nome, self.corpus) or area_indicata(nome, self.corpus)):
                return non_coperta(nome, campo)  # prima della correzione dei refusi: "Arta, Grecia" non e' "Forse: Arta Terme"
            if canonico is None:
                correzione = localita_scritta_male(nome, self.corpus, self.correttore, nel_filtro=True)
                if correzione.candidati:
                    return errore("localita_non_coperta", f"La località '{nome}' non è nel corpus. Forse: {', '.join(correzione.candidati)}."
                                  + RIPROVA_SENZA.format(campo=campo), correzione.candidati)
                if correzione.localita is None:
                    return non_coperta(nome, campo)
                canonico = correzione.localita
            risolte[campo] = canonico
            passato = normalizza(nome)
            if normalizza(canonico) != passato and passato not in self.corpus.alias:  # "Cividale", "cividal" si'; "Trst" no
                intese[chiave] = canonico
        if risolte["vicino_a"] and self.corpus.localita[risolte["vicino_a"]].lat is None:
            return errore("parametri_non_validi", f"Per vicino_a = '{vicino_a}' non ci sono coordinate.") | intese | segnalati
        # Task 10.8: la sezione e' una preferenza, non un filtro rigido. L'alias vince sul titolo: "Dove dormire" e' anche il titolo
        # di 5 passaggi in poche pagine, e prima filtrava solo quelli (Bordano: nessun risultato); "Dove alloggiare" li comprende.
        # Sezione che non esiste ("Costo") o senza risultati: si cerca in tutte le sezioni e lo si dice (`sezione_ignorata`, `nota`)
        canonica = None
        if sezione:
            s = normalizza(sezione)
            canonica = SEZIONI_ALIAS.get(s) or self.sezioni.get(s)
            if canonica is None:
                segnalati["sezione_ignorata"] = sezione
                note.append(f"La sezione «{sezione}» non esiste: ho cercato in tutte le sezioni.")
        risultati, a = self.cerca(query, risolte["localita"], canonica, risolte["vicino_a"], raggio_km, mese, al_coperto, k)
        if canonica and not (risultati and a.generica):  # in un elenco generico il voto non e' una somiglianza: non si confronta
            senza, a_senza = self.cerca(query, risolte["localita"], None, risolte["vicino_a"], raggio_km, mese, al_coperto, k)
            if senza and (not risultati or senza[0].punteggio - risultati[0].punteggio > self.parametri.margine_sezione):
                note.append(f"Nessun passaggio nella sezione «{sezione}»: ho cercato in tutte le sezioni." if not risultati else
                            f"Fuori dalla sezione «{sezione}» c'è un passaggio molto più pertinente: ho cercato in tutte le sezioni.")
                risultati, a = senza, a_senza
                segnalati["sezione_ignorata"] = sezione
        if note:
            segnalati["nota"] = " ".join(note)
        luogo = risolte["localita"] or (a.localita[0] if len(a.localita) == 1 else None)
        if not risultati and a.esterna:
            return non_coperta(_MAIUSCOLE.sub(lambda m: m.group(0).upper(), a.esterna), None) | intese | segnalati
        if not risultati:
            dove = f" per {luogo}" if luogo else ""
            # con un filtro passato dall'agente l'informazione puo' stare altrove (Task 10.8): il messaggio dice come riprovare
            riprova = " Se può trovarsi in un'altra località, riprova senza «localita»." if risolte["localita"] else ""
            # la localita' e' stata capita, manca l'informazione: chi chiama vede comunque quale localita' si e' cercata
            return (errore("nessun_risultato", f"Nessun passaggio pertinente{dove}: la guida non contiene questa informazione.{riprova}")
                    | intese | segnalati)
        voci = [self._voce(r, luogo) for r in risultati]
        if a.esterna and not a.omonimo and not risolte["localita"] and normalizza(a.esterna) in carica_comuni():
            nome = _MAIUSCOLE.sub(lambda m: m.group(0).upper(), a.esterna)
            note.append(f"'{nome}' {COMUNE_SENZA_PAGINA[:-1]}: questi passaggi lo nominano soltanto.")
            segnalati["nota"] = " ".join(note)
            for v in voci:
                v["testo"] = _righe_che_nominano(v["testo"], a.esterna)
        return {"risultati": voci} | intese | segnalati

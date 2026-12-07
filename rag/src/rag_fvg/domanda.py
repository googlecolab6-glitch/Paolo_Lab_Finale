"""Interpretazione della domanda prima della ricerca: refusi, localita' scritta nel testo, sezione, mesi, pioggia, gratis.

Regole esplicite e deterministiche (nessun LLM): servono quando chi chiama `cerca_luoghi` passa la frase dell'utente senza
filtri, o scritta male. I filtri passati esplicitamente vincono sempre su quelli ricavati dal testo.
"""
import gzip
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from rag_fvg.arricchimento import estrai_mesi
from rag_fvg.corpus import PAGINA_REGIONALE, Corpus, normalizza

PAROLE_IT = Path(__file__).resolve().parents[2] / "dati" / "parole_it.txt.gz"  # da esplorazione/crea_parole.py
LUOGHI_ESTERNI = PAROLE_IT.with_name("luoghi_esterni.txt.gz")  # da esplorazione/crea_luoghi.py
AREE_ESTERNE = PAROLE_IT.with_name("aree_esterne.txt.gz")      # Stati e regioni fra i luoghi esterni, dallo stesso script
CONTENITORI_ESTERNI = PAROLE_IT.with_name("contenitori_esterni.txt.gz")  # Stati e regioni che contengono ogni luogo esterno, idem
_PAROLE = re.compile(r"[a-z0-9]+")
MIN_FREQUENZA = 2          # una parola vista una volta sola nel corpus puo' essere essa stessa un refuso
MIN_FREQUENZA_CORREZIONE = 3
MIN_LUNGHEZZA_RARA = 7    # una parola lunga e' un bersaglio valido anche se rara ("salisbrgo" -> "salisburgo")
MAX_PAROLE_LOCALITA = 5
MAX_MEMORIA_CORRETTORE = 50_000  # parole gia' corrette ricordate dal Correttore (poche decine di byte l'una)

# Parole che compongono la domanda ma non dicono che cosa si cerca.
VUOTE = set("""
a ad al allo alla ai agli alle da dal dallo dalla dai dagli dalle di del dello della dei degli delle d in nel nello nella nei
negli nelle su sul sullo sulla sui sugli sulle con per tra fra e ed o od il lo la i gli le l un uno una c ci vi si mi ti ne
che cosa cose cos chi come dove quando quanto quale quali qual perche se non piu molto poco qualche qualcosa alcuni alcune
e' sono sei siamo c'e ce era essere ha ho hai hanno abbiamo avere vorrei voglio vogliamo posso possiamo puo potrei devo fare
faccio facciamo fa andare vado andiamo sto stare sarò saro sara consigli consiglia consigliate consigliami suggerisci mi dici
dimmi oggi domani dopodomani sabato domenica lunedi martedi mercoledi giovedi venerdi giorno giorni giornata weekend mattina
pomeriggio sera settimana mese visita gita qui li la' zona posto posti luogo luoghi citta paese carine carina carino carini
bello bella belle belli interessante interessanti principali principale attrazioni attrazione attivita ciao grazie allora poi
anche solo tipo ok bene ci sono esiste esistono trova trovare trovo cerco cercare prima volta niente nulla praticamente poco spendendo spendere economico economica economici iniziare conviene
chiedo chiedere chiedi portano portare dicono significa chiama chiamano spiegami
the is are what to in of and where there i im m s for just one day must see places visit can you my we it best things do
""".split())

# Parole che indicano una sezione di Wikivoyage. Le "generiche" non aggiungono altro ("cosa vedere"); le altre dicono
# anche che cosa si cerca ("campeggio", "treno") e restano nella domanda.
GENERICHE = {
    "Cosa vedere": "vedere visitare vede visito visitiamo vediamo vedo guardare monumenti",
    "Dove mangiare": "mangiare mangio mangia mangiamo mangi cenare pranzare cena pranzo ristorante ristoranti trattoria trattorie",
    "Dove alloggiare": "dormire dormo dormiamo alloggiare alloggio alloggi pernottare pernottamento hotel albergo alberghi",
    "Eventi e feste": "evento eventi festa feste sagra sagre festival manifestazione manifestazioni",
    # 2026-12-05, scheda 6: "cosa si compra a Fagagna?" non arrivava alla sezione Acquisti (formaggio di Fagagna)
    "Acquisti": "comprare compro compra compriamo comprano acquistare shopping souvenir",
}
SPECIFICHE = {
    "Dove mangiare": "osteria osterie pizzeria pizzerie piatti piatto",
    "Dove alloggiare": "campeggio campeggi camping agriturismo ostello rifugio",
    "Come arrivare": "arrivare arrivo arriva treno autobus bus corriera stazione autostrada aeroporto",
    "Eventi e feste": "processione carnevale concerti concerto mercatini",
    "Sicurezza": "farmacia farmacie",
}
# Attributi: dicono quale dato si vuole, non di quale posto ("Orari:" e' in centinaia di schede).
ATTRIBUTI = set("orari orario prezzo prezzi costa costo costano biglietto biglietti ingresso aperto aperta aperti aprono chiuso".split())
# Quanti risultati (spec §13.2): 1 = una cosa precisa gia' nominata (un dato, un come arrivare), 3 = scegliere in una categoria;
# nel dubbio 3. Segnali di categoria: plurali e inviti a scegliere, parole di una sezione intera ("ristorante", "campeggio"),
# domanda generica, lingua straniera. Segnali di cosa precisa: un attributo (orari, prezzo...) o "come arrivare".
_DATO_PRECISO = ATTRIBUTI | set("pagamento pagare pago quando quanto telefono recapito indirizzo numero".split())
# Domande su un fatto solo: una spiegazione ("perche'", "cosa sono", "cosa significa"), un momento ("in che mese"), una persona.
_FATTO = re.compile(r"\b(?:perche|cosa sono|che cosa sono|cos'e'?|che cos'e'?|cosa significa|che significa|in che (?:mese|anno|periodo|giorno)"
                    r"|a che ora|chi (?:e'?|era|fu)|dove e'? nat[oa])\b")
_CATEGORIA = set("qualche alcuni alcune dei delle degli quali consigli consiglia consigliate consigliami migliori tutti tutte altri altre".split())
POCO_INDICATIVE: set[str] = VUOTE | ATTRIBUTI | {p for v in GENERICHE.values() for p in v.split()}
_GENERICHE = {p: s for s, parole in GENERICHE.items() for p in parole.split()}
_SPECIFICHE = {p: s for s, parole in SPECIFICHE.items() for p in parole.split()}
_PIOGGIA = re.compile(r"\b(?:piov\w*|pioggia|piogge|maltempo|al coperto|al chiuso|rain\w*)\b")
# se la domanda chiede gia' una cosa precisa ("la cascata che si forma quando piove") la pioggia conta solo detta cosi'
_SE_PIOVE = re.compile(r"\b(?:se|oggi|domani|in caso di)\s+(?:\w+\s+)?(?:piov\w*|pioggia|maltempo)\b|\bal (?:coperto|chiuso)\b")
_STRANIERE = set("the is are what where can how there and of to wo kann man im gibt es ist und der die das ou est les des avec".split())
# Modi di dire che non contengono la parola usata dalla guida: si aggiunge al testo da cercare.
_VEICOLO = r"(?:macchina|auto|automobile|camper|moto|furgone)"
_PARCHEGGIO = re.compile(
    rf"\b(?:lasci\w*|mett\w+|posteggi\w*|sost\w+)\s+(?:(?:la|l|il|mia|mio|nostra|nostro)\b[\s']*)*{_VEICOLO}\b|\bposteggi\w*")
_GRATIS = re.compile(r"\b(?:gratis|gratuit[oaie]|senza pagare|free)\b")
_DATA = re.compile(r"\b(\d{1,2})\s+(gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b")
_PERIODI = set("""gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre primavera estate
autunno inverno estivo estiva estivi estive invernale invernali autunnale autunnali primaverile primaverili natale epifania
ferragosto inizio meta fine""".split())
# Parole delle domande che nel corpus sono rare o assenti: senza, "vedr" o "qunto" non avrebbero la correzione giusta.
COMUNI = VUOTE | _GENERICHE.keys() | _SPECIFICHE.keys() | _PERIODI | set("""
orari orario prezzo prezzi costa costo costano biglietto biglietti ingresso aperto aperta aperti chiuso parcheggio parcheggiare
gratis gratuito noleggio noleggiare bici bicicletta biciclette bambini famiglia museo musei castello chiesa spiaggia spiagge
montagna mare lago laghi sentiero passeggiata passeggiate terme vino vini birra piove pioggia telefono numero vicino vicinanze
tipico tipica tipici tipiche cucina locale locali escape room piscina discoteca
""".split()) | set("""
cammino entro giro fermo parcheggio noleggio
""".split())
# Forme dei verbi piu' comuni nelle domande di viaggio (2026-12-05), per infinito. Sono protette: non vengono mai "corrette"
# ("bevo" diventava "devo", "scio" diventava "sono") e non vengono mai prese per una localita' scritta male. Nel testo da cercare
# diventano l'infinito: la guida scrive "sciare", "sciistica", mai "scio". Sopra, le forme protette ma lasciate come sono perche'
# sono anche nomi o preposizioni ("il Cammino Celeste", "entro 5 km", "un giro in barca").
VERBI = {
    "bere": "bevo beviamo bevi", "sciare": "scio sciamo", "nuotare": "nuoto nuotiamo", "camminare": "camminiamo",
    "comprare": "compro compriamo", "pagare": "pago paghiamo", "prenotare": "prenoto prenotiamo", "noleggiare": "noleggiamo",
    "partire": "parto partiamo", "tornare": "torno torniamo", "salire": "salgo saliamo", "scendere": "scendo scendiamo",
    "guidare": "guido", "pedalare": "pedalo", "entrare": "entriamo", "uscire": "esco usciamo", "cenare": "ceno ceniamo",
    "pranzare": "pranziamo", "pernottare": "pernotto pernottiamo", "parcheggiare": "parcheggiamo", "girare": "giriamo",
}
_FORMA_VERBO = {f: inf for inf, forme in VERBI.items() for f in forme.split()}
COMUNI |= set(VERBI) | set(_FORMA_VERBO)
MESI = set("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split())

_PREP = r"(?:a|ad|in|di|da|per|verso|presso|tra|fra|su|al|alla|del|della|nel|nella|nelle|nei|negli|nell)"
_LOCATIVE = {"a", "ad", "in", "nel", "nella", "per", "verso", "presso", "al", "alla"}
_PARTENZA = {"da", "dal", "dalla"}
# "per" no: "il treno per Lubiana" parte da una nostra localita'. "nelle/nei/negli": "Arta nelle Baleari"
_STATO_IN_LUOGO = {"a", "ad", "in", "nel", "nella", "nelle", "nei", "negli", "nell"}  # "nell": "nell'Epiro"
# Fra un nome e lo Stato che gli sta accanto (vedi `_omonimo_estero`): "in Grecia ad Arta"; dopo il nome ("ad Arta in Grecia",
# "ad Arta, (in) Grecia", "ad Arta (Grecia)") solo se lo Stato chiude la frase o la parentesi (`_CHIUDE`), tranne "in" + uno Stato
# che contiene davvero un omonimo ("ad Arta in Grecia cosa vedere")
_ACCANTO_PRIMA = re.compile(r"\s+(?:(?:a|ad|in|nel|nella|nelle|nei|negli)\s+|nell'\s*)")
_ACCANTO_VIRGOLA = re.compile(r"\s*,\s*(?:(?:a|ad|in|nel|nella|nelle|nei|negli)\s+|nell'\s*)?")
_ACCANTO_PARENTESI = re.compile(r"\s*\(\s*")
_CHIUDE = re.compile(r"\s*(?:$|[^\w\s])")
_VICINO = re.compile(r"\b(?:vicino(?:\s+(?:a|ad|al|alla))?|vicinanze di|nei dintorni di|dintorni di|intorno a|attorno a|nei pressi di|nelle vicinanze di)\s*$")
_ENTRO_KM = re.compile(r"\b(?:entro|a meno di|nel raggio di)\s+(\d{1,3})\s*(?:km|chilometri)\s+(?:da|di)\s*$")


def distanza_lettere(a: str, b: str, limite: int = 2) -> int:
    """Distanza di Damerau-Levenshtein (una lettera in piu', in meno, diversa, o due vicine scambiate = 1)."""
    if abs(len(a) - len(b)) > limite:
        return limite + 1
    prima: list[int] = []
    corrente = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prima2, prima, corrente = prima, corrente, [i]
        for j, y in enumerate(b, 1):
            d = min(prima[j] + 1, corrente[j - 1] + 1, prima[j - 1] + (x != y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                d = min(d, prima2[j - 2] + 1)
            corrente.append(d)
    return corrente[-1]


def straniera(testo: str) -> bool:
    """Domanda in un'altra lingua: bge-m3 la capisce da solo, le regole sulle parole italiane non valgono."""
    return sum(p in _STRANIERE for p in _PAROLE.findall(normalizza(testo))) >= 2


class Correttore:
    """Corregge le parole assenti dal corpus con la parola nota piu' vicina (una lettera; due se lunga o comune).

    Le parole note non si toccano mai. Il testo corretto non sostituisce l'originale: la ricerca prova entrambi, cosi'
    una correzione sbagliata (es. su una parola straniera) non peggiora il risultato."""

    def __init__(self, testi: Iterable[str], italiane: Iterable[str] | None = None):
        if italiane is None:
            italiane = gzip.decompress(PAROLE_IT.read_bytes()).decode("utf-8").split()
        self._italiane = frozenset(italiane)
        self._corrette: dict[str, str] = {}  # memoria: la stessa parola sconosciuta passa da qui fino a tre volte per domanda
        self.frequenze = Counter(p for t in testi for p in _PAROLE.findall(normalizza(t)))
        self._per_lunghezza: dict[int, list[str]] = {}
        for p in self.frequenze.keys() | COMUNI:
            if not p.isdigit() and (p in COMUNI or self.frequenze[p] >= MIN_FREQUENZA_CORREZIONE
                                    or len(p) >= MIN_LUNGHEZZA_RARA):
                self._per_lunghezza.setdefault(len(p), []).append(p)

    def italiana(self, parola: str) -> bool:
        return parola in self._italiane

    def nota(self, parola: str) -> bool:
        return parola in COMUNI or parola in self._italiane or self.frequenze[parola] >= MIN_FREQUENZA or any(c.isdigit() for c in parola)

    def parola(self, parola: str) -> str:
        r = self._corrette.get(parola)
        if r is None:
            if len(self._corrette) >= MAX_MEMORIA_CORRETTORE:  # tetto: un servizio lungo non accumula parole all'infinito
                self._corrette.clear()
            r = self._parola(parola)
            self._corrette[parola] = r  # non si rilegge dal dizionario: un altro thread puo' averlo svuotato nel frattempo
        return r

    def _parola(self, parola: str) -> str:
        if len(parola) < 3 or self.nota(parola):
            return parola
        migliori = []
        for n in range(len(parola) - 2, len(parola) + 3):
            for c in self._per_lunghezza.get(n, ()):
                if len(c) < 3:
                    continue
                d = distanza_lettere(parola, c)
                comune = c in COMUNI
                ammessa = d == 1 or (d == 2 and c[0] == parola[0] and (len(parola) >= 8 or (comune and len(parola) >= 4)))
                if ammessa:
                    # un mese vince solo se nessun'altra parola e' altrettanto vicina: "manggio" e' mangio, non maggio;
                    # la doppia mancante, il refuso piu' comune, vince su tutto: "tore" e' torre, non "tre" o "tra" (scheda 6).
                    # Niente spareggio sulla distanza: "casetlo" diventava "casello" invece di castello (parola comune)
                    doppia = len(c) == len(parola) + 1 and any(parola[:i] + parola[i] + parola[i:] == c for i in range(len(parola)))
                    migliori.append((not doppia, d - comune, c in MESI, c[0] != parola[0], -self.frequenze[c], c))
        return min(migliori)[-1] if migliori else parola

    def correggi(self, testo: str) -> str:
        """Testo normalizzato (minuscole, senza accenti) con le parole corrette; uguale all'originale se non cambia nulla."""
        t = normalizza(testo)
        if straniera(t):
            return testo
        corretto = _PAROLE.sub(lambda m: self.parola(m.group(0)), t)
        return testo if corretto == t else corretto


@dataclass(frozen=True)
class Analisi:
    testo: str                       # domanda senza la localita' usata come filtro
    corretto: str                    # lo stesso testo con i refusi corretti (uguale a `testo` se non ce ne sono)
    localita: list[str] = field(default_factory=list)  # localita' da usare come filtro
    citate: list[str] = field(default_factory=list)    # localita' nominate senza "a/in": solo una preferenza
    vicino_a: str | None = None
    raggio_km: float | None = None
    sezione: str | None = None
    mesi: list[int] = field(default_factory=list)
    generica: bool = False           # chiede la sezione intera ("cosa vedere"), non qualcosa di preciso
    pioggia: bool = False
    gratis: bool = False
    esterna: str | None = None       # luogo chiesto che non ha una pagina nel corpus ("cosa vedere a Bibione")
    omonimo: bool = False            # `esterna` ha lo stesso nome di una nostra localita' ("ad Arta in Grecia"): nessun passaggio
    data: str | None = None          # giorno preciso ("16 giugno"): l'evento che lo nomina va per primo
    quanti: int = 3                  # risultati da dare se l'agente non passa k: 1 (cosa precisa) o 3 (categoria o dubbio)


def _prima_parola_con_refuso(parola: str, corpus: Corpus, correttore: Correttore) -> str | None:
    """Localita' il cui nome inizia con la correzione di `parola`: "cividal" -> "cividale" -> Cividale del Friuli (Task 8.8).

    `risolvi` confronta la parola con il nome intero (troppo diverso) e accetta i prefissi solo esatti. Qui vale solo se il
    correttore la corregge in una parola che non e' comune ne' italiana ("in centr" non e' Centro di Trieste), se nessun'altra
    prima parola di un nome e' altrettanto vicina, e se quella parola inizia un solo nome che non sia un'area (`prefissati`).
    Mai per un luogo fuori dal corpus, anche scritto male: "Merano" non e' Marano Lagunare, "Ronchis" non e' Ronchi dei Legionari.
    Se la parola corretta e' gia' un nome ("sappada", anche prima parola di "Sappada Vecchia") vale quel nome. Niente se un luogo
    esterno e' vicino quanto la correzione: "maiano" dista una lettera da "marano" ma anche da "majano" (comune senza pagina)."""
    if parola in luoghi_esterni() or _nome_esterno(parola, correttore) in luoghi_esterni():
        return None
    corretta = correttore.parola(parola)
    if corretta == parola or corretta in COMUNI or correttore.italiana(corretta):
        return None
    d = distanza_lettere(parola, corretta)
    if {p for p in corpus.prime_parole() if distanza_lettere(parola, p) <= d} != {corretta}:
        return None
    if _esterno_vicino(parola, d):
        return None
    if corpus.e_nome(corretta):
        return corpus.risolvi(corretta)
    nomi = corpus.prefissati(corretta)
    return nomi.pop() if len(nomi) == 1 else None


def _localita_nel_testo(testo: str, corpus: Corpus, correttore: Correttore) -> list[tuple[int, int, str, str]]:
    """(inizio, fine, localita', parola precedente) dei nomi trovati, dal piu' lungo, senza sovrapposizioni.

    Nomi esatti ovunque; abbreviati ("Cividale") o con refusi ("manniago") solo dopo una preposizione, e con refusi solo
    se la parola non esiste nel corpus. Una parola comune non e' un'abbreviazione: "vicino al centro", "in cima", "al lago" non sono
    Centro di Trieste, Cima Sappada e Lago di Cavazzo."""
    esatti = {**corpus.alias, **{normalizza(n): n for n in corpus.localita}}
    parole = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"[a-z0-9]+", testo)]
    trovate, i = [], 0
    while i < len(parole):
        precedente = parole[i - 1][2] if i else ""
        dopo_preposizione = bool(re.fullmatch(_PREP, precedente))
        for n in range(min(MAX_PAROLE_LOCALITA, len(parole) - i), 0, -1):
            inizio, fine = parole[i][0], parole[i + n - 1][1]
            nome = testo[inizio:fine]
            loc = esatti.get(nome)
            if loc is None and dopo_preposizione and n == 1 and len(nome) >= 4 and nome not in COMUNI:
                if not correttore.nota(nome) or (not correttore.italiana(nome) and len(corpus.prefissati(nome)) == 1):
                    loc = corpus.risolvi(nome)
                if loc is None and not correttore.nota(nome):
                    loc = _prima_parola_con_refuso(nome, corpus, correttore)
            elif loc is None and dopo_preposizione and n > 1 and not {parole[i][2], parole[i + n - 1][2]} & COMUNI and len(corpus.prefissati(nome)) == 1:
                loc = corpus.risolvi(nome)
            if loc is not None:
                trovate.append((inizio, fine, loc, precedente))
                i += n - 1
                break
        i += 1
    return trovate


@lru_cache(maxsize=1)
def luoghi_esterni() -> frozenset[str]:
    return frozenset(gzip.decompress(LUOGHI_ESTERNI.read_bytes()).decode("utf-8").split("\n"))


def _senza_una_lettera(parola: str) -> set[str]:
    return {parola[:i] + parola[i + 1:] for i in range(len(parola))}


@lru_cache(maxsize=1)
def _esterni_per_lunghezza() -> dict[int, list[str]]:
    """Luoghi esterni per lunghezza, come `Correttore._per_lunghezza`."""
    per: dict[int, list[str]] = {}
    for n in luoghi_esterni():
        per.setdefault(len(n), []).append(n)
    return per


@lru_cache(maxsize=1)
def _esterni_per_cancellazione() -> dict[str, list[str]]:
    """Ogni luogo esterno sotto se stesso e sotto le sue forme con una lettera in meno: due parole a distanza 1 (lettera in piu',
    in meno, diversa o due scambiate) hanno sempre una di queste forme in comune. Evita di confrontare la parola con tutti."""
    indice: dict[str, list[str]] = {}
    for n in luoghi_esterni():
        for f in _senza_una_lettera(n) | {n}:
            indice.setdefault(f, []).append(n)
    return indice


def _esterno_vicino(parola: str, d: int) -> bool:
    """C'e' un luogo esterno a distanza <= d da `parola` (d = 1 con l'indice delle cancellazioni, d = 2 per lunghezza, raro)."""
    if d <= 1:
        indice = _esterni_per_cancellazione()
        candidati = {n for f in _senza_una_lettera(parola) | {parola} for n in indice.get(f, ())}
    else:
        candidati = {n for k in range(len(parola) - d, len(parola) + d + 1) for n in _esterni_per_lunghezza().get(k, ())}
    return any(distanza_lettere(parola, n, d) <= d for n in candidati)


@lru_cache(maxsize=1)
def aree_esterne() -> frozenset[str]:
    """Stati e regioni fuori dal FVG fra i luoghi esterni ("grecia", "austria", "veneto"), da esplorazione/crea_luoghi.py."""
    return frozenset(gzip.decompress(AREE_ESTERNE.read_bytes()).decode("utf-8").split("\n"))


@lru_cache(maxsize=1)
def contenitori_esterni() -> dict[str, frozenset[str]]:
    """Per ogni luogo esterno, gli Stati e le regioni esterni che contengono un luogo con quel nome ("arta": grecia, epiro, albania,
    spagna...), dal riquadro e dalle disambigue del dump (esplorazione/crea_luoghi.py)."""
    righe = gzip.decompress(CONTENITORI_ESTERNI.read_bytes()).decode("utf-8").split("\n")
    return {n: frozenset(c.split("|")) for n, c in (r.split("\t") for r in righe if r)}


def _nome_esterno(parola: str, correttore: Correttore) -> str:
    """Refuso di un luogo esterno: prima fra le parole della guida ("bibbione"), poi fra i luoghi, se uno solo dista una lettera
    ("jesollo": Jesolo nella guida non compare)."""
    corretta = correttore.parola(parola)
    if corretta != parola or correttore.nota(parola) or len(parola) < MIN_LUNGHEZZA_RARA - 1:
        return corretta
    vicini = [n for n in luoghi_esterni() if abs(len(n) - len(parola)) <= 1 and distanza_lettere(parola, n, 1) == 1]
    return vicini[0] if len(vicini) == 1 else parola


def _luogo_esterno(testo: str, corpus: Corpus, correttore: Correttore) -> tuple[int, int, str] | None:
    """(inizio, fine, nome) del luogo fuori dal corpus in cui si chiede qualcosa, o None.

    Vale dopo "a/in", oppure ovunque se tolto il nome resta una domanda generica ("Lubiana cosa vedere")."""
    parole = [(m.start(), m.end(), m.group(0)) for m in _PAROLE.finditer(testo)]
    for i, (inizio, _, prima_parola) in enumerate(parole):
        if prima_parola in COMUNI:
            continue
        precedente = parole[i - 1][2] if i else ""
        for n in range(min(MAX_PAROLE_LOCALITA, len(parole) - i), 0, -1):
            fine = parole[i + n - 1][1]
            nome = testo[inizio:fine]
            if n == 1 and nome not in luoghi_esterni() and corpus.risolvi(nome) is None:
                nome = _nome_esterno(nome, correttore)
            if nome not in luoghi_esterni() or corpus.risolvi(nome) is not None:
                continue
            a = parole[i - 1][0] if re.fullmatch(_PREP, precedente) else inizio
            if precedente not in _STATO_IN_LUOGO:
                if re.match(r"(?:san|santo|santa|sant)\b", nome):  # "sagra di San Martino" e' un santo
                    continue
                resto = [correttore.parola(p) for p in _PAROLE.findall(testo[:a] + " " + testo[fine:])]
                if not any(p in _GENERICHE for p in resto) or not all(
                        p in VUOTE or p in _GENERICHE or p in _PERIODI or p.isdigit() for p in resto):
                    continue
            accanto = _VICINO.search(testo[:inizio])
            return (accanto.start() if accanto else a), fine, nome
    return None


def _quanti(parole: list[str], sezioni: list[str], pioggia: bool, straniera_: bool, generica: bool, fatto: bool) -> int:
    """1 solo con un segnale di cosa precisa e nessun segnale di categoria; altrimenti 3."""
    if straniera_ or generica or pioggia or len(set(sezioni)) > 1:
        return 3
    if any(p in _CATEGORIA or p in _GENERICHE for p in parole) or any(s != "Come arrivare" for s in sezioni):
        return 3
    return 1 if sezioni or fatto or any(p in _DATO_PRECISO for p in parole) else 3


def _omonimo_estero(testo: str, trovate: list[tuple[int, int, str, str]], corpus: Corpus) -> tuple[int, int, str] | None:
    """(inizio, fine, nome) della localita' trovata se il suo nome e' anche quello di un luogo esterno ("arta": Arta Terme e Arta in
    Grecia) e uno Stato o una regione fuori dal FVG le sta accanto, nello stesso complemento di luogo.

    Accanto vuol dire, sulle posizioni nel testo (preposizione di luogo = a, ad, in, nel, nella):
    - Stato prima del nome: fra i due solo spazi e una preposizione di luogo, nessuna punteggiatura, e lo Stato ha anche lui una
      preposizione di luogo ("in Grecia ad Arta"; non "dall'Austria ad Arta", partenza, ne' "in Austria, a Ronchi no", due frasi);
    - Stato dopo il nome: spazio e preposizione ("ad Arta in Grecia"); oppure virgola, con o senza preposizione ("ad Arta, Grecia",
      "ad Arta, in Grecia"); oppure parentesi con il solo Stato ("ad Arta (Grecia)"). Con virgola e parentesi lo Stato deve chiudere la
      frase o la parentesi: dopo di lui solo fine del testo, punteggiatura o ")" ("ristoranti a Ronchi, in Slovenia costano meno?" no).
    `; : -` non legano mai: uniscono due frasi ("ad Arta: in Austria no"). Uno Stato nominato altrove ("vivo in Austria, vorrei andare
    ad Arta") non dice dove sta la localita'. Stati e regioni vengono dal dump (`aree_esterne`), non da un elenco scritto a mano; un
    nome solo nostro ("in Austria a Tarvisio") resta sempre nostro.
    In piu' lo Stato o la regione deve contenere davvero un luogo con quel nome, secondo il dump (`contenitori_esterni`): "in Grecia
    ad Arta" si', "in Veneto ad Arta" e "a Ronchi in Slovenia!" no (nessuna Arta in Veneto, nessuna Ronchi in Slovenia).
    Con uno Stato che lo contiene davvero, "in Grecia" vale anche se la frase continua ("ad Arta in Grecia cosa vedere"): il caso
    "a Ronchi in Slovenia costano meno?" che il vincolo `_CHIUDE` voleva evitare lo esclude gia' il dump (nessuna Ronchi in
    Slovenia). E vale anche senza preposizione prima del nome ("Moggio, Lombardia: dove mangiare", "Arta nelle Baleari"), quando
    nella frase non c'e' nessuna nostra localita' (un nome abbreviato senza preposizione non e' una localita' trovata)."""
    if not trovate:
        return _omonimo_senza_preposizione(testo, corpus)
    if len(trovate) != 1:
        return None
    inizio, fine, _, precedente = trovate[0]
    if testo[inizio:fine] not in luoghi_esterni() or precedente in _PARTENZA:  # "treno da Moggio in Lombardia": si parte da Moggio
        return None
    if _contiene_stato_accanto(testo, inizio, fine):
        return (inizio - len(precedente) - 1 if re.fullmatch(_PREP, precedente) else inizio), fine, testo[inizio:fine]
    return None


def _contiene_stato_accanto(testo: str, inizio: int, fine: int) -> bool:
    """Accanto al nome in testo[inizio:fine] c'e' uno Stato o una regione che contiene davvero un luogo con quel nome."""
    contenitori = contenitori_esterni().get(testo[inizio:fine], frozenset())
    return any(stato in contenitori for _, _, stato in _stati_accanto(testo, inizio, fine, contenitori))


def _omonimo_senza_preposizione(testo: str, corpus: Corpus) -> tuple[int, int, str] | None:
    """(inizio, fine, nome) di un nome abbreviato di una nostra localita', scritto senza preposizione, che e' anche un luogo esterno
    con accanto uno Stato che lo contiene ("Moggio, Lombardia"). I nomi solo esterni li trova gia' `_luogo_esterno`. Nostro vuol dire
    nome esatto o inizio di un solo nome (`_nome_nostro`), non simile per lettere: "Carinzia, Austria" non e' Carnia."""
    parole = [(m.start(), m.end(), m.group(0)) for m in _PAROLE.finditer(testo)]
    for i in range(len(parole)):
        precedente = parole[i - 1][2] if i else ""
        if precedente in _PARTENZA:
            continue
        for n in range(min(MAX_PAROLE_LOCALITA, len(parole) - i), 0, -1):
            inizio, fine = parole[i][0], parole[i + n - 1][1]
            nome = testo[inizio:fine]
            if nome in contenitori_esterni() and _nome_nostro(nome, corpus) and _contiene_stato_accanto(testo, inizio, fine):
                return (parole[i - 1][0] if re.fullmatch(_PREP, precedente) else inizio), fine, nome
    return None


def _nome_nostro(nome: str, corpus: Corpus) -> bool:
    """Il nome e' quello di una nostra localita', intero o abbreviato in modo univoco ("moggio": Moggio Udinese). Non vale la
    somiglianza di `Corpus.risolvi`: "carinzia" non e' Carnia, "latina" non e' Latisana, "legnano" non e' Lignano."""
    return corpus.e_nome(nome) or len(corpus.prefissati(nome)) == 1


def _stati_accanto(testo: str, inizio: int, fine: int, contenitori: frozenset[str] = frozenset()) -> list[tuple[int, int, str]]:
    """(inizio, fine, nome) degli Stati e delle regioni esterni accanto al nome in testo[inizio:fine], nello stesso complemento di
    luogo (regole in `_omonimo_estero`); l'inizio comprende la preposizione dello Stato ("in austria"). Uno Stato fra i
    `contenitori` dopo il nome con "in" non deve chiudere la frase ("ad Arta in Grecia cosa vedere")."""
    parole = [(m.start(), m.end(), m.group(0)) for m in _PAROLE.finditer(testo)]
    stati = []
    for j in range(len(parole)):
        for n in range(min(MAX_PAROLE_LOCALITA, len(parole) - j), 0, -1):
            a, b = parole[j][0], parole[j + n - 1][1]
            if testo[a:b] not in aree_esterne():
                continue
            prep = j > 0 and parole[j - 1][2] in _STATO_IN_LUOGO and bool(re.fullmatch(r"\s+|'\s*", testo[parole[j - 1][1]:a]))
            if b <= inizio:  # lo Stato prima del nome: "in Grecia ad Arta"
                accanto = prep and _ACCANTO_PRIMA.fullmatch(testo[b:inizio])
            elif a >= fine:  # dopo: "ad Arta in Grecia", "ad Arta, Grecia", "ad Arta (Grecia)"
                fra, dopo = testo[fine:a], testo[b:]
                accanto = ((_ACCANTO_PRIMA.fullmatch(fra) and (testo[a:b] in contenitori or _CHIUDE.match(dopo)))
                           or (_ACCANTO_VIRGOLA.fullmatch(fra) and _CHIUDE.match(dopo))
                           or (_ACCANTO_PARENTESI.fullmatch(fra) and re.match(r"\s*\)", dopo)))
            else:
                accanto = False
            if accanto:
                stati.append((parole[j - 1][0] if prep else a, b, testo[a:b]))
                break
    return stati


def analizza_domanda(query: str, corpus: Corpus, correttore: Correttore, cerca_localita: bool = True) -> Analisi:
    """`cerca_localita=False` quando chi chiama ha gia' passato `localita` o `vicino_a`."""
    testo = normalizza(query).replace("’", "'")
    filtro: list[str] = []
    citate: list[str] = []
    vicino = raggio = None
    da_togliere: list[tuple[int, int]] = []
    trovate = _localita_nel_testo(testo, corpus, correttore)
    omonimo = _omonimo_estero(testo, trovate, corpus) if cerca_localita else None
    if omonimo:  # "vorrei andare in Grecia ad Arta": si parla di Arta in Grecia, non di Arta Terme
        trovate = []
    for inizio, fine, loc, precedente in trovate:
        if loc == PAGINA_REGIONALE or loc in corpus._aree:
            continue
        prima = testo[:inizio]
        km, accanto = _ENTRO_KM.search(prima), _VICINO.search(prima)
        if km or accanto:
            if cerca_localita:
                vicino, raggio = loc, float(km.group(1)) if km else None
            da_togliere.append(((km or accanto).start(), fine))
        elif precedente in _LOCATIVE:
            filtro.append(loc)
            da_togliere.append((inizio - len(precedente) - 1, fine))
        elif precedente in _PARTENZA and len(trovate) > 1:
            continue  # "da Trieste per la Val Rosandra": Trieste e' la partenza
        else:
            citate.append(loc)
    if len(trovate) == 1 and (filtro or vicino):
        # "in Austria ad Arta cosa vedere": lo Stato accanto che non contiene il luogo fa parte del complemento di luogo, e lasciato
        # nel testo da cercare ("in austria cosa vedere") porta la ricerca fuori tema
        da_togliere += [(a, b) for a, b, _ in _stati_accanto(testo, trovate[0][0], trovate[0][1])]
    if cerca_localita and not filtro and not vicino and len(citate) == 1:
        # "Trst cosa vedere", "eventi pordenone 10 luglio": tolto il nome resta una domanda generica, quindi e' un filtro
        inizio, fine = next((i, f) for i, f, l, _ in trovate if l == citate[0])
        senza = _PAROLE.findall(correttore.correggi(testo[:inizio] + " " + testo[fine:]))
        if senza and all(p in VUOTE or p in _GENERICHE or p in _PERIODI or p.isdigit() for p in senza):
            filtro, citate = citate, []
            da_togliere.append((inizio, fine))
    esterno = omonimo or (_luogo_esterno(testo, corpus, correttore) if cerca_localita else None)
    if trovate and esterno and " " in esterno[2] and all(esterno[0] <= i and f <= esterno[1] for i, f, *_ in trovate):  # "Cortina d'Ampezzo" non e' Ampezzo
        trovate, filtro, citate, vicino, raggio, da_togliere = [], [], [], None, None, []
    elif trovate:
        esterno = None
    if esterno:
        da_togliere.append(esterno[:2])
    if omonimo:  # "Arta nelle Baleari cosa vedere": lo Stato fa parte del luogo e lasciato nel testo la domanda non e' piu' generica
        inizio = omonimo[1] - len(omonimo[2])  # senza la preposizione
        contenitori = contenitori_esterni().get(omonimo[2], frozenset())
        da_togliere += [(a, b) for a, b, _ in _stati_accanto(testo, inizio, omonimo[1], contenitori)]
    resto = testo
    if cerca_localita:
        for a, b in sorted(da_togliere, reverse=True):
            resto = resto[:a] + " " + resto[b:]
    else:  # la localita' e' gia' un filtro: ripeterla nel testo gonfia il coseno di qualunque suo passaggio
        for inizio, fine, _, precedente in reversed(trovate):
            a = inizio - len(precedente) - 1 if re.fullmatch(_PREP, precedente) else inizio
            resto = resto[:a] + " " + resto[fine:]
        filtro, citate = [], []
    resto = re.sub(r"\s+", " ", re.sub(r"\(\s*\)", " ", resto)).strip(" ?!.,;:")  # "Arta (Grecia) cosa vedere": "( )" tolto
    if not re.search(r"\w", resto):  # "a Moggio (Austria)": restano solo "( )"
        resto = ""
    corretto = correttore.correggi(resto)
    if _PARCHEGGIO.search(corretto) and "parchegg" not in corretto:
        corretto = _PARCHEGGIO.sub("parcheggio", corretto)
    corretto = _PAROLE.sub(lambda m: _FORMA_VERBO.get(m.group(0), m.group(0)), corretto)  # "scio" -> "sciare"
    parole = _PAROLE.findall(normalizza(corretto))
    sezioni = [_SPECIFICHE[p] for p in parole if p in _SPECIFICHE] or [_GENERICHE[p] for p in parole if p in _GENERICHE]
    contenuto = [p for p in _PAROLE.findall(_PIOGGIA.sub(" ", corretto))
                 if p not in VUOTE and p not in _GENERICHE and p not in _PERIODI and not p.isdigit()]
    pioggia = bool(_SE_PIOVE.search(corretto)) or (not contenuto and bool(_PIOGGIA.search(corretto)))
    sezione = sezioni[0] if len(set(sezioni)) == 1 else None
    if not sezioni and not contenuto and not pioggia and any(p in _PERIODI for p in parole) and estrai_mesi(corretto):
        sezione = "Eventi e feste"  # "cosa c'e' il 16 giugno?"
    data = _DATA.search(corretto)
    eventi = sezione == "Eventi e feste"
    quanti = _quanti(parole, sezioni, bool(_PIOGGIA.search(corretto)), straniera(query), not contenuto and len(set(sezioni)) <= 1,
                    bool(_FATTO.search(normalizza(corretto))))
    return Analisi(
        testo=resto or testo, corretto=corretto or testo, localita=list(dict.fromkeys(filtro)),
        citate=list(dict.fromkeys(citate)), vicino_a=vicino, raggio_km=raggio, sezione=sezione,
        mesi=estrai_mesi(corretto) if eventi else [],
        generica=not contenuto and len(set(sezioni)) <= 1,
        pioggia=pioggia, gratis=bool(_GRATIS.search(corretto)),
        data=data.group(0) if data and eventi else None,
        esterna=esterno[2] if esterno else None, omonimo=bool(omonimo) and esterno is omonimo and _nome_nostro(omonimo[2], corpus), quanti=quanti,
    )

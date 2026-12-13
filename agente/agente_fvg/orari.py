"""Verifica degli orari: giorni, periodi e ore di apertura della risposta devono venire dai passaggi.

Batteria, s02: la guida dice «Maggio-Ottobre: DOM 15:00-19:00» e Qwen3 8B, con il passaggio giusto davanti, rispondeva «il
sabato» o «dal 15 ottobre al 31 maggio». Qui ogni frase sugli orari si confronta con i passaggi: se contiene un giorno, un
mese, una data o un'ora che non c'è, al suo posto va l'orario della guida così com'è (giorni per esteso) con la sua etichetta;
se non si sa di quale passaggio parla, la frase si toglie.

Limiti (da dichiarare): si controlla che ogni dato ci sia, non come i dati sono abbinati («lunedì 15-19, sabato 9-13»
scambiati passano); senza etichetta vale tutto ciò che c'è nei passaggi del turno; le date degli eventi non si controllano.
"""
import re

from agente_fvg.frasi import cambia_frasi

GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
SENZA_ORARI = "La guida non dà orari verificabili per questo luogo: conviene chiedere conferma direttamente."
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre",
        "dicembre"]
_GIORNO = r"(?<!\w)(lun|mar|mer|gio|ven|sab|dom)(?:(?:edì|edi|coledì|coledi|vedì|vedi|erdì|erdi|tedì|tedi|ato|enica|eniche)\b|v?\b\.?)"
_MESE = (r"(?<!\w)(gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)"
         r"(?:(?:naio|braio|zo|ile|gio|gno|lio|sto|tembre|obre|embre)\b|\b\.?)")
_TRA = r"\s*(?:[-–—]|\ba(?:d|l|lla)?\b)\s*"  # «lun-ven», «da lunedì a venerdì», «dal martedì alla domenica»
_GIORNI = re.compile(rf"{_GIORNO}(?:{_TRA}{_GIORNO})?", re.IGNORECASE)
_DATA = r"(?:(\d{1,2})\s*[°º^]?\s+)?"
_MESI = re.compile(rf"{_DATA}{_MESE}(?:{_TRA}{_DATA}{_MESE})?", re.IGNORECASE)
_ORA = re.compile(r"(?<![\d.,:/€])(\d{1,2})[:.](\d{2})(?![\d/]|\s*(?:€|euro|km|m\b))"
                  r"|(?:\bdalle|\balle|\bore|\bfino\s+alle)\s+(?:ore\s+)?(\d{1,2})(?![\d:.,]\d|\d)", re.IGNORECASE)
_PREZZO = re.compile(r"€\s*\d+(?:[.,]\d+)?")
_DI_SERA = re.compile(r"\b(dalle|alle|ore)\s+(\d|1[01])([:.]\d{2})?\s+(?:di|del)\s+(?:sera|pomeriggio)\b", re.IGNORECASE)
_ORE_NUDE = re.compile(r"(?<![\d.,:/-])(\d{1,2})\s*[-–]\s*(\d{1,2})(?![\d.,:/-])")  # «10-13 15-18», solo nella guida
_APERTURA = re.compile(r"\borar[io]\b|\bapert|\bapr(?:e|ono)\b|\bapertur|\bchius|\bchiud|\bvisitabil", re.IGNORECASE)
_TUTTI = re.compile(r"\b(?:tutti\s+i\s+giorni|ogni\s+giorno|tutta\s+la\s+settimana)\b", re.IGNORECASE)
_WEEKEND = re.compile(r"\bweek-?\s?end|\bfine\s+settimana", re.IGNORECASE)
_NEGATO = re.compile(r"\bchius[oaie]\b|\b(?:giorn[oi]|turno)\s+di\s+chiusura|\bnon\s+(?:è|e|apre|sono|aprono)\b|^\s*non\s+(?:il|la|di)\b"
                      # «chiude il lunedì» sì, «chiude alle 19:00» e «non chiude mai» no
                      r"|(?<!non )\bchiud(?:e|ono)\b(?!\s+(?:alle|dalle|ore|mai|\d))", re.IGNORECASE)
_TRANNE = re.compile(r"\btranne\b|\beccett|\besclus", re.IGNORECASE)
# «luoghi al chiuso», «stare all'aperto», «spazi chiusi»: parlano del posto, non dell'orario
_AL_COPERTO = re.compile(r"\ba\s+numero\s+chiuso|\bal\s+chiuso|\ball['’]aperto|\b(?:luoghi|spazi|posti|ambienti|attività)\s+(?:al\s+)?(?:chius|apert)\w*", re.IGNORECASE)
_ETICHETTA = re.compile(r"\bF\d{1,3}\b")
_PEZZI = re.compile(r"[;,()/]|:(?!\d)|\.\s|\s(?:ma|mentre)\s|\sed?\s(?=(?:è\s+|sono\s+)?(?:chius[oaie]|chiud|apert|apre)\b)")
_SIGLE_G = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]
_SIGLE_M = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"]


def _giro(a: int, b: int, n: int) -> set[int]:
    return {(a + i) % n for i in range((b - a) % n + 1)}


def _mesi_trovati(testo: str) -> list[re.Match]:
    """I mesi, senza «mar» quando è martedì: da solo conta come marzo solo accanto a un altro mese («feb-mar») o a una data."""
    return [m for m in _MESI.finditer(testo)
            if not (re.fullmatch(r"(?:\d+\s+)?mar\.?", m.group(0).strip(), re.IGNORECASE)
                    and (not m.group(1) or testo[max(0, m.start() - 1):m.start()] in (":", ".")))]


def _giorni_trovati(testo: str) -> list[re.Match]:
    occupati = [m.span() for m in _mesi_trovati(testo)]
    return [m for m in _GIORNI.finditer(testo) if not any(a < m.end() and m.start() < b for a, b in occupati)]


def _giorni(testo: str) -> set[int]:
    trovati = set(range(7)) if _TUTTI.search(testo) else {5, 6} if _WEEKEND.search(testo) else set()
    for m in _giorni_trovati(testo):
        a = _SIGLE_G.index(m.group(1).lower())
        trovati |= _giro(a, _SIGLE_G.index(m.group(2).lower()), 7) if m.group(2) else {a}
    return trovati


def _mesi(testo: str, estesi: bool) -> tuple[set[int], set[tuple[int, int]]]:
    """(mesi, date con il giorno). `estesi`: anche i mesi in mezzo a un intervallo (per ciò che la guida ammette)."""
    mesi, date = set(), set()
    for m in _mesi_trovati(testo):
        a = _SIGLE_M.index(m.group(2).lower())
        b = _SIGLE_M.index(m.group(4).lower()) if m.group(4) else a
        mesi |= _giro(a, b, 12) if estesi else {a, b}
        date |= {(int(g), x) for g, x in ((m.group(1), a), (m.group(3), b)) if g}
        prima = re.search(r"(\d{1,2})\s+e\s+$", testo[:m.start()])  # «21 e 22 giugno»
        if prima and m.group(1):
            date.add((int(prima.group(1)), a))
    return mesi, date


def _ore(testo: str, guida: bool = False) -> set[tuple[int, int]]:
    testo = _PREZZO.sub(" ", _DI_SERA.sub(lambda m: f"{m.group(1)} {int(m.group(2)) + 12}{m.group(3) or ''}", testo))
    ore = {(int(a or c), int(b or 0)) for a, b, c in _ORA.findall(testo)}
    if guida:
        ore |= {(int(x), 0) for coppia in _ORE_NUDE.findall(testo) for x in coppia}
    return ore


def per_esteso(orari: str) -> str:
    """«DOM 15:00-19:00» → «domenica 15:00-19:00», «apr-set» → «aprile-settembre»: le sigle si leggono male."""
    mesi = [m.span() for m in _mesi_trovati(orari)]

    def nome(testo: str, sigla: str, sigle: list[str], nomi: list[str]) -> str:
        return re.sub(sigla, lambda m: nomi[sigle.index(m.group(1).lower())]
                      if re.fullmatch(r"\w{3}v?\.?", m.group(0)) else m.group(0), testo, flags=re.IGNORECASE)

    pezzi, fine = [], 0
    for a, b in mesi:
        pezzi += [nome(orari[fine:a], _GIORNO, _SIGLE_G, GIORNI), nome(orari[a:b], _MESE, _SIGLE_M, MESI)]
        fine = b
    return "".join(pezzi) + nome(orari[fine:], _GIORNO, _SIGLE_G, GIORNI)


def _orari_di(passaggio: dict) -> str:
    orari = str((passaggio.get("info") or {}).get("orari") or "").strip()
    return "" if orari.startswith("+") else orari  # in qualche scheda il telefono è nel campo degli orari


def _tutto(passaggio: dict) -> str:
    return f"{passaggio.get('testo', '')}\n{_orari_di(passaggio)}"


_PARTE = re.compile(rf"{_GIORNO}\s+(?:sera|mattina|pomeriggio|a\s+(?:pranzo|cena))", re.IGNORECASE)
# «domani, lunedì 14 dicembre, il museo è chiuso»: la data dice di che giorno si parla, non è un periodo di apertura
_DATA_DEL_GIORNO = re.compile(rf"(\b(?:oggi|domani|dopodomani)\b|{_GIORNO})[\s,(]*\d{{1,2}}\s+{_MESE}(?:\s+\d{{4}})?", re.IGNORECASE)


_SOLO_GIORNO = re.compile(rf"(?:\s|\b(?:oggi|domani|dopodomani|il|la|di|nel|purtroppo|però|invece|quindi)\b|{_GIORNO})*", re.IGNORECASE)


def _aperti_e_chiusi(testo: str) -> tuple[list[set[int]], set[int]]:
    """(i giorni di apertura, un insieme per pezzo di frase; i giorni di chiusura). «Chiuso domenica sera» non chiude la domenica."""
    aperti, chiusi, inizio = [], set(), ""
    for pezzo in _PEZZI.split(_DATA_DEL_GIORNO.sub(r"\1", _AL_COPERTO.sub(" ", testo))):
        if not aperti and not chiusi and _SOLO_GIORNO.fullmatch(inizio + pezzo):
            inizio += pezzo + " "  # «Domani, lunedì, il museo è chiuso»: il giorno va con ciò che segue
            continue
        pezzo, inizio = inizio + pezzo, ""
        tranne = _TRANNE.search(pezzo)
        if tranne:
            fuori = _giorni(pezzo[tranne.start():])
            chiusi |= fuori
            pezzo = pezzo[:tranne.start()]
            aperti.append(_giorni(pezzo) - fuori)
        elif _NEGATO.search(pezzo):
            chiusi |= _giorni(_PARTE.sub(" ", pezzo))
        else:
            aperti.append(_giorni(pezzo))
    aperti.append(_giorni(inizio))
    # «tutti i giorni (chiuso il lunedì)»: l'eccezione può stare in un altro pezzo della frase
    return [a for a in (a - chiusi if len(a) == 7 else a for a in aperti) if a], chiusi


def _giorni_della_guida(passaggio: dict) -> tuple[set[int], set[int]]:
    """(giorni che si possono dire aperti, giorni aperti di sicuro). Con il solo giorno di chiusura gli altri sono aperti; con periodi
    diversi («Set-Feb: Mar-Dom, Mar-Ago: Lun-Dom») sono sicuri solo quelli comuni."""
    aperti, chiusi = _aperti_e_chiusi(_orari_di(passaggio))
    if not aperti and chiusi:
        aperti = [set(range(7)) - chiusi]
    altrove = _giorni(str(passaggio.get("testo", "")).replace(_orari_di(passaggio) or "\0", " "))
    return (set().union(*aperti) | altrove) - chiusi, set.intersection(*aperti) - chiusi if aperti else set()


_UN_GIORNO = re.compile(rf"(?<!dal )(?<!al )(?<!all')\b\d{{1,2}}[°º]?\s+{_MESE}(?!{_TRA}\d)", re.IGNORECASE)


def _mesi_chiusi_sbagliati(frase: str, guida: str, orari: str) -> bool:
    """«Chiusa da novembre ad aprile» è giusto se la guida dice aperto da maggio a ottobre; «chiuso a gennaio» no, se non parla di mesi."""
    # un giorno solo («chiuso il 25 dicembre») non chiude il mese: lo controllano le date
    pezzi = [_UN_GIORNO.sub(" ", p) for p in _PEZZI.split(_DATA_DEL_GIORNO.sub(r"\1", frase)) if _NEGATO.search(p)]
    chiusi = set().union(*(_mesi(p, True)[0] for p in pezzi))
    aperti = set().union(*(_mesi(p, True)[0] for p in _PEZZI.split(orari) if not _NEGATO.search(p)))
    return bool(chiusi & aperti) if aperti else not chiusi <= _mesi(guida, True)[0]


def _sbagliata(frase: str, passaggi: list[dict], detto: str) -> bool:
    """La frase ha un dato che nessuno dei passaggi contiene, o dice aperto un giorno di chiusura (o il contrario). I giorni e i mesi
    nominati dall'utente («sabato è aperta?») non contano se la guida non dice i giorni."""
    guida = "\n".join(_tutto(p) for p in passaggi)
    per_passaggio = [_giorni_della_guida(p) for p in passaggi]
    ammessi = set().union(*(a for a, _ in per_passaggio))
    sicuri = set.intersection(*(s for _, s in per_passaggio))
    aperti, chiusi = _aperti_e_chiusi(frase)
    detti = {_SIGLE_G.index(m.group(1).lower()) for m in _giorni_trovati(detto)}
    if set().union(*aperti) - ammessi - (detti if not sicuri else set()) or chiusi & sicuri:
        return True
    mesi_guida, date_guida = _mesi(guida, True)
    mesi_detti, date_dette = _mesi(detto, True)
    if _mesi_chiusi_sbagliati(frase, guida, "\n".join(_orari_di(p) for p in passaggi)):
        return True
    resto = " ; ".join(p for p in _PEZZI.split(_DATA_DEL_GIORNO.sub(r"\1", frase)) if not _NEGATO.search(p))
    mesi, date = _mesi(resto, False)
    return bool(mesi - mesi_guida - mesi_detti or date - date_guida - date_dette
                or _ore(frase) - _ore(guida, True) - _ore(detto))


def _incompleta(risposta: str, orari: str) -> bool:
    """La guida limita i mesi o i giorni e la risposta intera non ne dice nessuno: «la domenica 15-19» a dicembre inganna."""
    return bool(_mesi(orari, False)[0] and not _mesi(risposta, False)[0] or _giorni(orari) and not _giorni(risposta))


def con_giorni_per_esteso(risultato: dict) -> dict:
    """Il risultato di `cerca_luoghi` come lo vede il modello, con gli orari senza sigle («DOM» → «domenica»)."""
    passaggi = []
    for p in risultato.get("risultati", []):
        orari = _orari_di(p)
        if orari:
            p = {**p, "testo": str(p.get("testo", "")).replace(orari, per_esteso(orari)),
                 "info": {**p["info"], "orari": per_esteso(orari)}}
        passaggi.append(p)
    return {**risultato, "risultati": passaggi}


def _nominati(risposta: str, passaggi: dict[str, dict]) -> list[str]:
    """I passaggi di cui può parlare una frase senza etichetta: l'unico del turno, oppure quelli il cui nome è nella risposta."""
    if len(passaggi) == 1:
        return list(passaggi)
    parole = set(re.findall(r"\w+", risposta.lower()))
    return [e for e, p in passaggi.items() if p.get("nome") and set(re.findall(r"\w+", p["nome"].lower())) <= parole]


def correggi_orari(testo: str, passaggi: dict[str, dict], detto: str) -> str:
    """`passaggi`: etichetta («F1») → passaggio del turno; `detto`: messaggi dell'utente. Va prima della verifica delle citazioni."""
    if not passaggi:
        return testo
    messi: set[str] = set()

    def nuova(frase: str) -> str | None:
        """La frase da tenere, quella della guida al suo posto, oppure None per toglierla."""
        if not _APERTURA.search(_AL_COPERTO.sub(" ", frase)) or not (_giorni(frase) or _mesi(frase, False)[0] or _ore(frase)):
            return frase
        citati = [e for e in dict.fromkeys(_ETICHETTA.findall(frase)) if e in passaggi]
        incompleta = (len(citati) == 1 and citati[0] not in messi
                      and _incompleta(_DATA_DEL_GIORNO.sub(r"\1", testo), _orari_di(passaggi[citati[0]])))
        if not incompleta and not _sbagliata(frase, [passaggi[e] for e in citati or passaggi], detto):
            return frase
        con_orari = [e for e in citati or _nominati(testo, passaggi) if _orari_di(passaggi[e])]
        if len(con_orari) != 1 or con_orari[0] in messi:
            return None
        messi.add(con_orari[0])
        p = passaggi[con_orari[0]]
        nome = p.get("nome") or p.get("localita") or ""
        return f"{nome}, orari secondo la guida: {per_esteso(_orari_di(p))} [{con_orari[0]}] (possono non essere aggiornati)."

    return cambia_frasi(testo, nuova)

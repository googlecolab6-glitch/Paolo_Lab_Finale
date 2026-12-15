"""Aiuti alle ricerche del modello (2026-12-13): stesse chiamate a `cerca_luoghi`, con argomenti migliori.

Qwen3 8B sbaglia in modi ripetuti che il prompt non corregge: nei seguiti perde la località (k01), dentro il filtro di un paese
cerca «tradizioni friulane» (k03), con la pioggia cerca «attività indoor» e non chiama `meteo` né `distanza` (g01). Qui il codice
rifà la ricerca, e tiene il risultato del modello quando il nuovo non è migliore. Il modulo RAG non cambia.
"""
import logging
import re
from datetime import date, timedelta
from difflib import SequenceMatcher

from contratti_fvg.strumenti import e_errore

from agente_fvg.strumenti_mcp import Strumenti

log = logging.getLogger("agente_fvg")

_REGIONE = re.compile(r"^\s*(?:il\s+)?(?:friuli(?:[\s-]+venezia[\s-]+giulia)?|fvg|regione)\s*$", re.IGNORECASE)
_PER_LOCALITA = re.compile(r"pertinente per (.+?): la guida")
_REGIONALE = re.compile(r"\s*\b(?:friulan[aoie]|(?:del|in|nel)\s+friuli(?:[\s-]+venezia[\s-]+giulia)?)\b", re.IGNORECASE)
PIOGGIA = re.compile(r"\bpiogg|\bpiov|\bmaltempo|\bbrutto\s+tempo|\bal\s+(?:chiuso|coperto)|\bindoor|\bluoghi\s+(?:chiusi|coperti)",
                     re.IGNORECASE)
_TEMPO = re.compile(r"\bpiogg|\bpiov|\bmaltempo|\bmeteo\b|\bche\s+tempo|\bbel\s+tempo|\bbrutto\s+tempo", re.IGNORECASE)
_QUANDO = re.compile(r"(?<!\w)(oggi|domani|dopodomani|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)(?!\w)",
                     re.IGNORECASE)
_VICINANZE = re.compile(r"\bvicinanze|\bdintorni|\b(?:localit[àa]|paese|citt[àa]|posto)\s+vicin[ao]", re.IGNORECASE)


def _primi(risultato: dict) -> list[dict]:
    return [] if e_errore(risultato) else risultato.get("risultati") or []


# Parole che da sole non indicano una località: «un parco naturale» non è il Parco naturale delle Prealpi Giulie.
_GENERICHE = set("""centro periferia borgo parco naturale regionale riserva monte monti valle lago laguna litorale villa castello forte
    passo sella santuario sentiero rifugio terme santa santo sotto sopra nord sud est ovest friuli venezia giulia friulano italia
    dei del della delle degli""".split())
_COMUNI = set("""gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre lunedì martedì mercoledì
    giovedì venerdì sabato domenica natale capodanno pasqua ferragosto epifania""".split())
_QUARTIERE = re.compile(r"^(?:centro|periferia(?:\s+\w+)?)\s+di\s+", re.IGNORECASE)
SOMIGLIANZA = 0.8  # «gorizzia», «udin», «sauirs»: chi scrive male nomina comunque la località


def e_nominata(localita: str, testo: str) -> bool:
    chiave = next((p for p in re.findall(r"\w{4,}", localita.lower()) if p not in _GENERICHE), None)
    return chiave is not None and any(w == chiave or w[0] == chiave[0] and SequenceMatcher(None, w, chiave).ratio() >= SOMIGLIANZA
                                      for w in re.findall(r"\w{4,}", testo.lower()) if w not in _GENERICHE)


ALTROVE = "altrove"  # l'utente nomina un luogo che non è una località della guida («a Caorle», «a Sistiana»)
_A_UN_LUOGO = re.compile(r"\b(?:[Aa]d?|[Dd]i|[Dd]a|[Ii]n)\s+(?!Friuli)[A-ZÀ-Ý]\w{3,}|@\w")


async def localita_nel_messaggio(messaggio: str, strumenti: Strumenti) -> str | None:
    """La località che l'utente nomina, anche in minuscolo o con un refuso: la riconosce il RAG, qui si controlla che nel
    messaggio ci sia davvero. `ALTROVE` se il luogo c'è ma la guida non ha la sua pagina."""
    risultato = await strumenti.chiama("cerca_luoghi", {"query": messaggio})
    if e_errore(risultato):
        m = _PER_LOCALITA.search(str(risultato.get("messaggio", "")))
        nomi = [m.group(1)] if m else []
    else:
        nomi = [_QUARTIERE.sub("", str(p.get("localita") or "")) for p in _primi(risultato)]
    trovata = next((n for n in nomi if e_nominata(n, messaggio)), None)
    if trovata:
        return trovata
    fuori = (e_errore(risultato) and risultato.get("errore") != "nessun_risultato") or "non descrive" in str(risultato.get("nota") or "")
    return ALTROVE if fuori or _A_UN_LUOGO.search(messaggio) else None


_LUOGO_DETTO = re.compile(r"(?i:\b(?:ad?|da|di|in|e|tra|fra|per))\s+([A-ZÀ-Ý]\w{3,})")


def _rifiutata(localita: str, detto: str) -> bool:
    """«non mi piace Udine», «non vado a Udine», «basta Udine»; «a Udine, non voglio spendere troppo» no."""
    return any(e_nominata(localita, m.group(1)) for m in re.finditer(
        r"\b(?:non\s+(?:mi\s+piace|voglio\s+(?:andare|tornare)|vado|andiamo|torno)|basta(?:\s+con)?)\s+(?:pi[uù]\s+)?(?:ad?\s+)?(\w{4,})",
        detto, re.IGNORECASE))


async def _nomina_un_altra(localita: str, detto: str, strumenti: Strumenti) -> bool:
    """«quanto dista Udine da Gorizia?»: due località, non si sa quale. «a Monfalcone con Marco», «di Miramare a Trieste» no: il
    secondo nome non è una località della guida."""
    for nome in dict.fromkeys(_LUOGO_DETTO.findall(detto)):
        if nome.lower() not in _GENERICHE | _COMUNI and not e_nominata(localita, nome) and nome.lower() not in localita.lower():
            if not e_errore(await strumenti.chiama("cerca_luoghi", {"query": "cosa vedere", "localita": nome})):
                return True
    return False


def _nomi_propri(messaggio: str) -> list[str]:
    """Le parole con la maiuscola che non iniziano una frase, esclusi i mesi e la regione: luoghi, persone, monumenti."""
    return [m.group(0) for m in re.finditer(r"(?<=[a-zà-ù,;'’@] )(?<!\bcon )[A-ZÀ-Ý]\w{3,}", messaggio)
            if m.group(0).lower() not in _GENERICHE | _COMUNI]


async def con_la_localita_del_discorso(argomenti: dict, risultato: dict, messaggio: str, detti: list[str], allarga: re.Pattern,
                                       strumenti: Strumenti) -> tuple[dict, dict]:
    """k01: dopo «andiamo a Monfalcone», «qualche festival a giugno?» va cercato a Monfalcone. `detti`: i messaggi prima
    dell'utente, dal più recente. Vale la ricerca del modello se l'utente allarga alla regione, se nomina un luogo, se il primo
    passaggio è proprio ciò che si chiede per nome («la Grotta Gigante quando apre?») o se nella località non c'è niente."""
    localita = argomenti.get("localita")
    if not detti or argomenti.get("vicino_a") or (localita and not _REGIONE.match(str(localita))) or allarga.search(messaggio):
        return argomenti, risultato
    for p in _primi(risultato)[:1]:
        parole = {w for w in re.findall(r"\w{4,}", str(p.get("nome") or "").lower())}
        if parole and parole <= set(re.findall(r"\w+", f"{messaggio} {argomenti.get('query', '')}".lower())):
            return argomenti, risultato
    cercati = [n for n in _nomi_propri(str(argomenti.get("query") or "")) if n.lower() in messaggio.lower()]
    if cercati or _nomi_propri(messaggio) or await localita_nel_messaggio(messaggio, strumenti):
        return argomenti, risultato
    for detto in detti:
        trovata = await localita_nel_messaggio(detto, strumenti)
        if trovata == ALTROVE or trovata and _rifiutata(trovata, detto):
            break
        if trovata:
            if await _nomina_un_altra(trovata, detto, strumenti):
                break
            nuovi = {**argomenti, "localita": trovata}
            nuovi.pop("k", None)  # quanti passaggi lo decide il RAG
            nuovo = await strumenti.chiama("cerca_luoghi", nuovi)
            if all(p.get("sezione") == "Nei dintorni" for p in _primi(nuovo)):  # anche se è vuoto: lì non c'è ciò che chiede
                break
            log.info("Seguito senza località: cercato a %r", trovata)
            return nuovi, nuovo
        if allarga.search(detto):
            break
    return argomenti, risultato


# «tornando al primo posto», «nella prima località», «al primo posto c'è…?» a inizio frase; non «quando torno a Udine, qual è il
# primo posto da vedere?» né «il castello è al primo posto?».
_PRIMO_POSTO = re.compile(r"(?:\b(?:ri)?torn\w*\s+(?:(?:un\s+attimo|un\s+momento|ora|adesso|invece)\s+)?(?:al|nel)(?:la)?|\bnel(?:la)?"
                          r"|^\s*(?:(?:e|ma|invece)\s+)*al(?:la)?)\s+prim[oa]\s+(?:posto|luogo|localit[àa]|tappa|paese|citt[àa])\b", re.IGNORECASE)


async def primo_posto(argomenti: dict, risultato: dict, messaggio: str, storia: list[tuple[str, str]], strumenti: Strumenti) -> tuple[dict, dict]:
    """k01: «tornando al primo posto, c'è un castello?» è la località della prima domanda, anche se l'ha nominata solo l'assistente
    («tempio del dio Mitra» → Duino). `storia`: (messaggio dell'utente, risposta) dal più vecchio. Si cerca solo nel primo scambio."""
    if not storia or not _PRIMO_POSTO.search(messaggio):
        return argomenti, risultato
    domanda, risposta = storia[0]
    trovati = _primi(await strumenti.chiama("cerca_luoghi", {"query": domanda}))
    prima = next((n for p in trovati if (n := _QUARTIERE.sub("", str(p.get("localita") or ""))) and e_nominata(n, f"{domanda} {risposta}")), None)
    if prima is None or prima == argomenti.get("localita"):
        return argomenti, risultato
    nuovi = {**argomenti, "localita": prima}
    nuovo = await strumenti.chiama("cerca_luoghi", nuovi)
    if not _primi(nuovo):
        return argomenti, risultato
    log.info("Primo posto della conversazione: %r", prima)
    return nuovi, nuovo


async def senza_aggettivo_regionale(argomenti: dict, risultato: dict, strumenti: Strumenti) -> dict:
    """k03: «museo delle tradizioni friulane» con il filtro Tolmezzo dà Palazzo Frisacco (0,54); senza «friulane», che in un paese del
    Friuli non distingue niente, dà il museo carnico (0,60). Il passaggio nuovo si aggiunge in testa solo se è migliore."""
    query = str(argomenti.get("query") or "")
    pulita = _REGIONALE.sub("", query).strip()
    if not argomenti.get("localita") or not pulita or pulita == query or (
            e_errore(risultato) and risultato.get("errore") != "nessun_risultato"):
        return risultato
    nuovi = _primi(await strumenti.chiama("cerca_luoghi", {**argomenti, "query": pulita}))
    vecchi = _primi(risultato)
    if not nuovi or any(p.get("id") == nuovi[0].get("id") for p in vecchi):
        return risultato
    if vecchi and (nuovi[0].get("punteggio") or 0) <= (vecchi[0].get("punteggio") or 0):
        return risultato
    log.info("Ricerca ripetuta senza aggettivo regionale: %r", pulita)
    return {**({} if e_errore(risultato) else risultato), "risultati": [nuovi[0], *vecchi]}


_CAMBIA_LUOGO = re.compile(r"\bscus|\bintendevo|\bvolevo\s+dire|\banzi\b|\binvece\b|\bsono\s+a|^\s*(?:e|allora)\s+ad?\s", re.IGNORECASE)
_PRONOME = re.compile(r"\b(?:uno|una|quello|quella)\b(?=\s+(?:su|sul|sulla|sulle|sugli|sui|di|del|della|dei|delle|con|per|dove|che)\b)", re.IGNORECASE)
_CATEGORIA = re.compile(r"\b(muse[oi]|castell[oi]|chies[ae]|ristorant[ei]|trattori[ae]|alberg(?:o|hi)|hotel|fest[ae]|sagr[ae]|festival|spiagg(?:ia|e)"
                        r"|sentier[oi]|lag(?:o|hi)|grott[ae]|parc(?:o|hi)|mercat(?:o|i))\b", re.IGNORECASE)
_AVVIO = re.compile(r"^\s*(?:(?:e|ed|allora|no|scusa|ok|ma)\b[\s,]*)+", re.IGNORECASE)
_IN_UN_LUOGO = re.compile(r"\s+ad?\s+[A-ZÀ-Ý][\w'’-]*(?:\s+(?:del|di|al)\s+[A-ZÀ-Ý][\w'’-]*)?")


def domanda_di_prima(detti: list[str]) -> str:
    """La richiesta del messaggio prima, senza il suo luogo e con il pronome sciolto: «allora uno sulle tradizioni friulane» dopo
    «c'è un museo egizio a Udine?» → «museo sulle tradizioni friulane»."""
    domanda = _IN_UN_LUOGO.sub("", _AVVIO.sub("", detti[0])).strip(" ?!.")
    categoria = next((m.group(1).lower() for d in detti[1:3] if (m := _CATEGORIA.search(d))), None)
    return _PRONOME.sub(categoria, domanda) if categoria else domanda


_DI_CONTORNO = set("""scusa scusami scusate intendevo volevo dire anzi invece sono allora quindi vado andiamo siamo
    sbagliato errore correggo però pero realtà realta oggi adesso domani subito""".split())


def _altro_da_chiedere(messaggio: str, localita: str) -> bool:
    """«scusa, a Tolmezzo c'è un campeggio?» è una domanda nuova, non il cambio di luogo di quella prima."""
    altre = [w for w in re.findall(r"\w{4,}", messaggio.lower()) if w not in _DI_CONTORNO and not e_nominata(localita, w)
             and w not in localita.lower()]
    return bool(altre)


async def corretto_il_luogo(argomenti: dict, risultato: dict, messaggio: str, detti: list[str], strumenti: Strumenti) -> tuple[dict, dict]:
    """k03: con «no scusa, sono a Tolmezzo» l'utente cambia solo il luogo dell'ultima domanda, ma il modello a volte ripete quella
    prima ancora («museo egizio»). Se la sua ricerca è vuota si prova l'ultima domanda nel luogo nuovo."""
    localita = argomenti.get("localita")
    if (not detti or not localita or risultato.get("errore") != "nessun_risultato" or len(messaggio.split()) > 7
            or not _CAMBIA_LUOGO.search(messaggio) or not e_nominata(str(localita), messaggio)
            or _altro_da_chiedere(messaggio, str(localita))):
        return argomenti, risultato
    nuovi = {"query": domanda_di_prima(detti), "localita": localita}
    nuovo = await senza_aggettivo_regionale(nuovi, await strumenti.chiama("cerca_luoghi", nuovi), strumenti)
    if not _primi(nuovo):
        return argomenti, risultato
    log.info("Luogo corretto dall'utente: ripetuta l'ultima domanda, %r a %r", nuovi["query"], localita)
    return nuovi, nuovo


_GIORNI = ["luned", "marted", "mercoled", "gioved", "venerd", "sabat", "domenic"]


def _data(parola: str, oggi: date) -> date | None:
    p = parola.strip().lower()
    if p in ("oggi", "domani", "dopodomani"):
        return oggi + timedelta(days=("oggi", "domani", "dopodomani").index(p))
    for i, g in enumerate(_GIORNI):
        if p.startswith(g):
            return oggi + timedelta(days=(i - oggi.weekday()) % 7)
    try:
        return date.fromisoformat(p)
    except ValueError:
        return None


_PIU_GIORNI = re.compile(r"\bdopo\b|\bsuccessiv|\bfine\s+settimana|\bweek-?\s?end|\bgiorni\b|\bin\s+poi\b|\bprossim|\bsettimana\b", re.IGNORECASE)


def giorno_detto(argomenti: dict, messaggio: str, oggi: date) -> dict:
    """g01: per «Sabato prevedo di visitare…» il modello chiedeva il meteo di «domani». Se il messaggio nomina un giorno solo, e non è
    quello passato a `meteo`, vale la parola dell'utente. «domani» detto di venerdì per «sabato» è lo stesso giorno: resta."""
    detti = {m.group(1).lower() for m in _QUANDO.finditer(messaggio)}
    if len(detti) > 1:  # «oggi sto pianificando: che tempo fa sabato?»
        detti.discard("oggi")
    if len(detti) != 1 or detti == {"oggi"} or re.search(r"\d", messaggio) or _PIU_GIORNI.search(messaggio) or not isinstance(argomenti.get("data"), str):
        return argomenti
    detto = detti.pop()
    if _data(argomenti["data"], oggi) == _data(detto, oggi):
        return argomenti
    log.info("Giorno del meteo corretto: %r -> %r", argomenti["data"], detto)
    return {**argomenti, "data": detto}


async def al_coperto(argomenti: dict, risultato: dict, strumenti: Strumenti) -> dict:
    """g01: «attività indoor» a Cividale non trova niente, «cosa vedere a Cividale se piove» sì (Tempietto, Duomo, Palazzo Pretorio)."""
    localita = argomenti.get("localita")
    if not localita or risultato.get("errore") != "nessun_risultato" or not PIOGGIA.search(str(argomenti.get("query") or "")):
        return risultato
    nuovo = await strumenti.chiama("cerca_luoghi", {"query": f"cosa vedere a {localita} se piove", "localita": localita})
    if not _primi(nuovo):
        return risultato
    log.info("Ricerca al coperto ripetuta per %r", localita)
    return {**nuovo, "nota": "La guida non ha una pagina su cosa fare con la pioggia: questi sono i luoghi da vedere più adatti."}


_NON_PIOVE = re.compile(r"\b(?:non\s+piov|senza\s+pioggia|(?:non|niente)\s+(?:c['’]è\s+)?pioggia)", re.IGNORECASE)


async def senza_posti_all_aperto(argomenti: dict, risultato: dict, messaggio: str, strumenti: Strumenti) -> tuple[dict, dict]:
    """g01: con la pioggia il modello proponeva il Ponte del Diavolo «per una passeggiata al coperto». Se l'utente parla di pioggia e tra i
    risultati c'è un posto all'aperto, la ricerca si rifà con il filtro `al_coperto`, che il modello non sempre mette."""
    if (argomenti.get("al_coperto") or not PIOGGIA.search(messaggio) or _NON_PIOVE.search(messaggio)
            or all(p.get("al_coperto") != "no" for p in _primi(risultato))):
        return argomenti, risultato
    nuovi = {**argomenti, "al_coperto": True}
    nuovo = await strumenti.chiama("cerca_luoghi", nuovi)
    if not _primi(nuovo):
        return argomenti, risultato
    log.info("Posti all'aperto tolti per la pioggia: %r", argomenti.get("query"))
    return nuovi, nuovo


async def posti_al_chiuso(argomenti: dict, risultato: dict, messaggio: str, strumenti: Strumenti) -> tuple[dict, dict]:
    """A7, prova vera del 2026-12-14: «cosa vedo se piove?» a Grado cercato in «Cosa fare» dava spiagge e ciclovia, che nella guida non sono
    segnate né al chiuso né all'aperto. Se nessun risultato è di sicuro al chiuso si cerca fra i luoghi da vedere; vale solo se lì ce n'è uno."""
    localita = argomenti.get("localita")
    if (not localita or not PIOGGIA.search(messaggio) or _NON_PIOVE.search(messaggio) or not _CHIEDE_LUOGHI.search(messaggio)
            or re.search(r"\bmangi", messaggio, re.IGNORECASE) or any(p.get("al_coperto") == "sì" for p in _primi(risultato))):
        return argomenti, risultato
    nuovi = {"query": "cosa vedere", "localita": localita, "al_coperto": True}
    nuovo = await strumenti.chiama("cerca_luoghi", nuovi)
    al_chiuso = [p for p in _primi(nuovo) if p.get("al_coperto") == "sì"]
    if not al_chiuso:
        return argomenti, risultato
    if len(al_chiuso) > 1:  # bastano questi: via gli incerti, come la Laguna di Grado
        nuovo = {**nuovo, "risultati": al_chiuso}
    log.info("Posti al chiuso cercati fra i luoghi da vedere di %r", localita)
    return nuovi, nuovo


async def chiamate_mancanti(messaggio: str, localita: str, gia_chiamati: set[str], vicina_trovata: bool,
                            strumenti: Strumenti) -> list[tuple[str, dict]]:
    """g01: gli strumenti che la domanda richiede e il modello spesso dimentica: `meteo` se c'è un giorno e si parla del tempo;
    per «una località nelle vicinanze» una ricerca lì intorno e la `distanza` dalla prima che si trova, se il modello non ne ha
    già trovata una davvero vicina (`vicina_trovata`: in una prova aveva scelto Spilimbergo, a 41 km)."""
    chiamate: list[tuple[str, dict]] = []
    quando = _QUANDO.search(messaggio)
    if "meteo" not in gia_chiamati and quando and _TEMPO.search(messaggio):
        chiamate.append(("meteo", {"localita": localita, "data": quando.group(1).lower()}))
    if not vicina_trovata and _VICINANZE.search(messaggio):
        cosa = "musei" if PIOGGIA.search(messaggio) else "cosa vedere"
        argomenti = {"query": f"{cosa} vicino a {localita}"}
        altre = [p["localita"] for p in _primi(await strumenti.chiama("cerca_luoghi", argomenti)) if p.get("localita") != localita]
        if altre:
            chiamate += [("cerca_luoghi", argomenti), ("distanza", {"da": localita, "a": altre[0]})]
    return chiamate


# «cosa vedo se piove?», «che cosa facciamo», «dove si mangia»: servono i luoghi della guida. «Cosa dice il meteo» e «che tempo fa» no.
_CHIEDE_LUOGHI = re.compile(r"\bcos[ae]\b[^.?!]{0,25}\b(?:ved\w+|fare|faccio|facciamo|visit\w+)\b|\b(?:dove|cosa)\b[^.?!]{0,25}\bmangi\w+"
                            r"|\bmuse[oi]\b|\bvisitare\b|\bper\s+mangiare\b", re.IGNORECASE)
# «[F1]», «F2», e anche «([F])» senza numero (batteria del 2026-12-15, c02)
_CITA = re.compile(r"\[\s*F\s*\d*\s*\]|\[\s*F\d|\bF\d{1,3}\b")


def ricerca_dimenticata(messaggio: str, bozza: str, chiamati: list, seguito: bool = False) -> dict | None:
    """Test manuali del 2026-12-14 (A7): per «ok andiamo a Grado: cosa vedo se piove?» il modello chiamava solo `meteo` e inventava quattro
    posti con citazioni finte. Se nessuno ha cercato nella guida e la domanda chiede luoghi, o la bozza cita passaggi mai ricevuti, la
    ricerca la aggiunge il codice, nella località del meteo. Batteria del 2026-12-15 (c02, Aquileia → «e per mangiare pesce?»): senza meteo,
    in un seguito (`seguito`) si cerca il messaggio senza località, che poi `con_la_localita_del_discorso` prende dalla conversazione.
    None = non serve o non si sa dove cercare."""
    if any(c.nome == "cerca_luoghi" for c in chiamati) or not (_CHIEDE_LUOGHI.search(messaggio) or _CITA.search(bozza)):
        return None
    luoghi = [str(c.argomenti["localita"]) for c in chiamati if c.nome == "meteo" and c.esito == "ok" and c.argomenti.get("localita")]
    if not luoghi:
        return {"query": messaggio} if seguito else None
    return {"query": "dove mangiare" if re.search(r"\bmangi", messaggio, re.IGNORECASE) else "cosa vedere", "localita": luoghi[-1]}

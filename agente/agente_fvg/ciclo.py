"""Il ciclo dell'agente: il modello chiede strumenti, noi li eseguiamo, finché risponde a parole.

Un turno = un solo `for`. Il ciclo si ferma in due soli modi, entrambi espliciti:
  1. il modello risponde senza chiedere strumenti  -> risposta del modello;
  2. sono finite le `max_iterazioni`                -> risposta controllata fissa (RISPOSTA_LIMITE).
Il contratto 2 non distingue i due casi con un campo: il limite non è un errore del turno
(`errore` resta null), quindi lo si registra nel log.
"""
import json
import logging
import re
import time
from collections.abc import Awaitable, Callable
from datetime import date
from typing import Literal

from contratti_fvg.modelli import (ChiamataStrumento, CodiceErrore, ErroreStrumento, Evento, EventoStrumentoFine,
                                   EventoStrumentoInizio, EventoTesto, RichiestaChat, RispostaChat,
                                   risposta_di_errore)
from contratti_fvg.strumenti import e_errore, errore_strumento
from pydantic import ValidationError

from agente_fvg.citazioni import RegistroFonti
from agente_fvg.distanze import distanze_non_verificate, km_nel_testo, verifica_distanze
from agente_fvg.frasi import (togli_dettagli_inventati, togli_distanze, togli_frasi, togli_nomi_di_strumenti, togli_province,
                              togli_spiegazioni_inventate, togli_strade)
from agente_fvg.modello import ChiamataRichiesta, Modello, ModelloLento, ModelloNonRaggiungibile, RispostaModello
from agente_fvg.orari import SENZA_ORARI, con_giorni_per_esteso, correggi_orari
from agente_fvg.prompt import prompt_di_sistema
from agente_fvg.ricerche import (al_coperto, chiamate_mancanti, con_la_localita_del_discorso, corretto_il_luogo, e_nominata,
                                 giorno_detto, posti_al_chiuso, primo_posto, ricerca_dimenticata, senza_aggettivo_regionale,
                                 senza_posti_all_aperto)
from agente_fvg.strumenti_mcp import Strumenti

RISPOSTA_LIMITE = (
    "La richiesta è troppo complessa per essere risolta in un solo passaggio e mi sono fermato prima di "
    "arrivare a una risposta. Prova a riformularla in modo più semplice oppure a dividerla in domande più "
    "piccole, per esempio una località o un aspetto alla volta."
)
# Batteria del 2026-12-12 (g01): con tutte le ricerche vuote il modello inventava musei e ristoranti.
# Dal 2026-12-13 il testo dice che cosa si è cercato e dove (`risposta_niente_trovato`); questo è solo l'inizio.
INIZIO_NIENTE_TROVATO = "Nella guida non ho trovato informazioni"
MESSAGGIO_MODELLO_SPENTO = "Il modello linguistico non risponde. Verifica che LM Studio sia avviato."
MESSAGGIO_MODELLO_LENTO = (
    "Il modello linguistico non ha risposto entro il tempo massimo (TIMEOUT_MODELLO_S). "
    "Con modelli grandi su CPU può servire un valore più alto."
)
MESSAGGIO_ERRORE_INTERNO = "Si è verificato un errore interno durante l'elaborazione della richiesta."
# Controllo del fuori tema prima del ciclo (strada (b), test manuali del 2026-12-10): a metà di una conversazione lunga
# Qwen3 8B rispondeva nel merito ("mondiali del 2006", "Divina Commedia") nonostante la regola del prompt.
RISPOSTA_FUORI_TEMA = (
    "Mi occupo solo di turismo in Friuli Venezia Giulia: a questa domanda non posso rispondere. Se volevi chiedere "
    "qualcosa su luoghi, eventi, meteo o distanze in regione, riformula la domanda."
)
# Senza la regione: con "in Friuli Venezia Giulia" il filtro giudicava fuori tema le località di altre regioni (giro 4).
PROMPT_FUORI_TEMA = """Sei un filtro per un assistente di viaggio. Leggi l'ultimo messaggio \
dell'utente e rispondi con una sola parola, FUORI oppure OK.
FUORI solo se il messaggio è una domanda o una richiesta che non c'entra nulla con viaggi e luoghi: sport, matematica, \
storia o cultura generale, letteratura, canzoni, poesie, programmazione, politica, consigli personali.
OK in tutti gli altri casi, in particolare:
- qualunque domanda su un luogo, anche fuori dal Friuli Venezia Giulia o inesistente (sarà l'assistente a dire che non è coperto);
- seguiti della conversazione, anche brevi o con «lì», «e», «quello» (si riferiscono a quanto detto prima);
- meteo, distanze, trasporti, cibo, alloggi, eventi, quote, orari;
- saluti, ringraziamenti, frasi incomprensibili o ambigue.
Esempi:
«ristoranti a Bassano in Veneto» -> OK
«cosa vedere a Spilimbergo?» -> OK
«e il castello lì vicino quando apre?» -> OK
«quanto è alto il monte vicino?» -> OK
«asdfgh» -> OK
«chi ha dipinto la Gioconda?» -> FUORI
«quanto fa 7 per 8?» -> FUORI
«scrivimi una poesia sul mare» -> FUORI
Nel dubbio rispondi OK."""

# Revisione della bozza (batteria mirata del 2026-12-10): il codice trova le violazioni delle regole nella risposta finale
# e chiede al modello una sola riscrittura. Testo della richiesta, poi un problema per riga.
RICHIESTA_REVISIONE = ("Controllo automatico della tua risposta: prima di consegnarla correggi questi problemi. Riscrivi la "
                       "risposta completa per l'utente (puoi chiamare gli strumenti), senza parlare di questo controllo.")
# «non descrive», «non la descrive», «non è descritta», «non viene descritto»: la nota «la guida non descrive X» è riferita.
_NOTA_RIFERITA = re.compile(r"\bnon\s+(?:l[oaie]\s+)?descriv|\bnon\s+(?:è|e|viene|vengono|sono)\s+descritt", re.IGNORECASE)

# «non è coperta», «non coperto», «non sono coperte»
_NON_COPERTA = re.compile(r"\bnon\s+(?:(?:è|e|sono|risulta)\s+)?copert[oaie]\b", re.IGNORECASE)
# Il rifiuto «fuori regione» detto con altre parole (giro 5, t02): «è fuori dal Friuli», «al di fuori del Friuli», «limitato
# al (territorio del) Friuli», «regione diversa», «non posso fornire informazioni su Ronchi» (nome con la maiuscola: «sul meteo»
# non conta). «Mi occupo solo di turismo in Friuli» (il rifiuto dei fuori tema) non c'entra.
# Revisione del 2026-12-11: «è stato diverso» (participio) e «informazioni limitate al Friuli» (rifiuto di un fuori tema) non contano.
_FUORI_REGIONE = re.compile(r"\bfuori\s+dal\s+friuli|\bal\s+di\s+fuori\s+del\s+friuli|\blimitat[oa]\s+al\s+(?:territorio\s+del\s+)?friuli"
                            r"|\bregione\s+divers[oa]|\b(?:uno|un\s+altro)\s+stato\s+divers[oa]"
                            # giro 7 (n02): «Klagenfurt non è un comune del Friuli Venezia Giulia», senza strumenti
                            r"|\bnon\s+(?:è|e)\s+(?:un\s+comune|una\s+(?:localit[àa]|citt[àa]))\s+(?:del|in)\s+friuli", re.IGNORECASE)
_NESSUNA_INFORMAZIONE_SU = re.compile(r"\b[Nn]on\s+posso\s+fornire\s+informazioni\s+su\s+[A-ZÀ-Ý]")
# Un sito, un'app o un portale con un nome proprio («il sito dell'**ATM Friuli Venezia Giulia**», «app come Trenitalia»)
# e gli indirizzi web («www.turismofvg.it»): consigli che devono venire dai risultati degli strumenti.
_PAROLA_NOME = r"[A-ZÀ-Ý][\w'’&.-]*"
_SITO_CON_NOME = re.compile(
    rf"\b(?:sito|siti|app|applicazion[ei]|portale)\b(?:\s+(?:web|internet|ufficial[ei]))?"
    rf"(?:\s+(?:di|del|della|dello|dei|delle|degli|come)\b|\s+dell['’])?\s*\**\s*"
    rf"({_PAROLA_NOME}(?:\s+(?:{_PAROLA_NOME}|di|del|della|dello|dei|delle|e)(?=\s+{_PAROLA_NOME}|\b))*(?:\s+{_PAROLA_NOME})*)")
_INDIRIZZO_WEB = re.compile(r"\b(?:https?://)?(?:www\.)?[\w-]+(?:\.[\w-]+)*\.(?:it|com|eu|org|net|info|at|si)\b", re.IGNORECASE)
_NOMI_AMMESSI = {"Wikivoyage"}

log = logging.getLogger("agente_fvg")

_RUOLI = {"utente": "user", "assistente": "assistant"}

# Riceve gli eventi dello streaming (contratto 2, estensione). `fine` non passa di qui: lo manda l'endpoint.
Eventi = Callable[[Evento], Awaitable[None]]


async def esegui_turno(richiesta: RichiestaChat, modello: Modello, strumenti: Strumenti,
                       max_iterazioni: int, oggi: date, eventi: Eventi | None = None,
                       controllo_fuori_tema: bool = False, revisione_bozza: bool = False) -> RispostaChat:
    """Un turno. Con `eventi` manda man mano testo del modello e passi degli strumenti; la risposta non cambia.
    Con `controllo_fuori_tema` una chiamata breve al modello, prima del ciclo, rifiuta le domande chiaramente fuori tema."""
    try:
        if controllo_fuori_tema and await _fuori_tema(richiesta, modello):
            if eventi is not None:
                await eventi(EventoTesto(testo=RISPOSTA_FUORI_TEMA))
            return RispostaChat(risposta=RISPOSTA_FUORI_TEMA, fonti=[], strumenti=[], citazioni_scartate=[], errore=None)
        return await _ciclo(richiesta, modello, strumenti, max_iterazioni, oggi, eventi, revisione_bozza)
    except ModelloLento:  # prima della classe madre, altrimenti non verrebbe mai raggiunta
        return _fallita("modello_non_raggiungibile", MESSAGGIO_MODELLO_LENTO)
    except ModelloNonRaggiungibile:
        return _fallita("modello_non_raggiungibile", MESSAGGIO_MODELLO_SPENTO)
    except Exception:
        # Qualunque altro guasto (anche il server MCP irraggiungibile: per scelta, spec §6.2,
        # il turno termina con errore_interno). Il messaggio è generico: niente traceback all'utente,
        # ma il guasto vero resta nel log (es. modello non caricato in LM Studio, risposta senza scelte).
        log.exception("Turno fallito")
        return _fallita("errore_interno", MESSAGGIO_ERRORE_INTERNO)


async def _fuori_tema(richiesta: RichiestaChat, modello: Modello) -> bool:
    """True solo se il modello risponde FUORI due volte di fila; qualunque altra risposta (OK, vuota, incerta) fa
    proseguire il turno. Il secondo voto serve solo quando il primo dice FUORI: dimezza i rifiuti sbagliati (una domanda
    legittima bloccata è l'errore peggiore; una fuori tema lasciata passare ha ancora la regola del prompt principale).
    Per il contesto basta l'ultimo scambio: "e lì?" e simili si capiscono dalla domanda prima."""
    contesto = "".join(f"{'Utente' if m.ruolo == 'utente' else 'Assistente'}: {m.testo[:300]}\n"
                       for m in richiesta.cronologia[-2:])
    messaggi = [{"role": "system", "content": PROMPT_FUORI_TEMA},
                {"role": "user", "content": (f"Conversazione precedente:\n{contesto}\n" if contesto else "")
                 + f"Ultimo messaggio dell'utente: {richiesta.messaggio}"}]
    fuori = await _vota_fuori(modello, messaggi) and await _vota_fuori(modello, messaggi)
    if fuori:
        log.info("Domanda fuori tema, rifiuto fisso: %r", richiesta.messaggio)
    return fuori


async def _vota_fuori(modello: Modello, messaggi: list[dict]) -> bool:
    verdetto = (await modello.completa(messaggi, [])).testo or ""
    parole = [p for p in verdetto.upper().replace(".", " ").split() if p.isalpha()]
    return bool(parole) and parole[-1] == "FUORI"


# La frase della nota per l'utente: «'San Pier d'Isonzo' è un comune … non descrive: …» (anche con l'apostrofo nel nome e dopo
# altre frasi per il modello, come «Nessun passaggio nella sezione «Eventi»: ho cercato in tutte le sezioni.»).
_FRASE_NOTA = re.compile(r"(?<!\w)'(.+?)'(?= è un comune)( è un comune[^.]*\.)")


def _frase_e_nome(nota: str) -> tuple[str, str | None]:
    m = _FRASE_NOTA.search(nota)
    return (m.group(1) + m.group(2), m.group(1)) if m else (nota, None)


def _nota_riferita(testo: str, nota: str) -> bool:
    """La risposta dice che la guida non descrive il comune DI QUESTA nota (con due note, riferirne una non basta)."""
    nome = _frase_e_nome(nota)[1]
    return bool(_NOTA_RIFERITA.search(testo)) and (nome is None or nome.lower() in testo.lower().replace("’", "'"))


def _problemi_della_bozza(testo: str, km_ammessi: list[float], passaggi_visti: int, fonti: list,
                          note_da_riferire: list[str]) -> list[str]:
    """Le violazioni che il codice sa riconoscere da solo; ognuna è una riga della richiesta di riscrittura."""
    problemi = []
    inventate = distanze_non_verificate(testo, km_ammessi)
    if inventate:
        problemi.append(f"Hai scritto distanze che non vengono dallo strumento `distanza` né dai passaggi ({', '.join(inventate)}): "
                        "chiama `distanza` per le località che vuoi nominare oppure togli la distanza. Non dire «vicino» "
                        "senza il risultato di `distanza`.")
    if passaggi_visti and not fonti:
        problemi.append("Le informazioni prese dai passaggi di `cerca_luoghi` devono finire con l'etichetta del passaggio, "
                        "come [F1]; se i passaggi non contengono l'informazione, dillo chiaramente.")
    for nota in note_da_riferire:
        if not _nota_riferita(testo, nota):
            problemi.append(f"Il risultato di `cerca_luoghi` contiene questa nota, che devi riferire all'utente: «{nota}» "
                            "Riporta solo ciò che i passaggi dicono, con le etichette.")
    return problemi


def _altri_problemi(testo: str, cerca_chiamato: bool, riprova_chiesta: bool, testi_strumenti: str,
                    strumenti_chiamati: bool = False) -> list[str]:
    problemi = []
    # le frasi «fuori regione» valgono solo in un turno senza strumenti: dopo `distanza` («Lubiana è fuori dal Friuli, dista
    # 90 km») o `meteo` sono informazioni, non il rifiuto di una località
    rifiutata = (_NON_COPERTA.search(testo) or (not strumenti_chiamati and (_FUORI_REGIONE.search(testo)
                                                                            or _NESSUNA_INFORMAZIONE_SU.search(testo))))
    if rifiutata and not cerca_chiamato:
        problemi.append("Hai detto che una località non è coperta senza chiamare `cerca_luoghi`: chiamalo prima, con la "
                        "località come l'ha scritta l'utente.")
    if riprova_chiesta:
        problemi.append("Il messaggio di errore di `cerca_luoghi` ti chiede di ripetere la ricerca senza «localita», con il "
                        "nome nella «query»: ripeti la ricerca prima di rispondere.")
    fuori = []
    for nome in [m.group(1).strip(" *.,") for m in _SITO_CON_NOME.finditer(testo)] + _INDIRIZZO_WEB.findall(testo):
        primo = nome.split()[0]
        if primo not in _NOMI_AMMESSI and primo.lower() not in testi_strumenti.lower() and nome not in fuori:
            fuori.append(nome)
    if fuori:
        problemi.append(f"Hai consigliato siti, app o aziende che non compaiono nei risultati degli strumenti ({', '.join(fuori)}): "
                        "togli il consiglio.")
    return problemi


# Un seguito che allarga la ricerca a tutta la regione o ad altri posti: lì la ricerca senza `localita` è giusta.
# Revisione del 2026-12-11: «del Friuli» e «la regione di Venzone» non allargano; «in zona», «nei dintorni», «vicino» sì.
_ALLARGA = re.compile(r"\btutt[oa]\s+(?:il\s+friuli|la\s+regione)|\bin\s+(?:friuli|fvg)\b|\bfvg\b|\bregione\b(?!\s+d[ie]\s+(?!friuli))"
                      r"|\bovunque|\baltrove|\baltr[oaie]\s+(?:localit|post|paes|citt|zon)|\bdintorni|\bin\s+zona|\bvicin|\bintorno"
                      r"|\bnei\s+pressi", re.IGNORECASE)


def _problema_del_seguito(richiesta: RichiestaChat, cerca_senza_luogo: bool, localita_citate: set[str]) -> list[str]:
    """2026-12-11 (c03, giro 6 e ripetizione 1): dopo «e a Venzone?», «c'è qualche festa in autunno?» arriva a `cerca_luoghi`
    senza `localita`, e la risposta mescola Venzone e Spilimbergo. Il controllo scatta solo se c'è una conversazione prima,
    ogni `cerca_luoghi` del turno è senza `localita` e `vicino_a`, la risposta CITA passaggi di più località (revisione del
    2026-12-11: se cita una località sola la risposta è già a posto) e il messaggio non allarga la ricerca (regione, dintorni...). Non sa quale località: chiede al modello, che vede la conversazione, di decidere."""
    if not richiesta.cronologia or not cerca_senza_luogo or len(localita_citate) < 2 or _ALLARGA.search(richiesta.messaggio):
        return []
    return ["Il messaggio dell'utente continua la conversazione ma non nomina una località, e hai cercato senza `localita`: la "
            f"risposta cita località diverse ({', '.join(sorted(localita_citate))}). Se l'utente parla ancora della località della "
            "domanda prima, ripeti `cerca_luoghi` con quella località in `localita` (con `vicino_a` se chiede dei dintorni) e "
            "rispondi solo su quella; se chiede di tutta la regione, rispondi come prima."]


_GRASSETTO = re.compile(r"\*\*([^*\n]{3,60})\*\*")
_ETICHETTA = re.compile(r"\s*\[\s*F?\d+(?:\s*,\s*F?\d+)*\s*\]", re.IGNORECASE)
_PAROLA = re.compile(r"[^\s\-'\u2019()\u2013\u2014]+")
# Quinta verifica: i titoletti si riconoscono dalla prima parola, non dai due punti (che seguono anche le liste di alternative,
# «- **Palmanova**: città stellata»).
_TITOLETTI = {"nota", "attenzione", "importante", "purtroppo", "consiglio", "consigli", "suggerimento", "suggerimenti",
              "ricorda", "alternative", "alternativa", "avviso", "info", "informazioni", "dettagli", "riepilogo", "risposta",
              "osservazione", "premessa", "conclusione", "esempio", "comunque", "tuttavia", "inoltre", "infine"}
# Parole minuscole ammesse dentro un nome di luogo («Castello di San Vito», «Cividale del Friuli», «Ronchi in Piemonte»).
_CONNETTIVI = {"di", "del", "della", "dello", "dei", "degli", "delle", "d", "da", "dal", "dalla", "al", "alla", "allo", "ai",
               "a", "in", "e", "ed", "sul", "sulla", "la", "il", "lo", "le", "l", "sotto", "sopra"}


def _sembra_un_luogo(nome: str) -> bool:
    """Quarta verifica del revisore: F scattava su ogni grassetto («**Attenzione:**», «**non è coperta**», «**Cosa vedere a
    Udine**»). Conta solo ciò che ha la forma di un nome proprio: prima parola maiuscola e le altre maiuscole o connettivi."""
    parole = _PAROLA.findall(nome)
    return (bool(parole) and parole[0][0].isupper() and parole[0].lower() not in _TITOLETTI
            and all(p[0].isupper() or p.lower() in _CONNETTIVI for p in parole))


def _luoghi_proposti_inventati(testo: str, non_coperta: bool, testi_strumenti: str, messaggio: str = "") -> list[str]:
    """Giro 7 (t02): dopo «Ronchi in Piemonte» → `localita_non_coperta`, il modello proponeva «**Ronchi di San Vito**», un posto
    che non viene da nessun risultato. Solo nei turni con quell'errore: i nomi in grassetto che non compaiono, interi, nei
    risultati degli strumenti (suggerimenti compresi) vanno tolti. Terza verifica del revisore: `non_coperta` vale solo per gli
    errori che non invitano a riprovare e se nessuna ricerca successiva del turno è riuscita (Cormons, «Tarcneto» → Tarcento);
    nel confronto apostrofo tipografico = dritto, punteggiatura finale tolta, conta anche il messaggio dell'utente («**Ronchi
    in Piemonte**»). Quarta e quinta verifica: etichette [F1] e virgolette tolte; contano solo i grassetti con
    la forma di un nome di luogo e che non iniziano con una parola da titoletto (`_sembra_un_luogo`)."""
    if not non_coperta:
        return []
    noti = (testi_strumenti + "\n" + messaggio).lower().replace("\u2019", "'")
    nomi = [_ETICHETTA.sub("", n).strip(" :.,;!?«»\"'\u201c\u201d").replace("\u2019", "'") for n in _GRASSETTO.findall(testo)]
    inventati = [n for n in nomi if n and _sembra_un_luogo(n) and n.lower() not in noti]
    if not inventati:
        return []
    return [f"Hai proposto luoghi che non compaiono nei risultati degli strumenti ({', '.join(dict.fromkeys(inventati))}): "
            "toglili; la località chiesta non è coperta, dillo all'utente senza proporre altri posti."]


_ESEMPIO = re.compile(r"\s*\((?:ad\s+es\.|es\.|ad\s+esempio|per\s+esempio|come)\s[^()]*\)", re.IGNORECASE)
_NOME_CITATO = re.compile(r"\*\*([^*\n]+)\*\*|[\"\u201c]([^\"\u201c\u201d\n]+)[\"\u201d]|«([^»\n]+)»")


def _omonimi(localita: str) -> re.Pattern | None:
    """I nomi che cominciano come la località chiesta e continuano («Ronchi di Pertisa», «Ronchi Alto»); «Ronchi in Veneto» no."""
    parole = localita.split()
    if not parole:
        return None
    return re.compile(rf"(?<!\w){re.escape(parole[0])}(?:\s+(?:di|del|della|dello|dei|degli|delle|al|alla|sul|sulla)|\s+d[\'\u2019]?)?"
                      r"\s+[A-ZÀ-Ý][\w\'\u2019-]*")


def senza_esempi_inventati(testo: str, testi_strumenti: str, messaggio: str, localita: str = "") -> str:
    """2026-12-12 (o03): dopo una località non coperta il modello suggeriva «(es. "Ronchi di Calazio")» o «**Ronchi di Pertisa**», che
    non esistono, e al turno dopo ci costruiva sopra la risposta. Si toglie la parentesi con l'esempio, oppure la frase, che contiene
    un nome non venuto dagli strumenti né dall'utente: senza un'altra chiamata al modello, che spesso ripete l'errore. Fuori
    dalle parentesi contano solo gli omonimi di `localita`, quella non coperta: gli altri nomi («Udine, Trieste») restano."""
    noti = (testi_strumenti + "\n" + messaggio).lower().replace("\u2019", "'")
    omonimi = _omonimi(localita)

    def inventato(pezzo: str, anche_citati: bool) -> bool:
        nomi = ["".join(g) for g in _NOME_CITATO.findall(pezzo)] if anche_citati else []
        nomi += omonimi.findall(pezzo) if omonimi else []
        return any(n.strip(" .,;:").lower().replace("\u2019", "'") not in noti for n in nomi)

    senza = _ESEMPIO.sub(lambda m: "" if inventato(m.group(0), True) else m.group(0), testo)
    pulito = togli_frasi(senza, lambda f: inventato(f, False))
    if pulito == testo:
        return testo
    return pulito.strip() or f"La località «{localita}» non è coperta: la guida riguarda solo il Friuli Venezia Giulia."


def _problemi_residui(problemi: list[str]) -> list[str]:
    """I problemi che le verifiche del codice non correggono da sole: tutti tranne distanze (tolte da `verifica_distanze`) e
    note (messe da `_con_le_note`)."""
    # Terza verifica: nemmeno i controlli che valgono solo dopo `cerca_luoghi` (luoghi proposti, seguito), che una bozza senza
    # ricerca non può avere: altrimenti E preferirebbe il rifiuto senza ricerca alla riscrittura che ha cercato (t02).
    return [p for p in problemi if not p.startswith(("Hai scritto distanze", "Il risultato di `cerca_luoghi` contiene questa nota",
                                                     "Hai proposto luoghi", "Il messaggio dell'utente continua"))]


def _con_le_note(testo: str, note_da_riferire: list[str]) -> str:
    """Giri 5 e 6 (t02): se la risposta che esce non riferisce ancora la nota «la guida non descrive X», la mette il codice
    in testa, come fa la verifica delle distanze: senza un'altra chiamata al modello. «'Cormons' è…» diventa «Cormons è…»."""
    mancanti = [_frase_e_nome(n)[0] for n in note_da_riferire if not _nota_riferita(testo, n)]
    if not mancanti:
        return testo
    return f"{' '.join(dict.fromkeys(mancanti))}\n\n{testo}"


def _fallita(codice: CodiceErrore, messaggio: str) -> RispostaChat:
    # Turno fallito (contratto 2): testo vuoto, nessuna fonte né strumento, `errore` valorizzato.
    return risposta_di_errore(codice, messaggio)


async def _ciclo(richiesta: RichiestaChat, modello: Modello, strumenti: Strumenti,
                 max_iterazioni: int, oggi: date, eventi: Eventi | None,
                 revisione_bozza: bool = False) -> RispostaChat:
    messaggi = [{"role": "system", "content": prompt_di_sistema(oggi)}]
    messaggi += [{"role": _RUOLI[m.ruolo], "content": m.testo} for m in richiesta.cronologia]
    messaggi.append({"role": "user", "content": richiesta.messaggio})

    elenco = await strumenti.elenco()  # una volta per turno
    nomi_validi = {s["function"]["name"] for s in elenco}
    registro = RegistroFonti()
    # Km che la risposta può contenere: quelli già nella conversazione («entro 30 km», la distanza data
    # al turno prima, già verificata allora), più quelli di `distanza` e dei passaggi raccolti qui sotto.
    km_ammessi: list[float] = km_nel_testo(richiesta.messaggio)
    for m in richiesta.cronologia:
        km_ammessi += km_nel_testo(m.testo)
    chiamati: list[ChiamataStrumento] = []
    passaggi_visti = 0  # passaggi di `cerca_luoghi` arrivati nel turno: se ce ne sono, la risposta deve citarli
    note_da_riferire: list[str] = []  # «la guida non descrive X»: va detto all'utente
    bozza: RispostaChat | None = None  # la risposta prima della revisione, se la revisione è partita
    cerca_chiamato = False  # «non è coperta» si può dire solo dopo `cerca_luoghi`
    riprova_chiesta = False  # un errore di `cerca_luoghi` ha chiesto di ripetere la ricerca e non è ancora stato fatto
    testi_strumenti = ""  # tutto ciò che gli strumenti hanno restituito: i siti consigliati devono comparire qui
    cerca_senza_luogo = True  # ogni `cerca_luoghi` del turno senza `localita` né `vicino_a` (controllo del seguito)
    fuori_guida: list[str] = []  # per ogni chiamata su un luogo fuori dalla guida, il suo nome (risposta fissa)
    localita_non_coperta = ""  # il nome passato in quella chiamata
    localita_cercata = ""  # la prima località con risultati: per gli strumenti che il modello dimentica
    vicina_trovata = False  # `distanza` ha dato una località entro KM_VICINO
    completata = False  # gli strumenti dimenticati si aggiungono una volta sola per turno
    non_coperta_nel_turno = False  # `cerca_luoghi` ha risposto localita_non_coperta (controllo dei luoghi proposti)

    async def su_testo(pezzo: str) -> None:
        await eventi(EventoTesto(testo=pezzo))

    # Il limite: al massimo `max_iterazioni` giri. Ogni giro è una chiamata al modello.
    for giro in range(max_iterazioni):
        # La riscrittura non si trasmette: l'interfaccia accoderebbe il testo alla bozza; arriva con l'evento `fine`.
        if eventi is None or bozza is not None:
            risposta = await modello.completa(messaggi, elenco)  # come prima dello streaming
        else:
            risposta = await modello.completa(messaggi, elenco, su_testo=su_testo)

        # A7 (2026-12-14): luoghi proposti senza aver cercato nella guida. La bozza si butta e la ricerca la chiede il codice: succede una
        # volta sola, perché dopo `cerca_luoghi` risulta chiamato.
        if not risposta.chiamate and bozza is None and giro < max_iterazioni - 1:
            dimenticata = ricerca_dimenticata(richiesta.messaggio, risposta.testo or "", chiamati, bool(richiesta.cronologia))
            if dimenticata is not None:
                log.info("Ricerca nella guida aggiunta dal codice: %s", dimenticata["query"])
                risposta = RispostaModello(None, [ChiamataRichiesta("ricerca_aggiunta", "cerca_luoghi", json.dumps(dimenticata, ensure_ascii=False))])

        # Condizione di arresto: nessuna chiamata richiesta = risposta finale.
        # Un eventuale testo accompagnato da chiamate NON è finale (es. "Controllo il meteo").
        if not risposta.chiamate:
            if not chiamati:  # ha risposto senza strumenti: se il luogo della domanda è fuori guida lo dice il RAG
                verifica = await _cerca_il_luogo(richiesta.messaggio, strumenti)
                if verifica is not None:
                    chiamati.append(verifica[0])
                    fuori_guida.append(verifica[1])
            if chiamati and len(fuori_guida) == len(chiamati):  # solo luoghi fuori guida: risponde il codice
                return RispostaChat(risposta=risposta_fuori_guida(fuori_guida), fonti=[], strumenti=list(chiamati),
                                    citazioni_scartate=[], errore=None)
            if (chiamati and not richiesta.cronologia
                    and all(x.errore is not None and x.errore.errore == "nessun_risultato" for x in chiamati)):
                # in una conversazione no: l'informazione può essere nei messaggi prima
                return RispostaChat(risposta=risposta_niente_trovato(chiamati), fonti=[], strumenti=list(chiamati),
                                    citazioni_scartate=[], errore=None)
            # Distanze e strade inventate: via la frase (o05), prima delle citazioni così le fonti restano quelle del testo
            pulito = togli_distanze(risposta.testo or "", km_ammessi, richiesta.messaggio)
            noti = "\n".join([testi_strumenti, richiesta.messaggio, *(m.testo for m in richiesta.cronologia)])
            # Con passaggi nuovi le risposte di prima non valgono: k03 dava al museo di Tolmezzo l'indirizzo di quello di Udine
            detti_prima = [m.testo for m in richiesta.cronologia if m.ruolo == "utente" or not passaggi_visti]
            noti_del_turno = "\n".join([testi_strumenti, richiesta.messaggio, *detti_prima])
            pulito = togli_dettagli_inventati(togli_province(togli_strade(pulito, noti), noti), noti_del_turno)
            if passaggi_visti:
                pulito = togli_spiegazioni_inventate(pulito, noti_del_turno)
            if pulito != (risposta.testo or ""):
                log.info("Tolte frasi con distanze o strade non verificate")
            detto = "\n".join([richiesta.messaggio, *(m.testo for m in richiesta.cronologia)])
            corretto = correggi_orari(pulito, registro.passaggi(), detto) or (SENZA_ORARI if pulito else "")  # s02: orari letti male dal modello
            if corretto != pulito:
                log.info("Orari diversi da quelli della guida: messi quelli della guida")
            testo, fonti, scartate = registro.verifica(togli_nomi_di_strumenti(corretto))
            verificato = verifica_distanze(testo, km_ammessi)  # i km devono venire dagli strumenti
            verificato = _con_le_note(verificato, note_da_riferire)
            if non_coperta_nel_turno:
                verificato = senza_esempi_inventati(verificato, testi_strumenti, richiesta.messaggio, localita_non_coperta)
            finale = RispostaChat(risposta=verificato, fonti=fonti, strumenti=list(chiamati),
                                  citazioni_scartate=scartate, errore=None)
            problemi = _problemi_della_bozza(risposta.testo or "", km_ammessi, passaggi_visti, fonti, note_da_riferire)
            problemi += _altri_problemi(risposta.testo or "", cerca_chiamato, riprova_chiesta, testi_strumenti, bool(chiamati))
            problemi += _problema_del_seguito(richiesta, cerca_chiamato and cerca_senza_luogo, {f.documento for f in fonti})
            problemi += _luoghi_proposti_inventati(risposta.testo or "", non_coperta_nel_turno, testi_strumenti, richiesta.messaggio)
            # Giro 7 (o05): la riscrittura può essere peggiore della bozza (via la distanza inventata, ma anche ogni citazione).
            # Contano i problemi che il codice NON corregge da solo (distanze e note le sistemano già le verifiche): se la
            # riscrittura ne ha più della bozza, vale la bozza, già verificata.
            residui = len(_problemi_residui(problemi))
            # Quarta verifica del revisore: se la bozza non aveva cercato e la riscrittura sì, la bozza non poteva avere i problemi
            # che nascono dai risultati (etichette, siti): vale la riscrittura.
            if bozza is not None and residui > residui_bozza and not (cerca_chiamato and not cerca_alla_bozza):
                log.info("Riscrittura peggiore della bozza (%d problemi contro %d): vale la bozza", residui, residui_bozza)
                return bozza
            if not revisione_bozza or bozza is not None or giro == max_iterazioni - 1 or not problemi:
                return finale
            bozza, residui_bozza, cerca_alla_bozza = finale, residui, cerca_chiamato
            log.info("Revisione della bozza: %s", " | ".join(problemi))
            messaggi.append({"role": "assistant", "content": risposta.testo or ""})
            messaggi.append({"role": "user", "content": RICHIESTA_REVISIONE + "\n- " + "\n- ".join(problemi)})
            continue

        chieste = risposta.chiamate
        if sum(c.nome == "meteo" for c in chieste) == 1:  # con più giorni chiesti insieme decide il modello
            chieste = [_col_giorno_detto(c, richiesta.messaggio, oggi) for c in chieste]
        chiamate = [await _con_la_zona(c, richiesta, strumenti) for c in chieste]
        lotti = [chiamate]
        for n, lotto in enumerate(lotti):  # il secondo lotto, se serve, lo aggiunge il codice: gli strumenti dimenticati (g01)
            messaggi.append({
                "role": "assistant", "content": risposta.testo if n == 0 else None,
                "tool_calls": [{"id": c.id, "type": "function",
                                "function": {"name": c.nome, "arguments": c.argomenti_grezzi}}
                               for c in lotto],
            })
            for c in lotto:
                if eventi is not None:
                    letti = _argomenti(c)  # `{}` è valido: si confronta con None, non con la verità
                    await eventi(EventoStrumentoInizio(
                        nome=c.nome, argomenti=letti if letti is not None else {"grezzi": c.argomenti_grezzi}))
                inizio = time.perf_counter()
                argomenti, risultato = await _esegui(c, nomi_validi, strumenti)
                argomenti, risultato = await _senza_localita_aggiunta(c.nome, argomenti, risultato, richiesta, strumenti)
                if c.nome == "cerca_luoghi":
                    argomenti, risultato = await _aiuta_la_ricerca(argomenti, risultato, richiesta, strumenti)
                risultato, fuori = await _luogo_fuori_guida(c.nome, argomenti, risultato, richiesta.messaggio, strumenti)
                if fuori:
                    fuori_guida.append(fuori)
                durata_ms = int(round((time.perf_counter() - inizio) * 1000))
                testi_strumenti += "\n" + json.dumps(risultato, ensure_ascii=False)
                if c.nome == "cerca_luoghi":
                    cerca_chiamato = True
                    if not e_errore(risultato) and argomenti.get("localita"):
                        localita_cercata = localita_cercata or str(argomenti["localita"])
                    if argomenti.get("localita") or argomenti.get("vicino_a"):
                        cerca_senza_luogo = False
                    if e_errore(risultato) and risultato.get("errore") == "localita_non_coperta":
                        testo_errore = str(risultato.get("messaggio", ""))
                        if not any(x in testo_errore for x in ("ripeti la ricerca", "Forse:", "riprova")):
                            non_coperta_nel_turno = True
                            localita_non_coperta = str(argomenti.get("localita") or "")
                    elif not e_errore(risultato):
                        non_coperta_nel_turno = False  # una ricerca riuscita dopo: si risponde su quella
                    riprova_chiesta = e_errore(risultato) and "ripeti la ricerca" in str(risultato.get("messaggio", ""))
                    risultato = registro.etichetta_risultato(risultato)  # il modello vede F1, F2…
                    if not e_errore(risultato):
                        risultato = con_giorni_per_esteso(risultato)
                        for passaggio in risultato.get("risultati", []):
                            km_ammessi += km_nel_testo(passaggio.get("testo", ""))
                        passaggi_visti += len(risultato.get("risultati", []))
                        nota = risultato.get("nota") or ""
                        if "non descrive" in nota and nota not in note_da_riferire:
                            note_da_riferire.append(nota)
                if (c.nome == "distanza" and not e_errore(risultato)
                        and isinstance(risultato.get("km"), (int, float))):
                    km_ammessi.append(float(risultato["km"]))
                    vicina_trovata = vicina_trovata or 0 < float(risultato["km"]) <= KM_VICINO
                messaggi.append({"role": "tool", "tool_call_id": c.id,
                                 "content": json.dumps(risultato, ensure_ascii=False)})
                if c.nome in nomi_validi:
                    chiamati.append(_registra(c.nome, argomenti, risultato, durata_ms))
                else:
                    # Il contratto 2 ammette in `strumenti[].nome` solo gli strumenti previsti: uno inventato
                    # dal modello riceve l'errore (così si corregge) ma resta solo nel log.
                    log.warning("Il modello ha chiesto uno strumento inesistente: %s", c.nome)
                if eventi is not None:
                    # Stesso esito ed errore che finiscono in `strumenti` (anche per uno strumento inesistente).
                    esito, errore = _esito(risultato)
                    await eventi(EventoStrumentoFine(nome=c.nome, esito=esito, durata_ms=durata_ms, errore=errore))
            if not completata and localita_cercata:
                completata = True
                mancanti = await _strumenti_dimenticati(richiesta.messaggio, localita_cercata, {c.nome for c in chiamati},
                                                        vicina_trovata, strumenti)
                if mancanti:
                    lotti.append(mancanti)

    # Il `for` è finito senza una risposta: limite raggiunto, ci fermiamo noi.
    if bozza is not None:  # la riscrittura non è finita in tempo: vale la bozza, già verificata
        return bozza
    log.info("Limite di %d iterazioni raggiunto: risposta controllata", max_iterazioni)
    return RispostaChat(risposta=RISPOSTA_LIMITE, fonti=[], strumenti=chiamati,
                        citazioni_scartate=[], errore=None)


# La zona scritta dopo una località: «in Veneto», «nel Veneto», «, Veneto», «(Veneto)», nella stessa frase e al massimo tre parole
# («in provincia di Treviso»). Quali parole siano davvero una regione o uno Stato lo sa il RAG, non questo codice.
_ZONA = re.compile(r"(\s+in\s+|\s+nel(?:la|lo|le)?\s+|\s*,\s*|\s*\(\s*)([^\W\d_][\w'’-]*(?:[ ]+[^\W\d_][\w'’-]*){0,2})")
_PARTENZA = re.compile(r"\b(?:da|dal|dalla)\s+$", re.IGNORECASE)


def nomi_con_la_zona(localita: str, messaggi: list[str], mai_detta: bool = False,
                     partenza: bool = False) -> list[str]:
    """I nomi completi da provare («Ronchi in Veneto») quando il modello passa solo «Ronchi», dal più lungo. `messaggi`: quelli
    dell'utente, dal più recente; decide il primo che nomina la località. Solo nel messaggio del turno vale anche l'inizio del
    nome, perché il modello può averlo completato con quello del FVG («Ronchi dei Legionari» per «Ronchi in Veneto»); nei messaggi
    prima solo se il nome intero è `mai_detta`, cioè nessuno l'ha scritto nella conversazione (altrimenti il seguito può riferirsi
    proprio a quello). Dopo «da» la zona è di solito la meta («da Tarvisio in Austria»): vale solo con `partenza`."""
    parole = localita.split()
    for i, messaggio in enumerate(messaggi):
        for n in range(len(parole), 0, -1) if i == 0 or mai_detta else [len(parole)]:
            nome = " ".join(parole[:n])
            if n < len(parole) and len(nome) < 4:  # «San» di «San Vito»
                break
            trovati = list(re.finditer(rf"(?<!\w){re.escape(nome)}(?!\w)", messaggio, re.IGNORECASE))
            if not trovati:
                continue
            nomi = []
            for m in trovati:
                zona = _ZONA.match(messaggio, m.end())
                if zona is None or (not partenza and _PARTENZA.search(messaggio[:m.start()])):
                    continue
                separatore, dopo = zona.group(1).strip(), zona.group(2).split()
                for k in range(len(dopo), 0, -1):
                    area = " ".join(dopo[:k])
                    nomi.append(f"{m.group(0)}{separatore} {area}" if separatore == "," else f"{m.group(0)} ({area})"
                                if separatore == "(" else f"{m.group(0)} in {area}")
            return nomi if not any(x.lower() == localita.lower() for x in nomi) else []
    return []


# Gli argomenti che sono località, strumento per strumento.
_CAMPI_LOCALITA = {"cerca_luoghi": ("localita",), "meteo": ("localita",), "distanza": ("da", "a")}


def _dice_fuori(risultato: dict) -> bool:
    """`cerca_luoghi` dice che il luogo è fuori dalla guida (non un refuso o un museo: lì invita a riprovare)."""
    messaggio = str(risultato.get("messaggio", ""))
    return (e_errore(risultato) and risultato.get("errore") == "localita_non_coperta"
            and ("Non proporre località" in messaggio or "copre solo il Friuli Venezia Giulia" in messaggio)
            and not any(x in messaggio for x in ("ripeti la ricerca", "Forse:", "riprova")))


async def _e_fuori(nome: str, strumenti: Strumenti) -> bool:
    """È una verifica in più: se non riesce (RAG irraggiungibile o in preparazione) il turno va avanti senza."""
    try:
        return _dice_fuori(await strumenti.chiama("cerca_luoghi", {"query": "cosa vedere", "localita": nome}))
    except Exception:
        log.warning("Verifica della località non riuscita: %r", nome, exc_info=True)
        return False


async def _con_la_zona(c: ChiamataRichiesta, richiesta: RichiestaChat, strumenti: Strumenti) -> ChiamataRichiesta:
    """2026-12-12 (z01, o03): per «musei a Ronchi in Veneto» Qwen3 8B passava `localita="Ronchi"`, nonostante la regola del prompt, e
    la risposta parlava di Ronchi dei Legionari. Si prova il nome completo e lo si tiene solo se il RAG risponde che è fuori
    regione; altrimenti la chiamata resta quella del modello («Moggio in Austria»: là non c'è nessun Moggio, caso o05). Vale anche
    per `meteo` e `distanza`, che con il nome completo rispondono «non trovato» invece di usare l'omonimo del FVG."""
    argomenti = _argomenti(c)
    dette = [richiesta.messaggio] + [m.testo for m in reversed(richiesta.cronologia) if m.ruolo == "utente"]
    completi = dict(argomenti or {})
    for campo in _CAMPI_LOCALITA.get(c.nome, ()):
        localita = completi.get(campo)
        if not isinstance(localita, str) or not localita.strip():
            continue
        mai_detta = not any(localita.lower() in m.testo.lower() for m in richiesta.cronologia)
        for nome in nomi_con_la_zona(localita, dette, mai_detta, partenza=c.nome == "distanza"):
            if await _e_fuori(nome, strumenti):
                log.info("Zona rimessa nella località: %r -> %r", localita, nome)
                completi[campo] = nome
                break
    if completi == (argomenti or {}):
        return c
    return ChiamataRichiesta(c.id, c.nome, json.dumps(completi, ensure_ascii=False))


def _stesso_nome(chiesto: str, trovato: str) -> bool:
    """Il nome chiesto c'è per intero in quello trovato: «Moggio» in «Moggio Udinese» sì, «Cordova» in «Cordovado» no."""
    return bool(re.search(rf"(?<!\w){re.escape(chiesto.strip())}(?!\w)", trovato, re.IGNORECASE))


async def _luogo_fuori_guida(nome: str, argomenti: dict, risultato: dict, messaggio: str,
                             strumenti: Strumenti) -> tuple[dict, str | None]:
    """(risultato, nome del luogo se è fuori dalla guida). Per `meteo` e `distanza` la geocodifica completa i nomi («Cordova» →
    Cordovado): se quello trovato è un altro nome, o non ha trovato niente, decide il RAG; se il luogo è fuori il risultato
    diventa un errore, così il modello non vede il meteo di un altro posto."""
    if nome == "cerca_luoghi":
        if not _dice_fuori(risultato):
            return risultato, None
        if argomenti.get("localita"):
            return risultato, str(argomenti["localita"])
        scritto = re.search(r"La località '(.+?)' non è", str(risultato.get("messaggio", "")))  # trovato dal RAG nella query
        if scritto is None:
            return risultato, None
        for completo in nomi_con_la_zona(scritto.group(1), [messaggio]):
            if await _e_fuori(completo, strumenti):
                return risultato, completo
        return risultato, scritto.group(1)
    if nome not in _CAMPI_LOCALITA or (e_errore(risultato) and risultato.get("errore") != "localita_non_trovata"):
        return risultato, None
    for campo in _CAMPI_LOCALITA[nome]:
        chiesto = argomenti.get(campo)
        if not isinstance(chiesto, str) or not chiesto.strip():
            continue
        if not e_errore(risultato) and _stesso_nome(chiesto, str(risultato.get(campo, chiesto))):
            continue
        if await _e_fuori(chiesto, strumenti):
            log.info("Luogo fuori dalla guida per %s: %r", nome, chiesto)
            return errore_strumento("localita_non_trovata", f"«{chiesto}» non è fra le località del Friuli Venezia Giulia."), chiesto
    return risultato, None


MARGINE_LOCALITA = 0.15
KM_VICINO = 25.0  # come «vicino a X» in `rag_fvg` (RAGGIO_VICINO_KM)


def _primo_voto(risultato: dict) -> float:
    primi = risultato.get("risultati") or [{}]
    return float(primi[0].get("punteggio") or 0.0)


async def _senza_localita_aggiunta(nome: str, argomenti: dict, risultato: dict, richiesta: RichiestaChat,
                                   strumenti: Strumenti) -> tuple[dict, dict]:
    """Batteria, s02: per «Quando è aperta la casa di Primo Carnera?» il modello aggiungeva `localita="Trieste"` e non trovava niente
    (la casa è a Sequals), oppure un passaggio fuori tema. Se nessuno ha nominato quella località si cerca anche senza, e vale se
    la prima ricerca è vuota o se il primo passaggio è nettamente migliore (stesso margine della sezione in `rag_fvg`, 0,15)."""
    localita = argomenti.get("localita")
    if (nome != "cerca_luoghi" or not isinstance(localita, str) or not localita.strip()
            or (e_errore(risultato) and risultato.get("errore") != "nessun_risultato")):
        return argomenti, risultato
    detto = " ".join([richiesta.messaggio, *(m.testo for m in richiesta.cronologia)])
    if re.search(rf"(?<!\w){re.escape(localita.split()[0])}", detto, re.IGNORECASE) or e_nominata(localita, detto):
        return argomenti, risultato
    senza = {k: v for k, v in argomenti.items() if k != "localita"}
    try:
        nuovo = await strumenti.chiama(nome, senza)
    except Exception:
        log.warning("Ricerca senza località non riuscita", exc_info=True)
        return argomenti, risultato
    if e_errore(nuovo) or (not e_errore(risultato) and _primo_voto(nuovo) - _primo_voto(risultato) <= MARGINE_LOCALITA):
        return argomenti, risultato
    log.info("Località aggiunta dal modello, tolta: %r", localita)
    return senza, nuovo


async def _cerca_il_luogo(messaggio: str, strumenti: Strumenti) -> tuple[ChiamataStrumento, str] | None:
    """2026-12-12 (z03): per «musei a Ronchi in Veneto» il modello ha risposto senza strumenti, inventando «il comune di Ronchi di
    Pertisa». Qui la domanda va al RAG così com'è: (chiamata, luogo) se parla di un luogo fuori dalla guida, altrimenti None e il
    testo del modello resta (saluti, fuori tema, chiarimenti). Anche questa è una verifica in più: se non riesce si va avanti."""
    argomenti = {"query": messaggio}
    inizio = time.perf_counter()
    try:
        risultato = await strumenti.chiama("cerca_luoghi", argomenti)
        _, luogo = await _luogo_fuori_guida("cerca_luoghi", argomenti, risultato, messaggio, strumenti)
    except Exception:
        log.warning("Verifica della domanda non riuscita", exc_info=True)
        return None
    if luogo is None:
        return None
    log.info("Risposta senza strumenti su un luogo fuori dalla guida: %r", luogo)
    return _registra("cerca_luoghi", argomenti, risultato, int(round((time.perf_counter() - inizio) * 1000))), luogo


def risposta_niente_trovato(chiamati: list[ChiamataStrumento]) -> str:
    """Che cosa si è cercato e dove, così l'utente sa cosa cambiare; il consiglio dipende da ciò che mancava."""
    ricerche = [c.argomenti for c in chiamati if c.nome == "cerca_luoghi" and c.argomenti.get("query")]
    luoghi = list(dict.fromkeys(str(a["localita"]) for a in ricerche if a.get("localita")))
    cercati = [f"«{q}»" for q in dict.fromkeys(str(a["query"]).strip(" ?.!") for a in ricerche)][:3]
    testo = INIZIO_NIENTE_TROVATO + (f" su {', '.join(cercati)}" if cercati else " su questo")
    if luoghi:
        return (f"{testo} per {' e '.join(luoghi)}. Puoi chiedermi altro sulla stessa località, per esempio cosa vedere o dove "
                "mangiare, oppure la stessa cosa in un'altra località del Friuli Venezia Giulia.")
    return f"{testo}. Prova a dirmi una località precisa del Friuli Venezia Giulia, per esempio «musei a Udine»."


def _col_giorno_detto(c: ChiamataRichiesta, messaggio: str, oggi: date) -> ChiamataRichiesta:
    argomenti = _argomenti(c) if c.nome == "meteo" else None
    nuovi = giorno_detto(argomenti, messaggio, oggi) if argomenti else argomenti
    return c if nuovi == argomenti else ChiamataRichiesta(c.id, c.nome, json.dumps(nuovi, ensure_ascii=False))


async def _strumenti_dimenticati(messaggio: str, localita: str, chiamati: set[str], vicina_trovata: bool,
                                 strumenti: Strumenti) -> list[ChiamataRichiesta]:
    try:
        mancanti = await chiamate_mancanti(messaggio, localita, chiamati, vicina_trovata, strumenti)
    except Exception:
        log.warning("Strumenti dimenticati: verifica non riuscita", exc_info=True)
        return []
    if mancanti:
        log.info("Strumenti aggiunti dal codice: %s", ", ".join(n for n, _ in mancanti))
    return [ChiamataRichiesta(f"aggiunta_{i}", n, json.dumps(a, ensure_ascii=False)) for i, (n, a) in enumerate(mancanti)]


async def _aiuta_la_ricerca(argomenti: dict, risultato: dict, richiesta: RichiestaChat, strumenti: Strumenti) -> tuple[dict, dict]:
    """Le ricerche rifatte di `ricerche.py`. Sono un di più: se una non riesce vale il risultato del modello."""
    detti = [m.testo for m in reversed(richiesta.cronologia) if m.ruolo == "utente"]
    storia = [(a.testo, b.testo) for a, b in zip(richiesta.cronologia, richiesta.cronologia[1:])
              if a.ruolo == "utente" and b.ruolo == "assistente"]
    try:
        argomenti, risultato = await primo_posto(argomenti, risultato, richiesta.messaggio, storia, strumenti)
        argomenti, risultato = await con_la_localita_del_discorso(argomenti, risultato, richiesta.messaggio, detti, _ALLARGA, strumenti)
        argomenti, risultato = await corretto_il_luogo(argomenti, risultato, richiesta.messaggio, detti, strumenti)
        risultato = await senza_aggettivo_regionale(argomenti, risultato, strumenti)
        risultato = await al_coperto(argomenti, risultato, strumenti)
        argomenti, risultato = await senza_posti_all_aperto(argomenti, risultato, richiesta.messaggio, strumenti)
        argomenti, risultato = await posti_al_chiuso(argomenti, risultato, richiesta.messaggio, strumenti)
    except Exception:
        log.warning("Ricerca rifatta non riuscita", exc_info=True)
    return argomenti, risultato


def risposta_fuori_guida(nomi: list[str]) -> str:
    """2026-12-12 (z01): su Sesto in Alto Adige il modello aggiungeva frasi false («in Friuli Venezia Giulia esiste Sesto, ma non in Alto
    Adige»). Quando ogni strumento del turno ha detto che il luogo è fuori, non c'è altro da dire: il testo è fisso."""
    unici = [f"«{n}»" for n in dict.fromkeys(nomi)]
    if len(unici) == 1:
        inizio, luogo = f"{unici[0]} non è", "questo luogo"
    else:
        inizio, luogo = f"{', '.join(unici[:-1])} e {unici[-1]} non sono", "questi luoghi"
    return (f"{inizio} nella guida, che copre solo il Friuli Venezia Giulia: non ho informazioni su {luogo}. "
            "Se vuoi, chiedimi di una località della regione: cosa vedere, dove mangiare, che tempo fa.")


async def _esegui(c: ChiamataRichiesta, nomi_validi: set[str], strumenti: Strumenti) -> tuple[dict, dict]:
    """Valida la chiamata del modello ed eseguila. Restituisce (argomenti, risultato)."""
    argomenti = _argomenti(c)
    if argomenti is None:
        return ({"grezzi": c.argomenti_grezzi},
                errore_strumento("parametri_non_validi", "Gli argomenti non sono un oggetto JSON valido."))
    if c.nome not in nomi_validi:
        return (argomenti, errore_strumento(
            "parametri_non_validi",
            f"Strumento sconosciuto: {c.nome}. Strumenti disponibili: {', '.join(sorted(nomi_validi))}."))
    return argomenti, await strumenti.chiama(c.nome, argomenti)


def _argomenti(c: ChiamataRichiesta) -> dict | None:
    """Gli argomenti della chiamata come oggetto JSON, oppure None se non lo sono."""
    try:
        argomenti = json.loads(c.argomenti_grezzi)
    except json.JSONDecodeError:
        return None
    return argomenti if isinstance(argomenti, dict) else None


def _esito(risultato: dict) -> tuple[Literal["ok", "errore"], ErroreStrumento | None]:
    if not e_errore(risultato):
        return "ok", None
    try:
        return "errore", ErroreStrumento.model_validate(risultato)
    except ValidationError:
        # Errore in un formato non previsto (es. `errore` non stringa): non va in crash.
        return "errore", ErroreStrumento(errore="errore_interno",
                                         messaggio="Lo strumento ha restituito un errore in un formato non previsto.")


def _registra(nome: str, argomenti: dict, risultato: dict, durata_ms: int) -> ChiamataStrumento:
    esito, errore = _esito(risultato)
    return ChiamataStrumento(nome=nome, argomenti=argomenti, esito=esito, errore=errore, durata_ms=durata_ms)

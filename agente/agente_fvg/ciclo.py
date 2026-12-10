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
from agente_fvg.modello import ChiamataRichiesta, Modello, ModelloLento, ModelloNonRaggiungibile
from agente_fvg.prompt import prompt_di_sistema
from agente_fvg.strumenti_mcp import Strumenti

RISPOSTA_LIMITE = (
    "La richiesta è troppo complessa per essere risolta in un solo passaggio e mi sono fermato prima di "
    "arrivare a una risposta. Prova a riformularla in modo più semplice oppure a dividerla in domande più "
    "piccole, per esempio una località o un aspetto alla volta."
)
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
        if not _NOTA_RIFERITA.search(testo):
            problemi.append(f"Il risultato di `cerca_luoghi` contiene questa nota, che devi riferire all'utente: «{nota}» "
                            "Riporta solo ciò che i passaggi dicono, con le etichette.")
    return problemi


def _altri_problemi(testo: str, cerca_chiamato: bool, riprova_chiesta: bool, testi_strumenti: str) -> list[str]:
    problemi = []
    if _NON_COPERTA.search(testo) and not cerca_chiamato:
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

    async def su_testo(pezzo: str) -> None:
        await eventi(EventoTesto(testo=pezzo))

    # Il limite: al massimo `max_iterazioni` giri. Ogni giro è una chiamata al modello.
    for giro in range(max_iterazioni):
        # La riscrittura non si trasmette: l'interfaccia accoderebbe il testo alla bozza; arriva con l'evento `fine`.
        if eventi is None or bozza is not None:
            risposta = await modello.completa(messaggi, elenco)  # come prima dello streaming
        else:
            risposta = await modello.completa(messaggi, elenco, su_testo=su_testo)

        # Condizione di arresto: nessuna chiamata richiesta = risposta finale.
        # Un eventuale testo accompagnato da chiamate NON è finale (es. "Controllo il meteo").
        if not risposta.chiamate:
            testo, fonti, scartate = registro.verifica(risposta.testo or "")
            verificato = verifica_distanze(testo, km_ammessi)  # i km devono venire dagli strumenti
            finale = RispostaChat(risposta=verificato, fonti=fonti, strumenti=list(chiamati),
                                  citazioni_scartate=scartate, errore=None)
            problemi = _problemi_della_bozza(risposta.testo or "", km_ammessi, passaggi_visti, fonti, note_da_riferire)
            problemi += _altri_problemi(risposta.testo or "", cerca_chiamato, riprova_chiesta, testi_strumenti)
            if not revisione_bozza or bozza is not None or giro == max_iterazioni - 1 or not problemi:
                return finale
            bozza = finale
            log.info("Revisione della bozza: %s", " | ".join(problemi))
            messaggi.append({"role": "assistant", "content": risposta.testo or ""})
            messaggi.append({"role": "user", "content": RICHIESTA_REVISIONE + "\n- " + "\n- ".join(problemi)})
            continue

        messaggi.append({
            "role": "assistant", "content": risposta.testo,
            "tool_calls": [{"id": c.id, "type": "function",
                            "function": {"name": c.nome, "arguments": c.argomenti_grezzi}}
                           for c in risposta.chiamate],
        })
        for c in risposta.chiamate:
            if eventi is not None:
                letti = _argomenti(c)  # `{}` è valido: si confronta con None, non con la verità
                await eventi(EventoStrumentoInizio(
                    nome=c.nome, argomenti=letti if letti is not None else {"grezzi": c.argomenti_grezzi}))
            inizio = time.perf_counter()
            argomenti, risultato = await _esegui(c, nomi_validi, strumenti)
            durata_ms = int(round((time.perf_counter() - inizio) * 1000))
            testi_strumenti += "\n" + json.dumps(risultato, ensure_ascii=False)
            if c.nome == "cerca_luoghi":
                cerca_chiamato = True
                riprova_chiesta = e_errore(risultato) and "ripeti la ricerca" in str(risultato.get("messaggio", ""))
                risultato = registro.etichetta_risultato(risultato)  # il modello vede F1, F2…
                if not e_errore(risultato):
                    for passaggio in risultato.get("risultati", []):
                        km_ammessi += km_nel_testo(passaggio.get("testo", ""))
                    passaggi_visti += len(risultato.get("risultati", []))
                    nota = risultato.get("nota") or ""
                    if "non descrive" in nota and nota not in note_da_riferire:
                        note_da_riferire.append(nota)
            if (c.nome == "distanza" and not e_errore(risultato)
                    and isinstance(risultato.get("km"), (int, float))):
                km_ammessi.append(float(risultato["km"]))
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

    # Il `for` è finito senza una risposta: limite raggiunto, ci fermiamo noi.
    if bozza is not None:  # la riscrittura non è finita in tempo: vale la bozza, già verificata
        return bozza
    log.info("Limite di %d iterazioni raggiunto: risposta controllata", max_iterazioni)
    return RispostaChat(risposta=RISPOSTA_LIMITE, fonti=[], strumenti=chiamati,
                        citazioni_scartate=[], errore=None)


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

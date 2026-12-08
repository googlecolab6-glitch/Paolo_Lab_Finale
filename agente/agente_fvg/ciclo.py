"""Il ciclo dell'agente: il modello chiede strumenti, noi li eseguiamo, finché risponde a parole.

Un turno = un solo `for`. Il ciclo si ferma in due soli modi, entrambi espliciti:
  1. il modello risponde senza chiedere strumenti  -> risposta del modello;
  2. sono finite le `max_iterazioni`                -> risposta controllata fissa (RISPOSTA_LIMITE).
Il contratto 2 non distingue i due casi con un campo: il limite non è un errore del turno
(`errore` resta null), quindi lo si registra nel log.
"""
import json
import logging
import time
from datetime import date

from contratti_fvg.modelli import (ChiamataStrumento, CodiceErrore, ErroreStrumento, RichiestaChat,
                                   RispostaChat, risposta_di_errore)
from contratti_fvg.strumenti import e_errore, errore_strumento
from pydantic import ValidationError

from agente_fvg.citazioni import RegistroFonti
from agente_fvg.distanze import km_nel_testo, verifica_distanze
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

log = logging.getLogger("agente_fvg")

_RUOLI = {"utente": "user", "assistente": "assistant"}


async def esegui_turno(richiesta: RichiestaChat, modello: Modello, strumenti: Strumenti,
                       max_iterazioni: int, oggi: date) -> RispostaChat:
    try:
        return await _ciclo(richiesta, modello, strumenti, max_iterazioni, oggi)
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


def _fallita(codice: CodiceErrore, messaggio: str) -> RispostaChat:
    # Turno fallito (contratto 2): testo vuoto, nessuna fonte né strumento, `errore` valorizzato.
    return risposta_di_errore(codice, messaggio)


async def _ciclo(richiesta: RichiestaChat, modello: Modello, strumenti: Strumenti,
                 max_iterazioni: int, oggi: date) -> RispostaChat:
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

    # Il limite: al massimo `max_iterazioni` giri. Ogni giro è una chiamata al modello.
    for _ in range(max_iterazioni):
        risposta = await modello.completa(messaggi, elenco)

        # Condizione di arresto: nessuna chiamata richiesta = risposta finale.
        # Un eventuale testo accompagnato da chiamate NON è finale (es. "Controllo il meteo").
        if not risposta.chiamate:
            testo, fonti, scartate = registro.verifica(risposta.testo or "")
            testo = verifica_distanze(testo, km_ammessi)  # i km devono venire dagli strumenti
            return RispostaChat(risposta=testo, fonti=fonti, strumenti=chiamati,
                                citazioni_scartate=scartate, errore=None)

        messaggi.append({
            "role": "assistant", "content": risposta.testo,
            "tool_calls": [{"id": c.id, "type": "function",
                            "function": {"name": c.nome, "arguments": c.argomenti_grezzi}}
                           for c in risposta.chiamate],
        })
        for c in risposta.chiamate:
            inizio = time.perf_counter()
            argomenti, risultato = await _esegui(c, nomi_validi, strumenti)
            durata_ms = int(round((time.perf_counter() - inizio) * 1000))
            if c.nome == "cerca_luoghi":
                risultato = registro.etichetta_risultato(risultato)  # il modello vede F1, F2…
                if not e_errore(risultato):
                    for passaggio in risultato.get("risultati", []):
                        km_ammessi += km_nel_testo(passaggio.get("testo", ""))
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

    # Il `for` è finito senza una risposta: limite raggiunto, ci fermiamo noi.
    log.info("Limite di %d iterazioni raggiunto: risposta controllata", max_iterazioni)
    return RispostaChat(risposta=RISPOSTA_LIMITE, fonti=[], strumenti=chiamati,
                        citazioni_scartate=[], errore=None)


async def _esegui(c: ChiamataRichiesta, nomi_validi: set[str], strumenti: Strumenti) -> tuple[dict, dict]:
    """Valida la chiamata del modello ed eseguila. Restituisce (argomenti, risultato)."""
    try:
        argomenti = json.loads(c.argomenti_grezzi)
    except json.JSONDecodeError:
        argomenti = None
    if not isinstance(argomenti, dict):
        return ({"grezzi": c.argomenti_grezzi},
                errore_strumento("parametri_non_validi", "Gli argomenti non sono un oggetto JSON valido."))
    if c.nome not in nomi_validi:
        return (argomenti, errore_strumento(
            "parametri_non_validi",
            f"Strumento sconosciuto: {c.nome}. Strumenti disponibili: {', '.join(sorted(nomi_validi))}."))
    return argomenti, await strumenti.chiama(c.nome, argomenti)


def _registra(nome: str, argomenti: dict, risultato: dict, durata_ms: int) -> ChiamataStrumento:
    if not e_errore(risultato):
        return ChiamataStrumento(nome=nome, argomenti=argomenti, esito="ok", errore=None, durata_ms=durata_ms)
    try:
        errore = ErroreStrumento.model_validate(risultato)
    except ValidationError:
        # Errore in un formato non previsto (es. `errore` non stringa): non va in crash.
        errore = ErroreStrumento(errore="errore_interno",
                                 messaggio="Lo strumento ha restituito un errore in un formato non previsto.")
    return ChiamataStrumento(nome=nome, argomenti=argomenti, esito="errore", errore=errore, durata_ms=durata_ms)

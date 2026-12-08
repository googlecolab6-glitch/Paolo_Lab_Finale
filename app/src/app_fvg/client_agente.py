"""Client HTTP dell'agente: `chiedi` (POST /chat) e `chiedi_in_streaming` (POST /chat/stream), mai eccezioni."""
import logging
from collections.abc import Iterator

import httpx
from contratti_fvg.modelli import (Evento, EventoFine, RichiestaChat, RispostaChat, leggi_evento,
                                   risposta_di_errore)
from pydantic import ValidationError

MESSAGGIO_NON_RAGGIUNGIBILE = "L'assistente non è raggiungibile in questo momento. Riprova tra poco."
MESSAGGIO_TIMEOUT = "L'assistente non ha risposto in tempo. Riprova tra poco."


def _guasto(codice: str, messaggio: str, motivo: str) -> RispostaChat:
    # Il motivo tecnico va solo nei log; al turista arriva la frase semplice.
    logging.warning("Chiamata all'agente fallita (%s): %s", codice, motivo)
    return risposta_di_errore(codice, messaggio)


def chiedi(
    url_agente: str,
    richiesta: RichiestaChat,
    timeout_s: float,
    transport: httpx.BaseTransport | None = None,
) -> RispostaChat:
    """Invia la richiesta all'agente; ogni guasto diventa una RispostaChat con `errore`."""
    try:
        with httpx.Client(timeout=timeout_s, transport=transport) as client:
            risposta_http = client.post(f"{url_agente.rstrip('/')}/chat", json=richiesta.model_dump(mode="json"))
    except httpx.TimeoutException as e:
        return _guasto("timeout_agente", MESSAGGIO_TIMEOUT, repr(e))
    except (httpx.HTTPError, httpx.InvalidURL) as e:  # InvalidURL non è un HTTPError
        return _guasto("agente_non_raggiungibile", MESSAGGIO_NON_RAGGIUNGIBILE, repr(e))

    if risposta_http.status_code != 200:
        return _guasto(
            "agente_non_raggiungibile",
            MESSAGGIO_NON_RAGGIUNGIBILE,
            f"stato HTTP {risposta_http.status_code}",
        )
    try:
        return RispostaChat.model_validate(risposta_http.json())
    except (ValueError, ValidationError) as e:  # ValueError copre il JSON non valido
        return _guasto("agente_non_raggiungibile", MESSAGGIO_NON_RAGGIUNGIBILE, f"risposta non valida: {e}")


# Un agente spento si scopre subito: la connessione non aspetta quanto un turno lento del modello.
TIMEOUT_CONNESSIONE_S = 10


def chiedi_in_streaming(
    url_agente: str,
    richiesta: RichiestaChat,
    timeout_s: float,
    transport: httpx.BaseTransport | None = None,
) -> Iterator[Evento]:
    """Gli eventi del turno man mano che arrivano (contratto 2, estensione); l'ultimo è sempre un `EventoFine`.

    `timeout_s` è il tempo massimo fra un evento e il successivo, non la durata del turno. Ogni guasto (anche lo
    stream chiuso prima di `fine`) diventa un `EventoFine` con `errore`, come in `chiedi`. Se chi legge chiude il
    generatore, la connessione con l'agente si chiude e l'agente interrompe il turno.
    """
    try:
        with httpx.Client(timeout=httpx.Timeout(timeout_s, connect=TIMEOUT_CONNESSIONE_S),
                          transport=transport) as client:
            with client.stream("POST", f"{url_agente.rstrip('/')}/chat/stream",
                               json=richiesta.model_dump(mode="json")) as risposta_http:
                if risposta_http.status_code != 200:
                    yield EventoFine(risposta=_guasto("agente_non_raggiungibile", MESSAGGIO_NON_RAGGIUNGIBILE,
                                                      f"stato HTTP {risposta_http.status_code}"))
                    return
                for riga in risposta_http.iter_lines():
                    # Righe vuote (separatori) e commenti SSE (": ...") non sono eventi.
                    if not riga.startswith("data:"):
                        continue
                    try:
                        evento = leggi_evento(riga.removeprefix("data:").strip())
                    except ValueError as e:  # ValidationError e JSON non valido
                        yield EventoFine(risposta=_guasto("agente_non_raggiungibile", MESSAGGIO_NON_RAGGIUNGIBILE,
                                                          f"evento non valido: {e}"))
                        return
                    yield evento
                    if isinstance(evento, EventoFine):
                        return
    except httpx.TimeoutException as e:
        yield EventoFine(risposta=_guasto("timeout_agente", MESSAGGIO_TIMEOUT, repr(e)))
        return
    except (httpx.HTTPError, httpx.InvalidURL, httpx.StreamError) as e:
        yield EventoFine(risposta=_guasto("agente_non_raggiungibile", MESSAGGIO_NON_RAGGIUNGIBILE, repr(e)))
        return
    yield EventoFine(risposta=_guasto("agente_non_raggiungibile", MESSAGGIO_NON_RAGGIUNGIBILE,
                                      "stream chiuso prima dell'evento fine"))

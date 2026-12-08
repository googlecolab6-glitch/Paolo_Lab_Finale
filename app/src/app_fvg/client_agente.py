"""Client HTTP dell'agente: una sola funzione che non solleva mai eccezioni."""
import logging

import httpx
from contratti_fvg.modelli import RichiestaChat, RispostaChat, risposta_di_errore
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

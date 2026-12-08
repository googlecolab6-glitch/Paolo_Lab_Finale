"""Modelli Pydantic del contratto 2 (interfaccia <-> agente), definiti in un solo punto.

Il contratto è descritto in `docs/contratti.md`: se cambia qui, cambia anche lì
(insieme a esempi e test). I campi in più nei messaggi ricevuti vengono ignorati.
"""
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, Field, StringConstraints, TypeAdapter

Ruolo = Literal["utente", "assistente"]
NomeStrumento = Literal["cerca_luoghi", "meteo", "distanza", "salva_itinerario"]
CodiceErrore = Literal["modello_non_raggiungibile", "errore_interno",
                       "agente_non_raggiungibile", "timeout_agente"]
TestoNonVuoto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class MessaggioCronologia(BaseModel):
    ruolo: Ruolo
    testo: str


class RichiestaChat(BaseModel):
    id_conversazione: str
    messaggio: TestoNonVuoto
    cronologia: list[MessaggioCronologia]


class ErroreStrumento(BaseModel):
    """Formato di errore unico degli strumenti (contratto 1)."""
    errore: str
    messaggio: str
    suggerimenti: list[str] = []


class Fonte(BaseModel):
    numero: int = Field(ge=1)
    id: str
    documento: str
    sezione: str
    url: str


class ChiamataStrumento(BaseModel):
    nome: NomeStrumento
    argomenti: dict[str, Any]
    esito: Literal["ok", "errore"]
    errore: ErroreStrumento | None = None
    durata_ms: int = Field(ge=0)


class ErroreTurno(BaseModel):
    codice: CodiceErrore
    messaggio: str


class RispostaChat(BaseModel):
    risposta: str
    fonti: list[Fonte]
    strumenti: list[ChiamataStrumento]
    citazioni_scartate: list[str]
    errore: ErroreTurno | None


def risposta_di_errore(codice: CodiceErrore, messaggio: str) -> RispostaChat:
    """Risposta di un turno fallito: testo vuoto, nessuna fonte, `errore` valorizzato."""
    return RispostaChat(risposta="", fonti=[], strumenti=[], citazioni_scartate=[],
                        errore=ErroreTurno(codice=codice, messaggio=messaggio))


# --- Contratto 2, estensione: eventi dello streaming (`POST /chat/stream`, server-sent events) ---
# Ogni evento è una riga `data: <json>` seguita da una riga vuota; `tipo` dice quale evento è.
# Vale solo l'ultimo evento, `fine`: il testo provvisorio si cancella a `strumento_inizio`.

class EventoTesto(BaseModel):
    """Un pezzo del testo che il modello sta scrivendo (grezzo: citazioni non ancora verificate)."""
    tipo: Literal["testo"] = "testo"
    testo: str


class EventoStrumentoInizio(BaseModel):
    """Lo strumento sta per essere eseguito. Argomenti non JSON: `{"grezzi": "<stringa>"}`."""
    tipo: Literal["strumento_inizio"] = "strumento_inizio"
    nome: str
    argomenti: dict[str, Any]


class EventoStrumentoFine(BaseModel):
    tipo: Literal["strumento_fine"] = "strumento_fine"
    nome: str
    esito: Literal["ok", "errore"]
    durata_ms: int = Field(ge=0)
    errore: ErroreStrumento | None = None


class EventoFine(BaseModel):
    """Ultimo evento, sempre presente: la stessa `RispostaChat` che avrebbe dato `POST /chat`."""
    tipo: Literal["fine"] = "fine"
    risposta: RispostaChat


Evento = Annotated[Union[EventoTesto, EventoStrumentoInizio, EventoStrumentoFine, EventoFine],
                   Field(discriminator="tipo")]
_LETTORE_EVENTI = TypeAdapter(Evento)


def evento_sse(evento: BaseModel) -> str:
    """L'evento come blocco di server-sent events: `data: <json su una riga>` più una riga vuota."""
    return f"data: {evento.model_dump_json()}\n\n"


def leggi_evento(riga_data: str) -> Evento:
    """Il contrario di `evento_sse`: dal JSON che segue `data: ` all'evento (ValidationError se non valido)."""
    return _LETTORE_EVENTI.validate_json(riga_data)

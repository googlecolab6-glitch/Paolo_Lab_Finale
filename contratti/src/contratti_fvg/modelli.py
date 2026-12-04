"""Modelli Pydantic del contratto 2 (interfaccia <-> agente), definiti in un solo punto.

Il contratto è descritto in `docs/contratti.md`: se cambia qui, cambia anche lì
(insieme a esempi e test). I campi in più nei messaggi ricevuti vengono ignorati.
"""
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints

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

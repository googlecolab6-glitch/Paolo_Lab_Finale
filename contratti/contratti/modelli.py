"""Modelli Pydantic dei due contratti (docs/contratti.md): unica definizione condivisa."""
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class CodiceErrore(StrEnum):
    NESSUN_RISULTATO = "NESSUN_RISULTATO"
    LOCALITA_NON_NEL_CORPUS = "LOCALITA_NON_NEL_CORPUS"
    SEZIONE_NON_VALIDA = "SEZIONE_NON_VALIDA"
    LOCALITA_NON_TROVATA = "LOCALITA_NON_TROVATA"
    DATA_NON_VALIDA = "DATA_NON_VALIDA"
    SERVIZIO_NON_DISPONIBILE = "SERVIZIO_NON_DISPONIBILE"
    ARGOMENTI_NON_VALIDI = "ARGOMENTI_NON_VALIDI"
    ERRORE_INTERNO = "ERRORE_INTERNO"
    MODELLO_NON_RAGGIUNGIBILE = "MODELLO_NON_RAGGIUNGIBILE"


class Errore(BaseModel):
    codice: CodiceErrore
    messaggio: str
    dettagli: dict = Field(default_factory=dict)


class RispostaErrore(BaseModel):
    """Formato di errore unico di tutti gli strumenti."""
    ok: Literal[False]
    errore: Errore


# --- Contratto 1: cerca_luoghi ---

class Passaggio(BaseModel):
    id: str
    testo: str
    localita: str
    sezione: str
    url: str
    punteggio: float


class RisultatiCercaLuoghi(BaseModel):
    ok: Literal[True]
    risultati: list[Passaggio] = Field(min_length=1)

    @model_validator(mode="after")
    def _ordinati_per_punteggio(self):
        punteggi = [p.punteggio for p in self.risultati]
        if punteggi != sorted(punteggi, reverse=True):
            raise ValueError("i risultati devono essere ordinati per punteggio decrescente")
        return self


# --- Contratto 2: messaggi tra interfaccia e agente ---

class MessaggioCronologia(BaseModel):
    ruolo: Literal["utente", "assistente"]
    testo: str


class RichiestaChat(BaseModel):
    conversazione_id: str
    messaggio: str
    cronologia: list[MessaggioCronologia] = Field(default_factory=list)


class Fonte(BaseModel):
    id: str
    localita: str
    sezione: str
    url: str


class ChiamataStrumento(BaseModel):
    nome: str
    argomenti: dict
    esito: Literal["ok", "errore"]
    codice_errore: CodiceErrore | None
    durata_ms: int


class RispostaChat(BaseModel):
    ok: bool
    risposta: str | None = None
    fonti: list[Fonte] = Field(default_factory=list)
    strumenti: list[ChiamataStrumento] = Field(default_factory=list)
    arresto: Literal["risposta", "limite_iterazioni"] | None = None
    errore: Errore | None = None

    @model_validator(mode="after")
    def _coerenza(self):
        if self.ok:
            if self.risposta is None or self.arresto is None or self.errore is not None:
                raise ValueError("ok=true richiede risposta e arresto, e errore nullo")
        elif self.errore is None or self.risposta is not None or self.arresto is not None:
            raise ValueError("ok=false richiede errore, con risposta e arresto nulli")
        return self

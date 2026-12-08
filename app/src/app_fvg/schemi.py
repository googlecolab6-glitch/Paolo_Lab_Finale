"""Modelli Pydantic dell'API dell'applicazione (conversazioni e messaggi salvati)."""
from typing import Literal

from contratti_fvg.modelli import ChiamataStrumento, Fonte, TestoNonVuoto
from pydantic import BaseModel


class ConversazioneBreve(BaseModel):
    id: str
    titolo: str
    aggiornata_il: str


class MessaggioSalvato(BaseModel):
    id: int
    tipo: Literal["utente", "assistente", "errore"]
    testo: str
    fonti: list[Fonte] | None
    strumenti: list[ChiamataStrumento] | None
    citazioni_scartate: list[str] | None
    creato_il: str


class Conversazione(BaseModel):
    id: str
    titolo: str
    creata_il: str
    aggiornata_il: str
    messaggi: list[MessaggioSalvato]


class NuovoMessaggio(BaseModel):
    messaggio: TestoNonVuoto

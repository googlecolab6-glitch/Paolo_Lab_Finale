"""Modelli Pydantic dell'API dell'applicazione (conversazioni e messaggi salvati)."""
from typing import Annotated, Literal

from contratti_fvg.modelli import ChiamataStrumento, Fonte, TestoNonVuoto
from pydantic import BaseModel, StringConstraints, model_validator


class ConversazioneBreve(BaseModel):
    id: str
    titolo: str
    aggiornata_il: str
    fissata: bool = False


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


LUNGHEZZA_MASSIMA_TITOLO = 100


class ModificaConversazione(BaseModel):
    """Rinomina, puntina o entrambe: i campi assenti non cambiano."""
    titolo: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=LUNGHEZZA_MASSIMA_TITOLO)] | None = None
    fissata: bool | None = None

    @model_validator(mode="after")
    def _qualcosa_da_cambiare(self):
        if self.titolo is None and self.fissata is None:
            raise ValueError("Indicare «titolo» o «fissata»")
        return self

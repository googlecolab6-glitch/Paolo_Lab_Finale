"""Contratto 1 (strumenti -> agente): risultati di `cerca_luoghi` e formato di errore unico.

Aggiunto dal ruolo Agente e strumenti; il formato è quello del ruolo Documenti e retrieval
(README del branch `feature_rag`). Il modello dell'errore (`ErroreStrumento`) è in `modelli.py`
perché compare anche nella risposta del contratto 2: qui lo si riusa, non lo si riscrive.

Regola comune a tutti gli strumenti: un risultato è un errore **se e solo se** ha la chiave
`errore`; un risultato riuscito non ha né `errore` né `ok`.
"""
from pydantic import BaseModel, Field, model_validator

from contratti_fvg.modelli import ErroreStrumento


class Passaggio(BaseModel):
    """Un passaggio di Wikivoyage. Il ruolo 2 manda anche altri campi (tipo, nome, lat, lon,
    info...): vengono ignorati, all'agente servono solo questi."""
    id: str
    testo: str
    localita: str
    sezione: str
    url: str
    punteggio: float


class RisultatiCercaLuoghi(BaseModel):
    """`risultati` più i campi facoltativi con cui il ruolo 2 spiega come ha letto i filtri (all'agente arrivano tali e quali,
    il modello li legge): `localita_intesa` (nome corretto, Task 9), `localita_ignorata` (il nome della regione: nessun filtro),
    `sezione_ignorata` (sezione inesistente o senza passaggi: cercato in tutte) e `nota` (la spiegazione in una frase)."""
    risultati: list[Passaggio] = Field(min_length=1)
    localita_intesa: str | None = None
    localita_ignorata: str | None = None
    sezione_ignorata: str | None = None
    nota: str | None = None

    @model_validator(mode="after")
    def _ordinati_per_punteggio(self):
        punteggi = [p.punteggio for p in self.risultati]
        if punteggi != sorted(punteggi, reverse=True):
            raise ValueError("i risultati devono essere ordinati per punteggio decrescente")
        return self


def errore_strumento(codice: str, messaggio: str, suggerimenti: list[str] | None = None) -> dict:
    """Costruisce l'errore unico `{errore, messaggio, suggerimenti}`; lo usano tutti gli strumenti."""
    return ErroreStrumento(errore=codice, messaggio=messaggio,
                           suggerimenti=suggerimenti or []).model_dump()


def e_errore(risultato: dict) -> bool:
    """True se il risultato di uno strumento è un errore (ha la chiave `errore`)."""
    return "errore" in risultato

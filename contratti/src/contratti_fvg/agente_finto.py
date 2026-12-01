"""Agente finto: solo per sviluppo e test; non è l'agente.

Risponde a /chat con gli esempi del contratto 2, scelti dal testo del messaggio.
"""
from fastapi import FastAPI

from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import RichiestaChat, RispostaChat

app = FastAPI(title="Agente finto FVG")


# Non dipende da LM Studio né dai modelli (regola del contratto 2).
@app.get("/health")
def health() -> dict:
    return {"stato": "ok"}


@app.post("/chat")
def chat(richiesta: RichiestaChat) -> RispostaChat:
    testo = richiesta.messaggio.lower()
    if "errore" in testo:
        esempio = "risposta_turno_fallito"
    elif "meteo" in testo:
        esempio = "risposta_errore_strumento"
    else:
        esempio = "risposta_riuscita"
    return RispostaChat.model_validate(carica_esempio(esempio))

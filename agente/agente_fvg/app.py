"""Servizio HTTP dell'agente (contratto 2): POST /chat e GET /health, porta 8001."""
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import uvicorn
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import RichiestaChat, RispostaChat, risposta_di_errore
from fastapi import FastAPI

from agente_fvg.ciclo import esegui_turno
from agente_fvg.config import Config, carica_config
from agente_fvg.modello import ModelloLMStudio
from agente_fvg.strumenti_mcp import apri_strumenti_mcp

log = logging.getLogger("agente_fvg")

MESSAGGIO_MCP_GIU = "Il server degli strumenti non è raggiungibile."


def crea_app(config: Config, fabbrica_modello=None, fabbrica_strumenti=None) -> FastAPI:
    """Costruisce l'app. Le fabbriche (senza argomenti) servono ai test per iniettare doppioni.

    fabbrica_modello: () -> Modello.
    fabbrica_strumenti: () -> context manager asincrono che restituisce gli Strumenti.
    """
    if fabbrica_modello is None:
        def fabbrica_modello():
            return ModelloLMStudio(config.lmstudio_url, config.modello, config.temperatura,
                                   config.timeout_modello_s)
    if fabbrica_strumenti is None:
        def fabbrica_strumenti():
            return apri_strumenti_mcp(config.mcp_url)

    app = FastAPI(title="Agente FVG")

    # Non tocca LM Studio né il server MCP: l'agente deve risultare avviato anche con LM Studio spento.
    @app.get("/health")
    async def health() -> dict:
        return {"stato": "ok"}

    # Sempre HTTP 200: un turno fallito ha `errore` valorizzato nel corpo, non un codice di stato.
    @app.post("/chat", response_model=RispostaChat)
    async def chat(richiesta: RichiestaChat) -> RispostaChat:
        if config.agente_finto:
            risposta = RispostaChat.model_validate(carica_esempio("risposta_riuscita"))
        else:
            risposta = await _turno(richiesta, config, fabbrica_modello, fabbrica_strumenti)
        _registra(richiesta, risposta)
        return risposta

    return app


async def _turno(richiesta: RichiestaChat, config: Config, fabbrica_modello, fabbrica_strumenti) -> RispostaChat:
    # "oggi" è la data italiana: il server può girare in un contenitore in UTC.
    oggi = datetime.now(ZoneInfo("Europe/Rome")).date()
    risposta = None
    try:
        # Apertura E chiusura della connessione MCP sono nel try: possono sollevare OSError,
        # errori httpx o ExceptionGroup (task group di anyio), quindi si cattura Exception.
        async with fabbrica_strumenti() as strumenti:
            risposta = await esegui_turno(richiesta, fabbrica_modello(), strumenti,
                                          config.max_iterazioni, oggi)
    except Exception:
        # Se il turno era già concluso e fallisce solo la chiusura, il risultato resta valido.
        if risposta is None:
            log.exception("Connessione al server MCP fallita")
            return risposta_di_errore("errore_interno", MESSAGGIO_MCP_GIU)
        log.warning("Errore nella chiusura della connessione MCP (risultato mantenuto)", exc_info=True)
    return risposta


def _registra(richiesta: RichiestaChat, risposta: RispostaChat) -> None:
    # Una riga, senza il contenuto dei messaggi.
    esito = risposta.errore.codice if risposta.errore else "risposta"
    log.info("chat conversazione=%s esito=%s chiamate_strumenti=%d citazioni_scartate=%d",
             richiesta.id_conversazione, esito, len(risposta.strumenti), len(risposta.citazioni_scartate))


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    uvicorn.run(crea_app(carica_config()), host="0.0.0.0", port=8001)

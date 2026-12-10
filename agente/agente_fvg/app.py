"""Servizio HTTP dell'agente (contratto 2): POST /chat, POST /chat/stream e GET /health, porta 8001."""
import asyncio
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import uvicorn
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import EventoFine, RichiestaChat, RispostaChat, evento_sse, risposta_di_errore
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

from agente_fvg.ciclo import MESSAGGIO_ERRORE_INTERNO, Eventi, esegui_turno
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

    # Un turno completo, comune a /chat e /chat/stream (una riga di log per turno).
    async def rispondi(richiesta: RichiestaChat, eventi: Eventi | None = None) -> RispostaChat:
        if config.agente_finto:
            risposta = RispostaChat.model_validate(carica_esempio("risposta_riuscita"))
        else:
            risposta = await _turno(richiesta, config, fabbrica_modello, fabbrica_strumenti, eventi)
        _registra(richiesta, risposta)
        return risposta

    # Sempre HTTP 200: un turno fallito ha `errore` valorizzato nel corpo, non un codice di stato.
    @app.post("/chat", response_model=RispostaChat)
    async def chat(richiesta: RichiestaChat) -> RispostaChat:
        return await rispondi(richiesta)

    # Contratto 2, estensione: gli stessi passi come server-sent events; l'ultimo è sempre `fine`,
    # con la stessa RispostaChat di POST /chat (anche per errori e agente finto).
    @app.post("/chat/stream")
    async def chat_stream(richiesta: RichiestaChat) -> StreamingResponse:
        return StreamingResponse(_eventi_del_turno(richiesta, rispondi), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache"})

    return app


async def _eventi_del_turno(richiesta: RichiestaChat, rispondi):
    """Il turno gira in un task che mette gli eventi in una coda; qui li si manda uno per uno.

    Se il client si disconnette, il generatore viene chiuso e il task cancellato (il turno si ferma).
    """
    coda: asyncio.Queue = asyncio.Queue()

    async def produci() -> None:
        try:
            risposta = await rispondi(richiesta, coda.put)
        except Exception:
            # Non dovrebbe succedere (il turno trasforma ogni guasto in una RispostaChat), ma senza `fine`
            # il client resterebbe in attesa per sempre.
            log.exception("Streaming del turno fallito")
            risposta = risposta_di_errore("errore_interno", MESSAGGIO_ERRORE_INTERNO)
        await coda.put(EventoFine(risposta=risposta))

    compito = asyncio.create_task(produci())
    try:
        while True:
            evento = await coda.get()
            yield evento_sse(evento)
            if isinstance(evento, EventoFine):
                return
    finally:
        compito.cancel()  # nessun effetto se il turno è già finito


async def _turno(richiesta: RichiestaChat, config: Config, fabbrica_modello, fabbrica_strumenti,
                 eventi: Eventi | None = None) -> RispostaChat:
    # "oggi" è la data italiana: il server può girare in un contenitore in UTC.
    oggi = datetime.now(ZoneInfo("Europe/Rome")).date()
    risposta = None
    try:
        # Apertura E chiusura della connessione MCP sono nel try: possono sollevare OSError,
        # errori httpx o ExceptionGroup (task group di anyio), quindi si cattura Exception.
        async with fabbrica_strumenti() as strumenti:
            risposta = await esegui_turno(richiesta, fabbrica_modello(), strumenti,
                                          config.max_iterazioni, oggi, eventi,
                                          controllo_fuori_tema=config.controllo_fuori_tema,
                                          revisione_bozza=config.revisione_bozza)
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

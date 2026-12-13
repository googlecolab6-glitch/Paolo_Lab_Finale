"""Applicazione FastAPI: API delle conversazioni e pagina statica.

Avvio: `uvicorn --factory app_fvg.principale:crea_app`
"""
from collections.abc import AsyncIterator, Generator
from pathlib import Path

import httpx
from contratti_fvg.modelli import Evento, EventoFine, RichiestaChat, RispostaChat, evento_sse
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from app_fvg import client_agente, db
from app_fvg.config import Impostazioni
from app_fvg.schemi import Conversazione, ConversazioneBreve, ModificaConversazione, NuovoMessaggio

# Relativa al modulo (non alla directory corrente): funziona anche da pacchetto installato.
CARTELLA_STATICA = Path(__file__).parent / "static"
# Il browser può tenere i file ma deve chiedere ogni volta se sono cambiati (304 se no): senza, dopo un aggiornamento usava
# app.js e stile.css vecchi. Per chi li ha già in cache c'è anche «?v=» in index.html: va cambiato quando cambiano i file.
SENZA_CACHE_CIECA = {"Cache-Control": "no-cache"}


class FileStatici(StaticFiles):
    async def get_response(self, path, scope):
        risposta = await super().get_response(path, scope)
        risposta.headers.update(SENZA_CACHE_CIECA)
        return risposta


def crea_app(
    impostazioni: Impostazioni | None = None,
    transport: httpx.BaseTransport | None = None,
) -> FastAPI:
    """Crea l'applicazione; `transport` serve solo ai test per simulare l'agente."""
    impostazioni = impostazioni or Impostazioni()
    db.inizializza(impostazioni.db_percorso)
    app = FastAPI(title="Assistente di viaggio FVG")

    @app.get("/")
    def pagina_principale() -> FileResponse:
        return FileResponse(CARTELLA_STATICA / "index.html", headers=SENZA_CACHE_CIECA)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"stato": "ok"}

    @app.get("/api/conversazioni")
    def elenco() -> list[ConversazioneBreve]:
        return db.elenco_conversazioni(impostazioni.db_percorso)

    @app.post("/api/conversazioni", status_code=201)
    def crea() -> Conversazione:
        return db.crea_conversazione(impostazioni.db_percorso)

    @app.get("/api/conversazioni/{id_conversazione}")
    def leggi(id_conversazione: str) -> Conversazione:
        conversazione = db.leggi_conversazione(impostazioni.db_percorso, id_conversazione)
        if conversazione is None:
            raise HTTPException(status_code=404, detail="Conversazione non trovata")
        return conversazione

    # Rinomina, puntina ed eliminazione: estensioni facoltative della traccia.
    @app.patch("/api/conversazioni/{id_conversazione}")
    def modifica(id_conversazione: str, nuova: ModificaConversazione) -> Conversazione:
        percorso = impostazioni.db_percorso
        if nuova.titolo is not None:
            db.rinomina_conversazione(percorso, id_conversazione, nuova.titolo)
        if nuova.fissata is not None:
            db.fissa_conversazione(percorso, id_conversazione, nuova.fissata)
        conversazione = db.leggi_conversazione(percorso, id_conversazione)
        if conversazione is None:
            raise HTTPException(status_code=404, detail="Conversazione non trovata")
        return conversazione

    @app.delete("/api/conversazioni/{id_conversazione}", status_code=204)
    def elimina(id_conversazione: str) -> Response:
        if not db.elimina_conversazione(impostazioni.db_percorso, id_conversazione):
            raise HTTPException(status_code=404, detail="Conversazione non trovata")
        return Response(status_code=204)

    def prepara_turno(id_conversazione: str, nuovo: NuovoMessaggio) -> RichiestaChat:
        """Comune ai due endpoint dei messaggi: 404, cronologia, messaggio dell'utente salvato."""
        percorso = impostazioni.db_percorso
        # Il controllo va fatto prima: salvare su una conversazione inesistente darebbe un errore del database.
        if db.leggi_conversazione(percorso, id_conversazione) is None:
            raise HTTPException(status_code=404, detail="Conversazione non trovata")
        # La cronologia si legge PRIMA di salvare il messaggio, così non contiene il messaggio nuovo.
        cronologia = db.leggi_cronologia(percorso, id_conversazione, impostazioni.cronologia_max_messaggi)
        db.salva_messaggio_utente(percorso, id_conversazione, nuovo.messaggio)
        return RichiestaChat(id_conversazione=id_conversazione, messaggio=nuovo.messaggio, cronologia=cronologia)

    @app.post("/api/conversazioni/{id_conversazione}/messaggi")
    def invia_messaggio(id_conversazione: str, nuovo: NuovoMessaggio) -> RispostaChat:
        richiesta = prepara_turno(id_conversazione, nuovo)
        risposta = client_agente.chiedi(impostazioni.agente_url, richiesta,
                                        impostazioni.agente_timeout_s, transport=transport)
        db.salva_risposta(impostazioni.db_percorso, id_conversazione, risposta)
        return risposta

    # Lo stesso turno con gli eventi dell'agente man mano (spec §15.6). La funzione è sincrona: 404 e salvataggio
    # del messaggio avvengono prima che parta la risposta; il generatore gira poi nel threadpool.
    @app.post("/api/conversazioni/{id_conversazione}/messaggi/stream")
    def invia_messaggio_in_streaming(id_conversazione: str, nuovo: NuovoMessaggio) -> StreamingResponse:
        richiesta = prepara_turno(id_conversazione, nuovo)
        eventi = client_agente.chiedi_in_streaming(impostazioni.agente_url, richiesta,
                                                   impostazioni.agente_timeout_s, transport=transport)
        # no-cache e X-Accel-Buffering: nessun proxy deve trattenere gli eventi fino alla fine.
        return StreamingResponse(_nel_threadpool(_inoltra_eventi(eventi, impostazioni.db_percorso, id_conversazione)),
                                 media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # Montata per ultima: le rotte sopra hanno la precedenza.
    app.mount("/static", FileStatici(directory=CARTELLA_STATICA), name="static")
    return app


def _inoltra_eventi(eventi: Generator[Evento, None, None], percorso: Path,
                    id_conversazione: str) -> Generator[str, None, None]:
    """Inoltra gli eventi al browser come SSE e salva **solo** la risposta di `fine`, una volta.

    La risposta si salva prima di mandare `fine`: quando il browser lo riceve e rilegge la conversazione, la trova.
    Se il browser se ne va prima di `fine`, il generatore viene chiuso: nulla di parziale salvato e connessione con
    l'agente chiusa (che interrompe il turno).
    """
    try:
        for evento in eventi:
            if isinstance(evento, EventoFine):
                db.salva_risposta(percorso, id_conversazione, evento.risposta)
            yield evento_sse(evento)
    finally:
        eventi.close()


async def _nel_threadpool(generatore: Generator[str, None, None]) -> AsyncIterator[str]:
    """Come `iterate_in_threadpool` di Starlette, ma il generatore viene **sempre** chiuso.

    Quando il browser si disconnette Starlette cancella la risposta, ma non chiude il generatore sincrono: la
    connessione con l'agente resterebbe aperta e il turno continuerebbe. Qui la cancellazione arriva dopo che il
    `next` in corso è finito (l'attesa del prossimo evento dell'agente non si interrompe a metà), poi `close()`.
    """
    try:
        while True:
            # `next` con un valore predefinito: StopIteration non deve attraversare il threadpool.
            elemento = await run_in_threadpool(next, generatore, None)
            if elemento is None:
                return
            yield elemento
    finally:
        generatore.close()

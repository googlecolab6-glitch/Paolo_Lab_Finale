"""Applicazione FastAPI: API delle conversazioni e pagina statica.

Avvio: `uvicorn --factory app_fvg.principale:crea_app`
"""
from pathlib import Path

import httpx
from contratti_fvg.modelli import RichiestaChat, RispostaChat
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app_fvg import client_agente, db
from app_fvg.config import Impostazioni
from app_fvg.schemi import Conversazione, ConversazioneBreve, NuovoMessaggio

# Relativa al modulo (non alla directory corrente): funziona anche da pacchetto installato.
CARTELLA_STATICA = Path(__file__).parent / "static"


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
        return FileResponse(CARTELLA_STATICA / "index.html")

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

    @app.post("/api/conversazioni/{id_conversazione}/messaggi")
    def invia_messaggio(id_conversazione: str, nuovo: NuovoMessaggio) -> RispostaChat:
        percorso = impostazioni.db_percorso
        # Il controllo va fatto prima: salvare su una conversazione inesistente darebbe un errore del database.
        if db.leggi_conversazione(percorso, id_conversazione) is None:
            raise HTTPException(status_code=404, detail="Conversazione non trovata")
        # La cronologia si legge PRIMA di salvare il messaggio, così non contiene il messaggio nuovo.
        cronologia = db.leggi_cronologia(percorso, id_conversazione, impostazioni.cronologia_max_messaggi)
        db.salva_messaggio_utente(percorso, id_conversazione, nuovo.messaggio)
        richiesta = RichiestaChat(id_conversazione=id_conversazione, messaggio=nuovo.messaggio,
                                  cronologia=cronologia)
        risposta = client_agente.chiedi(impostazioni.agente_url, richiesta,
                                        impostazioni.agente_timeout_s, transport=transport)
        db.salva_risposta(percorso, id_conversazione, risposta)
        return risposta

    # Montata per ultima: le rotte sopra hanno la precedenza.
    app.mount("/static", StaticFiles(directory=CARTELLA_STATICA), name="static")
    return app

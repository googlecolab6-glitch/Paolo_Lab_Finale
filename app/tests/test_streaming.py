"""Streaming nel sito (spec §15.6): `chiedi_in_streaming` e `POST /api/conversazioni/{id}/messaggi/stream`."""
import asyncio
import json
import threading

import anyio
import httpx
import pytest
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import (EventoFine, EventoStrumentoFine, EventoStrumentoInizio, EventoTesto,
                                   RichiestaChat, RispostaChat, evento_sse, leggi_evento)
from fastapi.testclient import TestClient

from app_fvg import db
from app_fvg.client_agente import MESSAGGIO_NON_RAGGIUNGIBILE, MESSAGGIO_TIMEOUT, chiedi_in_streaming
from app_fvg.config import Impostazioni
from app_fvg.principale import _inoltra_eventi, _nel_threadpool, crea_app

URL = "http://agente:8001"
RISPOSTA = RispostaChat.model_validate(carica_esempio("risposta_riuscita"))
EVENTI = [
    EventoTesto(testo="Controllo "),
    EventoStrumentoInizio(nome="cerca_luoghi", argomenti={"query": "cosa vedere", "localita": "Cividale del Friuli"}),
    EventoStrumentoFine(nome="cerca_luoghi", esito="ok", durata_ms=612),
    EventoTesto(testo="Ecco il Tempietto "),
    EventoTesto(testo="[F1]."),
    EventoFine(risposta=RISPOSTA),
]


class _Flusso(httpx.SyncByteStream):
    """Corpo SSE dell'agente finto, a pezzi; `dopo` viene sollevata a metà, `chiuso` registra `close()`.

    `close()` è ciò che httpx chiama quando la risposta si chiude: con il trasporto vero chiude la connessione.
    """

    def __init__(self, eventi, dopo=None, chiuso=None):
        self.eventi, self.dopo, self.chiuso = eventi, dopo, chiuso

    def __iter__(self):
        for evento in self.eventi:
            yield evento_sse(evento).encode("utf-8")
        if self.dopo is not None:
            raise self.dopo

    def close(self):
        if self.chiuso is not None:
            self.chiuso.append(True)


def _agente(eventi, dopo=None, viste=None, chiuso=None):
    def gestore(request: httpx.Request) -> httpx.Response:
        if viste is not None:
            viste.append(request)
        return httpx.Response(200, headers={"content-type": "text/event-stream"},
                              stream=_Flusso(eventi, dopo, chiuso))
    return gestore


def _client(tmp_path, gestore):
    impostazioni = Impostazioni(agente_url="http://agente", agente_timeout_s=5,
                                cronologia_max_messaggi=20, db_percorso=tmp_path / "c.db")
    return TestClient(crea_app(impostazioni, transport=httpx.MockTransport(gestore)))


def _nuova(client) -> str:
    return client.post("/api/conversazioni").json()["id"]


def _scrivi_in_streaming(client, id_conv, testo):
    return client.post(f"/api/conversazioni/{id_conv}/messaggi/stream", json={"messaggio": testo})


def _eventi_sse(corpo: str):
    blocchi = [b for b in corpo.split("\n\n") if b]
    assert all(b.startswith("data: ") for b in blocchi)
    return [leggi_evento(b[len("data: "):]) for b in blocchi]


def _messaggi(client, id_conv):
    return client.get(f"/api/conversazioni/{id_conv}").json()["messaggi"]


# --- endpoint del sito -------------------------------------------------------------------------------------------

def test_inoltro_eventi_e_salvataggio_finale(tmp_path):
    client = _client(tmp_path, _agente(EVENTI))
    id_conv = _nuova(client)
    risposta = _scrivi_in_streaming(client, id_conv, "Cosa vedere a Cividale?")
    assert risposta.status_code == 200
    assert risposta.headers["content-type"].startswith("text/event-stream")
    assert _eventi_sse(risposta.text) == EVENTI
    messaggi = _messaggi(client, id_conv)
    assert [m["tipo"] for m in messaggi] == ["utente", "assistente"]
    assert messaggi[0]["testo"] == "Cosa vedere a Cividale?"
    assert messaggi[1]["testo"] == RISPOSTA.risposta
    assert messaggi[1]["fonti"] == [f.model_dump() for f in RISPOSTA.fonti]
    assert messaggi[1]["strumenti"] == [s.model_dump() for s in RISPOSTA.strumenti]
    assert client.get(f"/api/conversazioni/{id_conv}").json()["titolo"] == "Cosa vedere a Cividale?"


def test_stream_interrotto(tmp_path):
    client = _client(tmp_path, _agente([EventoTesto(testo="Ecco il Tem"), EventoTesto(testo="pietto [F1]")]))
    id_conv = _nuova(client)
    eventi = _eventi_sse(_scrivi_in_streaming(client, id_conv, "ciao").text)
    assert eventi[:2] == [EventoTesto(testo="Ecco il Tem"), EventoTesto(testo="pietto [F1]")]
    assert len(eventi) == 3
    assert isinstance(eventi[-1], EventoFine)
    assert eventi[-1].risposta.errore.codice == "agente_non_raggiungibile"
    messaggi = _messaggi(client, id_conv)
    assert [m["tipo"] for m in messaggi] == ["utente", "errore"]
    assert messaggi[1]["testo"] == MESSAGGIO_NON_RAGGIUNGIBILE
    assert not any("Tem" in m["testo"] for m in messaggi)


def test_agente_spento(tmp_path):
    def gestore(request):
        raise httpx.ConnectError("x")

    client = _client(tmp_path, gestore)
    id_conv = _nuova(client)
    eventi = _eventi_sse(_scrivi_in_streaming(client, id_conv, "ciao").text)
    assert len(eventi) == 1
    assert eventi[0].risposta.errore.codice == "agente_non_raggiungibile"
    assert [m["tipo"] for m in _messaggi(client, id_conv)] == ["utente", "errore"]


def test_404(tmp_path):
    chiamate = []
    client = _client(tmp_path, _agente(EVENTI, viste=chiamate))
    risposta = _scrivi_in_streaming(client, "inesistente", "ciao")
    assert risposta.status_code == 404
    assert risposta.json()["detail"] == "Conversazione non trovata"
    assert chiamate == []
    assert client.get("/api/conversazioni").json() == []


def test_timeout_fra_eventi(tmp_path):
    client = _client(tmp_path, _agente([EventoTesto(testo="Ecco ")], dopo=httpx.ReadTimeout("x")))
    id_conv = _nuova(client)
    eventi = _eventi_sse(_scrivi_in_streaming(client, id_conv, "ciao").text)
    assert eventi[0] == EventoTesto(testo="Ecco ")
    assert eventi[-1].risposta.errore.codice == "timeout_agente"
    assert eventi[-1].risposta.errore.messaggio == MESSAGGIO_TIMEOUT
    messaggi = _messaggi(client, id_conv)
    assert [m["tipo"] for m in messaggi] == ["utente", "errore"]
    assert messaggi[1]["testo"] == MESSAGGIO_TIMEOUT


def test_turno_fallito_dell_agente_salvato_come_errore(tmp_path):
    fallita = RispostaChat.model_validate(carica_esempio("risposta_turno_fallito"))
    client = _client(tmp_path, _agente([EventoFine(risposta=fallita)]))
    id_conv = _nuova(client)
    eventi = _eventi_sse(_scrivi_in_streaming(client, id_conv, "ciao").text)
    assert eventi == [EventoFine(risposta=fallita)]
    assert [m["tipo"] for m in _messaggi(client, id_conv)] == ["utente", "errore"]


def test_cronologia_inviata_come_nell_endpoint_classico(tmp_path):
    viste = []
    client = _client(tmp_path, _agente(EVENTI, viste=viste))
    id_conv = _nuova(client)
    _scrivi_in_streaming(client, id_conv, "primo")
    _scrivi_in_streaming(client, id_conv, "secondo")
    assert viste[-1].url.path == "/chat/stream"
    corpo = json.loads(viste[-1].content)
    assert corpo["messaggio"] == "secondo"
    assert [(m["ruolo"], m["testo"]) for m in corpo["cronologia"]] == [("utente", "primo"),
                                                                     ("assistente", RISPOSTA.risposta)]


def test_messaggio_di_soli_spazi_422(tmp_path):
    chiamate = []
    client = _client(tmp_path, _agente(EVENTI, viste=chiamate))
    id_conv = _nuova(client)
    assert _scrivi_in_streaming(client, id_conv, "   ").status_code == 422
    assert _messaggi(client, id_conv) == []
    assert chiamate == []


def test_browser_disconnesso_niente_salvato_e_agente_chiuso(percorso_db):
    """Se il generatore dell'inoltro viene chiuso prima di `fine` (browser andato via), non si salva nulla."""
    id_conv = db.crea_conversazione(percorso_db).id
    chiuso = []
    eventi = chiedi_in_streaming(URL, _richiesta(), 5.0,
                                 transport=httpx.MockTransport(_agente(EVENTI, chiuso=chiuso)))
    inoltro = _inoltra_eventi(eventi, percorso_db, id_conv)
    assert leggi_evento(next(inoltro)[len("data: "):]) == EVENTI[0]
    inoltro.close()
    assert chiuso == [True]
    assert db.leggi_conversazione(percorso_db, id_conv).messaggi == []


def test_nel_threadpool_chiude_il_generatore_se_la_risposta_e_cancellata():
    """Starlette cancella la risposta quando il browser se ne va, ma da solo non chiude il generatore sincrono.

    La cancellazione è fatta come in `StreamingResponse` di Starlette: un task group di anyio e
    `cancel_scope.cancel()`. Non con `asyncio.Task.cancel()`: quella non aspetta il thread che sta eseguendo
    `next()` e `close()` arriverebbe a generatore ancora in esecuzione ("generator already executing").
    """
    chiuso, sblocca = [], threading.Event()

    def generatore():
        try:
            yield "a"
            sblocca.wait(5)  # come l'attesa del prossimo evento dell'agente
            yield "b"
            yield "c"
        finally:
            chiuso.append(True)

    # Il test tiene un riferimento al generatore: così non può chiuderlo il garbage collector, solo `_nel_threadpool`.
    sincrono = generatore()

    async def prova():
        ricevuti = []

        async def consuma():
            async for elemento in _nel_threadpool(sincrono):
                ricevuti.append(elemento)

        async with anyio.create_task_group() as gruppo:
            gruppo.start_soon(consuma)
            while not ricevuti:
                await anyio.sleep(0.01)
            gruppo.cancel_scope.cancel()  # il browser si è disconnesso
            sblocca.set()  # l'agente manda l'evento che il thread stava aspettando
        return ricevuti

    ricevuti = anyio.run(prova)
    assert chiuso == [True]
    # Il `next` già in corso finisce ("b"), poi il generatore si chiude: "c" non viene mai chiesto.
    assert ricevuti[0] == "a" and "c" not in ricevuti


def test_nel_threadpool_inoltra_tutto():
    async def prova():
        return [e async for e in _nel_threadpool(e for e in ["a", "b"])]

    assert asyncio.run(prova()) == ["a", "b"]


# --- client dell'agente ------------------------------------------------------------------------------------------

def _richiesta() -> RichiestaChat:
    return RichiestaChat.model_validate(carica_esempio("richiesta"))


def _in_streaming(gestore):
    return list(chiedi_in_streaming(URL + "/", _richiesta(), 5.0, transport=httpx.MockTransport(gestore)))


def test_client_chiama_chat_stream_con_lo_stesso_corpo():
    viste = []
    assert _in_streaming(_agente(EVENTI, viste=viste)) == EVENTI
    assert viste[0].method == "POST"
    assert viste[0].url.path == "/chat/stream"
    assert json.loads(viste[0].content) == _richiesta().model_dump(mode="json")


def test_client_si_ferma_a_fine():
    # Quello che arriva dopo `fine` non conta (per contratto lo stream si chiude lì).
    eventi = _in_streaming(_agente([EventoFine(risposta=RISPOSTA), EventoTesto(testo="dopo")]))
    assert eventi == [EventoFine(risposta=RISPOSTA)]


def test_client_righe_vuote_e_commenti_ignorati():
    def gestore(request):
        corpo = (": commento\n\n" + evento_sse(EventoTesto(testo="a")).replace("\n", "\r\n")
                 + evento_sse(EventoFine(risposta=RISPOSTA)))
        return httpx.Response(200, content=corpo.encode("utf-8"))

    assert _in_streaming(gestore) == [EventoTesto(testo="a"), EventoFine(risposta=RISPOSTA)]


@pytest.mark.parametrize("gestore", [
    lambda r: httpx.Response(500, text="<html>errore</html>"),
    lambda r: httpx.Response(200, content=b"data: {\"tipo\": \"sconosciuto\"}\n\n"),
    lambda r: httpx.Response(200, content=b"data: non json\n\n"),
    lambda r: httpx.Response(200, content=b""),
    _agente([EventoTesto(testo="a")], dopo=httpx.RemoteProtocolError("chiusa")),
])
def test_client_guasti_diventano_agente_non_raggiungibile(gestore):
    eventi = _in_streaming(gestore)
    assert isinstance(eventi[-1], EventoFine)
    assert eventi[-1].risposta.errore.codice == "agente_non_raggiungibile"
    assert eventi[-1].risposta.errore.messaggio == MESSAGGIO_NON_RAGGIUNGIBILE
    assert all(not isinstance(e, EventoFine) for e in eventi[:-1])


def test_client_timeout_all_apertura():
    def gestore(request):
        raise httpx.ReadTimeout("x")

    eventi = _in_streaming(gestore)
    assert [e.risposta.errore.codice for e in eventi] == ["timeout_agente"]


def test_client_url_non_valido():
    eventi = list(chiedi_in_streaming("non un url", _richiesta(), 5.0))
    assert eventi[-1].risposta.errore.codice == "agente_non_raggiungibile"


def test_client_timeout_fra_eventi_e_connessione(monkeypatch):
    usati = []
    originale = httpx.Client.__init__

    def registra(self, *args, **kwargs):
        usati.append(kwargs["timeout"])
        originale(self, *args, **kwargs)

    monkeypatch.setattr(httpx.Client, "__init__", registra)
    _in_streaming(_agente(EVENTI))
    assert usati == [httpx.Timeout(5.0, connect=10)]


# --- impostazioni ------------------------------------------------------------------------------------------------

def test_timeout_predefinito_660(monkeypatch):
    monkeypatch.delenv("AGENTE_TIMEOUT_S", raising=False)
    assert Impostazioni().agente_timeout_s == 660

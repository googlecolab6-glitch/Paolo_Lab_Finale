"""Test del server MCP: sessione in memoria (nessuna porta, nessuna rete)."""
import json

import httpx
import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from strumenti_fvg import server as modulo_server
from strumenti_fvg.server import server

COORDINATE = {
    "Udine": (46.06093, 13.24124),
    "Cividale del Friuli": (46.09453, 13.43145),
}


@pytest.fixture
def anyio_backend():
    return "asyncio"  # trio non è richiesto


def _gestore(richiesta: httpx.Request) -> httpx.Response:
    lat, lon = COORDINATE[richiesta.url.params["name"]]
    return httpx.Response(200, json={"results": [
        {"name": richiesta.url.params["name"], "latitude": lat, "longitude": lon,
         "admin1": "Friuli Venezia Giulia"}
    ]})


def _json(risultato) -> dict:
    return json.loads(risultato.content[0].text)


@pytest.mark.anyio
async def test_elenco_strumenti():
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        elenco = (await sessione.list_tools()).tools
    assert {t.name for t in elenco} == {"cerca_luoghi", "meteo", "distanza"}
    meteo = next(t for t in elenco if t.name == "meteo")
    assert meteo.inputSchema["required"] == ["localita", "data"]


@pytest.mark.anyio
async def test_descrizione_cerca_luoghi_guida_sulla_sezione():
    # Dopo la terza valutazione: il modello inventava sezioni («attrazioni»). La descrizione dà
    # esempi di nomi validi e dice di omettere il filtro nel dubbio.
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        elenco = (await sessione.list_tools()).tools
    descrizione = next(t for t in elenco if t.name == "cerca_luoghi").description
    assert "Cosa vedere" in descrizione
    assert "ometti il filtro" in descrizione


@pytest.mark.anyio
async def test_descrizione_cerca_luoghi_guida_su_localita_e_query():
    # Spec §15.5 (decisione §13.2 del ruolo 2): lo strumento non ha memoria della conversazione.
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        elenco = (await sessione.list_tools()).tools
    descrizione = next(t for t in elenco if t.name == "cerca_luoghi").description
    assert "anche se l'utente non la ripete" in descrizione
    assert "forma autonoma" in descrizione
    assert "predefinito 5" not in descrizione


@pytest.mark.anyio
async def test_cerca_luoghi_k_facoltativo_senza_valore_predefinito(monkeypatch):
    # Senza k decide il RAG (1 o 3): il server non deve mettere un numero fisso.
    chiamate = []

    def registra(query, localita, sezione, k):
        chiamate.append(k)
        return {"risultati": []}

    monkeypatch.setattr(modulo_server, "cerca_luoghi", registra)
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        schema = next(t for t in (await sessione.list_tools()).tools
                      if t.name == "cerca_luoghi").inputSchema
        await sessione.call_tool("cerca_luoghi", {"query": "musei"})
        await sessione.call_tool("cerca_luoghi", {"query": "musei", "k": 2})
    assert schema["required"] == ["query"]
    assert chiamate == [None, 2]


@pytest.mark.anyio
async def test_cerca_luoghi_passa_i_campi_in_piu_del_rag(monkeypatch):
    # localita_intesa / vicino_a_inteso del ruolo 2 arrivano all'agente così come sono.
    risposta_rag = {"risultati": [{"id": "Cividale_del_Friuli#Cosa_vedere#3", "testo": "t",
                                   "localita": "Cividale del Friuli", "sezione": "Cosa vedere",
                                   "url": "u", "punteggio": 0.9}],
                    "localita_intesa": "Cividale del Friuli"}
    monkeypatch.setattr(modulo_server, "cerca_luoghi", lambda *a: risposta_rag)
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        risultato = await sessione.call_tool("cerca_luoghi", {"query": "x", "localita": "cividal"})
    assert _json(risultato) == risposta_rag


@pytest.mark.anyio
async def test_chiamata_distanza(monkeypatch):
    monkeypatch.setattr(modulo_server, "crea_client_http",
                        lambda: httpx.Client(transport=httpx.MockTransport(_gestore)))
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        risultato = await sessione.call_tool(
            "distanza", {"da": "Cividale del Friuli", "a": "Udine"})
    assert _json(risultato)["km"] == 15.1


@pytest.mark.anyio
async def test_errore_interno(monkeypatch):
    def guasta(*args, **kwargs):
        raise RuntimeError("guasto simulato")

    monkeypatch.setattr(modulo_server, "distanza", guasta)
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        risultato = await sessione.call_tool("distanza", {"da": "Udine", "a": "Trieste"})
    assert _json(risultato) == {"errore": "errore_interno",
                                "messaggio": "Errore interno durante il calcolo della distanza.",
                                "suggerimenti": []}


@pytest.mark.anyio
async def test_cerca_luoghi_via_mcp():
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        risultato = await sessione.call_tool(
            "cerca_luoghi", {"query": "musei", "localita": "Udine"})
    assert len(_json(risultato)["risultati"]) == 2


@pytest.mark.anyio
async def test_cerca_luoghi_filtri_vuoti_sono_nessun_filtro():
    # I modelli piccoli mandano "" per dire «nessun filtro».
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        r1 = _json(await sessione.call_tool("cerca_luoghi", {"query": "musei", "localita": ""}))
        r2 = _json(await sessione.call_tool(
            "cerca_luoghi", {"query": "x", "localita": "Udine", "sezione": "  "}))
    assert len(r1["risultati"]) == 5
    assert len(r2["risultati"]) == 2


def test_porta_8002():
    # La 8001 è dell'agente (contratto 2): il server MCP usa la 8002.
    assert server.settings.port == 8002

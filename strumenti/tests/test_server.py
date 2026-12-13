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
    assert "omettila" in descrizione


@pytest.mark.anyio
async def test_descrizione_cerca_luoghi_dice_cos_e_la_localita_e_di_riprovare():
    # Task 10.8 (batteria): il modello passava "Casa di Primo Carnera" come localita e non riprovava dopo un errore.
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        elenco = (await sessione.list_tools()).tools
    descrizione = next(t for t in elenco if t.name == "cerca_luoghi").description
    assert "non un museo" in descrizione and "ometti «localita»" in descrizione
    assert "riprova" in descrizione
    # giro 2 (casi c03/k01): con la località sottintesa il modello passava la regione
    assert "Venzone" in descrizione and "non la regione" in descrizione


@pytest.mark.anyio
async def test_schema_cerca_luoghi_k_facoltativo_senza_predefinito():
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        elenco = (await sessione.list_tools()).tools
    strumento = next(t for t in elenco if t.name == "cerca_luoghi")
    assert strumento.inputSchema["required"] == ["query"]
    assert strumento.inputSchema["properties"]["k"].get("default") is None
    assert "localita" in strumento.description
    assert "autonoma" in strumento.description


@pytest.mark.anyio
async def test_eccezione_del_motore_diventa_errore_interno(monkeypatch):
    def guasta(*args, **kwargs):
        raise RuntimeError("guasto simulato")

    monkeypatch.setattr(modulo_server, "cerca_luoghi", guasta)
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        risultato = await sessione.call_tool("cerca_luoghi", {"query": "x"})
    assert _json(risultato)["errore"] == "errore_interno"


@pytest.mark.parametrize("finto, avviata", [("1", False), ("0", True)])
def test_main_avvia_il_motore_solo_con_il_vero(monkeypatch, finto, avviata):
    class _Motore:
        chiamato = False

        def avvia(self):
            _Motore.chiamato = True

    monkeypatch.setenv("CERCA_LUOGHI_FINTO", finto)
    monkeypatch.setattr(modulo_server, "motore_rag", lambda: _Motore())
    monkeypatch.setattr(server, "run", lambda transport: None)
    modulo_server.main()
    assert _Motore.chiamato is avviata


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


@pytest.mark.anyio
async def test_cerca_luoghi_offre_al_coperto():
    strumento = next(s for s in await server.list_tools() if s.name == "cerca_luoghi")
    assert "al_coperto" in strumento.inputSchema["properties"] and strumento.inputSchema["required"] == ["query"]
    assert "al_coperto" in strumento.description

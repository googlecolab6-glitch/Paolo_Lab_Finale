import mcp.types as tipi
import pytest
from mcp import ClientSession
from mcp.shared.memory import create_connected_server_and_client_session

from agente_fvg.strumenti_mcp import StrumentiMCP, converti_strumento, interpreta_risultato


def _testo(t: str, **kw) -> tipi.CallToolResult:
    return tipi.CallToolResult(content=[tipi.TextContent(type="text", text=t)], **kw)


def test_converti_strumento():
    schema = {"type": "object", "properties": {"localita": {"type": "string"}}}
    t = tipi.Tool(name="meteo", description="d", inputSchema=schema)
    assert converti_strumento(t) == {
        "type": "function",
        "function": {"name": "meteo", "description": "d", "parameters": schema},
    }


def test_risultato_testo():
    assert interpreta_risultato(_testo('{"ok": true, "km": 1.0}')) == {"ok": True, "km": 1.0}


def test_risultato_strutturato_con_result():
    r = tipi.CallToolResult(content=[], structuredContent={"result": {"ok": True, "x": 1}})
    assert interpreta_risultato(r) == {"ok": True, "x": 1}


def test_risultato_errore_mcp():
    r = interpreta_risultato(_testo("validation error", isError=True))
    assert r["ok"] is False
    assert r["errore"]["codice"] == "ARGOMENTI_NON_VALIDI"
    assert "validation error" in r["errore"]["messaggio"]


def test_risultato_illeggibile():
    assert interpreta_risultato(_testo("non json"))["errore"]["codice"] == "ERRORE_INTERNO"


def test_risultato_senza_testo_o_non_dict():
    assert interpreta_risultato(tipi.CallToolResult(content=[]))["errore"]["codice"] == "ERRORE_INTERNO"
    assert interpreta_risultato(_testo("[1, 2]"))["errore"]["codice"] == "ERRORE_INTERNO"


@pytest.mark.anyio
async def test_con_server_vero(monkeypatch):
    monkeypatch.setenv("CERCA_LUOGHI_FINTO", "1")
    from strumenti_fvg.server import server

    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        assert isinstance(sessione, ClientSession)
        strumenti = StrumentiMCP(sessione)
        nomi = {t["function"]["name"] for t in await strumenti.elenco()}
        assert {"cerca_luoghi", "meteo", "distanza"} <= nomi
        r = await strumenti.chiama("cerca_luoghi", {"query": "x", "localita": "Udine"})
        assert r["ok"] is True
        r = await strumenti.chiama("meteo", {"localita": "Udine"})
        assert r["errore"]["codice"] == "ARGOMENTI_NON_VALIDI"

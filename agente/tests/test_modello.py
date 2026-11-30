import json

import httpx
import openai
import pytest

from agente_fvg.modello import ChiamataRichiesta, ModelloLMStudio, ModelloNonRaggiungibile, RispostaModello

pytestmark = pytest.mark.anyio


def _risposta_openai(message: dict, finish_reason: str) -> dict:
    return {
        "id": "chatcmpl-1", "object": "chat.completion", "created": 1764460800, "model": "finto",
        "choices": [{"index": 0, "message": message, "finish_reason": finish_reason}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
    }


def _modello(gestore) -> ModelloLMStudio:
    client = httpx.AsyncClient(transport=httpx.MockTransport(gestore))
    return ModelloLMStudio("http://finto/v1", "finto", 0.2, 5.0, http_client=client)


async def test_conversione_risposta():
    corpi = []

    def gestore(richiesta: httpx.Request) -> httpx.Response:
        corpi.append(json.loads(richiesta.content))
        if len(corpi) == 1:
            msg = {"role": "assistant", "content": None, "tool_calls": [{
                "id": "call_1", "type": "function",
                "function": {"name": "meteo", "arguments": '{"localita":"Udine","data":"domani"}'}}]}
            return httpx.Response(200, json=_risposta_openai(msg, "tool_calls"))
        return httpx.Response(200, json=_risposta_openai({"role": "assistant", "content": "Ciao"}, "stop"))

    modello = _modello(gestore)
    r = await modello.completa([{"role": "user", "content": "x"}], [{"type": "function", "function": {"name": "meteo"}}])
    assert r == RispostaModello(
        testo=None,
        chiamate=[ChiamataRichiesta("call_1", "meteo", '{"localita":"Udine","data":"domani"}')])
    assert "tools" in corpi[0]

    r = await modello.completa([{"role": "user", "content": "x"}], [])
    assert r == RispostaModello(testo="Ciao", chiamate=[])
    assert "tools" not in corpi[1]  # lista vuota: la chiave viene omessa


@pytest.mark.parametrize("errore", [httpx.ConnectError("spento"), httpx.ReadTimeout("lento")])
async def test_modello_spento(errore):
    def gestore(richiesta: httpx.Request) -> httpx.Response:
        raise errore

    with pytest.raises(ModelloNonRaggiungibile):
        await _modello(gestore).completa([{"role": "user", "content": "x"}], [])

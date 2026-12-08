import json

import httpx
import openai
import pytest

from agente_fvg.modello import ChiamataRichiesta, ModelloLento, ModelloLMStudio, ModelloNonRaggiungibile, RispostaModello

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


async def test_modello_spento():
    def gestore(richiesta: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("spento")

    with pytest.raises(ModelloNonRaggiungibile) as e:
        await _modello(gestore).completa([{"role": "user", "content": "x"}], [])
    assert not isinstance(e.value, ModelloLento)  # connessione rifiutata: non è un timeout


async def test_modello_lento():
    def gestore(richiesta: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("lento")

    # ModelloLento è sottoclasse di ModelloNonRaggiungibile: chi non distingue continua a funzionare
    with pytest.raises(ModelloLento):
        await _modello(gestore).completa([{"role": "user", "content": "x"}], [])


def _pezzo(delta: dict | None, finish_reason: str | None = None) -> dict:
    choices = [] if delta is None else [{"index": 0, "delta": delta, "finish_reason": finish_reason}]
    return {"id": "chatcmpl-1", "object": "chat.completion.chunk", "created": 1764460800, "model": "finto",
            "choices": choices}


def _corpo_sse(pezzi: list[dict]) -> bytes:
    righe = [f"data: {json.dumps(p)}\n\n" for p in pezzi] + ["data: [DONE]\n\n"]
    return "".join(righe).encode("utf-8")


PEZZI_STREAM = [
    _pezzo({"role": "assistant", "content": None, "reasoning_content": "Devo chiamare il meteo."}),
    _pezzo({"content": "Controllo "}),
    _pezzo({"content": "il meteo"}),
    _pezzo({"tool_calls": [{"index": 0, "id": "call_1", "type": "function",
                            "function": {"name": "meteo", "arguments": ""}}]}),
    _pezzo({"tool_calls": [{"index": 0, "function": {"arguments": '{"localita":'}}]}),
    _pezzo({"tool_calls": [{"index": 0, "function": {"arguments": '"Udine"}'}}]}),
    _pezzo({}, "tool_calls"),
    _pezzo(None),  # pezzo finale senza `choices` (alcuni server ci mettono `usage`)
]


async def test_modello_lmstudio_stream():
    corpi = []

    def gestore(richiesta: httpx.Request) -> httpx.Response:
        corpi.append(json.loads(richiesta.content))
        return httpx.Response(200, content=_corpo_sse(PEZZI_STREAM),
                              headers={"content-type": "text/event-stream"})

    ricevuti = []

    async def su_testo(pezzo: str) -> None:
        ricevuti.append(pezzo)

    r = await _modello(gestore).completa([{"role": "user", "content": "x"}],
                                         [{"type": "function", "function": {"name": "meteo"}}], su_testo=su_testo)
    assert corpi[0]["stream"] is True and "tools" in corpi[0]
    assert ricevuti == ["Controllo ", "il meteo"]  # il ragionamento non passa
    assert r == RispostaModello(testo="Controllo il meteo",
                                chiamate=[ChiamataRichiesta("call_1", "meteo", '{"localita":"Udine"}')])
    assert json.loads(r.chiamate[0].argomenti_grezzi) == {"localita": "Udine"}


async def test_modello_lmstudio_stream_due_chiamate_e_solo_testo():
    pezzi = [
        _pezzo({"tool_calls": [{"index": 0, "id": "a", "type": "function", "function": {"name": "meteo", "arguments": "{}"}},
                               {"index": 1, "id": "b", "type": "function", "function": {"name": "distanza", "arguments": "{"}}]}),
        _pezzo({"tool_calls": [{"index": 1, "function": {"arguments": "}"}}]}),
    ]

    def gestore(richiesta: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=_corpo_sse(pezzi), headers={"content-type": "text/event-stream"})

    async def su_testo(pezzo: str) -> None:
        raise AssertionError("nessun testo atteso")

    r = await _modello(gestore).completa([{"role": "user", "content": "x"}], [], su_testo=su_testo)
    assert r == RispostaModello(testo=None, chiamate=[ChiamataRichiesta("a", "meteo", "{}"),
                                                      ChiamataRichiesta("b", "distanza", "{}")])


async def test_senza_su_testo_niente_stream():
    corpi = []

    def gestore(richiesta: httpx.Request) -> httpx.Response:
        corpi.append(json.loads(richiesta.content))
        return httpx.Response(200, json=_risposta_openai({"role": "assistant", "content": "Ciao"}, "stop"))

    assert (await _modello(gestore).completa([{"role": "user", "content": "x"}], [])).testo == "Ciao"
    assert "stream" not in corpi[0]


class _StreamInterrotto(httpx.AsyncByteStream):
    """Manda il primo pezzo, poi solleva l'errore indicato (a metà della lettura)."""

    def __init__(self, errore: Exception):
        self._errore = errore

    async def __aiter__(self):
        yield _corpo_sse(PEZZI_STREAM[1:2])[: -len(b"data: [DONE]\n\n")]
        raise self._errore


@pytest.mark.parametrize("errore,attesa", [(httpx.ReadTimeout("lento"), ModelloLento),
                                           (httpx.RemoteProtocolError("chiusa"), ModelloNonRaggiungibile)])
async def test_errore_durante_lo_stream(errore, attesa):
    def gestore(richiesta: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=_StreamInterrotto(errore), headers={"content-type": "text/event-stream"})

    ricevuti = []

    async def su_testo(pezzo: str) -> None:
        ricevuti.append(pezzo)

    with pytest.raises(attesa) as e:
        await _modello(gestore).completa([{"role": "user", "content": "x"}], [], su_testo=su_testo)
    if attesa is ModelloNonRaggiungibile:
        assert not isinstance(e.value, ModelloLento)
    assert ricevuti == ["Controllo "]


@pytest.mark.parametrize("errore,attesa", [(httpx.ReadTimeout("lento"), ModelloLento),
                                           (httpx.ConnectError("spento"), ModelloNonRaggiungibile)])
async def test_errore_all_apertura_dello_stream(errore, attesa):
    def gestore(richiesta: httpx.Request) -> httpx.Response:
        raise errore

    async def su_testo(pezzo: str) -> None:
        pass

    with pytest.raises(attesa):
        await _modello(gestore).completa([{"role": "user", "content": "x"}], [], su_testo=su_testo)

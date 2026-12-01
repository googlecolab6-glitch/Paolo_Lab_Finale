import json

import httpx
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import RichiestaChat

from app_fvg.client_agente import MESSAGGIO_NON_RAGGIUNGIBILE, MESSAGGIO_TIMEOUT, chiedi

URL = "http://agente:8001"


def _richiesta() -> RichiestaChat:
    return RichiestaChat.model_validate(carica_esempio("richiesta"))


def _chiedi(gestore):
    return chiedi(URL, _richiesta(), 5.0, transport=httpx.MockTransport(gestore))


def test_turno_riuscito_restituito_com_e():
    viste = []

    def gestore(request: httpx.Request) -> httpx.Response:
        viste.append(request)
        return httpx.Response(200, json=carica_esempio("risposta_riuscita"))

    risposta = _chiedi(gestore)
    assert risposta.errore is None
    assert viste[0].url.path == "/chat"
    assert json.loads(viste[0].content) == _richiesta().model_dump(mode="json")


def test_url_con_slash_finale_chiama_chat():
    viste = []

    def gestore(request: httpx.Request) -> httpx.Response:
        viste.append(request)
        return httpx.Response(200, json=carica_esempio("risposta_riuscita"))

    chiedi(URL + "/", _richiesta(), 5.0, transport=httpx.MockTransport(gestore))
    assert viste[0].url.path == "/chat"


def test_errore_dell_agente_inoltrato():
    risposta = _chiedi(lambda r: httpx.Response(200, json=carica_esempio("risposta_turno_fallito")))
    assert risposta.errore.codice == "modello_non_raggiungibile"


def test_campo_in_piu_accettato():
    corpo = {**carica_esempio("risposta_riuscita"), "novita": 1}
    assert _chiedi(lambda r: httpx.Response(200, json=corpo)).errore is None


def test_connessione_rifiutata():
    def gestore(request):
        raise httpx.ConnectError("x")

    risposta = _chiedi(gestore)
    assert risposta.errore.codice == "agente_non_raggiungibile"
    assert risposta.errore.messaggio == MESSAGGIO_NON_RAGGIUNGIBILE


def test_timeout():
    def gestore(request):
        raise httpx.ReadTimeout("x")

    risposta = _chiedi(gestore)
    assert risposta.errore.codice == "timeout_agente"
    assert risposta.errore.messaggio == MESSAGGIO_TIMEOUT


def test_stato_500_con_html():
    risposta = _chiedi(lambda r: httpx.Response(500, text="<html>"))
    assert risposta.errore.codice == "agente_non_raggiungibile"


def test_json_non_conforme():
    risposta = _chiedi(lambda r: httpx.Response(200, json={"risposta": "ciao"}))
    assert risposta.errore.codice == "agente_non_raggiungibile"


def test_url_malformato():
    # Un errore di battitura nel .env non deve diventare un errore 500 per il turista
    risposta = chiedi("http://[::1", _richiesta(), 5.0)
    assert risposta.errore.codice == "agente_non_raggiungibile"

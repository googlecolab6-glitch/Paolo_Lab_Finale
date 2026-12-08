"""Test di contratto HTTP sull'agente finto."""
from fastapi.testclient import TestClient

from contratti_fvg.agente_finto import app
from contratti_fvg.modelli import RispostaChat

client = TestClient(app)


def chiedi(messaggio: str):
    corpo = {"id_conversazione": "c1", "messaggio": messaggio, "cronologia": []}
    return client.post("/chat", json=corpo)


def test_health_risponde_ok():
    risposta = client.get("/health")
    assert risposta.status_code == 200
    assert risposta.json() == {"stato": "ok"}


def test_chat_restituisce_turno_riuscito():
    risposta = chiedi("Cosa vedere a Cividale?")
    assert risposta.status_code == 200
    corpo = RispostaChat.model_validate(risposta.json())
    assert corpo.errore is None
    assert corpo.fonti[0].id == "Cividale_del_Friuli#Cosa_vedere#3"


def test_chat_con_meteo_restituisce_errore_di_strumento():
    risposta = chiedi("Che meteo c'è a Trieste?")
    assert risposta.status_code == 200
    corpo = RispostaChat.model_validate(risposta.json())
    assert corpo.strumenti[0].esito == "errore"
    assert corpo.errore is None


def test_chat_con_errore_restituisce_turno_fallito():
    risposta = chiedi("Simula un errore")
    assert risposta.status_code == 200
    corpo = RispostaChat.model_validate(risposta.json())
    assert corpo.errore.codice == "modello_non_raggiungibile"


def test_richiesta_non_valida_riceve_422():
    risposta = chiedi("   ")  # messaggio vuoto dopo il trim
    assert risposta.status_code == 422

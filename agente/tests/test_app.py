from contextlib import asynccontextmanager

from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import RispostaChat
from fastapi.testclient import TestClient

from agente_fvg.app import crea_app
from agente_fvg.config import Config, carica_config
from agente_fvg.modello import RispostaModello
from finti import ModelloFinto, StrumentiFinti

RICHIESTA = {"id_conversazione": "c1", "messaggio": "Ciao", "cronologia": []}


def _config(**extra) -> Config:
    base = dict(lmstudio_url="http://x/v1", modello="m", temperatura=0.2, max_iterazioni=6,
                timeout_modello_s=5.0, mcp_url="http://x/mcp", agente_finto=False,
                controllo_fuori_tema=False)  # il copione dei modelli finti non prevede il controllo
    return Config(**{**base, **extra})


def test_health():
    # Nessuna fabbrica usata: risponde anche con LM Studio e server MCP spenti.
    r = TestClient(crea_app(_config())).get("/health")
    assert r.status_code == 200 and r.json() == {"stato": "ok"}


def test_chat_con_finti():
    @asynccontextmanager
    async def strumenti():
        yield StrumentiFinti({})

    app = crea_app(_config(),
                   fabbrica_modello=lambda: ModelloFinto([RispostaModello(testo="Buongiorno", chiamate=[])]),
                   fabbrica_strumenti=strumenti)
    r = TestClient(app).post("/chat", json=RICHIESTA)
    assert r.status_code == 200
    risposta = RispostaChat.model_validate(r.json())
    assert risposta.errore is None and risposta.risposta == "Buongiorno"


def test_chat_con_controllo_fuori_tema_acceso():
    # Strada (b) del 2026-12-10: con il controllo acceso la prima chiamata al modello e' il filtro; due FUORI = rifiuto fisso.
    from agente_fvg.ciclo import RISPOSTA_FUORI_TEMA

    @asynccontextmanager
    async def strumenti():
        yield StrumentiFinti({})

    app = crea_app(_config(controllo_fuori_tema=True),
                   fabbrica_modello=lambda: ModelloFinto([RispostaModello(testo="FUORI", chiamate=[])] * 2),
                   fabbrica_strumenti=strumenti)
    r = TestClient(app).post("/chat", json={**RICHIESTA, "messaggio": "chi ha scritto la Divina Commedia?"})
    assert RispostaChat.model_validate(r.json()).risposta == RISPOSTA_FUORI_TEMA


def test_agente_finto():
    r = TestClient(crea_app(_config(agente_finto=True))).post("/chat", json=RICHIESTA)
    assert r.status_code == 200
    assert r.json() == carica_esempio("risposta_riuscita")


def test_mcp_giu_all_apertura():
    @asynccontextmanager
    async def strumenti():
        raise OSError("connessione rifiutata")
        yield

    app = crea_app(_config(), fabbrica_modello=lambda: ModelloFinto([]), fabbrica_strumenti=strumenti)
    r = TestClient(app).post("/chat", json=RICHIESTA)
    assert r.status_code == 200
    assert r.json()["errore"]["codice"] == "errore_interno"
    assert r.json()["risposta"] == ""
    assert r.json()["errore"]["messaggio"] == "Il server degli strumenti non è raggiungibile."


def test_errore_in_chiusura_mantiene_il_risultato():
    @asynccontextmanager
    async def strumenti():
        yield StrumentiFinti({})
        raise OSError("chiusura fallita")

    app = crea_app(_config(),
                   fabbrica_modello=lambda: ModelloFinto([RispostaModello(testo="Buongiorno", chiamate=[])]),
                   fabbrica_strumenti=strumenti)
    r = TestClient(app).post("/chat", json=RICHIESTA)
    assert r.status_code == 200 and r.json()["errore"] is None


def test_richiesta_malformata():
    r = TestClient(crea_app(_config())).post("/chat", json={"id_conversazione": "c1"})
    assert r.status_code == 422


def test_messaggio_vuoto_rifiutato():
    corpo = {**RICHIESTA, "messaggio": "   "}
    assert TestClient(crea_app(_config())).post("/chat", json=corpo).status_code == 422


def test_config_predefinita():
    c = carica_config({})
    assert c.max_iterazioni == 6 and c.mcp_url == "http://mcp:8002/mcp"
    assert c.lmstudio_url == "http://host.docker.internal:1234/v1" and c.modello == "qwen/qwen3-8b"
    assert c.temperatura == 0.2 and c.timeout_modello_s == 600 and c.agente_finto is False
    c = carica_config({"MAX_ITERAZIONI": "3", "AGENTE_FINTO": "1"})
    assert c.max_iterazioni == 3 and c.agente_finto is True
    assert carica_config({"AGENTE_FINTO": "Si"}).agente_finto is True
    assert carica_config({"AGENTE_FINTO": "0"}).agente_finto is False

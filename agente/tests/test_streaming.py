"""Streaming del turno (contratto 2, estensione): eventi da `esegui_turno` e da `POST /chat/stream`."""
import asyncio
import json
from contextlib import asynccontextmanager
from datetime import date

import pytest
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import EventoFine, EventoTesto, RichiestaChat, RispostaChat, leggi_evento
from fastapi.testclient import TestClient

from agente_fvg.app import _eventi_del_turno, crea_app
from agente_fvg.ciclo import esegui_turno
from agente_fvg.config import Config
from agente_fvg.modello import ChiamataRichiesta, ModelloNonRaggiungibile, RispostaModello
from finti import ModelloFinto, StrumentiFinti

OGGI = date(2026, 12, 3)
RICHIESTA = {"id_conversazione": "c1", "messaggio": "Cosa vedere a Cividale?", "cronologia": []}


def _config(**extra) -> Config:
    base = dict(lmstudio_url="http://x/v1", modello="m", temperatura=0.2, max_iterazioni=6,
                timeout_modello_s=5.0, mcp_url="http://x/mcp", agente_finto=False,
                controllo_fuori_tema=False)  # il copione dei modelli finti non prevede il controllo
    return Config(**{**base, **extra})


def _copione_tempietto():
    return [
        RispostaModello(None, [ChiamataRichiesta("a", "cerca_luoghi",
                                                 json.dumps({"query": "cosa vedere", "localita": "Cividale del Friuli"}))]),
        RispostaModello("Ecco il Tempietto [F1].", []),
    ]


def _strumenti_tempietto():
    return StrumentiFinti({"cerca_luoghi": [carica_esempio("cerca_luoghi_ok")]})


def _senza_durate(r: RispostaChat) -> dict:
    # Le durate sono misurate davvero (pochi microsecondi con i finti): non fanno parte del confronto.
    dati = r.model_dump()
    for s in dati["strumenti"]:
        s["durata_ms"] = 0
    return dati


def _eventi_sse(corpo: str):
    blocchi = [b for b in corpo.split("\n\n") if b]
    assert all(b.startswith("data: ") for b in blocchi)
    return [leggi_evento(b[len("data: "):]) for b in blocchi]


@pytest.mark.anyio
async def test_eventi_in_ordine():
    eventi = []

    async def raccogli(e):
        eventi.append(e)

    richiesta = RichiestaChat.model_validate(RICHIESTA)
    r = await esegui_turno(richiesta, ModelloFinto(_copione_tempietto()), _strumenti_tempietto(), 6, OGGI,
                           eventi=raccogli)
    tipi = [e.tipo for e in eventi]
    assert tipi[:3] == ["strumento_inizio", "strumento_fine", "testo"]
    assert set(tipi[2:]) == {"testo"}  # `fine` lo manda l'endpoint, non il ciclo
    assert eventi[0].nome == "cerca_luoghi"
    assert eventi[0].argomenti == {"query": "cosa vedere", "localita": "Cividale del Friuli"}
    assert eventi[1].nome == "cerca_luoghi" and eventi[1].esito == "ok" and eventi[1].errore is None
    assert "".join(e.testo for e in eventi if e.tipo == "testo") == "Ecco il Tempietto [F1]."

    senza = await esegui_turno(richiesta, ModelloFinto(_copione_tempietto()), _strumenti_tempietto(), 6, OGGI)
    assert _senza_durate(r) == _senza_durate(senza)
    assert r.risposta == "Ecco il Tempietto [1]."


@pytest.mark.anyio
async def test_testo_prima_di_uno_strumento():
    eventi = []

    async def raccogli(e):
        eventi.append(e)

    copione = [
        RispostaModello("Controllo il meteo", [ChiamataRichiesta("a", "meteo", '{"localita": "Udine"}')]),
        RispostaModello("Sereno.", []),
    ]
    r = await esegui_turno(RichiestaChat.model_validate(RICHIESTA | {"messaggio": "Che tempo fa a Udine?"}), ModelloFinto(copione),
                           StrumentiFinti({"meteo": [{"localita": "Udine", "previsione": "sereno"}]}), 6, OGGI,
                           eventi=raccogli)
    tipi = [e.tipo for e in eventi]
    assert "testo" in tipi[:tipi.index("strumento_inizio")]
    assert "Controllo il meteo" not in r.risposta and r.risposta == "Sereno."


@pytest.mark.anyio
async def test_argomenti_non_json_nell_evento():
    eventi = []

    async def raccogli(e):
        eventi.append(e)

    copione = [RispostaModello(None, [ChiamataRichiesta("a", "meteo", "{rotto")]), RispostaModello("Scusa.", [])]
    await esegui_turno(RichiestaChat.model_validate(RICHIESTA), ModelloFinto(copione), StrumentiFinti({}), 6, OGGI,
                       eventi=raccogli)
    assert eventi[0].tipo == "strumento_inizio" and eventi[0].argomenti == {"grezzi": "{rotto"}
    assert eventi[1].tipo == "strumento_fine" and eventi[1].esito == "errore"
    assert eventi[1].errore.errore == "parametri_non_validi"


def _app(copione, strumenti_fabbrica=None, **config):
    @asynccontextmanager
    async def strumenti():
        yield _strumenti_tempietto()

    return crea_app(_config(**config), fabbrica_modello=lambda: ModelloFinto(copione()),
                    fabbrica_strumenti=strumenti_fabbrica or strumenti)


def test_stream_fine_uguale_a_chat():
    client = TestClient(_app(_copione_tempietto))
    normale = RispostaChat.model_validate(client.post("/chat", json=RICHIESTA).json())
    r = client.post("/chat/stream", json=RICHIESTA)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    eventi = _eventi_sse(r.text)
    assert [e.tipo for e in eventi][:2] == ["strumento_inizio", "strumento_fine"]
    assert isinstance(eventi[-1], EventoFine) and [e.tipo for e in eventi].count("fine") == 1
    assert _senza_durate(eventi[-1].risposta) == _senza_durate(normale)


def test_stream_modello_spento():
    app = _app(lambda: [ModelloNonRaggiungibile()])
    eventi = _eventi_sse(TestClient(app).post("/chat/stream", json=RICHIESTA).text)
    assert len(eventi) == 1 and eventi[0].tipo == "fine"
    assert eventi[0].risposta.errore.codice == "modello_non_raggiungibile"


def test_stream_agente_finto():
    app = crea_app(_config(agente_finto=True))
    eventi = _eventi_sse(TestClient(app).post("/chat/stream", json=RICHIESTA).text)
    assert len(eventi) == 1
    assert eventi[0].risposta.model_dump() == carica_esempio("risposta_riuscita")


def test_stream_mcp_giu():
    @asynccontextmanager
    async def strumenti():
        raise OSError("connessione rifiutata")
        yield

    app = _app(lambda: [], strumenti_fabbrica=strumenti)
    eventi = _eventi_sse(TestClient(app).post("/chat/stream", json=RICHIESTA).text)
    assert len(eventi) == 1 and eventi[0].risposta.errore.codice == "errore_interno"


def test_stream_richiesta_malformata():
    assert TestClient(crea_app(_config())).post("/chat/stream", json={"id_conversazione": "c1"}).status_code == 422


def test_stream_registra_una_riga(caplog):
    with caplog.at_level("INFO", logger="agente_fvg"):
        TestClient(_app(_copione_tempietto)).post("/chat/stream", json=RICHIESTA)
    righe = [r for r in caplog.records if r.getMessage().startswith("chat conversazione=")]
    assert len(righe) == 1 and "esito=risposta" in righe[0].getMessage()


@pytest.mark.anyio
async def test_client_disconnesso_cancella_il_turno():
    cancellato = asyncio.Event()

    async def rispondi(richiesta, eventi):
        await eventi(EventoTesto(testo="Ciao "))
        try:
            await asyncio.sleep(60)  # un modello lento
        except asyncio.CancelledError:
            cancellato.set()
            raise

    generatore = _eventi_del_turno(RichiestaChat.model_validate(RICHIESTA), rispondi)
    primo = await generatore.__anext__()
    assert leggi_evento(primo[6:-2]) == EventoTesto(testo="Ciao ")
    await generatore.aclose()  # quello che fa il server quando il client chiude la connessione
    await asyncio.wait_for(cancellato.wait(), 1)


@pytest.mark.anyio
async def test_argomenti_vuoti_restano_vuoti():
    eventi = []

    async def raccogli(e):
        eventi.append(e)

    copione = [RispostaModello(None, [ChiamataRichiesta("a", "meteo", "{}")]), RispostaModello("Ok.", [])]
    r = await esegui_turno(RichiestaChat.model_validate(RICHIESTA), ModelloFinto(copione),
                           StrumentiFinti({"meteo": [{"localita": "Udine"}]}), 6, OGGI, eventi=raccogli)
    assert eventi[0].argomenti == {} == r.strumenti[0].argomenti

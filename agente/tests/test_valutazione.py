"""Test di valuta_caso: nessuna rete, nessun modello."""
import json
from pathlib import Path

import httpx
from contratti import RichiestaChat

from valutazione.valuta import chiedi_all_agente, valuta_caso

CASO_3 = {"id": "t3", "tipologia": 3, "messaggio": "...",
          "strumenti_attesi": ["meteo", "cerca_luoghi", "distanza"],
          "fonti_attese": True, "nessuno_strumento": False}
FONTE = {"id": "F1", "localita": "Udine", "sezione": "Cosa vedere", "url": "https://x"}


def risposta(strumenti, fonti=(FONTE,), ok=True):
    return {"ok": ok, "risposta": "testo", "fonti": list(fonti),
            "strumenti": [{"nome": n} for n in strumenti], "arresto": "risposta_finale", "errore": None}


def test_caso_superato():
    r = valuta_caso(CASO_3, risposta(["meteo", "cerca_luoghi", "distanza"]))
    assert r["controlli_superati"] is True
    assert r["dettagli"] == []
    assert r["da_valutare_a_mano"] is False


def test_strumento_mancante():
    r = valuta_caso(CASO_3, risposta(["meteo", "cerca_luoghi"]))
    assert r["controlli_superati"] is False
    assert any("distanza" in d for d in r["dettagli"])


def test_fonti_mancanti():
    r = valuta_caso(CASO_3, risposta(["meteo", "cerca_luoghi", "distanza"], fonti=[]))
    assert r["controlli_superati"] is False


def test_nessuno_strumento_violato():
    caso = {"id": "t7", "tipologia": 7, "messaggio": "...", "strumenti_attesi": [],
            "fonti_attese": False, "nessuno_strumento": True}
    r = valuta_caso(caso, risposta(["meteo"], fonti=[]))
    assert r["controlli_superati"] is False
    assert r["da_valutare_a_mano"] is True


def test_risposta_errore():
    r = valuta_caso(CASO_3, risposta(["meteo", "cerca_luoghi", "distanza"], ok=False))
    assert r["controlli_superati"] is False


def test_casi_file_valido():
    casi = json.loads((Path(__file__).parent.parent / "valutazione" / "casi.json").read_text(encoding="utf-8"))
    assert {c["tipologia"] for c in casi} == {1, 2, 3, 4, 5, 6, 7}


def test_richiesta_valida_per_il_contratto():
    visti = []

    def gestore(req):
        visti.append(json.loads(req.content))
        return httpx.Response(200, json=risposta([]))

    with httpx.Client(transport=httpx.MockTransport(gestore)) as c:
        chiedi_all_agente(c, "http://agente", CASO_3)
    corpo = visti[0]
    assert {"conversazione_id", "messaggio", "cronologia"} <= corpo.keys()
    RichiestaChat.model_validate(corpo)


def test_agente_che_risponde_422_o_non_raggiungibile():
    def da_422(req):
        return httpx.Response(422, json={"detail": "x"})

    def giu(req):
        raise httpx.ConnectError("rifiutata")

    for gestore in (da_422, giu, lambda req: httpx.Response(200, json=[1])):
        with httpx.Client(transport=httpx.MockTransport(gestore)) as c:
            r = chiedi_all_agente(c, "http://agente", CASO_3)
        assert r["ok"] is False and r["errore"]["codice"] == "RICHIESTA_FALLITA"


def test_tipologia_5_da_valutare_a_mano():
    caso = {**CASO_3, "tipologia": 5}
    assert valuta_caso(caso, risposta(["meteo", "cerca_luoghi", "distanza"]))["da_valutare_a_mano"] is True

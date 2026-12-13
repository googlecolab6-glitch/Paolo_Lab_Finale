"""Test di valuta_caso: nessuna rete, nessun modello."""
import json
from pathlib import Path

import httpx
from contratti_fvg.modelli import RichiestaChat

from valutazione.valuta import chiedi_all_agente, valuta_caso

CASO_3 = {"id": "t3", "tipologia": 3, "messaggio": "...",
          "strumenti_attesi": ["meteo", "cerca_luoghi", "distanza"],
          "fonti_attese": True, "nessuno_strumento": False}
FONTE = {"numero": 1, "id": "Udine#Cosa_vedere#4", "documento": "Udine", "sezione": "Cosa vedere",
         "url": "https://x"}
ERRORE_TURNO = {"codice": "modello_non_raggiungibile", "messaggio": "m"}


def risposta(strumenti, fonti=(FONTE,), errore=None):
    return {"risposta": "testo", "fonti": list(fonti), "strumenti": [{"nome": n} for n in strumenti],
            "citazioni_scartate": [], "errore": errore}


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
    r = valuta_caso(CASO_3, risposta(["meteo", "cerca_luoghi", "distanza"], errore=ERRORE_TURNO))
    assert r["controlli_superati"] is False
    assert any("modello_non_raggiungibile" in d for d in r["dettagli"])


def test_limite_iterazioni_fa_fallire_il_caso():
    # Il contratto 2 non ha `arresto`: la risposta al limite si riconosce dal testo fisso.
    from agente_fvg.ciclo import RISPOSTA_LIMITE

    r = risposta(["meteo", "cerca_luoghi", "distanza"])
    r["risposta"] = RISPOSTA_LIMITE
    v = valuta_caso(CASO_3, r)
    assert v["controlli_superati"] is False
    assert any("limite" in d for d in v["dettagli"])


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
    assert {"id_conversazione", "messaggio", "cronologia"} <= corpo.keys()
    RichiestaChat.model_validate(corpo)


def test_agente_che_risponde_422_o_non_raggiungibile():
    def da_422(req):
        return httpx.Response(422, json={"detail": "x"})

    def giu(req):
        raise httpx.ConnectError("rifiutata")

    for gestore in (da_422, giu, lambda req: httpx.Response(200, json=[1])):
        with httpx.Client(transport=httpx.MockTransport(gestore)) as c:
            r = chiedi_all_agente(c, "http://agente", CASO_3)
        assert r["risposta"] == "" and r["errore"]["codice"] == "richiesta_fallita"


def test_tipologia_5_da_valutare_a_mano():
    caso = {**CASO_3, "tipologia": 5}
    assert valuta_caso(caso, risposta(["meteo", "cerca_luoghi", "distanza"]))["da_valutare_a_mano"] is True


def _timeout_usato_da_main(monkeypatch, tmp_path, ambiente):
    """Esegue main() con httpx.Client finto e restituisce i timeout con cui è stato creato."""
    import valutazione.valuta as valuta

    timeout_visti = []

    class ClientFinto:
        def __init__(self, timeout):
            timeout_visti.append(timeout)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.delenv("TIMEOUT_VALUTAZIONE_S", raising=False)
    for k, v in ambiente.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(valuta.httpx, "Client", ClientFinto)
    monkeypatch.setattr(valuta, "chiedi_all_agente", lambda c, u, caso: risposta([], errore=ERRORE_TURNO))
    monkeypatch.setattr(valuta, "CARTELLA", tmp_path)
    (tmp_path / "casi.json").write_text(
        (Path(__file__).parent.parent / "valutazione" / "casi.json").read_text(encoding="utf-8"), encoding="utf-8")
    valuta.main()
    return set(timeout_visti)


def test_timeout_valutazione_predefinito(monkeypatch, tmp_path):
    assert _timeout_usato_da_main(monkeypatch, tmp_path, {}) == {3600}


def test_timeout_valutazione_da_variabile(monkeypatch, tmp_path):
    assert _timeout_usato_da_main(monkeypatch, tmp_path, {"TIMEOUT_VALUTAZIONE_S": "900"}) == {900}


def _esegui_main(monkeypatch, tmp_path, argv):
    """Esegue main(argv) con un agente finto; restituisce (chiamate fatte, righe salvate, uscita)."""
    import valutazione.valuta as valuta

    chiamate = []

    def agente_finto(client, url, caso):
        chiamate.append(caso["id"])
        # Il caso T3 riesce solo alla seconda chiamata: serve a provare il conteggio dei successi.
        if caso["tipologia"] == 3 and chiamate.count(caso["id"]) != 2:
            return risposta(["meteo"])
        return risposta(caso["strumenti_attesi"], fonti=[FONTE] if caso["fonti_attese"] else [])

    monkeypatch.setattr(valuta, "chiedi_all_agente", agente_finto)
    monkeypatch.setattr(valuta, "CARTELLA", tmp_path)
    (tmp_path / "casi.json").write_text(
        (Path(__file__).parent.parent / "valutazione" / "casi.json").read_text(encoding="utf-8"), encoding="utf-8")
    uscita = valuta.main(argv)
    salvati = list((tmp_path / "risultati").glob("*.json"))
    return chiamate, json.loads(salvati[0].read_text(encoding="utf-8")), uscita


def test_una_ripetizione_predefinita(monkeypatch, tmp_path):
    chiamate, righe, uscita = _esegui_main(monkeypatch, tmp_path, [])
    assert uscita == 0
    assert len(chiamate) == 7
    assert {r["ripetizione"] for r in righe} == {1}


def test_ripetizioni_multiple(monkeypatch, tmp_path):
    chiamate, righe, _ = _esegui_main(monkeypatch, tmp_path, ["--ripetizioni", "3"])
    assert len(chiamate) == 21
    assert len(righe) == 21
    t3 = [r for r in righe if r["caso"]["tipologia"] == 3]
    assert [r["ripetizione"] for r in t3] == [1, 2, 3]


def test_riepilogo_conta_i_successi():
    from valutazione.valuta import riepilogo

    righe = [
        {"caso": {"id": "a"}, "valutazione": {"controlli_superati": True}},
        {"caso": {"id": "a"}, "valutazione": {"controlli_superati": False}},
        {"caso": {"id": "b"}, "valutazione": {"controlli_superati": True}},
    ]
    assert riepilogo(righe) == {"a": (1, 2), "b": (1, 1)}


def test_ripetizioni_non_valide(monkeypatch, tmp_path):
    import pytest

    with pytest.raises(SystemExit):
        _esegui_main(monkeypatch, tmp_path, ["--ripetizioni", "0"])


def test_distanza_inventata_fa_fallire_il_caso():
    # Quinta valutazione, T5: km inventati senza `distanza`, ma i controlli risultavano superati.
    from agente_fvg.distanze import NOTA_DISTANZA_RIMOSSA

    caso = {"id": "t5", "tipologia": 5, "messaggio": "...", "strumenti_attesi": ["cerca_luoghi"],
            "fonti_attese": False, "nessuno_strumento": False}
    r = risposta(["cerca_luoghi"])
    r["risposta"] = "Cividale (a [distanza non verificata])\n\n" + NOTA_DISTANZA_RIMOSSA
    v = valuta_caso(caso, r)
    assert v["controlli_superati"] is False
    assert any("distanza" in d.lower() for d in v["dettagli"])


def test_distanza_senza_dicitura_linea_daria_fa_fallire_il_caso():
    # Un tester ha scambiato i km in linea d'aria per km su strada: la risposta deve dirlo.
    r = risposta(["meteo", "cerca_luoghi", "distanza"])
    r["strumenti"] = [{"nome": "distanza", "esito": "ok"}]
    r["risposta"] = "Udine dista 14,9 km da Cividale [1]."
    v = valuta_caso(CASO_3 | {"strumenti_attesi": ["distanza"]}, r)
    assert v["controlli_superati"] is False
    assert any("linea d'aria" in d for d in v["dettagli"])


def test_distanza_con_dicitura_linea_daria_supera_il_controllo():
    r = risposta(["distanza"])
    r["strumenti"] = [{"nome": "distanza", "esito": "ok"}]
    for testo in ("14,9 km in linea d'aria [1].", "14,9 km in linea d’aria [1].", "In linea d'aria 14,9 km."):
        r["risposta"] = testo
        assert valuta_caso(CASO_3 | {"strumenti_attesi": ["distanza"]}, r)["controlli_superati"] is True


def test_distanza_in_errore_non_richiede_la_dicitura():
    r = risposta(["distanza"])
    r["strumenti"] = [{"nome": "distanza", "esito": "errore"}]
    r["risposta"] = "Non riesco a calcolare la distanza ora."
    assert valuta_caso(CASO_3 | {"strumenti_attesi": ["distanza"]}, r)["controlli_superati"] is True

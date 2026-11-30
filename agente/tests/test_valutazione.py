"""Test di valuta_caso: nessuna rete, nessun modello."""
import json
from pathlib import Path

from valutazione.valuta import valuta_caso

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

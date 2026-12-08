"""Test dello strumento meteo: geocoding e previsioni finti con MockTransport, nessuna rete."""
from datetime import date

import httpx
import pytest

from contratti_fvg.modelli import ErroreStrumento
from contratti_fvg.strumenti import e_errore
from strumenti_fvg.meteo import DESCRIZIONI_METEO, descrizione_meteo, meteo

OGGI = date(2026, 12, 3)  # giovedì
PREVISIONI = {"daily": {
    "time": ["2026-12-05"], "temperature_2m_min": [2.1], "temperature_2m_max": [8.4],
    "precipitation_probability_max": [80], "weather_code": [63],
}}


class Servizio:
    """Gestore finto: serve geocoding e previsioni e ricorda le richieste di previsione."""

    def __init__(self, previsioni=None, geocoding_vuoto=False):
        self.previsioni = previsioni if previsioni is not None else httpx.Response(200, json=PREVISIONI)
        self.geocoding_vuoto = geocoding_vuoto
        self.richieste: list[httpx.Request] = []

    def __call__(self, richiesta: httpx.Request) -> httpx.Response:
        self.richieste.append(richiesta)
        if "geocoding" in richiesta.url.host:
            if self.geocoding_vuoto:
                return httpx.Response(200, json={})
            return httpx.Response(200, json={"results": [{
                "name": "Cividale del Friuli", "latitude": 46.09453, "longitude": 13.43145,
                "admin1": "Friuli Venezia Giulia"}]})
        if callable(self.previsioni):
            return self.previsioni(richiesta)
        return self.previsioni

    def client(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self))

    def previsioni_richieste(self) -> list[httpx.Request]:
        return [r for r in self.richieste if "geocoding" not in r.url.host]


def _codice(risultato: dict) -> str:
    return ErroreStrumento.model_validate(risultato).errore


def test_meteo_sabato():
    servizio = Servizio()
    assert meteo("Cividale del Friuli", "sabato", servizio.client(), OGGI) == {
        "localita": "Cividale del Friuli", "data": "2026-12-05", "giorno": "sabato",
        "temperatura_min": 2.1, "temperatura_max": 8.4, "probabilita_precipitazione": 80,
        "descrizione": "pioggia moderata", "fonte": "Open-Meteo",
    }
    (richiesta,) = servizio.previsioni_richieste()
    parametri = richiesta.url.params
    assert parametri["start_date"] == parametri["end_date"] == "2026-12-05"
    assert parametri["timezone"] == "Europe/Rome"
    assert parametri["daily"] == (
        "temperature_2m_min,temperature_2m_max,precipitation_probability_max,weather_code")


def test_data_passata():
    servizio = Servizio()
    risultato = meteo("Cividale del Friuli", "2026-12-02", servizio.client(), OGGI)
    errore = ErroreStrumento.model_validate(risultato)
    assert errore.errore == "data_non_valida"
    assert "2026-12-02" in errore.messaggio and "2026-12-03" in errore.messaggio
    assert "passat" in errore.messaggio
    assert servizio.richieste == []


def test_oltre_orizzonte():
    servizio = Servizio()
    assert not e_errore(meteo("Cividale del Friuli", "2026-12-18", servizio.client(), OGGI))
    risultato = meteo("Cividale del Friuli", "2026-12-19", servizio.client(), OGGI)
    assert _codice(risultato) == "data_non_valida"
    assert "16" in ErroreStrumento.model_validate(risultato).messaggio


def test_formato_data_sbagliato():
    servizio = Servizio()
    risultato = meteo("Cividale del Friuli", "5/12", servizio.client(), OGGI)
    errore = ErroreStrumento.model_validate(risultato)
    assert errore.errore == "parametri_non_validi"
    assert "AAAA-MM-GG" in errore.messaggio and "dopodomani" in errore.messaggio
    assert servizio.richieste == []


def test_localita_non_trovata():
    servizio = Servizio(geocoding_vuoto=True)
    risultato = meteo("Atlantide", "domani", servizio.client(), OGGI)
    errore = ErroreStrumento.model_validate(risultato)
    assert errore.errore == "localita_non_trovata"
    assert "Atlantide" in errore.messaggio


def test_timeout_previsioni():
    def scade(richiesta):
        raise httpx.ReadTimeout("timeout", request=richiesta)

    assert _codice(meteo("Cividale del Friuli", "sabato", Servizio(scade).client(), OGGI)) \
        == "servizio_non_disponibile"


def test_errore_http_previsioni():
    servizio = Servizio(httpx.Response(500))
    assert _codice(meteo("Cividale del Friuli", "sabato", servizio.client(), OGGI)) \
        == "servizio_non_disponibile"


@pytest.mark.parametrize("risposta", [
    httpx.Response(200, json={}),
    httpx.Response(200, json={"daily": {}}),
    httpx.Response(200, json={"daily": {"time": [], "temperature_2m_min": [],
                                        "temperature_2m_max": [],
                                        "precipitation_probability_max": [], "weather_code": []}}),
    httpx.Response(200, content=b"non e' json"),
    httpx.Response(200, json=[1, 2]),
])
def test_risposta_previsioni_malformata(risposta):
    assert _codice(meteo("Cividale del Friuli", "sabato", Servizio(risposta).client(), OGGI)) \
        == "servizio_non_disponibile"


def test_valori_null_passano_come_null():
    previsioni = {"daily": {
        "time": ["2026-12-05"], "temperature_2m_min": [2.1], "temperature_2m_max": [8.4],
        "precipitation_probability_max": [None], "weather_code": [None]}}
    risultato = meteo("Cividale del Friuli", "sabato",
                      Servizio(httpx.Response(200, json=previsioni)).client(), OGGI)
    assert not e_errore(risultato)
    assert risultato["probabilita_precipitazione"] is None
    assert risultato["descrizione"] == "condizioni non disponibili"


def test_descrizioni():
    assert descrizione_meteo(0) == "sereno"
    assert descrizione_meteo(63) == "pioggia moderata"
    assert descrizione_meteo(42) == "condizioni non disponibili"
    assert descrizione_meteo(None) == "condizioni non disponibili"
    assert set(DESCRIZIONI_METEO) == {0, 1, 2, 3, 45, 48, 51, 53, 55, 56, 57, 61, 63, 65, 66, 67,
                                      71, 73, 75, 77, 80, 81, 82, 85, 86, 95, 96, 99}

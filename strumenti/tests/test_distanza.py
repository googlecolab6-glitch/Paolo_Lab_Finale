"""Test dello strumento distanza: geocoding finto con MockTransport, nessuna rete."""
import httpx
import pytest

from contratti import RispostaErrore
from strumenti_fvg.distanza import distanza, emisenoverso_km

COORDINATE = {
    "Trieste": (45.64953, 13.77678),
    "Udine": (46.06093, 13.24124),
    "Cividale del Friuli": (46.09453, 13.43145),
}


def _gestore(richiesta: httpx.Request) -> httpx.Response:
    nome = richiesta.url.params["name"]
    if nome not in COORDINATE:
        return httpx.Response(200, json={})
    lat, lon = COORDINATE[nome]
    return httpx.Response(200, json={"results": [
        {"name": nome, "latitude": lat, "longitude": lon, "admin1": "Friuli Venezia Giulia"}
    ]})


@pytest.fixture
def client() -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(_gestore))


def test_emisenoverso_trieste_udine():
    assert emisenoverso_km(45.64953, 13.77678, 46.06093, 13.24124) == pytest.approx(61.7, abs=0.5)


def test_distanza_riuscita(client):
    assert distanza("Cividale del Friuli", "Udine", client) == {
        "ok": True, "da": "Cividale del Friuli", "a": "Udine",
        "km": 15.1, "tipo": "in linea d'aria",
    }


def test_stessa_localita(client):
    assert distanza("Udine", "Udine", client)["km"] == 0.0


def test_localita_sconosciuta(client):
    risultato = distanza("Udine", "Atlantide", client)
    errore = RispostaErrore.model_validate(risultato).errore
    assert errore.codice == "LOCALITA_NON_TROVATA"
    assert errore.dettagli == {"localita": "Atlantide"}


def test_servizio_non_disponibile():
    def scade(richiesta):
        raise httpx.ConnectTimeout("timeout", request=richiesta)

    client = httpx.Client(transport=httpx.MockTransport(scade))
    errore = RispostaErrore.model_validate(distanza("Udine", "Trieste", client)).errore
    assert errore.codice == "SERVIZIO_NON_DISPONIBILE"

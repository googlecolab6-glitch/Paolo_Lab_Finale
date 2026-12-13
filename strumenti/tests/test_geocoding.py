"""Test del geocoding Open-Meteo: nessuna rete, si usa httpx.MockTransport."""
import httpx
import pytest

from strumenti_fvg.geocoding import (
    LocalitaNonTrovata,
    Luogo,
    ServizioNonDisponibile,
    crea_client,
    trova_luogo,
)

RISPOSTA_UDINE = {
    "results": [
        {"name": "Udine", "latitude": 45.0, "longitude": 12.0, "admin1": "Veneto"},
        {"name": "Udine", "latitude": 46.06093, "longitude": 13.24124,
         "admin1": "Friuli Venezia Giulia"},
    ]
}


def _client(gestore) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(gestore))


def test_sceglie_risultato_in_fvg():
    client = _client(lambda richiesta: httpx.Response(200, json=RISPOSTA_UDINE))
    assert trova_luogo("Udine", client) == Luogo("Udine", 46.06093, 13.24124)


def test_parametri_della_richiesta():
    viste = []

    def gestore(richiesta):
        viste.append(richiesta)
        return httpx.Response(200, json=RISPOSTA_UDINE)

    trova_luogo("  Cividale del Friuli ", _client(gestore))
    parametri = viste[0].url.params
    assert parametri["name"] == "Cividale del Friuli"
    assert parametri["countryCode"] == "IT"
    assert parametri["language"] == "it"
    assert parametri["count"] == "10"
    assert parametri["format"] == "json"


def test_nessun_risultato_in_fvg():
    solo_veneto = {"results": [{"name": "Padova", "latitude": 45.4, "longitude": 11.9,
                                "admin1": "Veneto"}]}
    with pytest.raises(LocalitaNonTrovata):
        trova_luogo("Padova", _client(lambda r: httpx.Response(200, json=solo_veneto)))
    with pytest.raises(LocalitaNonTrovata):
        trova_luogo("Xyz", _client(lambda r: httpx.Response(200, json={})))


def test_localita_non_trovata_porta_il_nome_ripulito():
    with pytest.raises(LocalitaNonTrovata) as errore:
        trova_luogo("  Xyz ", _client(lambda r: httpx.Response(200, json={})))
    assert errore.value.args[0] == "Xyz"


def test_timeout():
    def gestore(richiesta):
        raise httpx.ConnectTimeout("lento", request=richiesta)

    with pytest.raises(ServizioNonDisponibile):
        trova_luogo("Udine", _client(gestore))


def test_errore_http():
    with pytest.raises(ServizioNonDisponibile):
        trova_luogo("Udine", _client(lambda r: httpx.Response(500)))


def test_corpo_non_json():
    with pytest.raises(ServizioNonDisponibile):
        trova_luogo("Udine", _client(lambda r: httpx.Response(200, text="<html>")))


def test_crea_client_ha_timeout_esplicito():
    with crea_client(3.0) as client:
        assert client.timeout == httpx.Timeout(3.0)


def test_trattino_basso_come_spazio():
    # Settima valutazione, T3: il modello ha passato «Cividale_del_Friuli», copiato dall'id del passaggio
    # (Cividale_del_Friuli#Cosa_vedere#3), e il geocoding non lo trovava.
    viste = []

    def gestore(richiesta):
        viste.append(richiesta)
        return httpx.Response(200, json=RISPOSTA_UDINE)

    trova_luogo("Cividale_del_Friuli", _client(gestore))
    assert viste[0].url.params["name"] == "Cividale del Friuli"


def test_localita_non_trovata_riporta_il_nome_ripulito():
    client = _client(lambda richiesta: httpx.Response(200, json={}))
    with pytest.raises(LocalitaNonTrovata) as errore:
        trova_luogo(" Borgo_Inesistente ", client)
    assert errore.value.args[0] == "Borgo Inesistente"

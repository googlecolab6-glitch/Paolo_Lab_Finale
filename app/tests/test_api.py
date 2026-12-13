import json

import httpx
import pytest
from contratti_fvg.esempi import carica_esempio
from fastapi.testclient import TestClient

from app_fvg.config import Impostazioni
from app_fvg.principale import crea_app


def _client(tmp_path, gestore=None):
    """Restituisce (client, corpi): `corpi` raccoglie le richieste ricevute dall'agente finto."""
    corpi = []

    def gestore_predefinito(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=carica_esempio("risposta_riuscita"))

    def registra(request: httpx.Request) -> httpx.Response:
        corpi.append(json.loads(request.content))
        return (gestore or gestore_predefinito)(request)

    impostazioni = Impostazioni(agente_url="http://agente", agente_timeout_s=5,
                                cronologia_max_messaggi=20, db_percorso=tmp_path / "c.db")
    app = crea_app(impostazioni, transport=httpx.MockTransport(registra))
    return TestClient(app), corpi


def _nuova(client) -> str:
    return client.post("/api/conversazioni").json()["id"]


def _scrivi(client, id_conv, testo):
    return client.post(f"/api/conversazioni/{id_conv}/messaggi", json={"messaggio": testo})


def test_health(tmp_path):
    client, _ = _client(tmp_path)
    assert client.get("/health").json() == {"stato": "ok"}


def test_crea_e_elenca_conversazioni(tmp_path):
    client, _ = _client(tmp_path)
    risposta = client.post("/api/conversazioni")
    assert risposta.status_code == 201
    assert risposta.json()["titolo"] == "Nuova conversazione"
    assert len(client.get("/api/conversazioni").json()) == 1


def test_turno_riuscito_salvato(tmp_path):
    client, _ = _client(tmp_path)
    id_conv = _nuova(client)
    risposta = _scrivi(client, id_conv, "Cosa vedere a Cividale?")
    assert risposta.status_code == 200
    assert risposta.json() == carica_esempio("risposta_riuscita")
    conv = client.get(f"/api/conversazioni/{id_conv}").json()
    assert [m["tipo"] for m in conv["messaggi"]] == ["utente", "assistente"]
    assert conv["messaggi"][1]["fonti"][0]["numero"] == 1
    assert conv["titolo"] == "Cosa vedere a Cividale?"


def test_cronologia_inviata_solo_della_conversazione(tmp_path):
    client, corpi = _client(tmp_path)
    a, b = _nuova(client), _nuova(client)
    _scrivi(client, a, "primo di A")
    _scrivi(client, b, "primo di B")
    _scrivi(client, a, "secondo di A")
    corpo = corpi[-1]
    assert corpo["id_conversazione"] == a
    assert corpo["messaggio"] == "secondo di A"
    assert [m["ruolo"] for m in corpo["cronologia"]] == ["utente", "assistente"]
    assert corpo["cronologia"][0]["testo"] == "primo di A"


def _guasto_connessione(request):
    raise httpx.ConnectError("x")


def _guasto_timeout(request):
    raise httpx.ReadTimeout("x")


def _guasto_html(request):
    return httpx.Response(500, text="<html>errore</html>")


def _guasto_dell_agente(request):
    return httpx.Response(200, json=carica_esempio("risposta_turno_fallito"))


@pytest.mark.parametrize("guasto, codice", [
    (_guasto_connessione, "agente_non_raggiungibile"),
    (_guasto_timeout, "timeout_agente"),
    (_guasto_html, "agente_non_raggiungibile"),
    (_guasto_dell_agente, "modello_non_raggiungibile"),
])
def test_guasto_dell_agente_salva_errore_e_risponde_200(tmp_path, guasto, codice):
    client, _ = _client(tmp_path, guasto)
    id_conv = _nuova(client)
    risposta = _scrivi(client, id_conv, "ciao")
    assert risposta.status_code == 200
    assert risposta.json()["errore"]["codice"] == codice
    conv = client.get(f"/api/conversazioni/{id_conv}").json()
    assert [m["tipo"] for m in conv["messaggi"]] == ["utente", "errore"]


def test_agente_spento_poi_acceso_cronologia_senza_errori(tmp_path):
    stato = {"spento": True}

    def gestore(request):
        if stato["spento"]:
            raise httpx.ConnectError("x")
        return httpx.Response(200, json=carica_esempio("risposta_riuscita"))

    client, corpi = _client(tmp_path, gestore)
    id_conv = _nuova(client)
    _scrivi(client, id_conv, "ciao")
    stato["spento"] = False
    _scrivi(client, id_conv, "riprovo")
    assert [m["testo"] for m in corpi[-1]["cronologia"]] == ["ciao"]


def test_messaggio_di_soli_spazi_422(tmp_path):
    client, corpi = _client(tmp_path)
    id_conv = _nuova(client)
    assert _scrivi(client, id_conv, "   ").status_code == 422
    assert client.get(f"/api/conversazioni/{id_conv}").json()["messaggi"] == []
    assert corpi == []


def test_conversazione_inesistente_404(tmp_path):
    client, corpi = _client(tmp_path)
    lettura = client.get("/api/conversazioni/inesistente")
    assert lettura.status_code == 404
    assert lettura.json()["detail"] == "Conversazione non trovata"
    assert _scrivi(client, "inesistente", "ciao").status_code == 404
    assert corpi == []


def test_pagina_principale(tmp_path):
    client, _ = _client(tmp_path)
    risposta = client.get("/")
    assert risposta.status_code == 200
    assert "text/html" in risposta.headers["content-type"]


def test_pagina_contiene_attribuzione_e_pulsante(tmp_path):
    client, _ = _client(tmp_path)
    pagina = client.get("/").text
    assert "Nuova conversazione" in pagina
    assert "CC BY-SA" in pagina


def test_librerie_servite(tmp_path):
    client, _ = _client(tmp_path)
    for percorso in ["/static/vendor/marked.min.js", "/static/vendor/purify.min.js",
                     "/static/app.js", "/static/stile.css"]:
        assert client.get(percorso).status_code == 200, percorso


# --- Rinomina ed eliminazione ------------------------------------------------------------------------------------

def test_rinomina(tmp_path):
    client, _ = _client(tmp_path)
    id_conv = _nuova(client)
    risposta = client.patch(f"/api/conversazioni/{id_conv}", json={"titolo": "  Gita a Grado  "})
    assert risposta.status_code == 200
    assert risposta.json()["titolo"] == "Gita a Grado"
    assert client.get("/api/conversazioni").json()[0]["titolo"] == "Gita a Grado"


@pytest.mark.parametrize("titolo", ["", "   ", "x" * 101])
def test_rinomina_con_titolo_non_valido_422(tmp_path, titolo):
    client, _ = _client(tmp_path)
    id_conv = _nuova(client)
    assert client.patch(f"/api/conversazioni/{id_conv}", json={"titolo": titolo}).status_code == 422


def test_rinomina_inesistente_404(tmp_path):
    client, _ = _client(tmp_path)
    assert client.patch("/api/conversazioni/inesistente", json={"titolo": "X"}).status_code == 404


def test_elimina(tmp_path):
    client, _ = _client(tmp_path)
    id_conv = _nuova(client)
    _scrivi(client, id_conv, "Cosa vedere a Cividale?")
    assert client.delete(f"/api/conversazioni/{id_conv}").status_code == 204
    assert client.get(f"/api/conversazioni/{id_conv}").status_code == 404
    assert client.get("/api/conversazioni").json() == []


def test_elimina_inesistente_404(tmp_path):
    client, _ = _client(tmp_path)
    assert client.delete("/api/conversazioni/inesistente").status_code == 404


def test_il_browser_ricontrolla_sempre_pagina_e_file(tmp_path):
    """2026-12-13: dopo l'aggiornamento il browser usava app.js e stile.css vecchi dalla sua cache."""
    client, _ = _client(tmp_path)
    for percorso in ["/", "/static/app.js", "/static/stile.css"]:
        assert client.get(percorso).headers["cache-control"] == "no-cache", percorso
    etag = client.get("/static/app.js").headers["etag"]
    assert client.get("/static/app.js", headers={"If-None-Match": etag}).status_code == 304
    assert "/static/app.js?v=" in client.get("/").text and "/static/stile.css?v=" in client.get("/").text


def test_fissa_e_togli(tmp_path):
    client, _ = _client(tmp_path)
    prima, seconda = _nuova(client), _nuova(client)
    risposta = client.patch(f"/api/conversazioni/{prima}", json={"fissata": True})
    assert risposta.status_code == 200 and risposta.json()["titolo"] == "Nuova conversazione"
    assert [(c["id"], c["fissata"]) for c in client.get("/api/conversazioni").json()] == [(prima, True), (seconda, False)]
    client.patch(f"/api/conversazioni/{prima}", json={"titolo": "Gita"})  # la rinomina non toglie la puntina
    assert client.get("/api/conversazioni").json()[0]["fissata"] is True
    client.patch(f"/api/conversazioni/{prima}", json={"fissata": False})
    assert [c["id"] for c in client.get("/api/conversazioni").json()] == [seconda, prima]


def test_fissa_richieste_sbagliate(tmp_path):
    client, _ = _client(tmp_path)
    assert client.patch("/api/conversazioni/non-esiste", json={"fissata": True}).status_code == 404
    assert client.patch(f"/api/conversazioni/{_nuova(client)}", json={}).status_code == 422

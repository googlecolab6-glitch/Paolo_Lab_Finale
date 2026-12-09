"""Geocoding Open-Meteo vincolato al Friuli Venezia Giulia.

Condiviso da `distanza` e `meteo`. Le eccezioni sono due, e gli strumenti le
traducono in codici d'errore del contratto: LocalitaNonTrovata e
ServizioNonDisponibile (quest'ultima per timeout, errori di rete/HTTP, corpo illeggibile).
"""
from dataclasses import dataclass

import httpx

URL_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
REGIONE = "Friuli Venezia Giulia"


@dataclass(frozen=True)
class Luogo:
    nome: str
    latitudine: float
    longitudine: float


class LocalitaNonTrovata(Exception):
    """Nessun risultato in FVG; args[0] è il nome cercato (ripulito)."""


class ServizioNonDisponibile(Exception):
    """Open-Meteo non risponde, risponde con errore o con un corpo non valido."""


def crea_client(timeout_s: float) -> httpx.Client:
    # Timeout esplicito su ogni fase: senza, httpx userebbe il default (5 s) in modo implicito.
    return httpx.Client(timeout=httpx.Timeout(timeout_s))


def trova_luogo(nome: str, client: httpx.Client) -> Luogo:
    # «_» come spazio: il modello a volte copia il nome dall'id di un passaggio (Cividale_del_Friuli#...).
    nome_pulito = nome.replace("_", " ").strip()
    parametri = {
        "name": nome_pulito,
        "count": 10,  # più candidati: il primo può essere un omonimo fuori regione
        "language": "it",
        "countryCode": "IT",
        "format": "json",
    }
    try:
        risposta = client.get(URL_GEOCODING, params=parametri)
        if risposta.status_code >= 400:
            raise ServizioNonDisponibile(f"Geocoding: stato HTTP {risposta.status_code}")
        dati = risposta.json()
    except (httpx.TimeoutException, httpx.TransportError) as errore:
        raise ServizioNonDisponibile(f"Geocoding non raggiungibile: {errore}") from errore
    except ValueError as errore:  # corpo non JSON
        raise ServizioNonDisponibile("Geocoding: risposta non valida") from errore

    risultati = dati.get("results", []) if isinstance(dati, dict) else []
    for risultato in risultati:
        if risultato.get("admin1") == REGIONE:
            return Luogo(risultato["name"], risultato["latitude"], risultato["longitude"])
    raise LocalitaNonTrovata(nome_pulito)

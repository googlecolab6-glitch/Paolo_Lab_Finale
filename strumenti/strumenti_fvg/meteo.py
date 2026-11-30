"""Strumento `meteo`: previsione giornaliera di una località FVG (Open-Meteo, nessuna chiave API).

Ordine delle operazioni: data (nessuna rete) -> geocoding -> previsione. Una data
sbagliata non genera quindi alcuna richiesta HTTP.
"""
from datetime import date, timedelta

import httpx

from contratti import CodiceErrore, errore
from strumenti_fvg.date_relative import GIORNI, DataNonRiconosciuta, risolvi_data
from strumenti_fvg.geocoding import (
    LocalitaNonTrovata,
    ServizioNonDisponibile,
    trova_luogo,
)

URL_PREVISIONI = "https://api.open-meteo.com/v1/forecast"
ORIZZONTE_GIORNI = 16  # Open-Meteo prevede al massimo 16 giorni: oggi + 15 compresi

# Codici WMO usati da Open-Meteo (weather_code).
DESCRIZIONI_METEO: dict[int, str] = {
    0: "sereno",
    1: "prevalentemente sereno",
    2: "parzialmente nuvoloso",
    3: "coperto",
    45: "nebbia",
    48: "nebbia con brina",
    51: "pioviggine leggera",
    53: "pioviggine moderata",
    55: "pioviggine intensa",
    56: "pioviggine gelata leggera",
    57: "pioviggine gelata intensa",
    61: "pioggia debole",
    63: "pioggia moderata",
    65: "pioggia forte",
    66: "pioggia gelata leggera",
    67: "pioggia gelata forte",
    71: "neve debole",
    73: "neve moderata",
    75: "neve forte",
    77: "granelli di neve",
    80: "rovesci deboli",
    81: "rovesci moderati",
    82: "rovesci violenti",
    85: "rovesci di neve deboli",
    86: "rovesci di neve forti",
    95: "temporale",
    96: "temporale con grandine debole",
    99: "temporale con grandine forte",
}
NON_DISPONIBILE = "condizioni non disponibili"

_FORMATI_DATA = ("AAAA-MM-GG, oggi, domani, dopodomani oppure un giorno della settimana "
                 "(lunedì, martedì, mercoledì, giovedì, venerdì, sabato, domenica)")
_CAMPI_GIORNALIERI = ("temperature_2m_min", "temperature_2m_max",
                      "precipitation_probability_max", "weather_code")


def descrizione_meteo(codice: int | None) -> str:
    """Testo italiano per un weather_code; codice sconosciuto o assente -> «condizioni non disponibili»."""
    return DESCRIZIONI_METEO.get(codice, NON_DISPONIBILE)


def _servizio_non_disponibile() -> dict:
    return errore(CodiceErrore.SERVIZIO_NON_DISPONIBILE,
                  "Il servizio meteo non è raggiungibile: non posso dare la previsione ora.")


def _leggi_previsione(corpo) -> dict[str, object] | None:
    """Primo (e unico) giorno di `daily`, o None se la risposta non ha la forma attesa.

    Un valore null dentro gli array è lecito (Open-Meteo lo usa) e passa invariato.
    """
    daily = corpo.get("daily") if isinstance(corpo, dict) else None
    if not isinstance(daily, dict):
        return None
    giorno = {}
    for campo in _CAMPI_GIORNALIERI:
        valori = daily.get(campo)
        if not isinstance(valori, list) or not valori:
            return None
        giorno[campo] = valori[0]
    return giorno


def meteo(localita: str, data: str, client: httpx.Client, oggi: date) -> dict:
    try:
        giorno = risolvi_data(data, oggi)
    except DataNonRiconosciuta:
        return errore(CodiceErrore.ARGOMENTI_NON_VALIDI,
                      f"Data «{data}» non riconosciuta. Formati accettati: {_FORMATI_DATA}.")

    ultimo = oggi + timedelta(days=ORIZZONTE_GIORNI - 1)
    if not oggi <= giorno <= ultimo:
        motivo = ("è nel passato" if giorno < oggi
                  else f"è oltre l'orizzonte di previsione di {ORIZZONTE_GIORNI} giorni")
        return errore(CodiceErrore.DATA_NON_VALIDA,
                      f"La data {giorno.isoformat()} {motivo}: posso dare la previsione "
                      f"da {oggi.isoformat()} a {ultimo.isoformat()}.",
                      data=giorno.isoformat(), oggi=oggi.isoformat())

    try:
        luogo = trova_luogo(localita, client)
    except LocalitaNonTrovata as eccezione:
        nome = eccezione.args[0]
        return errore(CodiceErrore.LOCALITA_NON_TROVATA,
                      f"Non ho trovato «{nome}» tra le località del Friuli Venezia Giulia.",
                      localita=nome)
    except ServizioNonDisponibile:
        return errore(CodiceErrore.SERVIZIO_NON_DISPONIBILE,
                      "Il servizio di geocodifica non è raggiungibile: non posso dare la previsione ora.")

    try:
        risposta = client.get(URL_PREVISIONI, params={
            "latitude": luogo.latitudine,
            "longitude": luogo.longitudine,
            "daily": ",".join(_CAMPI_GIORNALIERI),
            "timezone": "Europe/Rome",
            "start_date": giorno.isoformat(),
            "end_date": giorno.isoformat(),
        })
        risposta.raise_for_status()
        previsione = _leggi_previsione(risposta.json())
    except (httpx.HTTPError, ValueError):  # trasporto, timeout, HTTP >= 400, JSON non valido
        return _servizio_non_disponibile()
    if previsione is None:
        return _servizio_non_disponibile()

    return {
        "ok": True,
        "localita": luogo.nome,
        "data": giorno.isoformat(),
        "giorno": GIORNI[giorno.weekday()],
        "temperatura_min": previsione["temperature_2m_min"],
        "temperatura_max": previsione["temperature_2m_max"],
        "probabilita_precipitazione": previsione["precipitation_probability_max"],
        "descrizione": descrizione_meteo(previsione["weather_code"]),
        "fonte": "Open-Meteo",
    }

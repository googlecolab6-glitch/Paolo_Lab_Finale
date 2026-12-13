"""Strumento `meteo`: previsione giornaliera di una località FVG (Open-Meteo, nessuna chiave API).

Ordine delle operazioni: data (nessuna rete) -> geocoding -> previsione. Una data
sbagliata non genera quindi alcuna richiesta HTTP.

Precisione (2026-12-09): una sola richiesta chiede due modelli insieme
(`models=italia_meteo_arpae_icon_2i,best_match`; Open-Meteo aggiunge il nome del modello come suffisso
a ogni variabile):
- ItaliaMeteo ARPAE ICON 2i, modello italiano con griglia di circa 2 km: più fedele del globale su
  colline, costa e Alpi del FVG, ma prevede solo 3 giorni (oltre restituisce null);
- best_match, la scelta automatica globale di Open-Meteo: copre tutti i 16 giorni.
Temperature e descrizione vengono dal modello italiano se ha sia la minima sia la massima, altrimenti tutte
dal globale (mai minima di uno e massima dell'altro). La probabilità di precipitazione viene sempre dal
globale: il modello italiano non la fornisce (è calcolata da modelli d'insieme). Il campo `modello` dice quale
è stato usato. Per oggi si aggiunge la temperatura attuale (`current`), con l'ora della rilevazione.
"""
from datetime import date, timedelta

import httpx

from contratti_fvg.strumenti import errore_strumento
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
MODELLO_ITALIA = "italia_meteo_arpae_icon_2i"
MODELLO_GLOBALE = "best_match"
NOMI_MODELLI = {MODELLO_ITALIA: "ItaliaMeteo ARPAE ICON 2i (modello italiano ad alta risoluzione)",
                MODELLO_GLOBALE: "globale di Open-Meteo (best match)"}


def descrizione_meteo(codice: int | None) -> str:
    """Testo italiano per un weather_code; codice sconosciuto o assente -> «condizioni non disponibili»."""
    return DESCRIZIONI_METEO.get(codice, NON_DISPONIBILE)


def _servizio_non_disponibile() -> dict:
    return errore_strumento("servizio_non_disponibile",
                            "Il servizio meteo non è raggiungibile: non posso dare la previsione ora.")


def _leggi_previsione(corpo) -> dict[str, dict[str, object]] | None:
    """Primo (e unico) giorno di `daily` per ciascun modello: {modello: {campo: valore}}.

    None se la risposta non ha la forma attesa. Un valore null dentro gli array è lecito
    (Open-Meteo lo usa, per esempio oltre l'orizzonte del modello) e passa invariato.
    """
    daily = corpo.get("daily") if isinstance(corpo, dict) else None
    if not isinstance(daily, dict):
        return None
    per_modello = {}
    for modello in (MODELLO_ITALIA, MODELLO_GLOBALE):
        giorno = {}
        for campo in _CAMPI_GIORNALIERI:
            valori = daily.get(f"{campo}_{modello}")
            if not isinstance(valori, list) or not valori:
                return None
            giorno[campo] = valori[0]
        per_modello[modello] = giorno
    return per_modello


def _scegli_modello(per_modello: dict[str, dict[str, object]]) -> str:
    """Il modello italiano se ha minima e massima, altrimenti il globale."""
    italia = per_modello[MODELLO_ITALIA]
    if italia["temperature_2m_min"] is not None and italia["temperature_2m_max"] is not None:
        return MODELLO_ITALIA
    return MODELLO_GLOBALE


def _leggi_attuale(corpo) -> tuple[float, str] | None:
    """(temperatura, "HH:MM") da `current`, o None se manca: è un di più, non un errore."""
    attuale = corpo.get("current")
    if not isinstance(attuale, dict):
        return None
    temperatura, istante = attuale.get("temperature_2m"), attuale.get("time")
    if not isinstance(temperatura, (int, float)) or not isinstance(istante, str) or "T" not in istante:
        return None
    return temperatura, istante.split("T")[1]


def meteo(localita: str, data: str, client: httpx.Client, oggi: date) -> dict:
    try:
        giorno = risolvi_data(data, oggi)
    except DataNonRiconosciuta:
        return errore_strumento("parametri_non_validi",
                                f"Data «{data}» non riconosciuta. Formati accettati: {_FORMATI_DATA}.")

    ultimo = oggi + timedelta(days=ORIZZONTE_GIORNI - 1)
    if not oggi <= giorno <= ultimo:
        motivo = ("è nel passato" if giorno < oggi
                  else f"è oltre l'orizzonte di previsione di {ORIZZONTE_GIORNI} giorni")
        return errore_strumento("data_non_valida",
                                f"La data {giorno.isoformat()} {motivo}: posso dare la previsione "
                                f"da {oggi.isoformat()} a {ultimo.isoformat()}.")

    try:
        luogo = trova_luogo(localita, client)
    except LocalitaNonTrovata as eccezione:
        nome = eccezione.args[0]
        return errore_strumento("localita_non_trovata",
                                f"Non ho trovato «{nome}» tra le località del Friuli Venezia Giulia.")
    except ServizioNonDisponibile:
        return errore_strumento("servizio_non_disponibile",
                                "Il servizio di geocodifica non è raggiungibile: non posso dare la previsione ora.")

    parametri = {
        "latitude": luogo.latitudine,
        "longitude": luogo.longitudine,
        "daily": ",".join(_CAMPI_GIORNALIERI),
        "models": f"{MODELLO_ITALIA},{MODELLO_GLOBALE}",
        "timezone": "Europe/Rome",
        "start_date": giorno.isoformat(),
        "end_date": giorno.isoformat(),
    }
    if giorno == oggi:
        parametri["current"] = "temperature_2m"
    try:
        risposta = client.get(URL_PREVISIONI, params=parametri)
        risposta.raise_for_status()
        corpo = risposta.json()
        per_modello = _leggi_previsione(corpo)
    except (httpx.HTTPError, ValueError):  # trasporto, timeout, HTTP >= 400, JSON non valido
        return _servizio_non_disponibile()
    if per_modello is None:
        return _servizio_non_disponibile()

    modello = _scegli_modello(per_modello)
    previsione = per_modello[modello]
    risultato = {
        "localita": luogo.nome,
        "data": giorno.isoformat(),
        "giorno": GIORNI[giorno.weekday()],
        "temperatura_min": previsione["temperature_2m_min"],
        "temperatura_max": previsione["temperature_2m_max"],
        "probabilita_precipitazione": per_modello[MODELLO_GLOBALE]["precipitation_probability_max"],
        "descrizione": descrizione_meteo(previsione["weather_code"]),
    }
    attuale = _leggi_attuale(corpo) if giorno == oggi else None
    if attuale is not None:
        risultato["temperatura_attuale"], risultato["ora_rilevazione"] = attuale
    risultato["modello"] = NOMI_MODELLI[modello]
    risultato["fonte"] = "Open-Meteo"
    return risultato

"""Strumento `distanza`: distanza tra due località FVG, in linea d'aria.

Non è la distanza stradale: è la lunghezza dell'arco di cerchio massimo tra le
due coordinate (geocodificate con Open-Meteo), quindi sempre <= del percorso reale.
"""
from math import asin, cos, radians, sin, sqrt

import httpx

from contratti_fvg.strumenti import errore_strumento
from strumenti_fvg.geocoding import (
    LocalitaNonTrovata,
    ServizioNonDisponibile,
    trova_luogo,
)

RAGGIO_TERRA_KM = 6371.0  # raggio medio terrestre


def emisenoverso_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distanza in linea d'aria (cerchio massimo) tra due punti, in km, con la formula dell'emisenoverso (haversine)."""
    d_lat = radians(lat2 - lat1)
    d_lon = radians(lon2 - lon1)
    h = sin(d_lat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lon / 2) ** 2
    return 2 * RAGGIO_TERRA_KM * asin(sqrt(h))


def distanza(da: str, a: str, client: httpx.Client) -> dict:
    try:
        luogo_da = trova_luogo(da, client)
        luogo_a = trova_luogo(a, client)
    except LocalitaNonTrovata as eccezione:
        nome = eccezione.args[0]
        return errore_strumento(
            "localita_non_trovata",
            f"Non ho trovato «{nome}» tra le località del Friuli Venezia Giulia.",
        )
    except ServizioNonDisponibile:
        return errore_strumento(
            "servizio_non_disponibile",
            "Il servizio di geocodifica non è raggiungibile: non posso calcolare la distanza ora.",
        )
    km = emisenoverso_km(luogo_da.latitudine, luogo_da.longitudine,
                         luogo_a.latitudine, luogo_a.longitudine)
    return {"da": luogo_da.nome, "a": luogo_a.nome,
            "km": round(km, 1), "tipo": "in linea d'aria",
            # Detto esplicitamente: un tester aveva confrontato i km con un navigatore (strada).
            "nota": "Distanza in linea d'aria: il percorso su strada è più lungo."}

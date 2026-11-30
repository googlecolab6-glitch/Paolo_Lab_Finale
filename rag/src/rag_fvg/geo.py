"""Geometria: distanza tra punti e appartenenza al poligono del FVG."""
import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from shapely.geometry import Point, shape
from shapely.prepared import prep

CONFINE_FVG = Path(__file__).resolve().parents[2] / "dati" / "fvg_confine.geojson"
COMUNI_FVG = Path(__file__).resolve().parents[2] / "dati" / "comuni_fvg.json"
CAPOLUOGHI = {"UD": "Udine", "PN": "Pordenone", "GO": "Gorizia", "TS": "Trieste"}
RAGGIO_TERRA_KM = 6371.0088


def distanza_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distanza in linea d'aria (haversine) tra due punti (lat, lon) in gradi."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * RAGGIO_TERRA_KM * math.asin(math.sqrt(h))


@lru_cache(maxsize=1)
def _poligono_fvg():
    with open(CONFINE_FVG, encoding="utf-8") as f:
        return prep(shape(json.load(f)["geometry"]))


def dentro_fvg(lat: float, lon: float) -> bool:
    """True se il punto cade dentro il confine amministrativo del Friuli Venezia Giulia."""
    return _poligono_fvg().covers(Point(lon, lat))


@dataclass(frozen=True)
class Comune:
    nome: str
    provincia: str  # sigla: UD, PN, GO, TS
    lat: float
    lon: float


def carica_comuni(percorso: Path = COMUNI_FVG) -> dict[str, Comune]:
    """Comuni del FVG (da OpenStreetMap, ODbL) per nome normalizzato. Il file e' versionato: nessuna rete."""
    from rag_fvg.corpus import normalizza  # import locale: corpus importa questo modulo (ciclo)

    with open(percorso, encoding="utf-8") as f:
        return {normalizza(c["nome"]): Comune(c["nome"], c["provincia"], c["lat"], c["lon"]) for c in json.load(f)}

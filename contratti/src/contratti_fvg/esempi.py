"""Esempi JSON del contratto 2, usati da test, agente finto e applicazione."""
import json
from importlib.resources import files


def carica_esempio(nome: str) -> dict:
    """Legge `esempi/<nome>.json` (dati del pacchetto) e lo restituisce come dizionario."""
    testo = (files("contratti_fvg") / "esempi" / f"{nome}.json").read_text(encoding="utf-8")
    return json.loads(testo)

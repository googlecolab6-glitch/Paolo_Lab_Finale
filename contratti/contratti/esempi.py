"""Accesso agli esempi JSON dei contratti (inclusi come package data)."""
import json
from importlib import resources

from .modelli import CodiceErrore


def carica_esempio(nome: str) -> dict:
    """Legge contratti/esempi/<nome>.json."""
    testo = resources.files("contratti").joinpath("esempi", f"{nome}.json").read_text(encoding="utf-8")
    return json.loads(testo)


def errore(codice: CodiceErrore, messaggio: str, **dettagli) -> dict:
    """Costruisce la risposta di errore unica; la usano tutti gli strumenti."""
    return {"ok": False, "errore": {"codice": codice.value, "messaggio": messaggio, "dettagli": dettagli}}

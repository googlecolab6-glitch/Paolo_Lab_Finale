"""Impostazioni dell'applicazione, lette da variabili d'ambiente con valori di default."""
import os
from dataclasses import dataclass, field
from pathlib import Path


def _env(nome: str, default: str) -> str:
    return os.environ.get(nome, default)


@dataclass(frozen=True)
class Impostazioni:
    agente_url: str = field(default_factory=lambda: _env("AGENTE_URL", "http://agente:8001"))
    # Tempo massimo di attesa dell'agente: per POST /chat l'intero turno, in streaming fra un evento e il successivo.
    # Non più corto di una chiamata lenta del modello (TIMEOUT_MODELLO_S dell'agente, 600 s) più un margine.
    agente_timeout_s: float = field(default_factory=lambda: float(_env("AGENTE_TIMEOUT_S", "660")))
    cronologia_max_messaggi: int = field(default_factory=lambda: int(_env("CRONOLOGIA_MAX_MESSAGGI", "20")))
    db_percorso: Path = field(default_factory=lambda: Path(_env("DB_PERCORSO", "/dati/conversazioni.db")))

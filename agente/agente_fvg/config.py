"""Configurazione dell'agente, letta dalle variabili d'ambiente (spec §8)."""
import os
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    lmstudio_url: str
    modello: str
    temperatura: float
    max_iterazioni: int
    timeout_modello_s: float
    mcp_url: str
    agente_finto: bool
    controllo_fuori_tema: bool = True
    revisione_bozza: bool = True


def carica_config(env: Mapping[str, str] = os.environ) -> Config:
    """Legge le variabili d'ambiente con i predefiniti della spec.

    Il timeout del modello è alto (600 s) perché Qwen3 su CPU ragiona a lungo: misurati 3 min 50 s
    per un turno con un solo strumento.

    Un valore numerico non valido solleva ValueError: scelta voluta (fail fast), l'errore
    di configurazione si vede subito all'avvio e non alla prima richiesta.
    """
    return Config(
        lmstudio_url=env.get("LMSTUDIO_URL", "http://host.docker.internal:1234/v1"),
        modello=env.get("MODELLO", "qwen/qwen3-8b"),
        temperatura=float(env.get("TEMPERATURA", "0.2")),
        max_iterazioni=int(env.get("MAX_ITERAZIONI", "6")),
        timeout_modello_s=float(env.get("TIMEOUT_MODELLO_S", "600")),
        mcp_url=env.get("MCP_URL", "http://mcp:8002/mcp"),
        agente_finto=env.get("AGENTE_FINTO", "0").strip().lower() in ("1", "true", "si"),
        # Strada (b) del 2026-12-10: controllo del fuori tema prima del ciclo (una chiamata breve in piu' al modello)
        controllo_fuori_tema=env.get("CONTROLLO_FUORI_TEMA", "1").strip().lower() in ("1", "true", "si"),
        # Revisione della bozza (batteria mirata 2026-12-10): violazioni trovate dal codice -> una riscrittura del modello
        revisione_bozza=env.get("REVISIONE_BOZZA", "1").strip().lower() in ("1", "true", "si"),
    )

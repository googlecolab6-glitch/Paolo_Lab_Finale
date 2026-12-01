from pathlib import Path

import pytest

from app_fvg import db


@pytest.fixture
def percorso_db(tmp_path) -> Path:
    """Database temporaneo in una cartella che non esiste ancora, già inizializzato."""
    percorso = tmp_path / "sotto" / "conversazioni.db"
    db.inizializza(percorso)
    return percorso

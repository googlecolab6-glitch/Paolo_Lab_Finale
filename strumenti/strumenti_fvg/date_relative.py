"""Risoluzione deterministica delle date relative («domani», «sabato»...).

Il modello linguistico non calcola mai le date: passa il testo dell'utente e questo
modulo lo trasforma in una data. `meteo` si occupa poi di passato e orizzonte.
"""

import unicodedata
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("Europe/Rome")

# L'indice coincide con date.weekday() (lunedì = 0).
GIORNI: list[str] = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]


class DataNonRiconosciuta(ValueError):
    """Il testo non è né una data ISO né una espressione relativa supportata."""


def oggi_roma(adesso: datetime | None = None) -> date:
    """Data corrente a Roma. `adesso` (aware) serve ai test; se manca si usa l'orologio."""
    if adesso is None:
        adesso = datetime.now(FUSO)
    return adesso.astimezone(FUSO).date()


def _normalizza(testo: str) -> str:
    """Minuscolo, senza spazi ai bordi e senza accenti («Venerdì» -> «venerdi»)."""
    scomposto = unicodedata.normalize("NFKD", testo.strip().lower())
    return "".join(c for c in scomposto if not unicodedata.combining(c))


_PAROLE_FISSE = {"oggi": 0, "domani": 1, "dopodomani": 2}
_INDICE_GIORNO = {_normalizza(nome): i for i, nome in enumerate(GIORNI)}


def risolvi_data(testo: str, oggi: date) -> date:
    """Converte `testo` in una data. Non controlla passato né orizzonte (lo fa `meteo`)."""
    chiave = _normalizza(testo)
    if chiave in _PAROLE_FISSE:
        return oggi + timedelta(days=_PAROLE_FISSE[chiave])
    if chiave in _INDICE_GIORNO:
        # Prossima occorrenza INCLUSO oggi: «sabato» detto di sabato è oggi.
        distanza = (_INDICE_GIORNO[chiave] - oggi.weekday()) % 7
        return oggi + timedelta(days=distanza)
    try:
        return date.fromisoformat(chiave)
    except ValueError:
        raise DataNonRiconosciuta(f"Data non riconosciuta: {testo!r}") from None

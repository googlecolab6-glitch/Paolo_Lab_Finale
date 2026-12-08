from datetime import date, datetime, timedelta, timezone

import pytest

from strumenti_fvg.date_relative import (
    GIORNI,
    DataNonRiconosciuta,
    oggi_roma,
    risolvi_data,
)

OGGI = date(2026, 12, 5)  # sabato


def test_parole_fisse():
    assert risolvi_data("oggi", OGGI) == date(2026, 12, 5)
    assert risolvi_data("domani", OGGI) == date(2026, 12, 6)
    assert risolvi_data("dopodomani", OGGI) == date(2026, 12, 7)


def test_sabato_di_sabato_e_oggi():
    assert risolvi_data("sabato", OGGI) == date(2026, 12, 5)


@pytest.mark.parametrize("giorno_partenza", range(7))
@pytest.mark.parametrize("indice", range(7))
def test_giorni_della_settimana(giorno_partenza, indice):
    partenza = date(2026, 11, 30) + timedelta(days=giorno_partenza)
    ris = risolvi_data(GIORNI[indice], partenza)
    assert ris.weekday() == indice
    assert 0 <= (ris - partenza).days <= 6


def test_senza_accento_e_maiuscole():
    assert risolvi_data("  Lunedi ", OGGI) == date(2026, 12, 7)
    assert risolvi_data("VENERDÌ", OGGI) == date(2026, 12, 11)


def test_cambio_anno():
    assert risolvi_data("venerdì", date(2026, 12, 30)) == date(2027, 1, 1)


def test_data_iso():
    assert risolvi_data("2026-12-24", OGGI) == date(2026, 12, 24)


@pytest.mark.parametrize("testo", ["5/12", "prossima settimana", "", "2026-13-01"])
def test_non_riconosciuta(testo):
    with pytest.raises(DataNonRiconosciuta):
        risolvi_data(testo, OGGI)


def test_oggi_roma_mezzanotte():
    # 23:30 UTC del 5 dicembre = 00:30 del 6 a Roma (CET, UTC+1)
    assert oggi_roma(datetime(2026, 12, 5, 23, 30, tzinfo=timezone.utc)) == date(2026, 12, 6)

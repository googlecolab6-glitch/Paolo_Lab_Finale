import pytest

from rag_fvg.geo import distanza_km, dentro_fvg


def test_dentro_fvg():
    assert dentro_fvg(46.0905, 13.435)  # Cividale
    assert not dentro_fvg(45.4375, 12.3358)  # Venezia
    assert not dentro_fvg(46.3683, 14.1146)  # Bled


def test_distanza():
    assert distanza_km((46.0905, 13.435), (46.0667, 13.2333)) == pytest.approx(15.8, abs=0.5)

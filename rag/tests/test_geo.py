import pytest

from rag_fvg.geo import distanza_km, dentro_fvg


def test_dentro_fvg():
    assert dentro_fvg(46.0905, 13.435)  # Cividale
    assert not dentro_fvg(45.4375, 12.3358)  # Venezia
    assert not dentro_fvg(46.3683, 14.1146)  # Bled


def test_distanza():
    assert distanza_km((46.0905, 13.435), (46.0667, 13.2333)) == pytest.approx(15.8, abs=0.5)


def test_carica_comuni_file_versionato():
    from rag_fvg.geo import carica_comuni

    comuni = carica_comuni()
    assert len(comuni) >= 200
    assert comuni["osoppo"].provincia == "UD" and comuni["osoppo"].nome == "Osoppo"
    assert comuni["cormons"].provincia == "GO" and comuni["monrupino"].provincia == "TS"
    assert comuni["codroipo"].provincia == "UD"
    assert dentro_fvg(comuni["osoppo"].lat, comuni["osoppo"].lon)


def test_carica_comuni_da_file(tmp_path):
    from rag_fvg.geo import Comune, carica_comuni

    f = tmp_path / "c.json"
    f.write_text('[{"nome": "Cividàle", "provincia": "UD", "lat": 46.0, "lon": 13.4}]', encoding="utf-8")
    assert carica_comuni(f) == {"cividale": Comune("Cividàle", "UD", 46.0, 13.4)}

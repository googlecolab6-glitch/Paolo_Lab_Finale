from datetime import date

from agente_fvg.prompt import prompt_di_sistema


def test_prompt_data():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "2026-12-05" in p
    assert "sabato" in p


def test_prompt_regole():
    p = prompt_di_sistema(date(2026, 12, 5))
    for atteso in ["[F1]", "linea d'aria", "cerca_luoghi", "meteo",
                   "LOCALITA_NON_NEL_CORPUS", "possono non essere aggiornati"]:
        assert atteso in p

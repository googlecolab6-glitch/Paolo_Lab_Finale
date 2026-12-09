from datetime import date

from agente_fvg.prompt import prompt_di_sistema


def test_prompt_data():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "2026-12-05" in p
    assert "sabato" in p


def test_prompt_regole():
    p = prompt_di_sistema(date(2026, 12, 5))
    for atteso in ["[F1]", "linea d'aria", "cerca_luoghi", "meteo",
                   "localita_non_coperta", "possono non essere aggiornati"]:
        assert atteso in p


def test_prompt_solo_dai_passaggi():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "solo dai passaggi" in p
    assert "conoscenze proprie" in p


def test_prompt_distanza_vicine_e_divieto_di_stimare():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "vicin" in p and "`distanza`" in p
    assert "mai distanze" in p


def test_prompt_richiesta_con_giorno_e_visita():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "giorno e una visita" in p
    assert "senza filtro di località" in p
    # distanza solo se c'è una seconda località; meteo con la parola dell'utente
    assert "se c'è una seconda località" in p
    assert "(con la parola dell'utente)" in p


def test_prompt_distanza_in_linea_daria():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "La distanza è in linea d'aria" in p
    # Il percorso su strada è più lungo: il modello deve dirlo (un tester l'aveva scambiata per stradale).
    assert "su strada il percorso è più lungo" in p


def test_prompt_numeri_del_meteo_invariati():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "minima e massima del giorno" in p
    assert "temperatura attuale" in p
    assert "non arrotondare" in p


def test_prompt_vicino_solo_con_distanza():
    # Quarta valutazione: T3 e T5 dicevano «vicino» senza aver chiamato `distanza`.
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "Non definire mai «vicino»" in p
    assert "senza il risultato di `distanza`" in p


def test_prompt_sequenza_di_passi_per_giorno_e_visita():
    p = prompt_di_sistema(date(2026, 12, 5))
    passi = ["1) `cerca_luoghi`", "2) ", "3) `distanza`", "4) `meteo`"]
    posizioni = [p.index(passo) for passo in passi]
    assert posizioni == sorted(posizioni)

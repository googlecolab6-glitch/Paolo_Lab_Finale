import pytest

from contratti import CodiceErrore, RisultatiCercaLuoghi
from strumenti_fvg.cerca_luoghi import cerca_luoghi, cerca_luoghi_finto


def test_senza_filtri():
    risposta = cerca_luoghi_finto("qualsiasi cosa")
    assert len(risposta["risultati"]) == 5
    RisultatiCercaLuoghi.model_validate(risposta)


def test_filtro_localita_tollerante():
    risposta = cerca_luoghi_finto("x", localita=" cividale del friuli ")
    assert len(risposta["risultati"]) == 3
    assert all(r["localita"] == "Cividale del Friuli" for r in risposta["risultati"])


def test_filtro_localita_e_sezione():
    risposta = cerca_luoghi_finto("x", localita="Udine", sezione="Cosa vedere")
    assert len(risposta["risultati"]) == 1


def test_k():
    assert len(cerca_luoghi_finto("x", k=2)["risultati"]) == 2


def test_k_non_valido():
    risposta = cerca_luoghi_finto("x", k=0)
    assert risposta["errore"]["codice"] == CodiceErrore.ARGOMENTI_NON_VALIDI.value


def test_localita_fuori_corpus():
    risposta = cerca_luoghi_finto("x", localita="Codroipo")
    assert risposta["ok"] is False
    assert risposta["errore"]["codice"] == CodiceErrore.LOCALITA_NON_NEL_CORPUS.value
    assert risposta["errore"]["dettagli"]["localita_disponibili"] == ["Cividale del Friuli", "Udine"]


def test_sezione_non_valida():
    risposta = cerca_luoghi_finto("x", sezione="Da vedere")
    assert risposta["errore"]["codice"] == CodiceErrore.SEZIONE_NON_VALIDA.value
    assert "Cosa vedere" in risposta["errore"]["dettagli"]["sezioni_disponibili"]


def test_nessun_risultato():
    risposta = cerca_luoghi_finto("x", localita="Udine", sezione="Dove mangiare")
    assert risposta["errore"]["codice"] == CodiceErrore.NESSUN_RISULTATO.value


def test_finto_di_default():
    assert cerca_luoghi("x")["ok"] is True


def test_segnaposto_reale(monkeypatch):
    monkeypatch.setenv("CERCA_LUOGHI_FINTO", "0")
    risposta = cerca_luoghi("x")
    assert risposta["errore"]["codice"] == CodiceErrore.ERRORE_INTERNO.value


@pytest.mark.parametrize("valore", ["true", " TRUE ", "Si", "1"])
def test_finto_accetta_gli_stessi_valori_dell_agente(monkeypatch, valore):
    monkeypatch.setenv("CERCA_LUOGHI_FINTO", valore)
    assert cerca_luoghi("x")["ok"] is True


def test_finto_spento_con_zero_o_altro(monkeypatch):
    monkeypatch.setenv("CERCA_LUOGHI_FINTO", "0")
    assert cerca_luoghi("x")["ok"] is False

import pytest

from contratti_fvg.modelli import ErroreStrumento
from contratti_fvg.strumenti import RisultatiCercaLuoghi, e_errore
from strumenti_fvg.cerca_luoghi import cerca_luoghi, cerca_luoghi_finto


def _errore(risposta: dict) -> ErroreStrumento:
    return ErroreStrumento.model_validate(risposta)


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


def test_k_assente_decide_lo_strumento():
    # Spec §15.5 del ruolo 2: senza k il RAG sceglie da solo (1 o 3). Il finto, senza ricerca
    # semantica, restituisce tutti i passaggi che passano i filtri, fino a K_FINTO_SE_ASSENTE.
    assert len(cerca_luoghi_finto("x", k=None)["risultati"]) == 5
    assert len(cerca_luoghi("x", k=None)["risultati"]) == 5


@pytest.mark.parametrize("query", ["", "   "])
def test_query_vuota(query):
    # Come Motore.cerca_luoghi del ruolo 2.
    assert _errore(cerca_luoghi_finto(query)).errore == "parametri_non_validi"


@pytest.mark.parametrize("k", [0, 21])
def test_k_non_valido(k):
    # Come il ruolo 2: k da 1 a 20.
    assert _errore(cerca_luoghi_finto("x", k=k)).errore == "parametri_non_validi"


def test_localita_fuori_corpus():
    errore = _errore(cerca_luoghi_finto("x", localita="Codroipo"))
    assert errore.errore == "localita_non_coperta"
    assert errore.suggerimenti == ["Cividale del Friuli", "Udine"]


def test_sezione_non_valida():
    errore = _errore(cerca_luoghi_finto("x", sezione="Da vedere"))
    assert errore.errore == "sezione_non_valida"
    assert "Cosa vedere" in errore.suggerimenti


def test_nessun_risultato():
    errore = _errore(cerca_luoghi_finto("x", localita="Udine", sezione="Dove mangiare"))
    assert errore.errore == "nessun_risultato"


def test_finto_di_default():
    assert not e_errore(cerca_luoghi("x"))


def test_segnaposto_reale(monkeypatch):
    monkeypatch.setenv("CERCA_LUOGHI_FINTO", "0")
    assert _errore(cerca_luoghi("x")).errore == "errore_interno"


@pytest.mark.parametrize("valore", ["true", " TRUE ", "Si", "1"])
def test_finto_accetta_gli_stessi_valori_dell_agente(monkeypatch, valore):
    monkeypatch.setenv("CERCA_LUOGHI_FINTO", valore)
    assert not e_errore(cerca_luoghi("x"))


def test_finto_spento_con_zero_o_altro(monkeypatch):
    monkeypatch.setenv("CERCA_LUOGHI_FINTO", "0")
    assert e_errore(cerca_luoghi("x"))

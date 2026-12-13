import pytest

from contratti_fvg.modelli import ErroreStrumento
from contratti_fvg.strumenti import RisultatiCercaLuoghi, e_errore
from strumenti_fvg import cerca_luoghi as modulo
from strumenti_fvg.cerca_luoghi import K_PREDEFINITO, cerca_luoghi, cerca_luoghi_finto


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


@pytest.mark.parametrize("k", [0, 21])
def test_k_non_valido(k):
    # Come il ruolo 2: k da 1 a 20.
    assert _errore(cerca_luoghi_finto("x", k=k)).errore == "parametri_non_validi"


def test_localita_fuori_corpus():
    errore = _errore(cerca_luoghi_finto("x", localita="Codroipo"))
    assert errore.errore == "localita_non_coperta"
    assert errore.suggerimenti == ["Cividale del Friuli", "Udine"]


def test_sezione_inesistente_ignorata_come_nel_rag():
    # Task 10.8: come il RAG vero, la sezione è una preferenza; se non esiste si cerca in tutte e lo si segnala.
    risposta = cerca_luoghi_finto("x", sezione="Costo")
    assert len(risposta["risultati"]) == 5 and risposta["sezione_ignorata"] == "Costo" and "nota" in risposta
    RisultatiCercaLuoghi.model_validate(risposta)


def test_sezione_senza_risultati_ignorata_come_nel_rag():
    risposta = cerca_luoghi_finto("x", localita="Udine", sezione="Dove mangiare")
    assert {r["localita"] for r in risposta["risultati"]} == {"Udine"}
    assert risposta["sezione_ignorata"] == "Dove mangiare"


@pytest.mark.parametrize("nome", ["Friuli Venezia Giulia", "Friuli-Venezia Giulia", "FVG", "Regione autonoma FVG", "Friuli Venezia"])
def test_regione_come_localita_nessun_filtro_come_nel_rag(nome):
    risposta = cerca_luoghi_finto("x", localita=nome)
    assert len(risposta["risultati"]) == 5 and risposta["localita_ignorata"] == nome


def test_localita_fuori_corpus_dice_come_riprovare():
    assert "senza «localita»" in _errore(cerca_luoghi_finto("x", localita="Codroipo")).messaggio


def test_finto_di_default():
    assert not e_errore(cerca_luoghi("x"))


def test_vero_passa_dal_motore_rag(monkeypatch):
    class _Motore:
        def cerca(self, query, localita, sezione, k, al_coperto):
            return {"query": query, "localita": localita, "sezione": sezione, "k": k, "al_coperto": al_coperto}

    monkeypatch.setenv("CERCA_LUOGHI_FINTO", "0")
    monkeypatch.setattr(modulo, "motore_rag", lambda: _Motore())
    assert cerca_luoghi("q", "Udine", None, al_coperto=True) == {"query": "q", "localita": "Udine", "sezione": None, "k": None, "al_coperto": True}


def test_finto_senza_k_usa_il_predefinito():
    assert len(cerca_luoghi("x")["risultati"]) == K_PREDEFINITO


@pytest.mark.parametrize("valore", ["true", " TRUE ", "Si", "1"])
def test_finto_accetta_gli_stessi_valori_dell_agente(monkeypatch, valore):
    monkeypatch.setenv("CERCA_LUOGHI_FINTO", valore)
    assert not e_errore(cerca_luoghi("x"))


def test_finto_spento_con_zero_o_altro(monkeypatch):
    monkeypatch.setenv("CERCA_LUOGHI_FINTO", "0")
    assert e_errore(cerca_luoghi("x"))


def test_nessun_risultato_con_innesco_documentato():
    # La query che contiene «nessun risultato» simula una ricerca senza passaggi pertinenti (come il vero).
    errore = cerca_luoghi_finto("nessun risultato per questa domanda", localita="Udine", sezione="Costo")
    assert errore["errore"] == "nessun_risultato" and "riprova senza «localita»" in errore["messaggio"]
    assert errore["sezione_ignorata"] == "Costo"
    _errore(errore)
    assert "«localita»" not in cerca_luoghi_finto("Nessun risultato")["messaggio"]

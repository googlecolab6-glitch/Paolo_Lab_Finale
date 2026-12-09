"""Test del contratto 1 (risultati di `cerca_luoghi`) e del formato di errore unico degli strumenti."""
import pytest
from pydantic import ValidationError

from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import ErroreStrumento
from contratti_fvg.strumenti import RisultatiCercaLuoghi, e_errore, errore_strumento

ESEMPI_DI_ERRORE = ["cerca_luoghi_localita_non_coperta", "cerca_luoghi_nessun_risultato",
                    "cerca_luoghi_sezione_non_valida", "cerca_luoghi_indice_in_preparazione",
                    "cerca_luoghi_indice_mancante"]


def test_esempio_riuscito_rispetta_il_contratto():
    risultati = RisultatiCercaLuoghi.model_validate(carica_esempio("cerca_luoghi_ok"))
    assert risultati.risultati[0].id == "Cividale_del_Friuli#Cosa_vedere#3"


@pytest.mark.parametrize("nome", ESEMPI_DI_ERRORE)
def test_esempi_di_errore_rispettano_il_formato_unico(nome):
    dati = carica_esempio(nome)
    ErroreStrumento.model_validate(dati)
    assert e_errore(dati)


def test_campi_in_piu_del_ruolo_2_ignorati():
    # Il ruolo 2 aggiunge tipo, nome, lat, lon, info...: all'agente bastano i campi del contratto.
    dati = carica_esempio("cerca_luoghi_ok")
    dati["risultati"][0] |= {"tipo": "scheda", "lat": 46.09, "info": {"orari": "9-18"}}
    RisultatiCercaLuoghi.model_validate(dati)


def test_campi_facoltativi_della_risposta_del_ruolo_2_ammessi():
    # Spec §15.5 del ruolo 2: localita_intesa / vicino_a_inteso quando un nome scritto male è stato corretto.
    dati = carica_esempio("cerca_luoghi_ok") | {"localita_intesa": "Cividale del Friuli",
                                                 "vicino_a_inteso": "Udine"}
    RisultatiCercaLuoghi.model_validate(dati)
    assert not e_errore(dati)


def test_errore_del_ruolo_2_senza_suggerimenti_valido():
    # Il RAG omette `suggerimenti` quando è vuoto.
    errore = ErroreStrumento.model_validate({"errore": "indice_mancante", "messaggio": "m"})
    assert errore.suggerimenti == []


def test_risultati_vuoti_rifiutati():
    # «Nessun risultato» è l'errore nessun_risultato, non un elenco vuoto.
    with pytest.raises(ValidationError):
        RisultatiCercaLuoghi.model_validate({"risultati": []})


def test_risultati_non_ordinati_rifiutati():
    dati = carica_esempio("cerca_luoghi_ok")
    dati["risultati"].reverse()
    with pytest.raises(ValidationError):
        RisultatiCercaLuoghi.model_validate(dati)


def test_errore_strumento_costruisce_il_formato_unico():
    assert errore_strumento("localita_non_trovata", "Non trovata.", ["Udine"]) == {
        "errore": "localita_non_trovata", "messaggio": "Non trovata.", "suggerimenti": ["Udine"]}
    assert errore_strumento("errore_interno", "Guasto.")["suggerimenti"] == []


def test_e_errore_riconosce_solo_la_chiave_errore():
    assert not e_errore(carica_esempio("cerca_luoghi_ok"))
    assert not e_errore({"localita": "Udine", "km": 3.2})
    assert e_errore({"errore": "errore_interno", "messaggio": "m"})

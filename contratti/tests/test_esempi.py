"""Gli esempi di docs/contratti.md devono validare con i modelli condivisi."""
import pytest
from pydantic import ValidationError

from contratti import (
    CodiceErrore,
    Errore,
    Passaggio,
    RichiestaChat,
    RispostaChat,
    RispostaErrore,
    RisultatiCercaLuoghi,
    carica_esempio,
    errore,
)


def test_esempi_cerca_luoghi_validi():
    RisultatiCercaLuoghi.model_validate(carica_esempio("cerca_luoghi_ok"))
    attesi = {
        "cerca_luoghi_nessun_risultato": CodiceErrore.NESSUN_RISULTATO,
        "cerca_luoghi_localita_non_nel_corpus": CodiceErrore.LOCALITA_NON_NEL_CORPUS,
        "cerca_luoghi_sezione_non_valida": CodiceErrore.SEZIONE_NON_VALIDA,
    }
    for nome, codice in attesi.items():
        risposta = RispostaErrore.model_validate(carica_esempio(nome))
        assert risposta.errore.codice == codice


def test_esempi_chat_validi():
    RichiestaChat.model_validate(carica_esempio("chat_richiesta"))
    ok = RispostaChat.model_validate(carica_esempio("chat_risposta_ok"))
    assert ok.ok and ok.arresto == "risposta"
    ko = RispostaChat.model_validate(carica_esempio("chat_risposta_errore"))
    assert not ko.ok and ko.errore.codice == CodiceErrore.MODELLO_NON_RAGGIUNGIBILE


def _passaggio(punteggio: float) -> Passaggio:
    return Passaggio(id="a/b/0", testo="t", localita="A", sezione="B",
                     url="https://it.wikivoyage.org/wiki/A", punteggio=punteggio)


def test_risultati_vuoti_rifiutati():
    with pytest.raises(ValidationError):
        RisultatiCercaLuoghi(ok=True, risultati=[])


def test_risultati_non_ordinati_rifiutati():
    with pytest.raises(ValidationError):
        RisultatiCercaLuoghi(ok=True, risultati=[_passaggio(0.2), _passaggio(0.9)])


def test_risposta_chat_incoerente_rifiutata():
    with pytest.raises(ValidationError):
        RispostaChat(ok=True, risposta=None, arresto="risposta")
    with pytest.raises(ValidationError):
        RispostaChat(ok=False, errore=None)


def test_funzione_errore():
    risultato = errore(CodiceErrore.LOCALITA_NON_TROVATA, "x", nome="Pippo")
    assert risultato == {
        "ok": False,
        "errore": {"codice": "LOCALITA_NON_TROVATA", "messaggio": "x",
                   "dettagli": {"nome": "Pippo"}},
    }
    RispostaErrore.model_validate(risultato)


def test_codice_sconosciuto_rifiutato():
    with pytest.raises(ValidationError):
        Errore(codice="BOH", messaggio="x")

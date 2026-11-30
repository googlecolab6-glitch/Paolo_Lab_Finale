import json
from datetime import date

import pytest
from contratti import CodiceErrore, MessaggioCronologia, RichiestaChat, RispostaChat, carica_esempio, errore

from agente_fvg.ciclo import RISPOSTA_LIMITE, esegui_turno
from agente_fvg.modello import ChiamataRichiesta, ModelloLento, ModelloNonRaggiungibile, RispostaModello
from tests.finti import ModelloFinto, StrumentiFinti

pytestmark = pytest.mark.anyio

OGGI = date(2026, 12, 3)
METEO_OK = {"ok": True, "localita": "Cividale del Friuli", "previsione": "pioggia"}
DISTANZA_OK = {"ok": True, "km": 12}


def _richiesta(cronologia=None):
    return RichiestaChat(conversazione_id="c1", messaggio="Cosa vedere?", cronologia=cronologia or [])


def _chiamata(id_, nome, argomenti):
    return ChiamataRichiesta(id_, nome, json.dumps(argomenti))


def _con_chiamate(*chiamate, testo=None):
    return RispostaModello(testo=testo, chiamate=list(chiamate))


def _solo_testo(testo):
    return RispostaModello(testo=testo, chiamate=[])


async def _turno(modello, strumenti, richiesta=None, max_iterazioni=6):
    risposta = await esegui_turno(richiesta or _richiesta(), modello, strumenti, max_iterazioni, OGGI)
    assert RispostaChat.model_validate(risposta.model_dump()) == risposta
    return risposta


async def test_risposta_diretta():
    cronologia = [MessaggioCronologia(ruolo="utente", testo="Ciao"),
                  MessaggioCronologia(ruolo="assistente", testo="Buongiorno")]
    modello = ModelloFinto([_solo_testo("Ecco.")])
    r = await _turno(modello, StrumentiFinti({}), _richiesta(cronologia))
    assert r.ok and r.arresto == "risposta" and r.risposta == "Ecco." and r.strumenti == []
    messaggi = modello.chiamate_ricevute[0]
    assert [m["role"] for m in messaggi] == ["system", "user", "assistant", "user"]
    assert messaggi[-1] == {"role": "user", "content": "Cosa vedere?"}


async def test_sequenza_cividale():
    passaggi = carica_esempio("cerca_luoghi_ok")
    modello = ModelloFinto([
        _con_chiamate(_chiamata("a", "meteo", {"localita": "Cividale del Friuli", "data": "sabato"})),
        _con_chiamate(_chiamata("b", "cerca_luoghi", {"query": "musei", "localita": "Cividale del Friuli"}),
                      _chiamata("c", "distanza", {"da": "Cividale del Friuli", "a": "Udine"})),
        _solo_testo("Piove [F1]. Visita [F2]."),
    ])
    strumenti = StrumentiFinti({"meteo": [METEO_OK], "cerca_luoghi": [passaggi], "distanza": [DISTANZA_OK]})
    r = await _turno(modello, strumenti)
    assert [n for n, _ in strumenti.chiamate] == ["meteo", "cerca_luoghi", "distanza"]
    assert r.strumenti[0].argomenti == {"localita": "Cividale del Friuli", "data": "sabato"}
    assert [s.esito for s in r.strumenti] == ["ok", "ok", "ok"]
    assert all(isinstance(s.durata_ms, int) for s in r.strumenti)
    assert len(r.fonti) == 2
    assert r.risposta == "Piove [1]. Visita [2]."
    terzo = modello.chiamate_ricevute[2]
    tool_cerca = [m for m in terzo if m["role"] == "tool" and m["tool_call_id"] == "b"][0]
    assert '"etichetta": "F1"' in tool_cerca["content"]
    assistente = [m for m in terzo if m["role"] == "assistant"][0]
    assert assistente["tool_calls"][0] == {
        "id": "a", "type": "function",
        "function": {"name": "meteo", "arguments": '{"localita": "Cividale del Friuli", "data": "sabato"}'}}


async def test_testo_con_chiamate_non_e_finale():
    modello = ModelloFinto([
        _con_chiamate(_chiamata("a", "meteo", {"localita": "Udine"}), testo="Controllo il meteo"),
        _solo_testo("Sereno."),
    ])
    strumenti = StrumentiFinti({"meteo": [METEO_OK]})
    r = await _turno(modello, strumenti)
    assert len(strumenti.chiamate) == 1
    assert r.risposta == "Sereno."


async def test_errore_strumento_passato_al_modello():
    err = errore(CodiceErrore.SERVIZIO_NON_DISPONIBILE, "Meteo non disponibile.")
    modello = ModelloFinto([
        _con_chiamate(_chiamata("a", "meteo", {"localita": "Udine"})),
        _solo_testo("Non riesco a dare il meteo."),
    ])
    r = await _turno(modello, StrumentiFinti({"meteo": [err]}))
    assert r.strumenti[0].esito == "errore"
    assert r.strumenti[0].codice_errore == "SERVIZIO_NON_DISPONIBILE"
    tool = [m for m in modello.chiamate_ricevute[1] if m["role"] == "tool"][0]
    assert json.loads(tool["content"]) == err
    assert r.arresto == "risposta"


async def test_argomenti_non_json():
    modello = ModelloFinto([
        RispostaModello(None, [ChiamataRichiesta("a", "meteo", "{rotto")]),
        _solo_testo("Scusa."),
    ])
    strumenti = StrumentiFinti({})
    r = await _turno(modello, strumenti)
    assert strumenti.chiamate == []
    assert r.strumenti[0].codice_errore == "ARGOMENTI_NON_VALIDI"
    assert r.strumenti[0].argomenti == {"grezzi": "{rotto"}


async def test_argomenti_json_non_oggetto():
    modello = ModelloFinto([
        RispostaModello(None, [ChiamataRichiesta("a", "meteo", "[1, 2]")]),
        _solo_testo("Scusa."),
    ])
    strumenti = StrumentiFinti({})
    r = await _turno(modello, strumenti)
    assert strumenti.chiamate == []
    assert r.strumenti[0].argomenti == {"grezzi": "[1, 2]"}


async def test_strumento_inesistente():
    modello = ModelloFinto([
        _con_chiamate(_chiamata("a", "prenota_hotel", {"citta": "Udine"})),
        _solo_testo("Non posso."),
    ])
    strumenti = StrumentiFinti({})
    r = await _turno(modello, strumenti)
    assert strumenti.chiamate == []
    assert r.strumenti[0].nome == "prenota_hotel"
    assert r.strumenti[0].codice_errore == "ARGOMENTI_NON_VALIDI"


async def test_limite_iterazioni():
    modello = ModelloFinto([_con_chiamate(_chiamata(str(i), "meteo", {"localita": "Udine"})) for i in range(6)])
    r = await _turno(modello, StrumentiFinti({"meteo": [METEO_OK] * 6}))
    assert r.ok and r.arresto == "limite_iterazioni" and r.risposta == RISPOSTA_LIMITE
    assert r.fonti == [] and len(r.strumenti) == 6
    assert len(modello.chiamate_ricevute) == 6


async def test_modello_spento():
    r = await _turno(ModelloFinto([ModelloNonRaggiungibile()]), StrumentiFinti({}))
    assert r.ok is False and r.errore.codice == "MODELLO_NON_RAGGIUNGIBILE"
    assert "LM Studio" in r.errore.messaggio


async def test_modello_lento():
    r = await _turno(ModelloFinto([ModelloLento()]), StrumentiFinti({}))
    # stesso codice del contratto, messaggio diverso: il modello c'è ma non ha risposto in tempo
    assert r.ok is False and r.errore.codice == "MODELLO_NON_RAGGIUNGIBILE"
    assert "TIMEOUT_MODELLO_S" in r.errore.messaggio
    assert "LM Studio" not in r.errore.messaggio


async def test_strumenti_spenti():
    modello = ModelloFinto([_con_chiamate(_chiamata("a", "meteo", {"localita": "Udine"}))])
    r = await _turno(modello, StrumentiFinti({"meteo": [ConnectionError("giù")]}))
    assert r.ok is False and r.errore.codice == "ERRORE_INTERNO"
    assert "giù" not in r.errore.messaggio


async def test_codice_errore_sconosciuto_non_manda_in_crash():
    strano = {"ok": False, "errore": {"codice": "STRANO", "messaggio": "?"}}
    modello = ModelloFinto([_con_chiamate(_chiamata("a", "meteo", {})), _solo_testo("Boh.")])
    r = await _turno(modello, StrumentiFinti({"meteo": [strano]}))
    assert r.strumenti[0].codice_errore == "ERRORE_INTERNO"


async def test_errore_interno_lasciato_in_log(caplog):
    modello = ModelloFinto([_con_chiamate(_chiamata("a", "meteo", {"localita": "Udine"}))])
    with caplog.at_level("ERROR", logger="agente_fvg"):
        await _turno(modello, StrumentiFinti({"meteo": [ConnectionError("giù")]}))
    registrazioni = [r for r in caplog.records if r.name == "agente_fvg" and r.levelname == "ERROR"]
    assert len(registrazioni) == 1
    assert registrazioni[0].exc_info is not None

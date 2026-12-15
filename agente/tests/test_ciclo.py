import json
from datetime import date

import pytest
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import MessaggioCronologia, RichiestaChat, RispostaChat
from contratti_fvg.strumenti import errore_strumento

from agente_fvg.ciclo import RISPOSTA_LIMITE, esegui_turno
from agente_fvg.modello import ChiamataRichiesta, ModelloLento, ModelloNonRaggiungibile, RispostaModello
from tests.finti import ModelloFinto, StrumentiFinti

pytestmark = pytest.mark.anyio

OGGI = date(2026, 12, 3)
METEO_OK = {"localita": "Cividale del Friuli", "previsione": "pioggia"}
DISTANZA_OK = {"km": 12}


def _richiesta(cronologia=None):
    return RichiestaChat(id_conversazione="c1", messaggio="Cosa vedere a Cividale?", cronologia=cronologia or [])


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
    # una domanda che non chiede luoghi: con «Cosa vedere…?» e una risposta senza ricerca il codice cercherebbe (c02, 2026-12-15)
    richiesta = RichiestaChat(id_conversazione="c1", messaggio="Grazie, a che ora è il tramonto?", cronologia=cronologia)
    r = await _turno(modello, StrumentiFinti({}), richiesta)
    assert r.errore is None and r.risposta == "Ecco." and r.strumenti == [] and r.citazioni_scartate == []
    messaggi = modello.chiamate_ricevute[0]
    assert [m["role"] for m in messaggi] == ["system", "user", "assistant", "user"]
    assert messaggi[-1] == {"role": "user", "content": "Grazie, a che ora è il tramonto?"}


async def test_sequenza_cividale():
    passaggi = carica_esempio("cerca_luoghi_ok")
    modello = ModelloFinto([
        _con_chiamate(_chiamata("a", "meteo", {"localita": "Cividale del Friuli", "data": "sabato"})),
        _con_chiamate(_chiamata("b", "cerca_luoghi", {"query": "musei", "localita": "Cividale del Friuli"}),
                      _chiamata("c", "distanza", {"da": "Cividale del Friuli", "a": "Udine"})),
        _solo_testo("Piove [F1]. Visita [F2]. Mangia [F7]."),
    ])
    strumenti = StrumentiFinti({"meteo": [METEO_OK], "cerca_luoghi": [passaggi], "distanza": [DISTANZA_OK]})
    r = await _turno(modello, strumenti)
    assert [n for n, _ in strumenti.chiamate] == ["meteo", "cerca_luoghi", "distanza"]
    assert r.strumenti[0].argomenti == {"localita": "Cividale del Friuli", "data": "sabato"}
    assert [s.esito for s in r.strumenti] == ["ok", "ok", "ok"]
    assert all(isinstance(s.durata_ms, int) for s in r.strumenti)
    assert [f.numero for f in r.fonti] == [1, 2]
    assert r.risposta.startswith("Piove [1]. Visita [2]. Mangia.")
    assert r.citazioni_scartate == ["F7"]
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
    strumenti = StrumentiFinti({"meteo": [METEO_OK | {"localita": "Udine"}]})
    richiesta = RichiestaChat(id_conversazione="c1", messaggio="Che tempo fa a Udine?", cronologia=[])
    r = await esegui_turno(richiesta, modello, strumenti, 6, OGGI)
    assert len(strumenti.chiamate) == 1
    assert r.risposta == "Sereno."


async def test_errore_strumento_passato_al_modello():
    err = errore_strumento("servizio_non_disponibile", "Meteo non disponibile.")
    modello = ModelloFinto([
        _con_chiamate(_chiamata("a", "meteo", {"localita": "Udine"})),
        _solo_testo("Non riesco a dare il meteo."),
    ])
    r = await _turno(modello, StrumentiFinti({"meteo": [err]}))
    assert r.strumenti[0].esito == "errore"
    assert r.strumenti[0].errore.model_dump() == err
    tool = [m for m in modello.chiamate_ricevute[1] if m["role"] == "tool"][0]
    assert json.loads(tool["content"]) == err
    assert r.errore is None  # l'errore di uno strumento non fa fallire il turno


async def test_argomenti_non_json():
    modello = ModelloFinto([
        RispostaModello(None, [ChiamataRichiesta("a", "meteo", "{rotto")]),
        _solo_testo("Scusa."),
    ])
    strumenti = StrumentiFinti({})
    r = await _turno(modello, strumenti)
    assert strumenti.chiamate == []
    assert r.strumenti[0].errore.errore == "parametri_non_validi"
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


async def test_strumento_inesistente(caplog):
    modello = ModelloFinto([
        _con_chiamate(_chiamata("a", "prenota_hotel", {"citta": "Udine"})),
        _solo_testo("Non posso."),
    ])
    strumenti = StrumentiFinti({})
    with caplog.at_level("WARNING", logger="agente_fvg"):
        r = await _turno(modello, strumenti)
    assert all(n == "cerca_luoghi" for n, _ in strumenti.chiamate)  # solo la verifica della domanda, non lo strumento inventato
    # Il modello riceve l'errore e si corregge...
    tool = [m for m in modello.chiamate_ricevute[1] if m["role"] == "tool"][0]
    assert json.loads(tool["content"])["errore"] == "parametri_non_validi"
    # ...ma il contratto ammette in `strumenti` solo i nomi previsti: la chiamata va solo nel log.
    assert r.strumenti == []
    assert any("prenota_hotel" in rec.getMessage() for rec in caplog.records)


async def test_limite_iterazioni():
    modello = ModelloFinto([_con_chiamate(_chiamata(str(i), "meteo", {"localita": "Udine"})) for i in range(6)])
    r = await _turno(modello, StrumentiFinti({"meteo": [METEO_OK] * 6}))
    # Il limite non è un errore del turno (contratto 2): risposta controllata ed errore nullo.
    assert r.errore is None and r.risposta == RISPOSTA_LIMITE
    assert r.fonti == [] and len(r.strumenti) == 6
    assert len(modello.chiamate_ricevute) == 6


async def test_modello_spento():
    r = await _turno(ModelloFinto([ModelloNonRaggiungibile()]), StrumentiFinti({}))
    assert r.risposta == "" and r.errore.codice == "modello_non_raggiungibile"
    assert "LM Studio" in r.errore.messaggio


async def test_modello_lento():
    r = await _turno(ModelloFinto([ModelloLento()]), StrumentiFinti({}))
    # stesso codice del contratto, messaggio diverso: il modello c'è ma non ha risposto in tempo
    assert r.errore.codice == "modello_non_raggiungibile"
    assert "TIMEOUT_MODELLO_S" in r.errore.messaggio
    assert "LM Studio" not in r.errore.messaggio


async def test_strumenti_spenti():
    modello = ModelloFinto([_con_chiamate(_chiamata("a", "meteo", {"localita": "Udine"}))])
    r = await _turno(modello, StrumentiFinti({"meteo": [ConnectionError("giù")]}))
    assert r.errore.codice == "errore_interno" and r.strumenti == []
    assert "giù" not in r.errore.messaggio


async def test_errore_malformato_non_manda_in_crash():
    strano = {"errore": {"codice": "STRANO"}}  # `errore` non è una stringa, manca il messaggio
    modello = ModelloFinto([_con_chiamate(_chiamata("a", "meteo", {})), _solo_testo("Boh.")])
    r = await _turno(modello, StrumentiFinti({"meteo": [strano]}))
    assert r.strumenti[0].esito == "errore" and r.strumenti[0].errore.errore == "errore_interno"


async def test_errore_interno_lasciato_in_log(caplog):
    modello = ModelloFinto([_con_chiamate(_chiamata("a", "meteo", {"localita": "Udine"}))])
    with caplog.at_level("ERROR", logger="agente_fvg"):
        await _turno(modello, StrumentiFinti({"meteo": [ConnectionError("giù")]}))
    registrazioni = [r for r in caplog.records if r.name == "agente_fvg" and r.levelname == "ERROR"]
    assert len(registrazioni) == 1
    assert registrazioni[0].exc_info is not None


async def test_distanze_verificate_sui_risultati_del_turno():
    # 12 km viene da `distanza` (DISTANZA_OK) e resta; 30 km è inventato e viene tolto con la nota.
    from agente_fvg.distanze import MARCATORE_DISTANZA, NOTA_DISTANZA_RIMOSSA

    modello = ModelloFinto([
        _con_chiamate(_chiamata("a", "distanza", {"da": "Cividale del Friuli", "a": "Udine"})),
        _solo_testo("Udine è a 12 km, Trieste a 30 km."),
    ])
    r = await _turno(modello, StrumentiFinti({"distanza": [DISTANZA_OK]}))
    assert r.risposta == f"Udine è a 12 km, Trieste a {MARCATORE_DISTANZA}.\n\n{NOTA_DISTANZA_RIMOSSA}"


async def test_distanza_in_errore_non_vale_come_calcolata():
    from agente_fvg.distanze import NOTA_DISTANZA_RIMOSSA

    modello = ModelloFinto([
        _con_chiamate(_chiamata("a", "distanza", {"da": "Cividale del Friuli", "a": "Xyz"})),
        _solo_testo("Xyz è a 12 km."),
    ])
    err = errore_strumento("localita_non_trovata", "Località non trovata.")
    r = await _turno(modello, StrumentiFinti({"distanza": [err]}))
    assert NOTA_DISTANZA_RIMOSSA in r.risposta


async def test_distanza_presa_da_un_passaggio_resta():
    # Un passaggio di Wikivoyage che contiene già una distanza: riportarla non è un'invenzione.
    from agente_fvg.distanze import NOTA_DISTANZA_RIMOSSA

    passaggi = carica_esempio("cerca_luoghi_ok")
    passaggi["risultati"][0]["testo"] = "Il santuario è a 7 km dal centro."
    modello = ModelloFinto([
        _con_chiamate(_chiamata("a", "cerca_luoghi", {"query": "santuario"})),
        _solo_testo("Il santuario è a 7 km dal centro [F1]."),
    ])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [passaggi]}))
    assert r.risposta == "Il santuario è a 7 km dal centro [1]."
    assert NOTA_DISTANZA_RIMOSSA not in r.risposta


async def test_km_della_domanda_e_della_cronologia_ammessi():
    # Revisione: «entro 30 km» detto dall'utente e «14,9 km» del turno precedente non sono invenzioni.
    from agente_fvg.distanze import NOTA_DISTANZA_RIMOSSA

    cronologia = [MessaggioCronologia(ruolo="utente", testo="Quanto dista Udine da Cividale?"),
                  MessaggioCronologia(ruolo="assistente", testo="In linea d'aria 14,9 km.")]
    richiesta = RichiestaChat(id_conversazione="c1", messaggio="Cosa c'è entro 30 km? Ci vado in bici?",
                              cronologia=cronologia)
    modello = ModelloFinto([_solo_testo("Entro 30 km c'è Udine, a circa 15 km.")])
    r = await _turno(modello, StrumentiFinti({}), richiesta)
    assert r.risposta == "Entro 30 km c'è Udine, a circa 15 km."
    assert NOTA_DISTANZA_RIMOSSA not in r.risposta

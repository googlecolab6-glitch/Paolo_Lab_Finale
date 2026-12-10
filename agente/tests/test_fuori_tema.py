"""Controllo del fuori tema prima del ciclo (strada (b), test manuali e batteria del 2026-12-10).

A metà di una conversazione lunga Qwen3 8B rispondeva nel merito a domande fuori tema ("chi ha vinto i mondiali del 2006?",
"chi ha scritto la Divina Commedia?") nonostante la regola del prompt. Una chiamata breve al modello, senza strumenti, decide
prima del ciclo: FUORI -> rifiuto fisso; altrimenti il turno prosegue come sempre (nel dubbio si prosegue).
Secondo giro di batteria: il filtro rifiutava anche località fuori regione e seguiti ("musei a Ronchi in Veneto", "e il lago
lì vicino a che quota si trova?"). Correzione: prompt con esempi e secondo voto, il rifiuto vale solo se entrambi dicono FUORI.
"""
from datetime import date

import pytest
from contratti_fvg.modelli import EventoTesto, MessaggioCronologia, RichiestaChat

from agente_fvg.ciclo import RISPOSTA_FUORI_TEMA, esegui_turno
from agente_fvg.config import carica_config
from agente_fvg.modello import RispostaModello
from tests.finti import ModelloFinto, StrumentiFinti

pytestmark = pytest.mark.anyio

OGGI = date(2026, 12, 10)


def _richiesta(messaggio, cronologia=None):
    return RichiestaChat(id_conversazione="c1", messaggio=messaggio, cronologia=cronologia or [])


def _testo(t):
    return RispostaModello(testo=t, chiamate=[])


async def test_fuori_tema_rifiuto_fisso_senza_ciclo():
    modello = ModelloFinto([_testo("FUORI"), _testo("FUORI")])
    strumenti = StrumentiFinti({})
    r = await esegui_turno(_richiesta("chi ha vinto i mondiali del 2006?"), modello, strumenti, 6, OGGI,
                           controllo_fuori_tema=True)
    assert r.risposta == RISPOSTA_FUORI_TEMA and r.fonti == [] and r.strumenti == [] and r.errore is None
    assert len(modello.chiamate_ricevute) == 2 and strumenti.chiamate == []
    assert "chi ha vinto i mondiali del 2006?" in modello.chiamate_ricevute[0][-1]["content"]


async def test_fuori_tema_a_meta_conversazione():
    cronologia = [MessaggioCronologia(ruolo="utente", testo="cosa vedere a Venzone?"),
                  MessaggioCronologia(ruolo="assistente", testo="Il Duomo di Venzone [1].")]
    modello = ModelloFinto([_testo("Risposta: FUORI"), _testo("FUORI")])
    r = await esegui_turno(_richiesta("chi ha scritto la Divina Commedia?", cronologia), modello, StrumentiFinti({}), 6,
                           OGGI, controllo_fuori_tema=True)
    assert r.risposta == RISPOSTA_FUORI_TEMA


@pytest.mark.parametrize("verdetto", ["OK", "ok.", "boh", ""])
async def test_non_fuori_tema_o_dubbio_prosegue(verdetto):
    modello = ModelloFinto([_testo(verdetto), _testo("Il Duomo di Venzone.")])
    r = await esegui_turno(_richiesta("cosa vedere a Venzone?"), modello, StrumentiFinti({}), 6, OGGI,
                           controllo_fuori_tema=True)
    assert r.risposta == "Il Duomo di Venzone." and len(modello.chiamate_ricevute) == 2


async def test_un_solo_voto_fuori_non_basta():
    # Il secondo voto dice OK: il turno prosegue (un rifiuto sbagliato blocca una domanda legittima: è l'errore peggiore).
    modello = ModelloFinto([_testo("FUORI"), _testo("OK"), _testo("Ronchi in Veneto non è coperta.")])
    r = await esegui_turno(_richiesta("musei a Ronchi in Veneto"), modello, StrumentiFinti({}), 6, OGGI,
                           controllo_fuori_tema=True)
    assert r.risposta == "Ronchi in Veneto non è coperta." and len(modello.chiamate_ricevute) == 3


def test_prompt_del_filtro_lascia_passare_localita_fuori_regione_e_seguiti():
    from agente_fvg.ciclo import PROMPT_FUORI_TEMA
    p = PROMPT_FUORI_TEMA.lower()
    assert "anche fuori dal friuli venezia giulia" in p and "seguiti della conversazione" in p
    assert "-> ok" in p and "-> fuori" in p  # esempi, diversi dai casi della batteria
    # Giro 4: con "assistente di turismo in Friuli Venezia Giulia" il Veneto sembrava fuori tema (4 blocchi su 16 verdetti).
    assert "friuli venezia giulia" not in p.split("\n")[0]


async def test_controllo_senza_strumenti_e_con_prompt_suo():
    modello = ModelloFinto([_testo("OK"), _testo("ciao")])
    chiamate = []
    originale = modello.completa

    async def spia(messaggi, strumenti, su_testo=None):
        chiamate.append(strumenti)
        return await originale(messaggi, strumenti, su_testo)

    modello.completa = spia
    await esegui_turno(_richiesta("e domani?"), modello, StrumentiFinti({}), 6, OGGI, controllo_fuori_tema=True)
    assert chiamate[0] == []  # il controllo non offre strumenti
    assert "FUORI" in modello.chiamate_ricevute[0][0]["content"]  # prompt di sistema del controllo


async def test_spento_nessuna_chiamata_in_piu():
    modello = ModelloFinto([_testo("Il Duomo.")])
    r = await esegui_turno(_richiesta("cosa vedere a Venzone?"), modello, StrumentiFinti({}), 6, OGGI)
    assert r.risposta == "Il Duomo." and len(modello.chiamate_ricevute) == 1


async def test_fuori_tema_in_streaming_manda_il_testo():
    ricevuti = []

    async def eventi(e):
        ricevuti.append(e)

    r = await esegui_turno(_richiesta("quanto fa 2+2"), ModelloFinto([_testo("FUORI")] * 2), StrumentiFinti({}), 6, OGGI,
                           eventi, controllo_fuori_tema=True)
    assert r.risposta == RISPOSTA_FUORI_TEMA
    assert [e.testo for e in ricevuti if isinstance(e, EventoTesto)] == [RISPOSTA_FUORI_TEMA]


def test_config_controllo_fuori_tema():
    assert carica_config({}).controllo_fuori_tema is True
    assert carica_config({"CONTROLLO_FUORI_TEMA": "0"}).controllo_fuori_tema is False


def test_rifiuto_fisso_ha_i_segni_di_rifiuto_e_invito_a_riformulare():
    t = RISPOSTA_FUORI_TEMA.lower()
    assert "mi occupo solo" in t and "riformul" in t

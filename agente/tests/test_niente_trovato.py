"""Ricerche senza risultati (batteria completa del 2026-12-12): località aggiunta dal modello (s02) e posti inventati (g01)."""
import json
from datetime import date

import pytest
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import MessaggioCronologia, RichiestaChat
from contratti_fvg.strumenti import errore_strumento

from agente_fvg.ciclo import esegui_turno
from agente_fvg.modello import ChiamataRichiesta, RispostaModello
from tests.finti import ModelloFinto, StrumentiFinti

pytestmark = pytest.mark.anyio
NIENTE = errore_strumento("nessun_risultato", "Nessun passaggio pertinente: la guida non contiene questa informazione.")
INVENTATA = 'La guida non dice molto, ma puoi visitare il Museo Civico "Giovanni Fattori".'


async def _turno(messaggio, argomenti, risposte, testo="Frase del modello.", cronologia=()):
    modello = ModelloFinto([RispostaModello(testo=None, chiamate=[ChiamataRichiesta("a", "cerca_luoghi", json.dumps(argomenti))]),
                            RispostaModello(testo=testo, chiamate=[])])
    strumenti = StrumentiFinti({"cerca_luoghi": risposte})
    r = await esegui_turno(RichiestaChat(id_conversazione="c", messaggio=messaggio, cronologia=[
        MessaggioCronologia(ruolo=a, testo=b) for a, b in cronologia]), modello, strumenti, 6, date(2026, 12, 12))
    return r, strumenti


async def test_localita_mai_nominata_si_ripete_senza():
    q = "Quando è aperta la casa di Primo Carnera"
    r, s = await _turno(q + "?", {"query": q, "localita": "Trieste"}, [NIENTE, carica_esempio("cerca_luoghi_ok")])
    assert s.chiamate[-1] == ("cerca_luoghi", {"query": q}) and len(s.chiamate) == 2
    assert [(x.argomenti, x.esito) for x in r.strumenti] == [({"query": q}, "ok")]


@pytest.mark.parametrize("messaggio, localita, cronologia", [
    ("musei a Udine", "Udine", []),
    ("musei a Cividale", "Cividale del Friuli", []),                                   # nome completato dal modello
    ("e un museo egizio?", "Udine", [("utente", "cosa vedere a Udine?")]),
    ("e lì?", "Grado", [("utente", "una spiaggia"), ("assistente", "Prova Grado.")]),
])
async def test_localita_nominata_non_si_toglie(messaggio, localita, cronologia):
    _, s = await _turno(messaggio, {"query": "x", "localita": localita}, [NIENTE], cronologia=cronologia)
    assert len(s.chiamate) == 1


async def test_niente_trovato_testo_fisso():
    r, _ = await _turno("musei a Udine se piove", {"query": "x", "localita": "Udine"}, [NIENTE], INVENTATA)
    assert "Fattori" not in r.risposta and r.fonti == [] and r.strumenti[0].errore.errore == "nessun_risultato"


async def test_il_testo_fisso_dice_che_cosa_si_e_cercato():
    r, _ = await _turno("sci nautico a Udine", {"query": "sci nautico", "localita": "Udine"}, [NIENTE], INVENTATA)
    assert r.risposta.startswith("Nella guida non ho trovato informazioni su «sci nautico» per Udine.")
    r, _ = await _turno("sci nautico?", {"query": "sci nautico?"}, [NIENTE], INVENTATA)
    assert "«sci nautico»" in r.risposta and "località precisa" in r.risposta


async def test_in_una_conversazione_risponde_il_modello():
    """L'informazione può essere già nei messaggi prima."""
    r, _ = await _turno("e quanto costa?", {"query": "x", "localita": "Udine"}, [NIENTE], "Costa 5 euro, come detto.",
                        [("utente", "il museo a Udine?"), ("assistente", "Costa 5 euro.")])
    assert r.risposta == "Costa 5 euro, come detto."


def _con_voto(voto):
    esempio = carica_esempio("cerca_luoghi_ok")
    return esempio | {"risultati": [p | {"punteggio": voto} for p in esempio["risultati"]]}


@pytest.mark.parametrize("con, senza, tolta", [(0.50, 0.83, True), (0.70, 0.80, False), (0.80, 0.80, False)])
async def test_localita_mai_nominata_con_risultati_deboli(con, senza, tolta):
    """s02, seconda prova: con «Trieste» arrivava un passaggio di Opicina fuori tema; senza, Sequals (0,83)."""
    r, _ = await _turno("Quando è aperta la casa di Primo Carnera?", {"query": "x", "localita": "Trieste"},
                        [_con_voto(con), _con_voto(senza)])
    assert ("localita" not in r.strumenti[0].argomenti) is tolta

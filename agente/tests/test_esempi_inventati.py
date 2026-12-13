"""Esempi di luoghi inventati dopo una località non coperta (prove dal sistema vero, 2026-12-12).

Per «musei a Ronchi in Veneto» Qwen3 8B consigliava «(es. "Ronchi di Calazio")», un posto che non esiste.
"""
import json
from datetime import date

import pytest
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import RichiestaChat
from contratti_fvg.strumenti import errore_strumento

from agente_fvg.ciclo import esegui_turno, senza_esempi_inventati
from agente_fvg.modello import ChiamataRichiesta, RispostaModello
from tests.finti import ModelloFinto, StrumentiFinti


@pytest.mark.parametrize("testo, atteso", [
    ('Specifica una località del FVG (es. "Ronchi di Calazio"). Posso aiutarti?', "Specifica una località del FVG. Posso aiutarti?"),
    ('Indica una località (es. "Ronchi di Pertisa", "Cividale del Friuli", ecc.). Ciao', "Indica una località. Ciao"),
    ('Dimmi la zona (es. "Ronchi di Calabria" per la Calabria), e ti aiuto.', "Dimmi la zona, e ti aiuto."),
    ('In FVG (ad esempio «Ronchi di Calabria» in Veneto, ma è fuori), dimmi.', "In FVG, dimmi."),
    ("Una località (per esempio **Ronchi Alto**) va bene.", "Una località va bene."),
])
def test_esempio_inventato_tolto(testo, atteso):
    assert senza_esempi_inventati(testo, '{"errore": "localita_non_coperta"}', "musei a Ronchi in Veneto") == atteso


@pytest.mark.parametrize("testo", [
    'Forse intendevi un altro posto (es. "Moggio Udinese").',             # viene dagli strumenti
    'Non trovo la località (es. "Ronchi in Veneto").',                    # scritto dall'utente
    "Ronchi (Veneto) non è coperta.",
    "Riformula la domanda (es. con il nome del comune).",                 # nessun nome
])
def test_il_resto_non_cambia(testo):
    assert senza_esempi_inventati(testo, "Nomi simili: Moggio Udinese.", "musei a Ronchi in Veneto") == testo


@pytest.mark.anyio
@pytest.mark.parametrize("risultato, resta", [
    (errore_strumento("localita_non_coperta", "È fuori dal FVG. Non proporre località del FVG."), False),
    (carica_esempio("cerca_luoghi_ok"), True),  # solo dopo una località non coperta
])
async def test_nel_turno(risultato, resta):
    testo = 'Dimmi una località (es. "Ronchi di Calazio").'
    modello = ModelloFinto([
        RispostaModello(testo=None, chiamate=[ChiamataRichiesta("a", "cerca_luoghi", json.dumps({"query": "musei"}))]),
        RispostaModello(testo=testo, chiamate=[])])
    r = await esegui_turno(RichiestaChat(id_conversazione="c", messaggio="musei", cronologia=[]), modello,
                           StrumentiFinti({"cerca_luoghi": [risultato]}), 6, date(2026, 12, 12))
    assert ("Calazio" in r.risposta) is resta


# Secondo giro di prove (2026-12-12): il nome inventato compare anche senza virgolette e fuori dalle parentesi
@pytest.mark.parametrize("testo, atteso", [
    ("Non è coperta. Potresti riferirti a **Ronchi di Pertisa** (in provincia di Udine). Chiedimi pure.", "Non è coperta. Chiedimi pure."),
    ("Verifica il nome (es. Ronchi di Calabria, ma questa è in Calabria). La guida copre il FVG.", "Verifica il nome. La guida copre il FVG."),
    ("Non è coperta. Il FVG non include comuni come Ronchi di Calabria (Calabria) o altre località.", "Non è coperta."),
    ("Non è coperta.\n\nForse cerchi Ronchi dei Legionari?", "Non è coperta."),  # omonimo nostro: il RAG dice di non proporlo
    ("Forse cerchi Ronchi Alto?", "La località «Ronchi in Veneto» non è coperta: la guida riguarda solo il Friuli Venezia Giulia."),
])
def test_omonimo_inventato_tolto(testo, atteso):
    assert senza_esempi_inventati(testo, "{}", "musei a Ronchi in Veneto", "Ronchi in Veneto") == atteso


@pytest.mark.parametrize("testo", [
    "La località Ronchi in Veneto non è coperta. Ronchi è in Veneto.",
    "Ronchi non è in guida. Posso aiutarti con Udine, Trieste o Gorizia (es. musei).",
    "- **Ronchi in Veneto**: non coperta.\n- Prova un'altra località.",
])
def test_senza_omonimi_non_cambia(testo):
    assert senza_esempi_inventati(testo, "{}", "musei a Ronchi in Veneto", "Ronchi in Veneto") == testo


def test_omonimo_suggerito_dagli_strumenti_resta():
    testo = "Forse intendevi Moggio Udinese."
    assert senza_esempi_inventati(testo, "Nomi simili: Moggio Udinese.", "Moggio in Austria", "Moggio in Austria") == testo

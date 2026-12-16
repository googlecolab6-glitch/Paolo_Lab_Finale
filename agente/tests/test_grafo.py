"""Il turno è un grafo di LangGraph (2026-12-16): nodi, archi e gli stessi esiti del ciclo `for` di prima."""
import json
from datetime import date

import pytest
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import RichiestaChat
from langgraph.graph.state import CompiledStateGraph

from agente_fvg import ciclo, grafo
from agente_fvg.ciclo import RISPOSTA_LIMITE, esegui_turno
from agente_fvg.modello import ChiamataRichiesta, ModelloLento, RispostaModello
from tests.finti import ModelloFinto, StrumentiFinti

pytestmark = pytest.mark.anyio

OGGI = date(2026, 12, 3)


def _richiesta(messaggio="Cosa vedere a Cividale?"):
    return RichiestaChat(id_conversazione="c1", messaggio=messaggio, cronologia=[])


def _chiamata(id_, nome, argomenti):
    return RispostaModello(None, [ChiamataRichiesta(id_, nome, json.dumps(argomenti))])


def _testo(testo):
    return RispostaModello(testo, [])


def test_grafo_ha_i_nodi_e_gli_archi():
    g = grafo.GRAFO.get_graph()
    assert {"modello", "strumenti", "verifica", "limite"} <= set(g.nodes)
    archi = {(a.source, a.target) for a in g.edges}
    assert {("__start__", "modello"), ("__start__", "limite"), ("modello", "strumenti"), ("modello", "verifica"),
            ("strumenti", "modello"), ("strumenti", "limite"), ("verifica", "modello"), ("verifica", "limite"),
            ("verifica", "__end__"), ("limite", "__end__")} <= archi


def test_ciclo_usa_il_grafo_compilato():
    assert isinstance(grafo.GRAFO, CompiledStateGraph) and ciclo.grafo.GRAFO is grafo.GRAFO


async def test_strumento_poi_risposta():
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "musei", "localita": "Cividale del Friuli"}),
        _testo("Il Museo Archeologico Nazionale [F1]."),
    ])
    strumenti = StrumentiFinti({"cerca_luoghi": [carica_esempio("cerca_luoghi_ok")]})
    r = await esegui_turno(_richiesta(), modello, strumenti, 6, OGGI)
    assert r.errore is None and len(modello.chiamate_ricevute) == 2
    assert [s.nome for s in r.strumenti] == ["cerca_luoghi"] and r.fonti
    # il secondo giro vede la chiamata e il risultato del primo
    assert [m["role"] for m in modello.chiamate_ricevute[1]][-2:] == ["assistant", "tool"]


async def test_giri_finiti_risposta_limite():
    modello = ModelloFinto([_chiamata(str(i), "meteo", {"localita": "Udine"}) for i in range(3)])
    strumenti = StrumentiFinti({"meteo": [{"localita": "Udine", "previsione": "sole"}] * 3})
    r = await esegui_turno(_richiesta("Che tempo fa a Udine?"), modello, strumenti, 3, OGGI)
    assert r.risposta == RISPOSTA_LIMITE and len(modello.chiamate_ricevute) == 3 and len(r.strumenti) == 3


async def test_nessun_giro_risposta_limite():
    modello = ModelloFinto([])
    r = await esegui_turno(_richiesta(), modello, StrumentiFinti({}), 0, OGGI)
    assert r.risposta == RISPOSTA_LIMITE and modello.chiamate_ricevute == []


async def test_molti_giri_senza_limite_di_ricorsione():
    # Il limite di ricorsione di LangGraph non deve scattare prima di `max_iterazioni`.
    n = 30
    modello = ModelloFinto([_chiamata(str(i), "meteo", {"localita": "Udine"}) for i in range(n)])
    strumenti = StrumentiFinti({"meteo": [{"localita": "Udine", "previsione": "sole"}] * n})
    r = await esegui_turno(_richiesta("Che tempo fa a Udine?"), modello, strumenti, n, OGGI)
    assert r.risposta == RISPOSTA_LIMITE and len(modello.chiamate_ricevute) == n


async def test_limite_durante_la_revisione_vale_la_bozza():
    modello = ModelloFinto([_testo("Trieste è a 30 km."), _chiamata("d", "distanza", {"da": "Udine", "a": "Trieste"})])
    r = await esegui_turno(_richiesta("Quanto dista Trieste?"), modello, StrumentiFinti({"distanza": [{"km": 61}]}), 2, OGGI,
                           revisione_bozza=True)
    assert r.risposta != RISPOSTA_LIMITE and r.risposta.startswith("Trieste è a")


async def test_modello_lento_nel_nodo_non_avvolto():
    r = await esegui_turno(_richiesta(), ModelloFinto([ModelloLento("lento")]), StrumentiFinti({}), 6, OGGI)
    assert r.errore is not None and r.errore.codice == "modello_non_raggiungibile"
    assert r.errore.messaggio == ciclo.MESSAGGIO_MODELLO_LENTO

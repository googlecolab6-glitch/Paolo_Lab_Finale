"""Integrazione: ciclo dell'agente + client MCP + server MCP vero (in memoria), solo il modello è finto."""
import json
from datetime import date

import pytest
from contratti_fvg.modelli import RichiestaChat, RispostaChat
from mcp.shared.memory import create_connected_server_and_client_session

from agente_fvg.ciclo import esegui_turno
from agente_fvg.modello import ChiamataRichiesta, RispostaModello
from agente_fvg.strumenti_mcp import StrumentiMCP
from tests.finti import ModelloFinto


@pytest.mark.anyio
async def test_turno_completo_in_memoria(monkeypatch):
    # Il cerca_luoghi finto restituisce gli esempi del contratto 1: nessuna rete, nessun indice.
    monkeypatch.setenv("CERCA_LUOGHI_FINTO", "1")
    from strumenti_fvg.server import server

    modello = ModelloFinto([
        RispostaModello(None, [ChiamataRichiesta(
            "c1", "cerca_luoghi", json.dumps({"query": "musei", "localita": "Udine"}))]),
        RispostaModello("Vedi [F1]", []),
    ])
    richiesta = RichiestaChat(id_conversazione="t", messaggio="Che musei ci sono a Udine?", cronologia=[])

    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        risposta = await esegui_turno(richiesta, modello, StrumentiMCP(sessione), 6, date(2026, 12, 3))

    assert risposta.errore is None
    assert [(f.numero, f.documento) for f in risposta.fonti] == [(1, "Udine")]
    RispostaChat.model_validate(risposta.model_dump())  # conforme al contratto 2

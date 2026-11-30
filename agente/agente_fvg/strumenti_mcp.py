"""Client MCP lato agente: elenca gli strumenti del server e li chiama, sempre restituendo un dict."""
import json
from contextlib import asynccontextmanager
from typing import AsyncIterator, Protocol

import mcp.types as tipi
from contratti import CodiceErrore, errore
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


class Strumenti(Protocol):
    async def elenco(self) -> list[dict]:
        """Strumenti nel formato OpenAI {"type": "function", "function": {...}}."""

    async def chiama(self, nome: str, argomenti: dict) -> dict:
        """Esegue lo strumento. Gli errori dello strumento tornano come JSON d'errore unico; un guasto di
        trasporto verso il server MCP invece solleva, e lo gestisce il ciclo (ERRORE_INTERNO)."""


def converti_strumento(strumento: tipi.Tool) -> dict:
    """Da descrizione MCP a descrizione di funzione OpenAI (lo schema JSON è lo stesso)."""
    return {
        "type": "function",
        "function": {
            "name": strumento.name,
            "description": strumento.description or "",
            "parameters": strumento.inputSchema,
        },
    }


def interpreta_risultato(risultato: tipi.CallToolResult) -> dict:
    """Estrae il dict di risposta da un CallToolResult. Non solleva mai."""
    testi = [c.text for c in risultato.content if isinstance(c, tipi.TextContent)]
    if risultato.isError:
        # Tipicamente l'argomento obbligatorio mancante: lo valida FastMCP, non lo strumento.
        return errore(CodiceErrore.ARGOMENTI_NON_VALIDI, "\n".join(testi) or "Chiamata allo strumento rifiutata.")

    strutturato = risultato.structuredContent
    if isinstance(strutturato, dict):
        if "ok" in strutturato:
            return strutturato
        # Alcuni server avvolgono il valore di ritorno in {"result": ...}.
        interno = strutturato.get("result")
        if isinstance(interno, dict) and "ok" in interno:
            return interno

    if not testi:
        return errore(CodiceErrore.ERRORE_INTERNO, "Lo strumento non ha restituito alcun contenuto testuale.")
    try:
        dati = json.loads(testi[0])
    except json.JSONDecodeError:
        return errore(CodiceErrore.ERRORE_INTERNO, "La risposta dello strumento non è JSON valido.")
    if not isinstance(dati, dict):
        return errore(CodiceErrore.ERRORE_INTERNO, "La risposta dello strumento non è un oggetto JSON.")
    return dati


class StrumentiMCP:
    """Strumenti raggiunti tramite una ClientSession MCP già inizializzata."""

    def __init__(self, sessione: ClientSession):
        self._sessione = sessione

    async def elenco(self) -> list[dict]:
        risposta = await self._sessione.list_tools()
        return [converti_strumento(t) for t in risposta.tools]

    async def chiama(self, nome: str, argomenti: dict) -> dict:
        risultato = await self._sessione.call_tool(nome, argomenti)
        return interpreta_risultato(risultato)


@asynccontextmanager
async def apri_strumenti_mcp(url: str) -> AsyncIterator[StrumentiMCP]:
    """Si connette al server MCP via HTTP e restituisce gli strumenti; chiude tutto all'uscita."""
    async with streamablehttp_client(url) as (lettura, scrittura, _):
        async with ClientSession(lettura, scrittura) as sessione:
            await sessione.initialize()
            yield StrumentiMCP(sessione)

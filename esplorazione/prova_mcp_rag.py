"""Prova sul vero di `cerca_luoghi` attraverso il server MCP (client MCP in memoria), senza LLM.

Uso, dalla cartella del progetto (lenta: carica bge-m3):
    PYTHONIOENCODING=utf-8 .venv/Scripts/python esplorazione/prova_mcp_rag.py

Usa l'indice pronto in `rag/indice/` e un Qdrant incorporato in una cartella temporanea.
"""
import asyncio
import json
import os
import sys
import tempfile
import time
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.stdout.reconfigure(encoding="utf-8")


def _json(risultato) -> dict:
    return json.loads(risultato.content[0].text)


def _riassunto(r: dict) -> str:
    if "errore" in r:
        return f"ERRORE {r['errore']}: {r['messaggio']}"
    return "; ".join(f"{p['id']} [{p['localita']}]" for p in r["risultati"])


async def main(cartella_qdrant: str) -> None:
    from mcp.shared.memory import create_connected_server_and_client_session
    from strumenti_fvg.rag import motore_rag
    from strumenti_fvg.server import server

    motore = motore_rag()
    motore.avvia()
    async with create_connected_server_and_client_session(server._mcp_server) as sessione:
        r = _json(await sessione.call_tool("cerca_luoghi", {"query": "tempietto longobardo"}))
        print("subito dopo l'avvio:", motore.stato(), "->", _riassunto(r)[:120])
        inizio = time.time()
        while motore.stato() == "in_preparazione":
            await asyncio.sleep(1)
        print(f"stato: {motore.stato()} dopo {time.time() - inizio:.0f} s")

        r = _json(await sessione.call_tool("cerca_luoghi", {"query": "tempietto longobardo"}))
        print("\n1. tempietto longobardo:", _riassunto(r))
        r = _json(await sessione.call_tool("cerca_luoghi", {"query": "musei", "localita": "Udine"}))
        print("\n2. musei @Udine:", _riassunto(r))
        print("   localita:", sorted({p["localita"] for p in r["risultati"]}))
        r = _json(await sessione.call_tool("cerca_luoghi", {"query": "spiaggia", "localita": "Bibione"}))
        print("\n3. spiaggia @Bibione:", _riassunto(r))


if __name__ == "__main__":
    os.environ["CERCA_LUOGHI_FINTO"] = "0"
    os.environ["RAG_CARTELLA_DATI"] = str(RADICE / "rag" / "indice")
    os.environ.setdefault("RAG_CARTELLA_MODELLI", r"C:\Users\EliaMezzasalma\modelli_hf")
    # Qdrant incorporato resta aperto fino all'uscita: su Windows la cartella non si cancella subito.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporanea:
        os.environ["RAG_QDRANT_PERCORSO"] = str(Path(temporanea) / "qdrant")
        asyncio.run(main(temporanea))

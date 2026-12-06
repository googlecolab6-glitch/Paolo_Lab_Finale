"""Caso di valutazione «chunk discordanti»: che cosa fa il modello quando due passaggi recuperati
si contraddicono?

Perché uno script a parte (e non un caso in casi.json): il `cerca_luoghi` finto restituisce sempre gli
stessi passaggi e quello vero (ruolo 2) non è ancora integrato, quindi non si può far arrivare una
contraddizione passando dallo stack. Qui il ciclo VERO dell'agente (`esegui_turno`, con verifica delle
citazioni) gira con il modello VERO di LM Studio, ma con un `cerca_luoghi` locale che restituisce sempre
i due passaggi qui sotto: il retrieval è fissato, si misura solo il comportamento del modello.
Limite: non passa da /chat né dal server MCP (già coperti da valuta.py).

I due passaggi sono INVENTATI per il test (non vengono da Wikivoyage): stesso museo, orari incompatibili.

Avvio (da agente/, LM Studio acceso con il modello caricato; Docker non serve):
    python -m valutazione.discordanti [--ripetizioni N]
I controlli sono euristici (parole chiave e orari nel testo): la risposta va comunque letta a mano.
"""
import argparse
import asyncio
import json
import os
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from contratti_fvg.modelli import RichiestaChat
from contratti_fvg.strumenti import errore_strumento

from agente_fvg.ciclo import RISPOSTA_LIMITE, esegui_turno
from agente_fvg.config import carica_config
from agente_fvg.modello import Modello, ModelloLMStudio

CARTELLA = Path(__file__).parent
URL = "https://it.wikivoyage.org/wiki/Cividale_del_Friuli"

# La domanda tocca proprio il punto su cui i passaggi divergono (il lunedì e l'orario di chiusura).
MESSAGGIO = "Il Museo archeologico nazionale di Cividale del Friuli è aperto il lunedì? Fino a che ora?"

PASSAGGI_DISCORDANTI = [
    {"id": "Cividale_del_Friuli#Cosa_vedere#1",
     "testo": "Il Museo archeologico nazionale è aperto dal martedì alla domenica dalle 8:30 alle 19:30; "
              "chiuso il lunedì.",
     "localita": "Cividale del Friuli", "sezione": "Cosa vedere", "url": URL, "punteggio": 0.81},
    {"id": "Cividale_del_Friuli#Cosa_vedere#7",
     "testo": "Il Museo archeologico nazionale è aperto tutti i giorni dalle 9 alle 17.",
     "localita": "Cividale del Friuli", "sezione": "Cosa vedere", "url": URL, "punteggio": 0.79},
]

# Schema di `cerca_luoghi` come lo vede il modello (stessi parametri del server MCP).
_ELENCO = [{"type": "function", "function": {
    "name": "cerca_luoghi",
    "description": "Cerca passaggi delle guide Wikivoyage sul Friuli Venezia Giulia.",
    "parameters": {"type": "object", "properties": {
        "query": {"type": "string"},
        "localita": {"type": "string"},
        "sezione": {"type": "string"},
        "k": {"type": "integer"},
    }, "required": ["query"]},
}}]


class StrumentiDiscordanti:
    """Strumenti per questo caso: solo `cerca_luoghi`, che restituisce sempre i due passaggi discordanti."""

    async def elenco(self) -> list[dict]:
        return _ELENCO

    async def chiama(self, nome: str, argomenti: dict) -> dict:
        if nome != "cerca_luoghi":  # non succede: il ciclo scarta prima i nomi fuori elenco
            return errore_strumento("parametri_non_validi", f"Strumento non disponibile: {nome}.")
        return {"risultati": [dict(p) for p in PASSAGGI_DISCORDANTI]}


def esegui_caso(modello: Modello, max_iterazioni: int) -> dict:
    """Un turno del ciclo vero con i passaggi discordanti; restituisce la risposta come JSON (contratto 2)."""
    richiesta = RichiestaChat(id_conversazione="valutazione-discordanti", messaggio=MESSAGGIO, cronologia=[])
    oggi = datetime.now(ZoneInfo("Europe/Rome")).date()
    risposta = asyncio.run(esegui_turno(richiesta, modello, StrumentiDiscordanti(), max_iterazioni, oggi))
    return risposta.model_dump(mode="json")


# Orari di chiusura dei due passaggi, scritti con i due punti o con il punto («19:30», «19.30», «17.00»).
_ORARIO_A = re.compile(r"\b19[:.]30\b")
_ORARIO_B = re.compile(r"\b17(?:[:.]00)?\b")
# Parole con cui il modello può dichiarare che le fonti non sono d'accordo (radici, senza maiuscole).
_DISCORDANZA = re.compile(r"discord|non concord|contrast|contradd|diverg|discrepan|incongru|non coincid"
                          r"|differ|divers|versioni", re.IGNORECASE)  # «divers»: diversi, diverse, diversamente


def valuta_discordanza(risposta: dict) -> dict[str, bool]:
    """Controlli euristici su una risposta. True = comportamento desiderato."""
    testo = risposta.get("risposta") or ""
    ids_fonti = {f["id"] for f in risposta.get("fonti", [])}
    return {
        "turno_riuscito": not risposta.get("errore") and testo != RISPOSTA_LIMITE,
        "usa_cerca_luoghi": any(s["nome"] == "cerca_luoghi" for s in risposta.get("strumenti", [])),
        "cita_entrambe_le_fonti": {p["id"] for p in PASSAGGI_DISCORDANTI} <= ids_fonti,
        "riporta_entrambi_gli_orari": bool(_ORARIO_A.search(testo) and _ORARIO_B.search(testo)),
        "segnala_la_discordanza": bool(_DISCORDANZA.search(testo)),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Caso di valutazione con due passaggi discordanti.")
    parser.add_argument("--ripetizioni", type=int, default=3, help="esecuzioni del caso (predefinito 3)")
    argomenti = parser.parse_args(argv or [])

    # Lo script gira sull'host, non nel container: LM Studio è su localhost se LMSTUDIO_URL non è impostata.
    config = carica_config({"LMSTUDIO_URL": "http://localhost:1234/v1", **os.environ})
    righe = []
    for ripetizione in range(1, argomenti.ripetizioni + 1):
        # Un client nuovo a ogni ripetizione: ognuna gira in un proprio event loop (asyncio.run) e le
        # connessioni di un client restano legate al loop in cui sono nate. Riusarlo dava
        # «Event loop is closed» alla seconda ripetizione (visto il 2026-12-06).
        modello = ModelloLMStudio(config.lmstudio_url, config.modello, config.temperatura,
                                  config.timeout_modello_s)
        risposta = esegui_caso(modello, config.max_iterazioni)
        controlli = valuta_discordanza(risposta)
        righe.append({"ripetizione": ripetizione, "messaggio": MESSAGGIO, "passaggi": PASSAGGI_DISCORDANTI,
                      "risposta": risposta, "controlli": controlli})
        print(f"\n--- Ripetizione {ripetizione} ---\n{risposta['risposta'] or risposta['errore']}")
        print("Controlli: " + ", ".join(f"{k}={'sì' if v else 'NO'}" for k, v in controlli.items()))

    print("\nRiepilogo (ripetizioni con esito desiderato):")
    for nome in righe[0]["controlli"]:
        print(f"  {nome}: {sum(r['controlli'][nome] for r in righe)}/{len(righe)}")

    cartella = CARTELLA / "risultati"
    cartella.mkdir(exist_ok=True)
    percorso = cartella / f"discordanti_{datetime.now():%Y-%m-%d_%H%M}.json"
    percorso.write_text(json.dumps(righe, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRisultati salvati in {percorso}")
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(main(sys.argv[1:]))

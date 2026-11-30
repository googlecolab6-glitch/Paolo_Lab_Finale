"""Valutazione end-to-end: manda i casi di casi.json all'agente reale e controlla gli esiti oggettivi.

Avvio (da agente/, con agente e LM Studio attivi):  python -m valutazione.valuta
Il giudizio sul contenuto (rifiuto motivato, chiarimento, assenza dichiarata) resta manuale:
qui si controllano solo strumenti usati, presenza delle fonti ed esito `ok`.
"""
import json
import os
from datetime import datetime
from pathlib import Path

import httpx

CARTELLA = Path(__file__).parent
TIPOLOGIE_A_MANO = {4, 6, 7}  # il contenuto della risposta va letto da una persona


def valuta_caso(caso: dict, risposta: dict) -> dict:
    """Controlli oggettivi su una risposta; ogni controllo fallito aggiunge una riga a `dettagli`."""
    dettagli = []
    usati = {s["nome"] for s in risposta.get("strumenti", [])}

    if not risposta.get("ok"):
        dettagli.append("La risposta ha ok=false (errore dell'agente).")
    for nome in caso["strumenti_attesi"]:
        if nome not in usati:
            dettagli.append(f"Strumento atteso non usato: {nome}.")
    if caso["fonti_attese"] and not risposta.get("fonti"):
        dettagli.append("Fonti attese ma l'elenco delle fonti è vuoto.")
    if caso["nessuno_strumento"] and usati:
        dettagli.append("Nessuno strumento previsto, ma sono stati usati: " + ", ".join(sorted(usati)) + ".")

    return {
        "id": caso["id"],
        "controlli_superati": not dettagli,
        "dettagli": dettagli,
        "da_valutare_a_mano": caso["tipologia"] in TIPOLOGIE_A_MANO,
    }


def _stampa_tabella(righe: list[dict]) -> None:
    intestazione = ["id", "tip", "ok", "strumenti usati", "controlli", "a mano"]
    tabella = [intestazione]
    for r in righe:
        risp = r["risposta"]
        usati = ", ".join(s["nome"] for s in risp.get("strumenti", [])) or "-"
        tabella.append([
            r["caso"]["id"], str(r["caso"]["tipologia"]),
            "si" if risp.get("ok") else "no", usati,
            "superati" if r["valutazione"]["controlli_superati"] else "FALLITI",
            "si" if r["valutazione"]["da_valutare_a_mano"] else "no",
        ])
    larghezze = [max(len(riga[i]) for riga in tabella) for i in range(len(intestazione))]
    for riga in tabella:
        print("  ".join(cella.ljust(larghezze[i]) for i, cella in enumerate(riga)))


def main() -> int:
    url = os.environ.get("URL_AGENTE", "http://localhost:8000").rstrip("/")
    casi = json.loads((CARTELLA / "casi.json").read_text(encoding="utf-8"))
    righe = []
    for caso in casi:
        try:
            # Timeout largo: un modello locale su CPU può impiegare minuti per più giri di strumenti.
            r = httpx.post(f"{url}/chat", json={"messaggio": caso["messaggio"]}, timeout=300)
            r.raise_for_status()
            risposta = r.json()
        except (httpx.HTTPError, ValueError) as e:
            # Un caso che fallisce non ferma gli altri: lo registriamo come errore.
            risposta = {"ok": False, "risposta": "", "fonti": [], "strumenti": [], "arresto": None,
                        "errore": {"codice": "RICHIESTA_FALLITA", "messaggio": str(e) or type(e).__name__}}
        righe.append({"caso": caso, "risposta": risposta, "valutazione": valuta_caso(caso, risposta)})

    cartella = CARTELLA / "risultati"
    cartella.mkdir(exist_ok=True)
    percorso = cartella / f"{datetime.now():%Y-%m-%d_%H%M}.json"
    percorso.write_text(json.dumps(righe, ensure_ascii=False, indent=2), encoding="utf-8")
    _stampa_tabella(righe)
    print(f"\nRisultati salvati in {percorso}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

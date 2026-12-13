"""Valutazione end-to-end: manda i casi di casi.json all'agente reale e controlla gli esiti oggettivi.

Avvio (da agente/, con agente e LM Studio attivi):  python -m valutazione.valuta [--ripetizioni N]
Il giudizio sul contenuto (rifiuto motivato, chiarimento, assenza dichiarata) resta manuale:
qui si controllano solo strumenti usati, presenza delle fonti, assenza di `errore` e del limite di iterazioni.
Il modello non è deterministico: con --ripetizioni N ogni caso gira N volte e il riepilogo dà,
per caso, quante esecuzioni hanno superato i controlli (es. 2/3).
"""
import argparse
import json
import os
import re
from datetime import datetime
from pathlib import Path

import httpx
from agente_fvg.ciclo import RISPOSTA_LIMITE
from agente_fvg.distanze import NOTA_DISTANZA_RIMOSSA

CARTELLA = Path(__file__).parent
TIPOLOGIE_A_MANO = {4, 5, 6, 7}  # il contenuto della risposta va letto da una persona


def valuta_caso(caso: dict, risposta: dict) -> dict:
    """Controlli oggettivi su una risposta; ogni controllo fallito aggiunge una riga a `dettagli`."""
    dettagli = []
    usati = {s["nome"] for s in risposta.get("strumenti", [])}

    if risposta.get("errore"):
        dettagli.append(f"Turno fallito: errore {risposta['errore'].get('codice')}.")
    # Il contratto 2 non ha un campo `arresto`: la risposta al limite si riconosce dal testo fisso.
    if risposta.get("risposta") == RISPOSTA_LIMITE:
        dettagli.append("Raggiunto il limite di iterazioni (risposta controllata).")
    for nome in caso["strumenti_attesi"]:
        if nome not in usati:
            dettagli.append(f"Strumento atteso non usato: {nome}.")
    if caso["fonti_attese"] and not risposta.get("fonti"):
        dettagli.append("Fonti attese ma l'elenco delle fonti è vuoto.")
    if caso["nessuno_strumento"] and usati:
        dettagli.append("Nessuno strumento previsto, ma sono stati usati: " + ", ".join(sorted(usati)) + ".")
    # La verifica delle distanze dell'agente lascia questa nota quando il modello ha inventato dei km.
    if NOTA_DISTANZA_RIMOSSA in (risposta.get("risposta") or ""):
        dettagli.append("Il modello ha scritto una distanza inventata (rimossa dalla verifica delle distanze).")

    # Un tester ha scambiato i km in linea d'aria per km su strada: se `distanza` è riuscita, la risposta deve dirlo.
    distanza_riuscita = any(s["nome"] == "distanza" and s.get("esito") == "ok"
                            for s in risposta.get("strumenti", []))
    if distanza_riuscita and not re.search(r"linea d['’]aria", (risposta.get("risposta") or "").lower()):
        dettagli.append("Distanza data senza la dicitura «in linea d'aria».")

    return {
        "id": caso["id"],
        "controlli_superati": not dettagli,
        "dettagli": dettagli,
        "da_valutare_a_mano": caso["tipologia"] in TIPOLOGIE_A_MANO,
    }


def riepilogo(righe: list[dict]) -> dict[str, tuple[int, int]]:
    """Per ogni caso: (esecuzioni che hanno superato i controlli, esecuzioni totali)."""
    conteggi: dict[str, tuple[int, int]] = {}
    for r in righe:
        superati, totale = conteggi.get(r["caso"]["id"], (0, 0))
        conteggi[r["caso"]["id"]] = (superati + r["valutazione"]["controlli_superati"], totale + 1)
    return conteggi


def _stampa_tabella(righe: list[dict]) -> None:
    intestazione = ["id", "rip", "tip", "errore", "strumenti usati", "controlli", "a mano"]
    tabella = [intestazione]
    for r in righe:
        risp = r["risposta"]
        usati = ", ".join(s["nome"] for s in risp.get("strumenti", [])) or "-"
        tabella.append([
            r["caso"]["id"], str(r["ripetizione"]), str(r["caso"]["tipologia"]),
            (risp.get("errore") or {}).get("codice") or "-", usati,
            "superati" if r["valutazione"]["controlli_superati"] else "FALLITI",
            "si" if r["valutazione"]["da_valutare_a_mano"] else "no",
        ])
    larghezze = [max(len(riga[i]) for riga in tabella) for i in range(len(intestazione))]
    for riga in tabella:
        print("  ".join(cella.ljust(larghezze[i]) for i, cella in enumerate(riga)))


def chiedi_all_agente(client: httpx.Client, url: str, caso: dict) -> dict:
    """POST /chat per un caso. Qualunque problema diventa una risposta d'errore: la run continua."""
    corpo = {"id_conversazione": f"valutazione-{caso['id']}", "messaggio": caso["messaggio"], "cronologia": []}
    try:
        r = client.post(f"{url}/chat", json=corpo)
        r.raise_for_status()
        risposta = r.json()
        if not isinstance(risposta, dict):
            raise ValueError("la risposta non è un oggetto JSON")
    except (httpx.HTTPError, ValueError) as e:
        # Stessa forma di un turno fallito del contratto 2, con un codice solo della valutazione.
        return {"risposta": "", "fonti": [], "strumenti": [], "citazioni_scartate": [],
                "errore": {"codice": "richiesta_fallita", "messaggio": str(e) or type(e).__name__}}
    return risposta


def _leggi_argomenti(argv: list[str]) -> argparse.Namespace:
    def intero_positivo(testo: str) -> int:
        n = int(testo)
        if n < 1:
            raise argparse.ArgumentTypeError("deve essere almeno 1")
        return n

    parser = argparse.ArgumentParser(description="Valutazione end-to-end dell'agente.")
    parser.add_argument("--ripetizioni", type=intero_positivo, default=1,
                        help="quante volte eseguire ogni caso (predefinito 1)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    # argv=None vale «nessun argomento» (non sys.argv): così main() si può chiamare dai test.
    argomenti = _leggi_argomenti(argv or [])
    print("ATTENZIONE: con il cerca_luoghi finto (CERCA_LUOGHI_FINTO=1) i risultati coprono solo Cividale "
          "del Friuli e Udine; il caso T4 (Venzone, «nessuna evidenza») verifica allora il percorso "
          "«località fuori corpus», non quello «nessun risultato».")
    url = os.environ.get("URL_AGENTE", "http://localhost:8001").rstrip("/")
    # Un turno può fare fino a MAX_ITERAZIONI chiamate da TIMEOUT_MODELLO_S: il tetto per caso è molto largo.
    timeout_s = float(os.environ.get("TIMEOUT_VALUTAZIONE_S", "3600"))
    casi = json.loads((CARTELLA / "casi.json").read_text(encoding="utf-8"))
    righe = []
    for caso in casi:
        for ripetizione in range(1, argomenti.ripetizioni + 1):
            with httpx.Client(timeout=timeout_s) as client:
                risposta = chiedi_all_agente(client, url, caso)
            righe.append({"caso": caso, "ripetizione": ripetizione, "risposta": risposta,
                          "valutazione": valuta_caso(caso, risposta)})

    cartella = CARTELLA / "risultati"
    cartella.mkdir(exist_ok=True)
    percorso = cartella / f"{datetime.now():%Y-%m-%d_%H%M}.json"
    percorso.write_text(json.dumps(righe, ensure_ascii=False, indent=2), encoding="utf-8")
    _stampa_tabella(righe)
    if argomenti.ripetizioni > 1:
        print("\nControlli superati per caso:")
        for id_caso, (superati, totale) in riepilogo(righe).items():
            print(f"  {id_caso}: {superati}/{totale}")
    print(f"\nRisultati salvati in {percorso}")
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(main(sys.argv[1:]))

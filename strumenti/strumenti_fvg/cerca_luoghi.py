"""Strumento `cerca_luoghi`: versione finta conforme al contratto 1 oppure modulo RAG vero.

Il finto (`CERCA_LUOGHI_FINTO` vero, predefinito) lavora sui passaggi dell'esempio
`cerca_luoghi_ok`; altrimenti `cerca_luoghi` passa dal modulo RAG vero (ruolo 2, vedi `rag.py`).
"""
import os

from contratti_fvg.esempi import carica_esempio
from contratti_fvg.strumenti import errore_strumento
from strumenti_fvg.rag import motore_rag

K_PREDEFINITO = 5
K_MASSIMO = 20  # come nel cerca_luoghi del ruolo 2


def _normalizza(testo: str) -> str:
    """Confronto senza distinzione di maiuscole e senza spazi ai bordi."""
    return testo.strip().casefold()


def cerca_luoghi_finto(
    query: str,
    localita: str | None = None,
    sezione: str | None = None,
    k: int = K_PREDEFINITO,
) -> dict:
    # La query è ignorata: il finto non fa ricerca semantica.
    if not 1 <= k <= K_MASSIMO:
        # Con k >= 1 `risultati` ha sempre almeno un elemento (contratto 1).
        return errore_strumento("parametri_non_validi",
                                f"Il parametro «k» deve essere tra 1 e {K_MASSIMO} (ricevuto {k}).")

    passaggi = carica_esempio("cerca_luoghi_ok")["risultati"]

    # Ordine dei controlli: località, poi sezione, poi filtro vuoto.
    if localita is not None:
        localita_disponibili = sorted({p["localita"] for p in passaggi})
        if _normalizza(localita) not in {_normalizza(n) for n in localita_disponibili}:
            return errore_strumento(
                "localita_non_coperta",
                f"La località «{localita}» non è presente nei documenti.",
                localita_disponibili,
            )
    if sezione is not None:
        sezioni_disponibili = sorted({p["sezione"] for p in passaggi})
        if _normalizza(sezione) not in {_normalizza(n) for n in sezioni_disponibili}:
            return errore_strumento(
                "sezione_non_valida",
                f"La sezione «{sezione}» non esiste.",
                sezioni_disponibili,
            )

    scelti = [
        p for p in passaggi
        if (localita is None or _normalizza(p["localita"]) == _normalizza(localita))
        and (sezione is None or _normalizza(p["sezione"]) == _normalizza(sezione))
    ]
    if not scelti:
        dove = f" di {localita.strip()}" if localita is not None else ""
        quale = f" nella sezione «{sezione.strip()}»" if sezione is not None else ""
        return errore_strumento(
            "nessun_risultato",
            f"Nessun passaggio trovato per «{query}»{quale}{dove}.",
        )
    # Gli esempi sono già ordinati per punteggio decrescente.
    return {"risultati": scelti[:k]}


def cerca_luoghi(
    query: str,
    localita: str | None = None,
    sezione: str | None = None,
    k: int | None = None,
) -> dict:
    # Letta a ogni chiamata (non all'import), così i test possono cambiarla.
    # Stessi valori accettati dall'agente per i suoi interruttori (AGENTE_FINTO).
    if os.environ.get("CERCA_LUOGHI_FINTO", "1").strip().lower() in ("1", "true", "si"):
        return cerca_luoghi_finto(query, localita, sezione, K_PREDEFINITO if k is None else k)
    # `k=None`: il numero di passaggi lo sceglie il RAG.
    return motore_rag().cerca(query, localita, sezione, k)

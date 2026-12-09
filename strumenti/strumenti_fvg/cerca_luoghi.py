"""Strumento `cerca_luoghi`: per ora una versione finta conforme al contratto 1.

Il finto lavora sui passaggi dell'esempio `cerca_luoghi_ok`; il modulo RAG vero
(ruolo 2) lo sostituirà al punto di integrazione in `cerca_luoghi`.
"""
import os

from contratti_fvg.esempi import carica_esempio
from contratti_fvg.strumenti import errore_strumento

K_MASSIMO = 20  # come nel cerca_luoghi del ruolo 2
# Senza `k` il RAG vero sceglie da solo quanti passaggi dare (1 o 3, spec §13 del ruolo 2). Il finto non
# fa ricerca semantica e non può scegliere: restituisce tutti i passaggi che passano i filtri, fino a 5.
K_FINTO_SE_ASSENTE = 5


def _normalizza(testo: str) -> str:
    """Confronto senza distinzione di maiuscole e senza spazi ai bordi."""
    return testo.strip().casefold()


def cerca_luoghi_finto(
    query: str,
    localita: str | None = None,
    sezione: str | None = None,
    k: int | None = None,
) -> dict:
    # La query è ignorata (il finto non fa ricerca semantica), ma vuota è un errore come nel RAG vero.
    if not query.strip():
        return errore_strumento("parametri_non_validi", "Il parametro «query» è vuoto.")
    if k is not None and not 1 <= k <= K_MASSIMO:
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
    return {"risultati": scelti[:k or K_FINTO_SE_ASSENTE]}


def cerca_luoghi(
    query: str,
    localita: str | None = None,
    sezione: str | None = None,
    k: int | None = None,
) -> dict:
    # Letta a ogni chiamata (non all'import), così i test possono cambiarla.
    # Stessi valori accettati dall'agente per i suoi interruttori (AGENTE_FINTO).
    if os.environ.get("CERCA_LUOGHI_FINTO", "1").strip().lower() in ("1", "true", "si"):
        return cerca_luoghi_finto(query, localita, sezione, k)
    # Segnaposto: qui si innesta il modulo RAG vero (integrazione col ruolo 2).
    return errore_strumento("errore_interno", "Modulo RAG non ancora integrato.")

"""Strumento `cerca_luoghi`: per ora una versione finta conforme al contratto 1.

Il finto lavora sui passaggi dell'esempio `cerca_luoghi_ok`; il modulo RAG vero
(ruolo 2) lo sostituirà al punto di integrazione in `cerca_luoghi`.
"""
import os

from contratti import CodiceErrore, carica_esempio, errore

K_PREDEFINITO = 5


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
    if k < 1:
        # Garantisce che `risultati` abbia sempre almeno un elemento (contratto 1).
        return errore(CodiceErrore.ARGOMENTI_NON_VALIDI, "Il parametro «k» deve essere almeno 1.", k=k)

    passaggi = carica_esempio("cerca_luoghi_ok")["risultati"]

    # Ordine dei controlli: località, poi sezione, poi filtro vuoto.
    if localita is not None:
        localita_disponibili = sorted({p["localita"] for p in passaggi})
        if _normalizza(localita) not in {_normalizza(n) for n in localita_disponibili}:
            return errore(
                CodiceErrore.LOCALITA_NON_NEL_CORPUS,
                f"La località «{localita}» non è presente nei documenti.",
                localita_disponibili=localita_disponibili,
            )
    if sezione is not None:
        sezioni_disponibili = sorted({p["sezione"] for p in passaggi})
        if _normalizza(sezione) not in {_normalizza(n) for n in sezioni_disponibili}:
            return errore(
                CodiceErrore.SEZIONE_NON_VALIDA,
                f"La sezione «{sezione}» non esiste.",
                sezioni_disponibili=sezioni_disponibili,
            )

    scelti = [
        p for p in passaggi
        if (localita is None or _normalizza(p["localita"]) == _normalizza(localita))
        and (sezione is None or _normalizza(p["sezione"]) == _normalizza(sezione))
    ]
    if not scelti:
        dove = f" di {localita.strip()}" if localita is not None else ""
        quale = f" nella sezione «{sezione.strip()}»" if sezione is not None else ""
        return errore(
            CodiceErrore.NESSUN_RISULTATO,
            f"Nessun passaggio trovato per «{query}»{quale}{dove}.",
        )
    # Gli esempi sono già ordinati per punteggio decrescente.
    return {"ok": True, "risultati": scelti[:k]}


def cerca_luoghi(
    query: str,
    localita: str | None = None,
    sezione: str | None = None,
    k: int = K_PREDEFINITO,
) -> dict:
    # Letta a ogni chiamata (non all'import), così i test possono cambiarla.
    # Stessi valori accettati dall'agente per i suoi interruttori (AGENTE_FINTO).
    if os.environ.get("CERCA_LUOGHI_FINTO", "1").strip().lower() in ("1", "true", "si"):
        return cerca_luoghi_finto(query, localita, sezione, k)
    # Segnaposto: qui si innesta il modulo RAG vero (integrazione col ruolo 2).
    return errore(CodiceErrore.ERRORE_INTERNO, "Modulo RAG non ancora integrato.")

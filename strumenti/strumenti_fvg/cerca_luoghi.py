"""Strumento `cerca_luoghi`: versione finta conforme al contratto 1 oppure modulo RAG vero.

Il finto (`CERCA_LUOGHI_FINTO` vero, predefinito) lavora sui passaggi dell'esempio
`cerca_luoghi_ok`; altrimenti `cerca_luoghi` passa dal modulo RAG vero (ruolo 2, vedi `rag.py`).

Il finto imita il vero (Task 10.8): sezione come preferenza (`sezione_ignorata`), nome della regione come
`localita` = nessun filtro (`localita_ignorata`), `nota`. Differenze volute: non conosce i luoghi esterni,
quindi l'invito a riprovare senza «localita» c'è in ogni `localita_non_coperta` (anche per Milano o "Ronchi
in Veneto"; il vero lo toglie per i nomi fuori dal FVG, `rag_fvg.domanda.fuori_dal_fvg`, e dice "è un comune del
Friuli Venezia Giulia che la guida non descrive" per i comuni senza pagina, che il finto non conosce); non corregge i refusi del nome della regione. La query è
ignorata, tranne un innesco per i test: se contiene «nessun risultato» la ricerca non trova nulla e la risposta
è `nessun_risultato` (con «riprova senza «localita»» se c'è il filtro, come nel vero).
"""
import os
import re

from contratti_fvg.esempi import carica_esempio
from contratti_fvg.strumenti import errore_strumento
from strumenti_fvg.rag import motore_rag

K_PREDEFINITO = 5
K_MASSIMO = 20  # come nel cerca_luoghi del ruolo 2
# Task 10.8: come nel RAG vero (rag_fvg.ricerca.NOMI_REGIONE), il nome della regione come «localita» non filtra.
NOMI_REGIONE = {"friuli venezia giulia", "friuli venezia", "fvg", "f v g", "friuli vg", "friuli v g"}
RIPROVA_SENZA = (" Se è il nome di un luogo (museo, monumento, locale) e non di un paese, "
                 "ripeti la ricerca senza «localita» con il nome nella «query».")


def _normalizza(testo: str) -> str:
    """Confronto senza distinzione di maiuscole e senza spazi ai bordi."""
    return testo.strip().casefold()


def _e_la_regione(localita: str) -> bool:
    k = re.sub(r"^regione (?:autonoma )?", "", re.sub(r"[^a-z0-9]+", " ", _normalizza(localita)).strip())
    return k in NOMI_REGIONE


def cerca_luoghi_finto(
    query: str,
    localita: str | None = None,
    sezione: str | None = None,
    k: int = K_PREDEFINITO,
) -> dict:
    # La query è ignorata (il finto non fa ricerca semantica), tranne l'innesco «nessun risultato» del docstring.
    if not 1 <= k <= K_MASSIMO:
        # Con k >= 1 `risultati` ha sempre almeno un elemento (contratto 1).
        return errore_strumento("parametri_non_validi",
                                f"Il parametro «k» deve essere tra 1 e {K_MASSIMO} (ricevuto {k}).")

    passaggi = carica_esempio("cerca_luoghi_ok")["risultati"]

    # Ordine dei controlli: regione, località, poi sezione (una preferenza, come nel RAG vero dal Task 10.8), poi filtro vuoto.
    segnalati: dict[str, str] = {}
    note: list[str] = []
    if localita is not None and _e_la_regione(localita):
        segnalati["localita_ignorata"] = localita
        note.append(f"«{localita}» è tutta la regione della guida: ho cercato in tutte le località.")
        localita = None
    if localita is not None:
        localita_disponibili = sorted({p["localita"] for p in passaggi})
        if _normalizza(localita) not in {_normalizza(n) for n in localita_disponibili}:
            return errore_strumento(
                "localita_non_coperta",
                f"La località «{localita}» non è presente nei documenti.{RIPROVA_SENZA}",
                localita_disponibili,
            )
    def scegli(sezione_voluta: str | None) -> list[dict]:
        if "nessun risultato" in _normalizza(query):
            return []
        return [
            p for p in passaggi
            if (localita is None or _normalizza(p["localita"]) == _normalizza(localita))
            and (sezione_voluta is None or _normalizza(p["sezione"]) == _normalizza(sezione_voluta))
        ]

    # Come nel vero: una sezione che non esiste si segnala sempre; una che esiste ma non dà passaggi solo se senza sezione ce ne sono.
    esiste = sezione is None or _normalizza(sezione) in {_normalizza(p["sezione"]) for p in passaggi}
    if not esiste:
        segnalati["sezione_ignorata"] = sezione
        note.append(f"La sezione «{sezione}» non esiste: ho cercato in tutte le sezioni.")
    scelti = scegli(sezione if esiste else None)
    if sezione is not None and esiste and not scelti:
        scelti = scegli(None)
        if scelti:
            segnalati["sezione_ignorata"] = sezione
            note.append(f"Nessun passaggio nella sezione «{sezione}»: ho cercato in tutte le sezioni.")
    if note:
        segnalati["nota"] = " ".join(note)
    if not scelti:
        dove = f" di {localita.strip()}" if localita is not None else ""
        quale = f" nella sezione «{sezione.strip()}»" if sezione is not None else ""
        riprova = " Se può trovarsi in un'altra località, riprova senza «localita»." if localita is not None else ""
        return errore_strumento(
            "nessun_risultato",
            f"Nessun passaggio trovato per «{query}»{quale}{dove}.{riprova}",
        ) | segnalati
    # Gli esempi sono già ordinati per punteggio decrescente.
    return {"risultati": scelti[:k]} | segnalati


def cerca_luoghi(
    query: str,
    localita: str | None = None,
    sezione: str | None = None,
    k: int | None = None,
    al_coperto: bool | None = None,
) -> dict:
    # Il finto ignora `al_coperto` (i suoi passaggi d'esempio sono pochi e fissi).
    # Letta a ogni chiamata (non all'import), così i test possono cambiarla.
    # Stessi valori accettati dall'agente per i suoi interruttori (AGENTE_FINTO).
    if os.environ.get("CERCA_LUOGHI_FINTO", "1").strip().lower() in ("1", "true", "si"):
        return cerca_luoghi_finto(query, localita, sezione, K_PREDEFINITO if k is None else k)
    # `k=None`: il numero di passaggi lo sceglie il RAG.
    return motore_rag().cerca(query, localita, sezione, k, al_coperto)

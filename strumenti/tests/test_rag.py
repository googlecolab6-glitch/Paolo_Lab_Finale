"""Prove di `MotoreRag` con un motore finto: nessun `rag_fvg`, nessun modello."""
import threading
import time

from contratti_fvg.modelli import ErroreStrumento

from strumenti_fvg.rag import MESSAGGIO_IN_PREPARAZIONE, MotoreRag


class _MotoreFinto:
    def __init__(self):
        self.chiamate = []

    def cerca_luoghi(self, query, localita=None, sezione=None, k=None):
        self.chiamate.append({"query": query, "localita": localita, "sezione": sezione, "k": k})
        return {"risultati": [{"id": "a#b#1"}]}


def _attendi(motore: MotoreRag, stato: str) -> None:
    for _ in range(200):
        if motore.stato() == stato:
            return
        time.sleep(0.01)
    raise AssertionError(f"stato {motore.stato()!r}, atteso {stato!r}")


def test_in_preparazione_poi_pronto():
    via = threading.Event()
    finto = _MotoreFinto()

    def prepara():
        via.wait(5)
        return finto

    motore = MotoreRag(prepara)
    motore.avvia()
    assert motore.stato() == "in_preparazione"
    errore = ErroreStrumento(**motore.cerca("x", None, None, None))
    assert errore.errore == "indice_in_preparazione"
    assert errore.messaggio == MESSAGGIO_IN_PREPARAZIONE
    via.set()
    _attendi(motore, "pronto")
    assert motore.cerca("x", "Udine", "Cosa vedere", 3) == {"risultati": [{"id": "a#b#1"}]}
    assert finto.chiamate == [{"query": "x", "localita": "Udine", "sezione": "Cosa vedere", "k": 3}]


def test_guasto_diventa_indice_mancante():
    def prepara():
        raise ValueError("x")

    motore = MotoreRag(prepara)
    motore.avvia()
    _attendi(motore, "guasto")
    errore = ErroreStrumento(**motore.cerca("q", None, None, None))
    assert errore.errore == "indice_mancante"
    assert "x" in errore.messaggio


def test_k_assente_arriva_none():
    finto = _MotoreFinto()
    motore = MotoreRag(lambda: finto)
    motore.avvia()
    _attendi(motore, "pronto")
    motore.cerca("q", None, None, None)
    assert finto.chiamate[0]["k"] is None


def test_avvia_una_volta_sola():
    conta = []

    def prepara():
        conta.append(1)
        return _MotoreFinto()

    motore = MotoreRag(prepara)
    motore.avvia()
    motore.avvia()
    _attendi(motore, "pronto")
    assert conta == [1]


def test_motore_rag_e_unico():
    from strumenti_fvg.rag import motore_rag
    assert motore_rag() is motore_rag()

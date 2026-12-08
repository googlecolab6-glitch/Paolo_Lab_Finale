"""Collegamento col modulo RAG vero (ruolo 2): `cerca_luoghi` cerca nell'indice Qdrant.

Caricare l'indice e il modello di embedding richiede tempo (al primo avvio anche lo scarico del
modello), quindi il server MCP parte subito e la preparazione gira in un thread: finché non è
finita `cerca_luoghi` risponde `indice_in_preparazione`. Se la preparazione fallisce, risponde
`indice_mancante` con il motivo. L'import di `rag_fvg` sta solo in `prepara_vero`, così i test
degli strumenti girano anche senza `rag_fvg`.
"""
import threading

from contratti_fvg.strumenti import errore_strumento

MESSAGGIO_IN_PREPARAZIONE = (
    "La ricerca nei documenti è in preparazione (al primo avvio si scarica il modello di embedding). "
    "Riprova tra qualche minuto."
)


class MotoreRag:
    def __init__(self, prepara):
        self._prepara = prepara
        self._motore = None
        self._motivo = ""
        self._stato = "in_preparazione"
        self._avviato = False
        self._blocco = threading.Lock()

    def avvia(self) -> None:
        """Esegue `prepara` in un thread daemon, una volta sola."""
        with self._blocco:
            if self._avviato:
                return
            self._avviato = True
        threading.Thread(target=self._esegui, name="prepara-rag", daemon=True).start()

    def _esegui(self) -> None:
        try:
            motore = self._prepara()
        except Exception as e:
            self._motivo = str(e) or e.__class__.__name__
            self._stato = "guasto"
        else:
            self._motore = motore
            self._stato = "pronto"

    def stato(self) -> str:
        return self._stato

    def cerca(self, query: str, localita: str | None, sezione: str | None, k: int | None) -> dict:
        stato = self._stato
        if stato == "in_preparazione":
            return errore_strumento("indice_in_preparazione", MESSAGGIO_IN_PREPARAZIONE)
        if stato == "guasto":
            return errore_strumento("indice_mancante", self._motivo)
        return self._motore.cerca_luoghi(query, localita=localita, sezione=sezione, k=k)


def prepara_vero() -> object:
    """Carica l'indice in Qdrant (se manca) e crea il motore; impostazioni dalle variabili `RAG_*`."""
    from rag_fvg import prodotto, pronto

    try:
        pronto.carica_in_qdrant()
    except Exception as e:
        raise RuntimeError(f"{e} Esegui l'ingestion: {prodotto.COMANDO_INGESTION}") from None
    # Se i dati mancano `crea_motore` dà un MotoreMancante, che risponde già `indice_mancante`.
    return prodotto.crea_motore()


_istanza = MotoreRag(prepara_vero)


def motore_rag() -> MotoreRag:
    """Istanza unica del processo."""
    return _istanza

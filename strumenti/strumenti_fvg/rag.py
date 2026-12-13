"""Collegamento col modulo RAG vero (ruolo 2): `cerca_luoghi` cerca nell'indice Qdrant.

Caricare l'indice e il modello di embedding richiede tempo (al primo avvio anche lo scarico del
modello), quindi il server MCP parte subito e la preparazione gira in un thread: finché non è
finita `cerca_luoghi` risponde `indice_in_preparazione`. Se la preparazione fallisce, risponde
`indice_mancante` con il motivo. L'import di `rag_fvg` sta solo in `prepara_vero`, così i test
degli strumenti girano anche senza `rag_fvg`.
"""
import threading
import time

from contratti_fvg.strumenti import errore_strumento

MESSAGGIO_IN_PREPARAZIONE = (
    "La ricerca nei documenti è in preparazione (al primo avvio si scarica il modello di embedding). "
    "Riprova tra qualche minuto."
)

# Qdrant parte insieme al server MCP (depends_on aspetta solo l'avvio del contenitore, non che risponda):
# per qualche secondo può non essere raggiungibile. Si ritenta solo in questo caso, mai sugli errori dei dati.
SCADENZA_QDRANT_S = 60.0
PAUSA_QDRANT_S = 2.0

K_LARGO = 20  # il massimo di cerca_luoghi: da qui si prendono i posti che sostituiscono quelli all'aperto
SOLO_APERTO = "Per questa ricerca ci sono solo posti all'aperto: con la pioggia non sono adatti."


class QdrantNonRaggiungibile(Exception):
    """Qdrant non risponde (connessione rifiutata o caduta): un errore transitorio, da ritentare."""


class MotoreRag:
    def __init__(self, prepara, scadenza_s: float = SCADENZA_QDRANT_S, pausa_s: float = PAUSA_QDRANT_S,
                 dormi=time.sleep, orologio=time.monotonic):
        self._prepara = prepara
        self._scadenza_s = scadenza_s
        self._pausa_s = pausa_s
        self._dormi = dormi
        self._orologio = orologio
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
        """Prepara il motore; ritenta ogni `pausa_s` fino a `scadenza_s` solo se Qdrant non è raggiungibile
        (lo stato resta `in_preparazione`). Ogni altro errore, o la scadenza, porta subito a `guasto`."""
        inizio = self._orologio()
        while True:
            try:
                motore = self._prepara()
            except QdrantNonRaggiungibile as e:
                if self._orologio() - inizio + self._pausa_s <= self._scadenza_s:
                    self._dormi(self._pausa_s)
                    continue
                self._motivo = f"Qdrant non raggiungibile dopo {self._scadenza_s:.0f} s ({e}). Controlla che il servizio qdrant sia avviato."
                self._stato = "guasto"
            except Exception as e:
                self._motivo = str(e) or e.__class__.__name__
                self._stato = "guasto"
            else:
                self._motore = motore
                self._stato = "pronto"
            return

    def stato(self) -> str:
        return self._stato

    def cerca(self, query: str, localita: str | None, sezione: str | None, k: int | None,
              al_coperto: bool | None = None) -> dict:
        stato = self._stato
        if stato == "in_preparazione":
            return errore_strumento("indice_in_preparazione", MESSAGGIO_IN_PREPARAZIONE)
        if stato == "guasto":
            return errore_strumento("indice_mancante", self._motivo)
        risposta = self._motore.cerca_luoghi(query, localita=localita, sezione=sezione, k=k)
        trovati = risposta.get("risultati") or []
        if not al_coperto or all(p.get("al_coperto") != "no" for p in trovati):
            return risposta
        # Si tolgono solo i posti sicuramente all'aperto («no»), non i «non so»: il filtro rigido del RAG (`al_coperto="sì"`) a Cividale
        # terrebbe il solo Duomo, senza Tempietto, Ipogeo e Palazzo Pretorio. I posti tolti lasciano il posto ai successivi.
        larga = self._motore.cerca_luoghi(query, localita=localita, sezione=sezione, k=K_LARGO)
        riparati = [p for p in larga.get("risultati") or [] if p.get("al_coperto") != "no"][:len(trovati)]
        if riparati:
            return {**larga, "risultati": riparati}
        return {**risposta, "nota": " ".join(filter(None, [risposta.get("nota"), SOLO_APERTO]))}


def prepara_vero() -> object:
    """Carica l'indice in Qdrant (se manca) e crea il motore; impostazioni dalle variabili `RAG_*`."""
    from httpx import TransportError
    from qdrant_client import QdrantClient
    from qdrant_client.http.exceptions import ResponseHandlingException
    from rag_fvg import prodotto, pronto
    from rag_fvg.config import Impostazioni

    # Prima si controlla che Qdrant risponda: `crea_motore` trasformerebbe un errore di connessione in un
    # `MotoreMancante` definitivo ("esegui l'ingestion"), fuorviante e non ritentabile.
    url = Impostazioni().qdrant_server
    if url:
        try:
            QdrantClient(url=url).get_collections()
        except (ResponseHandlingException, TransportError, OSError) as e:
            raise QdrantNonRaggiungibile(str(e) or e.__class__.__name__) from None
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

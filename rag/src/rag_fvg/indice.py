"""Indice Qdrant (spec §13.3): stessa interfaccia e stessi numeri di `IndiceMemoria` (ricerca.py).

Qdrant fa le somiglianze (denso, sparso, ColBERT) dei chunk che passano i filtri; `Motore` tiene tutto il resto
(interpretazione della domanda, preferenze, soglia, doppioni). Collezione con tre vettori nominati:
- `dense`: coseno, ricerca esatta (`SearchParams(exact=True)`): con ~3.400 chunk non serve un indice approssimato;
- `sparse`: pesi lessicali di bge-m3, prodotto scalare (come `IndiceMemoria`);
- `colbert`: multivettore con confronto MaxSim, senza HNSW (`m=0`): serve solo a riordinare pochi candidati.
Point id = UUID5 dell'`id` del chunk; payload = metadati del chunk + `n` (posizione nella lista), `hash` del testo,
`posizione` (geo) e `colbert` (se ci sono i vettori ColBERT).

`somiglianze` chiede a Qdrant i punteggi di **tutti** i chunk ammessi (filtro per id, la maschera di `Motore._maschera`):
cosi' i risultati coincidono con `IndiceMemoria`. I filtri per payload (localita', sezione, mesi, geo) restano indicizzati
per il Task 11. Due forme, stesso codice: incorporato (`QdrantClient(path=...)`) o server (`QdrantClient(url=...)`).
"""
import uuid
import warnings
from collections.abc import Callable
from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient, models

from rag_fvg.chunking import Chunk
from rag_fvg.embedding import Vettori, hash_testo

LOTTO = 64
INDICI_PAYLOAD = {
    "localita": models.PayloadSchemaType.KEYWORD, "citata_in": models.PayloadSchemaType.KEYWORD,
    "localita_madre": models.PayloadSchemaType.KEYWORD, "sezione": models.PayloadSchemaType.KEYWORD,
    "mesi": models.PayloadSchemaType.INTEGER, "al_coperto": models.PayloadSchemaType.KEYWORD,
    "posizione": models.PayloadSchemaType.GEO,
}
ESATTA = models.SearchParams(exact=True)
# Qdrant incorporato avvisa (una volta per processo) che `search_params` non ha effetto (in locale la ricerca e' sempre esatta, a forza
# bruta): e' vero e atteso, quindi con il client incorporato si zittisce solo quell'avviso. Col server l'avviso non c'e'.
AVVISO_LOCALE = r"Local mode performs exact \(brute-force\) search"


def id_punto(id_chunk: str) -> str:
    """Point id stabile: UUID5 dell'id del chunk (Qdrant accetta solo interi o UUID)."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, id_chunk))


def _payload(c: Chunk, n: int, con_colbert: bool) -> dict:
    p = c.payload() | {"n": n, "hash": hash_testo(c.testo), "colbert": con_colbert}
    if c.lat is not None and c.lon is not None:
        p["posizione"] = {"lat": c.lat, "lon": c.lon}
    return p


class IndiceQdrant:
    def __init__(self, client: QdrantClient, collezione: str, chunks: list[Chunk]):
        self.client, self.collezione, self.chunks = client, collezione, chunks
        self._incorporato = type(getattr(client, "_client", None)).__name__ == "QdrantLocal"
        self._uuid = [id_punto(c.id) for c in chunks]
        self._posizione = {u: n for n, u in enumerate(self._uuid)}
        self._ha_colbert: bool | None = None

    # ------------------------------------------------------------ costruzione

    @classmethod
    def costruisci(cls, client: QdrantClient, collezione: str, chunks: list[Chunk], vettori: list[Vettori],
                   colbert: list[np.ndarray] | None, ricrea: bool = False) -> "IndiceQdrant":
        """Crea la collezione e carica i chunk (a lotti di 64). Se esiste gia': errore, oppure la sostituisce con `ricrea`."""
        if len(vettori) != len(chunks) or (colbert is not None and len(colbert) != len(chunks)):
            raise ValueError("chunk, vettori e colbert devono avere la stessa lunghezza")
        if client.collection_exists(collezione):
            if not ricrea:
                raise ValueError(f"La collezione {collezione} esiste già: ricrea=True per sostituirla.")
            # Qdrant incorporato su Windows: senza chiudere prima il suo file SQLite, `delete_collection` non riesce a
            # cancellare la cartella (errore ignorato) e la collezione nuova ricarica i punti vecchi
            vecchia = getattr(getattr(client, "_client", None), "collections", {}).get(collezione)
            if vecchia is not None:
                vecchia.close()
            client.delete_collection(collezione)
        dim = len(vettori[0].dense) if vettori else 1
        dim_colbert = next((m.shape[1] for m in colbert or [] if m.ndim == 2), dim)
        client.create_collection(
            collezione,
            vectors_config={
                "dense": models.VectorParams(size=dim, distance=models.Distance.COSINE),
                # DOT: le righe sono gia' normalizzate e cosi' il punteggio e' esattamente `maxsim` (per il numero di righe)
                "colbert": models.VectorParams(size=dim_colbert, distance=models.Distance.DOT,
                                               multivector_config=models.MultiVectorConfig(comparator=models.MultiVectorComparator.MAX_SIM),
                                               hnsw_config=models.HnswConfigDiff(m=0)),
            },
            sparse_vectors_config={"sparse": models.SparseVectorParams()},
        )
        if client.count(collezione, exact=True).count:  # rimasugli della collezione cancellata: via tutti
            client.delete(collezione, points_selector=models.FilterSelector(filter=models.Filter()), wait=True)
        for campo, tipo in INDICI_PAYLOAD.items():
            client.create_payload_index(collezione, campo, field_schema=tipo)
        punti = []
        for n, (c, v) in enumerate(zip(chunks, vettori)):
            vettore: dict = {"dense": [float(x) for x in v.dense]}
            if v.sparse:
                vettore["sparse"] = models.SparseVector(indices=[int(k) for k in v.sparse], values=[float(x) for x in v.sparse.values()])
            if colbert is not None and colbert[n].shape[0]:  # Qdrant non accetta un multivettore vuoto: manca = punteggio 0
                vettore["colbert"] = np.asarray(colbert[n], dtype=np.float32).tolist()
            punti.append(models.PointStruct(id=id_punto(c.id), vector=vettore, payload=_payload(c, n, colbert is not None)))
        for i in range(0, len(punti), LOTTO):
            client.upsert(collezione, punti[i:i + LOTTO], wait=True)
        indice = cls(client, collezione, chunks)
        indice._ha_colbert = colbert is not None
        return indice

    def esiste(self) -> bool:
        return self.client.collection_exists(self.collezione)

    def conta(self) -> int:
        return self.client.count(self.collezione, exact=True).count

    def ha_colbert(self) -> bool:
        if self._ha_colbert is None:
            p = self.client.retrieve(self.collezione, self._uuid[:1], with_payload=["colbert"]) if self._uuid else []
            self._ha_colbert = bool(p and p[0].payload.get("colbert"))
        return self._ha_colbert

    def valida(self, serve_colbert: bool = False) -> bool:
        """La collezione contiene esattamente questi chunk (stessi id, stesso testo, stessa posizione)?"""
        if not self.esiste() or self.conta() != len(self.chunks):
            return False
        attese = {(u, c.id, hash_testo(c.testo), n) for n, (u, c) in enumerate(zip(self._uuid, self.chunks))}
        trovate, prossimo = set(), None
        while True:
            punti, prossimo = self.client.scroll(self.collezione, limit=1000, offset=prossimo, with_payload=["id", "hash", "n"])
            trovate |= {(str(p.id), p.payload.get("id"), p.payload.get("hash"), p.payload.get("n")) for p in punti}
            if prossimo is None:
                break
        return trovate == attese and (not serve_colbert or self.ha_colbert())

    @classmethod
    def apri(cls, client: QdrantClient, collezione: str, chunks: list[Chunk]) -> "IndiceQdrant":
        """Solo apertura di una collezione esistente (mai `costruisci`): `ValueError` col motivo se manca o se non contiene
        questi chunk.

        Controllo = `valida()` completo (stessi id, testi e posizioni di tutti i chunk): misurato sul corpus vero (3.351 chunk,
        Qdrant incorporato) costa 0,03-0,07 s, molto meno del limite di 1 s fissato in 9.2, quindi non serve il controllo
        a campione (conteggio + id di 50 chunk)."""
        indice = cls(client, collezione, chunks)
        if not indice.esiste():
            raise ValueError(f"La collezione {collezione} non esiste in Qdrant.")
        if not indice.valida():
            raise ValueError(f"La collezione {collezione} non contiene i chunk dei file di dati (numero, id o testi diversi).")
        return indice

    def chiudi(self) -> None:
        self.client.close()

    # ------------------------------------------------------------ ricerca

    def _filtro(self, posizioni) -> models.Filter:
        return models.Filter(must=[models.HasIdCondition(has_id=[self._uuid[i] for i in posizioni])])

    def _punteggi(self, query, using: str, filtro: models.Filter | None, limite: int) -> list[tuple[int, float]]:
        with warnings.catch_warnings():
            if self._incorporato:
                warnings.filterwarnings("ignore", message=AVVISO_LOCALE, category=UserWarning)
            r = self.client.query_points(self.collezione, query=query, using=using, query_filter=filtro, limit=limite,
                                         search_params=ESATTA, with_payload=False, with_vectors=False)
        try:
            return [(self._posizione[str(p.id)], p.score) for p in r.points]
        except KeyError as e:
            raise RuntimeError(f"La collezione {self.collezione} contiene un chunk sconosciuto ({e}): va ricreata.") from None

    def somiglianze(self, v: Vettori, ammessi: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
        """(coseno denso, prodotto dei pesi lessicali) della domanda con ogni passaggio; 0 fuori da `ammessi`.

        Due ricerche esatte, `limit` = numero dei chunk ammessi: Qdrant restituisce il punteggio di tutti."""
        denso, lessicale = np.zeros(len(self.chunks)), np.zeros(len(self.chunks))
        if ammessi is None or ammessi.all():
            filtro, quanti = None, len(self.chunks)
        else:
            posizioni = np.flatnonzero(ammessi)
            if not len(posizioni):
                return denso, lessicale  # nessun chunk ammesso: niente query con un elenco di id vuoto
            filtro, quanti = self._filtro(posizioni), len(posizioni)
        for n, s in self._punteggi([float(x) for x in v.dense], "dense", filtro, quanti):
            denso[n] = s
        if v.sparse:  # i chunk senza parole in comune non tornano: restano a 0, come in `IndiceMemoria`
            q = models.SparseVector(indices=[int(k) for k in v.sparse], values=[float(x) for x in v.sparse.values()])
            for n, s in self._punteggi(q, "sparse", filtro, quanti):
                lessicale[n] = s
        return denso, lessicale

    def colbert(self, q: np.ndarray, candidati: list[int]) -> np.ndarray:
        """MaxSim della query ColBERT con i `candidati` (posizioni), nello stesso ordine, uguale a `embedding.maxsim`.

        Qdrant somma sui token della query il massimo prodotto scalare: si divide per il numero di righe della query."""
        if not self.ha_colbert():
            raise ValueError(f"La collezione {self.collezione} non ha vettori ColBERT: ricrearla passando `colbert`.")
        punteggi = np.zeros(len(candidati))
        if q.shape[0] == 0 or not candidati:
            return punteggi
        unici = list(dict.fromkeys(candidati))
        trovati = dict(self._punteggi(np.asarray(q, dtype=np.float32).tolist(), "colbert", self._filtro(unici), len(unici)))
        return np.array([trovati.get(i, 0.0) / q.shape[0] for i in candidati], dtype=float)


def apri_client(percorso: Path | None = None, url: str | None = None) -> QdrantClient:
    """Client Qdrant: server se c'e' `url`, altrimenti incorporato in `percorso` (default `RAG_QDRANT_PERCORSO`).

    `RuntimeError` con il messaggio "chiudi l'altro programma" se la cartella e' gia' aperta da un altro processo."""
    if url:
        return QdrantClient(url=url)
    if percorso is None:
        from rag_fvg.config import Impostazioni
        percorso = Impostazioni().qdrant_percorso
    try:
        return QdrantClient(path=str(percorso))
    except RuntimeError as e:
        if "already accessed" not in str(e):
            raise
        raise RuntimeError(
            f"Qdrant incorporato in {percorso} è già aperto da un altro processo (per esempio la prova a mano o le "
            "misure): chiudi l'altro programma e riprova, oppure usa un server Qdrant (RAG_QDRANT_URL).") from None


def apri_indice(chunks: list[Chunk], vettori: list[Vettori],
                colbert: list[np.ndarray] | Callable[[], list[np.ndarray]] | None, nome_embedder: str,
                percorso: Path | None = None, url: str | None = None) -> IndiceQdrant:
    """Indice Qdrant della collezione `fvg_<nome_embedder>`, ricreata se non contiene esattamente questi chunk.

    Server se c'e' `url`, altrimenti incorporato in `percorso` (default `RAG_QDRANT_PERCORSO`). `colbert` puo' essere una
    funzione: si chiama solo se la collezione va ricreata (i vettori ColBERT del corpus vero occupano ~1 GB in memoria)."""
    client = apri_client(percorso, url)
    try:
        indice = IndiceQdrant(client, f"fvg_{nome_embedder}", chunks)
        if not indice.valida(serve_colbert=colbert is not None):
            lista = colbert() if callable(colbert) else colbert
            indice = IndiceQdrant.costruisci(client, indice.collezione, chunks, vettori, lista, ricrea=True)
    except BaseException:
        client.close()  # se no la cartella di Qdrant incorporato resta bloccata finche' il client non viene raccolto
        raise
    return indice

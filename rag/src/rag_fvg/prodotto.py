"""Il prodotto `cerca_luoghi`: parte dai dati salvati (corpus, chunk, manifesto) e dalla collezione Qdrant, senza il dump.

Spec §14.3. Se qualcosa manca o non torna, `crea_motore` non solleva: restituisce un `MotoreMancante` che a ogni ricerca
risponde con l'errore `indice_mancante` e il motivo, cosi' il server MCP parte comunque e l'agente puo' dirlo all'utente.
"""
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from rag_fvg.chunking import Chunk, carica_chunk, salva_chunk
from rag_fvg.config import Impostazioni
from rag_fvg.corpus import Corpus
from rag_fvg.embedding import Embedder, crea_embedder
from rag_fvg.indice import IndiceQdrant, apri_client
from rag_fvg.ricerca import Motore

COMANDO_INGESTION = "docker compose run --rm ingestion"
FILE_LOCALITA, FILE_CHUNK, FILE_MANIFESTO = "localita.json", "chunks.jsonl", "manifesto.json"


@dataclass(frozen=True)
class Manifesto:
    modello: str
    token: int
    overlap: float
    collezione: str
    dump: str
    chunk: int


def scrivi_dati(cartella: Path, corpus: Corpus, chunks: list[Chunk], manifesto: Manifesto) -> None:
    """Scrive `localita.json`, `chunks.jsonl` e `manifesto.json`; ogni file prima in `.tmp` e poi `replace` (atomico)."""
    cartella = Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    corpus.salva(cartella / FILE_LOCALITA)  # `salva` e `salva_chunk` sono gia' atomici
    salva_chunk(chunks, cartella / FILE_CHUNK)
    tmp = cartella / (FILE_MANIFESTO + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:  # sempre LF, anche su Windows
        f.write(json.dumps(asdict(manifesto), ensure_ascii=False, indent=1))
    tmp.replace(cartella / FILE_MANIFESTO)


class MotoreMancante:
    """Al posto del `Motore` quando i dati o l'indice mancano: ogni ricerca restituisce `indice_mancante`, mai un'eccezione."""

    def __init__(self, messaggio: str):
        self.messaggio = messaggio

    def cerca_luoghi(self, *args, **kw) -> dict:
        return {"errore": "indice_mancante", "messaggio": self.messaggio}


class _DatiNonValidi(Exception):
    """Un file o l'indice non e' utilizzabile: il testo dell'eccezione e' il motivo."""


def _leggi(cartella: Path, cfg: Impostazioni) -> tuple[Manifesto, Corpus, list[Chunk]]:
    def apri(nome, funzione):
        percorso = cartella / nome
        if not percorso.is_file():
            raise _DatiNonValidi(f"Manca il file {percorso}.")
        try:
            return funzione(percorso)
        except Exception as e:  # JSON rotto, file troncato, campi mancanti, di un'altra versione
            raise _DatiNonValidi(f"Il file {percorso} non è leggibile ({type(e).__name__}: {e}).") from None

    manifesto = apri(FILE_MANIFESTO, lambda p: Manifesto(**json.loads(p.read_text(encoding="utf-8"))))
    attesa = f"{cfg.collezione}_{cfg.modello_embedding}"
    for nome, fatto, chiesto in (("modello di embedding", manifesto.modello, cfg.modello_embedding),
                                 ("token per chunk", manifesto.token, cfg.token), ("overlap", manifesto.overlap, cfg.overlap),
                                 ("collezione", manifesto.collezione, attesa)):
        if fatto != chiesto:
            raise _DatiNonValidi(f"L'indice è stato fatto con {nome} {fatto}, la configurazione chiede {chiesto}.")
    corpus = apri(FILE_LOCALITA, Corpus.da_file)
    chunks = apri(FILE_CHUNK, carica_chunk)
    if not chunks or len(chunks) != manifesto.chunk:
        raise _DatiNonValidi(f"Il file {cartella / FILE_CHUNK} ha {len(chunks)} chunk, il manifesto ne dichiara {manifesto.chunk}.")
    return manifesto, corpus, chunks


def crea_motore(impostazioni: Impostazioni | None = None, embedder: Embedder | None = None) -> Motore | MotoreMancante:
    """`Motore` dai dati salvati e dalla collezione Qdrant esistente (mai ricostruita); altrimenti `MotoreMancante` col motivo.

    Ordine: manifesto e suo confronto con le impostazioni, località, chunk (e loro numero), apertura di Qdrant e della
    collezione, e solo alla fine il modello."""
    cfg = impostazioni or Impostazioni()
    try:
        manifesto, corpus, chunks = _leggi(Path(cfg.cartella_dati), cfg)
        try:
            client = apri_client(cfg.qdrant_percorso, cfg.qdrant_server or None)
        except Exception as e:
            raise _DatiNonValidi(str(e)) from None
        try:
            indice = IndiceQdrant.apri(client, manifesto.collezione, chunks)
        except Exception as e:
            client.close()  # se no la cartella di Qdrant incorporato resta bloccata
            raise _DatiNonValidi(str(e)) from None
    except _DatiNonValidi as e:
        return MotoreMancante(f"{e} Esegui l'ingestion: {COMANDO_INGESTION}")
    try:
        return Motore(indice, corpus, embedder or crea_embedder(cfg.modello_embedding, cfg.cartella_modelli))
    except BaseException:
        indice.chiudi()
        raise

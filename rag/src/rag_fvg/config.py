"""Impostazioni del modulo RAG, lette da variabili d'ambiente con valori di default."""
import os
from dataclasses import dataclass, field
from pathlib import Path

NOME_DUMP = "itwikivoyage-20261101-pages-articles.xml.bz2"
SHA256_DUMP = "18c89b359819cf36d0ceb82934d9f1853464d478a6048dd0adfb63cbe2c081fc"
# Mirror Wikimedia (Universita' di Umea): sha256 verificato il 2026-11-28. Originale:
# https://dumps.wikimedia.org/itwikivoyage/20261101/ (i dump vecchi vengono potati).
URL_DUMP = "https://ftp.acc.umu.se/mirror/wikimedia.org/dumps/itwikivoyage/20261101/" + NOME_DUMP


def _env(nome: str, default: str) -> str:
    return os.environ.get(nome, default)


@dataclass(frozen=True)
class Impostazioni:
    qdrant_url: str = field(default_factory=lambda: _env("QDRANT_URL", "http://localhost:6333"))  # del piano iniziale, non usato
    # Task 8.3: Qdrant incorporato in `qdrant_percorso` se `qdrant_server` e' vuoto, altrimenti il server a quell'indirizzo
    qdrant_percorso: Path = field(default_factory=lambda: Path(_env("RAG_QDRANT_PERCORSO", "data/rag/qdrant")))
    qdrant_server: str = field(default_factory=lambda: _env("RAG_QDRANT_URL", ""))
    collezione: str = field(default_factory=lambda: _env("RAG_COLLEZIONE", "fvg"))  # prefisso: la collezione e' `<collezione>_<modello>`
    cartella_dati: Path = field(default_factory=lambda: Path(_env("RAG_CARTELLA_DATI", "data/rag")))
    cartella_modelli: Path = field(default_factory=lambda: Path(_env("RAG_CARTELLA_MODELLI", "data/modelli")))
    modello_embedding: str = field(default_factory=lambda: _env("RAG_MODELLO_EMBEDDING", "bge-m3"))  # nome breve di `crea_embedder`
    # chunking con cui sono stati fatti i dati salvati (9.2): se non coincidono col manifesto il motore non parte
    token: int = field(default_factory=lambda: int(_env("RAG_TOKEN", "250")))
    overlap: float = field(default_factory=lambda: float(_env("RAG_OVERLAP", "0.15")))
    modello_reranker: str = field(default_factory=lambda: _env("RAG_MODELLO_RERANKER", "BAAI/bge-reranker-v2-m3"))
    soglia: float = field(default_factory=lambda: float(_env("RAG_SOGLIA", "0.0")))

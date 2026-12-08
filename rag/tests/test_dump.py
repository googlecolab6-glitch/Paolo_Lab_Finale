import hashlib
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from rag_fvg.dump import Pagina, leggi_pagine, scarica_dump


def test_leggi_pagine_salta_namespace_diversi(dump_piccolo):
    titoli = [p.titolo for p in leggi_pagine(dump_piccolo)]
    assert titoli == ["Cividale del Friuli", "Trst"]


def test_redirect(dump_piccolo):
    p = {p.titolo: p for p in leggi_pagine(dump_piccolo)}
    assert p["Trst"].redirect_a == "Trieste" and p["Cividale del Friuli"].redirect_a is None


def test_pagina_immutabile(dump_piccolo):
    p = next(leggi_pagine(dump_piccolo))
    assert isinstance(p, Pagina) and p.testo == "Testo di Cividale."
    with pytest.raises(FrozenInstanceError):
        p.titolo = "x"


def test_scarica_dump_checksum_sbagliato(tmp_path, dump_piccolo):
    with pytest.raises(ValueError):
        scarica_dump(tmp_path / "x.bz2", dump_piccolo.as_uri(), sha256="0" * 64)


def test_scarica_dump_ok_e_non_riscarica(tmp_path, dump_piccolo):
    sha = hashlib.sha256(dump_piccolo.read_bytes()).hexdigest()
    dest = tmp_path / "copia.bz2"
    assert scarica_dump(dest, dump_piccolo.as_uri(), sha) == dest
    # seconda chiamata con URL inesistente: il file c'e' e il checksum torna, quindi non scarica
    assert scarica_dump(dest, (tmp_path / "non_esiste").as_uri(), sha) == dest


def test_scarica_dump_file_con_checksum_sbagliato_viene_riscaricato(tmp_path, dump_piccolo):
    sha = hashlib.sha256(dump_piccolo.read_bytes()).hexdigest()
    dest = tmp_path / "copia.bz2"
    dest.write_bytes(b"corrotto")
    assert scarica_dump(dest, dump_piccolo.as_uri(), sha) == dest
    assert dest.read_bytes() == dump_piccolo.read_bytes()


def test_impostazioni_default(monkeypatch):
    from rag_fvg.config import Impostazioni
    for nome in ("QDRANT_URL", "RAG_COLLEZIONE", "RAG_CARTELLA_DATI", "RAG_CARTELLA_MODELLI",
                 "RAG_MODELLO_EMBEDDING", "RAG_MODELLO_RERANKER", "RAG_SOGLIA", "RAG_TOKEN", "RAG_OVERLAP"):
        monkeypatch.delenv(nome, raising=False)
    i = Impostazioni()
    assert i.qdrant_url == "http://localhost:6333"
    assert i.collezione == "fvg"
    assert i.cartella_dati == Path("data/rag")
    assert i.cartella_modelli == Path("data/modelli")
    assert i.modello_embedding == "bge-m3" and (i.token, i.overlap) == (250, 0.15)
    assert i.modello_reranker == "BAAI/bge-reranker-v2-m3"
    assert isinstance(i.soglia, float) and i.soglia == 0.0


def test_impostazioni_da_env(monkeypatch):
    from rag_fvg.config import Impostazioni
    monkeypatch.setenv("QDRANT_URL", "http://altro:6333")
    monkeypatch.setenv("RAG_COLLEZIONE", "prova")
    monkeypatch.setenv("RAG_SOGLIA", "0.25")
    i = Impostazioni()
    assert (i.qdrant_url, i.collezione, i.soglia) == ("http://altro:6333", "prova", 0.25)


def test_impostazioni_nuove(monkeypatch):
    from rag_fvg.config import Impostazioni
    monkeypatch.setenv("RAG_TOKEN", "350"); monkeypatch.setenv("RAG_OVERLAP", "0")
    i = Impostazioni(); assert (i.token, i.overlap, i.modello_embedding) == (350, 0.0, "bge-m3")

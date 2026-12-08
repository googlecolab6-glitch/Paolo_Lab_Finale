import dataclasses

import numpy as np
import pytest
from conftest import DIM_FINTA, corpus_finto
from qdrant_client import QdrantClient

from rag_fvg.chunking import assegna_id
from rag_fvg.config import Impostazioni
from rag_fvg.embedding import EmbedderFinto, _leggi_cache, hash_testo
from rag_fvg.indice import IndiceQdrant
from rag_fvg.pronto import carica_in_qdrant, file_vettori, scrivi_vettori
from rag_fvg.prodotto import Manifesto, crea_motore, scrivi_dati
from rag_fvg.ricerca import Motore


@pytest.fixture
def dati(tmp_path, chunks_finti, vettori_finti):
    cartella = tmp_path / "dati"
    scrivi_dati(cartella, corpus_finto(), chunks_finti, Manifesto("bge-m3", 250, 0.15, "fvg_bge-m3", "itwikivoyage-20261101", len(chunks_finti)))
    scrivi_vettori(cartella, "bge-m3", chunks_finti, vettori_finti)
    return Impostazioni(qdrant_percorso=tmp_path / "qdrant", qdrant_server="", collezione="fvg", cartella_dati=cartella,
                        modello_embedding="bge-m3", token=250, overlap=0.15)


def test_file_vettori(tmp_path):
    assert file_vettori(tmp_path, "bge-m3") == tmp_path / "vettori_bge-m3.npz"


def test_scrivi_vettori_solo_dei_chunk_e_stesso_formato_della_cache(tmp_path, chunks_finti, vettori_finti):
    p = scrivi_vettori(tmp_path, "finto", chunks_finti[:3], vettori_finti[:3])
    voci = _leggi_cache(p)
    assert list(voci) == [c.id for c in chunks_finti[:3]]
    assert voci[chunks_finti[0].id][0] == hash_testo(chunks_finti[0].testo)
    assert np.allclose(voci[chunks_finti[1].id][1].dense, vettori_finti[1].dense)
    assert voci[chunks_finti[1].id][1].sparse == vettori_finti[1].sparse
    assert not list(tmp_path.glob("*.tmp*"))


def test_scrivi_e_carica_in_qdrant(dati):
    assert carica_in_qdrant(dati) == "caricata"
    assert carica_in_qdrant(dati) == "presente"
    m = crea_motore(dati, EmbedderFinto(dim=DIM_FINTA))
    assert isinstance(m, Motore)
    assert m.cerca_luoghi("tempietto longobardo", localita="Cividale")["risultati"]  # "musei" nel corpus finto non trova nulla
    m.indice.chiudi()


def test_collezione_diversa_si_ricarica(dati, chunks_finti, vettori_finti):
    client = QdrantClient(path=str(dati.qdrant_percorso))
    IndiceQdrant.costruisci(client, "fvg_bge-m3", chunks_finti[:-1], vettori_finti[:-1], None)
    client.close()
    assert carica_in_qdrant(dati) == "caricata"
    client = QdrantClient(path=str(dati.qdrant_percorso))
    assert IndiceQdrant(client, "fvg_bge-m3", chunks_finti).valida()
    client.close()


def test_vettore_mancante(dati, chunks_finti, vettori_finti):
    scrivi_vettori(dati.cartella_dati, "bge-m3", chunks_finti[1:], vettori_finti[1:])
    with pytest.raises(ValueError, match=chunks_finti[0].id.replace("#", r"\#")):
        carica_in_qdrant(dati)


def test_vettore_con_hash_diverso(dati, chunks_finti, vettori_finti):
    cambiati = [dataclasses.replace(c, testo=c.testo + " altro") if n == 2 else c for n, c in enumerate(chunks_finti)]
    scrivi_vettori(dati.cartella_dati, "bge-m3", cambiati, vettori_finti)
    with pytest.raises(ValueError, match=chunks_finti[2].id.replace("#", r"\#")):
        carica_in_qdrant(dati)


def test_file_dei_vettori_mancante(dati):
    file_vettori(dati.cartella_dati, "bge-m3").unlink()
    with pytest.raises(ValueError, match="vettori_bge-m3.npz"):
        carica_in_qdrant(dati)


def test_dati_mancanti_o_non_coerenti_con_le_impostazioni(dati):
    with pytest.raises(ValueError, match="token per chunk"):
        carica_in_qdrant(dataclasses.replace(dati, token=350))
    (dati.cartella_dati / "manifesto.json").unlink()
    with pytest.raises(ValueError, match="manifesto.json"):
        carica_in_qdrant(dati)


def test_carica_non_codifica(dati, monkeypatch):
    def mai(*a, **k):
        raise AssertionError("carica_in_qdrant non deve codificare né caricare modelli")

    monkeypatch.setattr(EmbedderFinto, "codifica_documenti", mai)
    monkeypatch.setattr(EmbedderFinto, "codifica_query", mai)
    monkeypatch.setattr("rag_fvg.embedding.crea_embedder", mai)
    monkeypatch.setattr("rag_fvg.prodotto.crea_embedder", mai)
    assert carica_in_qdrant(dati) == "caricata"

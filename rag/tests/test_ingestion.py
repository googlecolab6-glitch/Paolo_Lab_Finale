import bz2
import json

import numpy as np
import pytest

from rag_fvg.config import Impostazioni
from rag_fvg.embedding import EmbedderFinto, _leggi_cache
from rag_fvg.ingestion import Statistiche, esegui_ingestion
from rag_fvg.prodotto import FILE_CHUNK, FILE_LOCALITA, FILE_MANIFESTO, Manifesto
from rag_fvg.pronto import file_vettori


XML = """<mediawiki xmlns="http://www.mediawiki.org/xml/export-0.11/">
{}</mediawiki>
"""
PAGINA = """<page><title>{}</title><ns>0</ns><id>{}</id><revision><text>{{{{QuickbarCity
| Regione = [[Friuli-Venezia Giulia]]
| Lat = {}
| Long = {}
}}}}
'''{}''' è una città del Friuli.

== Cosa vedere ==
* '''Duomo''', piazza Grande. Chiesa antica con un bel campanile.
* '''Museo civico''', via Roma. Raccolta di reperti romani.

== Come arrivare ==
Si arriva in treno dalla stazione centrale.</text></revision></page>
"""


@pytest.fixture
def dump_fvg(tmp_path):
    pagine = [PAGINA.format(t, n, lat, lon, t.split()[0]) for n, (t, lat, lon) in enumerate(
        [("Cividale del Friuli", 46.09, 13.43), ("Trieste", 45.65, 13.78), ("Gorizia", 45.94, 13.62)], 1)]
    percorso = tmp_path / "piccolo.xml.bz2"
    percorso.write_bytes(bz2.compress(XML.format("".join(pagine)).encode("utf-8")))
    return percorso


@pytest.fixture
def impostazioni(tmp_path):
    return Impostazioni(qdrant_percorso=tmp_path / "qdrant", qdrant_server="", collezione="fvg", modello_embedding="bge-m3",
                        token=250, overlap=0.15)


def _contenuto(cartella, modello="bge-m3"):
    testi = {n: (cartella / n).read_bytes() for n in (FILE_CHUNK, FILE_LOCALITA, FILE_MANIFESTO)}
    return testi, _leggi_cache(file_vettori(cartella, modello))


def test_ingestion_sul_dump_fvg(dump_fvg, impostazioni, tmp_path):
    dest, cache = tmp_path / "dest", tmp_path / "cache"
    s = esegui_ingestion(dump_fvg, impostazioni, EmbedderFinto(), dest, cache)
    assert {p.name for p in dest.iterdir()} == {FILE_CHUNK, FILE_LOCALITA, FILE_MANIFESTO, "vettori_bge-m3.npz"}
    m = Manifesto(**json.loads((dest / FILE_MANIFESTO).read_text(encoding="utf-8")))
    assert isinstance(s, Statistiche) and s.chunk == m.chunk > 0 and s.localita >= 1 and s.secondi >= 0
    assert (m.modello, m.token, m.overlap, m.collezione, m.dump) == ("bge-m3", 250, 0.15, "fvg_bge-m3", "piccolo")

    primi_testi, prime_voci = _contenuto(dest)
    assert len(prime_voci) == m.chunk
    esegui_ingestion(dump_fvg, impostazioni, EmbedderFinto(), dest, cache)
    secondi_testi, seconde_voci = _contenuto(dest)
    assert primi_testi == secondi_testi
    assert list(prime_voci) == list(seconde_voci)
    for i, (h, v) in prime_voci.items():
        assert seconde_voci[i][0] == h
        assert np.array_equal(seconde_voci[i][1].dense, v.dense) and seconde_voci[i][1].sparse == v.sparse


def test_file_scritti_con_fine_riga_lf(dump_fvg, impostazioni, tmp_path):
    esegui_ingestion(dump_fvg, impostazioni, EmbedderFinto(), tmp_path / "dest", tmp_path / "cache")
    for nome in (FILE_CHUNK, FILE_LOCALITA, FILE_MANIFESTO):
        assert b"\r" not in (tmp_path / "dest" / nome).read_bytes(), nome


def test_cli_scarica_il_dump_con_argomenti_nell_ordine_giusto(tmp_path, monkeypatch, capsys):
    from rag_fvg import ingestion
    chiamate = []
    monkeypatch.setattr(ingestion, "CARTELLA_DUMP", tmp_path / "raw")
    monkeypatch.setattr(ingestion, "scarica_dump", lambda destinazione, url, sha256: chiamate.append((destinazione, url, sha256)))
    monkeypatch.setattr(ingestion, "crea_embedder", lambda *a: EmbedderFinto())
    monkeypatch.setattr(ingestion, "esegui_ingestion", lambda *a: Statistiche(0, 0, 0.0))
    monkeypatch.setattr(ingestion, "Corpus", type("C", (), {"da_file": staticmethod(lambda p: type("K", (), {"localita": {}})())}))
    assert ingestion.main([]) == 1  # senza --scarica e senza dump: si ferma
    assert ingestion.main(["--scarica"]) == 0
    from rag_fvg.config import NOME_DUMP, SHA256_DUMP, URL_DUMP
    assert chiamate == [(tmp_path / "raw" / NOME_DUMP, URL_DUMP, SHA256_DUMP)]

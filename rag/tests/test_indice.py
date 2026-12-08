"""`IndiceQdrant` (Task 8.3): stessa interfaccia e stessi numeri di `IndiceMemoria`, su Qdrant `:memory:` o su disco."""
import dataclasses
import uuid

import numpy as np
import pytest
from conftest import DIM_FINTA, corpus_finto
from qdrant_client import QdrantClient

from rag_fvg.embedding import EmbedderFinto, maxsim
from rag_fvg.indice import IndiceQdrant, apri_indice, id_punto
from rag_fvg.ricerca import IndiceMemoria, Motore, Parametri

EMB = EmbedderFinto(dim=DIM_FINTA)
DOMANDE = ["museo a Cividale", "festa della zucca", "parcheggio gratis", "xyz qwerty", "duomo terremoto 1976"]


def _qdrant(chunks, vettori, colbert=None):
    return IndiceQdrant.costruisci(QdrantClient(":memory:"), "t", chunks, vettori, colbert)


def test_somiglianze_uguali_alla_memoria(chunks_finti, vettori_finti):
    q = _qdrant(chunks_finti, vettori_finti)
    m = IndiceMemoria(chunks_finti, vettori_finti)
    for domanda in DOMANDE:
        v = EMB.codifica_query(domanda)
        for a, b in zip(q.somiglianze(v), m.somiglianze(v)):
            assert a.shape == b.shape == (len(chunks_finti),)
            assert np.allclose(a, b, atol=1e-4)


def test_ammessi_limita_i_chunk(chunks_finti, vettori_finti):
    """Fuori dalla maschera il punteggio e' 0, dentro uguale a quello senza maschera."""
    ammessi = np.array([i % 3 == 0 for i in range(len(chunks_finti))])
    v = EMB.codifica_query("festa della zucca a Venzone")
    tutti = IndiceMemoria(chunks_finti, vettori_finti).somiglianze(v)
    for indice in (_qdrant(chunks_finti, vettori_finti), IndiceMemoria(chunks_finti, vettori_finti)):
        for a, pieno in zip(indice.somiglianze(v, ammessi), tutti):
            assert np.all(a[~ammessi] == 0)
            assert np.allclose(a[ammessi], pieno[ammessi], atol=1e-4)


def test_maschera_vuota_non_chiama_qdrant(chunks_finti, vettori_finti, colbert_finti, monkeypatch):
    q = _qdrant(chunks_finti, vettori_finti, colbert_finti)

    def vietata(*a, **kw):
        raise AssertionError("query a Qdrant con nessun chunk ammesso")

    monkeypatch.setattr(q.client, "query_points", vietata)
    nessuno = np.zeros(len(chunks_finti), dtype=bool)
    for a in (*q.somiglianze(EMB.codifica_query("museo"), nessuno), q.colbert(EMB.codifica_colbert_query("museo"), [])):
        assert not a.any()
    denso, lessicale = q.somiglianze(EMB.codifica_query("museo"), nessuno)
    assert denso.shape == lessicale.shape == (len(chunks_finti),)


def test_colbert_uguale_a_maxsim(chunks_finti, vettori_finti, colbert_finti):
    q = _qdrant(chunks_finti, vettori_finti, colbert_finti)
    m = IndiceMemoria(chunks_finti, vettori_finti, colbert_finti)
    mq = EMB.codifica_colbert_query("duomo di Venzone ricostruito")
    atteso = [maxsim(mq, colbert_finti[0]), maxsim(mq, colbert_finti[2])]
    for indice in (q, m):
        assert np.allclose(indice.colbert(mq, [0, 2]), atteso, atol=1e-4)
    candidati = [12, 4, 0, 7]  # l'ordine dei candidati e' quello del risultato
    assert np.allclose(q.colbert(mq, candidati), [maxsim(mq, colbert_finti[i]) for i in candidati], atol=1e-4)
    vuota = EMB.codifica_colbert_query("???")
    assert vuota.shape[0] == 0 and not q.colbert(vuota, [0, 2]).any() and not m.colbert(vuota, [0, 2]).any()


def test_colbert_assente_e_un_errore_chiaro(chunks_finti, vettori_finti):
    mq = EMB.codifica_colbert_query("museo")
    for indice in (_qdrant(chunks_finti, vettori_finti), IndiceMemoria(chunks_finti, vettori_finti)):
        with pytest.raises(ValueError, match="ColBERT"):
            indice.colbert(mq, [0])


def test_punti_con_uuid5_e_payload(chunks_finti, vettori_finti):
    q = _qdrant(chunks_finti, vettori_finti)
    assert q.esiste() and q.conta() == len(chunks_finti)
    c = chunks_finti[4]
    assert id_punto(c.id) == str(uuid.uuid5(uuid.NAMESPACE_URL, c.id))
    p = q.client.retrieve("t", [id_punto(c.id)], with_payload=True)[0]
    assert p.payload["n"] == 4 and p.payload["id"] == c.id and p.payload["localita"] == c.localita


def _apri(chunks, vettori, percorso, colbert=None):
    return apri_indice(chunks, vettori, colbert, "finto", percorso=percorso)


def test_apri_indice_ricrea_se_i_chunk_cambiano(tmp_path, chunks_finti, vettori_finti):
    """Review focus 1: chunk cambiati dopo una correzione -> mai risultati da chunk che non esistono piu'."""
    percorso = tmp_path / "qdrant"
    i = _apri(chunks_finti, vettori_finti, percorso)
    assert i.collezione == "fvg_finto" and i.conta() == len(chunks_finti)
    i.chiudi()
    # chunk tolto
    nuovi, vettori = chunks_finti[1:], vettori_finti[1:]
    i = _apri(nuovi, vettori, percorso)
    assert i.conta() == len(nuovi)
    assert not i.client.retrieve(i.collezione, [id_punto(chunks_finti[0].id)])
    i.chiudi()
    # stesso id, testo corretto: anche questo ricrea
    cambiato = [dataclasses.replace(nuovi[0], testo=nuovi[0].testo + " corretto"), *nuovi[1:]]
    v_cambiati = EMB.codifica_documenti([c.testo for c in cambiato])
    i = _apri(cambiato, v_cambiati, percorso)
    v = EMB.codifica_query("corretto")
    for a, b in zip(i.somiglianze(v), IndiceMemoria(cambiato, v_cambiati).somiglianze(v)):
        assert np.allclose(a, b, atol=1e-4)
    i.chiudi()


def test_apri_indice_riusa_la_collezione_valida(tmp_path, chunks_finti, vettori_finti, colbert_finti, monkeypatch):
    percorso = tmp_path / "qdrant"
    _apri(chunks_finti, vettori_finti, percorso, colbert_finti).chiudi()

    def vietata(*a, **kw):
        raise AssertionError("collezione ricostruita senza motivo")

    monkeypatch.setattr(IndiceQdrant, "costruisci", vietata)
    caricata = []
    i = _apri(chunks_finti, vettori_finti, percorso, lambda: caricata.append(1) or colbert_finti)
    assert not caricata  # i vettori ColBERT (1 GB sul corpus vero) si caricano solo se la collezione va ricreata
    assert i.conta() == len(chunks_finti)
    mq = EMB.codifica_colbert_query("museo")
    assert np.allclose(i.colbert(mq, [10]), [maxsim(mq, colbert_finti[10])], atol=1e-4)
    i.chiudi()


def test_apri_indice_ricrea_se_mancano_i_vettori_colbert(tmp_path, chunks_finti, vettori_finti, colbert_finti):
    percorso = tmp_path / "qdrant"
    _apri(chunks_finti, vettori_finti, percorso).chiudi()  # senza ColBERT
    i = _apri(chunks_finti, vettori_finti, percorso, lambda: colbert_finti)
    mq = EMB.codifica_colbert_query("museo")
    assert np.allclose(i.colbert(mq, [10]), [maxsim(mq, colbert_finti[10])], atol=1e-4)
    i.chiudi()


def test_percorso_gia_in_uso(tmp_path, chunks_finti, vettori_finti):
    """Review focus 4: Qdrant incorporato gia' aperto da un altro processo -> messaggio chiaro, non portalocker."""
    percorso = tmp_path / "qdrant"
    primo = _apri(chunks_finti, vettori_finti, percorso)
    with pytest.raises(RuntimeError, match="già aperto") as e:
        _apri(chunks_finti, vettori_finti, percorso)
    assert "chiudi" in str(e.value).lower() and str(percorso) in str(e.value)
    primo.chiudi()


def _motore(indice):
    return Motore(indice, corpus_finto(), EMB, Parametri(soglia=-1.0, coda=9.0))


def test_motore_con_qdrant_stessi_risultati(chunks_finti, vettori_finti):
    memoria, qdrant = _motore(IndiceMemoria(chunks_finti, vettori_finti)), _motore(_qdrant(chunks_finti, vettori_finti))
    casi = [{"query": d} for d in DOMANDE] + [
        {"query": "cosa vedere", "localita": "Venzone"}, {"query": "eventi a luglio", "localita": "Pordenone"},
        {"query": "museo", "localita": "Trst"}, {"query": "ponte", "vicino_a": "Cividale del Friuli", "raggio_km": 5},
        {"query": "cosa fare se piove", "localita": "Cividale"}, {"query": "feste a gennaio", "localita": "Pordenone"},
        {"query": "aeroporto", "localita": "Bordano"}, {"query": "concerti", "localita": "Pordenone", "mese": 9},
    ]
    for caso in casi:
        a, b = memoria.cerca_luoghi(**caso), qdrant.cerca_luoghi(**caso)
        assert a.keys() == b.keys(), caso
        if "risultati" in a:
            assert [x["id"] for x in a["risultati"]] == [x["id"] for x in b["risultati"]], caso
            assert np.allclose([x["punteggio"] for x in a["risultati"]], [x["punteggio"] for x in b["risultati"]], atol=1e-3)
        else:
            assert a == b


def test_motore_passa_la_maschera_a_somiglianze(chunks_finti, vettori_finti):
    """Con un filtro di localita' l'indice riceve solo i chunk ammessi (in Qdrant: filtro per id)."""
    indice, viste = IndiceMemoria(chunks_finti, vettori_finti), []
    originale = indice.somiglianze
    indice.somiglianze = lambda v, ammessi=None: viste.append(ammessi) or originale(v, ammessi)
    _motore(indice).cerca_luoghi("cosa vedere", localita="Venzone")
    assert viste and all(m is not None and m.sum() == 3 for m in viste)  # le tre schede di "Cosa vedere" a Venzone


def test_apri_indice_chiude_il_client_se_la_costruzione_fallisce(tmp_path, chunks_finti, vettori_finti, monkeypatch):
    """Un errore dopo l'apertura (qui in `costruisci`) non deve lasciare bloccata la cartella di Qdrant incorporato."""
    percorso = tmp_path / "qdrant"

    def guasto(*args, **kwargs):
        raise OSError("disco pieno")

    monkeypatch.setattr(IndiceQdrant, "costruisci", guasto)
    with pytest.raises(OSError, match="disco pieno") as errore:  # il traceback tenuto vivo tiene vivo anche il client
        apri_indice(chunks_finti, vettori_finti, None, "finto", percorso=percorso)
    monkeypatch.undo()
    indice = apri_indice(chunks_finti, vettori_finti, None, "finto", percorso=percorso)  # stesso percorso: deve aprirsi
    assert indice.conta() == len(chunks_finti) and errore.value
    indice.chiudi()


def test_impostazioni_qdrant(monkeypatch):
    from pathlib import Path

    from rag_fvg.config import Impostazioni
    monkeypatch.delenv("RAG_QDRANT_PERCORSO", raising=False)
    monkeypatch.delenv("RAG_QDRANT_URL", raising=False)
    assert (Impostazioni().qdrant_percorso, Impostazioni().qdrant_server) == (Path("data/rag/qdrant"), "")
    monkeypatch.setenv("RAG_QDRANT_PERCORSO", "altrove")
    monkeypatch.setenv("RAG_QDRANT_URL", "http://qdrant:6333")
    assert (Impostazioni().qdrant_percorso, Impostazioni().qdrant_server) == (Path("altrove"), "http://qdrant:6333")


def test_apri_non_ricrea_mai(chunks_finti):
    qdrant_tmp = QdrantClient(":memory:")
    with pytest.raises(ValueError):
        IndiceQdrant.apri(qdrant_tmp, "fvg_inesistente", chunks_finti)
    assert not qdrant_tmp.collection_exists("fvg_inesistente")


def test_apri_collezione_con_altri_chunk(chunks_finti, vettori_finti):
    client = QdrantClient(":memory:")
    IndiceQdrant.costruisci(client, "t", chunks_finti, vettori_finti, None)
    assert IndiceQdrant.apri(client, "t", chunks_finti).conta() == len(chunks_finti)
    with pytest.raises(ValueError, match="chunk"):
        IndiceQdrant.apri(client, "t", chunks_finti[:-1])
    altri = [dataclasses.replace(c, testo=c.testo + " x") if n == 3 else c for n, c in enumerate(chunks_finti)]
    with pytest.raises(ValueError):  # stesso numero di chunk, un testo diverso: `valida()` completo lo vede
        IndiceQdrant.apri(client, "t", altri)

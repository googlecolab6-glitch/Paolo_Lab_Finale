import math
from pathlib import Path

import numpy as np
import pytest

from rag_fvg.embedding import (BgeM3, BgeReranker, EmbedderFinto, RerankerFinto, Vettori, codifica_con_cache,
                               coseno, colbert_con_cache, crea_embedder, maxsim)


def test_finto_deterministico():
    e = EmbedderFinto()
    assert e.codifica_query("lago") == e.codifica_query("lago") and len(e.codifica_query("lago").dense) == 16


def test_finto_normalizzato_e_sparso():
    e = EmbedderFinto()
    v = e.codifica_query("lago di Cavazzo lago")
    assert abs(coseno(v.dense, v.dense) - 1.0) < 1e-9
    assert sum(v.sparse.values()) == 4 and all(isinstance(k, int) for k in v.sparse)
    assert e.ha_sparse and e.dim == 16 and e.conta_token("uno due tre") == 3


def test_finto_parole_comuni_piu_vicine():
    e = EmbedderFinto()
    q, a, b = e.codifica_documenti(["museo del castello", "museo castello Udine", "spiaggia mare sabbia"])
    assert coseno(q.dense, a.dense) > coseno(q.dense, b.dense)


def test_reranker_finto_ordina_in_0_1():
    r = RerankerFinto()
    a, b = r.punteggi("orari grotta gigante", ["Grotta Gigante: orari estivi", "Pizzeria a Grado"])
    assert 0 <= b < a <= 1
    assert r.punteggi("x", []) == []


def test_crea_embedder_nome_sconosciuto(tmp_path):
    assert isinstance(crea_embedder("finto", tmp_path), EmbedderFinto)
    with pytest.raises(ValueError):
        crea_embedder("non-esiste", tmp_path)


class _Contatore(EmbedderFinto):
    def __init__(self):
        super().__init__()
        self.chiamate = []

    def codifica_documenti(self, testi):
        self.chiamate.append(list(testi))
        return super().codifica_documenti(testi)


def test_cache_ricodifica_solo_nuovi_o_cambiati(tmp_path):
    e = _Contatore()
    el = [("a", "museo del castello"), ("b", "spiaggia di Grado"), ("c", "")]
    v1 = codifica_con_cache(e, el, tmp_path)
    assert e.chiamate == [["museo del castello", "spiaggia di Grado", ""]]
    assert v1 == e.codifica_documenti([t for _, t in el])
    e.chiamate.clear()
    # stesso insieme: niente da codificare, vettori identici dopo il giro su disco
    assert codifica_con_cache(e, el, tmp_path) == v1 and e.chiamate == []
    # uno cambiato, uno nuovo, ordine diverso
    el2 = [("d", "baita in montagna"), ("b", "spiaggia di Lignano"), ("a", "museo del castello")]
    v2 = codifica_con_cache(e, el2, tmp_path)
    assert e.chiamate == [["baita in montagna", "spiaggia di Lignano"]]
    assert v2[2] == v1[0] and v2[1] == e.codifica_documenti(["spiaggia di Lignano"])[0]
    assert (tmp_path / f"vettori_{e.nome}.npz").exists()


def test_vettori_tipo():
    assert Vettori([0.1], None).sparse is None


@pytest.mark.lento
def test_bge_m3_dense_e_sparse(cartella_modelli):
    e = crea_embedder("bge-m3", cartella_modelli)
    assert isinstance(e, BgeM3)
    v = e.codifica_query("musei a Trieste")
    assert len(v.dense) == 1024 and v.sparse and e.max_token == 8192
    assert all(isinstance(k, int) for k in v.sparse)
    assert abs(coseno(v.dense, v.dense) - 1.0) < 1e-4 and e.conta_token("musei a Trieste") > 3


@pytest.mark.lento
def test_semantica_minima(cartella_modelli):
    e = crea_embedder("bge-m3", cartella_modelli)
    # Nota: il test del brief ("cosa fare se piove": museo > spiaggia) FALLISCE con bge-m3 vero (coseno 0.37 contro
    # 0.52: la pioggia attira "spiaggia"). Si usa una query tematica; il caso "piove" e' nel report del Task 7.
    q = e.codifica_query("musei a Trieste")
    museo, spiaggia = e.codifica_documenti(["Museo d'arte al chiuso", "Spiaggia all'aperto"])
    assert coseno(q.dense, museo.dense) > coseno(q.dense, spiaggia.dense)


@pytest.mark.lento
def test_reranker_ordina(cartella_modelli):
    r = BgeReranker(cartella_modelli)
    a, b = r.punteggi("orari della Grotta Gigante", ["Grotta Gigante: aperta mar-dom", "Pizzeria a Grado"])
    assert 0 <= b < a <= 1


@pytest.mark.lento
@pytest.mark.xfail(strict=False, reason="Limite noto di bge-m3 (misurato 2026-12-01): per \"cosa fare se piove\" il coseno con "
                   "\"Spiaggia all'aperto\" (0,52) supera quello con \"Museo d'arte al chiuso\" (0,37). Atteso: museo > spiaggia. "
                   "Se passa, il modello (o la versione) e' cambiato: rivedere il caso q04 e il filtro al_coperto.")
def test_semantica_piove_museo_sopra_spiaggia(cartella_modelli):
    e = crea_embedder("bge-m3", cartella_modelli)
    q = e.codifica_query("cosa fare se piove")
    museo, spiaggia = e.codifica_documenti(["Museo d'arte al chiuso", "Spiaggia all'aperto"])
    assert coseno(q.dense, museo.dense) > coseno(q.dense, spiaggia.dense)


class _TokFinto:
    """Tokenizzatore finto: la coppia ha tanti token quanti i caratteri del passaggio (i primi = codice del testo)."""

    def __call__(self, a, b=None, add_special_tokens=True, truncation=None, max_length=None):
        if b is None:  # fase di tokenizzazione separata (query o lista di passaggi)
            if isinstance(a, list):
                return {"input_ids": [[ord(c) for c in t] for t in a]}
            return {"input_ids": [ord(c) for c in a]}
        return {"input_ids": [len(b)] + [1] * (len(b) - 1)}

    def decode(self, ids, **kw):
        return "".join(chr(i) for i in ids)

    def pad(self, lotto, return_tensors=None):
        import torch
        n = max(len(x["input_ids"]) for x in lotto)
        return {"ids": torch.tensor([x["input_ids"] + [0] * (n - len(x["input_ids"])) for x in lotto])}


class _ModelloFinto:
    def __call__(self, ids, return_dict=True):
        from types import SimpleNamespace
        return SimpleNamespace(logits=ids[:, :1].float() / 10.0)  # logit = lunghezza del passaggio / 10


def test_bge_reranker_ordine_di_uscita_uguale_a_quello_di_ingresso():
    r = BgeReranker.__new__(BgeReranker)  # senza caricare il modello vero
    r.max_length, r.batch, r._tok, r._modello = 64, 2, _TokFinto(), _ModelloFinto()
    testi = ["aaa", "a" * 30, "aa", "a" * 12, "a" * 7]  # l'ordinamento interno (per lunghezza) cambia l'ordine
    p = r.punteggi("q", testi)
    attesi = [1 / (1 + math.exp(-len(t) / 10)) for t in testi]
    assert p == pytest.approx(attesi) and r.punteggi("q", []) == []
    r.batch = 5
    assert r.punteggi("q", testi) == pytest.approx(attesi)


RADICE = Path(__file__).resolve().parents[2]
QUERY_LUNGA = ("Siamo una coppia sulla sessantina appassionati di storia romana e longobarda, abbiamo un weekend libero e "
               "partiamo da Udine con la macchina: cosa ci consigli di vedere nei dintorni, tra musei, chiese, siti "
               "archeologici e borghi, e dove possiamo mangiare i piatti tipici friulani senza spendere troppo? ") * 6


def _candidati_reali(emb, n_domande: int = 3):
    """Prime `n_domande` domande del set con i primi 20 chunk per coseno denso (cache dei vettori di bge-m3)."""
    import numpy as np
    import yaml
    from rag_fvg.embedding import codifica_con_cache
    cache = RADICE / "data" / "rag" / "vettori_bge-m3.npz"
    dump, domande = RADICE / "data" / "raw", RADICE / "valutazione" / "domande.yaml"
    if not cache.exists() or not domande.exists() or not any(dump.glob("itwikivoyage-*.xml.bz2")):
        pytest.skip("mancano la cache dei vettori (data/rag/, da valutazione/misure_embedding.py) o il dump")
    import sys
    sys.path.insert(0, str(RADICE / "valutazione"))
    from misure_embedding import prepara
    chunks, qs = prepara()
    vett = codifica_con_cache(emb, [(c.id, c.testo) for c in chunks], cache.parent)  # tutti in cache: nessuna codifica
    D = np.array([v.dense for v in vett])
    out = []
    for q in yaml.safe_load(domande.read_text(encoding="utf-8"))[:n_domande]:
        sc = D @ np.array(emb.codifica_query(q["domanda"]).dense)
        out.append((q["domanda"], [chunks[j].testo for j in np.argsort(-sc)[:20]]))
    return out


@pytest.mark.lento
def test_bge_reranker_uguale_a_flagreranker(cartella_modelli):
    """Punteggi uguali a FlagReranker (normalize=True) entro 1e-4 su 3 domande reali con i loro 20 candidati veri, a
    max_length 1024 e 256; a 256 anche con una query di ~400 token, cosi' il troncamento a 192 token e' attivo."""
    from FlagEmbedding import FlagReranker
    from rag_fvg.embedding import FILE_RERANKER, percorso_modello
    casi = _candidati_reali(crea_embedder("bge-m3", cartella_modelli))
    rif = FlagReranker(str(percorso_modello(cartella_modelli, "BAAI/bge-reranker-v2-m3", FILE_RERANKER)), use_fp16=False)
    for max_length in (1024, 256):
        mio = BgeReranker(cartella_modelli, max_length=max_length)
        domande = [d for d, _ in casi]
        if max_length == 256:
            assert len(mio._tok(QUERY_LUNGA, add_special_tokens=False)["input_ids"]) > 2 * (max_length * 3 // 4)
            domande.append(QUERY_LUNGA)
        for q in domande:
            testi = casi[0][1] if q is QUERY_LUNGA else dict(casi)[q]
            atteso = rif.compute_score([[q, t] for t in testi], batch_size=16, max_length=max_length, normalize=True)
            diff = max(abs(a - b) for a, b in zip(atteso, mio.punteggi(q, testi)))
            print(f"DIFFMAX ml={max_length} {'query lunga' if q is QUERY_LUNGA else q[:30]!r}: {diff:.2e}")
            assert diff < 1e-4


def test_finto_colbert_una_riga_per_parola():
    e = EmbedderFinto()
    m = e.codifica_colbert(["museo del vino"])[0]
    assert e.ha_colbert and m.shape == (3, 16) and np.allclose(np.linalg.norm(m, axis=1), 1)


def test_maxsim_testo_uguale_vale_uno():
    e = EmbedderFinto()
    assert maxsim(e.codifica_colbert_query("museo"), e.codifica_colbert(["museo"])[0]) == pytest.approx(1.0)


def test_maxsim_query_vuota():
    assert maxsim(np.zeros((0, 16), np.float32), np.ones((2, 16), np.float32)) == 0.0


def test_colbert_query_senza_parole():
    e = EmbedderFinto()
    q = e.codifica_colbert_query("???")
    assert q.shape == (0, 16) and maxsim(q, e.codifica_colbert(["museo"])[0]) == 0.0


def test_cache_colbert_identica(tmp_path):
    e, el = EmbedderFinto(), [("a", "museo"), ("b", "spiaggia di Grado")]
    prima = colbert_con_cache(e, el, tmp_path)
    dopo = colbert_con_cache(e, el, tmp_path)
    assert all(np.array_equal(x, y) for x, y in zip(prima, dopo))
    assert [m.dtype for m in dopo] == [np.float32, np.float32] and dopo[1].shape == (3, 16)


def test_cache_colbert_ricodifica_solo_cambiati(tmp_path):
    class Contatore(EmbedderFinto):
        def __init__(self):
            super().__init__()
            self.viste = []

        def codifica_colbert(self, testi):
            self.viste += testi
            return super().codifica_colbert(testi)

    e = Contatore()
    colbert_con_cache(e, [("a", "museo"), ("b", "spiaggia")], tmp_path)
    colbert_con_cache(e, [("a", "museo"), ("b", "spiaggia di Grado")], tmp_path)
    assert e.viste == ["museo", "spiaggia", "spiaggia di Grado"]


@pytest.mark.lento
def test_bge_m3_colbert(cartella_modelli):
    e = crea_embedder("bge-m3", cartella_modelli)
    q = e.codifica_colbert_query("musei a Trieste")
    museo, spiaggia = e.codifica_colbert(["Museo Revoltella, galleria d'arte a Trieste", "Spiaggia libera di Grado"])
    assert q.shape[1] == 1024 and maxsim(q, museo) > maxsim(q, spiaggia)
    assert np.allclose(np.linalg.norm(museo, axis=1), 1, atol=1e-4)
    assert maxsim(e.codifica_colbert_query("???"), museo) <= 1.0  # nessun crash con la query senza parole

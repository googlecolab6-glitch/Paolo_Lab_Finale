import re
import statistics
from collections import Counter
from pathlib import Path

import pytest

from rag_fvg.chunking import ParametriChunk, assegna_id, chunk_corpus, chunk_pagina
from rag_fvg.corpus import costruisci_corpus
from rag_fvg.dump import Pagina, leggi_pagine
from rag_fvg.geo import carica_comuni
from rag_fvg.wikitext import Blocco, analizza_pagina

DUMP_VERO = Path(__file__).resolve().parents[2] / "data" / "raw" / "itwikivoyage-20261101-pages-articles.xml.bz2"
CIVIDALE = (Path(__file__).parent / "fixtures" / "cividale.wiki").read_text(encoding="utf-8")
PAR = ParametriChunk()


def parole(t: str) -> int:  # contatore finto: 1 token = 1 parola
    return len(t.split())


def _cividale(corpus):
    return assegna_id(chunk_pagina("Cividale del Friuli", analizza_pagina(CIVIDALE), corpus, parole, PAR))


@pytest.fixture
def chunks_cividale(corpus_piccolo):
    return _cividale(corpus_piccolo)


@pytest.fixture
def chunks_lunghi(corpus_piccolo):
    frasi = [" ".join(f"p{i}_{j}" for j in range(19)) + "." for i in range(30)]  # 30 frasi da 20 parole
    blocco = Blocco("Da sapere", None, " ".join(frasi), [])
    return assegna_id(chunk_pagina("Cividale del Friuli", [blocco], corpus_piccolo, parole, PAR))


@pytest.fixture
def chunks_regione(corpus_piccolo):
    testo = "* Mittelfest - A [[Cividale del Friuli]] in luglio.\n* Festa del fiume - A Cormons in agosto."
    blocchi = [Blocco("Eventi e feste", None, testo, [])]
    return assegna_id(chunk_pagina("Friuli-Venezia Giulia", blocchi, corpus_piccolo, parole, PAR, carica_comuni()))


def test_una_scheda_un_chunk_con_intestazione(chunks_cividale):
    t = next(c for c in chunks_cividale if c.nome == "Tempietto longobardo")
    assert t.tipo == "scheda" and t.testo.startswith("Cividale del Friuli › Cosa vedere\n")
    assert "Oratorio di Santa Maria in Valle" in t.testo and t.coordinate_approssimative is False


def test_scheda_senza_coordinate_prende_quelle_del_paese(chunks_cividale):
    c = next(c for c in chunks_cividale if c.nome == "Al Campanile")
    assert (c.lat, c.lon) == (46.0905, 13.435) and c.coordinate_approssimative
    assert c.info == {"sito": "http://alcampanile.com", "indirizzo": "Via G. B. Candotti 4"}
    assert c.al_coperto == "sì" and c.citata_in == [] and c.fonte_pagina == "Cividale del Friuli"


def test_testo_libero_senza_al_coperto_ne_mesi(chunks_cividale):
    testi = [c for c in chunks_cividale if c.tipo == "testo"]
    assert testi and all(c.al_coperto is None and c.nome is None for c in testi)
    assert all(c.mesi == [] for c in testi if c.sezione != "Eventi e feste")


def test_testo_libero_rispetta_lunghezza_e_sezioni(chunks_lunghi):
    testi = [c for c in chunks_lunghi if c.tipo == "testo"]
    assert len(testi) >= 3
    assert all(len(c.testo.split()) <= 250 + 12 for c in testi)  # 12 = intestazione
    assert len({(c.sezione, c.sottosezione) for c in testi}) == len({c.testo.split("\n")[0] for c in testi})


def test_mai_a_cavallo_di_sezioni(corpus_piccolo):
    blocchi = [Blocco("A", None, "uno due tre.", []), Blocco("B", "x", "quattro cinque.", [])]
    c = chunk_pagina("Cividale del Friuli", blocchi, corpus_piccolo, parole, PAR)
    assert [x.testo for x in c] == ["Cividale del Friuli › A\nuno due tre.", "Cividale del Friuli › B › x\nquattro cinque."]


def test_taglio_su_paragrafo(corpus_piccolo):
    def par(k):
        return " ".join(["w"] * 120) + f" fine{k}."

    blocco = Blocco("Da sapere", None, f"{par(1)}\n\n{par(2)}\n\n{par(3)}", [])
    c = chunk_pagina("Cividale del Friuli", [blocco], corpus_piccolo, parole, ParametriChunk(token=250, overlap=0.0))
    assert [x.testo.count("fine") for x in c] == [2, 1]
    assert "\n\n" in c[0].testo


def test_overlap(chunks_lunghi):
    # Variante del test del brief: con frasi da 20 parole servono 2 frasi per coprire il 15% (37,5 parole),
    # quindi B riparte dalle ultime k >= 1 frasi di A, non da una sola.
    a, b = [c for c in chunks_lunghi if c.tipo == "testo" and c.sezione == "Da sapere"][:2]
    frasi_a = re.split(r"(?<=[.!?])\s+", a.testo.split("\n", 1)[1])
    corpo_b = b.testo.split("\n", 1)[1]
    k = next(k for k in range(1, len(frasi_a)) if corpo_b.startswith(" ".join(frasi_a[-k:])))
    ripetuto = " ".join(frasi_a[-k:])
    assert len(ripetuto.split()) >= 0.15 * 250       # almeno il 15%
    assert len(ripetuto.split()) <= 0.15 * 250 * 2   # ma non molto di più
    assert len(frasi_a) > k                           # B non ripete tutto A


def _frasi_da_20(prefisso, n):
    return " ".join(" ".join(f"{prefisso}{i}_{j}" for j in range(19)) + "." for i in range(n))


def _corpo(c):
    return c.testo.split("\n", 1)[1]


def _ripetuto_tra(a, b):
    """Parole che B riprende dalla coda di A (B inizia con un suffisso di A, in parole)."""
    pa, pb = _corpo(a).split(), _corpo(b).split()
    return max(k for k in range(len(pb) + 1) if k <= len(pa) and pa[len(pa) - k:] == pb[:k])


def test_overlap_limitato_con_paragrafi_interi(corpus_piccolo):
    blocco = Blocco("Da sapere", None, _frasi_da_20("a", 10) + "\n\n" + _frasi_da_20("b", 5), [])  # 200 + 100 parole
    a, b = chunk_pagina("Cividale del Friuli", [blocco], corpus_piccolo, parole, PAR)
    assert 0.15 * 250 <= _ripetuto_tra(a, b) <= 0.15 * 250 * 2
    frasi_a = re.split(r"(?<=[.!?])\s+", _corpo(a))
    assert _corpo(b).startswith(" ".join(frasi_a[-2:]))  # riparte da frasi intere di A


def test_overlap_limitato_con_paragrafo_e_coda_corta(corpus_piccolo):
    blocco = Blocco("Da sapere", None, _frasi_da_20("a", 10) + "\n\n" + _frasi_da_20("b", 2) + "\n\n" + _frasi_da_20("c", 5), [])
    a, b = chunk_pagina("Cividale del Friuli", [blocco], corpus_piccolo, parole, PAR)[:2]  # 200 + 40 + 100
    assert 0.15 * 250 <= _ripetuto_tra(a, b) <= 0.15 * 250 * 2


def test_overlap_limitato_con_paragrafo_di_una_frase(corpus_piccolo):
    una_frase = " ".join(f"w{i}" for i in range(199)) + "."  # 200 parole, una sola frase
    blocco = Blocco("Da sapere", None, una_frase + "\n\n" + _frasi_da_20("b", 5), [])
    a, b = chunk_pagina("Cividale del Friuli", [blocco], corpus_piccolo, parole, PAR)
    assert _ripetuto_tra(a, b) == 0 and _corpo(b).startswith("b0_0")  # ripeterla a meta' farebbe iniziare B a meta' frase


def test_overlap_solo_frasi_intere(corpus_piccolo):
    lunga, corta = " ".join(f"w{i}" for i in range(100)) + ".", "Una frase breve."
    blocco = Blocco("Da sapere", None, f"{_frasi_da_20('a', 5)} {lunga} {corta}\n\n{_frasi_da_20('b', 5)}", [])
    b = chunk_pagina("Cividale del Friuli", [blocco], corpus_piccolo, parole, PAR)[1]
    assert _corpo(b).startswith("Una frase breve.")  # la frase lunga non entra nella sovrapposizione: non se ne riprende un pezzo


def test_frase_gigante_spezzata_per_parole(corpus_piccolo):
    blocco = Blocco("Da sapere", None, " ".join(["w"] * 600), [])
    c = chunk_pagina("Cividale del Friuli", [blocco], corpus_piccolo, parole, ParametriChunk(token=250, overlap=0.15))
    assert len(c) >= 3 and all(len(x.testo.split()) <= 250 + 12 for x in c)


def test_id_stabili_e_unici(corpus_piccolo, chunks_cividale):
    ids = [c.id for c in chunks_cividale]
    assert len(ids) == len(set(ids)) and "Cividale_del_Friuli#Cosa_vedere#1" in ids
    assert ids == [c.id for c in _cividale(corpus_piccolo)]


def test_evento_regionale_attribuito(chunks_regione):
    m = next(c for c in chunks_regione if "Mittelfest" in c.testo)
    assert m.localita == "Cividale del Friuli" and m.fonte_pagina == "Friuli-Venezia Giulia" and m.mesi == [7]
    assert m.url.endswith("/Friuli-Venezia_Giulia")
    assert m.testo.startswith("Cividale del Friuli › Eventi e feste\n")
    assert m.id == "Cividale_del_Friuli#Eventi_e_feste#1"


def test_evento_regionale_senza_localita_con_comune(chunks_regione):
    e = next(c for c in chunks_regione if "Festa del fiume" in c.testo)
    assert e.localita == "Friuli-Venezia Giulia" and e.luoghi_citati == ["Cormons"] and e.mesi == [8]
    assert e.lat is not None and e.coordinate_approssimative is False
    assert e.testo.splitlines()[-1].startswith("Cormons (GO)")  # dettaglio di posizione, indicizzato col testo


def test_eventi_regionali_dopo_quelli_della_localita(corpus_piccolo):
    """Nel corpus gli eventi attribuiti seguono i chunk "Eventi e feste" della pagina della localita'."""
    regionale = Pagina(
        "Friuli-Venezia Giulia",
        "Regione.\n\n== Eventi e feste ==\n* Mittelfest - A [[Cividale del Friuli]] in luglio.", None,
    )
    corpus_piccolo.pagine["Cividale del Friuli"] = Pagina("Cividale del Friuli", CIVIDALE, None)
    corpus_piccolo.pagine["Friuli-Venezia Giulia"] = regionale
    chunks = chunk_corpus(corpus_piccolo, parole, PAR, carica_comuni())
    ev_loc = [c for c in chunks if c.localita == "Cividale del Friuli" and c.sezione == "Eventi e feste"]
    assert len(ev_loc) >= 2 and len({c.id for c in ev_loc}) == len(ev_loc)
    assert ev_loc[-1].fonte_pagina == "Friuli-Venezia Giulia" and ev_loc[-1].id.endswith(f"#{len(ev_loc)}")
    assert len({c.id for c in chunks}) == len(chunks)


def test_quartiere_ha_localita_madre(corpus_piccolo):
    chunks = chunk_pagina(
        "Centro di Trieste", analizza_pagina(corpus_piccolo.pagine["Centro di Trieste"].testo), corpus_piccolo, parole, PAR
    )
    assert chunks and all(c.localita_madre == "Trieste" for c in chunks)
    opicina = chunk_pagina("Opicina", analizza_pagina(corpus_piccolo.pagine["Opicina"].testo), corpus_piccolo, parole, PAR)
    assert all(c.localita_madre == "Trieste" for c in opicina)
    assert all(c.localita_madre is None for c in _cividale(corpus_piccolo))


def test_payload(chunks_cividale):
    p = chunks_cividale[0].payload()
    assert p["id"] == chunks_cividale[0].id and set(p) >= {"localita", "sezione", "url", "mesi", "citata_in", "info"}


@pytest.mark.lento
def test_chunk_corpus_dump_vero():
    if not DUMP_VERO.exists():
        pytest.skip("dump vero non presente in data/raw")
    corpus = costruisci_corpus(leggi_pagine(DUMP_VERO))
    chunks = chunk_corpus(corpus, parole, PAR, carica_comuni())
    assert len({c.id for c in chunks}) == len(chunks)
    testi = [c for c in chunks if c.tipo == "testo"]
    lung = sorted(len(c.testo.split()) for c in testi)
    per_loc = Counter(c.localita for c in chunks)
    reg = [c for c in chunks if c.fonte_pagina == "Friuli-Venezia Giulia" and c.sezione == "Eventi e feste"]
    fvg = "Friuli-Venezia Giulia"
    print(
        f"\nchunk totali {len(chunks)}; schede {sum(c.tipo == 'scheda' for c in chunks)}; testo {len(testi)}"
        f"\nchunk per localita' min/mediana/max: {min(per_loc.values())}/{statistics.median(per_loc.values())}/"
        f"{max(per_loc.values())} su {len(per_loc)} localita'"
        f"\nparole testo (con intestazione) min/mediana/p95/max: "
        f"{lung[0]}/{statistics.median(lung)}/{lung[int(len(lung) * .95)]}/{lung[-1]}"
        f"\nchunk con mesi {sum(bool(c.mesi) for c in chunks)}; "
        f"al_coperto {dict(Counter(c.al_coperto for c in chunks if c.tipo == 'scheda'))}"
        f"\neventi regionali {len(reg)}: attribuiti {sum(c.localita != fvg for c in reg)}, "
        f"alla regione con comune {sum(c.localita == fvg and not c.coordinate_approssimative and c.lat is not None for c in reg)}, "
        f"alla regione senza coordinate proprie {sum(c.localita == fvg and c.lat is None for c in reg)}"
    )


def test_mesi_del_testo_eventi_riga_per_riga(corpus_piccolo):
    """Task 6 bis (e): la stagione si ignora solo nella riga che ha un mese, non in tutto il chunk."""
    testo = ("* Mittelciok - fiera del cioccolato, a dicembre.\n"
             "* Sagre - durante tutti i weekend estivi.\n"
             "* Invito di Primavera - in marzo.")
    c = chunk_pagina("Cividale del Friuli", [Blocco("Eventi e feste", None, testo, [])], corpus_piccolo, parole, PAR)
    assert c[0].mesi == [3, 6, 7, 8, 12]


def test_chunk_andata_e_ritorno(chunks_finti, tmp_path):
    from rag_fvg.chunking import carica_chunk, salva_chunk
    salva_chunk(chunks_finti, tmp_path / "chunks.jsonl")
    assert carica_chunk(tmp_path / "chunks.jsonl") == chunks_finti   # dataclass uguali campo per campo, accenti compresi
    assert len((tmp_path / "chunks.jsonl").read_text(encoding="utf-8").splitlines()) == len(chunks_finti)

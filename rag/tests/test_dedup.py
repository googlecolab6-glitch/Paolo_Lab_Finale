from collections import Counter
from pathlib import Path

import pytest

from rag_fvg.chunking import Chunk, ParametriChunk, chunk_corpus
from rag_fvg.corpus import costruisci_corpus, normalizza
from rag_fvg.dedup import SOGLIA_KM, deduplica
from rag_fvg.dump import Pagina, leggi_pagine
from rag_fvg.geo import carica_comuni

DUMP_VERO = Path(__file__).resolve().parents[2] / "data" / "raw" / "itwikivoyage-20261101-pages-articles.xml.bz2"

# localita' del test: (titolo, lat, lon); corpus dedicato, la fixture corpus_piccolo non le ha
LOCALITA = [
    ("Sauris", 46.4, 12.7), ("Venzone", 46.35, 13.1), ("Aquileia", 45.77, 13.37),
    ("Carso triestino", 45.75, 13.7), ("Borgo Grotta Gigante", 45.7093, 13.7640),
    ("Udine", 46.0656, 13.2384), ("Gorizia", 45.9440, 13.6290),
]


@pytest.fixture(scope="module")
def corpus_dedup():
    pagine = [
        Pagina(t, "{{QuickbarCity\n| Regione = [[Friuli-Venezia Giulia]]\n| Lat = %s\n| Long = %s\n}}\nIntro.\n" % (lat, lon), None)
        for t, lat, lon in LOCALITA
    ]
    return costruisci_corpus(pagine)


def scheda(nome, localita, lat, lon, sezione="Cosa vedere", info=None, approssimative=None):
    if approssimative is None:
        approssimative = lat is None
    return Chunk(
        id="", tipo="scheda", localita=localita, localita_madre=None, sezione=sezione, sottosezione=None,
        url=f"https://it.wikivoyage.org/wiki/{localita}", testo=f"{nome} a {localita}", nome=nome,
        lat=lat, lon=lon, coordinate_approssimative=approssimative, info=dict(info or {}),
    )


def chunk_testo(localita, sezione="Cosa vedere"):
    return Chunk(
        id="", tipo="testo", localita=localita, localita_madre=None, sezione=sezione, sottosezione=None,
        url="u", testo="testo libero", nome=None, lat=None, lon=None, coordinate_approssimative=True,
    )


def test_aeroporto_in_tre_pagine_diventa_uno(corpus_dedup):
    out = deduplica([scheda("Aeroporto Friuli-Venezia Giulia", loc, 45.8275, 13.4722) for loc in ("Sauris", "Venzone", "Aquileia")], corpus_dedup)
    assert len(out) == 1 and sorted([out[0].localita] + out[0].citata_in) == ["Aquileia", "Sauris", "Venzone"]


def test_copia_tenuta_e_la_pagina_piu_vicina(corpus_dedup):
    out = deduplica([scheda("Grotta Gigante", "Carso triestino", 45.7093, 13.7640), scheda("Grotta Gigante", "Borgo Grotta Gigante", 45.7093, 13.7640)], corpus_dedup)
    assert out[0].localita == "Borgo Grotta Gigante" and out[0].citata_in == ["Carso triestino"]
    assert out[0].url.endswith("Borgo Grotta Gigante") and out[0].id == "Borgo_Grotta_Gigante#Cosa_vedere#1"


def test_stesso_nome_lontano_non_si_fonde(corpus_dedup):
    out = deduplica([scheda("Castello", "Udine", 46.0656, 13.2384), scheda("Castello", "Gorizia", 45.9440, 13.6290)], corpus_dedup)
    assert len(out) == 2


def test_senza_coordinate_proprie_solo_stessa_localita(corpus_dedup):
    a = scheda("Poste italiane", "Sauris", None, None)
    b = scheda("Poste italiane", "Venzone", None, None)
    assert len(deduplica([a, b], corpus_dedup)) == 2
    c = scheda("Poste italiane", "Sauris", None, None, sezione="Servizi")
    out = deduplica([a, c], corpus_dedup)
    assert len(out) == 1 and out[0].citata_in == []


def test_coordinate_approssimative_non_sono_proprie(corpus_dedup):
    # stesse coordinate (quelle di pagina) ma approssimative: localita' diverse non si fondono
    a = scheda("Mercato", "Sauris", 46.4, 12.7, approssimative=True)
    b = scheda("Mercato", "Venzone", 46.4, 12.7, approssimative=True)
    assert len(deduplica([a, b], corpus_dedup)) == 2


def test_nome_normalizzato(corpus_dedup):
    a = scheda("Chiesa di San Giorgio", "Sauris", 46.0, 13.0)
    b = scheda("  chiesa di  SAN giorgìo", "Venzone", 46.0, 13.0)
    assert len(deduplica([a, b], corpus_dedup)) == 1


def test_soglia_ancora_sul_primo(corpus_dedup):
    # b a 0,08 km da a; c a 0,08 km da b ma 0,16 km da a: c non entra nel gruppo di a (niente catene)
    dlat = 0.08 / 111.19
    a = scheda("Pozzo", "Sauris", 46.0, 13.0)
    b = scheda("Pozzo", "Venzone", 46.0 + dlat, 13.0)
    c = scheda("Pozzo", "Aquileia", 46.0 + 2 * dlat, 13.0)
    out = deduplica([a, b, c], corpus_dedup)
    assert [x.localita for x in out] == ["Venzone", "Aquileia"]
    assert out[0].citata_in == ["Sauris"] and out[1].citata_in == []
    assert SOGLIA_KM == 0.1


def test_info_unita_ordine_e_id(corpus_dedup):
    a = scheda("Aeroporto", "Sauris", 45.8, 13.5, info={"orari": "8-20"})
    mezzo = chunk_testo("Sauris")
    b = scheda("Aeroporto", "Venzone", 45.8, 13.5, info={"orari": "9-19", "tel": "123"})
    altro = scheda("Museo", "Aquileia", 45.77, 13.37)
    fine = chunk_testo("Venzone")
    out = deduplica([a, mezzo, b, altro, fine], corpus_dedup)
    # Venzone e' piu' vicina di Sauris a (45.8, 13.5): la copia tenuta sta al posto di b
    assert [c.nome for c in out] == [None, "Aeroporto", "Museo", None]
    aer = out[1]
    assert aer.localita == "Venzone" and aer.citata_in == ["Sauris"]
    assert aer.info == {"orari": "9-19", "tel": "123"}
    assert [c.id for c in out] == ["Sauris#Cosa_vedere#1", "Venzone#Cosa_vedere#1", "Aquileia#Cosa_vedere#1", "Venzone#Cosa_vedere#2"]
    assert out[0].testo == mezzo.testo and out[0].tipo == "testo"


def test_parita_prima_in_ordine(corpus_dedup):
    # localita' fuori corpus: stessa distanza (nessuna) per entrambe, vince la prima
    out = deduplica([scheda("X", "Fuori A", 10.0, 10.0), scheda("X", "Fuori B", 10.0, 10.0)], corpus_dedup)
    assert out[0].localita == "Fuori A" and out[0].citata_in == ["Fuori B"]


def test_info_mancanti_riempiti_senza_sovrascrivere(corpus_dedup):
    a = scheda("Y", "Udine", 46.0656, 13.2384, info={"sito": "a"})
    b = scheda("Y", "Gorizia", 46.0656, 13.2384, info={"sito": "b", "tel": "1"})
    out = deduplica([a, b], corpus_dedup)
    assert out[0].localita == "Udine" and out[0].info == {"sito": "a", "tel": "1"}


@pytest.mark.lento
def test_dedup_dump_vero():
    if not DUMP_VERO.exists():
        pytest.skip("dump vero non presente in data/raw")
    corpus = costruisci_corpus(leggi_pagine(DUMP_VERO))
    prima = chunk_corpus(corpus, lambda t: len(t.split()), ParametriChunk(), carica_comuni())
    dopo = deduplica(prima, corpus)
    s_prima = [c for c in prima if c.tipo == "scheda"]
    s_dopo = [c for c in dopo if c.tipo == "scheda"]
    fuse = [c for c in s_dopo if c.citata_in]
    top = sorted(fuse, key=lambda c: -len(c.citata_in))[:10]
    nomi = Counter(normalizza(c.nome) for c in s_dopo if c.nome)
    simili = {n: k for n, k in nomi.items() if "castello" in n and k > 1}
    print(
        f"\nschede prima/dopo {len(s_prima)}/{len(s_dopo)}; gruppi fusi {len(fuse)}"
        f"\nchunk totali prima/dopo {len(prima)}/{len(dopo)}"
        "\ntop 10 per copie:\n" + "\n".join(f"  {c.nome!r}: {len(c.citata_in) + 1} copie, tenuta {c.localita}" for c in top)
        + f"\nschede 'castello'-simili con stesso nome rimaste separate: {simili}"
        + f"\n'Castello' esatto: {nomi.get('castello', 0)} schede dopo il dedup"
    )
    assert len({c.id for c in dopo}) == len(dopo)
    assert len(dopo) <= len(prima)

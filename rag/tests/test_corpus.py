from pathlib import Path

import pytest

from rag_fvg.corpus import Corpus, costruisci_corpus, normalizza
from rag_fvg.dump import Pagina, leggi_pagine

DUMP_VERO = Path(__file__).resolve().parents[2] / "data" / "raw" / "itwikivoyage-20261101-pages-articles.xml.bz2"


def _pagina(titolo, intro, lat=None, lon=None, regione=None, area=False, stato=None):
    campi = []
    if stato:
        campi.append(f"| Stato = {stato}")
    if regione:
        campi.append(f"| Regione = [[{regione}]]")
    if lat is not None:
        campi.append(f"| Lat = {lat}\n| Long = {lon}")
    modello = "QuickbarRegion" if area else "QuickbarCity"
    return Pagina(titolo, "{{" + modello + "\n" + "\n".join(campi) + "\n}}\n" + intro + "\n\n== Da sapere ==\nTesto.", None)


def _redirect(titolo, a):
    return Pagina(titolo, f"#REDIRECT [[{a}]]", a)


@pytest.fixture
def corpus_piccolo():
    fvg = "Friuli-Venezia Giulia"
    return costruisci_corpus([
        _pagina("Cividale del Friuli", "'''Cividale''' è una città.", 46.0905, 13.435, fvg),
        _pagina("Trieste", "'''Trieste''' è il capoluogo.", 45.65, 13.78, fvg),
        _pagina("Centro di Trieste", "'''Centro''' è un distretto della città di [[Trieste]].", 45.648, 13.767, fvg),
        _pagina("Opicina", "'''Opicina''' è una frazione di [[Trieste]].", 45.69, 13.79, fvg),
        _pagina("Prosecco", "'''Prosecco''' è una frazione di [[Opicina]].", 45.7, 13.75, fvg),
        _pagina("Gorizia", "'''Gorizia''' è una città.", 45.94, 13.62, fvg),
        _pagina("Grado (Italia)", "'''Grado''' è un'isola.", 45.68, 13.39, fvg),
        _pagina("Collio", "Il '''Collio''' è una zona di vini.", 45.95, 13.55),
        _pagina("Venezia", "'''Venezia''' è una città.", 45.4375, 12.3358, "Veneto"),
        _pagina("Dolomiti", "Le '''Dolomiti''' sono montagne.", 46.4, 12.0, "Veneto, Friuli-Venezia Giulia"),
        _pagina("Carso triestino", "Il '''Carso''' è un altopiano sopra [[Trieste]].", 45.75, 13.7, fvg, area=True),
        _pagina("Duino", "'''Duino''' è un centro del [[Friuli-Venezia Giulia]].", 45.77, 13.61, fvg),
        _pagina("Friuli-Venezia Giulia", "Regione a statuto speciale.", None, None),
        _pagina("Nova Gorica", "'''Nova Gorica''' è in Slovenia.", 45.95, 13.6, stato="[[Slovenia]]"),
        _pagina("Zona di confine", "Zona tra Italia e Slovenia.", 45.95, 13.55, stato="[[Italia]], [[Slovenia]]"),
        _pagina("Lignano Sabbiadoro", "'''Lignano''' è una località.", 45.69, 13.13, fvg),
        _pagina("Lignano Riviera", "'''Riviera''' è una località.", 45.68, 13.12, fvg),
        _pagina("Borgo del Carso", "'''Borgo''' è una frazione di [[Carso triestino]].", 45.74, 13.68, fvg),
        _pagina("Bled", "'''Bled''' è in Slovenia.", 46.3683, 14.1146),
        _pagina("Misto", "Pagina con più regioni.", 46.0, 13.4, "Veneto e Friuli-Venezia Giulia"),
        _redirect("Trst", "Trieste"),
        _redirect("Grado", "Grado (Italia)"),
        _redirect("Lido", "Venezia"),
    ])


def test_selezione(corpus_piccolo):
    assert set(corpus_piccolo.localita) >= {"Cividale del Friuli", "Trieste", "Centro di Trieste", "Friuli-Venezia Giulia"}
    assert "Venezia" not in corpus_piccolo.localita and "Dolomiti" not in corpus_piccolo.localita


def test_pagina_senza_regione_ma_nel_poligono_entra(corpus_piccolo):
    assert "Collio" in corpus_piccolo.localita
    assert "Bled" not in corpus_piccolo.localita  # senza regione ma fuori dal poligono


def test_stato_estero_dichiarato_esclude(corpus_piccolo):
    assert "Nova Gorica" not in corpus_piccolo.localita  # dentro il poligono ma Stato = Slovenia
    assert "Zona di confine" in corpus_piccolo.localita  # dichiara anche l'Italia (come Collio (territorio))


def test_regioni_multiple_spezzate(corpus_piccolo):
    assert "Misto" in corpus_piccolo.localita  # tra le regioni dichiarate c'è il FVG


def test_redirect_non_sono_localita(corpus_piccolo):
    assert "Trst" not in corpus_piccolo.localita and "Lido" not in corpus_piccolo.alias


def test_localita_url_e_coordinate(corpus_piccolo):
    loc = corpus_piccolo.localita["Cividale del Friuli"]
    assert loc.url == "https://it.wikivoyage.org/wiki/Cividale_del_Friuli"
    assert (loc.lat, loc.lon) == (46.0905, 13.435)
    assert corpus_piccolo.localita["Friuli-Venezia Giulia"].lat is None


def test_risolvi_alias_e_varianti(corpus_piccolo):
    r = corpus_piccolo.risolvi
    assert r("Trst") == r("trieste") == "Trieste"
    assert r("Grado") == "Grado (Italia)"
    assert r("gorizzia") == "Gorizia"
    assert r("Cormons") is None and r("Bled") is None


def test_risolvi_prefisso_unico(corpus_piccolo):
    r = corpus_piccolo.risolvi
    assert r("Cividale") == "Cividale del Friuli"
    assert r("CIVIDALE") == r("cividale del friuli") == "Cividale del Friuli"
    assert r("Lignano") is None  # prefisso di due località: ambiguo
    assert r("Civ") is None  # troppo corto


def test_suggerimenti(corpus_piccolo):
    assert "Gorizia" in corpus_piccolo.suggerisci("Goriza")


def test_figlie_di_trieste(corpus_piccolo):
    assert {"Centro di Trieste", "Opicina"} <= corpus_piccolo.figlie("Trieste")
    assert "Duino" not in corpus_piccolo.figlie("Carso triestino")
    assert corpus_piccolo.localita["Borgo del Carso"].madre is None  # "frazione di [[Carso triestino]]": area
    assert corpus_piccolo.figlie("Carso triestino") == set()  # le aree non sono madri
    assert corpus_piccolo.localita["Opicina"].madre == "Trieste"
    assert "Prosecco" in corpus_piccolo.figlie("Trieste")  # discendenti indiretti
    assert corpus_piccolo.figlie("Inesistente") == set()


def test_normalizza():
    assert normalizza("  Città   di  UDINE ") == "citta di udine"


@pytest.mark.lento
def test_corpus_dump_vero():
    if not DUMP_VERO.exists():
        pytest.skip("dump vero non presente in data/raw")
    c = costruisci_corpus(leggi_pagine(DUMP_VERO))
    assert isinstance(c, Corpus)
    assert 130 <= len(c.localita) <= 160
    assert {"Opicina", "Centro di Trieste", "Collio (territorio)"} <= set(c.localita)
    assert "Venezia" not in c.localita and "Dolomiti" not in c.localita
    assert {"Centro di Trieste", "Periferia nord di Trieste", "Opicina"} <= c.figlie("Trieste")
    assert "Collio" not in c.localita  # pagina di disambiguazione
    # "Collio (Italia)" (Lombardia) e "Collio (Slovenia)" non sono nel corpus: la base "Collio" e' univoca
    assert c.risolvi("Collio") == "Collio (territorio)"
    assert c.risolvi("Cividale") == "Cividale del Friuli"

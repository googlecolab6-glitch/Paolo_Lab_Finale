from pathlib import Path

import pytest

from rag_fvg.corpus import Corpus, costruisci_corpus, normalizza
from rag_fvg.dump import leggi_pagine

DUMP_VERO = Path(__file__).resolve().parents[2] / "data" / "raw" / "itwikivoyage-20261101-pages-articles.xml.bz2"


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


def test_prefisso_mai_verso_aree(corpus_piccolo):
    """Task 6 bis (a): "Venezia" non deve diventare "Venezia Giulia" (area). Qui l'area e' "Carso triestino"."""
    assert corpus_piccolo.risolvi("Carso") is None
    assert corpus_piccolo.risolvi("Carso triestino") == "Carso triestino"  # il nome intero resta valido
    assert "Carso triestino" in corpus_piccolo.suggerisci("Carso")


def test_prefisso_con_trattino():
    """Task 6 bis (a): "Malborghetto" -> "Malborghetto-Valbruna" (il trattino separa le parole come lo spazio)."""
    from conftest import _pagina
    fvg = "Friuli-Venezia Giulia"
    c = costruisci_corpus([
        _pagina("Malborghetto-Valbruna", "'''Malborghetto''' è un comune.", 46.5, 13.44, fvg),
        _pagina("Venezia Giulia", "Area.", 45.8, 13.6, fvg, area=True),
    ])
    assert c.risolvi("Malborghetto") == "Malborghetto-Valbruna"
    assert c.risolvi("Venezia") is None


def _corpus_testa_generica():
    from conftest import _pagina
    fvg = "Friuli-Venezia Giulia"
    return costruisci_corpus([
        _pagina("Laghi di Fusine", "Laghi.", 46.47, 13.67, fvg),
        _pagina("Monte Zoncolan", "Monte.", 46.5, 12.92, fvg),
        _pagina("Lago di Cavazzo", "Lago.", 46.33, 13.07, fvg),
        _pagina("Cavazzo Carnico", "Paese.", 46.37, 13.04, fvg),
        _pagina("Arta Terme", "Paese.", 46.48, 13.02, fvg),
        _pagina("Val Canale", "Area.", 46.5, 13.5, fvg, area=True),
    ])


def test_nome_dopo_testa_geografica():
    """Task 6 bis: "Fusine" -> "Laghi di Fusine" (Lago/Monte/Val... + nome), ma mai una parola comune a fine titolo."""
    c = _corpus_testa_generica()
    assert c.risolvi("Fusine") == "Laghi di Fusine"
    assert c.risolvi("zoncolan") == "Monte Zoncolan"
    assert c.risolvi("Cavazzo") == "Cavazzo Carnico"  # la forma breve iniziale viene prima
    assert c.risolvi("Terme") is None  # "Arta Terme": nessuna testa geografica
    assert c.risolvi("Canale") is None  # "Val Canale" e' un'area


def test_prime_parole(corpus_piccolo):
    """Task 8.8: prime parole dei nomi di piu' parole (aree comprese), per riconoscere "cividal" -> "Cividale del Friuli"."""
    prime = corpus_piccolo.prime_parole()
    assert {"cividale", "lignano", "centro", "carso"} <= prime
    assert "trieste" not in prime  # nome di una parola sola


def test_e_nome(corpus_piccolo):
    """Secondo giro del Task 8.8: nome o alias normalizzato del corpus, senza ricostruire l'insieme a ogni chiamata."""
    assert corpus_piccolo.e_nome("grado") and corpus_piccolo.e_nome("cividale del friuli") and corpus_piccolo.e_nome("trst")
    assert not corpus_piccolo.e_nome("cividale") and not corpus_piccolo.e_nome("bled")


def test_corpus_andata_e_ritorno(corpus_piccolo, tmp_path):
    corpus_piccolo.salva(tmp_path / "localita.json")
    c = Corpus.da_file(tmp_path / "localita.json")
    for nome in ("Cividale", "Trst", "gorizzia", "Fusine", "Venezia"):
        assert c.risolvi(nome) == corpus_piccolo.risolvi(nome) and c.suggerisci(nome) == corpus_piccolo.suggerisci(nome)
    assert c.figlie("Trieste") == corpus_piccolo.figlie("Trieste") and c._aree == corpus_piccolo._aree


def test_corpus_andata_e_ritorno_completo(corpus_piccolo, tmp_path):
    corpus_piccolo.salva(tmp_path / "l.json")
    c = Corpus.da_file(tmp_path / "l.json")
    assert c.localita == corpus_piccolo.localita and c.alias == corpus_piccolo.alias
    assert list(c.localita) == list(corpus_piccolo.localita) and c.pagine == {}
    for nome in ("Cividale", "Fusine", "grado", "Cividale del Friuli"):
        assert c.prefissati(nome) == corpus_piccolo.prefissati(nome)
        assert c.senza_testa_geografica(nome) == corpus_piccolo.senza_testa_geografica(nome)
        assert c.e_nome(nome) == corpus_piccolo.e_nome(nome)
    assert c.prime_parole() == corpus_piccolo.prime_parole()
    assert not list(tmp_path.glob("*.tmp"))


def test_risolvi_esatto_non_corregge(corpus_piccolo):
    """Task 9.3: `risolvi_esatto` per domande e filtri (nessuna correzione), `risolvi` solo per l'ingestion."""
    corpus = corpus_piccolo  # qui il titolo e' "Grado (Italia)", "Grado" e' un redirect
    assert corpus.risolvi_esatto("Gardo") is None and corpus.risolvi("Gardo") == "Grado (Italia)"
    assert corpus.risolvi_esatto("Cividale") == "Cividale del Friuli" and corpus.risolvi_esatto("Trst") == "Trieste"


def test_salva_alias_in_ordine_stabile(corpus_piccolo, tmp_path):
    """Task 10.2: l'ordine degli alias dipende dall'ordine di un insieme (varia fra un avvio e l'altro): il file no."""
    corpus_piccolo.salva(tmp_path / "a.json")
    corpus_piccolo.alias = dict(reversed(list(corpus_piccolo.alias.items())))
    corpus_piccolo.salva(tmp_path / "b.json")
    assert (tmp_path / "a.json").read_bytes() == (tmp_path / "b.json").read_bytes()

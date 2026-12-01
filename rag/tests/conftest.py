import bz2

import pytest

from rag_fvg.corpus import costruisci_corpus
from rag_fvg.dump import Pagina

XML = """<mediawiki xmlns="http://www.mediawiki.org/xml/export-0.11/">
  <page><title>Cividale del Friuli</title><ns>0</ns><id>1</id>
    <revision><text>Testo di Cividale.</text></revision></page>
  <page><title>Trst</title><ns>0</ns><id>2</id><redirect title="Trieste" />
    <revision><text>#REDIRECT [[Trieste]]</text></revision></page>
  <page><title>Utente:Mario</title><ns>2</ns><id>3</id>
    <revision><text>Pagina utente.</text></revision></page>
</mediawiki>
"""


@pytest.fixture
def dump_piccolo(tmp_path):
    percorso = tmp_path / "piccolo.xml.bz2"
    percorso.write_bytes(bz2.compress(XML.encode("utf-8")))
    return percorso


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


@pytest.fixture(scope="session")
def cartella_modelli():
    """Cartella dei modelli (RAG_CARTELLA_MODELLI): per i test lenti con i modelli veri."""
    from rag_fvg.config import Impostazioni
    return Impostazioni().cartella_modelli

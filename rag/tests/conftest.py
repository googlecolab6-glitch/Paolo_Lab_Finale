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


# ---------------------------------------------------------------- piccolo corpus sintetico per la ricerca
# (usato da test_ricerca.py e test_indice.py: `from conftest import ...` per le costanti, le fixture per il resto)

from rag_fvg.chunking import Chunk, assegna_id  # noqa: E402
from rag_fvg.embedding import EmbedderFinto  # noqa: E402

COORD = {"Cividale del Friuli": (46.0905, 13.435), "Gorizia": (45.94, 13.62), "Pordenone": (45.96, 12.66),
         "Venzone": (46.33, 13.14), "Bordano": (46.31, 13.10), "Sacile": (45.95, 12.50), "Trieste": (45.65, 13.77),
         "Centro di Trieste": (45.65, 13.77), "Grado (Italia)": (45.68, 13.39),
         # Task 9.4: filtri scritti male ("udin" per vicino_a, "maiano" incerta fra Marano Lagunare e Majano, esterno della zona)
         "Udine": (46.06, 13.24), "Marano Lagunare": (45.76, 13.17)}
REGIONE = "Friuli-Venezia Giulia"
DIM_FINTA = 32


def corpus_finto():
    pagine = []
    for n, (lat, lon) in COORD.items():
        intro = "è un distretto di [[Trieste]]." if n == "Centro di Trieste" else "x"
        pagine.append(Pagina(n, f"{{{{QuickbarCity | Regione = [[{REGIONE}]] | Lat = {lat} | Long = {lon} }}}}\n{intro}", None))
    pagine.append(Pagina("Trst", "", "Trieste"))
    return costruisci_corpus(pagine)


def chunk_finto(loc, sezione, testo, nome=None, mesi=(), al_coperto=None, citata_in=(), fonte=None):
    lat, lon = COORD[loc]
    return Chunk(id="", tipo="scheda" if nome else "testo", localita=loc, localita_madre=None, sezione=sezione,
                 sottosezione=None, url=f"https://x/{fonte or loc}", testo=f"{loc} › {sezione}\n{testo}", nome=nome, lat=lat, lon=lon,
                 coordinate_approssimative=False, mesi=list(mesi), al_coperto=al_coperto, citata_in=list(citata_in),
                 fonte_pagina=fonte or loc)


CHUNKS_FINTI = assegna_id([
    chunk_finto("Cividale del Friuli", "Cosa vedere", "Tempietto longobardo\nOratorio di epoca longobarda con stucchi", "Tempietto longobardo", al_coperto="sì"),
    chunk_finto("Cividale del Friuli", "Cosa vedere", "Ponte del Diavolo\nPonte sul fiume Natisone simbolo della cittadina", "Ponte del Diavolo", al_coperto="no"),
    chunk_finto("Venzone", "Cosa vedere", "Porta di Sotto", "Porta di Sotto"),
    chunk_finto("Venzone", "Cosa vedere", "Palazzo Zinutti", "Palazzo Zinutti"),
    chunk_finto("Venzone", "Cosa vedere", "Duomo di Venzone\n" + "Eretto nel 1308 su una chiesa preesistente e ricostruito dopo il terremoto del 1976 per anastilosi", "Duomo di Venzone"),
    chunk_finto("Venzone", "Eventi e feste", "Festa della zucca\nRievocazione storica dentro le mura con prodotti a base di zucca", "Festa della zucca", mesi=[10]),
    chunk_finto("Venzone", "Eventi e feste", "Festa della Zucca - A Venzone (UD) in ottobre.", mesi=[10], fonte=REGIONE),
    chunk_finto("Pordenone", "Eventi e feste", "Pordenone Blues Festival\nconcerti", "Pordenone Blues Festival", mesi=[7]),
    chunk_finto("Pordenone", "Eventi e feste", "Pordenonelegge\nfestival di libri e autori", "Pordenonelegge", mesi=[9]),
    chunk_finto("Sacile", "Come arrivare", "Aeroporto di Verona\nvoli nazionali", "Aeroporto di Verona", citata_in=["Bordano"]),
    chunk_finto("Centro di Trieste", "Cosa vedere", "Museo Revoltella\nmuseo di arte moderna", "Museo Revoltella", al_coperto="sì"),
    chunk_finto("Gorizia", "Come arrivare", "Parcheggio gratuito in via Manzoni", "Parcheggio Manzoni"),
    chunk_finto("Gorizia", "Come arrivare", "Parcheggio centrale 2 € ora", "Parcheggio centrale"),
    # Task 9.4: in fondo, per non cambiare gli id e l'ordine dei precedenti; "marano" ripetuto perche' il correttore la conosca
    chunk_finto("Marano Lagunare", "Cosa vedere", "Laguna di Marano\nil porto di Marano e la laguna di Marano", "Laguna di Marano"),
])


@pytest.fixture
def chunks_finti():
    return CHUNKS_FINTI


@pytest.fixture
def vettori_finti(chunks_finti):
    return EmbedderFinto(dim=DIM_FINTA).codifica_documenti([c.testo for c in chunks_finti])


@pytest.fixture
def colbert_finti(chunks_finti):
    return EmbedderFinto(dim=DIM_FINTA).codifica_colbert([c.testo for c in chunks_finti])


TIPI_INDICE = ["memoria", "qdrant"]


def indice_finto(tipo, chunks, vettori, colbert=None):
    """Lo stesso indice in due forme: in memoria (riferimento) o in Qdrant `:memory:` (Task 8.3)."""
    from rag_fvg.ricerca import IndiceMemoria
    if tipo == "memoria":
        return IndiceMemoria(chunks, vettori, colbert)
    from qdrant_client import QdrantClient
    from rag_fvg.indice import IndiceQdrant
    return IndiceQdrant.costruisci(QdrantClient(":memory:"), "t", chunks, vettori, colbert)

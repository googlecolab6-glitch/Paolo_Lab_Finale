from pathlib import Path

import pytest

from rag_fvg.dump import leggi_pagine
from rag_fvg.wikitext import (
    analizza_pagina,
    coordinate_quickbar,
    numero,
    pulisci,
    regioni_dichiarate,
    stati_dichiarati,
    tipo_quickbar,
)

RADICE = Path(__file__).resolve().parents[2]


@pytest.fixture
def cividale():
    return (Path(__file__).parent / "fixtures" / "cividale.wiki").read_text(encoding="utf-8")


def test_sezioni_e_sottosezioni(cividale):
    b = analizza_pagina(cividale)
    assert [(x.sezione, x.sottosezione) for x in b][:3] == [
        ("Introduzione", None),
        ("Da sapere", None),
        ("Da sapere", "Cenni storici"),
    ]


def test_scheda_dopo_simbolo_unesco(cividale):
    vedere = [s for x in analizza_pagina(cividale) if x.sezione == "Cosa vedere" for s in x.schede]
    t = next(s for s in vedere if s.nome == "Tempietto longobardo")
    assert t.tipo == "see" and t.lat == pytest.approx(46.093577) and t.campi["alt"] == "Oratorio di Santa Maria in Valle"


def test_link_con_pipe_dentro_un_campo():
    s = analizza_pagina("== Cosa vedere ==\n* {{see | nome=X | descrizione=Iscritto ai [[Siti longobardi|siti]] UNESCO }}")[0].schede[0]
    assert s.campi["descrizione"] == "Iscritto ai siti UNESCO"


def test_nome_con_link_viene_pulito():
    s = analizza_pagina("== Cosa vedere ==\n* {{see | nome=[[Laghi di Fusine]] | lat= }}")[0].schede[0]
    assert s.nome == "Laghi di Fusine" and s.lat is None


def test_schede_commentate_ignorate(cividale):
    mangiare = [s.nome for x in analizza_pagina(cividale) if x.sezione == "Dove mangiare" for s in x.schede]
    assert mangiare == ["Al Campanile", "Taverna Longobarda"]


def test_template_annidato_dentro_scheda():
    s = analizza_pagina("== Cosa vedere ==\n* {{see | nome=X | descrizione=Vedi {{Simbolo|UNESCO}} qui | lat=1,5 }}")[0].schede[0]
    assert s.campi["descrizione"] == "Vedi qui" and s.lat == 1.5


def test_blocchi_vuoti_scartati(cividale):
    assert all(b.testo or b.schede for b in analizza_pagina(cividale))
    assert "Sicurezza" not in [b.sezione for b in analizza_pagina(cividale)]


def test_coordinate_quickbar_e_virgola():
    assert coordinate_quickbar("{{QuickbarCity | Lat = 46,0905 | Long = 13.435 }}") == (46.0905, 13.435)
    assert coordinate_quickbar("{{QuickbarCity | Lat = | Long = }}") is None
    assert coordinate_quickbar("niente") is None


def test_regioni_dichiarate(cividale):
    r = regioni_dichiarate(cividale)
    assert "Friuli-Venezia Giulia" in r and "Pianura friulana" in r


def test_numero():
    assert numero("46,5") == 46.5 and numero(" ") is None and numero("abc") is None


def test_numero_gradi_primi_secondi():
    assert numero("45°56′06.72″") == pytest.approx(45.9352)
    assert numero("13°37′09.48″ E") == pytest.approx(13.6193, abs=1e-4)


def test_pulisci_toglie_file_template_e_grassetti():
    assert pulisci("'''Duomo''' [[File:x.jpg|thumb|y]] {{-}} di [[Udine]]") == "Duomo di Udine"


def test_pulisci_file_con_link_nella_didascalia():
    assert pulisci("A [[File:x.jpg|thumb|vedi [[Udine]]]] B") == "A B"


@pytest.mark.lento
def test_dump_vero_pagine_candidate():
    percorso = RADICE / "data" / "raw" / "itwikivoyage-20261101-pages-articles.xml.bz2"
    if not percorso.exists():
        pytest.skip("dump non presente")
    pagine = 0
    con_nome = 0
    gorizia = None
    for p in leggi_pagine(percorso):
        if p.redirect_a is not None:
            continue
        if "Friuli-Venezia Giulia" not in regioni_dichiarate(p.testo) and "Friuli-Venezia Giulia" not in p.testo:
            continue
        pagine += 1
        blocchi = analizza_pagina(p.testo)
        con_nome += sum(1 for b in blocchi for s in b.schede if s.nome)
        if p.titolo == "Gorizia":
            gorizia = coordinate_quickbar(p.testo)
    print(f"pagine candidate: {pagine}, schede con nome: {con_nome}, Gorizia: {gorizia}")
    assert con_nome >= 2000
    assert gorizia is not None
    assert abs(gorizia[0] - 45.94) < 0.1 and abs(gorizia[1] - 13.62) < 0.1


def test_numero_ovest_italiano_negativo():
    assert numero("13°37′ O") == pytest.approx(-(13 + 37 / 60))
    assert numero("13°37′ E") == pytest.approx(13 + 37 / 60)


def test_pulisci_br_diventa_spazio():
    assert pulisci("lun-ven 9-12<br>sab 9-11<BR />dom chiuso<br/>") == "lun-ven 9-12 sab 9-11 dom chiuso"


def test_stati_dichiarati():
    testo = (
        "{{QuickbarCity\n| Stato = [[Slovenia]]\n| Stato federato = Goriziano\n}}\n"
        "{{Quickfooter|Città\n| Stato = Slovenia\n| Stato2 = [[Italia]]\n| Regione nazionale = X\n}}"
    )
    assert stati_dichiarati(testo) == {"Slovenia", "Italia"}
    assert stati_dichiarati("{{QuickbarCity | Stato = }}") == set()
    assert stati_dichiarati("niente") == set()


def test_tipo_quickbar():
    assert tipo_quickbar("{{pagebanner|x.jpg}}\n{{QuickbarRegion | Stato = Italia }}") == "quickbarregion"
    assert tipo_quickbar("{{QuickbarCity}}") == "quickbarcity"
    assert tipo_quickbar("niente") is None

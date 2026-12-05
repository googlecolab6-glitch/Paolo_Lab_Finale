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


def test_pulisci_tiene_il_nome_dei_marker():
    """`{{marker}}` sta dentro le frasi: senza il nome resta "* , a 120 km" (visto nella prova a mano del 2026-12-02)."""
    t = "* {{marker|tipo=go |nome=[[Aeroporto di Venezia-Marco Polo]] |lat=45.5 |long=12.3}}, a 120 km"
    assert pulisci(t) == "* Aeroporto di Venezia-Marco Polo, a 120 km"
    assert pulisci("{{Marker|nome=[[Stazione di Gorizia Centrale|Gorizia Centrale]]}}, sulla linea") == "Gorizia Centrale, sulla linea"
    assert pulisci("a {{marker|tipo=go|lat=45.5|long=12.3}} b") == "a b"


def test_pulisci_tiene_sigle_iata_e_strade():
    assert pulisci("Ronchi dei Legionari ({{IATA|TRS}}) a 30 km") == "Ronchi dei Legionari (TRS) a 30 km"
    assert pulisci("autostrada {{strada|IT|A|4}} Torino-Trieste") == "autostrada A4 Torino-Trieste"


def test_marker_resta_nel_testo_della_sezione():
    b = analizza_pagina("== Come arrivare ==\n* {{marker|tipo=go|nome=[[Stazione di Gorizia]]|lat=45.9|long=13.6}}, sulla Udine-Trieste.")
    assert b[0].testo == "* Stazione di Gorizia, sulla Udine-Trieste." and b[0].schede == []


def test_elenchi_di_luoghi_tenuti_con_la_descrizione():
    t = (
        "== Territori e mete turistiche ==\n=== Centri urbani ===\n{{Citylist\n"
        "| 1={{Città| nome=[[Tolmezzo]] | alt= | lat=46.4 | long=13.0 | descrizione=Capoluogo della [[Carnia]].}}\n"
        "| 2={{Città| nome=[[Sauris]] | alt=''Zahre'' | descrizione=Noto per il prosciutto.}}\n"
        "| 3={{Città| nome=[[Ovaro]] | alt= | descrizione=}}\n}}\n"
    )
    b = analizza_pagina(t)
    assert b[0].testo == "* Tolmezzo — Capoluogo della Carnia.\n\n* Sauris (Zahre) — Noto per il prosciutto."
    d = "{{Destinationlist\n| 1={{Destinazione| nome=[[Zoncolan]] | descrizione=Salita del Giro.}}\n}}"
    assert pulisci(d) == "* Zoncolan — Salita del Giro."


def test_regionlist_tiene_nome_e_descrizione():
    t = "{{Regionlist\n| regionmap = x.png\n| region1name = [[Carnia]]\n| region1color = #fff\n" \
        "| region1description = Zona alpina.\n| region2name=[[Collio]]\n| region2description=\n}}"
    assert pulisci(t) == "* Carnia — Zona alpina."


def test_nota_tiene_titolo_e_contenuto():
    t = "Prima.\n{{Nota|titolo=Capo in B|allineamento=destra|contenuto=Un '''macchiato''' in bicchiere.}}\nDopo."
    assert pulisci(t) == "Prima.\n\nCapo in B: Un macchiato in bicchiere.\n\nDopo."


def test_sentiero_tiene_dati_e_tappe_nell_ordine():
    t = (
        "{{Sentiero\n|numero=613\n|titolo=Sentiero del Pellegrino\n|lunghezza=11\n|dislivello=1000\n"
        "|difficolta=Escursionistico\n|tempo=3 ore\n"
        "|2={{Tappa sentiero|partenzatappa=Malga Lussari|arrivotappa=[[Monte Lussari]]|dislivellotappa=220 m|tempotappa=|descrizionetappa=}}\n"
        "|1={{Tappa sentiero|partenzatappa=[[Camporosso]]|arrivotappa=Malga Lussari|dislivellotappa=700|tempotappa=2 h|descrizionetappa=Su mulattiera.}}\n}}"
    )
    assert pulisci(t) == (
        "Sentiero del Pellegrino (n. 613). Lunghezza: 11 km. Dislivello: 1000 m. Difficoltà: Escursionistico. Tempo: 3 ore.\n"
        "* Tappa 1: Camporosso – Malga Lussari. Dislivello: 700 m. Tempo: 2 h. Su mulattiera.\n"
        "* Tappa 2: Malga Lussari – Monte Lussari. Dislivello: 220 m."
    )


def test_template_di_servizio_restano_fuori():
    assert pulisci("a {{Avviso|tipo=contenuto|testo=Articolo privo di immagini}} b {{MappaDinamica|Lat=1}}") == "a b"


def test_etichetta_sopra_le_schede_diventa_sottosezione():
    """Nella prova a mano 34 passaggi erano solo "Farmacia"/"Farmacie"."""
    t = "== Sicurezza ==\n{{Simbolo|farmacia|dimensione=30px}} '''Farmacie'''\n* {{listing|nome=Al Ponte|indirizzo=Via Roma}}\n"
    b, = analizza_pagina(t)
    assert (b.testo, b.sottosezione, [s.nome for s in b.schede]) == ("", "Farmacie", ["Al Ponte"])
    b, = analizza_pagina("== Dove dormire ==\n=== Prezzi medi ===\n'''Agriturismi'''\n* {{sleep|nome=X}}\n")
    assert (b.testo, b.sottosezione) == ("", "Prezzi medi")


def test_testo_vero_non_diventa_etichetta():
    b, = analizza_pagina("== Eventi e feste ==\nCantine aperte in maggio.\n* {{listing|nome=X}}\n")
    assert (b.testo, b.sottosezione) == ("Cantine aperte in maggio.", None)
    b, = analizza_pagina("== Acquisti ==\n'''Coltelli'''\n")  # nessuna scheda: e' l'unico contenuto
    assert b.testo == "Coltelli"


def test_blocco_di_sola_punteggiatura_scartato():
    assert analizza_pagina("== Nei dintorni ==\n* ,\n* ()\n.\n") == []


def test_scheda_che_contiene_un_titolo_resta_intera():
    b = analizza_pagina("== Cosa vedere ==\n* {{see\n| nome=Lago | descrizione=Un bacino.\n==== Accesso ====\n:Si sale da sud.\n}}\n== Cosa fare ==\nNuoto.")
    assert [(x.sezione, x.sottosezione) for x in b] == [("Cosa vedere", None), ("Cosa fare", None)]
    assert b[0].schede[0].nome == "Lago" and b[0].testo == ""
    assert b[0].schede[0].campi["descrizione"] == "Un bacino.\nAccesso\n:Si sale da sud."


def test_scheda_chiusa_con_una_graffa_sola():
    b = analizza_pagina("== Cosa fare ==\n* {{do\n| nome=Terme | indirizzo=Via Giardini 21\n| descrizione=\n}\n{{-}}\n\n== Acquisti ==\nMercato.")
    assert [x.sezione for x in b] == ["Cosa fare", "Acquisti"]
    assert b[0].schede[0].nome == "Terme" and b[0].testo == ""


def test_nome_seguito_da_un_campo_vuoto():
    s = analizza_pagina("== Eventi e feste ==\n* {{listing\n| nome=La befana alt= | alt= | orari=in gennaio\n}}")[0].schede[0]
    assert s.nome == "La befana"


def test_scheda_dentro_una_frase_lascia_il_nome():
    b = analizza_pagina("== Come arrivare ==\n* Il territorio è servito dall'* {{listing\n| nome=ATAP | tel=1\n}} di [[Pordenone]]\n* {{listing\n| nome=Altro\n}} testo dopo")[0]
    assert "servito dall'ATAP di Pordenone" in b.testo and "Altro" not in b.testo
    assert [s.nome for s in b.schede] == ["ATAP", "Altro"]

"""Interpretazione della domanda: refusi, localita' nel testo, sezione, mesi."""
import pytest

from rag_fvg.corpus import costruisci_corpus, normalizza
from rag_fvg.domanda import Correttore, analizza_domanda, distanza_lettere, luoghi_esterni, straniera
from rag_fvg.dump import Pagina

NOMI = ["Maniago", "Trieste", "Gorizia", "Grado (Italia)", "Pordenone", "Venzone", "Cividale del Friuli", "Barcis",
        "Monte Lussari", "Val Rosandra", "Udine"]


@pytest.fixture(scope="module")
def corpus():
    return costruisci_corpus([
        Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None) for n in NOMI])


@pytest.fixture(scope="module")
def correttore():
    return Correttore(["castello ristorante autobus telecabina vini cinema festival kayak sinagoga"] * 5)


def test_distanza_lettere():
    assert distanza_lettere("gardo", "grado") == 1  # due lettere scambiate
    assert distanza_lettere("csa", "cosa") == 1
    assert distanza_lettere("vedr", "vedere") == 2
    assert distanza_lettere("uva", "castello") == 3  # oltre il limite


def test_domanda_scritta_male(corpus, correttore):
    """Requisito dell'utente del 2026-12-02."""
    a = analizza_domanda("csa è da vedr a manniago", corpus, correttore)
    assert a.localita == ["Maniago"] and a.corretto.startswith("cosa e da vede")
    assert a.generica and a.sezione == "Cosa vedere"


@pytest.mark.parametrize("scritta,giusta", [
    ("castelo", "castello"), ("mengiare", "mangiare"), ("ristornate", "ristorante"), ("qunto costa", "quanto costa")])
def test_refusi(correttore, scritta, giusta):
    assert correttore.correggi(scritta) == giusta


def test_parole_note_e_straniere_non_si_toccano(correttore):
    assert correttore.correggi("Castello e vini") == "Castello e vini"
    assert correttore.correggi("langlaufen") == "langlaufen"


def test_straniera():
    assert straniera("Wo kann man im Winter langlaufen?") and straniera("Is there a synagogue?")
    assert not straniera("museo egizio") and not straniera("dove lascio la macchina?")


def test_localita_filtro_o_preferenza(corpus, correttore):
    f = lambda q: analizza_domanda(q, corpus, correttore)
    assert f("cosa vedere a Cividale").localita == ["Cividale del Friuli"]
    assert f("autobus da Trieste per la Val Rosandra").localita == []  # "la" non e' una preposizione: solo preferenza
    assert f("autobus da Trieste per la Val Rosandra").citate == ["Val Rosandra"]
    a = f("Quanto costa la telecabina del Monte Lussari?")
    assert (a.localita, a.citate) == ([], ["Monte Lussari"])
    assert "lussari" in a.testo


def test_nome_senza_preposizione_in_una_domanda_generica(corpus, correttore):
    f = lambda q: analizza_domanda(q, corpus, correttore)
    assert f("Trieste cosa vedere").localita == ["Trieste"] and f("Trieste cosa vedere").generica
    assert (f("eventi pordenone 10 luglio?").localita, f("eventi pordenone 10 luglio?").mesi) == (["Pordenone"], [7])
    assert f("Trieste").localita == []  # il nome da solo non dice che cosa si cerca


def test_vicino_a(corpus, correttore):
    a = analizza_domanda("cose da vedere entro 10 km da Maniago", corpus, correttore)
    assert (a.vicino_a, a.raggio_km, a.localita, a.sezione) == ("Maniago", 10.0, [], "Cosa vedere")
    a = analizza_domanda("spiaggia vicino a Trieste", corpus, correttore)
    assert (a.vicino_a, a.raggio_km, a.generica) == ("Trieste", None, False)


def test_filtro_gia_passato_toglie_il_nome_dal_testo(corpus, correttore):
    a = analizza_domanda("escape room a Pordenone", corpus, correttore, cerca_localita=False)
    assert (a.testo, a.localita, a.vicino_a) == ("escape room", [], None)


def test_mesi_solo_per_gli_eventi(corpus, correttore):
    f = lambda q: analizza_domanda(q, corpus, correttore)
    assert f("ci sono feste a giugno?").mesi == [6] and f("ci sono feste a giugno?").generica
    assert f("festa in autunno").mesi == [9, 10, 11]
    assert f("il castello è aperto a fine marzo?").mesi == []


@pytest.mark.parametrize("domanda, cercata", [
    ("dove lascio la macchina vicino al centro?", "dove parcheggio vicino al centro"),
    ("dove posso lasciare l'auto?", "dove posso parcheggio"),
    ("dove mettiamo il nostro camper", "dove parcheggio"),
    ("si può posteggiare in centro?", "si puo parcheggio in centro"),
    ("noleggio auto", "noleggio auto"),                          # non e' un parcheggio
    ("lascio la valigia in stazione", "lascio la valigia in stazione"),
])
def test_lasciare_la_macchina_vuol_dire_parcheggio(corpus, correttore, domanda, cercata):
    a = analizza_domanda(domanda, corpus, correttore)
    assert a.corretto == cercata


def test_generica_e_precisa(corpus, correttore):
    f = lambda q: analizza_domanda(q, corpus, correttore)
    assert f("dove dormire a Udine").generica
    assert not f("campeggio a Grado").generica and f("campeggio a Grado").sezione == "Dove alloggiare"
    assert not f("festival di cinema a Pordenone").generica
    assert f("oggi piove a trieste, che faccio?").generica and f("oggi piove a trieste, che faccio?").pioggia
    assert f("c'è un museo gratis?").gratis


@pytest.mark.parametrize("domanda, esterna", [
    ("cosa vedere a Bibione", "bibione"), ("eventi a Lubiana", "lubiana"), ("hotel a Cortina d'Ampezzo", "cortina d'ampezzo"),
    ("castello a Bibione", "bibione"), ("Lubiana cosa vedere", "lubiana"), ("ristoranti vicino a Lubiana", "lubiana"),
    ("treno per Lubiana", None), ("la grotta più grande d'Europa", None), ("cosa fare in montagna", None), ("ci si arriva in treno?", None),
    ("da Gorizia come arrivo a Lubiana?", None), ("cosa vedere a Gorizia", None), ("mercatini a Natale", None),
    ("cosa vedre a jesollo", "jesolo"), ("hotel a Cortina d'Ampezzo?", "cortina d'ampezzo"), ("cosa vedere nel Carso", None), ("sagra di San Martino", None), ("festa della Madonna", None)])
def test_luogo_fuori_dal_corpus(corpus, correttore, domanda, esterna):
    a = analizza_domanda(domanda, corpus, correttore)
    assert a.esterna == esterna
    if esterna:
        assert esterna not in a.testo


def test_luogo_esterno_ignorato_se_la_localita_e_un_parametro(corpus, correttore):
    assert analizza_domanda("cosa vedere a Bibione", corpus, correttore, cerca_localita=False).esterna is None


@pytest.mark.parametrize("domanda, localita", [
    ("parcheggio vicino al centro a Udine", ["Udine"]), ("mangiare in centro", []), ("vicino al centro di Udine", []),
    ("rifugio in cima", []), ("passeggiata al lago", []), ("hotel in centro a Gorizia", ["Gorizia"]), ("eventi a Cividale", ["Cividale del Friuli"])])
def test_parola_comune_non_e_un_nome_abbreviato(correttore, domanda, localita):
    """"Centro di Trieste" non si chiama "centro": prima "vicino al centro a Udine" cercava a Trieste."""
    c = costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None)
                           for n in (*NOMI, "Centro di Trieste", "Cima Sappada", "Lago di Cavazzo")])
    a = analizza_domanda(domanda, c, correttore)
    assert a.localita == localita and a.vicino_a is None


@pytest.mark.parametrize("scritta,giusta", [
    ("dove manggio", "dove mangio"),        # prima diventava "maggio": un mese, cioe' un filtro sugli eventi
    ("dove bevo un caffe", "dove bevo un caffe"), ("dove scio", "dove scio"),  # prima "devo" e "sono"
    ("agoto", "agosto"), ("setembre", "settembre")])  # un mese scritto male si corregge ancora
def test_verbi_protetti_e_mesi_solo_se_unica_scelta(correttore, scritta, giusta):
    assert normalizza(correttore.correggi(scritta)) == giusta


def test_un_verbo_non_diventa_una_localita(corpus, correttore):
    for q in ("dove scio a dicembre", "dove parcheggio", "dove bevo un caffe", "vado a sciare"):
        a = analizza_domanda(q, corpus, correttore)
        assert (a.localita, a.citate, a.esterna) == ([], [], None), q


def test_forme_dei_verbi_diventano_infinito_nel_testo_da_cercare(corpus, correttore):
    """La guida scrive "sciare" e "sciistica", mai "scio": con "dove scio" la ricerca non trovava nulla (scheda 5, 2026-12-05)."""
    assert analizza_domanda("dove scio a Udine", corpus, correttore).corretto == "dove sciare"
    assert analizza_domanda("dove bevo un caffe", corpus, correttore).corretto == "dove bere un caffe"
    assert analizza_domanda("musei entro 5 km da Udine", corpus, correttore).corretto.startswith("musei")  # "entro" resta


def test_luoghi_oltre_confine_senza_pagina_sono_esterni():
    # rag/dati/luoghi_confine.txt (2026-12-05): Bovec non ha pagina nel dump, e "ristoranti a Bovec" dava ristoranti di altri posti
    for nome in ("bovec", "plezzo", "caporetto", "villach"):
        assert nome in luoghi_esterni()


def test_scheda_6_doppia_mancante_tore_e_acquisti(corpus):
    """Scheda 6 (2026-12-05): "grote" era nel vocabolario (testo olandese del dump), "tore" diventava "tra", "cosa si compra"
    non portava alla sezione Acquisti."""
    k = Correttore(["grotte torre torre formaggio"] * 5)
    assert normalizza(k.correggi("grote da vedere")) == "grotte da vedere"
    assert normalizza(k.correggi("la tore")) == "la torre"
    a = analizza_domanda("cosa si compra a Udine?", corpus, k)
    assert (a.sezione, a.generica, a.localita) == ("Acquisti", True, ["Udine"])


@pytest.mark.parametrize("domanda,quanti", [
    ("orari del museo archeologico di Aquileia", 1), ("quanto costa la telecabina del Lussari", 1),
    ("è a pagamento la Risiera?", 1), ("come arrivo a Valvasone in treno?", 1),
    ("vorrei mangiare a cividal", 3), ("dimmi qualche ristorante", 3), ("cosa vedere a Maniago", 3),
    ("eventi a Pordenone a luglio", 3), ("csa è da vedr a manniago", 3), ("Wo kann man im Winter langlaufen?", 3)])
def test_quanti(corpus, correttore, domanda, quanti):
    assert analizza_domanda(domanda, corpus, correttore).quanti == quanti


def test_quanti_categoria_vince_sul_dato_preciso(corpus, correttore):
    """Un segnale di categoria (plurale, "quali", "consigli") vince sull'attributo: nel dubbio 3."""
    f = lambda q: analizza_domanda(q, corpus, correttore).quanti
    assert f("quali musei hanno gli orari estivi a Udine") == 3
    assert f("consigli sui prezzi dei ristoranti") == 3
    assert f("quanto costa il biglietto del castello di Udine") == 1
    assert f("dove è nato il pugile Carnera?") == 1 and f("perché Palmanova ha la forma di una stella?") == 1


# Task 8.8 (2026-12-07): localita' scritta con un refuso nella prima parola di un nome lungo ("cividal" -> "Cividale del Friuli").
# Il correttore conosce le prime parole dei nomi perche' compaiono nel testo della guida.
_NOMI_PRIMA_PAROLA = (*NOMI, "Lignano Sabbiadoro", "Lignano Pineta", "Centro di Trieste", "Lago di Cavazzo", "Carlino Alto",
                      "Marlino Basso", "Collio Orientale", "Marano Lagunare", "Ronchi dei Legionari", "Barcis Alto")


@pytest.fixture(scope="module")
def corpus_prima_parola():
    return costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None)
                              for n in _NOMI_PRIMA_PAROLA if n != "Collio Orientale"]
                             + [Pagina("Collio Orientale", "{{QuickbarRegion | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None)])


@pytest.fixture(scope="module")
def correttore_nomi():
    return Correttore(["cividale lignano centro lago carlino marlino collio ristorante spiaggia castello marano ronchi barcis"] * 5)


def test_refuso_nella_prima_parola_di_un_nome(corpus_prima_parola, correttore_nomi):
    """Diagnosi della coda §2, causa 1: "cividal" non era una localita', quindi niente filtro ne' elenco."""
    a = analizza_domanda("vorrei mangiare a cividal", corpus_prima_parola, correttore_nomi)
    assert (a.localita, a.sezione, a.generica) == (["Cividale del Friuli"], "Dove mangiare", True)
    assert "cividal" not in a.testo
    assert analizza_domanda("cosa vedere a cividdale", corpus_prima_parola, correttore_nomi).localita == ["Cividale del Friuli"]


@pytest.mark.parametrize("domanda", [
    "spiaggia a lignan",       # "lignano" e' la prima parola di due localita'
    "castello a garlino",      # a una lettera sia da "carlino" sia da "marlino"
    "vorrei mangiare in centr",  # "centro" e' una parola italiana: "in centro" non e' Centro di Trieste
    "passeggiata al lagho",    # "lago" e' una parola comune
    "vini a coliio",            # "collio" e' la prima parola solo di un'area
    "mangiare a cividale",     # gia' riconosciuta prima (prefisso esatto): la regola nuova non cambia nulla
])
def test_refuso_nella_prima_parola_solo_se_unico_e_non_comune(corpus_prima_parola, correttore_nomi, domanda):
    a = analizza_domanda(domanda, corpus_prima_parola, correttore_nomi)
    attese = ["Cividale del Friuli"] if "cividale" in domanda else []
    assert a.localita == attese and a.vicino_a is None, (domanda, a)


def test_prima_parola_con_refuso_parola_nota_non_diventa_localita(corpus_prima_parola):
    """Una parola che esiste nel corpus non e' un refuso, anche se e' a una lettera dalla prima parola di un nome."""
    k = Correttore(["cividale cividali cividali"] * 5)  # "cividali" nota (frequente)
    assert analizza_domanda("ristoranti a cividali", corpus_prima_parola, k).localita == []


@pytest.mark.parametrize("domanda, esterna", [
    ("cosa vedere a Merano", "merano"),   # luogo esterno a una lettera da "marano" (Marano Lagunare)
    ("hotel a Ronchis", "ronchis"),       # "ronchi" (Ronchi dei Legionari)
    ("cosa vedere a Murano", "murano"),
])
def test_refuso_nella_prima_parola_non_scavalca_i_luoghi_esterni(corpus_prima_parola, correttore_nomi, domanda, esterna):
    """Revisione del Task 8.8: un luogo fuori dal corpus non e' un refuso di una nostra localita'."""
    a = analizza_domanda(domanda, corpus_prima_parola, correttore_nomi)
    assert (a.localita, a.esterna) == ([], esterna), (domanda, a)


def test_prima_parola_che_e_anche_un_nome_da_il_nome(corpus_prima_parola, correttore_nomi):
    """"barcys" -> "barcis" e' il nome di Barcis, anche se "barcis" e' pure la prima parola di "Barcis Alto"."""
    assert analizza_domanda("cosa vedere a barcys", corpus_prima_parola, correttore_nomi).localita == ["Barcis"]


# Secondo giro del Task 8.8 (2026-12-07)
_NOMI_GIRO_2 = (*NOMI, "Arta Terme", "Tarvisio", "Marano Lagunare", "Gemona del Friuli", "Cervignano del Friuli")


@pytest.fixture(scope="module")
def corpus_giro_2():
    return costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None) for n in _NOMI_GIRO_2])


@pytest.fixture(scope="module")
def correttore_giro_2():
    return Correttore(["cividale marano gemona cervignano ristorante terme"] * 5)


@pytest.mark.parametrize("domanda, localita", [
    ("ristoranti a maiano", []),  # "maiano" e' a una lettera da "marano" ma anche dal luogo esterno "majano": ambigua
    ("cosa vedere a cividal", ["Cividale del Friuli"]), ("cosa vedere a gemon", ["Gemona del Friuli"]),
    ("cosa vedere a cervignan", ["Cervignano del Friuli"])])
def test_prima_parola_ambigua_con_un_luogo_esterno(corpus_giro_2, correttore_giro_2, domanda, localita):
    assert analizza_domanda(domanda, corpus_giro_2, correttore_giro_2).localita == localita


def test_correttore_ricorda_le_parole_gia_corrette(monkeypatch):
    from rag_fvg import domanda as modulo
    k = Correttore(["cividale ristorante"] * 5)
    assert k.parola("cividal") == "cividale"
    chiamate = []
    monkeypatch.setattr(modulo, "distanza_lettere", lambda *a, **kw: chiamate.append(a) or 3)
    assert k.parola("cividal") == "cividale" and chiamate == []  # la seconda volta non ricalcola
    # istanze diverse non si mescolano
    assert Correttore(["gemona"] * 5).parola("cividal") != "cividale"


@pytest.mark.parametrize("domanda, localita, esterna", [
    ("vorrei andare in Grecia ad Arta", [], "arta"),   # "Arta" e' anche una citta' greca: con "in Grecia" vince il luogo esterno
    ("in Austria ad Arta cosa vedere", [], "arta"),
    ("cosa vedere a Arta", ["Arta Terme"], None),       # senza uno Stato o una regione straniera resta la localita' del FVG
    ("terme ad Arta", ["Arta Terme"], None),
    ("da Villach a Tarvisio", ["Tarvisio"], None),       # Tarvisio non e' anche un luogo esterno
    ("ciclabile dall'Austria a Grado", ["Grado (Italia)"], None),
    ("in Grecia a Tarvisio", ["Tarvisio"], None),        # nome solo nostro: resta
])
def test_omonimo_estero_con_stato_o_regione(corpus_giro_2, correttore_giro_2, domanda, localita, esterna):
    a = analizza_domanda(domanda, corpus_giro_2, correttore_giro_2)
    assert (a.localita, a.esterna) == (localita, esterna), (domanda, a)


def test_omonimo_estero_vicino_all_austria(corpus_giro_2, correttore_giro_2):
    a = analizza_domanda("Tarvisio vicino all'Austria", corpus_giro_2, correttore_giro_2)
    assert (a.localita, a.citate, a.esterna) == ([], ["Tarvisio"], None)


def test_aree_esterne_dal_dump():
    """Stati e regioni fuori dal FVG (pagine QuickbarCountry/QuickbarRegion del dump, esplorazione/crea_luoghi.py)."""
    from rag_fvg.domanda import aree_esterne
    assert {"grecia", "austria", "slovenia", "veneto", "carinzia"} <= aree_esterne() <= luoghi_esterni()
    assert not {"bibione", "lubiana", "villach", "italia", "europa", "carnia"} & aree_esterne()


# Terzo giro del Task 8.8 (2026-12-07): lo Stato o la regione deve stare accanto al nome, nello stesso complemento di luogo
_NOMI_GIRO_3 = (*_NOMI_GIRO_2, "Ronchi dei Legionari", "Moggio Udinese", "San Vito al Tagliamento")


@pytest.fixture(scope="module")
def corpus_giro_3():
    return costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None) for n in _NOMI_GIRO_3])


@pytest.mark.parametrize("domanda, esterna", [
    ("vorrei andare in Grecia ad Arta", "arta"), ("ad Arta in Grecia", "arta"), ("cosa vedere ad Arta, in Grecia", "arta"),
    ("cosa vedere ad Arta (Grecia)", "arta"), ("hotel ad Arta, Grecia", "arta")])
def test_omonimo_estero_stato_accanto_al_nome(corpus_giro_3, correttore_giro_2, domanda, esterna):
    a = analizza_domanda(domanda, corpus_giro_3, correttore_giro_2)
    assert (a.localita, a.esterna) == ([], esterna), (domanda, a)


@pytest.mark.parametrize("domanda, localita", [
    ("atterro a Ronchi e poi vado in Slovenia", "Ronchi dei Legionari"),
    ("vivo in Veneto, come arrivo a Ronchi", "Ronchi dei Legionari"),
    ("a Moggio si va anche in Austria?", "Moggio Udinese"),
    ("siamo in Carinzia, vorremmo andare a Moggio", "Moggio Udinese"),
    ("abito in Austria: cosa vedere a San Vito", "San Vito al Tagliamento"),
    ("dormo ad Arta e poi vado in Austria", "Arta Terme"),
    ("terme ad Arta o in Slovenia?", "Arta Terme"),
    ("vivo in Austria, vorrei andare ad Arta", "Arta Terme"),
    ("vengo dall'Austria ad Arta", "Arta Terme"),  # "dall'": l'Austria e' la partenza, non dove sta Arta
])
def test_omonimo_estero_stato_lontano_dal_nome(corpus_giro_3, correttore_giro_2, domanda, localita):
    """Revisione del terzo giro: uno Stato nominato altrove nella frase non dice dove sta la localita'."""
    a = analizza_domanda(domanda, corpus_giro_3, correttore_giro_2)
    assert localita in a.localita + a.citate and a.esterna is None, (domanda, a)


def test_memoria_del_correttore_ha_un_tetto(monkeypatch):
    from rag_fvg import domanda as modulo
    monkeypatch.setattr(modulo, "MAX_MEMORIA_CORRETTORE", 3)
    k = Correttore(["cividale ristorante"] * 5)
    for p in ("aaaa", "bbbb", "cccc", "dddd", "eeee", "cividal"):
        k.parola(p)
    assert len(k._corrette) <= 3 and k.parola("cividal") == "cividale"


# Quarto giro del Task 8.8: la punteggiatura che unisce due frasi non fa un complemento di luogo
@pytest.mark.parametrize("domanda, localita", [
    ("siamo in Carinzia, a Moggio cosa vedere?", "Moggio Udinese"),
    ("sono in Slovenia, a Ronchi c'è un parcheggio?", "Ronchi dei Legionari"),
    ("in Austria, a Ronchi no", "Ronchi dei Legionari"),
    ("ristoranti a Ronchi, in Slovenia costano meno?", "Ronchi dei Legionari"),
    ("a Moggio, in Austria ci vado dopo", "Moggio Udinese"),
    ("a Moggio (in Austria si va dopo)", "Moggio Udinese"),
    ("ad Arta: in Austria no", "Arta Terme"),
    ("dormo ad Arta; in Austria ci vado in giornata", "Arta Terme"),
    ("ad Arta - in Austria si arriva in un'ora?", "Arta Terme"),
    ("cosa vedere ad Arta, in Austria o in Slovenia", "Arta Terme"),
    ("in Grecia, ad Arta", "Arta Terme"),  # caso raro dichiarato: con la virgola lo Stato prima del nome non vale piu'
    # anche con solo spazio e preposizione lo Stato dopo il nome deve chiudere la frase
    ("a Moggio in Austria ci vado dopo", "Moggio Udinese"),
    ("ad Arta in Austria si arriva in un'ora?", "Arta Terme"),
    ("parcheggio a Ronchi in Slovenia costa meno?", "Ronchi dei Legionari"),
])
def test_omonimo_estero_punteggiatura_fra_due_frasi(corpus_giro_3, correttore_giro_2, domanda, localita):
    a = analizza_domanda(domanda, corpus_giro_3, correttore_giro_2)
    assert localita in a.localita + a.citate and a.esterna is None, (domanda, a)

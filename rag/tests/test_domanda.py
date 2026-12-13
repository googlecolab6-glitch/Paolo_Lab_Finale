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


@pytest.mark.parametrize("domanda,quanti", [
    ("come arrivare", 3), ("come ci arrivo?", 3), ("come arrivare a Sauris", 3),
    ("come ci arrivo in treno?", 1), ("come arrivo a Sauris in autobus", 1), ("c'è una stazione a Sauris?", 1)])
def test_quanti_come_arrivare_senza_mezzo(corpus, correttore, domanda, quanti):
    """Test manuali 2026-12-10, F2: "come arrivare" senza un mezzo vuol dire tutti i modi (auto, treno, autobus sono passaggi
    diversi della sezione): 3; con un mezzo nominato resta una cosa precisa: 1."""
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
    ("in Albania ad Arta cosa vedere", [], "arta"),   # opzione (b): l'Albania contiene un'Arta (dump), l'Austria no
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


# Opzione (b) (2026-12-07): lo Stato o la regione accanto al nome deve contenere davvero un omonimo, secondo il dump (riquadro della
# pagina: Stato, Regione, Territorio; pagine di disambiguazione)
def test_contenitori_esterni_dal_dump():
    from rag_fvg.domanda import aree_esterne, contenitori_esterni
    c = contenitori_esterni()
    assert {"grecia", "epiro", "albania"} <= c["arta"] and "austria" not in c["arta"]
    assert {"veneto", "toscana"} <= c["ronchi"] and "slovenia" not in c["ronchi"]
    assert {"lombardia", "etiopia"} <= c["moggio"] and "austria" not in c["moggio"]
    assert {"cadore", "sicilia", "calabria"} <= c["san vito"]  # San Vito di Cadore, Lo Capo, sullo Ionio: anche "San Vito"
    assert {"abruzzo"} <= c["aquila"]                          # redirect verso L'Aquila
    assert all(v <= aree_esterne() for v in c.values())


@pytest.mark.parametrize("domanda, esterna", [
    ("ad Arta in Albania", "arta"), ("in Epiro ad Arta", "arta"), ("cosa vedere a Moggio in Etiopia", "moggio"),
    ("a Ronchi in Toscana", "ronchi"), ("in Sardegna a San Vito", "san vito"),
    ("a San Vito in Veneto", "san vito"),
    ("a San Vito in Cadore", "san vito"), ("in Sicilia a San Vito", "san vito"),  # nomi composti: San Vito di Cadore, Lo Capo  # nel Veneto ci sono davvero dei San Vito (Altivole, Brendola, Vigonza, Arsie')
])
def test_omonimo_estero_stato_che_lo_contiene(corpus_giro_3, correttore_giro_2, domanda, esterna):
    a = analizza_domanda(domanda, corpus_giro_3, correttore_giro_2)
    assert (a.localita, a.esterna) == ([], esterna), (domanda, a)


@pytest.mark.parametrize("domanda, localita", [
    ("in Veneto ad Arta", "Arta Terme"),             # nel Veneto non c'e' nessuna Arta: si parte dal Veneto
    ("in Austria ad Arta cosa vedere", "Arta Terme"),
    ("a Ronchi in Slovenia!", "Ronchi dei Legionari"),
    ("cosa vedere ad Arta, in Austria", "Arta Terme"),
    ("a Moggio (Austria)", "Moggio Udinese"),
    ("in Carinzia a Moggio", "Moggio Udinese"),
])
def test_omonimo_estero_stato_che_non_lo_contiene(corpus_giro_3, correttore_giro_2, domanda, localita):
    a = analizza_domanda(domanda, corpus_giro_3, correttore_giro_2)
    assert localita in a.localita + a.citate and a.esterna is None, (domanda, a)


# Prova a mano dell'utente (2026-12-07): "in Austria ad Arta cosa vedere" trovava Arta Terme ma cercava "in austria cosa vedere" e non
# trovava nulla. Lo Stato accanto al nome che non lo contiene fa parte del complemento di luogo: si toglie dal testo insieme al nome.
@pytest.mark.parametrize("domanda, localita, testo", [
    ("in Austria ad Arta cosa vedere", "Arta Terme", "cosa vedere"),
    ("come arrivo a Moggio in Austria?", "Moggio Udinese", "come arrivo"),
    ("a Ronchi in Slovenia!", "Ronchi dei Legionari", ""),
    ("vivo in Austria, vorrei andare ad Arta", "Arta Terme", "vivo in austria, vorrei andare"),  # Stato lontano: resta
])
def test_stato_accanto_che_non_contiene_si_toglie_dal_testo(corpus_giro_3, correttore_giro_2, domanda, localita, testo):
    a = analizza_domanda(domanda, corpus_giro_3, correttore_giro_2)
    assert a.localita == [localita] and (testo == "" or a.testo == testo), (domanda, a)


# Richiesta dell'utente (2026-12-07): non confondere parole simili come "maggio" (mese) e "Moggio" (localita')
@pytest.mark.parametrize("domanda, localita, mesi", [
    ("eventi a maggio", [], [5]), ("sagre a magio", [], [5]), ("a Maggio cosa vedere", [], None),
    ("eventi a moggio", ["Moggio Udinese"], []), ("a moggio cosa vedere", ["Moggio Udinese"], None),
    ("a Moggio a maggio cosa c'è?", ["Moggio Udinese"], None),
])
def test_maggio_non_e_moggio(corpus_giro_3, domanda, localita, mesi):
    k = Correttore(["eventi sagre maggio giugno moggio cosa vedere"] * 5)
    a = analizza_domanda(domanda, corpus_giro_3, k)
    assert a.localita == localita and (mesi is None or a.mesi == mesi), (domanda, a)


# Test manuali dell'opzione (b) (2026-12-07). Uno Stato che contiene davvero un omonimo vale anche se la frase continua dopo di lui
# ("ad Arta in Grecia cosa vedere"); il vincolo "lo Stato chiude la frase" resta per gli Stati che non lo contengono, che non
# cambiano la localita' e non si tolgono dal testo ("a Moggio in Austria ci vado dopo"). Vale anche senza preposizione prima del
# nome ("Moggio, Lombardia: dove mangiare") e con "nelle/nei/negli" ("Arta nelle Baleari").
@pytest.mark.parametrize("domanda, esterna", [
    ("a Ronchi in Piemonte cosa vedere", "ronchi"), ("ad arta in grecia cosa vedere", "arta"),
    ("ad Arta in Grecia dove dormire?", "arta"), ("a San Vito in Sicilia ci sono spiagge?", "san vito"),
    ("Moggio, Lombardia: dove mangiare", "moggio"), ("Moggio in Etiopia", "moggio"), ("Arta (Grecia) cosa vedere", "arta"),
    ("Arta nelle Baleari cosa vedere", "arta"), ("ad Arta nelle Baleari", "arta"),
])
def test_omonimo_estero_frase_che_continua_o_senza_preposizione(corpus_giro_3, correttore_giro_2, domanda, esterna):
    a = analizza_domanda(domanda, corpus_giro_3, correttore_giro_2)
    assert a.localita == [] and a.esterna == esterna, (domanda, a)


@pytest.mark.parametrize("domanda, localita, testo", [
    ("a Moggio in Austria ci vado dopo", "Moggio Udinese", "in austria ci vado dopo"),  # Stato che non lo contiene: resta
    ("ad Arta in Austria si arriva in un'ora?", "Arta Terme", None),
    ("cosa vedere ad Arta nei Paesi Bassi", "Arta Terme", None),  # nei Paesi Bassi nessuna Arta
])
def test_omonimo_estero_stato_che_non_lo_contiene_frase_che_continua(corpus_giro_3, correttore_giro_2, domanda, localita, testo):
    a = analizza_domanda(domanda, corpus_giro_3, correttore_giro_2)
    assert a.esterna is None and (localita is None or a.localita == [localita]) and (testo is None or a.testo == testo), (domanda, a)


@pytest.mark.parametrize("domanda, testo", [
    ("Arta nelle Baleari cosa vedere", "cosa vedere"), ("ad Arta in Grecia dove dormire?", "dove dormire"),
    ("Moggio, Lombardia: dove mangiare", "dove mangiare"), ("Arta (Grecia) cosa vedere", "cosa vedere"),
])
def test_omonimo_estero_lo_stato_si_toglie_dal_testo(corpus_giro_3, correttore_giro_2, domanda, testo):
    """Prova sul corpus vero: con "nelle baleari" rimasto nel testo la domanda non era generica e passava "Udine, Nei dintorni"."""
    a = analizza_domanda(domanda, corpus_giro_3, correttore_giro_2)
    assert a.esterna and a.testo == testo, (domanda, a)


# Revisione delle correzioni dopo i test manuali della (b): l'omonimo deve essere un nome nostro esatto o l'inizio di un solo nome
# ("moggio"), non un nome simile per lettere ("carinzia" non e' Carnia, "latina" non e' Latisana); "da" e' una partenza
_NOMI_GIRO_4 = (*_NOMI_GIRO_3, "Carnia", "Latisana", "Lignano Sabbiadoro")


@pytest.fixture(scope="module")
def corpus_giro_4():
    return costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None) for n in _NOMI_GIRO_4])


@pytest.mark.parametrize("domanda", ["sciare in Carinzia, Austria", "Carinzia, Austria: come arrivare", "cosa vedere in Carinzia (Austria)",
                                     "Latina, Lazio: cosa vedere", "Legnano, Lombardia"])
def test_nome_simile_non_e_un_omonimo(corpus_giro_4, correttore_giro_2, domanda):
    a = analizza_domanda(domanda, corpus_giro_4, correttore_giro_2)
    assert not a.omonimo, (domanda, a)


@pytest.mark.parametrize("domanda", ["treno da Moggio in Lombardia quanto ci mette", "da San Vito in Veneto in auto",
                                     "come arrivo da Ronchi in Toscana"])
def test_omonimo_non_dopo_da(corpus_giro_4, correttore_giro_2, domanda):
    a = analizza_domanda(domanda, corpus_giro_4, correttore_giro_2)
    assert not a.omonimo and a.esterna is None, (domanda, a)


@pytest.mark.parametrize("domanda, testo", [
    ("musei ad Arta nell'Epiro", "musei"), ("Moggio in Etiopia", ""), ("ad Arta in Grecia cosa vedere", "cosa vedere"),
])
def test_omonimo_flag_e_nell(corpus_giro_4, correttore_giro_2, domanda, testo):
    a = analizza_domanda(domanda, corpus_giro_4, correttore_giro_2)
    assert a.omonimo and a.localita == [] and (testo == "" or a.testo == testo), (domanda, a)


def test_omonimo_senza_preposizione_toglie_anche_la_preposizione(corpus_giro_4, correttore_giro_2):
    a = analizza_domanda("cosa vedere nel Moggio (Lombardia)", corpus_giro_4, correttore_giro_2)
    assert a.omonimo and a.testo == "cosa vedere", a


# Seconda revisione: un nome trovato per somiglianza ("legnano" -> Lignano) con accanto uno Stato che contiene un luogo con quel nome
# resta un luogo esterno, come prima (risposta "non coperta"); solo il campo `omonimo`, che toglie tutti i passaggi, vuole il nome esatto
@pytest.mark.parametrize("domanda", ["cosa vedere a Legnano in Lombardia", "cosa vedere a Legnano, Lombardia"])
def test_nome_simile_con_lo_stato_resta_esterno(corpus_giro_4, correttore_giro_2, domanda):
    a = analizza_domanda(domanda, corpus_giro_4, correttore_giro_2)
    assert a.localita == [] and a.esterna == "legnano" and not a.omonimo, (domanda, a)


def test_nelle_vicinanze_di(corpus_giro_4, correttore_giro_2):
    a = analizza_domanda("musei nelle vicinanze di Moggio Udinese", corpus_giro_4, correttore_giro_2)
    assert a.vicino_a == "Moggio Udinese" and a.testo == "musei", a


# Task 9.3 (2026-12-08, spec §14.4 e §14.8): una sola regola per le localita' scritte male, anche nei nomi di una parola ("gado",
# "travisio", "venzno"), nel testo dopo una preposizione di luogo e nel filtro. Corpus del secondo giro con "Grado" come titolo.
from rag_fvg.domanda import Correzione, localita_scritta_male  # noqa: E402

_NOMI_REFUSI = (*(n for n in _NOMI_GIRO_2 if n != "Grado (Italia)"), "Grado", "Sappada", "Sappada Vecchia")


@pytest.fixture(scope="module")
def corpus_refusi():
    return costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None) for n in _NOMI_REFUSI])


@pytest.fixture(scope="module")
def correttore_refusi():
    return Correttore(["cividale marano gemona cervignano sappada ristorante terme"] * 5)


@pytest.mark.parametrize("domanda,attesa", [
    # "gado" non e' piu' in parole_it (2026-12-08, esplorazione/crea_parole.py: veniva solo dal piatto "gado-gado"): "vado a gado"
    # -> Grado come chiede la §14.8
    # Regola dei nomi di una parola spenta nel testo (2026-12-08): "travisio" -> Tarvisio con la correzione di prima del Task 9
    # (`Corpus.risolvi`), "venzno" (due lettere) no: lo recupera solo la regola nuova, da ritarare (test dell'interruttore sotto)
    ("cosa vedere a gado", "Grado"), ("musei a travisio", "Tarvisio"), ("cosa fare a venzno", None),
    ("vorrei mangiare a cividal", "Cividale del Friuli"),           # regola 8.8 invariata
    ("gado a udine", "Udine"),                                      # §14.8: "gado" senza preposizione non e' Grado; "udine" intatto
    ("vado a gado", "Grado"), ("vado a udine", "Udine"),            # "vado" resta verbo
    ("andiamo a maiano", None), ("andiamo a merano", None)])        # incerta / luogo esterno
def test_localita_scritte_male_nel_testo(domanda, attesa, corpus_refusi, correttore_refusi):
    a = analizza_domanda(domanda, corpus_refusi, correttore_refusi)
    assert (a.localita[0] if a.localita else None) == attesa


def test_correzione_nel_filtro(corpus_refusi, correttore_refusi):
    f = lambda n: localita_scritta_male(n, corpus_refusi, correttore_refusi, nel_filtro=True)
    assert f("cividal").localita == "Cividale del Friuli" and f("gado").localita == "Grado"
    assert f("cividale del friul").localita == "Cividale del Friuli"
    assert f("maiano") == Correzione(None, ["Marano Lagunare"])      # incerta: c'e' anche Majano (esterno) -> candidati solo FVG
    assert f("villacco") == Correzione(None, []) and f("lubbiana") == Correzione(None, [])   # Review Focus 2


@pytest.mark.parametrize("domanda,attesa", [
    ("cosa vedere a gardo", "Grado"), ("musei a gorizzia", "Gorizia"), ("eventi a pordenoe", "Pordenone"),
    ("dove sciare a sapada", "Sappada")])
def test_refusi_coperti_prima_da_risolvi_restano(domanda, attesa, corpus_refusi, correttore_refusi):
    """Casi che oggi passano da `Corpus.risolvi` (difflib, lettere scambiate): il trasloco nella regola unica non li perde."""
    a = analizza_domanda(domanda, corpus_refusi, correttore_refusi)
    assert a.localita == [attesa], (domanda, a)


def test_luogo_esterno_lontano_non_rende_incerta_la_correzione(corpus_refusi, correttore_refusi):
    """"gado" dista una lettera anche da Godo e "gardo" da Garda (luoghi esterni lontani dal FVG): la correzione resta sicura.
    Majano invece e' un comune del FVG senza pagina: "maiano" resta incerta (test sopra)."""
    f = lambda n: localita_scritta_male(n, corpus_refusi, correttore_refusi, nel_filtro=True)
    assert {"godo", "garda", "majano"} <= luoghi_esterni()
    assert f("gado") == Correzione("Grado", []) and f("gardo") == Correzione("Grado", [])


# Task 9.5 (taratura, spec §14.8 (A) = 0): nel testo nessuna parola giusta diventa una localita'. Regole generali misurate in
# valutazione/misure_prodotto.py --refusi, valide con la regola dei nomi di una parola accesa (fixture `regola_accesa`); il filtro ha
# la sua protezione leggera (`test_filtro_...`).
@pytest.fixture(scope="module")
def correttore_guida():
    """Come `correttore_refusi`, piu' parole che la guida usa una volta sola: un nome di trattoria e un nome di persona."""
    return Correttore(["cividale marano gemona cervignano sappada ristorante terme"] * 5 + ["trattoria da oreste", "il pittore grada"])


@pytest.fixture
def regola_accesa(monkeypatch):
    """Regola dei nomi di una parola accesa nel testo (spenta dal 2026-12-08, da ritarare): alcune protezioni del 9.5 valgono solo
    con lei; a regola spenta il testo segue la correzione di prima del Task 9 (`test_spento_nel_testo_...`)."""
    from rag_fvg import domanda
    monkeypatch.setattr(domanda, "NOMI_DI_UNA_PAROLA_NEL_TESTO", True)


@pytest.mark.usefixtures("regola_accesa")
@pytest.mark.parametrize("domanda", ["cena da gardo", "treno per gardo", "la sagra di gardo", "tra gardo e udine"])
def test_refuso_corretto_solo_dopo_una_preposizione_di_luogo(domanda, corpus_refusi, correttore_refusi):
    """"da", "per", "di", "tra": dopo queste preposizioni viene piu' spesso un nome di persona o di locale ("cena da Oreste")."""
    a = analizza_domanda(domanda, corpus_refusi, correttore_refusi)
    assert "Grado" not in a.localita + a.citate, (domanda, a)


def test_refuso_dopo_preposizione_di_luogo_resta(corpus_refusi, correttore_refusi):
    for domanda in ("cena a gardo", "hotel in gardo", "spiagge verso gardo", "nel gardo"):
        assert "Grado" in analizza_domanda(domanda, corpus_refusi, correttore_refusi).localita, domanda
    assert analizza_domanda("treno da Grado", corpus_refusi, correttore_refusi).citate == ["Grado"]  # il nome esatto vale ovunque


@pytest.mark.usefixtures("regola_accesa")
@pytest.mark.parametrize("domanda", ["cena a oreste", "mostra a grada"])
def test_parola_della_guida_non_diventa_localita(domanda, corpus_refusi, correttore_guida):
    """Regola accesa: una parola che la guida stessa usa, anche una volta sola, e' una parola vera ("Oreste", vicino a Trieste;
    "grada", vicino a Grado) e nel testo non si corregge. Nel filtro resta incerta, con la localita' fra i suggerimenti."""
    a = analizza_domanda(domanda, corpus_refusi, correttore_guida)
    assert a.localita == [] and a.citate == [], (domanda, a)
    # nel filtro "grada" e' una parola italiana: protezione leggera del filtro, incerta con Grado fra i suggerimenti
    assert localita_scritta_male("grada", corpus_refusi, correttore_guida, nel_filtro=True) == Correzione(None, ["Grado"])


@pytest.mark.parametrize("parola", ["goriziani", "udinesi", "venzonese", "pordenonesi", "triestina"])
def test_nomi_degli_abitanti_non_diventano_localita(parola, corpus_refusi, correttore_refusi):
    assert localita_scritta_male(parola, corpus_refusi, correttore_refusi, nel_filtro=False) == Correzione(None, [])
    assert analizza_domanda(f"cena a {parola}", corpus_refusi, correttore_refusi).localita == []


def test_refuso_nella_prima_parola_di_un_nome_lungo_prende_il_nome_intero(corpus_refusi, correttore_refusi):
    """"a Sapada Vecchia": la prima parola corretta ("sappada") e le parole dopo formano un nome esatto -> Sappada Vecchia, non
    Sappada (Task 9.5: "a Lignaon Pineta" dava Lignano Sabbiadoro)."""
    assert analizza_domanda("cosa vedere a Sapada Vecchia", corpus_refusi, correttore_refusi).localita == ["Sappada Vecchia"]
    assert analizza_domanda("cosa vedere a Sapada", corpus_refusi, correttore_refusi).localita == ["Sappada"]


@pytest.mark.usefixtures("regola_accesa")
def test_altra_forma_di_una_parola_italiana_non_diventa_localita(corpus_refusi):
    """"barci" non e' nel vocabolario, ma e' "barca" con un'altra vocale finale, come un plurale o un femminile: e' una parola
    vera, non Barcis scritto male. Nel filtro invece si corregge. "gardo" resta Grado: "garde" e' nel vocabolario, ma o/e non e' una
    coppia di forme della stessa parola italiana."""
    correttore = Correttore(["cividale marano gemona cervignano sappada ristorante terme barca"] * 5)
    assert correttore.italiana("barca") and not correttore.italiana("barci") and correttore.italiana("garde")
    assert analizza_domanda("vado a barci", corpus_refusi, correttore).localita == []
    assert localita_scritta_male("barci", corpus_refusi, correttore, nel_filtro=True).localita == "Barcis"
    assert analizza_domanda("vado a gardo", corpus_refusi, correttore).localita == ["Grado"]


def test_parola_piu_vicina_della_localita_vince(corpus_refusi):
    """"gradne" dista una lettera da "grande" (parola della guida) e due da Grado: e' "grande" scritto male."""
    correttore = Correttore(["cividale marano gemona cervignano sappada ristorante terme grande"] * 5)
    assert analizza_domanda("cena a gradne", corpus_refusi, correttore).localita == []
    assert analizza_domanda("cena a gardo", corpus_refusi, correttore).localita == ["Grado"]


def test_refuso_verso_una_parola_italiana_non_e_un_luogo_esterno():
    """"aquilae": il correttore la porta su "aquila", che e' anche L'Aquila (luogo esterno) ma qui e' la parola italiana (l'uccello,
    nella guida "aquila bicefala"). Un refuso che finisce su una parola italiana non dice che si parla di un luogo esterno: nel
    testo nessun luogo esterno (niente 'non coperta': la ricerca senza filtro trova il museo di Aquileia)."""
    corpus = costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None)
                                for n in ("Aquileia", "Grado")])
    correttore = Correttore(["aquila bicefala aquileia museo"] * 5)
    assert "aquila" in luoghi_esterni() and correttore.italiana("aquila") and correttore.parola("aquilae") == "aquila"
    assert analizza_domanda("museo archeologico a aquilae", corpus, correttore).esterna is None
    assert analizza_domanda("cosa vedere a Lubbiana", corpus, correttore).esterna is not None  # refuso di un luogo esterno vero


def test_luogo_esterno_che_e_anche_parola_italiana_vicina_a_una_localita_resta_ambiguo():
    """"a Aquila": L'Aquila (luogo esterno), l'uccello o Aquileia scritta male (due lettere). Non diventa Aquileia (regola (A): una
    parola giusta non diventa una localita') ma nemmeno un luogo esterno: niente filtro, la ricerca decide (come prima del Task 9).
    Vale solo se la guida scrive la parola anche minuscola, come nome comune ("aquila bicefala"): "a Merano", "a Brescia" restano
    luoghi esterni."""
    corpus = costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None)
                                for n in ("Aquileia", "Marano Lagunare")])
    correttore = Correttore(["aquila bicefala aquileia museo marano Brescia"] * 5)
    a = analizza_domanda("orari museo archeologico a Aquila", corpus, correttore)
    assert a.localita == [] and a.esterna is None, a
    assert analizza_domanda("andiamo a merano", corpus, correttore).esterna == "merano"
    assert correttore.italiana("brescia") and correttore.minuscole["brescia"] == 0
    assert analizza_domanda("cosa vedere a Brescia", corpus, correttore).esterna == "brescia"


def test_interruttore_dei_nomi_di_una_parola_nel_testo(monkeypatch, corpus_refusi, correttore_refusi):
    """Spento (default dal 2026-12-08): nel testo vale la correzione di prima del Task 9 (`Corpus.risolvi` + regola 8.8), che non
    corregge "venzno" (due lettere); il filtro non cambia."""
    from rag_fvg import domanda
    monkeypatch.setattr(domanda, "NOMI_DI_UNA_PAROLA_NEL_TESTO", False)
    assert analizza_domanda("cosa fare a venzno", corpus_refusi, correttore_refusi).localita == []
    assert analizza_domanda("vorrei mangiare a cividal", corpus_refusi, correttore_refusi).localita == ["Cividale del Friuli"]
    assert localita_scritta_male("venzno", corpus_refusi, correttore_refusi, nel_filtro=True).localita == "Venzone"


def test_interruttore_acceso_corregge_i_nomi_di_una_parola_nel_testo(monkeypatch, corpus_refusi, correttore_refusi):
    """La regola resta nel codice per la ritaratura (dopo i Task 10-11): accesa, "venzno" -> Venzone anche nel testo."""
    from rag_fvg import domanda
    monkeypatch.setattr(domanda, "NOMI_DI_UNA_PAROLA_NEL_TESTO", True)
    assert analizza_domanda("cosa fare a venzno", corpus_refusi, correttore_refusi).localita == ["Venzone"]


def test_spento_nel_testo_torna_la_correzione_di_prima_del_task_9(corpus_refusi, correttore_refusi):
    """Spento (default dal 2026-12-08): nel testo si corregge come prima del Task 9 ("gardo", "gorizzia", anche dopo "da"), con due
    protezioni del 9.5 che non tolgono refusi veri: gli abitanti ("goriziani") e il nome intero dopo la prima parola corretta."""
    f = lambda d: analizza_domanda(d, corpus_refusi, correttore_refusi).localita
    assert f("cosa vedere a gardo") == ["Grado"] and f("musei a gorizzia") == ["Gorizia"] and f("cena da gardo") == ["Grado"]
    assert f("cena a goriziani") == [] and f("cosa vedere a Sapada Vecchia") == ["Sappada Vecchia"]


def test_spento_nel_testo_corregge_i_refusi_che_la_guida_stessa_contiene():
    """Richiesta dell'utente 2026-12-08: "a Sapada", "a Goriza" si correggono anche se la guida stessa scrive quelle forme (una
    volta), e "a Duno" anche se "duna" e' una parola italiana: il RAG riconosce la localita' e risponde con il nome giusto."""
    correttore = Correttore(["cividale marano gemona cervignano sappada ristorante terme duna"] * 5 + ["a Sapada e a Goriza"])
    corpus = costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None)
                                for n in ("Sappada", "Gorizia", "Duino", "Grado")])
    f = lambda d: analizza_domanda(d, corpus, correttore).localita
    assert f("cosa vedere a Sapada") == ["Sappada"] and f("musei a Goriza") == ["Gorizia"] and f("castello a Duno") == ["Duino"]


@pytest.mark.parametrize("parola,attesa", [("triste", "Trieste"), ("amare", "Amaro"), ("grada", "Grado")])
def test_filtro_parola_italiana_resta_incerta(parola, attesa):
    """Protezione leggera del filtro (2026-12-08, revisione 9.5 I3: "officina" -> Opicina, "lasagna" -> Fagagna): una parola
    italiana o comune passata come localita' non si corregge in silenzio; resta incerta con la localita' fra i suggerimenti.
    Un refuso che non e' una parola ("cividal", "gado", "gardo") resta una correzione sicura."""
    corpus = costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None)
                                for n in ("Trieste", "Amaro", "Grado", "Cividale del Friuli")])
    correttore = Correttore(["cividale marano gemona ristorante terme"] * 5)
    assert correttore.italiana(parola)
    f = lambda n: localita_scritta_male(n, corpus, correttore, nel_filtro=True)
    assert f(parola) == Correzione(None, [attesa])
    assert f("cividal").localita == "Cividale del Friuli" and f("gado").localita == "Grado" and f("gardo").localita == "Grado"


def test_filtro_parola_della_guida_o_abitanti_resta_incerta():
    """Errori rimasti nel filtro (2026-12-08): una parola che la guida usa anche una volta (un nome di persona o di locale: "oreste")
    o il nome degli abitanti ("udinesi") non si corregge in silenzio; resta incerta con la localita' fra i suggerimenti."""
    corpus = costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None)
                                for n in ("Trieste", "Udine", "Cividale del Friuli")])
    correttore = Correttore(["cividale marano gemona ristorante terme"] * 5 + ["trattoria da oreste"])
    f = lambda n: localita_scritta_male(n, corpus, correttore, nel_filtro=True)
    assert f("oreste") == Correzione(None, ["Trieste"]) and f("udinesi") == Correzione(None, ["Udine"])
    assert f("trieste") == Correzione("Trieste", []) and f("triestr").localita == "Trieste" and f("cividal").localita == "Cividale del Friuli"


def test_filtro_alias_di_tre_lettere_da_solo_correzioni_incerte():
    """Revisione finale: "tris" dista una lettera dall'alias "trs" dell'aeroporto; da un alias cosi' corto la correzione non e' mai
    sicura, ma il nome resta fra i suggerimenti (escluderlo del tutto perdeva "tsr", "tts" e portava "trsv" su Trieste)."""
    corpus = costruisci_corpus([Pagina("Aeroporto di Trieste", "{{QuickbarAirport | Regione = [[Friuli-Venezia Giulia]] }}\ntesto",
                                       None)])
    corpus.alias["trs"] = "Aeroporto di Trieste"
    correttore = Correttore(["aeroporto ristorante terme"] * 5)
    assert localita_scritta_male("trs", corpus, correttore, nel_filtro=True).localita == "Aeroporto di Trieste"
    assert localita_scritta_male("tris", corpus, correttore, nel_filtro=True) == Correzione(None, ["Aeroporto di Trieste"])
    assert localita_scritta_male("tsr", corpus, correttore, nel_filtro=True) == Correzione(None, ["Aeroporto di Trieste"])


def test_spento_nel_testo_luoghi_esterni_dichiarati():
    """Con la regola spenta i refusi nel testo si correggono come prima del Task 9 (la richiesta dell'utente e' correggere
    i nomi scritti male), ma il riconoscimento dei luoghi esterni senza preposizione usa
    `risolvi_esatto` (Task 9.3-9.5, dichiarato): "Legnano cosa vedere" e' un luogo esterno, e la ricerca lo dichiara non coperto.
    Il codice del 7bc2821 lo scambiava per Lignano (`risolvi` per somiglianza) e cercava in tutta la guida."""
    corpus = costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None)
                                for n in ("Lignano Sabbiadoro", "Gorizia", "Udine")])
    corpus.alias["lignano"] = "Lignano Sabbiadoro"
    correttore = Correttore(["ristorante terme udine gorizia"] * 5)
    assert "legnano" in luoghi_esterni() and corpus.risolvi("legnano") == "Lignano Sabbiadoro"  # la somiglianza li confonde
    assert analizza_domanda("Legnano cosa vedere", corpus, correttore).esterna == "legnano"
    a = analizza_domanda("cosa vedere a Legnano", corpus, correttore)  # dal 2026-12-12 (richiesta dell'utente) esterna anche qui
    assert a.localita == [] and a.esterna == "legnano"
    assert analizza_domanda("musei a gorizzia", corpus, correttore).localita == ["Gorizia"]


# 2026-12-12 (richiesta dell'utente): un luogo esterno noto dopo una preposizione non diventa una nostra localita' solo perche' le
# somiglia ("a Legnano" -> Lignano, "a Cordova" -> Cordovado). Resta una correzione se differisce per un solo errore da tastiera: e'
# cosi' che si scrivono male "Sauris", "Sgonico", "Vivaro" (bloccare ogni luogo esterno perdeva quei refusi, spec §14.10)
@pytest.fixture(scope="module")
def corpus_esterni():
    nomi = ("Lignano Sabbiadoro", "Cordovado", "Sauris", "Sgonico", "Vivaro", "Aviano", "Trieste")
    corpus = costruisci_corpus([Pagina(n, "{{QuickbarCity | Regione = [[Friuli-Venezia Giulia]] }}\ntesto", None) for n in nomi])
    corpus.alias["lignano"] = "Lignano Sabbiadoro"
    return corpus


@pytest.mark.parametrize("nome", ["legnano", "cordova", "laviano", "sornico", "triesen"])
def test_luogo_esterno_nel_testo_non_si_corregge(corpus_esterni, correttore_refusi, nome):
    for domanda in (f"cosa vedere a {nome}", f"musei a {nome}"):
        a = analizza_domanda(domanda, corpus_esterni, correttore_refusi)
        assert a.localita == [] and a.esterna == nome, (domanda, a)


@pytest.mark.parametrize("nome, attesa", [("saris", "Sauris"), ("sonico", "Sgonico"), ("vivario", "Vivaro"), ("saviano", "Aviano"),
                                          ("lignnao", "Lignano Sabbiadoro")])
def test_refuso_da_tastiera_si_corregge_anche_se_e_un_luogo_esterno(corpus_esterni, correttore_refusi, nome, attesa):
    assert analizza_domanda(f"cosa vedere a {nome}", corpus_esterni, correttore_refusi).localita == [attesa]


@pytest.mark.parametrize("scritta, giusta, atteso", [
    ("saris", "sauris", True), ("vivario", "vivaro", True), ("gardo", "grado", True), ("grafo", "grado", True),
    ("legnano", "lignano", False), ("laviano", "aviano", False), ("cordova", "cordovado", False), ("grado", "grado", False)])
def test_errore_da_tastiera(scritta, giusta, atteso):
    from rag_fvg.domanda import errore_da_tastiera
    assert errore_da_tastiera(scritta, giusta) is atteso

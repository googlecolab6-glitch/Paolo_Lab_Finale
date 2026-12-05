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

import pytest

from rag_fvg.arricchimento import classifica_al_coperto, dividi_eventi_regionali, estrai_mesi
from rag_fvg.wikitext import Blocco, Scheda


@pytest.mark.parametrize("testo,mesi", [
    ("durante il mese di luglio", [7]),
    ("Secondo e terzo fine settimana di luglio", [7]),
    ("seconda metà di agosto", [8]),
    ("tra giugno e luglio", [6, 7]),
    ("da giugno a settembre", [6, 7, 8, 9]),
    ("in primavera", [3, 4, 5]),
    ("la prima domenica dopo Ferragosto", [8]),
    ("per l'Epifania", [1]),
    ("IN OTTOBRE", [10]),
    ("guigno a settembre", [9]),  # refuso nella fonte: si prende solo ciò che si riconosce
    ("", []),
    ("da novembre a febbraio", [11, 12, 1, 2]),
    ("Natale e Capodanno", [12]),
    ("un importante evento maggiorenne", []),
    ("Invito di Primavera - A Gorizia in marzo", [3]),  # un mese esplicito vince sulla stagione
    ("Estate musicale - A Sesto al Reghena tra giugno e luglio", [6, 7]),
    ("Carnevale", [2]),
    ("Carnevale in primavera", [2]),
    ("feste estive", [6, 7, 8]),
    ("le sagre estivi", [6, 7, 8]),
    ("rassegna primaverile", [3, 4, 5]),
    ("mercatini autunnali", [9, 10, 11]),
    ("mostra invernale", [12, 1, 2]),
    ("rassegna estiva a luglio", [7]),
])
def test_estrai_mesi(testo, mesi):
    assert estrai_mesi(testo) == sorted(mesi)


@pytest.mark.parametrize("tipo,nome,atteso", [
    ("see", "Museo Revoltella", "sì"), ("see", "Duomo di Venzone", "sì"),
    ("see", "Grotta Gigante", "sì"), ("eat", "Trattoria Alla Laguna", "sì"),
    ("see", "Ponte del Diavolo", "no"), ("see", "Lago del Predil", "no"),
    ("do", "Sentiero dei Bambini", "no"), ("see", "Palazzo Pretorio", "non so"),
    ("see", "Montereale", "non so"),  # "monte" solo come parola intera
    ("see", "Via importante", "non so"),
    ("see", "Piazza del Duomo", "non so"),  # parole sì e no insieme
    ("see", "Parco delle Terme", "non so"),
    ("eat", "Parco delle Terme", "sì"),  # il tipo vince sempre
    ("see", "Chiesetta di San Rocco", "sì"), ("see", "Cappella Ottoboni", "sì"), ("see", "Pieve di Rosa", "sì"),
    ("see", "Cimitero militare", "no"),
    ("see", "Castello di Miramare", "non so"), ("see", "Villa Manin", "non so"), ("see", "Palazzo Ducale", "non so"),
])
def test_al_coperto(tipo, nome, atteso):
    assert classifica_al_coperto(Scheda(tipo, nome, {}, None, None)) == atteso


def test_eventi_regionali(corpus_piccolo):
    b = Blocco("Eventi e feste", None, "* Mittelfest - A [[Cividale del Friuli]] (UD) in luglio.\n* Festa Provinciale dell'Uva - A Cormons (GO) in settembre.", [])
    cividale, cormons = dividi_eventi_regionali(b, corpus_piccolo)
    assert (cividale.localita, cividale.mesi) == ("Cividale del Friuli", [7])
    assert cormons.localita is None and cormons.luoghi_citati == ["Cormons"] and cormons.mesi == [9]


def test_eventi_regionali_testo_pulito(corpus_piccolo):
    b = Blocco("Eventi e feste", None, "Intro non puntata.\n* Mittelfest - A Cividale del Friuli (UD) in luglio.", [])
    (e,) = dividi_eventi_regionali(b, corpus_piccolo)
    assert e.localita == "Cividale del Friuli" and e.mesi == [7]
    assert e.testo.startswith("Mittelfest")


def test_eventi_punto_finale_e_frase_successiva(corpus_piccolo):
    b = Blocco("Eventi e feste", None,
               "* Mittelfest - A Cividale del Friuli.\n* Sagra a Cividale del Friuli. Altro.\n* Festa - A Cormons.\n"
               "* Festa - A S. Daniele (UD) in luglio.", [])
    a, b2, c, d = dividi_eventi_regionali(b, corpus_piccolo)
    assert (a.localita, a.luoghi_citati) == ("Cividale del Friuli", [])
    assert (b2.localita, b2.luoghi_citati) == ("Cividale del Friuli", [])
    assert c.localita is None and c.luoghi_citati == ["Cormons"]
    assert d.luoghi_citati == ["S. Daniele"] and d.mesi == [7]  # l'abbreviazione resta intera nel nome


@pytest.mark.parametrize("riga", ["* Il percorso parte a B.", "* Sistemato a N. 5."])
def test_eventi_lettera_singola_senza_punto_finale(corpus_piccolo, riga):
    (e,) = dividi_eventi_regionali(Blocco("Eventi e feste", None, riga, []), corpus_piccolo)
    assert e.luoghi_citati and not any(n.endswith(".") for n in e.luoghi_citati)


def test_eventi_abbreviazione_con_parola_maiuscola(corpus_piccolo):
    (e,) = dividi_eventi_regionali(Blocco("Eventi e feste", None, "* Festa - A S. Daniele (UD) in luglio.", []), corpus_piccolo)
    assert e.luoghi_citati == ["S. Daniele"]


def _eventi(corpus, *righe):
    testo = chr(10).join("* " + r for r in righe)
    return dividi_eventi_regionali(Blocco("Eventi e feste", None, testo, []), corpus)


def test_localita_dal_titolo_dell_evento(corpus_piccolo):
    (e,) = _eventi(corpus_piccolo, "Trieste Film Festival - in gennaio")
    assert e.localita == "Trieste" and e.mesi == [1]
    (e,) = _eventi(corpus_piccolo, "Trieste Film Festival in luglio e agosto.")  # senza separatore: tutta la riga
    assert e.localita == "Trieste"


def test_titolo_con_due_localita_diverse_resta_senza(corpus_piccolo):
    (e,) = _eventi(corpus_piccolo, "Gorizia e Trieste Jazz - in luglio")
    assert e.localita is None


def test_titolo_con_parole_generiche_resta_senza(corpus_piccolo):
    (e,) = _eventi(corpus_piccolo, "Festa della Montagna - in luglio")
    assert e.localita is None


def test_titolo_non_si_usa_se_c_e_gia_una_localita(corpus_piccolo):
    (e,) = _eventi(corpus_piccolo, "Trieste Film Festival - A Cividale del Friuli in luglio")
    assert e.localita == "Cividale del Friuli"


def test_luoghi_prefisso_piu_lungo_che_risolve(corpus_piccolo):
    (e,) = _eventi(corpus_piccolo, "Carnevale - A Opicina sul Carso triestino.")
    assert e.localita == "Opicina" and e.luoghi_citati == []
    (f,) = _eventi(corpus_piccolo, "Festa - A Trieste e Val Canale (UD) in dicembre.")
    assert f.localita == "Trieste" and f.luoghi_citati == ["Val Canale"]


def test_elenco_di_luoghi_con_e(corpus_piccolo):
    (e,) = _eventi(corpus_piccolo, "Festa - A Cormons e Gorizia in maggio.")
    assert e.localita == "Gorizia" and e.luoghi_citati == ["Cormons"]


def test_nome_di_localita_con_e_resta_intero(corpus_piccolo):
    (e,) = _eventi(corpus_piccolo, "Festa - A Cividale del Friuli e Gorizia.")
    assert e.localita == "Cividale del Friuli" and e.luoghi_citati == []


def test_nome_non_risolto_resta_citato(corpus_piccolo):
    (e,) = _eventi(corpus_piccolo, "A Tavola nelle Valli del Natisone.")
    assert e.localita is None and e.luoghi_citati == ["Tavola"]


def test_titolo_solo_corrispondenze_esatte(corpus_piccolo):
    # "Carso" risolverebbe per prefisso in "Carso triestino": nel titolo non basta (parole generiche come "Valli")
    (e,) = _eventi(corpus_piccolo, "Sapori del Carso - in luglio")
    assert e.localita is None
    (e,) = _eventi(corpus_piccolo, "Cividale Jazz - in luglio")  # nemmeno "Cividale" per prefisso
    assert e.localita is None
    (e,) = _eventi(corpus_piccolo, "Grado Film - in luglio")  # un alias esatto vale
    assert e.localita == "Grado (Italia)"

"""Pulizia della risposta finale frase per frase (2026-12-12): distanze e strade che non vengono dagli strumenti."""
import pytest

from agente_fvg.frasi import strade_non_verificate, togli_dettagli_inventati, togli_distanze, togli_frasi, togli_nomi_di_strumenti, togli_province, togli_strade


@pytest.mark.parametrize("testo, atteso", [
    ("Buono. Cattivo qui. Buono.", "Buono. Buono."),
    ("1. **In auto**: buono.\n2. Cattivo.\n3. Buono.", "1. **In auto**: buono.\n3. Buono."),
    ("- Buono. Cattivo.\n- Buono.", "- Buono.\n- Buono."),
    ("Intro.\n\n**Da Trieste**:\n- Cattivo.\n\n**In auto**:\n- Buono.", "Intro.\n\n**In auto**:\n- Buono."),  # titoletto rimasto vuoto
    ("A S. Vito al n. 5 di via Roma. Cattivo.", "A S. Vito al n. 5 di via Roma."),
    ("Buono [1]. Cattivo [2]. Buono [3].", "Buono [1]. Buono [3]."),
    ("Tutto buono.\n\n  Come prima. ", "Tutto buono.\n\n  Come prima. "),
])
def test_togli_frasi(testo, atteso):
    assert togli_frasi(testo, lambda f: "Cattivo" in f) == atteso


@pytest.mark.parametrize("testo, atteso", [
    # o05, risposte vere del 2026-12-12
    ("**In auto**: casello Carnia [1].\n\n**Aeroporto**:\n   - L'aeroporto è a circa 50 km da Moggio Udinese (in linea d'aria) [2].\n"
     "   - Indirizzo: via Aquileia 60 [2].",
     "**In auto**: casello Carnia [1].\n\n**Aeroporto**:\n   - Indirizzo: via Aquileia 60 [2]."),
    ("Arrivi in auto da Trieste o Udine (distanza 70 km da Trieste) [2].", "Arrivi in auto da Trieste o Udine [2]."),
    ("Il castello, a 12 km da Udine, ospita un museo [1].", "Il castello ospita un museo [1]."),
    ("Udine è a 30,2 km da qui. Gemona è a 99 km.", "Udine è a 30,2 km da qui."),   # la prima viene dallo strumento
    ("Vicino (a 5 km) e a 30 km in linea d'aria.", "Vicino e a 30 km in linea d'aria."),
])
def test_distanze_tolte(testo, atteso):
    assert togli_distanze(testo, [30.2], "come arrivo a Moggio?") == atteso


@pytest.mark.parametrize("messaggio", ["quanto dista Moggio da Udine?", "a che distanza è?", "è lontano?", "quanti km sono?"])
def test_se_l_utente_chiede_la_distanza_resta_l_avviso(messaggio):
    """La frase tolta lascerebbe la domanda senza risposta: ci pensa `verifica_distanze`, con il suo avviso."""
    assert togli_distanze("Ecco. Dista 99 km.", [], messaggio) == "Ecco. Dista 99 km."


def test_distanza_unica_frase_resta():
    assert togli_distanze("È a 99 km da Udine.", [], "come arrivo?") == "È a 99 km da Udine."


@pytest.mark.parametrize("testo, noti, atteso", [
    ("Prosegui sulla SS 485 (Strada del Vino).", "autostrada A23", ["SS 485"]),
    ("Prendi l'A23 e poi la SS13.", "autostrada A23, strada statale 13", []),
    ("Prendi la A4 e la S.S. 52.", "autostrada A 4 ... SS52 Carnica", []),
    ("Segui la strada statale 99 e la regionale 5.", "SS 13", ["strada statale 99", "regionale 5"]),
    ("Dista 4 km, l'autobus 5 e la linea A. Nel 2023 a 23 euro.", "", []),
    ("Strada provinciale 13.", "SS 13", ["Strada provinciale 13"]),  # stesso numero, altra strada
])
def test_strade_non_verificate(testo, noti, atteso):
    assert strade_non_verificate(testo, noti) == atteso


def test_strada_inventata_tolta():
    testo = "1. **In auto**:\n   - Casello Carnia sulla A23 [1].\n   - Prosegui sulla SS 485 (Strada del Vino) fino a Moggio."
    assert togli_strade(testo, "casello Carnia, A23") == "1. **In auto**:\n   - Casello Carnia sulla A23 [1]."
    assert togli_strade("Prendi la SS 485.", "") == "Prendi la SS 485."  # non si lascia una risposta vuota


def test_nome_di_strumento_come_citazione_tolto():
    """o05, 2026-12-12: «95,6 km [distanza]»: non è una fonte, per l'utente non vuol dire niente."""
    assert togli_nomi_di_strumenti("Sono 95,6 km [distanza?]. Piove [Meteo], vedi [1] e [F2].") == "Sono 95,6 km. Piove, vedi [1] e [F2]."


@pytest.mark.parametrize("testo, noti, atteso", [
    ("La Villa Carnera a Sequals (Trieste) è aperta.", "Sequals", "La Villa Carnera a Sequals è aperta."),  # prova vera, 2026-12-13
    ("Sauris si trova in provincia di Udine ed è una bella meta.", "Sauris", "Sauris si trova in provincia di Udine ed è una bella meta."),
    ("Musei in provincia di Udine, Gorizia e Pordenone.", "", "Musei in provincia di Udine, Gorizia e Pordenone."),
    ("È a Sequals (Pordenone).", "Sequals, Pordenone", "È a Sequals (Pordenone)."),
    ("Il museo (Udine) e il castello.", "Museo di Udine", "Il museo (Udine) e il castello."),
])
def test_province_inventate(testo, noti, atteso):
    assert togli_province(testo, noti) == atteso


@pytest.mark.parametrize("testo, noti, atteso", [
    # risposte vere del 2026-12-13
    ("Il museo ha abiti e utensili. Il palazzo è situato in Via San Vito, 12. [F1]", "Palazzo Campeis", "Il museo ha abiti e utensili."),
    ("- **Duomo** (chiuso al pubblico, ma l'edificio è visitabile) [F1]", "Duomo", "- **Duomo** [F1]"),
    ("Si trova in Via Grazzano 1 [F1].", "Indirizzo: Via Grazzano 1", "Si trova in Via Grazzano 1 [F1]."),
    ("Si trova in via  del Mercato, 3 [F1].", "via del Mercato", "Si trova in via  del Mercato, 3 [F1]."),
    ("Il castello è chiuso al pubblico [F1].", "Attualmente chiuso al pubblico", "Il castello è chiuso al pubblico [F1]."),
    ("Passi per via Udine e arrivi.", "", "Passi per via Udine e arrivi."),
    # terzo giro: la chiusura settimanale di un altro posto non conferma che il Duomo sia chiuso al pubblico
    ("- **Duomo** (chiuso al pubblico) [F1]", "Museo: chiuso il lunedì. Cripta visitabile", "- **Duomo** [F1]"),
    ("Il Tempietto è bello. Non è accessibile al pubblico [F1].", "Biblioteca aperta al pubblico", "Il Tempietto è bello."),
    ("Il forte non è visitabile [F1].", "Il forte è chiuso per restauro", "Il forte non è visitabile [F1]."),
    ("La villa non è visitabile [F1].", "Villa privata, non visitabile", "La villa non è visitabile [F1]."),
    # risposte vere della sera del 2026-12-13: metri e ingresso gratuito che la guida non dice
    ("Il palazzo ospita mostre. Si trova a circa 800 metri di distanza da Palazzo Campeis. [F2]", "Palazzo Frisacco", "Il palazzo ospita mostre."),
    ("Il rifugio è a 800 metri di altitudine [F1].", "rifugio", "Il rifugio è a 800 metri di altitudine [F1]."),
    ("Dista 800 metri dalla stazione [F1].", "a 800 m dalla stazione", "Dista 800 metri dalla stazione [F1]."),
    ("- **Palazzo Pretorio** [F2]: ex sede amministrativa con accesso gratuito.", "Palazzo Pretorio", "- **Palazzo Pretorio** [F2]: ex sede amministrativa."),
    ("Il museo è bello. L'ingresso è gratuito [F1].", "museo", "Il museo è bello."),
    ("Il museo è bello. L'ingresso è gratuito [F1].", "Prezzo: gratis", "Il museo è bello. L'ingresso è gratuito [F1]."),
    ("Non so se l'ingresso è gratuito.", "museo", "Non so se l'ingresso è gratuito."),
])
def test_dettagli_inventati(testo, noti, atteso):
    assert togli_dettagli_inventati(testo, noti) == atteso

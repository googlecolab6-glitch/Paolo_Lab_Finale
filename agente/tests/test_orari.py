"""Gli orari della risposta devono essere quelli della guida (Casa Carnera, telecabina del Lussari)."""
from datetime import date

import pytest
from contratti_fvg.modelli import RichiestaChat

from agente_fvg.ciclo import esegui_turno
from agente_fvg.modello import ChiamataRichiesta, RispostaModello
from agente_fvg.orari import correggi_orari, per_esteso
from tests.finti import ModelloFinto, StrumentiFinti


def passaggio(nome, orari, localita="Sequals", testo=""):
    return {"id": nome, "nome": nome, "localita": localita, "testo": f"{nome}\n{testo}\nOrari: {orari}",
            "info": {"orari": orari}}


CARNERA = passaggio("Villa Carnera", "Maggio-Ottobre: DOM 15:00-19:00")
LUSSARI = passaggio("Telecabina Monte Lussari", "tutti i giorni: dal 1 giugno al 1 settembre - 09:00-17:15", "Tarvisio")
MUSEO = passaggio("Museo archeologico nazionale", "Mar-dom 8:30 – 19:30", "Aquileia")


@pytest.mark.parametrize("testo, atteso", [
    ("Maggio-Ottobre: DOM 15:00-19:00", "Maggio-Ottobre: domenica 15:00-19:00"),
    ("Lun-Ven 08:30-12:30, Sab 09:00-13:00", "lunedì-venerdì 08:30-12:30, sabato 09:00-13:00"),
    ("Mar e Dom 9:00-13:00", "martedì e domenica 9:00-13:00"),
    ("apr-set 9.30-17.30", "aprile-settembre 9.30-17.30"),
    ("feb-mar", "febbraio-marzo"),
    ("giov.- dom. 12.30", "giovedì- domenica 12.30"),
    ("lun.- mar. 19.30 - 23.00", "lunedì- martedì 19.30 - 23.00"),
    ("da aprile a ottobre", "da aprile a ottobre"),
])
def test_abbreviazioni_per_esteso(testo, atteso):
    assert per_esteso(testo) == atteso


@pytest.mark.parametrize("sbagliata", [
    "Villa Carnera è aperta da maggio a ottobre, il sabato dalle 15:00 alle 19:00 [F1].",
    "La casa è aperta dal 15 ottobre al 31 maggio, la domenica dalle 15:00 alle 19:00 [F1].",
    "È aperta tutti i giorni da maggio a ottobre dalle 15 alle 19 [F1].",
    "È aperta la domenica dalle 10:00 alle 19:00 [F1].",
])
def test_un_orario_sbagliato_diventa_quello_della_guida(sbagliata):
    nuovo = correggi_orari(sbagliata + " L'ingresso è gratuito [F1].", {"F1": CARNERA}, "")
    assert "Maggio-Ottobre: domenica 15:00-19:00 [F1]" in nuovo
    assert "Villa Carnera" in nuovo and "L'ingresso è gratuito [F1]." in nuovo
    assert not any(x in nuovo for x in ("sabato", "31 maggio", "tutti i giorni", "10:00"))


def test_la_data_sbagliata_del_lussari():
    testo = "Costa 14 € [F1]. Gli orari di apertura sono dal 1° giugno al 30 settembre (dal lunedì alla domenica, 09:00-17:15)."
    nuovo = correggi_orari(testo, {"F1": LUSSARI}, "")
    assert "30 settembre" not in nuovo and "1 settembre" in nuovo and nuovo.startswith("Costa 14 € [F1].")


@pytest.mark.parametrize("giusta, fonti", [
    ("È aperta da maggio a ottobre, la domenica dalle 15 alle 19 [F1].", {"F1": CARNERA}),
    ("È aperta solo la domenica (15.00–19.00), da maggio ad ottobre [F1].", {"F1": CARNERA}),
    ("È aperto tutti i giorni dal 1° giugno al 1° settembre, dalle 9:00 alle 17:15 [F1].", {"F1": LUSSARI}),
    ("È aperto dal martedì alla domenica, 8:30-19:30; il lunedì è chiuso [F1].", {"F1": MUSEO}),
    ("Orari: Mar-dom 8:30 – 19:30 [F1].", {"F1": MUSEO}),
    ("Da maggio a ottobre è aperta la domenica; oggi e sabato è chiusa [F1].", {"F1": CARNERA}),
    ("Sabato a Sequals è prevista pioggia, 12 °C.", {"F1": CARNERA}),
    ("Il museo è del 1952 [F1].", {"F1": MUSEO}),
    ("La guida non riporta gli orari di apertura.", {}),
])
def test_un_orario_giusto_non_cambia(giusta, fonti):
    assert correggi_orari(giusta, fonti, "") == giusta


def test_il_giorno_chiesto_dall_utente_non_e_un_errore():
    testo = "Sabato non è aperta: apre la domenica dalle 15 alle 19, da maggio a ottobre [F1]."
    assert correggi_orari(testo, {"F1": CARNERA}, "Sabato è aperta la casa di Carnera?") == testo


def test_con_piu_passaggi_vale_quello_citato():
    testo = "- Il museo è aperto da martedì a domenica, 8:30-19:30 [F2].\n- La casa è aperta da martedì a domenica [F1]."
    nuovo = correggi_orari(testo, {"F1": CARNERA, "F2": MUSEO}, "")
    prima, seconda = nuovo.split("\n")
    assert prima == testo.split("\n")[0]
    assert seconda.startswith("- ") and "domenica 15:00-19:00 [F1]" in seconda and "martedì" not in seconda


def test_senza_etichetta_contano_tutti_i_passaggi_e_si_toglie_la_frase():
    fonti = {"F1": CARNERA, "F2": MUSEO}
    assert correggi_orari("Aperto da martedì a domenica, 8:30-19:30.", fonti, "") == "Aperto da martedì a domenica, 8:30-19:30."
    assert correggi_orari("Bel posto [F1]. È aperto dalle 7:15 alle 8:00.", fonti, "") == "Bel posto [F1]."


def test_un_orario_senza_il_periodo_o_i_giorni_si_completa():
    for testo in ("È aperta la domenica dalle 15:00 alle 19:00 [F1].", "È aperta da maggio a ottobre, dalle 15 alle 19 [F1]."):
        assert "Maggio-Ottobre: domenica 15:00-19:00 [F1]" in correggi_orari(testo, {"F1": CARNERA}, "")
    diviso = "È aperta da maggio a ottobre [F1]. L'orario è la domenica dalle 15 alle 19 [F1]."
    assert correggi_orari(diviso, {"F1": CARNERA}, "") == diviso


def test_la_stessa_correzione_una_volta_sola():
    testo = "È aperta il sabato dalle 15:00 [F1]. Gli orari sono dalle 10:00 alle 12:00 [F1]."
    assert correggi_orari(testo, {"F1": CARNERA}, "").count("15:00-19:00") == 1


def test_senza_etichetta_non_si_attribuiscono_gli_orari_di_un_altro_luogo():
    fonti = {"F1": CARNERA, "F2": {"nome": "Trattoria Rossi", "localita": "Sequals", "testo": "Trattoria Rossi", "info": {}}}
    testo = "La Trattoria Rossi cucina piatti tipici [F2]. È aperta dalle 7:15 alle 8:00."
    assert correggi_orari(testo, fonti, "") == "La Trattoria Rossi cucina piatti tipici [F2]."


# Risposta vera di Qwen3 8B del 2026-12-13: l'etichetta è due frasi dopo quella sugli orari.
RISPOSTA_VERA = ("La casa di Primo Carnera a Sequals è stata trasformata in museo e i suoi orari di apertura sono: **dal 15 maggio all'1 "
                 "ottobre, domenica dalle 15:00 alle 19:00**. L’ingresso è gratuito. Per ulteriori dettagli, puoi visitare il sito "
                 "[villacarnera.com](http://villacarnera.com) [F1].")


@pytest.mark.anyio
async def test_nel_turno_esce_l_orario_della_guida_con_la_fonte():
    p = {**CARNERA, "id": "Sequals#Cosa_vedere#1", "sezione": "Cosa vedere", "url": "https://it.wikivoyage.org/wiki/Sequals",
         "testo": CARNERA["testo"] + "\nSito: http://villacarnera.com"}
    modello = ModelloFinto([
        RispostaModello(None, [ChiamataRichiesta("1", "cerca_luoghi", '{"query": "casa di Primo Carnera"}')]),
        RispostaModello(RISPOSTA_VERA, [])])
    r = await esegui_turno(RichiestaChat(id_conversazione="c", messaggio="Quando è aperta la casa di Primo Carnera?", cronologia=[]),
                           modello, StrumentiFinti({"cerca_luoghi": [{"risultati": [p]}]}), 6, date(2026, 12, 13))
    assert "Maggio-Ottobre: domenica 15:00-19:00 [1]" in r.risposta and "15 maggio" not in r.risposta
    assert [f.id for f in r.fonti] == ["Sequals#Cosa_vedere#1"]
    visto = modello.chiamate_ricevute[1][-1]["content"]  # il modello legge i giorni per esteso
    assert "domenica 15:00-19:00" in visto and "DOM" not in visto


# --- Revisione indipendente del 2026-12-13: risposte giuste rovinate e errori non visti ---
BUNKER = passaggio("Bunker 3", "chiuso il martedì", "Trasaghis")
GIGANTE = passaggio("Grotta Gigante", "Settembre-Febbraio: Mar-Dom, Marzo-Agosto: Lun-Dom, chiuso 25 dicembre e 1° gennaio")


@pytest.mark.parametrize("giusta, passaggi", [
    ("Sabato 19 dicembre a Cividale è prevista pioggia, quindi conviene visitare luoghi al chiuso.", {"F1": CARNERA}),
    ("Lunedì 14 dicembre è previsto sole, ideale per stare all'aperto.", {"F1": CARNERA}),
    ("Serve cucina tipica ed è aperto tutti i giorni tranne il martedì [F1].", {"F1": BUNKER}),
    ("È aperto dal mercoledì al lunedì [F1].", {"F1": BUNKER}),
    ("Il martedì è chiuso [F1].", {"F1": BUNKER}),
    ("A luglio la Grotta Gigante è aperta tutti i giorni [F1].", {"F1": GIGANTE}),
    ("Domani, lunedì 14 dicembre, il museo è chiuso [F1].", {"F1": MUSEO}),
    ("Il lunedì, purtroppo, il museo è chiuso [F1].", {"F1": MUSEO}),
    ("È aperto martedì, mercoledì e giovedì, chiuso lunedì [F1].", {"F1": MUSEO}),
    ("Oggi, domenica 13 dicembre 2026, il museo è aperto dalle 8:30 alle 19:30 [F1].", {"F1": MUSEO}),
    ("È aperto da martedì a domenica dalle 8:30 alle 19:30 [F1]. Chiusura della biglietteria alle 19:30 [F1].", {"F1": MUSEO}),
    ("È aperto la domenica dalle 3 del pomeriggio alle 7 di sera, da maggio a ottobre [F1].", {"F1": CARNERA}),
    ("È aperto da martedì a domenica, ingresso € 8.50 [F1].", {"F1": MUSEO}),
    ("È aperta il sabato e la domenica [F1].", {"F1": passaggio("Trattoria", "Aperta nei weekend")}),
])
def test_revisione_risposte_giuste_intatte(giusta, passaggi):
    assert correggi_orari(giusta, passaggi, "") == giusta


@pytest.mark.parametrize("sbagliata, p", [
    ("Il ristorante è aperto il martedì [F1].", BUNKER),
    ("È aperto tutti i giorni [F1].", BUNKER),
    ("Il museo è chiuso la domenica [F1].", MUSEO),
    ("Domani, lunedì 14 dicembre, il museo è aperto [F1].", MUSEO),
])
def test_revisione_giorni_di_chiusura(sbagliata, p):
    assert "orari secondo la guida" in correggi_orari(sbagliata, {"F1": p}, "")


def test_tutti_i_mesi_per_esteso():
    from agente_fvg.orari import MESI, _mesi
    for i, mese in enumerate(MESI):
        assert _mesi(f"aperto in {mese}", False)[0] == {i}, mese
        assert per_esteso(f"aperto in {mese}") == f"aperto in {mese}"


def test_mar_dopo_un_ora_e_martedi():
    assert per_esteso("9:00-13:00 mar-dom") == "9:00-13:00 martedì-domenica"


# --- Seconda verifica del revisore ---
@pytest.mark.parametrize("giusta, p", [
    ("Il museo apre alle 8:30 e chiude alle 19:30 dal martedì alla domenica [F1].", MUSEO),
    ("Dal martedì alla domenica il museo chiude alle 19:30 [F1].", MUSEO),
    ("Orario di chiusura dal martedì alla domenica: 19:30 [F1].", MUSEO),
    ("Il museo è aperto tutti i giorni (chiuso il lunedì) [F1].", MUSEO),
    ("Il museo è aperto tutti i giorni, ma non il lunedì [F1].", MUSEO),
    ("La casa è aperta la domenica ed è chiusa da novembre ad aprile [F1].", CARNERA),
    ("Apre la domenica da maggio a ottobre, quindi a dicembre è chiusa [F1].", CARNERA),
])
def test_seconda_verifica_risposte_giuste_intatte(giusta, p):
    assert correggi_orari(giusta, {"F1": p}, "") == giusta


@pytest.mark.parametrize("sbagliata, p", [
    ("Il museo chiude la domenica [F1].", MUSEO),
    ("Il museo è aperto tutti i giorni [F1].", MUSEO),
    ("Il museo è aperto da martedì a domenica, chiuso a gennaio [F1].", MUSEO),   # la guida non parla di mesi
    ("La casa è aperta la domenica, chiusa da giugno a settembre [F1].", CARNERA),
])
def test_seconda_verifica_errori_visti(sbagliata, p):
    assert "orari secondo la guida" in correggi_orari(sbagliata, {"F1": p}, "")


def test_un_giorno_di_chiusura_non_chiude_il_mese():
    testo = "Da settembre a febbraio è aperta da martedì a domenica, chiusa il 25 dicembre e il 1° gennaio [F1]."
    assert correggi_orari(testo, {"F1": GIGANTE}, "") == testo

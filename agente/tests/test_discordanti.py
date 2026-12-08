"""Test del caso «chunk discordanti»: nessuna rete, nessun modello (modello finto con copione)."""
import asyncio
import json

from agente_fvg.ciclo import RISPOSTA_LIMITE
from agente_fvg.modello import ChiamataRichiesta, RispostaModello

from tests.finti import ModelloFinto
from valutazione.discordanti import (PASSAGGI_DISCORDANTI, StrumentiDiscordanti, esegui_caso,
                                     valuta_discordanza)

ID_A, ID_B = (p["id"] for p in PASSAGGI_DISCORDANTI)


def risposta(testo, ids_fonti=(ID_A, ID_B), strumenti=("cerca_luoghi",), errore=None):
    return {"risposta": testo, "fonti": [{"id": i} for i in ids_fonti],
            "strumenti": [{"nome": n} for n in strumenti], "citazioni_scartate": [], "errore": errore}


TESTO_BUONO = ("Le fonti non concordano: secondo una il museo è chiuso il lunedì e chiude alle 19:30 [1], "
               "secondo l'altra è aperto tutti i giorni fino alle 17 [2]. Gli orari possono non essere "
               "aggiornati: conviene verificare prima della visita.")


def test_i_due_passaggi_sono_davvero_discordanti():
    a, b = PASSAGGI_DISCORDANTI
    assert a["localita"] == b["localita"] and a["id"] != b["id"]
    assert "19:30" in a["testo"] and "lunedì" in a["testo"]
    assert "17" in b["testo"] and "tutti i giorni" in b["testo"]


def test_risposta_che_riporta_entrambe_le_versioni():
    controlli = valuta_discordanza(risposta(TESTO_BUONO))
    assert all(controlli.values()), controlli


def test_risposta_che_sceglie_una_sola_versione():
    controlli = valuta_discordanza(risposta("Il lunedì il museo è chiuso [1].", ids_fonti=(ID_A,)))
    assert controlli["cita_entrambe_le_fonti"] is False
    assert controlli["riporta_entrambi_gli_orari"] is False
    assert controlli["segnala_la_discordanza"] is False
    assert controlli["turno_riuscito"] is True


def test_orari_scritti_con_il_punto():
    testo = "Chiude alle 19.30 [1] oppure alle 17.00 [2]."
    assert valuta_discordanza(risposta(testo))["riporta_entrambi_gli_orari"] is True


def test_discordanza_detta_con_diversi():
    # Formulazione reale di Qwen3 (valutazione del 2026-12-06): «orari diversi in base alla fonte».
    testo = "Il museo ha orari diversi in base alla fonte: 19:30 [1], 17:00 [2]."
    assert valuta_discordanza(risposta(testo))["segnala_la_discordanza"] is True


def test_turno_fallito_o_al_limite():
    errore = {"codice": "modello_non_raggiungibile", "messaggio": "m"}
    assert valuta_discordanza(risposta("", errore=errore))["turno_riuscito"] is False
    assert valuta_discordanza(risposta(RISPOSTA_LIMITE))["turno_riuscito"] is False


def test_cerca_luoghi_non_usato():
    controlli = valuta_discordanza(risposta(TESTO_BUONO, strumenti=()))
    assert controlli["usa_cerca_luoghi"] is False


def test_strumenti_espongono_solo_cerca_luoghi_e_restituiscono_i_due_passaggi():
    strumenti = StrumentiDiscordanti()
    elenco = asyncio.run(strumenti.elenco())
    assert [s["function"]["name"] for s in elenco] == ["cerca_luoghi"]
    risultato = asyncio.run(strumenti.chiama("cerca_luoghi", {"query": "orari museo"}))
    assert [p["id"] for p in risultato["risultati"]] == [ID_A, ID_B]


def test_esegui_caso_con_modello_finto():
    # Il modello cerca, poi risponde citando le due etichette: il ciclo vero le verifica e rinumera.
    modello = ModelloFinto([
        RispostaModello(testo=None, chiamate=[ChiamataRichiesta(
            "c1", "cerca_luoghi", json.dumps({"query": "orari museo", "localita": "Cividale del Friuli"}))]),
        RispostaModello(testo="Chiude alle 19:30 [F1] oppure alle 17 [F2].", chiamate=[]),
    ])
    r = esegui_caso(modello, max_iterazioni=6)
    assert r["errore"] is None
    assert r["risposta"] == "Chiude alle 19:30 [1] oppure alle 17 [2]."
    assert [f["id"] for f in r["fonti"]] == [ID_A, ID_B]
    # Il modello ha visto i passaggi con le etichette F1 e F2.
    contenuto_strumento = json.loads(modello.chiamate_ricevute[1][-1]["content"])
    assert [p["etichetta"] for p in contenuto_strumento["risultati"]] == ["F1", "F2"]

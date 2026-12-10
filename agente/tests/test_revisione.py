"""Revisione della bozza (batteria mirata del 2026-12-10).

Dopo le correzioni dei test manuali i ko rimasti erano tutti del modello, nella risposta finale: distanze scritte senza
chiamare `distanza` (o05 Moggio, c03 Tarcento: la verifica le toglieva ma restava «[distanza non verificata]»), nessuna
etichetta di fonte pur avendo i passaggi (o05), la `nota` «la guida non descrive Cormons» non riferita (t02).
Il codice riconosce queste violazioni sulla bozza e chiede al modello UNA riscrittura con i problemi elencati; il modello
può anche chiamare strumenti (per esempio `distanza`). Le verifiche di sempre restano sulla risposta che esce.
"""
import json
from datetime import date

import pytest
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import EventoTesto, RichiestaChat

from agente_fvg.ciclo import esegui_turno
from agente_fvg.config import carica_config
from agente_fvg.distanze import MARCATORE_DISTANZA
from agente_fvg.modello import ChiamataRichiesta, RispostaModello
from tests.finti import ModelloFinto, StrumentiFinti

pytestmark = pytest.mark.anyio

OGGI = date(2026, 12, 10)
NOTA_CORMONS = ("'Cormons' è un comune del Friuli Venezia Giulia che la guida non descrive: "
                "questi passaggi lo nominano soltanto.")


def _richiesta(messaggio="Cosa vedere?"):
    return RichiestaChat(id_conversazione="c1", messaggio=messaggio, cronologia=[])


def _chiamata(id_, nome, argomenti):
    return RispostaModello(testo=None, chiamate=[ChiamataRichiesta(id_, nome, json.dumps(argomenti))])


def _testo(t):
    return RispostaModello(testo=t, chiamate=[])


def _passaggi(nota=None):
    p = carica_esempio("cerca_luoghi_ok")
    if nota:
        p["nota"] = nota
    return p


async def _turno(modello, strumenti, max_iterazioni=6, eventi=None, revisione=True):
    return await esegui_turno(_richiesta(), modello, strumenti, max_iterazioni, OGGI, eventi, revisione_bozza=revisione)


def _richiesta_di_revisione(modello, indice):
    ultimo = modello.chiamate_ricevute[indice][-1]
    assert ultimo["role"] == "user"
    return ultimo["content"]


async def test_distanza_inventata_chiede_la_riscrittura_e_il_modello_chiama_distanza():
    modello = ModelloFinto([
        _testo("L'aeroporto è a 40 km da Moggio."),
        _chiamata("d", "distanza", {"da": "Moggio Udinese", "a": "Ronchi dei Legionari"}),
        _testo("L'aeroporto è a 74 km da Moggio, in linea d'aria."),
    ])
    r = await _turno(modello, StrumentiFinti({"distanza": [{"km": 74}]}))
    assert r.risposta == "L'aeroporto è a 74 km da Moggio, in linea d'aria."
    richiesta = _richiesta_di_revisione(modello, 1)
    assert "`distanza`" in richiesta and "40 km" in richiesta
    assert [s.nome for s in r.strumenti] == ["distanza"]


async def test_una_sola_revisione_poi_valgono_le_verifiche_di_sempre():
    modello = ModelloFinto([_testo("Trieste è a 30 km."), _testo("Trieste è a 31 km.")])
    r = await _turno(modello, StrumentiFinti({}))
    assert len(modello.chiamate_ricevute) == 2
    assert MARCATORE_DISTANZA in r.risposta  # la seconda bozza resta sbagliata: la verifica la corregge come prima


async def test_risposta_senza_etichette_con_passaggi_chiede_le_citazioni():
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "musei"}),
        _testo("Visita il museo archeologico."),
        _testo("Visita il museo archeologico [F1]."),
    ])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi()]}))
    assert "[F1]" in _richiesta_di_revisione(modello, 2)
    assert r.risposta == "Visita il museo archeologico [1]." and len(r.fonti) == 1


async def test_nota_non_riferita_chiede_di_riferirla():
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "cosa vedere a Cormons"}),
        _testo("A Cormons c'è il Collio [F1]."),
        _testo("La guida non descrive Cormons: la nomina per il Collio [F1]."),
    ])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi(NOTA_CORMONS)]}))
    assert NOTA_CORMONS in _richiesta_di_revisione(modello, 2)
    assert r.risposta.startswith("La guida non descrive Cormons")


@pytest.mark.parametrize("risposta", [
    "La guida non descrive Cormons, ma lo nomina per il Collio [F1].",
    "Cormons non è descritta nella guida; compare nel Collio [F1].",
])
async def test_nota_riferita_nessuna_revisione(risposta):
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "cosa vedere a Cormons"}), _testo(risposta)])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi(NOTA_CORMONS)]}))
    assert len(modello.chiamate_ricevute) == 2


async def test_bozza_corretta_nessuna_chiamata_in_piu():
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "musei"}), _testo("Il museo [F1].")])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi()]}))
    assert len(modello.chiamate_ricevute) == 2 and r.risposta == "Il museo [1]."


async def test_spenta_nessuna_revisione():
    modello = ModelloFinto([_testo("Trieste è a 30 km.")])
    r = await _turno(modello, StrumentiFinti({}), revisione=False)
    assert len(modello.chiamate_ricevute) == 1 and MARCATORE_DISTANZA in r.risposta


async def test_all_ultimo_giro_niente_revisione_e_resta_la_bozza():
    # Senza giri rimasti la revisione non parte: meglio la bozza verificata che la risposta di limite raggiunto.
    modello = ModelloFinto([_testo("Trieste è a 30 km.")])
    r = await _turno(modello, StrumentiFinti({}), max_iterazioni=1)
    assert len(modello.chiamate_ricevute) == 1 and MARCATORE_DISTANZA in r.risposta


async def test_revisione_che_finisce_i_giri_restituisce_la_bozza():
    # La riscrittura chiama strumenti fino al limite: si restituisce la bozza verificata, non il messaggio di limite.
    modello = ModelloFinto([
        _testo("Trieste è a 30 km."),
        _chiamata("d", "distanza", {"da": "Udine", "a": "Trieste"}),
    ])
    r = await _turno(modello, StrumentiFinti({"distanza": [{"km": 61}]}), max_iterazioni=2)
    assert r.risposta.startswith(f"Trieste è a {MARCATORE_DISTANZA}")


async def test_in_streaming_la_riscrittura_non_si_accoda_alla_bozza():
    # L'interfaccia accoda i pezzi di testo: la riscrittura non si trasmette, arriva con l'evento `fine`.
    ricevuti = []

    async def eventi(e):
        ricevuti.append(e)

    modello = ModelloFinto([_testo("Trieste è a 30 km."), _testo("Trieste è lontana.")])
    r = await _turno(modello, StrumentiFinti({}), eventi=eventi)
    assert r.risposta == "Trieste è lontana."
    assert "lontana" not in "".join(e.testo for e in ricevuti if isinstance(e, EventoTesto))


def test_config_revisione_bozza():
    assert carica_config({}).revisione_bozza is True
    assert carica_config({"REVISIONE_BOZZA": "0"}).revisione_bozza is False


# Giro 4 della batteria mirata: tre violazioni nuove, tutte riconoscibili nel codice.
NON_COPERTA_CORMONS = {"errore": "localita_non_coperta",
                       "messaggio": "'Cormons' è un comune del Friuli Venezia Giulia che la guida non descrive. Altre pagine "
                                    "possono nominarlo: ripeti la ricerca senza «localita» con il nome nella «query»."}


async def test_non_coperta_senza_cerca_luoghi_chiede_di_chiamarlo():
    # t02: «Ronchi in Piemonte non è coperta» detto senza chiamare lo strumento.
    modello = ModelloFinto([
        _testo("La località Ronchi in Piemonte non è coperta."),
        _chiamata("a", "cerca_luoghi", {"query": "cosa vedere", "localita": "Ronchi in Piemonte"}),
        _testo("Ronchi in Piemonte non è coperta dalla guida."),
    ])
    err = {"errore": "localita_non_coperta", "messaggio": "'Ronchi' in Piemonte è fuori dal Friuli Venezia Giulia."}
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [err]}))
    assert "`cerca_luoghi`" in _richiesta_di_revisione(modello, 1)
    assert [s.nome for s in r.strumenti] == ["cerca_luoghi"]


async def test_non_coperta_dopo_cerca_luoghi_nessuna_revisione():
    err = {"errore": "localita_non_coperta", "messaggio": "'Bibione' è fuori dal Friuli Venezia Giulia."}
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "spiagge", "localita": "Bibione"}),
                            _testo("Bibione non è coperta dalla guida.")])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [err]}))
    assert len(modello.chiamate_ricevute) == 2


async def test_invito_a_ripetere_la_ricerca_non_seguito():
    # t02 Cormons: il messaggio di errore chiede di ripetere la ricerca senza filtro e il modello risponde subito.
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "cosa vedere", "localita": "Cormons"}),
        _testo("La guida non ha informazioni su Cormons."),
        _chiamata("b", "cerca_luoghi", {"query": "cosa vedere a Cormons"}),
        _testo("La guida non descrive Cormons, ma lo nomina per il Collio [F1]."),
    ])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [NON_COPERTA_CORMONS, _passaggi(NOTA_CORMONS)]}))
    assert "ripeti la ricerca" in _richiesta_di_revisione(modello, 2)
    assert len(r.fonti) == 1


async def test_invito_seguito_nessuna_revisione():
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "cosa vedere", "localita": "Cormons"}),
        _chiamata("b", "cerca_luoghi", {"query": "cosa vedere a Cormons"}),
        _testo("La guida non descrive Cormons, ma lo nomina per il Collio [F1]."),
    ])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [NON_COPERTA_CORMONS, _passaggi(NOTA_CORMONS)]}))
    assert len(modello.chiamate_ricevute) == 3


@pytest.mark.parametrize("consiglio, nome", [
    ("Per gli orari consulta il sito dell'**ATM Friuli Venezia Giulia**.", "ATM Friuli Venezia Giulia"),
    ("Controlla gli orari sull'app come Trenitalia.", "Trenitalia"),
    ("Informazioni su www.turismofvg.it.", "www.turismofvg.it"),
])
async def test_sito_o_azienda_fuori_dai_risultati(consiglio, nome):
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "come arrivare"}),
        _testo(f"Stazione di Carnia [F1]. {consiglio}"),
        _testo("Stazione di Carnia [F1]."),
    ])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi()]}))
    richiesta = _richiesta_di_revisione(modello, 2)
    assert nome in richiesta and "risultati" in richiesta
    assert r.risposta == "Stazione di Carnia [1]."


async def test_sito_presente_nei_risultati_nessuna_revisione():
    passaggi = _passaggi()
    passaggi["risultati"][0]["testo"] += " Sito web: www.promoturismo.fvg.it"
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "museo"}),
        _testo("Il museo [F1]. Sito: www.promoturismo.fvg.it, oppure il sito di Wikivoyage."),
    ])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [passaggi]}))
    assert len(modello.chiamate_ricevute) == 2

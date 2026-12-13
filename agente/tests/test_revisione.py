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


def _richiesta(messaggio="Cosa vedere a Cividale?"):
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
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [err, err]}))  # la prima risposta va alla verifica del codice (bozza senza strumenti, 2026-12-12)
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


# Giri 5 e 6 della batteria mirata (t02).
# A: la nota «la guida non descrive Cormons» resta non riferita anche dopo la riscrittura (la riscrittura era servita a ripetere
# la ricerca): la aggiunge il codice, in testa, senza un'altra chiamata al modello.
NOTA_IN_TESTA = "Cormons è un comune del Friuli Venezia Giulia che la guida non descrive: questi passaggi lo nominano soltanto."


async def test_nota_ancora_non_riferita_dopo_la_riscrittura_la_aggiunge_il_codice():
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "cosa vedere a Cormons"}),
        _testo("A Cormons c'è il Collio [F1]."),
        _testo("A Cormons non esiste una sezione dedicata, ma c'è il Collio [F1]."),
    ])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi(NOTA_CORMONS)]}))
    assert len(modello.chiamate_ricevute) == 3  # una sola riscrittura, poi il codice
    assert r.risposta.startswith(NOTA_IN_TESTA + "\n\nA Cormons non esiste una sezione dedicata")
    assert len(r.fonti) == 1


async def test_nota_non_riferita_senza_revisione_la_aggiunge_il_codice():
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "cosa vedere a Cormons"}),
                            _testo("A Cormons c'è il Collio [F1].")])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi(NOTA_CORMONS)]}), revisione=False)
    assert r.risposta == NOTA_IN_TESTA + "\n\nA Cormons c'è il Collio [1]."


async def test_nota_riferita_il_codice_non_aggiunge_nulla():
    risposta = "La guida non descrive Cormons, ma lo nomina per il Collio [F1]."
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "cosa vedere a Cormons"}), _testo(risposta)])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi(NOTA_CORMONS)]}))
    assert r.risposta == "La guida non descrive Cormons, ma lo nomina per il Collio [1]."


# B: il rifiuto «fuori regione» detto con altre parole, senza chiamare `cerca_luoghi` (giro 5).
@pytest.mark.parametrize("rifiuto", [
    "Mi dispiace, ma non posso fornire informazioni su Ronchi in Piemonte, che si trova nel Piemonte (regione italiana diversa "
    "dal Friuli Venezia Giulia). Il mio database è limitato al territorio del Friuli Venezia Giulia.",
    "Il mio database è limitato al Friuli Venezia Giulia.",
    "Bibione è fuori dal Friuli Venezia Giulia.",
    "Bibione si trova al di fuori del Friuli Venezia Giulia.",
    "Non posso fornire informazioni su Ronchi.",
    "Si trova in una regione diversa.",
])
async def test_rifiuto_fuori_regione_senza_cerca_luoghi_chiede_di_chiamarlo(rifiuto):
    modello = ModelloFinto([_testo(rifiuto), _testo("Ronchi in Piemonte non è coperta dalla guida.")])
    await _turno(modello, StrumentiFinti({}))
    assert "`cerca_luoghi`" in _richiesta_di_revisione(modello, 1)


@pytest.mark.parametrize("testo", [
    "Non posso fornire informazioni sul meteo di dopodomani.",
    "Mi occupo solo di turismo in Friuli Venezia Giulia.",
    "Ciao! Posso aiutarti con luoghi, eventi, meteo e distanze in Friuli Venezia Giulia.",
])
async def test_frasi_senza_localita_rifiutata_nessuna_revisione(testo):
    modello = ModelloFinto([_testo(testo)])
    await _turno(modello, StrumentiFinti({}))
    assert len(modello.chiamate_ricevute) == 1


# ---------------------------------------------------------------- seguito senza la località (2026-12-11, c03)
# Ripetizione 1 del 2026-12-11 e giro 6: dopo «e a Venzone?», «c'è qualche festa in autunno?» → `cerca_luoghi` senza
# `localita`; i passaggi arrivano da più località (Venzone e Spilimbergo) e la risposta le mescola.
CRONOLOGIA_VENZONE = [{"ruolo": "utente", "testo": "e a Venzone?"},
                      {"ruolo": "assistente", "testo": "A Venzone puoi visitare il Duomo [1]."}]


def _seguito(messaggio, cronologia=CRONOLOGIA_VENZONE):
    return RichiestaChat(id_conversazione="c1", messaggio=messaggio, cronologia=cronologia)


def _passaggi_di(*localita):
    return {"risultati": [{"id": f"{l}#Eventi_e_feste#{i}", "testo": f"Festa a {l}.", "localita": l, "sezione": "Eventi e feste",
                           "url": f"https://it.wikivoyage.org/wiki/{l}", "punteggio": 0.6} for i, l in enumerate(localita, 1)]}


async def _turno_seguito(modello, strumenti, messaggio="c'è qualche festa in autunno?", cronologia=CRONOLOGIA_VENZONE):
    return await esegui_turno(_seguito(messaggio, cronologia), modello, strumenti, 6, OGGI, None, revisione_bozza=True)


# 2026-12-13: la località del discorso la cerca prima il codice (`ricerche.py`); la revisione resta per quando non la riconosce.
NON_RICONOSCIUTA = [{"errore": "nessun_risultato", "messaggio": "Nessun passaggio pertinente."}] * 2


async def test_seguito_senza_localita_con_passaggi_di_piu_localita_chiede_la_localita():
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "feste in autunno", "sezione": "Eventi"}),
        _testo("A Venzone c'è la Festa della Zucca [F1], a Spilimbergo un mercato [F2]."),
        _chiamata("b", "cerca_luoghi", {"query": "feste in autunno", "sezione": "Eventi", "localita": "Venzone"}),
        _testo("A Venzone c'è la Festa della Zucca [F3]."),
    ])
    strumenti = StrumentiFinti({"cerca_luoghi": [_passaggi_di("Venzone", "Spilimbergo"), *NON_RICONOSCIUTA, _passaggi_di("Venzone")]})
    r = await _turno_seguito(modello, strumenti)
    richiesta = _richiesta_di_revisione(modello, 2)
    assert "`localita`" in richiesta and "conversazione" in richiesta
    assert strumenti.chiamate[-1][1]["localita"] == "Venzone"
    assert r.risposta.startswith("A Venzone c'è la Festa della Zucca")


@pytest.mark.parametrize("caso", [
    "senza cronologia", "localita passata", "vicino_a passato", "una sola localita", "tutta la regione", "nessun passaggio",
])
async def test_seguito_nessuna_revisione(caso):
    argomenti = {"query": "feste in autunno", "sezione": "Eventi"}
    risultati = _passaggi_di("Venzone", "Spilimbergo")
    messaggio, cronologia = "c'è qualche festa in autunno?", CRONOLOGIA_VENZONE
    if caso == "senza cronologia":
        cronologia = []
    elif caso == "localita passata":
        argomenti["localita"] = "Venzone"
    elif caso == "vicino_a passato":
        argomenti["vicino_a"] = "Venzone"
    elif caso == "una sola localita":
        risultati = _passaggi_di("Venzone", "Venzone")
    elif caso == "tutta la regione":
        messaggio = "e in tutta la regione ci sono feste in autunno?"
    elif caso == "nessun passaggio":
        risultati = {"errore": "nessun_risultato", "messaggio": "Nessun passaggio."}
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", argomenti), _testo("Feste [F1] [F2].")])
    await _turno_seguito(modello, StrumentiFinti({"cerca_luoghi": [risultati]}), messaggio, cronologia)
    assert len(modello.chiamate_ricevute) == 2  # nessuna riscrittura


@pytest.mark.parametrize("parola", ["in tutta la regione", "in Friuli", "FVG", "ovunque", "altrove", "in altre località"])
async def test_seguito_che_allarga_la_ricerca_nessuna_revisione(parola):
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "feste"}), _testo("Feste [F1] [F2].")])
    strumenti = StrumentiFinti({"cerca_luoghi": [_passaggi_di("Venzone", "Spilimbergo")]})
    await _turno_seguito(modello, strumenti, f"ci sono feste in autunno {parola}?")
    assert len(modello.chiamate_ricevute) == 2


# ---------------------------------------------------------------- revisione indipendente del 2026-12-11
from agente_fvg.ciclo import _con_le_note  # noqa: E402

NOTA_ISONZO = ("'San Pier d'Isonzo' è un comune del Friuli Venezia Giulia che la guida non descrive: "
               "questi passaggi lo nominano soltanto.")
NOTA_COMPOSTA = "Nessun passaggio nella sezione «Eventi»: ho cercato in tutte le sezioni. " + NOTA_CORMONS


def test_nota_con_apostrofo_nel_nome():
    assert _con_le_note("Testo.", [NOTA_ISONZO]).startswith("San Pier d'Isonzo è un comune del Friuli Venezia Giulia")


def test_nota_composta_solo_la_frase_per_l_utente():
    testo = _con_le_note("Testo.", [NOTA_COMPOSTA])
    assert testo.startswith("Cormons è un comune del Friuli Venezia Giulia che la guida non descrive")
    assert "ho cercato in tutte le sezioni" not in testo


def test_due_note_una_riferita_l_altra_aggiunta():
    testo = _con_le_note("La guida non descrive Cormons.", [NOTA_CORMONS, NOTA_ISONZO])
    assert testo.startswith("San Pier d'Isonzo è un comune") and "Cormons è un comune" not in testo


@pytest.mark.parametrize("strumento,risultato,testo", [
    ("meteo", {"localita": "Udine", "data": "2026-12-10", "temperatura": 5}, "Ieri il tempo è stato diverso: oggi a Udine 5 gradi."),
    ("distanza", {"km": 90}, "Lubiana è fuori dal Friuli Venezia Giulia, dista 90 km in linea d'aria."),
])
async def test_fuori_regione_dopo_altri_strumenti_nessuna_revisione(strumento, risultato, testo):
    modello = ModelloFinto([_chiamata("a", strumento, {"da": "Udine", "a": "Lubiana"} if strumento == "distanza" else {"localita": "Udine"}),
                            _testo(testo)])
    await _turno(modello, StrumentiFinti({strumento: [risultato]}))
    assert len(modello.chiamate_ricevute) == 2


@pytest.mark.parametrize("testo", ["Ieri il tempo è stato diverso.", "Le mie informazioni sono limitate al Friuli Venezia Giulia."])
async def test_frasi_che_non_sono_un_rifiuto_di_localita(testo):
    modello = ModelloFinto([_testo(testo)])
    await _turno(modello, StrumentiFinti({}))
    assert len(modello.chiamate_ricevute) == 1


async def test_seguito_con_fonti_citate_di_una_sola_localita_nessuna_revisione():
    # giro 6: i passaggi venivano da Venzone e Spilimbergo, ma la risposta citava solo Venzone ed era giusta
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "feste in autunno"}), _testo("A Venzone la Festa della Zucca [F1].")])
    await _turno_seguito(modello, StrumentiFinti({"cerca_luoghi": [_passaggi_di("Venzone", "Spilimbergo")]}))
    assert len(modello.chiamate_ricevute) == 2


@pytest.mark.parametrize("messaggio", ["ci sono altre cose da vedere in zona?", "e nei dintorni?", "cosa c'è vicino?",
                                       "e qui intorno?"])
async def test_seguito_sui_dintorni_nessuna_revisione(messaggio):
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "cosa vedere"}), _testo("Feste [F1] [F2].")])
    await _turno_seguito(modello, StrumentiFinti({"cerca_luoghi": [_passaggi_di("Venzone", "Spilimbergo")]}), messaggio)
    assert len(modello.chiamate_ricevute) == 2


@pytest.mark.parametrize("messaggio", ["qual è il piatto tipico del Friuli che fanno lì?", "cosa si fa nella regione di Venzone?"])
async def test_seguito_con_friuli_o_regione_di_scatta(messaggio):
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "piatto tipico"}), _testo("Frico [F1] e gubana [F2]."),
                            _testo("Frico [F1].")])
    await _turno_seguito(modello, StrumentiFinti({"cerca_luoghi": [_passaggi_di("Venzone", "Spilimbergo")]}), messaggio)
    assert "`localita`" in _richiesta_di_revisione(modello, 2)


async def test_seguito_messaggio_nomina_vicino_a():
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "feste"}), _testo("Feste [F1] [F2]."), _testo("Festa [F1].")])
    await _turno_seguito(modello, StrumentiFinti({"cerca_luoghi": [_passaggi_di("Venzone", "Spilimbergo")]}))
    assert "`vicino_a`" in _richiesta_di_revisione(modello, 2)


def test_nota_riferita_con_apostrofo_tipografico():
    assert _con_le_note("La guida non descrive San Pier d’Isonzo.", [NOTA_ISONZO]) == "La guida non descrive San Pier d’Isonzo."


def test_nota_composta_con_apostrofo_nella_sezione():
    nota = "La sezione «Cos'è» non esiste: ho cercato in tutte le sezioni. " + NOTA_CORMONS
    assert _con_le_note("Testo.", [nota]).startswith("Cormons è un comune del Friuli Venezia Giulia")


async def test_seguito_regione_del_friuli_allarga():
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "feste"}), _testo("Feste [F1] [F2].")])
    await _turno_seguito(modello, StrumentiFinti({"cerca_luoghi": [_passaggi_di("Venzone", "Spilimbergo")]}),
                         "ci sono feste nella regione del Friuli?")
    assert len(modello.chiamate_ricevute) == 2


# ---------------------------------------------------------------- giro 7 del 2026-12-11 (n02, o05)
async def test_non_e_un_comune_del_friuli_senza_cerca_luoghi_chiede_di_chiamarlo():
    modello = ModelloFinto([_testo("Klagenfurt non è un comune del Friuli Venezia Giulia, ma una città austriaca."),
                            _testo("Klagenfurt non è coperta dalla guida.")])
    await _turno(modello, StrumentiFinti({}))
    assert "`cerca_luoghi`" in _richiesta_di_revisione(modello, 1)


async def test_riscrittura_che_perde_le_citazioni_vale_la_bozza():
    # o05: la bozza citava i passaggi e aveva solo una distanza inventata (che la verifica toglie); la riscrittura ha tolto la
    # distanza ma anche ogni citazione. Vale la bozza, con la distanza tolta dalla verifica.
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "come arrivare", "localita": "Moggio"}),
        _testo("Il Tempietto longobardo [F1] è a circa 50 km da Trieste."),
        _testo("Moggio Udinese si raggiunge con la SS 484."),
    ])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi()]}))
    assert len(modello.chiamate_ricevute) == 3
    assert r.fonti and "SS 484" not in r.risposta
    assert MARCATORE_DISTANZA in r.risposta


async def test_riscrittura_non_peggiore_vale_la_riscrittura():
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "musei"}),
        _testo("Il Tempietto longobardo [F1] è a circa 50 km da Trieste."),
        _testo("Il Tempietto longobardo [F1] sorge sul Natisone."),
    ])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi()]}))
    assert r.risposta.startswith("Il Tempietto longobardo [1] sorge sul Natisone")


# ---------------------------------------------------------------- giro 7 (t02): luogo proposto dopo «non coperta»
NON_COPERTA_PIEMONTE = {"errore": "localita_non_coperta", "messaggio": "'Ronchi in Piemonte' è fuori dal Friuli Venezia Giulia.",
                        "suggerimenti": []}


async def test_luogo_inventato_proposto_dopo_non_coperta_chiede_di_toglierlo():
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "cosa vedere", "localita": "Ronchi in Piemonte"}),
        _testo("Ronchi in Piemonte non figura nella guida. Forse intendevi **Ronchi di San Vito**?"),
        _testo("Ronchi in Piemonte non figura nella guida, che copre solo il Friuli Venezia Giulia."),
    ])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [NON_COPERTA_PIEMONTE]}))
    assert "Ronchi di San Vito" in _richiesta_di_revisione(modello, 2)
    assert "San Vito" not in r.risposta


async def test_luogo_dei_suggerimenti_dopo_non_coperta_nessuna_revisione():
    errore = {"errore": "localita_non_coperta", "messaggio": "La località 'Cividal' non è nel corpus. Forse: Cividale del Friuli.",
              "suggerimenti": ["Cividale del Friuli"]}
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "cosa vedere", "localita": "Cividal"}),
                            _testo("Non trovo Cividal: forse intendevi **Cividale del Friuli**?")])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [errore]}))
    assert len(modello.chiamate_ricevute) == 2


async def test_grassetto_senza_errore_non_coperta_nessuna_revisione():
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "musei"}),
                            _testo("Il **Tempietto longobardo** [F1] e il **Museo dei Fantasmi** [F2].")])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi()]}))
    assert len(modello.chiamate_ricevute) == 2


# ---------------------------------------------------------------- terza verifica del revisore (F ed E)
NON_COPERTA_CORMONS = {"errore": "localita_non_coperta", "suggerimenti": [],
                       "messaggio": "'Cormons' è un comune del Friuli Venezia Giulia che la guida non descrive. Altre pagine possono "
                                    "nominarlo: ripeti la ricerca senza «localita» con il nome nella «query»."}
NON_COPERTA_REFUSO = {"errore": "localita_non_coperta", "suggerimenti": ["Tarcento"],
                      "messaggio": "La località 'Tarcneto' non è nel corpus. Forse: Tarcento."}


@pytest.mark.parametrize("errore", [NON_COPERTA_CORMONS, NON_COPERTA_REFUSO])
async def test_f_non_scatta_dopo_un_errore_che_invita_a_riprovare(errore):
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "cosa vedere", "localita": "Cormons"}),
        _chiamata("b", "cerca_luoghi", {"query": "Cormons cosa vedere"}),
        _testo("**Collio Goriziano**: il Tempietto longobardo [F1]."),
    ])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [errore, _passaggi()]}))
    assert len(modello.chiamate_ricevute) == 3


@pytest.mark.parametrize("risposta", ["Non è coperta. **Sant’Andrea** non c'entra.", "**Attenzione:** la località non è coperta."])
async def test_f_apostrofo_tipografico_e_punteggiatura(risposta):
    errore = dict(NON_COPERTA_PIEMONTE, messaggio=NON_COPERTA_PIEMONTE["messaggio"] + " Sant'Andrea.")
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "x", "localita": "Ronchi in Piemonte"}), _testo(risposta)])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [errore]}))
    assert len(modello.chiamate_ricevute) == 2


async def test_f_grassetto_gia_nel_messaggio_dell_utente():
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "x", "localita": "Ronchi in Piemonte"}),
                            _testo("**Ronchi in Piemonte** non è coperta dalla guida.")])
    r = await esegui_turno(_richiesta("a Ronchi in Piemonte cosa vedere"), modello,
                           StrumentiFinti({"cerca_luoghi": [dict(NON_COPERTA_PIEMONTE, messaggio="Fuori dal FVG.")]}), 6, OGGI,
                           None, revisione_bozza=True)
    assert len(modello.chiamate_ricevute) == 2 and r.risposta.startswith("**Ronchi")


async def test_e_non_preferisce_la_bozza_che_rifiuta_senza_cercare():
    # t02: bozza «fuori regione» senza `cerca_luoghi` (B); la riscrittura cerca e propone un grassetto inventato (F).
    # F (e il seguito) non contano nel confronto di E, perché la bozza senza ricerca non poteva averli: vale la riscrittura.
    modello = ModelloFinto([
        _testo("Ronchi in Piemonte è fuori dal Friuli Venezia Giulia."),
        _chiamata("a", "cerca_luoghi", {"query": "x", "localita": "Ronchi in Piemonte"}),
        _testo("Ronchi in Piemonte non è coperta. Forse **Ronchi di San Vito**?"),
    ])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [NON_COPERTA_PIEMONTE] * 2}))  # la prima risposta va alla verifica del codice (bozza senza strumenti, 2026-12-12)
    assert r.risposta == "Ronchi in Piemonte non è coperta."  # senza il posto inventato (2026-12-12)


# ---------------------------------------------------------------- quarta verifica del revisore: F solo sui nomi di luogo
NON_COPERTA_VERA = {"errore": "localita_non_coperta", "suggerimenti": [],
                    "messaggio": "'Ronchi in Piemonte' è fuori dal Friuli Venezia Giulia, la guida copre solo il FVG. Non proporre "
                                 "località del Friuli Venezia Giulia con un nome simile: l'utente ne ha indicata una di un'altra "
                                 "regione o di un altro Stato."}


@pytest.mark.parametrize("risposta", [
    "**Attenzione:** Ronchi in Piemonte non è coperta.",
    "**Nota**: Ronchi in Piemonte non è coperta.",
    "Ronchi in Piemonte **non è coperta** dalla guida.",
    "La guida copre **solo il Friuli Venezia Giulia**.",
    "Prova con **«Ronchi»** o **\"Ronchi\"**.",
    "**Cosa vedere a Udine**\nIl Tempietto longobardo.",
])
async def test_f_ignora_i_grassetti_che_non_sono_nomi_di_luogo(risposta):
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "x", "localita": "Ronchi in Piemonte"}), _testo(risposta)])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [NON_COPERTA_VERA]}))
    assert len(modello.chiamate_ricevute) == 2


async def test_f_toglie_le_etichette_prima_del_confronto():
    # Turno misto: Cividale trovata (etichetta [F1] nel testo), Ronchi in Piemonte non coperta. «**Cividale del Friuli [F1]**» non è inventato.
    modello = ModelloFinto([
        _chiamata("a", "cerca_luoghi", {"query": "musei", "localita": "Cividale del Friuli"}),
        _chiamata("b", "cerca_luoghi", {"query": "x", "localita": "Ronchi in Piemonte"}),
        _testo("**Cividale del Friuli [F1]**: il Tempietto longobardo. Ronchi in Piemonte non è coperta."),
    ])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi(), NON_COPERTA_VERA]}))
    assert len(modello.chiamate_ricevute) == 3


@pytest.mark.parametrize("nome", ["San Vito di Cadore", "Ronchi di San Vito", "Castello di San Vito", "Caluso"])
async def test_f_scatta_ancora_sui_nomi_di_luogo_inventati(nome):
    # Turno misto: se tutto il turno è fuori guida risponde il codice (2026-12-12, test_fuori_guida.py).
    modello = ModelloFinto([
        _chiamata("z", "cerca_luoghi", {"query": "musei", "localita": "Cividale del Friuli"}),
        _chiamata("a", "cerca_luoghi", {"query": "x", "localita": "Ronchi in Piemonte"}),
        _testo(f"Ronchi in Piemonte non è coperta. Prova **{nome}**."),
        _testo("Ronchi in Piemonte non è coperta dalla guida."),
    ])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi(), NON_COPERTA_VERA]}))
    assert len(modello.chiamate_ricevute) == 4
    assert nome in _richiesta_di_revisione(modello, 3)


async def test_e_vale_la_riscrittura_che_cerca_se_la_bozza_non_aveva_cercato():
    # Revisore (punto 3): bozza che rifiuta senza cercare (1 residuo); la riscrittura cerca ma non cita e consiglia un sito non
    # presente nei risultati (2 residui). La bozza senza ricerca non poteva avere quei problemi: vale la riscrittura.
    modello = ModelloFinto([
        _testo("Cividale è fuori dal Friuli Venezia Giulia."),
        _chiamata("a", "cerca_luoghi", {"query": "musei", "localita": "Cividale del Friuli"}),
        _testo("A Cividale c'è il Tempietto longobardo: vedi www.sito-inventato-xyz.it."),
    ])
    r = await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi(), _passaggi()]}))  # la prima risposta va alla verifica del codice (bozza senza strumenti, 2026-12-12)
    assert "Tempietto" in r.risposta


# ---------------------------------------------------------------- quinta verifica: liste di alternative e titoletti di una parola
@pytest.mark.parametrize("risposta,nome", [
    ("Ronchi in Piemonte non è coperta. Alternative:\n- **Palmanova**: città stellata\n- **Gorizia**: castello", "Palmanova"),
    ("Ronchi in Piemonte non è coperta.\n1. **Ronchi di San Vito**: borgo", "Ronchi di San Vito"),
    ("Ronchi in Piemonte non è coperta. Prova **Piancavallo (Aviano)**.", "Piancavallo"),
])
async def test_f_scatta_sulle_liste_di_alternative(risposta, nome):
    # Turno misto: se tutto il turno è fuori guida risponde il codice (2026-12-12, test_fuori_guida.py).
    modello = ModelloFinto([
        _chiamata("z", "cerca_luoghi", {"query": "musei", "localita": "Cividale del Friuli"}),
        _chiamata("a", "cerca_luoghi", {"query": "x", "localita": "Ronchi in Piemonte"}),
        _testo(risposta),
        _testo("Ronchi in Piemonte non è coperta dalla guida."),
    ])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [_passaggi(), NON_COPERTA_VERA]}))
    assert len(modello.chiamate_ricevute) == 4
    assert nome in _richiesta_di_revisione(modello, 3)


@pytest.mark.parametrize("risposta", [
    "**Attenzione**, Ronchi in Piemonte non è coperta.",
    "**Purtroppo** Ronchi in Piemonte non è coperta.",
    "**Importante:** Ronchi in Piemonte non è coperta.",
    "**Nota bene**: Ronchi in Piemonte non è coperta.",
])
async def test_f_ignora_i_titoletti_di_una_parola(risposta):
    modello = ModelloFinto([_chiamata("a", "cerca_luoghi", {"query": "x", "localita": "Ronchi in Piemonte"}), _testo(risposta)])
    await _turno(modello, StrumentiFinti({"cerca_luoghi": [NON_COPERTA_VERA]}))
    assert len(modello.chiamate_ricevute) == 2

"""Errori del giro di test manuali del 2026-12-14: A7 (posti inventati a Grado) e S6 (spiegazioni inventate dei piatti)."""
import json
from datetime import date

import pytest
from contratti_fvg.modelli import MessaggioCronologia, RichiestaChat

from agente_fvg.ciclo import esegui_turno
from agente_fvg.frasi import togli_spiegazioni_inventate
from agente_fvg.modello import ChiamataRichiesta, RispostaModello
from tests.finti import ModelloFinto
from tests.test_ricerche import Guida

METEO = RispostaModello(None, [ChiamataRichiesta("a", "meteo", json.dumps({"localita": "Grado", "data": "domani"}))])
GRADO = {("cosa vedere", "Grado"): [("Grado", "Basilica di Santa Maria delle Grazie", 0.6)]}


async def _turno(messaggio, copione, guida):
    modello = ModelloFinto(copione)
    richiesta = RichiestaChat(id_conversazione="c", messaggio=messaggio, cronologia=[
        MessaggioCronologia(ruolo="utente", testo="domani che tempo fa a Gorizia?"), MessaggioCronologia(ruolo="assistente", testo="Coperto.")])
    return await esegui_turno(richiesta, modello, guida, 6, date(2026, 12, 14)), modello


@pytest.mark.anyio
async def test_posti_proposti_senza_cercare_nella_guida():
    """A7: solo `meteo`, poi «Museo Civico di Grado» e «battello sul Natisone», che nella guida non ci sono."""
    r, modello = await _turno("ok andiamo a Grado: cosa vedo se piove?",
                              [METEO, RispostaModello("**Museo Civico di Grado** [F1]", []), RispostaModello("La Basilica [F1].", [])], Guida(GRADO))
    assert [s.nome for s in r.strumenti] == ["meteo", "cerca_luoghi"]
    assert r.strumenti[1].argomenti["localita"] == "Grado"
    assert r.risposta == "La Basilica [1]." and r.fonti[0].documento == "Grado"
    assert "Museo Civico" not in json.dumps(modello.chiamate_ricevute[-1])  # la bozza inventata non torna al modello


@pytest.mark.anyio
async def test_citazioni_senza_ricerca_bastano_a_far_cercare():
    r, _ = await _turno("ok andiamo a Grado domani", [METEO, RispostaModello("Il Museo Civico [F1].", []), RispostaModello("La Basilica [F1].", [])],
                        Guida(GRADO))
    assert [s.nome for s in r.strumenti] == ["meteo", "cerca_luoghi"]


@pytest.mark.anyio
@pytest.mark.parametrize("messaggio", ["domani che tempo fa a Grado?", "e a Grado piove?", "cosa dice il meteo a Grado?"])
async def test_il_solo_meteo_resta_com_e(messaggio):
    r, _ = await _turno(messaggio, [METEO, RispostaModello("Domani a Grado coperto.", [])], Guida(GRADO))
    assert [s.nome for s in r.strumenti] == ["meteo"]


@pytest.mark.anyio
async def test_si_cerca_una_volta_sola():
    r, _ = await _turno("cosa vedo a Grado se piove?", [METEO, RispostaModello("Museo [F1]", []), RispostaModello("Niente nella guida.", [])], Guida({}))
    assert [s.nome for s in r.strumenti] == ["meteo", "cerca_luoghi"]


GUIDA_CARSO = ("jota (minestra di crauti e fagioli) luganighe (salsicce) e crauti sardoni in savor goulasch (spezzatino) di manzo patate in tecia "
               "(tegame) prosciutto cotto pinza (focaccia pasquale) putizza presnitz strucolo in straza (lessato) strucolo de pomi (mele)")


@pytest.mark.parametrize("detto", ["Jota (minestra di crauti e fagioli)", "Luganighe (salsicce)", "Goulasch (spezzatino di manzo)", "Pinza (focaccia pasquale) [F1]",
                                   "Il Castello (Borgo Castello, 36)", "Biglietto (valido dai 6 ai 18 anni)", "Trieste (Friuli Venezia Giulia)",
                                   "Orari (possono non essere aggiornati)", "a 5,1 km (in linea d'aria)", "[sito](http://esempio)"])
def test_le_parentesi_della_guida_restano(detto):
    assert togli_spiegazioni_inventate(detto, GUIDA_CARSO) == detto


@pytest.mark.parametrize("detto, atteso", [("Sardoni in savor (carni arrostite con patate) [F1]", "Sardoni in savor [F1]"),
                                           ("* Putizza (tipo di polenta)", "* Putizza"), ("Presnitz (biscotti salati) [F1]", "Presnitz [F1]"),
                                           ("Strucolo in straza (verdure lessate)", "Strucolo in straza")])
def test_via_le_spiegazioni_inventate(detto, atteso):
    """S6: la guida nomina i piatti senza spiegarli; i sardoni sono pesci e il presnitz è un dolce."""
    assert togli_spiegazioni_inventate(detto, GUIDA_CARSO) == atteso


def test_via_anche_tipo_di_con_parole_prese_da_un_altro_piatto():
    """Seconda prova vera: «putizza (tipo di focaccia)», con «focaccia» detta dalla guida per la pinza."""
    assert togli_spiegazioni_inventate("Putizza (tipo di focaccia)", GUIDA_CARSO + ' "tipo": "testo"') == "Putizza"


class GuidaGrado(Guida):
    """`al_coperto` e sezione come nella guida vera: «Cosa fare» ha solo spiagge e barche, che non sono né «sì» né «no»."""

    async def chiama(self, nome, argomenti):
        r = await super().chiama(nome, argomenti)
        for p in r.get("risultati", []):
            p["al_coperto"] = "sì" if "Basilica" in p["nome"] else None
        return r


SPIAGGE = {("cosa vedere a Grado se piove", "Grado"): [("Grado", "Stabilimenti balneari", 0.6)],
           ("dove mangiare se piove", "Grado"): [("Grado", "Trattoria", 0.6)]}


def _cerca(query):
    return RispostaModello(None, [ChiamataRichiesta("a", "cerca_luoghi", json.dumps({"query": query, "localita": "Grado", "sezione": "Cosa fare"}))])


@pytest.mark.anyio
async def test_con_la_pioggia_si_preferiscono_i_posti_al_chiuso():
    """A7, seconda prova vera: spiagge e ciclovia con la pioggia, dalla sezione «Cosa fare»."""
    r, _ = await _turno("ok andiamo a Grado: cosa vedo se piove?", [_cerca("cosa vedere a Grado se piove"), RispostaModello("Ecco [F1].", [])],
                        GuidaGrado(SPIAGGE | GRADO))
    assert "Basilica" in r.fonti[0].id and r.strumenti[0].argomenti == {"query": "cosa vedere", "localita": "Grado", "al_coperto": True}


@pytest.mark.anyio
async def test_con_due_posti_al_chiuso_via_gli_incerti():
    pagine = SPIAGGE | {("cosa vedere", "Grado"): [("Grado", "Laguna", 0.7), ("Grado", "Basilica A", 0.6), ("Grado", "Basilica B", 0.5)]}
    _, modello = await _turno("cosa vedo a Grado se piove?", [_cerca("cosa vedere a Grado se piove"), RispostaModello("Ecco [F1].", [])], GuidaGrado(pagine))
    visti = modello.chiamate_ricevute[-1][-1]["content"]
    assert "Basilica A" in visti and "Basilica B" in visti and "Laguna" not in visti


@pytest.mark.anyio
@pytest.mark.parametrize("messaggio, query, pagine", [("dove mangio a Grado se piove?", "dove mangiare se piove", SPIAGGE | GRADO),
                                                      ("cosa vedo a Grado se non piove?", "cosa vedere a Grado se piove", SPIAGGE | GRADO),
                                                      ("cosa vedo a Grado se piove?", "cosa vedere a Grado se piove", SPIAGGE)])
async def test_altrimenti_resta_la_ricerca_del_modello(messaggio, query, pagine):
    r, _ = await _turno(messaggio, [_cerca(query), RispostaModello("Ecco [F1].", [])], GuidaGrado(pagine))
    assert r.strumenti[0].argomenti["query"] == query


AQUILEIA = [("utente", "dove vedo dei mosaici ad Aquileia?"), ("assistente", "La Basilica [1]."), ("utente", "c'è anche un cimitero romano?"),
            ("assistente", "Il Sepolcreto [1].")]


async def _seguito(messaggio, testo, pagine):
    modello = ModelloFinto([RispostaModello(testo, []), RispostaModello("Al Corallo [F1].", [])])
    richiesta = RichiestaChat(id_conversazione="c", messaggio=messaggio, cronologia=[MessaggioCronologia(ruolo=a, testo=b) for a, b in AQUILEIA])
    guida = Guida(pagine)
    return await esegui_turno(richiesta, modello, guida, 6, date(2026, 12, 15)), guida


@pytest.mark.anyio
@pytest.mark.parametrize("testo", ["1. **Ristorante Da Enzo** ([F])", "Ci sono molte trattorie di pesce in zona."])
async def test_nel_seguito_si_cerca_dove_si_parlava(testo):
    """c02, batteria del 2026-12-15: «e per mangiare pesce?» senza ricerca, con tre ristoranti inventati e citazioni «([F])»."""
    r, guida = await _seguito("e per mangiare pesce?", testo, {("e per mangiare pesce?", "Aquileia"): [("Aquileia", "Al Corallo", 0.7)],
                                                                   ("dove vedo dei mosaici ad Aquileia?", None): [("Aquileia", "Basilica", 0.7)]})
    assert [c[0] for c in guida.chiamate] and all(c[0] == "cerca_luoghi" for c in guida.chiamate)
    assert guida.chiamate[-1][1].get("localita") == "Aquileia" and r.risposta == "Al Corallo [1]."


@pytest.mark.anyio
@pytest.mark.parametrize("messaggio", ["grazie mille!", "e domani piove?"])
async def test_nel_seguito_senza_luoghi_non_si_cerca(messaggio):
    r, guida = await _seguito(messaggio, "Prego!", {})
    assert not r.strumenti and r.risposta == "Prego!"


@pytest.mark.anyio
async def test_al_primo_messaggio_senza_luogo_si_chiede():
    """«cosa vedere?» da solo resta una richiesta di chiarimento: senza conversazione prima non si sa dove cercare."""
    modello = ModelloFinto([RispostaModello("Dove vorresti andare?", [])])
    guida = Guida({})
    r = await esegui_turno(RichiestaChat(id_conversazione="c", messaggio="cosa vedere?", cronologia=[]), modello, guida, 6, date(2026, 12, 15))
    assert r.risposta == "Dove vorresti andare?" and not r.strumenti

"""Ricerche rifatte dal codice: località del discorso (k01), aggettivo regionale (k03), pioggia e strumenti dimenticati (g01)."""
import json
from datetime import date

import pytest
from contratti_fvg.modelli import MessaggioCronologia, RichiestaChat
from contratti_fvg.strumenti import errore_strumento

from agente_fvg.ciclo import esegui_turno
from agente_fvg.modello import ChiamataRichiesta, RispostaModello
from agente_fvg.ricerche import domanda_di_prima, e_nominata, giorno_detto
from tests.finti import ModelloFinto, StrumentiFinti

pytestmark = pytest.mark.anyio


def niente(localita=None):
    return errore_strumento("nessun_risultato", f"Nessun passaggio pertinente{f' per {localita}' if localita else ''}: la guida non "
                            "contiene questa informazione.")


class Guida(StrumentiFinti):
    """`cerca_luoghi` risponde in base a (query, localita); `meteo` e `distanza` rispondono sempre."""

    def __init__(self, pagine):
        super().__init__({})
        self.pagine = pagine

    async def chiama(self, nome, argomenti):
        self.chiamate.append((nome, argomenti))
        if nome == "meteo":
            return {"localita": argomenti["localita"], "data": "2026-12-19", "previsione": "pioggia"}
        if nome == "distanza":
            return {"da": argomenti["da"], "a": argomenti["a"], "km": 15.3}
        trovati = self.pagine.get((argomenti["query"], argomenti.get("localita")))
        if not trovati:
            return niente(argomenti.get("localita"))
        return {"risultati": [{"id": f"{loc}#{n}", "nome": n, "localita": loc, "sezione": "Cosa vedere", "testo": n, "punteggio": v,
                               "url": "https://it.wikivoyage.org/wiki/X", "info": {}} for loc, n, v in trovati]}


async def _turno(messaggio, argomenti, guida, cronologia=(), testo="Ecco [F1]."):
    modello = ModelloFinto([RispostaModello(None, [ChiamataRichiesta("a", "cerca_luoghi", json.dumps(argomenti))]),
                            RispostaModello(testo, [])])
    richiesta = RichiestaChat(id_conversazione="c", messaggio=messaggio,
                              cronologia=[MessaggioCronologia(ruolo=a, testo=b) for a, b in cronologia])
    return await esegui_turno(richiesta, modello, guida, 6, date(2026, 12, 13)), modello


NAVI = "Il giorno dopo andiamo a Monfalcone, c'è un museo sulle navi?"
MONFALCONE = [("utente", "tempio del dio Mitra in una grotta"), ("assistente", "È a Duino."), ("utente", NAVI),
              ("assistente", "Il museo della Cantieristica.")]
FESTIVAL = {("festival a giugno", None): [("Trieste", "Triskell", 0.89), ("Udine", "Udine Jazz", 0.84)],
            ("qualche festival a giugno?", None): [("Trieste", "Triskell", 0.89)],
            (NAVI, None): [("Monfalcone", "Museo della Cantieristica", 0.8)],
            ("festival a giugno", "Monfalcone"): [("Monfalcone", "Absolute Poetry", 0.4)]}


@pytest.mark.parametrize("in_piu", [{}, {"localita": "Friuli Venezia Giulia"}, {"k": 20}])
async def test_il_seguito_si_cerca_nella_localita_del_discorso(in_piu):
    r, _ = await _turno("qualche festival a giugno?", {"query": "festival a giugno", **in_piu}, Guida(FESTIVAL), MONFALCONE)
    assert r.strumenti[0].argomenti == {"query": "festival a giugno", "localita": "Monfalcone"}
    assert [f.documento for f in r.fonti] == ["Monfalcone"]


async def test_il_seguito_che_allarga_resta_com_e():
    r, _ = await _turno("e festival a giugno in tutta la regione?", {"query": "festival a giugno"}, Guida(FESTIVAL), MONFALCONE)
    assert "localita" not in r.strumenti[0].argomenti


async def test_un_luogo_chiamato_per_nome_resta_com_e():
    guida = Guida(FESTIVAL | {("Grotta Gigante orari", None): [("Borgo Grotta Gigante", "Grotta Gigante", 0.89)],
                              ("Grotta Gigante orari", "Monfalcone"): [("Monfalcone", "Grotta Altra", 0.5)]})
    r, _ = await _turno("e la grotta gigante quando apre?", {"query": "Grotta Gigante orari"}, guida, MONFALCONE)
    assert [f.documento for f in r.fonti] == ["Borgo Grotta Gigante"]


async def test_se_l_utente_nomina_una_localita_resta_com_e():
    guida = Guida(FESTIVAL | {("festival a giugno a udine?", None): [("Udine", "Udine Jazz", 0.9)]})
    r, _ = await _turno("festival a giugno a udine?", {"query": "festival a giugno"}, guida, MONFALCONE)
    assert "localita" not in r.strumenti[0].argomenti


@pytest.mark.parametrize("messaggio", ["e un campeggio a Sistiana?", "campeggio @Sistiana"])
async def test_un_luogo_senza_pagina_non_riporta_alla_localita_di_prima(messaggio):
    r, _ = await _turno(messaggio, {"query": "festival a giugno"}, Guida(FESTIVAL), MONFALCONE)
    assert "localita" not in r.strumenti[0].argomenti


async def test_dopo_un_luogo_fuori_guida_non_si_torna_a_quello_prima():
    storia = [*MONFALCONE, ("utente", "e a Caorle?"), ("assistente", "Non è coperta.")]
    r, _ = await _turno("qualche festival a giugno?", {"query": "festival a giugno"}, Guida(FESTIVAL), storia)
    assert "localita" not in r.strumenti[0].argomenti


@pytest.mark.parametrize("localita, testo, si", [
    ("Gorizia", "trattoria a gorizzia", True), ("San Daniele del Friuli", "prosciutto a san daniele", True),
    ("Udine", "museo a udin", True), ("Parco naturale delle Prealpi Giulie", "mountain bike in un parco naturale", False),
    ("Villa Vicentina", "in quale villa friulana fu ospite Pasteur?", False), ("Lago di Cavazzo", "il secondo lago del Friuli", False)])
def test_una_localita_e_nominata(localita, testo, si):
    assert e_nominata(localita, testo) is si


async def test_se_nella_localita_non_c_e_niente_vale_la_ricerca_del_modello():
    guida = Guida({k: v for k, v in FESTIVAL.items() if k[1] is None})
    r, _ = await _turno("qualche festival a giugno?", {"query": "festival a giugno"}, guida, MONFALCONE)
    assert "localita" not in r.strumenti[0].argomenti and r.strumenti[0].esito == "ok"


async def test_senza_friulane_dentro_un_paese():
    q = "museo delle tradizioni friulane"
    guida = Guida({(q, "Tolmezzo"): [("Tolmezzo", "Palazzo Frisacco", 0.54)],
                   ("museo delle tradizioni", "Tolmezzo"): [("Tolmezzo", "Palazzo Campeis", 0.60)]})
    _, modello = await _turno("museo delle tradizioni friulane a Tolmezzo", {"query": q, "localita": "Tolmezzo"}, guida)
    visti = json.loads(modello.chiamate_ricevute[1][-1]["content"])["risultati"]
    assert [p["nome"] for p in visti] == ["Palazzo Campeis", "Palazzo Frisacco"]


async def test_senza_friulane_solo_se_e_migliore():
    q = "cucina friulana"
    guida = Guida({(q, "Udine"): [("Udine", "Osteria", 0.7)], ("cucina", "Udine"): [("Udine", "Altro", 0.6)]})
    _, modello = await _turno("cucina friulana a Udine", {"query": q, "localita": "Udine"}, guida)
    assert [p["nome"] for p in json.loads(modello.chiamate_ricevute[1][-1]["content"])["risultati"]] == ["Osteria"]


C = "Cividale del Friuli"
G01 = "Sabato prevedo di visitare Cividale del Friuli e una seconda località nelle vicinanze: quali soluzioni in caso di pioggia?"
PIOGGIA = {(f"cosa vedere a {C} se piove", C): [(C, "Tempietto longobardo", 0.44)],
           (f"musei vicino a {C}", None): [("Udine", "Civici musei", 0.64)]}


async def test_cividale_con_la_pioggia_ha_tutti_gli_strumenti():
    r, modello = await _turno(G01, {"query": "attività indoor", "localita": C, "sezione": "Cosa fare"}, Guida(PIOGGIA),
                              testo=f"A {C} il Tempietto [F1]; a Udine, a 15,3 km in linea d'aria, i musei [F2].")
    assert [x.nome for x in r.strumenti] == ["cerca_luoghi", "meteo", "cerca_luoghi", "distanza"]
    assert r.strumenti[1].argomenti == {"localita": C, "data": "sabato"}
    assert r.strumenti[3].argomenti == {"da": C, "a": "Udine"}
    assert [f.documento for f in r.fonti] == [C, "Udine"] and "15,3 km" in r.risposta
    messaggi = modello.chiamate_ricevute[1]  # ogni risposta di strumento segue la sua chiamata
    chiesti = [c["id"] for m in messaggi if m.get("tool_calls") for c in m["tool_calls"]]
    assert chiesti == [m["tool_call_id"] for m in messaggi if m["role"] == "tool"]


@pytest.mark.parametrize("messaggio", ["Cosa vedere a Cividale del Friuli?", "Sabato vado a Cividale del Friuli, cosa vedo?"])
async def test_senza_tempo_ne_vicinanze_niente_si_aggiunge(messaggio):
    r, _ = await _turno(messaggio, {"query": "cosa vedere", "localita": C}, Guida({("cosa vedere", C): [(C, "Duomo", 0.5)]}))
    assert [x.nome for x in r.strumenti] == ["cerca_luoghi"]


UDINE = [("utente", "c'è un museo egizio a Udine?"), ("assistente", "No."), ("utente", "allora uno sulle tradizioni friulane"),
         ("assistente", "Il Museo etnografico.")]


async def test_se_l_utente_corregge_il_luogo_vale_l_ultima_domanda():
    """k03, prova vera del 2026-12-13: il modello ha cercato «museo egizio» a Tolmezzo."""
    guida = Guida({("museo sulle tradizioni", "Tolmezzo"): [("Tolmezzo", "Palazzo Campeis", 0.58)]})
    r, _ = await _turno("no scusa, sono a Tolmezzo", {"query": "museo egizio", "localita": "Tolmezzo"}, guida, UDINE)
    assert r.strumenti[0].argomenti == {"query": "museo sulle tradizioni friulane", "localita": "Tolmezzo"}
    assert [f.documento for f in r.fonti] == ["Tolmezzo"]


@pytest.mark.parametrize("detti, atteso", [
    (["allora uno sulle tradizioni friulane", "c'è un museo egizio a Udine?"], "museo sulle tradizioni friulane"),
    (["cosa c'è da vedere a Caorle?"], "cosa c'è da vedere"),
    (["e dove si mangia?", "un castello a Udine"], "dove si mangia"),
])
def test_domanda_di_prima(detti, atteso):
    assert domanda_di_prima(detti) == atteso


DOMENICA = date(2026, 12, 13)


@pytest.mark.parametrize("messaggio, data, attesa", [
    ("Sabato visito Cividale, e se piove?", "domani", "sabato"),
    ("Sabato visito Cividale, e se piove?", "2026-12-14", "sabato"),
    ("Sabato visito Cividale, e se piove?", "2026-12-19", "2026-12-19"),
    ("Che tempo fa domani?", "lunedì", "lunedì"),
    ("Arrivo venerdì e riparto domenica, che tempo fa?", "sabato", "sabato"),
    ("Che tempo fa il 16 dicembre, mercoledì?", "domani", "domani"),
    ("Che tempo fa?", "oggi", "oggi"),
])
def test_il_giorno_del_meteo_e_quello_detto(messaggio, data, attesa):
    assert giorno_detto({"localita": "Udine", "data": data}, messaggio, DOMENICA)["data"] == attesa


@pytest.mark.parametrize("km, aggiunta", [(41.0, True), (12.0, False)])
async def test_una_seconda_localita_lontana_non_basta(km, aggiunta):
    class Lontana(Guida):
        async def chiama(self, nome, argomenti):
            r = await super().chiama(nome, argomenti)
            return {**r, "km": km if argomenti["a"] == "Spilimbergo" else 15.3} if nome == "distanza" else r

    modello = ModelloFinto([RispostaModello(None, [
        ChiamataRichiesta("a", "cerca_luoghi", json.dumps({"query": "pioggia", "localita": C})),
        ChiamataRichiesta("b", "distanza", json.dumps({"da": C, "a": "Spilimbergo"})),
        ChiamataRichiesta("c", "meteo", json.dumps({"localita": C, "data": "domani"}))]), RispostaModello("Ecco [F1].", [])])
    r = await esegui_turno(RichiestaChat(id_conversazione="c", messaggio=G01, cronologia=[]), modello, Lontana(PIOGGIA), 6, DOMENICA)
    assert r.strumenti[2].argomenti["data"] == "sabato"
    assert ("Udine" in [x.argomenti.get("a") for x in r.strumenti]) is aggiunta


# --- Revisione indipendente del 2026-12-13 ---
@pytest.mark.parametrize("messaggio, data", [
    ("che tempo fa a Udine domani e il giorno dopo?", "dopodomani"),
    ("Oggi sto pianificando la gita: che tempo farà nel fine settimana a Udine?", "sabato"),
    ("Arrivo venerdì sera, il giorno dopo che tempo fa a Udine?", "sabato"),
    ("Parto da domani per tre giorni a Grado, che tempo fa?", "2026-12-15"),
])
def test_piu_giorni_restano_quelli_del_modello(messaggio, data):
    assert giorno_detto({"localita": "Udine", "data": data}, messaggio, DOMENICA)["data"] == data


DOPO_UDINE = [("utente", "cosa vedere a Udine?"), ("assistente", "Il castello.")]
BASE_UDINE = {("cosa vedere a Udine?", None): [("Udine", "Castello", 0.7)]}


async def test_se_nella_localita_ci_sono_solo_i_dintorni_vale_la_ricerca_del_modello():
    class Dintorni(Guida):
        async def chiama(self, nome, argomenti):
            r = await super().chiama(nome, argomenti)
            if argomenti.get("localita") == "Udine":
                r["risultati"] = [p | {"sezione": "Nei dintorni"} for p in r["risultati"]]
            return r

    guida = Dintorni(BASE_UDINE | {("sciare", None): [("Paluzza", "Piste", 0.9)], ("sciare", "Udine"): [("Udine", "Dintorni", 0.57)]})
    r, _ = await _turno("dove posso sciare?", {"query": "sciare"}, guida, DOPO_UDINE)
    assert "localita" not in r.strumenti[0].argomenti


@pytest.mark.parametrize("messaggio, prima", [
    ("dove si trova villa Manin?", "cosa vedere a Udine?"),         # nome proprio: si parla di altro
    ("ci sono musei?", "quanto dista Udine da Gorizia?"),           # due località (la guida finta le conosce): quale?
    ("e il mare?", "non mi piace Udine"),
])
async def test_nel_dubbio_la_localita_non_si_impone(messaggio, prima):
    guida = Guida({(prima, None): [("Udine", "Castello", 0.7)], ("cosa vedere", "Gorizia"): [("Gorizia", "Castello", 0.7)], ("x", None): [("Pianura friulana", "Altro", 0.8)],
                   ("x", "Udine"): [("Udine", "Cappella Manin", 0.7)]})
    r, _ = await _turno(messaggio, {"query": "x"}, guida, [("utente", prima), ("assistente", "Ok.")])
    assert "localita" not in r.strumenti[0].argomenti


@pytest.mark.parametrize("messaggio", ["scusa, a Tolmezzo c'è un campeggio?", "sono a Tolmezzo, ci sono terme?", "scusa, campeggio a Tolmezzo"])
async def test_una_domanda_nuova_in_un_altro_luogo_non_diventa_quella_di_prima(messaggio):
    guida = Guida({("ristoranti", "Tolmezzo"): [("Tolmezzo", "Trattoria", 0.7)]})
    r, _ = await _turno(messaggio, {"query": "campeggio", "localita": "Tolmezzo"}, guida,
                        [("utente", "ristoranti a Udine"), ("assistente", "Ecco.")])
    assert r.strumenti[0].argomenti["query"] == "campeggio" and r.strumenti[0].esito == "errore"


async def test_un_refuso_dell_utente_non_toglie_la_localita():
    guida = Guida({("spiaggia", None): [("Monfalcone", "Marina Julia", 0.8)]})
    r, _ = await _turno("spiaggia a gorizzia", {"query": "spiaggia", "localita": "Gorizia"}, guida)
    assert r.strumenti[0].argomenti["localita"] == "Gorizia"


async def test_il_meteo_gia_chiamato_non_si_ripete():
    modello = ModelloFinto([
        RispostaModello(None, [ChiamataRichiesta("a", "meteo", json.dumps({"localita": C, "data": "sabato"}))]),
        RispostaModello(None, [ChiamataRichiesta("b", "cerca_luoghi", json.dumps({"query": "pioggia", "localita": C}))]),
        RispostaModello("Ecco [F1].", [])])
    r = await esegui_turno(RichiestaChat(id_conversazione="c", messaggio=G01, cronologia=[]), modello, Guida(PIOGGIA), 6, DOMENICA)
    assert [x.nome for x in r.strumenti].count("meteo") == 1


@pytest.mark.parametrize("localita, testo", [("Sacile", "una passeggiata facile"), ("Arta Terme", "la carta dei vini"), ("Aviano", "il vino")])
def test_parole_comuni_non_sono_localita(localita, testo):
    assert not e_nominata(localita, testo)


# --- Seconda verifica del revisore: la località non si deve perdere per una parola ---
@pytest.mark.parametrize("prima, messaggio", [
    ("andiamo a Monfalcone, non voglio spendere troppo", "qualche festival a giugno?"),
    ("basta un giorno per visitare Monfalcone?", "qualche festival a giugno?"),
    ("vado a Monfalcone con Marco", "qualche festival a giugno?"),
    ("Cosa c'è a Monfalcone? Viaggio in Treno", "qualche festival a giugno?"),
    ("il castello di Miramare a Monfalcone è bello?", "qualche festival a giugno?"),
    (NAVI, "qualche festival a giugno? siamo con Anna"),
])
async def test_la_localita_resta_anche_con_altri_nomi(prima, messaggio):
    guida = Guida(FESTIVAL | {(prima, None): [("Monfalcone", "Museo", 0.8)]})
    r, _ = await _turno(messaggio, {"query": "festival a giugno"}, guida, [("utente", prima), ("assistente", "Ok.")])
    assert r.strumenti[0].argomenti.get("localita") == "Monfalcone"


async def test_un_nome_in_minuscolo_si_riconosce_dalla_ricerca_del_modello():
    guida = Guida(BASE_UDINE | {("orari Miramare", None): [("Lignano Sabbiadoro", "Hotel", 0.6)],
                                ("orari Miramare", "Udine"): [("Udine", "La farmacia Beltrame", 0.52)]})
    r, _ = await _turno("miramare quando apre?", {"query": "orari Miramare"}, guida, DOPO_UDINE)
    assert "localita" not in r.strumenti[0].argomenti


async def test_il_luogo_corretto_con_parole_di_contorno():
    guida = Guida({("museo sulle tradizioni", "Tolmezzo"): [("Tolmezzo", "Palazzo Campeis", 0.58)]})
    r, _ = await _turno("in realtà oggi sono a Tolmezzo", {"query": "museo egizio", "localita": "Tolmezzo"}, guida, UDINE)
    assert [f.documento for f in r.fonti] == ["Tolmezzo"]


MITRA = "tempio del dio Mitra in una grotta"
PRIMO = {(MITRA, None): [("Duino", "Mitreo", 0.8)], (NAVI, None): [("Monfalcone", "Museo", 0.8)],
         ("castello", "Monfalcone"): [("Monfalcone", "Mura medievali", 0.5)], ("castello", "Duino"): [("Duino", "Castello di Duino", 0.8)]}


@pytest.mark.parametrize("messaggio", ["e nel primo posto c'è un castello?", "al primo posto c'è un castello?", "torniamo un attimo alla prima località: castelli?",
                                       "ritornando al primo luogo, c'è un castello?"])
async def test_altri_modi_di_tornare_al_primo_posto(messaggio):
    r, _ = await _turno(messaggio, {"query": "castello", "localita": "Monfalcone"}, Guida(PRIMO), MONFALCONE)
    assert r.strumenti[0].argomenti["localita"] == "Duino"


@pytest.mark.parametrize("argomenti", [{"query": "castello", "localita": "Monfalcone"}, {"query": "castello"}])
async def test_tornando_al_primo_posto(argomenti):
    """k01, prova vera del 2026-12-13: il modello cercava il castello a Monfalcone."""
    r, _ = await _turno("Tornando al primo posto, c'è un castello?", argomenti, Guida(PRIMO), MONFALCONE)
    assert [f.documento for f in r.fonti] == ["Duino"] and r.strumenti[0].argomenti["localita"] == "Duino"


@pytest.mark.parametrize("messaggio", ["c'è un castello?", "qual è il primo posto da visitare?",
                                       "quando torno a Monfalcone, qual è il primo posto da visitare?",
                                       "torniamo a Monfalcone: il castello è al primo posto?"])
async def test_senza_ritorno_al_primo_posto_non_cambia(messaggio):
    r, _ = await _turno(messaggio, {"query": "castello", "localita": "Monfalcone"}, Guida(PRIMO), MONFALCONE)
    assert [f.documento for f in r.fonti] == ["Monfalcone"]


class GuidaConAperto(Guida):
    """Come lo strumento vero: con `al_coperto` il Ponte del Diavolo lascia il posto al Tempietto."""

    async def chiama(self, nome, argomenti):
        if nome != "cerca_luoghi":
            return await super().chiama(nome, argomenti)
        self.chiamate.append((nome, argomenti))
        luogo, etichetta = ("Tempietto", "non so") if argomenti.get("al_coperto") else ("Ponte del Diavolo", "no")
        return {"risultati": [{"id": luogo, "nome": luogo, "localita": "Cividale del Friuli", "sezione": "Cosa vedere", "testo": luogo,
                               "punteggio": 0.7, "al_coperto": etichetta, "url": "https://it.wikivoyage.org/wiki/X", "info": {}}]}


CIVIDALE = {"query": "cosa fare", "localita": "Cividale del Friuli"}


async def test_con_la_pioggia_niente_posti_all_aperto():
    """g01, prova vera del 2026-12-13: «Ponte del Diavolo: perfetto per una passeggiata al coperto»."""
    r, _ = await _turno("Cosa faccio a Cividale del Friuli se piove?", CIVIDALE, GuidaConAperto({}))
    assert r.fonti[0].id == "Tempietto" and r.strumenti[0].argomenti["al_coperto"] is True


@pytest.mark.parametrize("messaggio", ["Cosa faccio a Cividale del Friuli?", "Cosa faccio a Cividale del Friuli se non piove?"])
async def test_senza_pioggia_restano_i_posti_all_aperto(messaggio):
    r, _ = await _turno(messaggio, CIVIDALE, GuidaConAperto({}))
    assert r.fonti[0].id == "Ponte del Diavolo" and "al_coperto" not in r.strumenti[0].argomenti


async def test_l_indirizzo_del_museo_di_prima_non_passa_a_quello_nuovo():
    """k03, prova vera del 2026-12-13: il museo di Tolmezzo con «Via Grazzano 1», che è l'indirizzo di quello di Udine."""
    prima = [("utente", "un museo a Udine?"), ("assistente", "Il Museo etnografico è in Via Grazzano 1.")]
    guida = Guida({("museo", "Tolmezzo"): [("Tolmezzo", "Palazzo Campeis", 0.6)]})
    r, _ = await _turno("e a Tolmezzo?", {"query": "museo", "localita": "Tolmezzo"}, guida, prima,
                        testo="C'è Palazzo Campeis [F1]. Si trova in Via Grazzano 1.")
    assert "Grazzano" not in r.risposta and "Palazzo Campeis" in r.risposta


async def test_l_indirizzo_scritto_dall_utente_resta():
    guida = Guida({("museo", "Udine"): [("Udine", "Museo", 0.6)]})
    r, _ = await _turno("sono in Via Grazzano 1 a Udine, un museo?", {"query": "museo", "localita": "Udine"}, guida,
                        testo="C'è un museo [F1]. Parti da Via Grazzano 1.")
    assert "Grazzano" in r.risposta

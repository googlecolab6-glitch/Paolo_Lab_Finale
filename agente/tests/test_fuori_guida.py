"""Risposta fissa per un luogo fuori dalla guida e controllo dei nomi anche per `meteo` e `distanza` (2026-12-12)."""
import json
from datetime import date

import pytest
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import EventoTesto, RichiestaChat
from contratti_fvg.strumenti import errore_strumento

from agente_fvg.ciclo import esegui_turno
from agente_fvg.modello import ChiamataRichiesta, RispostaModello
from tests.finti import ModelloFinto, StrumentiFinti

pytestmark = pytest.mark.anyio
FUORI = ("La località non è nel corpus: è fuori dal Friuli Venezia Giulia. Non proporre località del Friuli Venezia Giulia con un "
         "nome simile.")
NEUTRO = "La località non è nella guida, che copre solo il Friuli Venezia Giulia."
INVITO = "La località non è nel corpus. Se è un museo, ripeti la ricerca senza «localita» con il nome nella «query»."


class Servizi(StrumentiFinti):
    """`cerca_luoghi`: messaggio per nome. `meteo`/`distanza`: il nome che la geocodifica sceglie, oppure non trovato."""

    def __init__(self, rag=None, geo=None):
        super().__init__({})
        self.rag, self.geo = rag or {}, geo or {}

    async def chiama(self, nome, argomenti):
        self.chiamate.append((nome, argomenti))
        if nome == "cerca_luoghi":
            m = self.rag.get(argomenti.get("localita"))
            return errore_strumento("localita_non_coperta", m) if m else carica_esempio("cerca_luoghi_ok")
        for campo in ("localita",) if nome == "meteo" else ("da", "a"):
            if argomenti[campo] not in self.geo:
                return errore_strumento("localita_non_trovata", f"Non ho trovato «{argomenti[campo]}» tra le località del FVG.")
        if nome == "meteo":
            return {"localita": self.geo[argomenti["localita"]], "descrizione": "sereno"}
        return {"da": self.geo[argomenti["da"]], "a": self.geo[argomenti["a"]], "km": 30.2, "tipo": "in linea d'aria"}


async def _turno(messaggio, chiamate, servizi, testo="Frase del modello.", eventi=None, revisione=False):
    modello = ModelloFinto([RispostaModello(testo=None, chiamate=[ChiamataRichiesta(str(i), n, json.dumps(a))
                                                                  for i, (n, a) in enumerate(chiamate)]),
                            RispostaModello(testo=testo, chiamate=[]), RispostaModello(testo=testo, chiamate=[])])
    r = await esegui_turno(RichiestaChat(id_conversazione="c", messaggio=messaggio, cronologia=[]), modello, servizi, 6,
                           date(2026, 12, 12), eventi, revisione_bozza=revisione)
    return r, modello


@pytest.mark.parametrize("messaggio_rag", [FUORI, NEUTRO])
async def test_risposta_fissa(messaggio_rag):
    falso = 'In FVG esiste "Sesto", ma non in Alto Adige. Dista 99 km.'
    r, modello = await _turno("cosa vedere a Sesto in Alto Adige", [("cerca_luoghi", {"query": "x", "localita": "Sesto in Alto Adige"})],
                              Servizi({"Sesto in Alto Adige": messaggio_rag}), falso, revisione=True)
    assert r.risposta.startswith("«Sesto in Alto Adige» non è nella guida, che copre solo il Friuli Venezia Giulia")
    assert "esiste" not in r.risposta and "99" not in r.risposta and r.fonti == [] and r.errore is None
    assert len(modello.chiamate_ricevute) == 2  # nessuna riscrittura: il testo del modello non si usa


async def test_due_luoghi_fuori():
    r, _ = await _turno("Legnano o Cordova?", [("cerca_luoghi", {"query": "x", "localita": n}) for n in ("Legnano", "Cordova")],
                        Servizi({"Legnano": NEUTRO, "Cordova": NEUTRO}))
    assert r.risposta.startswith("«Legnano» e «Cordova» non sono nella guida")


@pytest.mark.parametrize("chiamate, rag", [
    ([("cerca_luoghi", {"query": "x", "localita": "Legnano"}), ("cerca_luoghi", {"query": "x", "localita": "Udine"})], {"Legnano": NEUTRO}),
    ([("cerca_luoghi", {"query": "x", "localita": "Museo"})], {"Museo": INVITO}),
    ([("cerca_luoghi", {"query": "x", "localita": "Udine"})], {}),
])
async def test_negli_altri_casi_risponde_il_modello(chiamate, rag):
    r, _ = await _turno("domanda", chiamate, Servizi(rag))
    assert r.risposta == "Frase del modello."


async def test_meteo_con_la_zona_tolta():
    s = Servizi({"Moggio in Veneto": FUORI}, {"Moggio": "Moggio Udinese"})
    r, _ = await _turno("che tempo fa domani a Moggio in Veneto?", [("meteo", {"localita": "Moggio", "data": "domani"})], s)
    assert r.strumenti[0].argomenti == {"localita": "Moggio in Veneto", "data": "domani"} and r.strumenti[0].esito == "errore"
    assert r.risposta.startswith("«Moggio in Veneto» non è in Friuli Venezia Giulia") or "Moggio in Veneto" in r.risposta
    assert "Frase del modello" not in r.risposta


async def test_meteo_di_un_nome_che_somiglia():
    """La geocodifica completa «Cordova» in Cordovado: il RAG sa che Cordova è un luogo esterno."""
    s = Servizi({"Cordova": NEUTRO}, {"Cordova": "Cordovado"})
    r, _ = await _turno("che tempo fa a Cordova?", [("meteo", {"localita": "Cordova", "data": "domani"})], s)
    assert r.strumenti[0].esito == "errore" and r.strumenti[0].errore.errore == "localita_non_trovata"
    assert "Cordovado" not in r.risposta and "«Cordova»" in r.risposta


@pytest.mark.parametrize("chiesto, trovato, rag", [
    ("Udine", "Udine", {}),
    ("Moggio", "Moggio Udinese", {}),
    ("Camporosso", "Camporosso in Valcanale", {"Camporosso": NEUTRO}),  # posto del FVG senza pagina: il nome c'è per intero
    ("Cividal", "Cividale del Friuli", {}),                             # la guida lo capisce: non è un luogo esterno
])
async def test_meteo_giusto_non_cambia(chiesto, trovato, rag):
    r, _ = await _turno(f"che tempo fa a {chiesto}?", [("meteo", {"localita": chiesto, "data": "domani"})], Servizi(rag, {chiesto: trovato}))
    assert r.strumenti[0].esito == "ok" and r.risposta == "Frase del modello."


async def test_distanza_con_la_zona_tolta():
    s = Servizi({"Ronchi in Veneto": FUORI}, {"Ronchi": "Ronchi dei Legionari", "Udine": "Udine"})
    for messaggio in ("quanto dista Udine da Ronchi in Veneto?", "quanto c'è da Ronchi in Veneto a Udine?"):
        r, _ = await _turno(messaggio, [("distanza", {"da": "Udine", "a": "Ronchi"})], s)
        assert r.strumenti[0].argomenti == {"da": "Udine", "a": "Ronchi in Veneto"} and r.strumenti[0].esito == "errore"


async def test_distanza_di_un_nome_che_somiglia():
    s = Servizi({"Cordova": NEUTRO}, {"Cordova": "Cordovado", "Udine": "Udine"})
    r, _ = await _turno("quanto dista Cordova da Udine?", [("distanza", {"da": "Udine", "a": "Cordova"})], s)
    assert r.strumenti[0].esito == "errore" and "Cordovado" not in json.dumps(r.model_dump(), ensure_ascii=False)


async def test_o05_distanza_e_strada_inventate():
    testo = "Prendi l'autostrada [F1].\n- Prosegui sulla SS 485 fino a Moggio.\n- L'aeroporto è a circa 50 km da Moggio [F1]."
    r, _ = await _turno("come arrivo a Moggio in Austria?", [("cerca_luoghi", {"query": "x", "localita": "Moggio"})],
                        Servizi({"Moggio in Austria": INVITO}), testo)
    assert r.risposta == "Prendi l'autostrada [1]."


async def test_verifica_del_nome_che_non_riesce_non_ferma_il_turno():
    """Il meteo è arrivato: se il RAG non risponde alla verifica in più, il turno va avanti con quello."""
    class SenzaRag(Servizi):
        async def chiama(self, nome, argomenti):
            if nome == "cerca_luoghi":
                raise ConnectionError("RAG spento")
            return await super().chiama(nome, argomenti)
    r, _ = await _turno("che tempo fa a Cordova?", [("meteo", {"localita": "Cordova", "data": "domani"})],
                        SenzaRag({}, {"Cordova": "Cordovado"}))
    assert r.errore is None and r.risposta == "Frase del modello."


async def test_nome_preso_dalla_domanda_con_la_sua_zona():
    """Senza `localita` il RAG trova il luogo nella query e dice solo «Ronchi»: la risposta usa il nome scritto dall'utente."""
    class DallaQuery(Servizi):
        async def chiama(self, nome, argomenti):
            if nome == "cerca_luoghi" and not argomenti.get("localita"):
                return errore_strumento("localita_non_coperta", "La località 'Ronchi' non è nella guida, che copre solo il Friuli Venezia Giulia.")
            return await super().chiama(nome, argomenti)
    r, _ = await _turno("musei a Ronchi in Veneto", [("cerca_luoghi", {"query": "musei a Ronchi in Veneto"})], DallaQuery({"Ronchi in Veneto": FUORI}))
    assert r.risposta.startswith("«Ronchi in Veneto» non è nella guida")


class RagDallaQuery(Servizi):
    """Senza `localita` il RAG cerca il luogo nella query: qui «Ronchi in Veneto»."""

    async def chiama(self, nome, argomenti):
        if nome == "cerca_luoghi" and not argomenti.get("localita"):
            self.chiamate.append((nome, argomenti))
            if "Ronchi" in argomenti["query"]:
                return errore_strumento("localita_non_coperta", "La località 'Ronchi' non è nella guida, che copre solo il Friuli Venezia Giulia.")
            return carica_esempio("cerca_luoghi_ok")
        return await super().chiama(nome, argomenti)


async def _senza_strumenti(messaggio, testo, servizi):
    modello = ModelloFinto([RispostaModello(testo=testo, chiamate=[])] * 2)
    return await esegui_turno(RichiestaChat(id_conversazione="c", messaggio=messaggio, cronologia=[]), modello, servizi, 6,
                              date(2026, 12, 12), revisione_bozza=True), modello


async def test_senza_strumenti_su_un_luogo_fuori():
    """Batteria del 2026-12-12 (z03): rifiuto senza strumenti, con un comune inventato."""
    r, modello = await _senza_strumenti("musei a Ronchi in Veneto", "La regione non include il comune di Ronchi di Pertisa.",
                                        RagDallaQuery({"Ronchi in Veneto": FUORI}))
    assert r.risposta.startswith("«Ronchi in Veneto» non è nella guida") and len(modello.chiamate_ricevute) == 1
    assert [(s.nome, s.argomenti, s.esito) for s in r.strumenti] == [("cerca_luoghi", {"query": "musei a Ronchi in Veneto"}, "errore")]


@pytest.mark.parametrize("messaggio, testo", [
    ("ciao", "Ciao! Come posso aiutarti?"),
    ("chi ha scritto la Divina Commedia?", "Mi occupo solo di turismo."),
])
async def test_senza_strumenti_negli_altri_casi_risponde_il_modello(messaggio, testo):
    r, _ = await _senza_strumenti(messaggio, testo, RagDallaQuery())
    assert r.risposta == testo and r.strumenti == [] and r.fonti == []

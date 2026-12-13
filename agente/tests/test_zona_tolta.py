"""Il modello toglie la regione scritta dall'utente (batteria mirata del 2026-12-12).

«musei a Ronchi in Veneto» arrivava a `cerca_luoghi` con localita="Ronchi" (3 volte su 3) e la risposta parlava di Ronchi dei
Legionari. Il codice riprova con il nome completo, ma lo tiene solo se il RAG conferma che il luogo è fuori regione.
"""
import json
from datetime import date

import pytest
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import EventoStrumentoInizio, MessaggioCronologia, RichiestaChat
from contratti_fvg.strumenti import errore_strumento

from agente_fvg.ciclo import esegui_turno, nomi_con_la_zona
from agente_fvg.modello import ChiamataRichiesta, RispostaModello
from tests.finti import ModelloFinto, StrumentiFinti

pytestmark = pytest.mark.anyio

FUORI = errore_strumento("localita_non_coperta", "La località non è nel corpus: è fuori dal Friuli Venezia Giulia. Non proporre "
                         "località del Friuli Venezia Giulia con un nome simile.")
INVITO = errore_strumento("localita_non_coperta", "La località non è nel corpus. Se è il nome di un luogo, ripeti la ricerca senza "
                          "«localita» con il nome nella «query».")


class RagFinto(StrumentiFinti):
    """`cerca_luoghi` che risponde in base a `localita`, come il RAG vero: fuori regione, sconosciuta o coperta."""

    def __init__(self, fuori=(), coperte=()):
        super().__init__({})
        self.fuori, self.coperte = fuori, coperte

    async def chiama(self, nome, argomenti):
        self.chiamate.append((nome, argomenti))
        localita = argomenti.get("localita")
        if localita in self.fuori:
            return dict(FUORI)
        return carica_esempio("cerca_luoghi_ok") if localita in (None, *self.coperte) else dict(INVITO)


async def _turno(messaggio, argomenti, rag, cronologia=(), eventi=None, nome="cerca_luoghi"):
    modello = ModelloFinto([RispostaModello(testo=None, chiamate=[ChiamataRichiesta("a", nome, json.dumps(argomenti))]),
                            RispostaModello(testo="Ecco.", chiamate=[])])
    richiesta = RichiestaChat(id_conversazione="c1", messaggio=messaggio,
                              cronologia=[MessaggioCronologia(ruolo=r, testo=t) for r, t in cronologia])
    return await esegui_turno(richiesta, modello, rag, 6, date(2026, 12, 12), eventi), modello


async def test_zona_rimessa_se_il_rag_conferma_che_e_fuori():
    rag, visti = RagFinto(fuori=["Ronchi in Veneto"], coperte=["Ronchi"]), []

    async def eventi(e):
        visti.append(e)

    r, modello = await _turno("musei a Ronchi in Veneto", {"query": "musei", "localita": "Ronchi", "sezione": "Cosa fare"}, rag,
                              eventi=eventi)
    completi = {"query": "musei", "localita": "Ronchi in Veneto", "sezione": "Cosa fare"}
    assert [s.argomenti for s in r.strumenti] == [completi] and r.strumenti[0].esito == "errore"
    assert all(a.get("localita") != "Ronchi" for _, a in rag.chiamate)
    # il modello e l'interfaccia vedono la stessa chiamata
    assistente = [m for m in modello.chiamate_ricevute[1] if m["role"] == "assistant"][0]
    assert json.loads(assistente["tool_calls"][0]["function"]["arguments"]) == completi
    assert [e.argomenti for e in visti if isinstance(e, EventoStrumentoInizio)] == [completi]


@pytest.mark.parametrize("messaggio, localita", [
    ("come arrivo a Moggio in Austria?", "Moggio"),   # o05: nessun Moggio in Austria, il RAG non conferma
    ("cosa vedere a Udine in centro", "Udine"),
    ("cosa vedere a Udine, musei e chiese", "Udine"),
])
async def test_chiamata_invariata_se_il_rag_non_conferma(messaggio, localita):
    r, _ = await _turno(messaggio, {"query": "x", "localita": localita}, RagFinto(coperte=[localita]))
    assert r.strumenti[0].argomenti == {"query": "x", "localita": localita} and r.strumenti[0].esito == "ok"


@pytest.mark.parametrize("messaggio, argomenti", [
    ("cosa vedere a Udine?", {"query": "x", "localita": "Udine"}),
    ("musei in Friuli", {"query": "musei"}),
    ("musei in Friuli", {"query": "musei", "localita": None}),
])
async def test_nessuna_chiamata_in_piu_senza_zona(messaggio, argomenti):
    rag = RagFinto(coperte=["Udine"])
    await _turno(messaggio, argomenti, rag)
    assert rag.chiamate == [("cerca_luoghi", argomenti)]


async def test_seguito_usa_la_zona_detta_prima():
    prima = [("utente", "musei a Ronchi in Veneto"), ("assistente", "Ronchi in Veneto non è coperta.")]
    rag = RagFinto(fuori=["Ronchi in Veneto"], coperte=["Ronchi"])
    r, _ = await _turno("e dove si mangia?", {"query": "ristoranti", "localita": "Ronchi"}, rag, prima)
    assert r.strumenti[0].argomenti["localita"] == "Ronchi in Veneto"


def _nomi(localita, messaggio, *prima):
    return nomi_con_la_zona(localita, [messaggio, *prima])


@pytest.mark.parametrize("localita, messaggio, atteso", [
    ("Sesto", "cosa vedere a Sesto in Alto Adige", "Sesto in Alto Adige"),
    ("Sesto", "cosa vedere a sesto in alto adige?", "sesto in alto adige"),
    ("Sesto", "cosa vedere a Sesto (Alto Adige)", "Sesto (Alto Adige)"),
    ("Ronchi", "a Ronchi, Veneto, cosa vedere", "Ronchi, Veneto"),
    ("Ronchi", "a Ronchi in Veneto cosa posso vedere?", "Ronchi in Veneto"),
    ("Ronchi", "musei a Ronchi in provincia di Treviso", "Ronchi in provincia di Treviso"),
    ("Ronchi", "musei a Ronchi nel Veneto", "Ronchi in Veneto"),
    ("Ronchi dei Legionari", "musei a Ronchi in Veneto", "Ronchi in Veneto"),  # il modello completa il nome con il nostro
])
def test_nomi_da_provare(localita, messaggio, atteso):
    assert atteso in _nomi(localita, messaggio)


@pytest.mark.parametrize("localita, messaggio, prima", [
    ("Ronchi", "come arrivo in treno da Ronchi in Veneto?", []),        # partenza: la zona è un'altra tappa
    ("Ronchi", "musei a Ronchi. In Veneto ci vado dopo", []),           # un'altra frase
    ("Ronchi in Veneto", "musei a Ronchi in Veneto", []),               # il modello non ha tolto niente
    ("Ronchi", "e a Ronchi?", ["musei a Ronchi in Veneto"]),            # nominata di nuovo senza zona: vale l'ultima
    ("Ronchi dei Legionari", "e lì?", ["musei a Ronchi in Veneto"]),    # nome intero nostro, non detto dall'utente in questo turno
    ("Ronchi dei Legionari", "Ronchi dei Legionari o Ronchi in Veneto?", []),
    ("Sesto", "il sestiere in Veneto", []),
    ("San Vito", "cosa vedere a Sappada in Veneto", []),
])
def test_nessun_nome_da_provare(localita, messaggio, prima):
    assert _nomi(localita, messaggio, *prima) == []


@pytest.mark.parametrize("risposta_prima, attesa", [
    ("Ronchi in Veneto non è coperta.", "Ronchi in Veneto"),                           # nome nostro mai detto: lo ha messo il modello
    ("Non è coperta. Forse cercavi Ronchi dei Legionari?", "Ronchi dei Legionari"),    # già detto: il seguito può riferirsi a quello
])
async def test_seguito_con_il_nome_completato_dal_modello(risposta_prima, attesa):
    prima = [("utente", "musei a Ronchi in Veneto"), ("assistente", risposta_prima)]
    rag = RagFinto(fuori=["Ronchi in Veneto"], coperte=["Ronchi dei Legionari"])
    r, _ = await _turno("e dove si mangia?", {"query": "ristoranti", "localita": "Ronchi dei Legionari"}, rag, prima)
    assert r.strumenti[0].argomenti["localita"] == attesa

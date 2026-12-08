import pytest
from pydantic import ValidationError
from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import (ErroreStrumento, RichiestaChat, RispostaChat,
                                   risposta_di_errore)

@pytest.mark.parametrize("nome", ["risposta_riuscita", "risposta_errore_strumento",
                                  "risposta_turno_fallito"])
def test_esempi_di_risposta_rispettano_il_contratto(nome):
    RispostaChat.model_validate(carica_esempio(nome))

def test_esempio_di_richiesta_rispetta_il_contratto():
    r = RichiestaChat.model_validate(carica_esempio("richiesta"))
    assert [m.ruolo for m in r.cronologia] == ["utente", "assistente"]

@pytest.mark.parametrize("messaggio", ["", "   "])
def test_messaggio_vuoto_o_di_soli_spazi_rifiutato(messaggio):
    with pytest.raises(ValidationError):
        RichiestaChat(id_conversazione="x", messaggio=messaggio, cronologia=[])

def test_ruolo_sconosciuto_rifiutato():
    dati = carica_esempio("richiesta"); dati["cronologia"][0]["ruolo"] = "sistema"
    with pytest.raises(ValidationError):
        RichiestaChat.model_validate(dati)

def test_campi_in_piu_ignorati():
    dati = carica_esempio("risposta_riuscita"); dati["campo_nuovo"] = 1
    dati["fonti"][0]["extra"] = "x"
    RispostaChat.model_validate(dati)

def test_campo_obbligatorio_mancante_rifiutato():
    dati = carica_esempio("risposta_riuscita"); del dati["fonti"]
    with pytest.raises(ValidationError):
        RispostaChat.model_validate(dati)

def test_suggerimenti_facoltativi():
    assert ErroreStrumento(errore="servizio_non_disponibile", messaggio="m").suggerimenti == []

def test_codice_errore_sconosciuto_rifiutato():
    with pytest.raises(ValidationError):
        risposta_di_errore("boh", "m")

def test_risposta_di_errore():
    r = risposta_di_errore("timeout_agente", "Troppo lento")
    assert (r.risposta, r.fonti, r.strumenti, r.citazioni_scartate) == ("", [], [], [])
    assert r.errore.codice == "timeout_agente" and r.errore.messaggio == "Troppo lento"

from contratti_fvg.modelli import (EventoFine, EventoStrumentoFine, EventoStrumentoInizio, EventoTesto,
                                   evento_sse, leggi_evento)

EVENTI = [
    EventoTesto(testo="Il Tempietto è "),
    EventoStrumentoInizio(nome="cerca_luoghi", argomenti={"query": "musei", "localita": "Cividale del Friuli"}),
    EventoStrumentoFine(nome="meteo", esito="errore", durata_ms=12,
                        errore=ErroreStrumento(errore="servizio_non_disponibile", messaggio="giù")),
    EventoFine(risposta=RispostaChat.model_validate(carica_esempio("risposta_riuscita"))),
]

@pytest.mark.parametrize("evento", EVENTI, ids=lambda e: e.tipo)
def test_evento_sse_andata_e_ritorno(evento):
    riga = evento_sse(evento)
    assert riga.startswith("data: ") and riga.endswith("\n\n") and "\n" not in riga[:-2]
    assert leggi_evento(riga[6:-2]) == evento

def test_evento_sconosciuto_rifiutato():
    with pytest.raises(ValidationError):
        leggi_evento('{"tipo": "boh"}')

def test_strumento_fine_senza_errore():
    assert EventoStrumentoFine(nome="meteo", esito="ok", durata_ms=3).errore is None

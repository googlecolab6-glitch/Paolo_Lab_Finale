from contratti_fvg.esempi import carica_esempio
from contratti_fvg.modelli import RispostaChat

from app_fvg import db


def test_inizializza_crea_la_cartella_mancante(percorso_db):
    assert percorso_db.parent.is_dir()
    assert percorso_db.is_file()


def test_nuova_conversazione_ha_titolo_iniziale_e_nessun_messaggio(percorso_db):
    nuova = db.crea_conversazione(percorso_db)
    letta = db.leggi_conversazione(percorso_db, nuova.id)
    assert letta.titolo == db.TITOLO_INIZIALE
    assert letta.messaggi == []


def test_titolo_dal_primo_messaggio(percorso_db):
    assert db.titolo_da_messaggio("  Cosa   vedere a Cividale?  ") == "Cosa vedere a Cividale?"
    assert db.titolo_da_messaggio("a" * 60) == "a" * 50 + "…"

    conv = db.crea_conversazione(percorso_db)
    db.salva_messaggio_utente(percorso_db, conv.id, "Primo messaggio")
    db.salva_messaggio_utente(percorso_db, conv.id, "Secondo messaggio")
    assert db.leggi_conversazione(percorso_db, conv.id).titolo == "Primo messaggio"


def test_elenco_dalla_piu_recente(percorso_db):
    a = db.crea_conversazione(percorso_db)
    b = db.crea_conversazione(percorso_db)
    db.salva_messaggio_utente(percorso_db, a.id, "Ciao")
    assert [c.id for c in db.elenco_conversazioni(percorso_db)] == [a.id, b.id]


def test_risposta_riuscita_andata_e_ritorno(percorso_db):
    esempio = RispostaChat.model_validate(carica_esempio("risposta_riuscita"))
    conv = db.crea_conversazione(percorso_db)
    db.salva_risposta(percorso_db, conv.id, esempio)
    messaggio = db.leggi_conversazione(percorso_db, conv.id).messaggi[0]
    assert messaggio.tipo == "assistente"
    assert messaggio.testo == esempio.risposta
    assert messaggio.fonti == esempio.fonti
    assert messaggio.strumenti == esempio.strumenti
    assert messaggio.citazioni_scartate == esempio.citazioni_scartate


def test_turno_fallito_salvato_come_errore(percorso_db):
    esempio = RispostaChat.model_validate(carica_esempio("risposta_turno_fallito"))
    conv = db.crea_conversazione(percorso_db)
    db.salva_risposta(percorso_db, conv.id, esempio)
    messaggio = db.leggi_conversazione(percorso_db, conv.id).messaggi[0]
    assert messaggio.tipo == "errore"
    assert messaggio.testo == esempio.errore.messaggio
    assert messaggio.fonti is None


def test_cronologia_esclude_errori_e_altre_conversazioni(percorso_db):
    a = db.crea_conversazione(percorso_db)
    b = db.crea_conversazione(percorso_db)
    db.salva_messaggio_utente(percorso_db, a.id, "Domanda")
    db.salva_risposta(percorso_db, a.id, RispostaChat.model_validate(carica_esempio("risposta_riuscita")))
    db.salva_risposta(percorso_db, a.id, RispostaChat.model_validate(carica_esempio("risposta_turno_fallito")))
    db.salva_messaggio_utente(percorso_db, b.id, "Altra")
    cronologia = db.leggi_cronologia(percorso_db, a.id, 20)
    assert [m.ruolo for m in cronologia] == ["utente", "assistente"]


def test_cronologia_limitata_agli_ultimi_n(percorso_db):
    conv = db.crea_conversazione(percorso_db)
    for numero in range(1, 26):
        db.salva_messaggio_utente(percorso_db, conv.id, f"messaggio {numero}")
    cronologia = db.leggi_cronologia(percorso_db, conv.id, 20)
    assert len(cronologia) == 20
    assert cronologia[0].testo == "messaggio 6"
    assert cronologia[-1].testo == "messaggio 25"


def test_dati_presenti_dopo_riapertura(percorso_db):
    conv = db.crea_conversazione(percorso_db)
    db.inizializza(percorso_db)
    assert db.leggi_conversazione(percorso_db, conv.id) is not None


def test_conversazione_inesistente(percorso_db):
    assert db.leggi_conversazione(percorso_db, "no") is None

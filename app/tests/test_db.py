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


# --- Rinomina ed eliminazione (estensioni facoltative della traccia) ---------------------------------------------

def test_rinomina_cambia_il_titolo_senza_spostare_la_conversazione(percorso_db):
    a = db.crea_conversazione(percorso_db)
    b = db.crea_conversazione(percorso_db)
    db.salva_messaggio_utente(percorso_db, a.id, "Ciao")  # a è la più recente
    assert db.rinomina_conversazione(percorso_db, b.id, "Gita a Grado") is True
    assert db.leggi_conversazione(percorso_db, b.id).titolo == "Gita a Grado"
    # Rinominare non è "attività": l'ordine dell'elenco resta quello dei messaggi.
    assert [c.id for c in db.elenco_conversazioni(percorso_db)] == [a.id, b.id]


def test_rinomina_di_una_conversazione_inesistente(percorso_db):
    assert db.rinomina_conversazione(percorso_db, "inesistente", "Titolo") is False


def test_titolo_scelto_non_viene_sovrascritto_dal_primo_messaggio(percorso_db):
    conv = db.crea_conversazione(percorso_db)
    db.rinomina_conversazione(percorso_db, conv.id, "Weekend in Carnia")
    db.salva_messaggio_utente(percorso_db, conv.id, "Cosa vedere a Tolmezzo?")
    assert db.leggi_conversazione(percorso_db, conv.id).titolo == "Weekend in Carnia"


def test_elimina_toglie_conversazione_e_messaggi(percorso_db):
    conv = db.crea_conversazione(percorso_db)
    altra = db.crea_conversazione(percorso_db)
    db.salva_messaggio_utente(percorso_db, conv.id, "Ciao")
    db.salva_messaggio_utente(percorso_db, altra.id, "Resto qui")
    assert db.elimina_conversazione(percorso_db, conv.id) is True
    assert db.leggi_conversazione(percorso_db, conv.id) is None
    assert [c.id for c in db.elenco_conversazioni(percorso_db)] == [altra.id]
    assert db.leggi_cronologia(percorso_db, conv.id, 20) == []  # i messaggi sono stati cancellati con lei
    assert len(db.leggi_conversazione(percorso_db, altra.id).messaggi) == 1


def test_elimina_una_conversazione_inesistente(percorso_db):
    assert db.elimina_conversazione(percorso_db, "inesistente") is False


def test_risposta_di_una_conversazione_eliminata_nel_frattempo_viene_ignorata(percorso_db):
    # Turno in corso, l'utente elimina la conversazione: la risposta che arriva dopo non deve dare errori.
    esempio = RispostaChat.model_validate(carica_esempio("risposta_riuscita"))
    conv = db.crea_conversazione(percorso_db)
    db.elimina_conversazione(percorso_db, conv.id)
    db.salva_risposta(percorso_db, conv.id, esempio)
    assert db.leggi_conversazione(percorso_db, conv.id) is None


# --- Conversazioni fissate ----------------------------------------------------------------------------------------

def test_le_fissate_stanno_in_cima_e_restano_ordinate(percorso_db):
    db.inizializza(percorso_db)
    prima, seconda, terza = (db.crea_conversazione(percorso_db).id for _ in range(3))
    assert db.fissa_conversazione(percorso_db, prima, True)
    assert [(c.id, c.fissata) for c in db.elenco_conversazioni(percorso_db)] == [(prima, True), (terza, False), (seconda, False)]
    db.salva_messaggio_utente(percorso_db, seconda, "ciao")  # l'attività non supera una fissata
    assert [c.id for c in db.elenco_conversazioni(percorso_db)] == [prima, seconda, terza]
    db.fissa_conversazione(percorso_db, prima, False)  # torna al suo posto: fissare non conta come attività
    assert [c.id for c in db.elenco_conversazioni(percorso_db)] == [seconda, terza, prima]


def test_fissa_una_conversazione_inesistente(percorso_db):
    db.inizializza(percorso_db)
    assert db.fissa_conversazione(percorso_db, "non-esiste", True) is False


def test_un_database_di_prima_si_aggiorna_senza_perdere_le_chat(percorso_db):
    import sqlite3
    percorso_db.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(percorso_db)
    c.execute("DROP TABLE IF EXISTS conversazioni")
    c.execute("CREATE TABLE conversazioni (id TEXT PRIMARY KEY, titolo TEXT NOT NULL, creata_il TEXT NOT NULL, aggiornata_il TEXT NOT NULL)")
    c.execute("INSERT INTO conversazioni VALUES ('a', 'Vecchia', '2026-12-01', '2026-12-01')")
    c.commit()
    c.close()
    db.inizializza(percorso_db)
    db.inizializza(percorso_db)  # due avvii: la colonna si aggiunge una volta sola
    assert [(x.titolo, x.fissata) for x in db.elenco_conversazioni(percorso_db)] == [("Vecchia", False)]

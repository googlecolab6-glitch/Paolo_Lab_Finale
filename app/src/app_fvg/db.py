"""Database SQLite delle conversazioni: ogni funzione apre e chiude la propria connessione."""
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

from contratti_fvg.modelli import ChiamataStrumento, Fonte, MessaggioCronologia, RispostaChat

from app_fvg.schemi import Conversazione, ConversazioneBreve, MessaggioSalvato

TITOLO_INIZIALE = "Nuova conversazione"
LUNGHEZZA_TITOLO = 50

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversazioni (
    id            TEXT PRIMARY KEY,   -- uuid4
    titolo        TEXT NOT NULL,
    creata_il     TEXT NOT NULL,      -- ISO 8601 UTC
    aggiornata_il TEXT NOT NULL,      -- ISO 8601 UTC, ultima attività
    fissata       INTEGER NOT NULL DEFAULT 0  -- 1 = in cima all'elenco
);

CREATE TABLE IF NOT EXISTS messaggi (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    id_conversazione    TEXT NOT NULL REFERENCES conversazioni(id) ON DELETE CASCADE,
    tipo                TEXT NOT NULL CHECK (tipo IN ('utente', 'assistente', 'errore')),
    testo               TEXT NOT NULL,
    fonti               TEXT,          -- JSON, solo per 'assistente'
    strumenti           TEXT,          -- JSON, solo per 'assistente'
    citazioni_scartate  TEXT,          -- JSON, solo per 'assistente'
    creato_il           TEXT NOT NULL
);
"""


def _connetti(percorso: Path) -> sqlite3.Connection:
    connessione = sqlite3.connect(percorso)
    connessione.execute("PRAGMA foreign_keys = ON")
    connessione.row_factory = sqlite3.Row
    return connessione


def _adesso() -> str:
    return datetime.now(timezone.utc).isoformat()


def titolo_da_messaggio(testo: str) -> str:
    # split() senza argomenti toglie i bordi e comprime ogni sequenza di spazi
    pulito = " ".join(testo.split())
    if len(pulito) > LUNGHEZZA_TITOLO:
        return pulito[:LUNGHEZZA_TITOLO] + "…"
    return pulito


def inizializza(percorso: Path) -> None:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    connessione = _connetti(percorso)
    try:
        with connessione:
            connessione.executescript(SCHEMA)
            # I database creati prima delle conversazioni fissate non hanno la colonna: si aggiunge, le chat restano.
            if "fissata" not in {r["name"] for r in connessione.execute("PRAGMA table_info(conversazioni)")}:
                connessione.execute("ALTER TABLE conversazioni ADD COLUMN fissata INTEGER NOT NULL DEFAULT 0")
    finally:
        connessione.close()


def crea_conversazione(percorso: Path) -> Conversazione:
    adesso = _adesso()
    nuova = Conversazione(id=str(uuid.uuid4()), titolo=TITOLO_INIZIALE,
                          creata_il=adesso, aggiornata_il=adesso, messaggi=[])
    connessione = _connetti(percorso)
    try:
        with connessione:
            connessione.execute(
                "INSERT INTO conversazioni (id, titolo, creata_il, aggiornata_il) VALUES (?, ?, ?, ?)",
                (nuova.id, nuova.titolo, nuova.creata_il, nuova.aggiornata_il))
    finally:
        connessione.close()
    return nuova


def elenco_conversazioni(percorso: Path) -> list[ConversazioneBreve]:
    connessione = _connetti(percorso)
    try:
        righe = connessione.execute(
            "SELECT id, titolo, aggiornata_il, fissata FROM conversazioni "
            "ORDER BY fissata DESC, aggiornata_il DESC, rowid DESC"
        ).fetchall()
    finally:
        connessione.close()
    return [ConversazioneBreve(id=r["id"], titolo=r["titolo"], aggiornata_il=r["aggiornata_il"], fissata=bool(r["fissata"]))
            for r in righe]


def _da_json(valore: str | None, modello) -> list | None:
    """Rilegge una colonna JSON validandola con il modello del contratto."""
    if valore is None:
        return None
    return [modello.model_validate(elemento) for elemento in json.loads(valore)]


def leggi_conversazione(percorso: Path, id_conversazione: str) -> Conversazione | None:
    connessione = _connetti(percorso)
    try:
        conv = connessione.execute(
            "SELECT id, titolo, creata_il, aggiornata_il FROM conversazioni WHERE id = ?",
            (id_conversazione,)).fetchone()
        if conv is None:
            return None
        righe = connessione.execute(
            "SELECT * FROM messaggi WHERE id_conversazione = ? ORDER BY id", (id_conversazione,)
        ).fetchall()
    finally:
        connessione.close()
    messaggi = [
        MessaggioSalvato(
            id=r["id"], tipo=r["tipo"], testo=r["testo"],
            fonti=_da_json(r["fonti"], Fonte),
            strumenti=_da_json(r["strumenti"], ChiamataStrumento),
            citazioni_scartate=json.loads(r["citazioni_scartate"]) if r["citazioni_scartate"] else None,
            creato_il=r["creato_il"])
        for r in righe
    ]
    return Conversazione(id=conv["id"], titolo=conv["titolo"], creata_il=conv["creata_il"],
                         aggiornata_il=conv["aggiornata_il"], messaggi=messaggi)


def leggi_cronologia(percorso: Path, id_conversazione: str, max_messaggi: int) -> list[MessaggioCronologia]:
    connessione = _connetti(percorso)
    try:
        # gli ultimi N in ordine inverso, poi li rimettiamo in ordine cronologico
        righe = connessione.execute(
            "SELECT tipo, testo FROM messaggi WHERE id_conversazione = ? AND tipo IN ('utente', 'assistente') "
            "ORDER BY id DESC LIMIT ?", (id_conversazione, max_messaggi)).fetchall()
    finally:
        connessione.close()
    return [MessaggioCronologia(ruolo=r["tipo"], testo=r["testo"]) for r in reversed(righe)]


def _inserisci_messaggio(connessione: sqlite3.Connection, id_conversazione: str, tipo: str, testo: str,
                         fonti: str | None = None, strumenti: str | None = None,
                         citazioni_scartate: str | None = None) -> None:
    adesso = _adesso()
    connessione.execute(
        "INSERT INTO messaggi (id_conversazione, tipo, testo, fonti, strumenti, citazioni_scartate, creato_il) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (id_conversazione, tipo, testo, fonti, strumenti, citazioni_scartate, adesso))
    connessione.execute("UPDATE conversazioni SET aggiornata_il = ? WHERE id = ?", (adesso, id_conversazione))


def salva_messaggio_utente(percorso: Path, id_conversazione: str, testo: str) -> None:
    connessione = _connetti(percorso)
    try:
        with connessione:
            primo = connessione.execute(
                "SELECT COUNT(*) FROM messaggi WHERE id_conversazione = ?", (id_conversazione,)
            ).fetchone()[0] == 0
            _inserisci_messaggio(connessione, id_conversazione, "utente", testo)
            if primo:
                # Solo se il titolo è ancora quello iniziale: un titolo scelto dall'utente non si tocca.
                connessione.execute("UPDATE conversazioni SET titolo = ? WHERE id = ? AND titolo = ?",
                                    (titolo_da_messaggio(testo), id_conversazione, TITOLO_INIZIALE))
    finally:
        connessione.close()


def salva_risposta(percorso: Path, id_conversazione: str, risposta: RispostaChat) -> None:
    connessione = _connetti(percorso)
    try:
        with connessione:
            # La conversazione può essere stata eliminata mentre l'agente rispondeva: la risposta si scarta
            # (inserirla violerebbe la chiave esterna e interromperebbe lo streaming con un errore).
            if connessione.execute("SELECT 1 FROM conversazioni WHERE id = ?", (id_conversazione,)).fetchone() is None:
                return
            if risposta.errore is None:
                _inserisci_messaggio(
                    connessione, id_conversazione, "assistente", risposta.risposta,
                    json.dumps([f.model_dump() for f in risposta.fonti]),
                    json.dumps([s.model_dump() for s in risposta.strumenti]),
                    json.dumps(risposta.citazioni_scartate))
            else:
                _inserisci_messaggio(connessione, id_conversazione, "errore", risposta.errore.messaggio)
    finally:
        connessione.close()


def rinomina_conversazione(percorso: Path, id_conversazione: str, titolo: str) -> bool:
    """Cambia il titolo; `aggiornata_il` resta com'è, così l'ordine dell'elenco non cambia. False se non esiste."""
    connessione = _connetti(percorso)
    try:
        with connessione:
            cursore = connessione.execute("UPDATE conversazioni SET titolo = ? WHERE id = ?", (titolo, id_conversazione))
    finally:
        connessione.close()
    return cursore.rowcount == 1


def fissa_conversazione(percorso: Path, id_conversazione: str, fissata: bool) -> bool:
    """Mette o toglie la puntina; `aggiornata_il` resta com'è. False se non esiste."""
    connessione = _connetti(percorso)
    try:
        with connessione:
            cursore = connessione.execute("UPDATE conversazioni SET fissata = ? WHERE id = ?", (int(fissata), id_conversazione))
    finally:
        connessione.close()
    return cursore.rowcount == 1


def elimina_conversazione(percorso: Path, id_conversazione: str) -> bool:
    """Elimina la conversazione; i messaggi se ne vanno con lei (ON DELETE CASCADE). False se non esiste."""
    connessione = _connetti(percorso)
    try:
        with connessione:
            cursore = connessione.execute("DELETE FROM conversazioni WHERE id = ?", (id_conversazione,))
    finally:
        connessione.close()
    return cursore.rowcount == 1

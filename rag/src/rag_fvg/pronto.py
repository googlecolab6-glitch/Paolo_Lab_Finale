"""Indice pronto (spec §15.4): i file dei dati e dei vettori stanno nel repo (`rag/indice/`) e all'avvio si caricano in
Qdrant senza codificare nulla.

`scrivi_vettori` salva i vettori dei chunk nel formato della cache del Task 7 (`embedding._scrivi_cache`), ma solo quelli dei
chunk dell'indice; `carica_in_qdrant` li rilegge, controlla che ognuno corrisponda al testo del suo chunk e costruisce la
collezione solo se manca o non e' quella dei file. Non carica mai il modello.
"""
from pathlib import Path

from rag_fvg.chunking import Chunk
from rag_fvg.config import Impostazioni
from rag_fvg.embedding import Vettori, _leggi_cache, _scrivi_cache, hash_testo
from rag_fvg.indice import IndiceQdrant, apri_client
from rag_fvg.prodotto import _DatiNonValidi, _leggi


def file_vettori(cartella: Path, modello: str) -> Path:
    """File dei vettori di un modello: lo stesso nome della cache di `codifica_con_cache`."""
    return Path(cartella) / f"vettori_{modello}.npz"


def scrivi_vettori(cartella: Path, modello: str, chunks: list[Chunk], vettori: list[Vettori]) -> Path:
    """Salva solo i vettori di questi chunk (chiave: id, con l'hash del testo); scrittura atomica (`.tmp.npz` e `replace`)."""
    if len(chunks) != len(vettori) or not chunks:
        raise ValueError("servono tanti vettori quanti chunk, e almeno uno")
    percorso = file_vettori(cartella, modello)
    _scrivi_cache(percorso, {c.id: (hash_testo(c.testo), v) for c, v in zip(chunks, vettori)}, len(vettori[0].dense))
    return percorso


def carica_in_qdrant(impostazioni: Impostazioni | None = None) -> str:
    """Carica in Qdrant i chunk e i vettori di `cartella_dati`: `"presente"` se la collezione contiene gia' esattamente questi
    chunk, `"caricata"` se l'ha (ri)costruita. `ValueError` col motivo se i file non sono usabili o se un vettore manca o
    non corrisponde al testo del suo chunk. Mai codifica."""
    cfg = impostazioni or Impostazioni()
    cartella = Path(cfg.cartella_dati)
    try:
        manifesto, _, chunks = _leggi(cartella, cfg)
    except _DatiNonValidi as e:
        raise ValueError(str(e)) from None
    percorso = file_vettori(cartella, manifesto.modello)
    if not percorso.is_file():
        raise ValueError(f"Manca il file dei vettori {percorso}.")
    voci = _leggi_cache(percorso)
    for c in chunks:
        if c.id not in voci:
            raise ValueError(f"Manca il vettore del chunk {c.id} in {percorso}.")
        if voci[c.id][0] != hash_testo(c.testo):
            raise ValueError(f"Il vettore del chunk {c.id} in {percorso} non corrisponde al suo testo (hash diverso).")
    client = apri_client(cfg.qdrant_percorso, cfg.qdrant_server or None)
    try:
        if IndiceQdrant(client, manifesto.collezione, chunks).valida():
            return "presente"
        IndiceQdrant.costruisci(client, manifesto.collezione, chunks, [voci[c.id][1] for c in chunks], None, ricrea=True)
        return "caricata"
    finally:
        client.close()

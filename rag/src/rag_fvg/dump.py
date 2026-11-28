"""Lettura e scaricamento del dump di Wikivoyage italiano."""
import bz2
import hashlib
import shutil
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Pagina:
    titolo: str
    testo: str
    redirect_a: str | None


def leggi_pagine(percorso: Path) -> Iterator[Pagina]:
    """Legge il dump .xml.bz2 in streaming e produce le pagine del namespace 0."""
    with bz2.open(percorso, "rb") as f:
        for _, el in ET.iterparse(f, events=("end",)):
            if not el.tag.endswith("}page") and el.tag != "page":
                continue
            if el.findtext("{*}ns") == "0":
                rev = el.find("{*}revision")
                testo = (rev.findtext("{*}text") if rev is not None else None) or ""
                red = el.find("{*}redirect")
                yield Pagina(
                    titolo=el.findtext("{*}title") or "",
                    testo=testo,
                    redirect_a=red.get("title") if red is not None else None,
                )
            el.clear()


def _sha256_file(percorso: Path) -> str:
    h = hashlib.sha256()
    with open(percorso, "rb") as f:
        for blocco in iter(lambda: f.read(1 << 20), b""):
            h.update(blocco)
    return h.hexdigest()


def scarica_dump(destinazione: Path, url: str, sha256: str) -> Path:
    """Scarica `url` in `destinazione` (anche file://) verificando lo sha256.

    Se il file esiste e il checksum torna non riscarica. Se dopo il download il
    checksum non torna, rimuove il file e solleva ValueError.
    """
    destinazione = Path(destinazione)
    if destinazione.exists() and _sha256_file(destinazione) == sha256:
        return destinazione
    destinazione.parent.mkdir(parents=True, exist_ok=True)
    parziale = destinazione.with_name(destinazione.name + ".parte")
    with urllib.request.urlopen(url) as risposta, open(parziale, "wb") as out:
        shutil.copyfileobj(risposta, out)
    trovato = _sha256_file(parziale)
    if trovato != sha256:
        parziale.unlink()
        raise ValueError(f"Checksum errato per {url}: atteso {sha256}, trovato {trovato}")
    parziale.replace(destinazione)
    return destinazione

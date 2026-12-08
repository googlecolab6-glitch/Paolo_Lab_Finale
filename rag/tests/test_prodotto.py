import dataclasses
import json
from pathlib import Path

import pytest
from conftest import DIM_FINTA, corpus_finto
from qdrant_client import QdrantClient

from rag_fvg.config import Impostazioni
from rag_fvg.embedding import EmbedderFinto
from rag_fvg.indice import IndiceQdrant
from rag_fvg.prodotto import COMANDO_INGESTION, Manifesto, MotoreMancante, crea_motore, scrivi_dati
from rag_fvg.ricerca import Motore


def test_scrivi_dati_tre_file(chunks_finti, tmp_path):
    scrivi_dati(tmp_path, corpus_finto(), chunks_finti, Manifesto("bge-m3", 250, 0.15, "fvg_bge-m3", "itwikivoyage-20261101", len(chunks_finti)))
    assert {p.name for p in tmp_path.iterdir()} == {"localita.json", "chunks.jsonl", "manifesto.json"}
    m = json.loads((tmp_path / "manifesto.json").read_text(encoding="utf-8"))
    assert m == {"modello": "bge-m3", "token": 250, "overlap": 0.15, "collezione": "fvg_bge-m3",
                 "dump": "itwikivoyage-20261101", "chunk": len(chunks_finti)}


class DatiEQdrant:
    """File di dati (9.1) e collezione Qdrant incorporata in `tmp_path`, coerenti fra loro; `guasta` li rompe in un modo."""

    def __init__(self, tmp_path: Path, chunks, vettori):
        self.dati, self.qdrant = tmp_path / "dati", tmp_path / "qdrant"
        self.impostazioni = Impostazioni(qdrant_percorso=self.qdrant, qdrant_server="", collezione="fvg", cartella_dati=self.dati,
                                         modello_embedding="bge-m3", token=250, overlap=0.15)
        scrivi_dati(self.dati, corpus_finto(), chunks, Manifesto("bge-m3", 250, 0.15, "fvg_bge-m3", "itwikivoyage-20261101", len(chunks)))
        client = QdrantClient(path=str(self.qdrant))
        IndiceQdrant.costruisci(client, "fvg_bge-m3", chunks, vettori, None)
        client.close()
        self._occupanti: list[QdrantClient] = []

    def _manifesto(self, **modifiche) -> None:
        percorso = self.dati / "manifesto.json"
        dati = json.loads(percorso.read_text(encoding="utf-8")) | modifiche
        percorso.write_text(json.dumps(dati), encoding="utf-8")

    def guasta(self, guasto: str) -> Impostazioni:
        i = self.impostazioni
        if guasto == "senza_file":
            for f in self.dati.iterdir():
                f.unlink()
        elif guasto == "chunks_vuoto":
            (self.dati / "chunks.jsonl").write_text("", encoding="utf-8")
        elif guasto == "localita_non_json":
            (self.dati / "localita.json").write_text("non e' json {", encoding="utf-8")
        elif guasto == "senza_manifesto":
            (self.dati / "manifesto.json").unlink()
        elif guasto == "senza_collezione":
            client = QdrantClient(path=str(self.qdrant))
            client.delete_collection("fvg_bge-m3")
            client.close()
        elif guasto == "collezione_diversa":
            return dataclasses.replace(i, collezione="altra")
        elif guasto == "modello_diverso":
            self._manifesto(modello="altro-modello")
        elif guasto == "token_diversi":
            return dataclasses.replace(i, token=350)
        else:
            raise ValueError(guasto)
        return i

    def impostazioni_con_qdrant_occupato(self) -> Impostazioni:
        self._occupanti.append(QdrantClient(path=str(self.qdrant)))  # un altro "processo" tiene aperta la cartella
        return self.impostazioni

    def chiudi(self) -> None:
        for c in self._occupanti:
            c.close()


@pytest.fixture
def dati_e_qdrant(tmp_path, chunks_finti, vettori_finti):
    d = DatiEQdrant(tmp_path, chunks_finti, vettori_finti)
    yield d
    d.chiudi()


def test_crea_motore_da_file(dati_e_qdrant):
    m = crea_motore(dati_e_qdrant.impostazioni, EmbedderFinto(dim=DIM_FINTA))
    assert isinstance(m, Motore) and m.cerca_luoghi("tempietto longobardo", localita="Cividale")["risultati"]
    m.indice.chiudi()


@pytest.mark.parametrize("guasto", ["senza_file", "chunks_vuoto", "localita_non_json", "senza_manifesto", "senza_collezione",
                                    "collezione_diversa", "modello_diverso", "token_diversi"])
def test_indice_mancante(dati_e_qdrant, guasto):
    m = crea_motore(dati_e_qdrant.guasta(guasto), EmbedderFinto(dim=DIM_FINTA))
    assert isinstance(m, MotoreMancante)
    r = m.cerca_luoghi("musei")
    assert r["errore"] == "indice_mancante" and COMANDO_INGESTION in r["messaggio"]
    # accetta gli stessi argomenti di `Motore.cerca_luoghi` e non solleva mai
    assert m.cerca_luoghi(query="x", localita="Udine", k=3, mese=5)["errore"] == "indice_mancante"


def test_modello_diverso_dice_cosa_non_torna(dati_e_qdrant):
    r = crea_motore(dati_e_qdrant.guasta("modello_diverso"), EmbedderFinto(dim=DIM_FINTA)).cerca_luoghi("musei")
    assert "bge-m3" in r["messaggio"] and "altro-modello" in r["messaggio"]


def test_qdrant_gia_aperto(dati_e_qdrant):  # Review Focus 4: un altro client tiene aperta la cartella
    r = crea_motore(dati_e_qdrant.impostazioni_con_qdrant_occupato(), EmbedderFinto(dim=DIM_FINTA)).cerca_luoghi("musei")
    assert r["errore"] == "indice_mancante" and "altro" in r["messaggio"]


def test_dopo_un_guasto_la_cartella_qdrant_non_resta_bloccata(dati_e_qdrant):
    crea_motore(dati_e_qdrant.guasta("token_diversi"), EmbedderFinto(dim=DIM_FINTA))
    crea_motore(dati_e_qdrant.guasta("chunks_vuoto"), EmbedderFinto(dim=DIM_FINTA))
    QdrantClient(path=str(dati_e_qdrant.qdrant)).close()  # se fosse rimasta aperta, qui solleverebbe

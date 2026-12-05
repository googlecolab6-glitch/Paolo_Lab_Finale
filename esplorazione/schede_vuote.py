"""Schede che nel testo hanno solo il nome: quante sono, quali nomi si ripetono, quali campi hanno comunque."""
import pickle
import sys
from collections import Counter
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "rag" / "src"))
sys.stdout.reconfigure(encoding="utf-8")
dati = pickle.load(open(RADICE / "data/interim/chunk_base.pkl", "rb"))
chunks = dati if isinstance(dati, list) else next(v for v in dati.values() if isinstance(v, list))
solo = [c for c in chunks if c.tipo == "scheda" and c.testo.split("\n", 1)[-1].strip() == (c.nome or "").strip()]
print(len(chunks), "chunk;", len(solo), "schede con solo il nome")
print(Counter(c.nome for c in solo).most_common(25))
print(Counter(c.sezione for c in solo).most_common())
for c in chunks:
    if (c.nome or "").lower().startswith("farmaci"):
        print(c.id, "|", c.nome, "|", c.testo.split("\n", 1)[-1][:100].replace("\n", " / "), "|", c.info, c.sottosezione, c.lat)

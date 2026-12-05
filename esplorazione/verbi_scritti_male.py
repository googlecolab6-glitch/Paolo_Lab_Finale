"""Verbi e parole comuni scritti male: non devono diventare localita' (diagnosi, 2026-12-05).
Uso: .venv/Scripts/python esplorazione/verbi_scritti_male.py"""
import sys
from pathlib import Path
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")
from cache_corpus import corpus_e_chunk
from rag_fvg.domanda import Correttore, analizza_domanda
corpus, chunks = corpus_e_chunk()
corr = Correttore(c.testo for c in chunks)
DOMANDE = """dove magno tanto
dove magno a Udine
dove mangio a Udine
dove manggio
dove mangare bene
dove dormie stanotte
dove dormo a Trieste
dove alloggo
voglio visitare un castello
vorei visitare un castello
posso parchegiare gratis
dove parcheggo
cosa vedre a Gorizia
cosa vedere ad Aquileia
dove compro il formaggio
dove compero il prosciutto
voglio nuotare al lago
dove posso andre in bici
dove si mangai il frico
voglio cenare stasera
dove pranzo domani
dove faccio colazione
quanto costa entrare
dove bevo un caffè
c'è da camminare tanto
devo prenotare
posso portare il cane
come ci arivo
dove scio a dicembre
voglio sciare a Sappada
ando a vedere il castello
vado a mangiare a Cividale
vado a Cividale
vado a Cividal
andiamo a Venzone
voglio andare a Bibione
mi porti a Maniago""".splitlines()
for q in DOMANDE:
    a = analizza_domanda(q, corpus, corr)
    print(f"{q:<34} loc={a.localita} citate={a.citate} esterna={a.esterna} corretto='{a.corretto}'")

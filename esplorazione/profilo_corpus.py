"""Profilo di costruisci_corpus e lettura di verbi scritti male (diagnosi, 2026-12-05)."""
import cProfile, pstats, sys
from pathlib import Path
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")
from misure_pipeline import DUMP
from rag_fvg.corpus import costruisci_corpus
from rag_fvg.dump import leggi_pagine
pagine = list(leggi_pagine(DUMP))
pr = cProfile.Profile(); pr.enable(); corpus = costruisci_corpus(pagine); pr.disable()
pstats.Stats(pr).sort_stats("cumulative").print_stats(25)

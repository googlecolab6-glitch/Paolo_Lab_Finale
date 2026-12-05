"""Template di primo livello che la pulizia elimina ancora: conteggio per nome ed esempi (solo corpus)."""
import sys
from collections import defaultdict
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "rag" / "src"))
sys.stdout.reconfigure(encoding="utf-8")
from rag_fvg.corpus import costruisci_corpus  # noqa: E402
from rag_fvg.dump import leggi_pagine  # noqa: E402
from rag_fvg.wikitext import (  # noqa: E402
    _COMMENTI, TIPI_SCHEDA, _campi_template, _template_primo_livello, _testo_template)

corpus = costruisci_corpus(list(leggi_pagine(RADICE / "data/raw/itwikivoyage-20261101-pages-articles.xml.bz2")))
persi = defaultdict(list)
for titolo, p in corpus.pagine.items():
    t = _COMMENTI.sub("", p.testo)
    for a, b in _template_primo_livello(t):
        nome = _campi_template(t[a:b])[0].lower()
        if nome not in TIPI_SCHEDA and not _testo_template(t[a:b]):
            persi[nome].append((titolo, t[a:b]))
for nome, v in sorted(persi.items(), key=lambda x: -len(x[1])):
    print(f"\n#### {nome}: {len(v)}, caratteri {sum(len(x) for _, x in v)}")
    for titolo, x in v[:2]:
        print(f"[{titolo}] {x[:500]}")

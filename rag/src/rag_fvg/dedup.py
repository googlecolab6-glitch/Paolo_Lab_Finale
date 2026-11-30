"""Dedup delle schede copiate in piu' pagine (spec 5.3).

Stessa scheda = nome normalizzato uguale e coordinate proprie entro `SOGLIA_KM`. Il raggruppamento usa la prima
copia come ancora (ordine di input): una copia entra in un gruppo solo se dista al massimo la soglia dall'ancora,
non da un'altra copia (niente catene: 0,08 + 0,08 km non diventano un gruppo largo 0,16 km).
Senza coordinate proprie (assenti, o approssimative = prese dalla pagina) si fonde solo nella stessa localita'.
Copia tenuta: la localita' con le coordinate di pagina piu' vicine alla scheda; a parita' la prima. Resta al
suo posto nella lista; le altre copie spariscono e le loro localita' vanno in `citata_in`.
"""
from collections import defaultdict
from dataclasses import replace

from rag_fvg.chunking import Chunk, assegna_id
from rag_fvg.corpus import Corpus, normalizza
from rag_fvg.geo import distanza_km

SOGLIA_KM = 0.1


def _proprie(c: Chunk) -> bool:
    return not c.coordinate_approssimative and c.lat is not None and c.lon is not None


def _gruppi(copie: list[int], chunks: list[Chunk]) -> list[list[int]]:
    """Indici raggruppati: con coordinate proprie per ancora (la prima copia), le altre per localita'."""
    gruppi: list[list[int]] = []
    ancore: list[Chunk] = []  # una per gruppo con coordinate proprie
    gruppi_con_coord: list[list[int]] = []
    per_localita: dict[str, list[int]] = {}
    for i in copie:
        c = chunks[i]
        if _proprie(c):
            for g, a in zip(gruppi_con_coord, ancore):
                if distanza_km((a.lat, a.lon), (c.lat, c.lon)) <= SOGLIA_KM:
                    g.append(i)
                    break
            else:
                g = [i]
                gruppi_con_coord.append(g)
                ancore.append(c)
                gruppi.append(g)
        elif c.localita in per_localita:
            per_localita[c.localita].append(i)
        else:
            per_localita[c.localita] = [i]
            gruppi.append(per_localita[c.localita])
    return gruppi


def _distanza_pagina(c: Chunk, corpus: Corpus) -> float:
    loc = corpus.localita.get(c.localita)
    if loc is None or loc.lat is None or loc.lon is None or not _proprie(c):
        return float("inf")
    return distanza_km((loc.lat, loc.lon), (c.lat, c.lon))


def deduplica(chunks: list[Chunk], corpus: Corpus) -> list[Chunk]:
    """Una scheda per (nome, posto), con le altre pagine in `citata_in`. Ordine relativo e chunk non-scheda invariati."""
    per_nome: dict[str, list[int]] = defaultdict(list)
    for i, c in enumerate(chunks):
        if c.tipo == "scheda" and c.nome and normalizza(c.nome):
            per_nome[normalizza(c.nome)].append(i)
    sostituti: dict[int, Chunk] = {}
    scartati: set[int] = set()
    for copie in per_nome.values():
        if len(copie) < 2:
            continue
        for g in _gruppi(copie, chunks):
            if len(g) < 2:
                continue
            tenuta = min(g, key=lambda i: (_distanza_pagina(chunks[i], corpus), i))  # parita': la prima
            base = chunks[tenuta]
            info = dict(base.info)
            for i in g:
                for k, v in chunks[i].info.items():
                    info.setdefault(k, v)
            altre = {chunks[i].localita for i in g} - {base.localita}
            sostituti[tenuta] = replace(base, info=info, citata_in=sorted(set(base.citata_in) | altre))
            scartati.update(i for i in g if i != tenuta)
    risultato = [sostituti.get(i, c) for i, c in enumerate(chunks) if i not in scartati]
    return assegna_id(risultato)

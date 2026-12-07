"""Crea rag/dati/luoghi_esterni.txt.gz: i luoghi che un utente puo' nominare ma che non hanno una pagina nel nostro corpus.

Sono le pagine geografiche di tutto il dump di Wikivoyage (template Quickbar), i loro redirect, i comuni del FVG senza pagina e i
luoghi oltre confine di rag/dati/luoghi_confine.txt (senza pagina nel dump: Bovec, Plezzo).
Servono a rispondere "Bibione non e' coperta" invece di mostrare altre citta'. Scrive anche rag/dati/aree_esterne.txt.gz: quelli fra
questi nomi che sono Stati o regioni (template QuickbarCountry o QuickbarRegion, e i loro redirect), per "in Grecia ad Arta". Si tolgono i nomi di una parola usati soprattutto in
minuscolo ("amaro", "mare"): sono parole comuni. Uso: python esplorazione/crea_luoghi.py
"""
import gzip
import re
import sys
from collections import Counter
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "rag" / "src"))
from rag_fvg.config import NOME_DUMP  # noqa: E402
from rag_fvg.corpus import _PARENTESI_FINALE, costruisci_corpus, normalizza  # noqa: E402
from rag_fvg.dump import leggi_pagine  # noqa: E402
from rag_fvg.geo import carica_comuni  # noqa: E402
from rag_fvg.wikitext import tipo_quickbar  # noqa: E402

# Contengono il FVG: "la grotta piu' grande d'Europa", "in Italia" non chiedono un luogo fuori dalla guida.
CONTENITORI = {"italia", "europa", "italia nordorientale", "italia settentrionale", "mondo", "alpi", "adriatico", "mare adriatico", "madonna",
               "carso", "dolomiti", "alpi carniche", "alpi giulie"}
USATI = {"cortina", "villaco"}  # nomi usati qui che nel dump non sono titoli ne' redirect univoci
# Luoghi oltre confine senza pagina nel dump ("Bovec", "Plezzo"): lista scritta a mano e approvata, in rag/dati/luoghi_confine.txt
CONFINE = {normalizza(r.strip()) for r in (RADICE / "rag" / "dati" / "luoghi_confine.txt").read_text(encoding="utf-8").splitlines()
           if r.strip() and not r.startswith("#")}
PAROLA = re.compile(r"(?<![\w/.=|-])[A-Za-zÀ-ü][a-zà-ü]+(?![\w/=|])")

pagine = list(leggi_pagine(RADICE / "data" / "raw" / NOME_DUMP))
corpus = costruisci_corpus(pagine)
geografiche = {p.titolo for p in pagine if p.redirect_a is None and (tipo_quickbar(p.testo) or "") not in ("", "quickbaritinerary")}
titoli = geografiche | {p.titolo for p in pagine if p.redirect_a in geografiche}
# Stati e regioni (QuickbarCountry, QuickbarRegion) e i loro redirect: "vorrei andare in Grecia ad Arta" non e' Arta Terme
aree = {p.titolo for p in pagine if p.redirect_a is None and tipo_quickbar(p.testo) in ("quickbarcountry", "quickbarregion")}
titoli_aree = aree | {p.titolo for p in pagine if p.redirect_a in aree}
minuscole, maiuscole = Counter(), Counter()
for p in pagine:
    for w in PAROLA.findall(p.testo) if p.redirect_a is None else ():
        (maiuscole if w[0].isupper() else minuscole)[normalizza(w)] += 1
nomi = {_PARENTESI_FINALE.sub("", normalizza(t)) for t in titoli} | set(carica_comuni())
nostri = {**corpus.alias, **corpus._canonici}
# "Cortina" per "Cortina d'Ampezzo": solo se e' l'unico nome che inizia cosi' e la parola e' quasi sempre maiuscola ("riva", no)
prime = Counter(n.split()[0] for n in nomi if " " in n)
brevi = {m.group(1) for n in nomi if (m := re.match(r"(\w{5,}) (?:d'|di |del |della |dei |degli |delle |dell'|in |sul )", n))
         and prime[m.group(1)] == 1 and maiuscole[m.group(1)] > 20 * minuscole[m.group(1)]
         and not any(x.startswith(m.group(1) + " ") for x in nostri)}
nomi |= brevi | USATI
comuni = {n for n in nomi if " " not in n and minuscole[n] > maiuscole[n]}
nomi = sorted(n for n in (nomi - comuni - CONTENITORI) | CONFINE if len(n) >= 4 and n not in nostri and not any(c in n for c in ":/"))
uscita = RADICE / "rag" / "dati" / "luoghi_esterni.txt.gz"
with open(uscita, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as z:  # mtime fisso: file identico a ogni giro
    z.write("\n".join(nomi).encode("utf-8"))
nomi_aree = sorted(set(nomi) & {_PARENTESI_FINALE.sub("", normalizza(t)) for t in titoli_aree})
uscita_aree = RADICE / "rag" / "dati" / "aree_esterne.txt.gz"
with open(uscita_aree, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as z:
    z.write("\n".join(nomi_aree).encode("utf-8"))
print(len(nomi_aree), "Stati e regioni esterni (aree_esterne.txt.gz)")
print(len(nomi), "luoghi,", uscita.stat().st_size // 1024, "KB; parole comuni tolte:", len(comuni), sorted(comuni)[:80])
print(len(brevi), "nomi brevi:", sorted(brevi)[:120])
print({n: n in nomi for n in "bibione|lubiana|tarcento|cormons|cortina|cortina d'ampezzo|venezia|slovenia|veneto|austria|montagna|mare|treno|bici|centro|natale|udine|grado|amaro|friuli|villaco|carinzia|pace|sole".split("|")})

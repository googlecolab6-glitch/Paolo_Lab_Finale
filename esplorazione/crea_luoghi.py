"""Crea rag/dati/luoghi_esterni.txt.gz: i luoghi che un utente puo' nominare ma che non hanno una pagina nel nostro corpus.

Sono le pagine geografiche di tutto il dump di Wikivoyage (template Quickbar), i loro redirect, i comuni del FVG senza pagina e i
luoghi oltre confine di rag/dati/luoghi_confine.txt (senza pagina nel dump: Bovec, Plezzo).
Servono a rispondere "Bibione non e' coperta" invece di mostrare altre citta'. Scrive anche rag/dati/aree_esterne.txt.gz: quelli fra
questi nomi che sono Stati o regioni (template QuickbarCountry o QuickbarRegion, e i loro redirect), per "in Grecia ad Arta", e
rag/dati/contenitori_esterni.txt.gz: per ogni luogo esterno, gli Stati e le regioni che contengono un luogo con quel nome (campi Stato,
Stato federato, Regione e Territorio del riquadro, risaliti fino in cima, e righe delle pagine di disambiguazione): "in Grecia ad Arta"
deve parlare di un'Arta che sta davvero in Grecia. Si tolgono i nomi di una parola usati soprattutto in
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
from rag_fvg.wikitext import _COMMENTI, _campi_template, _template_primo_livello, tipo_quickbar  # noqa: E402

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

# Dove sta ogni luogo esterno. I campi del riquadro portano alla pagina che lo contiene ("Arta (Grecia)": Regione = [[Epiro]],
# Stato = [[Grecia]]) e si risale fino in cima. Le disambigue aggiungono gli omonimi senza pagina: nella riga
# "* '''Arta''', nome greco di [[Narta]], villaggio nel comune di [[Valona]]" contano i link dopo il nome in grassetto.
# Un luogo vale anche per il nome breve con cui comincia ("San Vito di Cadore" e' anche "San Vito", "Ronchi Valsugana" anche
# "Ronchi"), e un redirect vale quanto la pagina a cui porta ("Aquila" -> L'Aquila).
per_titolo = {p.titolo: p for p in pagine}
LINK = re.compile(r"\[\[([^\]|#]+)(?:\|([^\]]*))?\]\]")
CAMPI_CONTENITORE = ("stato", "stato federato", "regione", "territorio")
redirect_verso: dict[str, set[str]] = {}
for p in pagine:
    if p.redirect_a:
        redirect_verso.setdefault(p.redirect_a, set()).add(p.titolo)


def destinazione(titolo):
    """Titolo della pagina dopo i redirect ("Carinzia" -> pagina vera)."""
    titolo = titolo.replace("_", " ").strip()
    titolo = titolo[:1].upper() + titolo[1:]
    for _ in range(3):
        p = per_titolo.get(titolo)
        if not (p and p.redirect_a):
            break
        titolo = p.redirect_a
    return titolo


def genitori(titolo):
    """Le pagine nominate nei campi Stato, Stato federato, Regione e Territorio del riquadro."""
    p = per_titolo.get(titolo)
    if not p or p.redirect_a:
        return set()
    testo = _COMMENTI.sub("", p.testo)
    for a, b in _template_primo_livello(testo):
        nome, campi = _campi_template(testo[a:b])
        if nome.strip().lower().startswith("quickbar"):
            return {destinazione(m.group(1)) for c in CAMPI_CONTENITORE for m in LINK.finditer(campi.get(c, ""))}
    return set()


def risali(titoli):
    visti, da_fare = set(), list(titoli)
    while da_fare:
        t = da_fare.pop()
        if t not in visti:
            visti.add(t)
            da_fare.extend(genitori(t))
    return visti


insieme_aree, insieme_nomi = set(nomi_aree), set(nomi)


def aree_di(titoli):
    """I nomi (titolo e redirect) delle pagine che sono Stati o regioni esterni."""
    return {n for t in titoli for x in {t} | redirect_verso.get(t, set())
            if (n := _PARENTESI_FINALE.sub("", normalizza(x))) in insieme_aree}


contenitori: dict[str, set[str]] = {}


def aggiungi(nome, aree):
    """Le aree valgono per il nome e per ogni nome breve con cui comincia ("san vito di cadore": anche "san vito")."""
    parole = nome.split()
    for k in range(1, len(parole) + 1):
        breve = " ".join(parole[:k])
        if breve in insieme_nomi:
            contenitori.setdefault(breve, set()).update(aree)


for p in pagine:
    if p.redirect_a is not None:
        if p.redirect_a in geografiche:  # "Aquila" -> L'Aquila
            aggiungi(_PARENTESI_FINALE.sub("", normalizza(p.titolo)), aree_di(risali(genitori(p.redirect_a))))
        continue
    if p.titolo in geografiche:
        aggiungi(_PARENTESI_FINALE.sub("", normalizza(p.titolo)), aree_di(risali(genitori(p.titolo))))
    if "{{disambigua" in p.testo.lower():
        for riga in re.findall(r"^\*+\s*(.*)$", p.testo, re.M):
            grassetto = re.match(r"'''(.*?)'''(?!')", riga)
            if not grassetto:
                continue
            link = LINK.search(grassetto.group(1))
            nome = _PARENTESI_FINALE.sub("", normalizza((link.group(2) or link.group(1)) if link else grassetto.group(1).strip("'")))
            sopra = {destinazione(m.group(1)) for m in LINK.finditer(riga[grassetto.end():])}
            if link:
                sopra |= genitori(destinazione(link.group(1)))
            aggiungi(nome, aree_di(risali(sopra)))
righe = sorted(n + "\t" + "|".join(sorted(c)) for n, c in contenitori.items() if c and n in insieme_nomi)
uscita_contenitori = RADICE / "rag" / "dati" / "contenitori_esterni.txt.gz"
with open(uscita_contenitori, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as z:
    z.write("\n".join(righe).encode("utf-8"))
print(len(righe), "luoghi esterni con Stato o regione,", uscita_contenitori.stat().st_size // 1024, "KB (contenitori_esterni.txt.gz)")
print(len(nomi), "luoghi,", uscita.stat().st_size // 1024, "KB; parole comuni tolte:", len(comuni), sorted(comuni)[:80])
print(len(brevi), "nomi brevi:", sorted(brevi)[:120])
print({n: n in nomi for n in "bibione|lubiana|tarcento|cormons|cortina|cortina d'ampezzo|venezia|slovenia|veneto|austria|montagna|mare|treno|bici|centro|natale|udine|grado|amaro|friuli|villaco|carinzia|pace|sole".split("|")})

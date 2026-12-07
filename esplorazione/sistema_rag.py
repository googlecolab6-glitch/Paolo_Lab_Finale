"""Prova a mano di `cerca_luoghi` (rag_fvg.ricerca.Motore) con l'indice Qdrant incorporato (data/rag/qdrant/), senza LLM.

Uso, dalla cartella del progetto:
    .venv/Scripts/python esplorazione/sistema_rag.py                  # scrivi tu le domande ("esci" o Ctrl+C per uscire)
    .venv/Scripts/python esplorazione/sistema_rag.py --bozza          # prova valutazione/domande_bozza_2.yaml
    .venv/Scripts/python esplorazione/sistema_rag.py --conversazioni  # prova valutazione/conversazioni.yaml
    .venv/Scripts/python esplorazione/sistema_rag.py --bozza3         # domande_bozza_3.yaml e conversazioni_3.yaml insieme (o --bozza4)
    .venv/Scripts/python esplorazione/sistema_rag.py --scheda 5       # prova veloce: valutazione/scheda_5.yaml, una riga per domanda
                                                                       # (due letture: k = 5 e k automatico)

Per cercare in una sola localita': "cosa vedere @Gorizia". Il filtro comprende i quartieri (Trieste -> Centro...).
Un solo processo alla volta puo' aprire Qdrant incorporato: chiudere le misure prima della prova (e viceversa).
Guida alla prova: valutazione/prova_a_mano.md. Ogni domanda e' una ricerca a se': non c'e' memoria dei turni precedenti.
"""
import atexit
import os
import sys
from pathlib import Path

os.environ.setdefault("RAG_CARTELLA_MODELLI", r"C:\Users\EliaMezzasalma\modelli_hf")
RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "valutazione"))
sys.stdout.reconfigure(encoding="utf-8")

import numpy as np  # noqa: E402
import yaml  # noqa: E402
from misure_embedding import CARTELLA_CACHE  # noqa: E402
from cache_corpus import corpus_e_chunk  # noqa: E402
from misure_pipeline import BASE, chunk_corrispondenti, indice_per_localita  # noqa: E402
from misure_ricerca import indice_qdrant  # noqa: E402

from rag_fvg.config import Impostazioni  # noqa: E402
from rag_fvg.embedding import codifica_con_cache, crea_embedder  # noqa: E402
from rag_fvg.ricerca import Motore  # noqa: E402

BOZZA = RADICE / "valutazione" / "domande_bozza_2.yaml"
REPORT = RADICE / "valutazione" / "risultati" / "prova_bozza_2.md"
CONVERSAZIONI = RADICE / "valutazione" / "conversazioni.yaml"
REPORT_CONVERSAZIONI = RADICE / "valutazione" / "risultati" / "prova_conversazioni.md"
SERIE = next((n for n in "34" if f"--bozza{n}" in sys.argv), None)
if SERIE:
    BOZZA, REPORT = BOZZA.with_name(f"domande_bozza_{SERIE}.yaml"), REPORT.with_name(f"prova_bozza_{SERIE}.md")
    CONVERSAZIONI = CONVERSAZIONI.with_name(f"conversazioni_{SERIE}.yaml")
    REPORT_CONVERSAZIONI = REPORT_CONVERSAZIONI.with_name(f"prova_conversazioni_{SERIE}.md")
ISTRUZIONI = """
Scrivi una domanda e premi Invio. Puoi scrivere la località nella frase o in fondo con la chiocciola:
  cosa vedere a Maniago      parcheggio gratis @Gorizia      (accetta errori di battitura)
  Per uscire: scrivi esci, oppure premi Ctrl+C
Ogni domanda è una ricerca a sé: il RAG non ricorda quelle precedenti (lo farà l'agente)."""

print("Carico corpus, vettori e modello...", file=sys.stderr)
corpus, chunks = corpus_e_chunk(*BASE)  # dalla cache su disco: il dump si rilegge solo se cambia il codice
emb = crea_embedder("bge-m3", Impostazioni().cartella_modelli)
try:
    motore = Motore(indice_qdrant(chunks, codifica_con_cache(emb, [(c.id, c.testo) for c in chunks], CARTELLA_CACHE)), corpus, emb)
except RuntimeError as e:  # Qdrant incorporato gia' aperto da un altro processo: il messaggio dice cosa fare
    sys.exit(str(e))
atexit.register(motore.indice.chiudi)  # chiuso per tempo: alla fine dell'interprete qdrant_client stampa un errore
POS = {c.id: n for n, c in enumerate(chunks)}


def cerca(domanda: str, filtri: dict) -> list[tuple[int, float]]:
    """(indice del passaggio, punteggio) dei risultati mostrati; i doppioni nascosti seguono quello tenuto."""
    risultati, _ = motore.cerca(domanda, filtri.get("localita"), filtri.get("sezione"), mese=filtri.get("mese"), k=5)
    return [(POS[r.chunk.id], r.punteggio) for r in risultati]


def separa(testo: str) -> tuple[str, str]:
    """ "parcheggio gratis @Gorizia" -> ("parcheggio gratis", "Gorizia"); senza @ la localita' e' vuota."""
    domanda, _, loc = testo.partition("@")
    return domanda.strip(), loc.strip()


def riga(i: int, p: float) -> str:
    c = chunks[i]
    corpo = " ".join(c.testo.split("\n", 1)[-1].split())
    return f"{p:.3f}  {c.localita} › {c.sezione}: {corpo[:170]}"


def fmt(x) -> str:
    return "–" if x is None else (f"{x:.3f}" if isinstance(x, float) else str(x))


def prova_bozza() -> None:
    indice = indice_per_localita(chunks)
    pos = {c.id: n for n, c in enumerate(chunks)}
    righe, dettagli = [], []
    for q in yaml.safe_load(BOZZA.read_text(encoding="utf-8")):
        insiemi = [{pos[c.id] for c in chunk_corrispondenti(indice, a)} for a in q["attesi"]]
        if any(not s for s in insiemi):
            print(f"ATTENZIONE {q['id']}: passaggio atteso inesistente", file=sys.stderr)
        buoni = set().union(*insiemi)
        domanda, scritta = separa(q["domanda"])
        loc = scritta or q["filtri"].get("localita")
        risolta = corpus.risolvi(loc) if loc else None
        if scritta and risolta != corpus.risolvi(q["filtri"]["localita"]):
            print(f"ATTENZIONE {q['id']}: @{scritta} porta a {risolta}", file=sys.stderr)
        dettagli.append(f"\n### {q['id']} — {q['domanda']}\n\nAtteso: {q.get('risposta', q['esito'])}")
        esiti = []
        for nome, f in (("senza filtri", {}), (f"filtri {q['filtri']}", {**q["filtri"], "localita": risolta})):
            if nome != "senza filtri" and loc and not risolta:
                esiti.append((None, None))
                dettagli.append(f"\n**{nome}**: località non coperta")
                continue
            r = cerca(domanda, f)
            rango = next((n for n, (i, _) in enumerate(r, 1) if i in buoni), None)
            esiti.append((rango, r[0][1] if r else None))
            if nome == "senza filtri" or q["filtri"]:
                dettagli.append(f"\n**{nome}** (posizione del passaggio atteso: {fmt(rango)})\n")
                dettagli += [f"{n}. {riga(i, p)}" for n, (i, p) in enumerate(r[:5], 1)]
        righe.append((q, esiti))
    out = [f"# Prova di {BOZZA.name} (`Motore` di rag_fvg.ricerca, indice Qdrant)", "",
           "Posizione = rango del primo passaggio atteso fra i risultati mostrati (al massimo 5; \"–\" = assente o nessun risultato).", "",
           "| id | domanda | pos. senza filtri | pos. con filtri | punt. senza | punt. con |", "|---|---|---|---|---|---|"]
    out += [f"| {q['id']} | {q['domanda'][:80]} | {fmt(a[0])} | {fmt(b[0])} | {fmt(a[1])} | {fmt(b[1])} |"
            for q, (a, b) in righe]
    negative = [e for q, e in righe if not q["attesi"]]
    con_attesi = [e for q, e in righe if q["attesi"]]
    for n, nome in enumerate(("senza filtri", "con filtri")):
        conta = [sum(bool(e[n][0] and e[n][0] <= k) for e in con_attesi) for k in (1, 5, 10)]
        out.append(f"\n{nome}: primo {conta[0]}, nei primi 5 {conta[1]}, nei primi 10 {conta[2]}, su {len(con_attesi)}")
    out.append(f"\nsenza risposta, nessun passaggio mostrato: {sum(a[1] is None for a, _ in negative)} senza filtri, "
               f"{sum(b[1] is None for _, b in negative)} con filtri, su {len(negative)}")
    print("\n".join(out))
    REPORT.write_text("\n".join(out + ["\n## Primi 5 risultati per domanda"] + dettagli) + "\n", encoding="utf-8")


def prova_conversazioni() -> None:
    """Ogni turno due volte: come lo scrive l'utente e riscritto in forma autonoma (il compito dell'agente)."""
    indice = indice_per_localita(chunks)
    pos = {c.id: n for n, c in enumerate(chunks)}
    tabella, dettagli, dipendenti, autonomi = [], [], [], []
    for conv in yaml.safe_load(CONVERSAZIONI.read_text(encoding="utf-8")):
        dettagli.append(f"\n### {conv['id']} — {conv['titolo']} ({len(conv['turni'])} turni)")
        for n, t in enumerate(conv["turni"], 1):
            insiemi = [{pos[c.id] for c in chunk_corrispondenti(indice, a)} for a in t["attesi"]]
            if any(not s for s in insiemi):
                print(f"ATTENZIONE {conv['id']}.{n}: passaggio atteso inesistente", file=sys.stderr)
            buoni = set().union(*insiemi)
            dettagli.append(f"\n**Turno {n}.** Atteso: {t['risposta']}")
            celle, ranghi = [], []
            for nome, testo in (("scritta", t["utente"]), ("riscritta", t.get("riscritta"))):
                if testo is None:
                    celle.append("=")
                    continue
                domanda, loc = separa(testo)
                risolta = corpus.risolvi(loc) if loc else None
                dettagli.append(f"\n{nome}: `{testo}`\n")
                if loc and not risolta:
                    celle.append("non coperta")
                    dettagli.append("località non coperta")
                    continue
                r = cerca(domanda, {"localita": risolta})
                ranghi.append(next((k for k, (i, _) in enumerate(r, 1) if i in buoni), None))
                celle.append(fmt(ranghi[-1]))
                dettagli += [f"{k}. {riga(i, p)}" for k, (i, p) in enumerate(r[:5], 1)]
            if t["attesi"]:
                (dipendenti if "riscritta" in t else autonomi).append(ranghi)
            tabella.append(f"| {conv['id']}.{n} | {t['utente']} | {celle[0]} | {t.get('riscritta', '=')} | {celle[1]} |")
    entro5 = lambda v: sum(bool(x and x <= 5) for x in v)
    out = [f"# Prova di {CONVERSAZIONI.name} (`Motore` di rag_fvg.ricerca, indice Qdrant)", "",
           "Posizione = rango del primo passaggio atteso. \"=\": la domanda è già autonoma. \"–\": nessun passaggio atteso.", "",
           "| turno | scritta dall'utente | pos. | riscritta con il contesto | pos. |", "|---|---|---|---|---|", *tabella, "",
           f"Turni autonomi, atteso nei primi 5: {entro5(r[0] for r in autonomi)} su {len(autonomi)}", "",
           f"Turni che dipendono dal contesto, atteso nei primi 5: scritti dall'utente {entro5(r[0] for r in dipendenti)}, "
           f"riscritti {entro5(r[1] for r in dipendenti)}, su {len(dipendenti)}"]
    print("\n".join(out))
    REPORT_CONVERSAZIONI.write_text("\n".join(out + ["\n## Primi 5 risultati per turno"] + dettagli) + "\n", encoding="utf-8")


def mostra(r: dict) -> None:
    if "errore" in r:
        print(f"[{r['errore']}] {r['messaggio']}")
        return
    for n, x in enumerate(r["risultati"], 1):
        testo = " ".join(x["testo"].split("\n", 1)[-1].split())
        print(f"{n}. {x['punteggio']:.3f}  {x['testo'].splitlines()[0]}: {testo}")
        print(f"   fonte: {x['fonte']}, {x['url']}")


def interattivo() -> None:
    print(ISTRUZIONI)
    try:
        while (testo := input("\nDomanda> ").strip()).lower() != "esci":
            domanda, loc = separa(testo)
            if not domanda:
                print("Scrivi una domanda, oppure esci per uscire.")
                continue
            mostra(motore.cerca_luoghi(domanda, localita=loc or None))  # k automatico (1 o 3), come per l'agente
    except (KeyboardInterrupt, EOFError):
        print()
    print("Ciao!")


def scheda(numero: str) -> None:
    """Prova veloce: ogni domanda passa dal tool vero (`cerca_luoghi`, senza filtri) e diventa una riga sola, con due letture
    (spec §13.6): k = 5 fisso (confronto con le prove di prima) e k automatico (1 o 3, il comportamento nuovo).

    k = 5: ✓ = la risposta attesa e' al primo posto (o l'errore atteso, per le domande senza risposta); ~ = c'e' ma non e'
    prima; ✗ = manca. k automatico: ✓ = la risposta attesa e' fra i risultati mostrati (con k = 1: e' il primo), ✗ = no.
    Si guardano solo le righe ~ e ✗; scrivendo il numero si vedono i passaggi interi."""
    file = RADICE / "valutazione" / f"scheda_{numero}.yaml"
    indice = indice_per_localita(chunks)
    voci, righe = yaml.safe_load(file.read_text(encoding="utf-8")), []
    primo = presente = auto_ok = errori_ok = con_risposta = senza = 0
    for n, q in enumerate(voci, 1):
        r = motore.cerca_luoghi(q["domanda"], k=5)
        if q["esito"] != "risultati":
            senza += 1
            ok = r.get("errore") == q["esito"]
            errori_ok += ok
            visto = f"[{r['errore']}]" if "errore" in r else f"{len(r['risultati'])} risultati: {r['risultati'][0]['nome'] or r['risultati'][0]['sezione']}"
            righe.append((n, "✓" if ok else "✗", "", "", q, visto))
            continue
        con_risposta += 1
        buoni = {c.id for a in q["attesi"] for c in chunk_corrispondenti(indice, a)}
        if not buoni:
            print(f"ATTENZIONE {n}: passaggio atteso inesistente nel corpus", file=sys.stderr)
        risultati, _ = motore.cerca(q["domanda"], k=5)
        rango = next((k for k, x in enumerate(risultati, 1) if {x.chunk.id, *x.doppioni} & buoni), None)
        primo += rango == 1
        presente += rango is not None
        mostrati, analisi = motore.cerca(q["domanda"])  # k automatico
        trovato = any({x.chunk.id, *x.doppioni} & buoni for x in mostrati)
        auto_ok += trovato
        segno = "✓" if rango == 1 else ("~" if rango else "✗")
        auto = f"{'✓' if trovato else '✗'} k={analisi.quanti}"
        c = risultati[0].chunk if risultati else None
        visto = f"{c.localita} › {c.nome or c.sezione}" if c else f"[{r.get('errore')}]"
        righe.append((n, segno, f"{rango}°" if rango else "", auto, q, visto))
    out = [f"# Scheda {numero}: esito automatico", "",
           "Due letture. **k = 5:** ✓ = risposta attesa al primo posto (o errore atteso); ~ = presente ma non prima; ✗ = assente. "
           "**k automatico** (1 o 3, deciso dalla domanda): ✓ = risposta attesa fra i risultati mostrati (con k = 1: è il primo).", "",
           "| # | k=5 | pos. | k automatico | domanda | atteso | primo risultato |", "|---|---|---|---|---|---|---|"]
    out += [f"| {n} | {segno} | {pos} | {auto} | {q['domanda']} | {q['risposta']} | {visto} |" for n, segno, pos, auto, q, visto in righe]
    out += ["", f"Con risposta, k = 5: **primo posto {primo}/{con_risposta}**, nei risultati {presente}/{con_risposta}. "
                f"k automatico: **atteso fra i mostrati {auto_ok}/{con_risposta}**. Senza risposta: errore giusto {errori_ok}/{senza}."]
    (RADICE / "valutazione" / "risultati" / f"scheda_{numero}.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"\nScheda {numero} ({len(voci)} domande). k = 5: ✓ primo posto, ~ presente ma non primo, ✗ assente; "
          "k automatico: ✓ atteso fra i mostrati\n")
    for n, segno, pos, auto, q, visto in righe:
        print(f"{n:>3} {segno} {pos:<3} {auto:<7} {q['domanda'][:55]:<55} → {visto[:60]}")
        if segno != "✓" or auto.startswith("✗"):
            print(f"          atteso: {q['risposta']}")
    print(f"\nk = 5: primo posto {primo}/{con_risposta}, nei risultati {presente}/{con_risposta}; "
          f"k automatico: atteso fra i mostrati {auto_ok}/{con_risposta}; senza risposta giuste {errori_ok}/{senza}.")
    print("Report: valutazione/risultati/" + f"scheda_{numero}.md")
    try:
        while (scelta := input("\nNumero per vedere i passaggi, invio per le domande libere> ").strip()):
            if scelta.isdigit() and 1 <= int(scelta) <= len(voci):
                q = voci[int(scelta) - 1]
                print(f"\n{q['domanda']}   (atteso: {q['risposta']})")
                mostra(motore.cerca_luoghi(q["domanda"], k=5))
    except (KeyboardInterrupt, EOFError):
        print()
        return
    interattivo()


if __name__ == "__main__":
    if "--scheda" in sys.argv:
        scheda(sys.argv[sys.argv.index("--scheda") + 1])
    elif SERIE:
        prova_bozza()
        prova_conversazioni()
    elif "--bozza" in sys.argv:
        prova_bozza()
    elif "--conversazioni" in sys.argv:
        prova_conversazioni()
    else:
        interattivo()

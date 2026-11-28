"""Esplorazione: panoramica delle pagine candidate per preparare il set di valutazione.

Per ogni pagina: sezioni con contenuto (caratteri di testo libero) e schede (nome, tipo, campi pieni).
Uso: python esplorazione/panoramica.py data/interim/pagine_candidate.jsonl data/interim/panoramica.json
"""
import json
import re
import sys

COMMENTI = re.compile(r"<!--.*?-->", re.S)
SCHEDA = re.compile(r"\{\{\s*(see|do|eat|drink|sleep|buy|go|listing)\s*\|(.*?)\}\}", re.S | re.I)
TITOLO = re.compile(r"^(={2,4})\s*(.*?)\s*\1\s*$", re.M)
REGIONE = re.compile(r"Regione(?: nazionale\d?)?\s*=\s*\[{0,2}Friuli[- ]Venezia[- ]Giulia", re.I)
COORD = re.compile(r"\|\s*Lat\s*=\s*([\d.]+).*?\|\s*Long\s*=\s*([\d.]+)", re.S)


def campi(corpo):
    out = {}
    for parte in corpo.split("|"):
        if "=" in parte:
            k, v = parte.split("=", 1)
            v = v.strip()
            if v:
                out[k.strip()] = v
    return out


def pulisci(t):
    t = SCHEDA.sub(" ", t)
    t = re.sub(r"\{\{[^{}]*\}\}", " ", t)
    t = re.sub(r"\[\[(?:File|Immagine):[^\]]*\]\]", " ", t)
    t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"'{2,}", "", t)
    return re.sub(r"\s+", " ", t).strip()


def analizza(titolo, testo):
    testo = COMMENTI.sub("", testo)
    coord = COORD.search(testo)
    pos = [(m.start(), m.end(), len(m.group(1)), m.group(2)) for m in TITOLO.finditer(testo)]
    sezioni = []
    sez = sotto = "Introduzione"
    for i, (s, e, liv, nome) in enumerate(pos + [(len(testo), len(testo), 2, None)]):
        inizio = pos[i - 1][1] if i else 0
        blocco = testo[inizio:s]
        schede = []
        for m in SCHEDA.finditer(blocco):
            c = campi(m.group(2))
            if c.get("nome"):
                schede.append({"tipo": m.group(1).lower(), "nome": c["nome"],
                               "campi": sorted(k for k in c if k != "nome")})
        libero = pulisci(blocco)
        if libero or schede:
            sezioni.append({"sezione": sez, "sottosezione": sotto if sotto != sez else None,
                            "car_testo": len(libero), "testo": libero[:400], "schede": schede})
        if nome is None:
            break
        if liv == 2:
            sez = sotto = nome
        else:
            sotto = nome
    return {"titolo": titolo, "dichiara_fvg": bool(REGIONE.search(testo)),
            "lat": float(coord.group(1)) if coord else None, "lon": float(coord.group(2)) if coord else None,
            "car_testo": sum(x["car_testo"] for x in sezioni),
            "n_schede": sum(len(x["schede"]) for x in sezioni), "sezioni": sezioni}


def main(inp, out):
    pagine = [analizza(**json.loads(l)) for l in open(inp, encoding="utf-8")]
    json.dump(pagine, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fvg = [p for p in pagine if p["dichiara_fvg"]]
    print(f"candidate {len(pagine)}, dichiarano FVG {len(fvg)}")
    for p in sorted(fvg, key=lambda p: -p["car_testo"]):
        print(f'{p["titolo"][:38]:38} testo={p["car_testo"]:6} schede={p["n_schede"]:4}')


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

"""Esplorazione: estrae dal dump le pagine (ns 0, non redirect) che citano il Friuli-Venezia Giulia.

Filtro largo, solo per ricognizione: il filtro definitivo (footer/quickbar + poligono) verra' nell'ingestion.
Uso: python esplorazione/estrai_pagine.py data/raw/<dump>.xml.bz2 data/interim/pagine_candidate.jsonl
"""
import bz2
import json
import re
import sys
import xml.etree.ElementTree as ET

FVG = re.compile(r"Friuli[- ]Venezia[- ]Giulia", re.I)


def main(dump, out):
    n_tot = n_out = 0
    redirects = {}
    with bz2.open(dump, "rb") as f, open(out, "w", encoding="utf-8") as w:
        for _, el in ET.iterparse(f, events=("end",)):
            if not el.tag.endswith("}page"):
                continue
            ns = el.find("{*}ns").text
            title = el.find("{*}title").text
            rev = el.find("{*}revision")
            text = rev.find("{*}text").text or ""
            red = el.find("{*}redirect")
            if ns == "0":
                n_tot += 1
                if red is not None:
                    redirects[title] = red.get("title")
                elif FVG.search(text):
                    w.write(json.dumps({"titolo": title, "testo": text}, ensure_ascii=False) + "\n")
                    n_out += 1
            el.clear()
    with open(out.replace(".jsonl", "_redirect.json"), "w", encoding="utf-8") as w:
        json.dump(redirects, w, ensure_ascii=False, indent=0)
    print(f"pagine ns0: {n_tot}, redirect: {len(redirects)}, candidate FVG: {n_out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

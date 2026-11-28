"""Controlla che i passaggi attesi/accettabili di valutazione/domande.yaml esistano nella panoramica del corpus.

Uso: python esplorazione/verifica_domande.py valutazione/domande.yaml data/interim/panoramica.json data/interim/pagine_candidate.jsonl
"""
import json
import sys

import yaml


def main(domande, panoramica, pagine):
    pan = {p["titolo"]: p for p in json.load(open(panoramica, encoding="utf-8"))}
    grezzo = {}
    for riga in open(pagine, encoding="utf-8"):
        d = json.loads(riga)
        grezzo[d["titolo"]] = d["testo"]
    problemi = 0
    for q in yaml.safe_load(open(domande, encoding="utf-8")):
        for tipo in ("attesi", "accettabili"):
            for a in q.get(tipo) or []:
                if "criterio" in a or "localita" not in a:
                    continue
                p = pan.get(a["localita"])
                if not p:
                    print(f"{q['id']} {tipo}: località '{a['localita']}' non trovata")
                    problemi += 1
                    continue
                sezioni = [s for s in p["sezioni"]
                           if ("sezione" not in a or s["sezione"] == a["sezione"])
                           and ("sottosezione" not in a or s["sottosezione"] == a["sottosezione"])]
                if not sezioni:
                    print(f"{q['id']} {tipo}: sezione {a.get('sezione')}/{a.get('sottosezione')} assente in {a['localita']}")
                    problemi += 1
                    continue
                # i nomi delle schede possono contenere link wiki ([[...]]), che la pulizia toglierà
                if "scheda" in a and not any(x["nome"].strip("[]") == a["scheda"] for s in sezioni for x in s["schede"]):
                    simili = [x["nome"] for s in p["sezioni"] for x in s["schede"] if a["scheda"].lower()[:8] in x["nome"].lower()]
                    print(f"{q['id']} {tipo}: scheda '{a['scheda']}' non trovata in {a['localita']}/{a.get('sezione')} (simili: {simili})")
                    problemi += 1
                if "contiene" in a and a["contiene"] not in grezzo[a["localita"]]:
                    print(f"{q['id']} {tipo}: '{a['contiene']}' non presente nella pagina {a['localita']}")
                    problemi += 1
    print(f"problemi: {problemi}")


if __name__ == "__main__":
    main(*sys.argv[1:4])

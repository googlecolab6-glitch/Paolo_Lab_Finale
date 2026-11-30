"""Scarica da OpenStreetMap (Overpass API) i comuni del Friuli Venezia Giulia e li salva in rag/dati/comuni_fvg.json.

Una sola richiesta, da lanciare a mano (nessuna rete durante import o ingestion). Dati (c) OpenStreetMap contributors, ODbL.
Per ogni comune (admin_level=8 dentro la relazione 179296): punto rappresentativo = nodo admin_centre, altrimenti
nodo label, altrimenti centro della relazione (`out center`); provincia dal codice ISTAT (tag `ref:ISTAT`, prime 3
cifre) o, in mancanza, dal tag `ISO3166-2`/`is_in:province`.
Uso: python -I esplorazione/scarica_comuni.py [rag/dati/comuni_fvg.json]
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ENDPOINT = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
USER_AGENT = "rag-fvg-progetto/0.1"
QUERY = """[out:json][timeout:240];
area(id:3600179296)->.fvg;
rel(area.fvg)["boundary"="administrative"]["admin_level"="8"]->.c;
(.c; node(r.c:"admin_centre"); node(r.c:"label"););
out body center;"""
PROVINCE_ISTAT = {"030": "UD", "031": "GO", "032": "TS", "093": "PN"}
SIGLE = set(PROVINCE_ISTAT.values())
DESTINAZIONE = Path(__file__).resolve().parents[1] / "rag" / "dati" / "comuni_fvg.json"


def scarica(tentativi: int = 3) -> dict:
    """Prova ogni endpoint, a turno, fino a `tentativi` giri (la rete puo' cadere a tratti)."""
    ultimo = None
    for url in ENDPOINT * tentativi:
        richiesta = urllib.request.Request(
            url, data=urllib.parse.urlencode({"data": QUERY}).encode(), headers={"User-Agent": USER_AGENT}
        )
        try:
            with urllib.request.urlopen(richiesta, timeout=300) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001 - si prova l'endpoint successivo
            ultimo = e
            print(f"{url}: {e}", file=sys.stderr)
            time.sleep(10)
    raise SystemExit(f"Overpass non raggiungibile: {ultimo}")


def provincia(tags: dict) -> str | None:
    istat = tags.get("ref:ISTAT", "")
    if istat[:3] in PROVINCE_ISTAT:
        return PROVINCE_ISTAT[istat[:3]]
    for chiave in ("ISO3166-2", "is_in:province", "addr:province"):
        v = tags.get(chiave, "").strip()[-2:].upper()
        if v in SIGLE:
            return v
    return None


def costruisci(dati: dict) -> list[dict]:
    elementi = dati["elements"]
    nodi = {e["id"]: e for e in elementi if e["type"] == "node"}
    comuni = []
    scartati = []
    for e in elementi:
        if e["type"] != "relation":
            continue
        tags = e.get("tags", {})
        nome = tags.get("name", "").strip().split(" / ")[0].strip()  # "Osoppo / Osôf" -> "Osoppo"
        punto = None
        for ruolo in ("admin_centre", "label"):
            for m in e.get("members", []):
                if m["type"] == "node" and m["role"] == ruolo and m["ref"] in nodi:
                    punto = (nodi[m["ref"]]["lat"], nodi[m["ref"]]["lon"])
                    break
            if punto:
                break
        if punto is None and "center" in e:
            punto = (e["center"]["lat"], e["center"]["lon"])
        sigla = provincia(tags)
        if not nome or punto is None or sigla is None:
            scartati.append((nome or e["id"], punto, sigla))
            continue
        comuni.append({"nome": nome, "provincia": sigla, "lat": round(punto[0], 5), "lon": round(punto[1], 5)})
    for s in scartati:
        print("scartato:", s, file=sys.stderr)
    return sorted(comuni, key=lambda c: c["nome"])


if __name__ == "__main__":
    destinazione = Path(sys.argv[1]) if len(sys.argv) > 1 else DESTINAZIONE
    comuni = costruisci(scarica())
    destinazione.parent.mkdir(parents=True, exist_ok=True)
    destinazione.write_text(json.dumps(comuni, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(comuni)} comuni -> {destinazione}")

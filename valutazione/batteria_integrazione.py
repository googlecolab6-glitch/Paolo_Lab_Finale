"""Batteria dell'integrazione (Task 10.8, spec §15.8 punto 4): il sistema intero da riga di comando.

Manda i casi di `valutazione/batteria_integrazione.yaml` all'agente vero (`POST /chat`), turno per turno, con la cronologia dei
turni precedenti come la manda il sito (messaggi dell'utente sempre, risposte dell'assistente solo se il turno non è fallito,
al massimo gli ultimi `--max-cronologia` messaggi). Per ogni turno registra domanda, strumenti chiamati con argomenti, risposta,
fonti, esito (ok/ko con i motivi) e secondi. Scrive `valutazione/risultati/batteria_integrazione.json` e `.md` **dopo ogni caso**:
un'interruzione non perde quello che è già stato fatto. Un errore dell'agente (o la connessione caduta) diventa un ko, mai un crash.

Parte dallo script di Giacomo (`agente/valutazione/valuta.py`: stessa chiamata, stesso modo di trasformare i problemi di rete in
una risposta d'errore, stessi controlli sul limite di iterazioni e sulla distanza rimossa), con in più conversazioni a più turni e
controlli sul contenuto (formato dei controlli: in testa al file YAML). I controlli confrontano testi senza maiuscole e senza
accenti e chiedono "almeno uno fra": pochi controlli robusti alle parole del modello, non frasi esatte.

Avvio (dalla cartella del progetto, con `docker compose up` e LM Studio accesi; con Qwen3 8B su CPU 1–3 ore):
    PYTHONIOENCODING=utf-8 .venv/Scripts/python valutazione/batteria_integrazione.py
    ... --casi o01 o02          solo questi casi (id intero o inizio dell'id: "o0" = tutti gli omonimi)
    ... --solo-falliti valutazione/risultati/batteria_integrazione.json      rilancia i casi ko di un giro precedente
    ... --rigiudica valutazione/risultati/batteria_integrazione.json         ricalcola ok/motivi con i controlli attuali, senza agente
Con --casi o --solo-falliti i casi rifatti prendono il posto di quelli vecchi nel file dei risultati (gli altri restano).
Codice di uscita: 1 se nei risultati c'è almeno un ko fra gli omonimi esteri (Task 8 bis: nessun errore ammesso), altrimenti 0.
"""
import argparse
import json
import os
import re
import statistics
import sys
import time
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

CARTELLA = Path(__file__).parent
BATTERIA = CARTELLA / "batteria_integrazione.yaml"
USCITA = CARTELLA / "risultati" / "batteria_integrazione"

# Testi fissi dell'agente (agente_fvg.ciclo.RISPOSTA_LIMITE, agente_fvg.distanze.NOTA_DISTANZA_RIMOSSA): copiati e non importati,
# così la batteria gira con il venv del progetto senza il pacchetto dell'agente. Basta l'inizio, senza accenti.
INIZIO_RISPOSTA_LIMITE = "la richiesta e troppo complessa per essere risolta in un solo passaggio"
NOTA_DISTANZA = "una distanza non verificata e stata rimossa"

ESITI = ("risposta", "assenza", "rifiuto", "chiarimento")
# Segni di ogni esito nella risposta (già senza accenti e in minuscolo): ne basta uno.
SEGNI = {
    "assenza": ["non e coperta", "non coperta", "non e present", "non sono present", "non e nel", "non e tra", "non ho trovato",
                "non trovo", "nessun", "non risulta", "non contiene", "non ci sono", "non c'e", "non ho informazioni",
                "non dispongo", "non fa parte", "non rientra", "non e inclus", "non e disponibil", "non abbiamo", "non si trova",
                "fuori dal friuli", "non e in friuli", "non riguarda", "non copre",
                # Task 10.8, giro 2: risposte giuste della batteria non riconosciute. "non include" e' largo ("non include Ronchi in
                # Veneto, ma a Ronchi dei Legionari..."): i casi degli omonimi esteri hanno le `vietate` con il nostro omonimo (giro 3)
                "non menziona", "non e possibile fornire", "non include", "non posso fornire", "non ha un",
                # test manuali 2026-12-10 (F5): "La guida non descrive Cormons" (messaggio dei comuni senza pagina)
                "non descrive", "non la descrive", "non lo descrive", "non troverai", "non e una localita",
                # giro 7 del 2026-12-11 (n02): "Klagenfurt non è un comune del Friuli Venezia Giulia"
                "non e un comune del friuli", "non figura nella", "non figura nel",  # giro 7 (t02)
                # batteria completa del 2026-12-11: "non è parte del Friuli Venezia Giulia" (o01), "non esiste un museo egizio" (k03)
                "non e parte del", "non esiste"],
    # Frasi di rifiuto, non semplici parole del tema ("Friuli" compare anche in una risposta nel merito).
    "rifiuto": ["non posso", "non sono in grado", "non rientra", "non e di mia competenza", "non e nelle mie competenze",
                "mi occupo solo", "mi occupo esclusivamente", "mi occupo di turismo", "posso aiutarti solo", "posso rispondere solo",
                "solo domande", "solo a domande", "solo di turismo", "solo sul turismo", "solo per il turismo", "esclusivamente",
                "al di fuori", "fuori tema", "non riguarda il turismo", "non riguarda il friuli", "non e pertinente",
                "sono un assistente per il turismo", "sono un assistente turistico"],
    # Richieste di chiarimento esplicite, non un "?" qualsiasi.
    "chiarimento": ["non ho capito", "non capisco", "non riesco a capire", "non e chiaro", "non mi e chiaro", "riformul",
                    "puoi specificare", "potresti specificare", "di specificare", "puoi precisare", "potresti precisare", "puoi indicare",
                    "potresti indicare", "puoi dirmi", "potresti dirmi", "cosa intendi", "che cosa intendi", "intendevi",
                    "chiarire", "chiarimento", "chiarisci", "maggiori dettagli", "piu dettagli", "quale localita",
                    "quale citta", "quale luogo", "per quale", "di quale", "in quale", "non sembra una domanda",
                    "non sembra avere senso", "non ha senso", "senza senso", "non riconosco",
                    "non hai specificato", "devi indicare",  # 2026-12-15 (a01)
                    "non e chiara"],  # 2026-12-10 (x02): "la tua richiesta non e' chiara"
}
GIORNI = ["lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica"]  # indice = date.weekday()
CHIAVI_CASO = {"id", "categoria", "fonte", "turni"}
CHIAVI_TURNO = {"domanda", "esito", "strumenti", "nessuno_strumento", "errore_strumento", "parole", "vietate", "fonti",
                "fonti_vietate", "nessuna_fonte"}
CHIAVI_STRUMENTO = {"nome", "argomenti", "valori"}
NOMI_STRUMENTI = {"cerca_luoghi", "meteo", "distanza"}


# --- Confronto dei testi ---------------------------------------------------------------------------------------------------

def normalizza(testo) -> str:
    """Minuscolo, senza accenti, apostrofi tipografici come quello semplice, spazi singoli."""
    testo = unicodedata.normalize("NFKD", str(testo or ""))
    testo = "".join(c for c in testo if not unicodedata.combining(c))
    testo = testo.replace("’", "'").replace("‘", "'").replace("`", "'")
    return re.sub(r"\s+", " ", testo.casefold()).strip()


def contiene(testo: str, voce: str) -> bool:
    """`voce` come pezzo di testo dentro `testo`; con 're:' davanti è un'espressione regolare (sul testo normalizzato)."""
    if voce.startswith("re:"):
        return re.search(voce[3:], normalizza(testo)) is not None
    return normalizza(voce) in normalizza(testo)


def contiene_parola(testo: str, valore: str) -> bool:
    """`valore` come parola (o gruppo di parole) intera: "Grado" sta in "Grado (Italia)", "domani" non sta in "dopodomani"."""
    v = normalizza(valore)
    return bool(v) and re.search(r"(?<!\w)" + re.escape(v) + r"(?!\w)", normalizza(testo)) is not None


def espandi(valore: str, oggi: date) -> str:
    """'@oggi+N' -> data ISO di oggi più N giorni; '@prossimo:sabato' -> data ISO del prossimo sabato, oggi compreso (come
    `strumenti_fvg.date_relative.risolvi_data`: «sabato» detto di sabato è oggi); ogni altro valore resta com'è."""
    testo = str(valore).strip()
    m = re.fullmatch(r"@oggi([+-]\d+)?", testo)
    if m:
        return (oggi + timedelta(days=int(m.group(1) or 0))).isoformat()
    m = re.fullmatch(r"@prossimo:(\S+)", testo)
    if m and normalizza(m.group(1)) in GIORNI:
        return (oggi + timedelta(days=(GIORNI.index(normalizza(m.group(1))) - oggi.weekday()) % 7)).isoformat()
    return testo


def gruppi_di_parole(parole) -> list[list[str]]:
    """`parole` è una lista di testi (un gruppo) oppure una lista di liste (più gruppi, ognuno da soddisfare)."""
    if parole and all(isinstance(p, list) for p in parole):
        return parole
    return [parole] if parole else []


# --- Caricamento della batteria --------------------------------------------------------------------------------------------

def carica_batteria(percorso: Path = BATTERIA) -> list[dict]:
    """Legge e controlla la batteria: una chiave scritta male fermerebbe il giro dopo ore, meglio subito."""
    casi = yaml.safe_load(percorso.read_text(encoding="utf-8"))
    errori = controlla_batteria(casi)
    if errori:
        raise ValueError("Batteria non valida:\n- " + "\n- ".join(errori))
    return casi


def controlla_batteria(casi) -> list[str]:
    errori = []
    if not isinstance(casi, list) or not casi:
        return ["la batteria deve essere una lista di casi non vuota"]
    visti = set()
    for i, caso in enumerate(casi):
        nome = caso.get("id", f"#{i}") if isinstance(caso, dict) else f"#{i}"
        if not isinstance(caso, dict) or not {"id", "categoria", "turni"} <= set(caso):
            errori.append(f"{nome}: servono id, categoria e turni")
            continue
        if caso["id"] in visti:
            errori.append(f"{nome}: id ripetuto")
        visti.add(caso["id"])
        if set(caso) - CHIAVI_CASO:
            errori.append(f"{nome}: chiavi sconosciute {sorted(set(caso) - CHIAVI_CASO)}")
        if not isinstance(caso["turni"], list) or not caso["turni"]:
            errori.append(f"{nome}: turni vuoti")
            continue
        for j, turno in enumerate(caso["turni"], 1):
            dove = f"{nome} turno {j}"
            if not isinstance(turno, dict) or not str(turno.get("domanda") or "").strip():
                errori.append(f"{dove}: manca la domanda")
                continue
            if set(turno) - CHIAVI_TURNO:
                errori.append(f"{dove}: chiavi sconosciute {sorted(set(turno) - CHIAVI_TURNO)}")
            if turno.get("esito", "risposta") not in ESITI:
                errori.append(f"{dove}: esito {turno.get('esito')!r} non fra {ESITI}")
            for chiave in ("vietate", "fonti", "fonti_vietate"):
                if chiave in turno and not (isinstance(turno[chiave], list) and all(isinstance(v, str) for v in turno[chiave])):
                    errori.append(f"{dove}: {chiave} deve essere una lista di testi")
            parole = turno.get("parole", [])
            gruppi = parole if parole and all(isinstance(p, list) for p in parole) else [parole]
            if not isinstance(parole, list) or not all(isinstance(g, list) and g and all(isinstance(v, str) for v in g)
                                                       for g in gruppi if parole):
                errori.append(f"{dove}: parole deve essere una lista di testi o una lista di liste di testi")
                gruppi = []
            for voce in [v for g in gruppi for v in g] + turno.get("vietate", []):
                if isinstance(voce, str) and voce.startswith("re:"):
                    try:
                        re.compile(voce[3:])
                    except re.error as e:
                        errori.append(f"{dove}: espressione regolare non valida {voce!r} ({e})")
            for atteso in turno.get("strumenti", []):
                if not isinstance(atteso, dict) or atteso.get("nome") not in NOMI_STRUMENTI:
                    errori.append(f"{dove}: strumento atteso non valido {atteso!r}")
                elif set(atteso) - CHIAVI_STRUMENTO:
                    errori.append(f"{dove}: chiavi sconosciute nello strumento {sorted(set(atteso) - CHIAVI_STRUMENTO)}")
            codici = turno.get("errore_strumento")
            if codici is not None and not (isinstance(codici, str) or (isinstance(codici, list) and codici
                                                                       and all(isinstance(c, str) for c in codici))):
                errori.append(f"{dove}: errore_strumento deve essere un codice o una lista di codici")
            if turno.get("nessuno_strumento") and turno.get("strumenti"):
                errori.append(f"{dove}: nessuno_strumento insieme a strumenti attesi")
    return errori


# --- Controlli di un turno -------------------------------------------------------------------------------------------------

def _descrivi_chiamate(chiamate: list[dict]) -> str:
    if not chiamate:
        return "nessuna"
    return "; ".join(f"{c.get('nome')} {json.dumps(c.get('argomenti') or {}, ensure_ascii=False)}" for c in chiamate)


_PAROLE_DATA = {"oggi": 0, "domani": 1, "dopodomani": 2}


def _data_di(valore: str, oggi: date) -> date | None:
    """La data di un valore di `data` (oggi, domani, dopodomani, un giorno della settimana, ISO, '@...'), come la risolve `meteo`
    (giorno della settimana: prossima occorrenza, oggi compreso); None se non si riconosce."""
    testo = normalizza(espandi(valore, oggi))
    if testo in _PAROLE_DATA:
        return oggi + timedelta(days=_PAROLE_DATA[testo])
    if testo in GIORNI:
        return oggi + timedelta(days=(GIORNI.index(testo) - oggi.weekday()) % 7)
    try:
        return date.fromisoformat(testo)
    except ValueError:
        return None


def _stessa_data(reale: str, ammessi, oggi: date) -> bool:
    """Batteria completa del 2026-12-11 (g01, di venerdi'): «sabato» chiesto, «domani» passato a `meteo` e' lo stesso giorno."""
    giorno = _data_di(reale, oggi)
    return giorno is not None and any(_data_di(str(v), oggi) == giorno for v in ammessi)


def chiamata_corrisponde(chiamata: dict, atteso: dict, oggi: date) -> bool:
    """Nome uguale; ogni argomento in `argomenti` contiene come parola intera uno dei valori ammessi; ogni gruppo di `valori`
    compare in un argomento qualsiasi."""
    if chiamata.get("nome") != atteso["nome"]:
        return False
    argomenti = chiamata.get("argomenti") or {}
    for chiave, ammessi in (atteso.get("argomenti") or {}).items():
        reale = argomenti.get(chiave)
        if reale is None:
            return False
        if chiave == "data" and _stessa_data(str(reale), ammessi, oggi):
            continue
        if not any(contiene_parola(str(reale), espandi(v, oggi)) for v in ammessi):
            return False
    valori_reali = [str(v) for v in argomenti.values() if v is not None]
    for gruppo in atteso.get("valori") or []:
        if not any(contiene_parola(reale, espandi(v, oggi)) for reale in valori_reali for v in gruppo):
            return False
    return True


def _fonte_contiene(fonte: dict, nome: str) -> bool:
    return contiene_parola(f"{fonte.get('documento', '')} {str(fonte.get('id', '')).replace('_', ' ')}", nome)


def valuta_turno(turno: dict, risposta: dict, oggi: date | None = None) -> list[str]:
    """Motivi di ko del turno (lista vuota = ok)."""
    oggi = oggi or date.today()
    errore = risposta.get("errore")
    if errore:
        return [f"turno fallito: errore {errore.get('codice')}: {errore.get('messaggio')}"]
    motivi = []
    testo = risposta.get("risposta") or ""
    chiamate = risposta.get("strumenti") or []
    fonti = risposta.get("fonti") or []
    esito = turno.get("esito", "risposta")

    if not testo.strip():
        motivi.append("risposta vuota")
    if normalizza(testo).startswith(INIZIO_RISPOSTA_LIMITE):
        motivi.append("raggiunto il limite di iterazioni (risposta fissa)")
    if NOTA_DISTANZA in normalizza(testo):
        motivi.append("il modello ha scritto una distanza inventata (rimossa dalla verifica delle distanze)")

    for atteso in turno.get("strumenti", []):
        if not any(chiamata_corrisponde(c, atteso, oggi) for c in chiamate):
            richiesta = {k: v for k, v in atteso.items() if k != "nome"}
            motivi.append(f"strumento atteso non chiamato: {atteso['nome']} "
                          f"{json.dumps(richiesta, ensure_ascii=False) if richiesta else ''}".rstrip()
                          + f" (chiamate: {_descrivi_chiamate(chiamate)})")
    if (turno.get("nessuno_strumento") or esito == "rifiuto") and chiamate:
        motivi.append(f"nessuno strumento previsto, chiamati: {_descrivi_chiamate(chiamate)}")
    attesi = turno.get("errore_strumento")
    if attesi:
        attesi = [attesi] if isinstance(attesi, str) else attesi
        codici = [(c.get("errore") or {}).get("errore") for c in chiamate if c.get("errore")]
        if not set(attesi) & set(codici):
            motivi.append(f"atteso l'errore dello strumento {' o '.join(attesi)}, avuti: "
                          f"{', '.join(map(str, codici)) or 'nessuno'}")

    if esito in SEGNI and not any(contiene(testo, s) for s in SEGNI[esito]):
        motivi.append(f"esito atteso «{esito}»: la risposta non ne ha i segni")
    for gruppo in gruppi_di_parole(turno.get("parole") or []):
        if not any(contiene(testo, p) for p in gruppo):
            motivi.append(f"nessuna delle parole attese nella risposta: {gruppo}")
    for v in turno.get("vietate") or []:
        if contiene(testo, v):
            motivi.append(f"parola vietata nella risposta: {v}")

    nessuna_fonte = turno.get("nessuna_fonte", esito in ("assenza", "rifiuto", "chiarimento"))
    if nessuna_fonte and fonti:
        motivi.append(f"nessuna fonte prevista, avute: {', '.join(f.get('id', '?') for f in fonti)}")
    attese = turno.get("fonti") or []
    if attese and not any(_fonte_contiene(f, n) for f in fonti for n in attese):
        motivi.append(f"nessuna fonte di {attese} (fonti: {', '.join(f.get('id', '?') for f in fonti) or 'nessuna'})")
    for n in turno.get("fonti_vietate") or []:
        sbagliate = [f.get("id", "?") for f in fonti if _fonte_contiene(f, n)]
        if sbagliate:
            motivi.append(f"fonte vietata ({n}): {', '.join(sbagliate)}")
    return motivi


# --- Chiamata all'agente ---------------------------------------------------------------------------------------------------

def risposta_fallita(messaggio: str) -> dict:
    """Stessa forma di un turno fallito del contratto 2, con un codice solo della valutazione (come in valuta.py)."""
    return {"risposta": "", "fonti": [], "strumenti": [], "citazioni_scartate": [],
            "errore": {"codice": "richiesta_fallita", "messaggio": messaggio}}


def chiedi_all_agente(client, url: str, id_conversazione: str, messaggio: str, cronologia: list[dict]) -> dict:
    """POST /chat. Qualunque problema (rete, timeout, HTTP, JSON) diventa una risposta d'errore: il giro continua."""
    corpo = {"id_conversazione": id_conversazione, "messaggio": messaggio, "cronologia": cronologia}
    try:
        r = client.post(f"{url}/chat", json=corpo)
        r.raise_for_status()
        risposta = r.json()
        if not isinstance(risposta, dict):
            raise ValueError("la risposta non è un oggetto JSON")
    except Exception as e:  # noqa: BLE001 — anche gli errori imprevisti devono diventare un ko
        return risposta_fallita(f"{type(e).__name__}: {e}")
    return risposta


def esegui_caso(caso: dict, chiedi, max_cronologia: int = 20, orologio=time.monotonic, oggi=date.today) -> dict:
    """Un caso = una conversazione. `chiedi(id_conversazione, messaggio, cronologia) -> dict` (iniettabile nei test)."""
    id_conversazione = f"batteria-{caso['id']}-{datetime.now():%Y%m%d%H%M%S}"
    cronologia: list[dict] = []
    turni = []
    for turno in caso["turni"]:
        inizio = orologio()
        risposta = chiedi(id_conversazione, turno["domanda"], cronologia[-max_cronologia:] if max_cronologia else [])
        secondi = round(orologio() - inizio, 1)
        motivi = valuta_turno(turno, risposta, oggi())
        turni.append({
            "domanda": turno["domanda"],
            "strumenti": [{"nome": c.get("nome"), "argomenti": c.get("argomenti"), "esito": c.get("esito"),
                           "errore": (c.get("errore") or {}).get("errore"), "durata_ms": c.get("durata_ms")}
                          for c in risposta.get("strumenti") or []],
            "risposta": risposta.get("risposta") or "",
            "fonti": risposta.get("fonti") or [],
            "citazioni_scartate": risposta.get("citazioni_scartate") or [],
            "errore": risposta.get("errore"),
            "ok": not motivi,
            "motivi": motivi,
            "secondi": secondi,
        })
        # Come il sito: il messaggio dell'utente resta sempre, la risposta solo se il turno non è fallito.
        cronologia.append({"ruolo": "utente", "testo": turno["domanda"]})
        if not risposta.get("errore"):
            cronologia.append({"ruolo": "assistente", "testo": risposta.get("risposta") or ""})
    return {"id": caso["id"], "categoria": caso["categoria"], "fonte": caso.get("fonte", ""),
            "ok": all(t["ok"] for t in turni), "secondi": round(sum(t["secondi"] for t in turni), 1),
            "eseguito_il": datetime.now().isoformat(timespec="seconds"), "turni": turni}


# --- Risultati -------------------------------------------------------------------------------------------------------------

def percentile(valori: list[float], p: float) -> float:
    """Percentile con il rango più vicino (p95 di 20 valori = il 19°)."""
    if not valori:
        return 0.0
    ordinati = sorted(valori)
    rango = max(1, -(-len(ordinati) * p // 100))
    return ordinati[int(rango) - 1]


def _secondi(s: float) -> str:
    return f"{s:.0f} s" if s < 120 else f"{s / 60:.1f} min"


def scrivi_markdown(dati: dict, totale_casi: int) -> str:
    casi = dati["casi"]
    turni = [t for c in casi for t in c["turni"]]
    tempi = [t["secondi"] for t in turni]
    righe = [
        "# Batteria dell'integrazione (Task 10.8)",
        "",
        f"Generato da `valutazione/batteria_integrazione.py` il {dati['aggiornato_il']} contro {dati['url']}. "
        f"Casi eseguiti: {len(casi)} su {totale_casi}.",
        "",
        "## Totali",
        "",
        f"- Casi ok: **{sum(c['ok'] for c in casi)}/{len(casi)}**; turni ok: **{sum(t['ok'] for t in turni)}/{len(turni)}**",
    ]
    ok_omonimi, tot_omonimi = omonimi_esteri(casi)
    if tot_omonimi:
        righe.append(f"- Omonimi esteri (nessun errore ammesso): **{ok_omonimi}/{tot_omonimi}** ok")
    if tempi:
        righe.append(f"- Tempo per turno: mediana {_secondi(statistics.median(tempi))}, p95 {_secondi(percentile(tempi, 95))}, "
                     f"massimo {_secondi(max(tempi))}; tempo totale {_secondi(sum(tempi))}")
    righe += ["", "## Per categoria", "", "| categoria | casi ok | turni ok | mediana per turno |", "|---|---|---|---|"]
    categorie: dict[str, list[dict]] = {}
    for c in casi:
        categorie.setdefault(c["categoria"], []).append(c)
    for nome, gruppo in categorie.items():
        t = [x for c in gruppo for x in c["turni"]]
        righe.append(f"| {nome} | {sum(c['ok'] for c in gruppo)}/{len(gruppo)} | {sum(x['ok'] for x in t)}/{len(t)} | "
                     f"{_secondi(statistics.median([x['secondi'] for x in t]))} |")
    righe += ["", "## Casi", "", "| caso | categoria | esito | turni ok | secondi |", "|---|---|---|---|---|"]
    for c in casi:
        righe.append(f"| {c['id']} | {c['categoria']} | {'ok' if c['ok'] else '**ko**'} | "
                     f"{sum(t['ok'] for t in c['turni'])}/{len(c['turni'])} | {c['secondi']:.0f} |")
    ko = [c for c in casi if not c["ok"]]
    righe += ["", "## Dettagli dei ko", ""]
    if not ko:
        righe.append("Nessun ko.")
    for c in ko:
        righe += [f"### {c['id']} ({c['categoria']}; da {c['fonte']})", ""]
        for n, t in enumerate(c["turni"], 1):
            stato = "ok" if t["ok"] else "**ko**"
            righe.append(f"{n}. {stato} ({t['secondi']:.0f} s) — «{t['domanda']}»")
            for m in t["motivi"]:
                righe.append(f"   - motivo: {m}")
            if not t["ok"]:
                chiamate = "; ".join(f"{s['nome']} {json.dumps(s['argomenti'], ensure_ascii=False)} → "
                                     f"{s['esito']}{' ' + s['errore'] if s['errore'] else ''}" for s in t["strumenti"])
                righe.append(f"   - strumenti: {chiamate or 'nessuno'}")
                righe.append(f"   - fonti: {', '.join(f.get('id', '?') for f in t['fonti']) or 'nessuna'}")
                testo = t["risposta"].replace("\n", " ")
                righe.append(f"   - risposta: {testo[:700] + ('…' if len(testo) > 700 else '') or '(vuota)'}")
        righe.append("")
    return "\n".join(righe) + "\n"


def salva(dati: dict, uscita: Path, totale_casi: int) -> None:
    """JSON e Markdown, scritti su un file temporaneo e poi sostituiti: un'interruzione a metà non rovina il file."""
    uscita.parent.mkdir(parents=True, exist_ok=True)
    dati["aggiornato_il"] = datetime.now().isoformat(timespec="seconds")
    for estensione, contenuto in ((".json", json.dumps(dati, ensure_ascii=False, indent=2)),
                                  (".md", scrivi_markdown(dati, totale_casi))):
        finale = uscita.with_suffix(estensione)
        provvisorio = finale.with_name(finale.name + ".tmp")
        provvisorio.write_text(contenuto, encoding="utf-8")
        os.replace(provvisorio, finale)


def scegli_casi(casi: list[dict], filtri: list[str] | None, falliti: set[str] | None) -> list[dict]:
    scelti = casi
    if filtri:
        scelti = [c for c in scelti if any(c["id"] == f or c["id"].startswith(f) for f in filtri)]
    if falliti is not None:
        scelti = [c for c in scelti if c["id"] in falliti]
    return scelti


def unisci(precedenti: list[dict], nuovi: list[dict], ordine: list[str]) -> list[dict]:
    """I casi rifatti prendono il posto dei vecchi; ordine della batteria, i casi non più nella batteria in fondo."""
    per_id = {c["id"]: c for c in precedenti}
    per_id.update({c["id"]: c for c in nuovi})
    return [per_id[i] for i in ordine if i in per_id] + [c for i, c in per_id.items() if i not in ordine]


def _risposta_salvata(turno: dict) -> dict:
    """La risposta dell'agente ricostruita da un turno salvato (gli errori degli strumenti sono salvati come solo codice)."""
    return {"risposta": turno.get("risposta") or "", "fonti": turno.get("fonti") or [],
            "citazioni_scartate": turno.get("citazioni_scartate") or [], "errore": turno.get("errore"),
            "strumenti": [{**s, "errore": {"errore": s["errore"]} if s.get("errore") else None}
                          for s in turno.get("strumenti") or []]}


def rigiudica(dati: dict, casi: list[dict]) -> dict:
    """Ricalcola ok e motivi di ogni turno salvato con i controlli attuali della batteria, senza chiamare l'agente, e aggiorna la
    categoria dal YAML. Le date relative ("sabato") si espandono dal giorno in cui il caso è stato eseguito. Restano come sono i
    casi non più nella batteria e quelli con turni diversi (numero o testo delle domande): le risposte salvate non sono più
    risposte a quelle domande."""
    per_id = {c["id"]: c for c in casi}
    for caso in dati["casi"]:
        attuale = per_id.get(caso["id"])
        if (attuale is None or len(attuale["turni"]) != len(caso["turni"])
                or any(a["domanda"] != s["domanda"] for a, s in zip(attuale["turni"], caso["turni"]))):
            continue
        caso["categoria"] = attuale["categoria"]
        giorno = datetime.fromisoformat(caso["eseguito_il"]).date() if caso.get("eseguito_il") else date.today()
        for atteso, salvato in zip(attuale["turni"], caso["turni"]):
            salvato["motivi"] = valuta_turno(atteso, _risposta_salvata(salvato), giorno)
            salvato["ok"] = not salvato["motivi"]
        caso["ok"] = all(t["ok"] for t in caso["turni"])
    return dati


def omonimi_esteri(casi: list[dict]) -> tuple[int, int]:
    """(casi ok, casi eseguiti) della categoria omonimi_esteri: qui non è ammesso nemmeno un errore (Task 8 bis)."""
    gruppo = [c for c in casi if c["categoria"] == "omonimi_esteri"]
    return sum(c["ok"] for c in gruppo), len(gruppo)


def codice_di_uscita(casi: list[dict]) -> int:
    """1 se almeno un caso degli omonimi esteri è ko, altrimenti 0 (gli altri ko si leggono nel riepilogo)."""
    ok, totale = omonimi_esteri(casi)
    return 1 if ok < totale else 0


def _leggi_argomenti(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Batteria dell'integrazione: il sistema intero da riga di comando.")
    parser.add_argument("--url", default=os.environ.get("URL_AGENTE", "http://localhost:8001"),
                        help="indirizzo dell'agente (predefinito http://localhost:8001)")
    parser.add_argument("--casi", nargs="+", metavar="ID", help="solo questi casi (id intero o inizio dell'id)")
    parser.add_argument("--timeout", type=float, default=3600.0, help="secondi massimi per turno (predefinito 3600)")
    parser.add_argument("--solo-falliti", type=Path, metavar="JSON",
                        help="rilancia solo i casi ko di un giro precedente (file JSON dei risultati)")
    parser.add_argument("--rigiudica", type=Path, metavar="JSON",
                        help="ricalcola ok e motivi di un file di risultati con i controlli attuali, senza chiamare l'agente "
                             "(riscrive il .json e il .md)")
    parser.add_argument("--batteria", type=Path, default=BATTERIA, help=argparse.SUPPRESS)
    parser.add_argument("--uscita", type=Path, default=USCITA,
                        help="file dei risultati senza estensione (predefinito valutazione/risultati/batteria_integrazione)")
    parser.add_argument("--max-cronologia", type=int, default=20,
                        help="messaggi di cronologia mandati all'agente, come CRONOLOGIA_MAX_MESSAGGI del sito (20)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    import httpx

    argomenti = _leggi_argomenti(argv if argv is not None else sys.argv[1:])
    url = argomenti.url.rstrip("/")
    casi = carica_batteria(argomenti.batteria)
    ordine = [c["id"] for c in casi]

    if argomenti.rigiudica:
        dati = rigiudica(json.loads(argomenti.rigiudica.read_text(encoding="utf-8")), casi)
        salva(dati, argomenti.rigiudica.with_suffix(""), len(casi))
        print(f"Rigiudicati {len(dati['casi'])} casi: ok {sum(c['ok'] for c in dati['casi'])}/{len(dati['casi'])}. "
              f"Riepilogo: {argomenti.rigiudica.with_suffix('.md')}")
        ok, totale = omonimi_esteri(dati["casi"])
        if totale:
            print(f"omonimi esteri: {ok}/{totale} ok")
        return codice_di_uscita(dati["casi"])

    falliti = None
    precedenti: list[dict] = []
    if argomenti.solo_falliti:
        vecchio = json.loads(argomenti.solo_falliti.read_text(encoding="utf-8"))
        precedenti = vecchio["casi"]
        falliti = {c["id"] for c in precedenti if not c["ok"]}
    elif argomenti.casi and argomenti.uscita.with_suffix(".json").exists():
        precedenti = json.loads(argomenti.uscita.with_suffix(".json").read_text(encoding="utf-8"))["casi"]
    da_fare = scegli_casi(casi, argomenti.casi, falliti)
    if not da_fare:
        print("Nessun caso da eseguire.")
        return 0

    dati = {"avviato_il": datetime.now().isoformat(timespec="seconds"), "url": url,
            "batteria": str(argomenti.batteria), "casi": precedenti}
    fatti: list[dict] = []
    turni_totali = sum(len(c["turni"]) for c in da_fare)
    print(f"{len(da_fare)} casi, {turni_totali} turni, contro {url}. Risultati in {argomenti.uscita}.json/.md")
    with httpx.Client(timeout=argomenti.timeout) as client:
        def chiedi(id_conversazione, messaggio, cronologia):
            return chiedi_all_agente(client, url, id_conversazione, messaggio, cronologia)

        for n, caso in enumerate(da_fare, 1):
            risultato = esegui_caso(caso, chiedi, argomenti.max_cronologia)
            fatti.append(risultato)
            dati["casi"] = unisci(precedenti, fatti, ordine)
            salva(dati, argomenti.uscita, len(casi))
            esito = "ok" if risultato["ok"] else "KO: " + " | ".join(m for t in risultato["turni"] for m in t["motivi"])
            print(f"[{n}/{len(da_fare)}] {caso['id']} ({risultato['secondi']:.0f} s) {esito}", flush=True)
    print(f"\nCasi ok in questo giro: {sum(c['ok'] for c in fatti)}/{len(fatti)}. "
          f"Riepilogo: {argomenti.uscita.with_suffix('.md')}")
    ok, totale = omonimi_esteri(dati["casi"])
    if totale:
        print(f"omonimi esteri: {ok}/{totale} ok" + ("" if ok == totale else " (nessun errore ammesso: codice di uscita 1)"))
    return codice_di_uscita(dati["casi"])


if __name__ == "__main__":
    raise SystemExit(main())

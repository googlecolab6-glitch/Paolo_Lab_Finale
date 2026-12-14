"""Pulizia della risposta finale, frase per frase: via ciò che il modello ha scritto senza averlo da uno strumento.

Nella batteria (caso o05, «come arrivo a Moggio in Austria?») Qwen3 8B inventava la distanza dall'aeroporto e la strada da
prendere («SS 485, Strada del Vino»). Sostituire il solo numero con un marcatore lasciava frasi inutili: qui si toglie l'inciso
o la frase intera. Se non resterebbe niente il testo non cambia, e vale la verifica di `distanze.py` con il suo avviso.
"""
import re
from collections.abc import Callable

from agente_fvg.distanze import distanze_non_verificate

# Fine di una frase: punto seguito da una maiuscola, dal grassetto o da una virgoletta; non dopo «S.» (San) o «es.».
_FINE_FRASE = re.compile(r"(?<=[.!?])(?<!\b[A-Z]\.)(?<!\bes\.)(?<!\bca\.)(\s+)(?=[A-ZÀ-Ý*«\"“(⚠])")
_PUNTO_ELENCO = re.compile(r"\s*(?:[-*•]|\d+[.)])\s+")
_TITOLETTO = re.compile(r":\**\s*$")


def togli_frasi(testo: str, da_togliere: Callable[[str], bool]) -> str:
    """Il testo senza le frasi per cui `da_togliere` è vero; con loro vanno via il punto d'elenco e il titoletto rimasti vuoti.
    Se non c'è niente da togliere il testo torna identico; se si toglie tutto torna vuoto (decide chi chiama)."""
    return cambia_frasi(testo, lambda f: None if da_togliere(f) else f)


def cambia_frasi(testo: str, cambia: Callable[[str], str | None]) -> str:
    """Come `togli_frasi`, ma `cambia` (chiamata una volta per frase, in ordine) dà la frase da mettere, o None per toglierla."""
    righe, tolte = [], set()
    for i, riga in enumerate(testo.split("\n")):
        punto = _PUNTO_ELENCO.match(riga)
        inizio = punto.group(0) if punto else ""
        pezzi = _FINE_FRASE.split(riga[len(inizio):])  # frase, spazio, frase...
        nuovi = [(cambia(f), pezzi[k + 1] if k + 1 < len(pezzi) else "") for k, f in enumerate(pezzi) if k % 2 == 0]
        tenuti = [(f, s) for f, s in nuovi if f is not None]
        if [f for f, _ in nuovi] == pezzi[::2]:
            righe.append(riga)
        elif tenuti:
            righe.append((inizio + "".join(f + s for f, s in tenuti)).rstrip())
        else:
            righe.append("")
            tolte.add(i)
    nuovo = "\n".join(righe)
    if nuovo == testo:
        return testo
    for i in range(len(righe) - 1, -1, -1):  # dal basso: un titoletto vuoto può svuotare quello sopra
        figli = []
        for j in range(i + 1, len(righe)):
            if not righe[j].strip() and j not in tolte:
                break
            figli.append(j)
        if _TITOLETTO.search(righe[i]) and figli and all(j in tolte for j in figli):
            tolte.add(i)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(r for i, r in enumerate(righe) if i not in tolte)).strip()


_CHIEDE_DISTANZA = re.compile(r"\bdist\w+|\blontan\w+|\bkm\b|\bchilometr\w+|\bquanto\s+(?:ci\s+vuole|c['’]è\s+da)", re.IGNORECASE)
_PARENTESI = re.compile(r"\s*\([^()]*\)")
_INCISO = re.compile(r",\s*(?:a|ad)\s(?:\d[.,]\d|[^,.;:()\n])*,")


def togli_distanze(testo: str, km_ammessi: list[float], messaggio: str) -> str:
    """Via le distanze che non vengono dagli strumenti: prima la parentesi o l'inciso, altrimenti la frase. Se l'utente chiede
    proprio una distanza il testo non cambia: deve sapere che non è stata verificata."""
    def inventata(pezzo: str) -> bool:
        return bool(distanze_non_verificate(pezzo, km_ammessi))

    if _CHIEDE_DISTANZA.search(messaggio) or not inventata(testo):
        return testo
    nuovo = _PARENTESI.sub(lambda m: "" if inventata(m.group(0)) else m.group(0), testo)
    nuovo = _INCISO.sub(lambda m: "" if inventata(m.group(0)) else m.group(0), nuovo)
    return togli_frasi(nuovo, inventata) or testo


# «SS 13», «S.S. 13», «strada statale 13», «A23». La sola «A» vale attaccata al numero: «A 15 minuti» non è un'autostrada.
_TIPO = (r"[Ss]trada\s+(?:statale|regionale|provinciale)|[Ss]tatale|[Rr]egionale|[Pp]rovinciale|[Aa]utostrada"
         r"|S\.?\s?S\.?|S\.?\s?R\.?|S\.?\s?P\.?")
_STRADA = re.compile(rf"(?<![\w.])(?:({_TIPO})\s*(?:n\.\s*)?(\d{{1,3}})|(A)(\d{{1,2}}))(?![\w]|[.,]\d|\s*km\b)")
# Nei passaggi basta che il numero segua da vicino: «statale Pontebbana 13», «A 23».
_STRADA_NOTA = re.compile(rf"(?<![\w.])({_TIPO}|A)\D{{0,25}}?(\d{{1,3}})(?!\d)")


def _classe(tipo: str) -> str:
    t = re.sub(r"strada|[\s.]", "", tipo.lower())
    return "a" if t[0] == "a" else {"ss": "s", "sr": "r", "sp": "p"}.get(t, t[0])


def strade_non_verificate(testo: str, noti: str) -> list[str]:
    """Le strade con un numero nominate nel testo e assenti da `noti` (risultati degli strumenti e conversazione)."""
    note = {(_classe(t), int(n)) for t, n in _STRADA_NOTA.findall(noti)}
    note |= {(_classe(a or c), int(b or d)) for a, b, c, d in _STRADA.findall(noti)}
    return [m.group(0) for m in _STRADA.finditer(testo)
            if (_classe(m.group(1) or m.group(3)), int(m.group(2) or m.group(4))) not in note]


def togli_strade(testo: str, noti: str) -> str:
    return togli_frasi(testo, lambda f: bool(strade_non_verificate(f, noti))) or testo


def togli_nomi_di_strumenti(testo: str) -> str:
    """Il modello a volte «cita» lo strumento («95,6 km [distanza]»): non è una fonte e il sito non la può mostrare."""
    return re.sub(r"\s*\[(?:distanza|meteo|cerca_luoghi)\??\]", "", testo, flags=re.IGNORECASE)


# Solo fra parentesi: togliere «in provincia di Udine» da una frase la spezza, e spesso la provincia è giusta.
_PROVINCIA = re.compile(r"\s*\((?:(?:in\s+)?provincia\s+di\s+)?(Trieste|Udine|Gorizia|Pordenone)\)")


def togli_province(testo: str, noti: str) -> str:
    """Via la provincia che non viene da strumenti o conversazione: «Sequals (Trieste)», che invece è in provincia di Pordenone."""
    def sostituisci(m: re.Match) -> str:
        return m.group(0) if re.search(rf"\b{m.group(1)}\b", noti) else ""
    return _PROVINCIA.sub(sostituisci, testo)


_INDIRIZZO = re.compile(r"\b(?:Via|Viale|Piazza|Piazzale|Corso|Largo|Vicolo|Borgo)\s+[A-ZÀ-Ý][\w'’.]*(?:\s+(?:(?:d[aei]l?|dell[aoe]|dei|degli|e)\s+)?"
                        r"[A-ZÀ-Ý][\w'’.]*)*(?=,?\s*(?:n\.\s*)?\d)", re.IGNORECASE)
_CHIUSO_AL_PUBBLICO = re.compile(r"\bchius[oaie]\s+(?:al\s+pubblico|ai\s+visitatori)"
                                 r"|\bnon\s+(?:è\s+|sono\s+)?(?:(?:apert[oaie]|accessibil[ei])\s+(?:al\s+pubblico|ai\s+visitatori)|visitabil[ei])", re.IGNORECASE)
# Che cosa, nella guida, conferma una chiusura al pubblico: non «chiuso il lunedì» né «aperto al pubblico» di un altro posto.
_CHIUSURA_NOTA = re.compile(_CHIUSO_AL_PUBBLICO.pattern + r"|\bchius[oaie]\s+(?:per\s+(?:restaur|lavori|ristruttur|inagibil)|temporaneamente|definitivamente)"
                            r"|\b(?:attualmente|temporaneamente|definitivamente)\s+chius|\binagibil", re.IGNORECASE)

_METRI = re.compile(r"\b(\d{2,4})\s*(?:m|metri)\b", re.IGNORECASE)
_LONTANANZA = re.compile(r"\bdist[ae]\b|\bdistan\w+|\ba\s+piedi\b|\blontan\w+", re.IGNORECASE)  # senza, sono altitudini o misure
_GRATIS = re.compile(r"\bgratuit\w+|\bgratis\b|\b(?:ingresso|accesso|entrata)\s+liber\w+", re.IGNORECASE)
_INCISO_GRATIS = re.compile(r"(?:,\s*|\s+(?:con|e|ed|ad|a)\s+)(?:l['’]\s*)?(?:ingresso|accesso|entrata)\s+(?:gratuit|liber)\w+", re.IGNORECASE)
_INCERTO = re.compile(r"\bnon\s+(?:so|è\s+(?:indicato|specificato|chiaro)|indica|dice|specifica|riporta|ho)\b|\bverific|\bcontroll", re.IGNORECASE)


def togli_dettagli_inventati(testo: str, noti: str) -> str:
    """Prove del 2026-12-13: «Via San Vito, 12» per il museo di Tolmezzo e «chiuso al pubblico» per il Duomo di Cividale, che la guida
    non dice; la sera, «800 metri di distanza» e «accesso gratuito». Un indirizzo con il numero e una chiusura al pubblico restano solo se sono nei risultati o nella conversazione:
    altrimenti via la parentesi, o la frase."""
    piano = " ".join(noti.replace("’", "'").lower().split())

    def inventato(pezzo: str) -> bool:
        vie = [" ".join(m.group(0).replace("’", "'").lower().split()) for m in _INDIRIZZO.finditer(pezzo)]
        metri = _METRI.findall(pezzo) if _LONTANANZA.search(pezzo) else []
        return (any(v not in piano for v in vie)
                or any(not re.search(rf"\b{n}\s*(?:m|metri)\b", piano) for n in metri)
                or bool(_GRATIS.search(pezzo)) and not _INCERTO.search(pezzo) and not _GRATIS.search(piano)
                or bool(_CHIUSO_AL_PUBBLICO.search(pezzo)) and not _CHIUSURA_NOTA.search(piano))

    if not inventato(testo):
        return testo
    nuovo = _PARENTESI.sub(lambda m: "" if inventato(m.group(0)) else m.group(0), testo)
    nuovo = _INCISO_GRATIS.sub(lambda m: "" if inventato(m.group(0)) else m.group(0), nuovo)
    return togli_frasi(nuovo, inventato) or testo


# Parentesi che non spiegano un termine: avvertenze e precisazioni che le regole del prompt chiedono di scrivere.
_AVVERTENZA = re.compile(r"\blinea\s+d|\bstrada\b|\baggiornat|\bverific|\bcontroll|\bconsigli|\bes\.|\besempio\b|\bguida\b|\bfont[ei]\b", re.IGNORECASE)
_PAROLE_LUNGHE = re.compile(r"[^\W\d_]{4,}")


def togli_spiegazioni_inventate(testo: str, noti: str) -> str:
    """Test manuali del 2026-12-14 (S6): dei piatti che la guida nomina soltanto il modello scriveva «sardoni in savor (carni arrostite)» e
    «presnitz (biscotti salati)», sbagliati. Via le spiegazioni fra parentesi con una parola che non è nei risultati né nella conversazione
    (si confrontano le prime 4 lettere, per singolari e plurali). Restano quelle con numeri o nomi propri, che hanno i loro controlli."""
    note = {p[:4] for p in _PAROLE_LUNGHE.findall(noti.lower())}

    def sostituisci(m: re.Match) -> str:
        dentro = m.group(0).strip()
        if m.group(0).startswith("(") and m.start() and testo[m.start() - 1] == "]":  # link Markdown
            return m.group(0)
        if re.search(r"\d", dentro) or dentro != dentro.lower() or _AVVERTENZA.search(dentro):
            return m.group(0)
        if re.match(r"\((?:un[ao']?\s+)?(?:tipo|specie|sorta)\s+di\b", dentro) and dentro.strip("()") not in noti.lower():
            return ""  # «putizza (tipo di focaccia)»: la parola c'era, ma per un altro piatto
        return m.group(0) if all(p[:4] in note for p in _PAROLE_LUNGHE.findall(dentro)) else ""

    return _PARENTESI.sub(sostituisci, testo)

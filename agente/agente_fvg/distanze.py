"""Verifica delle distanze: stessa idea della verifica delle citazioni, applicata ai chilometri.

Le distanze si calcolano nel codice (strumento `distanza`), mai dal modello. Nella quinta valutazione
il modello scriveva però distanze inventate («Cividale 18 km da Codroipo») senza chiamare lo strumento.
Qui, a risposta finale, ogni «N km» del testo viene confrontato con i km ammessi nel turno, cioè quelli
restituiti da `distanza`, quelli scritti nei passaggi di `cerca_luoghi` («a 5 km dal centro») e quelli già
presenti nella domanda o nella cronologia («entro 30 km», la distanza data al turno precedente):
- se corrisponde (anche arrotondato: «circa 15 km» per 14,9) resta com'è;
- altrimenti il numero viene sostituito da un marcatore e in fondo si aggiunge una nota.

Limiti (da dichiarare): non riconosce distanze senza numero («vicino», «a due passi») né tempi
(«mezz'ora d'auto»); in «tra 10 e 15 km» controlla solo il 15; «1.200 km» è letto come 1,2;
toglie anche le somme fatte dal modello («in tutto 45 km»), coerentemente con «calcoli nel codice».
"""
import re

MARCATORE_DISTANZA = "[distanza non verificata]"
NOTA_DISTANZA_RIMOSSA = ("⚠️ Una distanza non verificata è stata rimossa: "
                         "sono affidabili solo le distanze in linea d'aria calcolate dal sistema.")

# Scarto ammesso: il modello arrotonda all'intero (14,9 -> 15), quindi mezzo km.
TOLLERANZA_KM = 0.5

_NUMERO = r"\d+(?:[.,]\d+)?"  # 18, 14,9, 14.9
# Una distanza nel testo:
#   (?<![\w.,])                    il numero non è attaccato a lettere o cifre (esclude «SS13 km 120»)
#   (?:(?:circa|ca\.|~|≈)\s*)?     un «circa» facoltativo davanti, tolto insieme al numero
#   (NUMERO(?:\s*[-–]\s*NUMERO)?)  gruppo 1: un numero o un intervallo («15-20»)
#   \s*(?:km|chilometr[oi])\b      l'unità; \b esclude «kmq»
#   (?!\s*/|\s+orari|\s*\d)        non è una velocità («km/h», «km orari») né un punto chilometrico
#                                  di una strada («SS 13 km 5»: dopo «km» viene un altro numero)
_DISTANZA = re.compile(rf"(?<![\w.,])(?:(?:circa|ca\.|~|≈)\s*)?({_NUMERO}(?:\s*[-–]\s*{_NUMERO})?)"
                       rf"\s*(?:km|chilometr[oi])\b(?!\s*/|\s+orari|\s*\d)", re.IGNORECASE)


def km_nel_testo(testo: str) -> list[float]:
    """I km scritti in un testo (es. un passaggio di Wikivoyage: «a 5 km dal centro»).
    Servono ad ammettere nella risposta anche le distanze riportate dai passaggi."""
    valori = []
    for m in _DISTANZA.finditer(testo):
        valori += [float(n.replace(",", ".")) for n in re.findall(_NUMERO, m.group(1))]
    return valori


def _verificata(valore: float, km_calcolati: list[float]) -> bool:
    return any(abs(valore - km) <= TOLLERANZA_KM for km in km_calcolati)


def distanze_non_verificate(testo: str, km_calcolati: list[float]) -> list[str]:
    """Le distanze del testo, come sono scritte, che `verifica_distanze` toglierebbe (per la revisione della bozza)."""
    return [m.group(0) for m in _DISTANZA.finditer(testo)
            if not all(_verificata(float(n.replace(",", ".")), km_calcolati) for n in re.findall(_NUMERO, m.group(1)))]


def verifica_distanze(testo: str, km_calcolati: list[float]) -> str:
    """Lascia le distanze che tornano con `km_calcolati`, sostituisce le altre con MARCATORE_DISTANZA
    e, se ne ha sostituita almeno una, aggiunge la nota in fondo."""
    rimossa = False

    def sostituisci(m: re.Match) -> str:
        nonlocal rimossa
        valori = [float(n.replace(",", ".")) for n in re.findall(_NUMERO, m.group(1))]
        if all(_verificata(v, km_calcolati) for v in valori):  # un intervallo vale solo se tornano entrambi
            return m.group(0)
        rimossa = True
        return MARCATORE_DISTANZA

    nuovo = _DISTANZA.sub(sostituisci, testo)
    if rimossa:
        nuovo += "\n\n" + NOTA_DISTANZA_RIMOSSA
    return nuovo

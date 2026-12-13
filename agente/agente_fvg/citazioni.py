"""Verifica delle citazioni: il modello cita con etichette [F1], [F2]… e noi controlliamo
che ogni etichetta corrisponda a un passaggio davvero restituito da `cerca_luoghi` nel turno.

Flusso (un `RegistroFonti` per turno):
1. `etichetta_risultato` dà un'etichetta F<n> a ogni passaggio che il modello vede;
2. il modello scrive la risposta citando [F<n>];
3. `verifica` toglie le etichette inventate e rinumera quelle buone in [1], [2]…,
   restituendo anche l'elenco delle `Fonte` per l'interfaccia e le citazioni scartate.

Nota sul contratto 2: `citazioni_scartate` contiene le citazioni **come le ha scritte il modello**
(es. "F9", "M1"): un'etichetta inventata non corrisponde a nessun passaggio, quindi non ha un id.
"""
import copy
import re

from contratti_fvg.modelli import Fonte
from contratti_fvg.strumenti import e_errore

NOTA_CITAZIONE_RIMOSSA = "⚠️ Una citazione non verificabile è stata rimossa."

# Un gruppo che ha la FORMA di una citazione: [F1], [F1, F2], [f2], [M1], [1], [F1 F2]…
# Il modello a volte inventa marcatori simili ([M1], [1]): vanno riconosciuti per poterli togliere.
#   ([ \t]*)                 gruppo 1: spazi/tab davanti (NON a capo), tolti insieme al marcatore rimosso
#   \[\s*                    parentesi aperta ed eventuali spazi
#   ([A-Za-z]?\d{1,3}        gruppo 2: un "token" = lettera facoltativa + 1-3 cifre (F1, f2, M1, 1)
#     (?:[,\s]+[A-Za-z]?\d{1,3})*)  altri token, separati da virgole e/o spazi
#   \s*\]                    spazi e parentesi chiusa
#   (?!\()                    non seguita da "(": così i link Markdown [1](url) restano intatti
# Date ([2026-12-05]) e intervalli ([12-14]) non combaciano: il token non contiene "-" e ha al massimo 3 cifre.
_GRUPPO = r"([ \t]*)\[\s*([A-Za-z]?\d{1,3}(?:[,\s]+[A-Za-z]?\d{1,3})*)\s*\](?!\()"
# Un'etichetta SENZA parentesi: a volte il modello scrive «**F1**:» invece di «[F1]» (Qwen3, valutazione
# «discordanti» del 2026-12-06). Prima restava «F1» nel testo e l'elenco delle fonti era vuoto.
#   ([ \t]*)        gruppo 3: spazi davanti, tolti se l'etichetta è inventata e va rimossa
#   \b(F\d{1,3})\b  gruppo 4: solo «F» maiuscola + 1-3 cifre, parola a sé («f1», «AF1», «F1x» non combaciano)
_NUDA = r"([ \t]*)\b(F\d{1,3})\b"
# Le due forme in un'unica espressione: la numerazione segue l'ordine di comparsa nel testo.
_CITAZIONE = re.compile(f"{_GRUPPO}|{_NUDA}")
_TOKEN = re.compile(r"[A-Za-z]?\d{1,3}")


class RegistroFonti:
    def __init__(self) -> None:
        self._etichetta_per_id: dict[str, str] = {}  # id passaggio -> "F<n>"
        self._passaggio_per_etichetta: dict[str, dict] = {}  # "F<n>" -> passaggio

    def passaggi(self) -> dict[str, dict]:
        """I passaggi visti finora nel turno, per etichetta («F1»)."""
        return dict(self._passaggio_per_etichetta)

    def etichetta_risultato(self, risultato: dict) -> dict:
        """Restituisce una copia del risultato con "etichetta" su ogni passaggio.
        Risultati d'errore (o senza passaggi) tornano invariati."""
        if e_errore(risultato) or "risultati" not in risultato:
            return risultato
        copia = copy.deepcopy(risultato)  # l'originale non va toccato
        for passaggio in copia["risultati"]:
            id_ = passaggio["id"]
            if id_ not in self._etichetta_per_id:  # stesso id -> stessa etichetta
                self._etichetta_per_id[id_] = f"F{len(self._etichetta_per_id) + 1}"
            etichetta = self._etichetta_per_id[id_]
            self._passaggio_per_etichetta[etichetta] = passaggio
            passaggio["etichetta"] = etichetta
        return copia

    def verifica(self, testo: str) -> tuple[str, list[Fonte], list[str]]:
        """Rinumera le citazioni valide in [1], [2]… (ordine di prima citazione; anche le etichette
        scritte senza parentesi: «F1» → «[1]»),
        toglie quelle ignote (e i marcatori inventati come [M1] o [1]) e, se ne ha tolta qualcuna, aggiunge la nota in fondo.
        Restituisce (testo, fonti, citazioni scartate)."""
        fonti: list[Fonte] = []
        posizione: dict[str, int] = {}  # "F<n>" -> numero nella risposta (da 1)
        scartate: list[str] = []  # in ordine di comparsa, senza ripetizioni

        def sostituisci(m: re.Match) -> str:
            if m.group(4) is not None:  # etichetta senza parentesi: trattata come «[F<n>]»
                spazi, marcatore = m.group(3), m.group(4)
            else:
                spazi, marcatore = m.group(1), m.group(2)
            numeri: list[int] = []
            for token in _TOKEN.findall(marcatore):
                etichetta = token.upper()  # [f1] vale [F1]; [1] resta "1" e non è registrata
                passaggio = self._passaggio_per_etichetta.get(etichetta)
                if passaggio is None:  # etichetta inventata dal modello ([F9], [M1], [1]…)
                    if token not in scartate:
                        scartate.append(token)
                    continue
                if etichetta not in posizione:  # prima citazione: nuovo numero
                    # `documento` (contratto 2) è il titolo della pagina, cioè la località del passaggio.
                    fonti.append(Fonte(numero=len(fonti) + 1, id=passaggio["id"],
                                       documento=passaggio["localita"], sezione=passaggio["sezione"],
                                       url=passaggio["url"]))
                    posizione[etichetta] = len(fonti)
                if posizione[etichetta] not in numeri:  # [F1, F1] -> [1]
                    numeri.append(posizione[etichetta])
            if not numeri:  # gruppo vuoto: via anche gli spazi che lo precedevano
                return ""
            return f"{spazi}[{', '.join(map(str, numeri))}]"

        nuovo = _CITAZIONE.sub(sostituisci, testo)
        if scartate:
            nuovo += "\n\n" + NOTA_CITAZIONE_RIMOSSA
        return nuovo, fonti, scartate

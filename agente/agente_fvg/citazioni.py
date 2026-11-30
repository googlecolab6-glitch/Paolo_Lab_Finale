"""Verifica delle citazioni: il modello cita con etichette [F1], [F2]… e noi controlliamo
che ogni etichetta corrisponda a un passaggio davvero restituito da `cerca_luoghi` nel turno.

Flusso (un `RegistroFonti` per turno):
1. `etichetta_risultato` dà un'etichetta F<n> a ogni passaggio che il modello vede;
2. il modello scrive la risposta citando [F<n>];
3. `verifica` toglie le etichette inventate e rinumera quelle buone in [1], [2]…,
   restituendo anche l'elenco delle `Fonte` per l'interfaccia.
"""
import copy
import re

from contratti import Fonte

NOTA_CITAZIONE_RIMOSSA = "⚠️ Una citazione non verificabile è stata rimossa."

# Un gruppo di marcatori: [F1], [F1, F2], [F1,F2], con spazi liberi.
#   \[ \s*           parentesi aperta ed eventuali spazi
#   F\d+             la prima etichetta (F seguita da cifre)
#   (?:\s*,\s*F\d+)* zero o più etichette successive, separate da virgola
#   \s* \]           eventuali spazi e parentesi chiusa
# Davanti catturiamo anche gli spazi (gruppo 1), per poterli togliere insieme al
# marcatore quando questo viene eliminato ("X [F9]." -> "X.").
# [F1][F2] sono due gruppi consecutivi: la regex li trova uno alla volta.
_GRUPPO = re.compile(r"(\s*)(\[\s*F\d+(?:\s*,\s*F\d+)*\s*\])")
_ETICHETTA = re.compile(r"F\d+")


class RegistroFonti:
    def __init__(self) -> None:
        self._etichetta_per_id: dict[str, str] = {}  # id passaggio -> "F<n>"
        self._passaggio_per_etichetta: dict[str, dict] = {}  # "F<n>" -> passaggio

    def etichetta_risultato(self, risultato: dict) -> dict:
        """Restituisce una copia del risultato con "etichetta" su ogni passaggio.
        Risultati d'errore (o senza passaggi) tornano invariati."""
        if not risultato.get("ok") or "risultati" not in risultato:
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

    def verifica(self, testo: str) -> tuple[str, list[Fonte]]:
        """Rinumera le citazioni valide in [1], [2]… (ordine di prima citazione),
        toglie quelle ignote e, se ne ha tolta qualcuna, aggiunge la nota in fondo."""
        fonti: list[Fonte] = []
        posizione: dict[str, int] = {}  # "F<n>" -> numero nella risposta (da 1)
        rimossa = False

        def sostituisci(m: re.Match) -> str:
            nonlocal rimossa
            spazi, marcatore = m.group(1), m.group(2)
            numeri: list[int] = []
            for etichetta in _ETICHETTA.findall(marcatore):
                passaggio = self._passaggio_per_etichetta.get(etichetta)
                if passaggio is None:  # etichetta inventata dal modello
                    rimossa = True
                    continue
                if etichetta not in posizione:  # prima citazione: nuovo numero
                    fonti.append(Fonte(id=passaggio["id"], localita=passaggio["localita"],
                                       sezione=passaggio["sezione"], url=passaggio["url"]))
                    posizione[etichetta] = len(fonti)
                if posizione[etichetta] not in numeri:  # [F1, F1] -> [1]
                    numeri.append(posizione[etichetta])
            if not numeri:  # gruppo vuoto: via anche gli spazi che lo precedevano
                return ""
            return f"{spazi}[{', '.join(map(str, numeri))}]"

        nuovo = _GRUPPO.sub(sostituisci, testo)
        if rimossa:
            nuovo += "\n\n" + NOTA_CITAZIONE_RIMOSSA
        return nuovo, fonti

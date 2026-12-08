"""Doppioni per i test dell'agente."""
import copy
import re

from agente_fvg.modello import RispostaModello


class ModelloFinto:
    """Modello che segue un copione: ogni chiamata restituisce (o solleva) l'elemento successivo."""

    def __init__(self, copione: list[RispostaModello | Exception]):
        self.copione = list(copione)
        self.chiamate_ricevute: list[list[dict]] = []

    async def completa(self, messaggi: list[dict], strumenti: list[dict], su_testo=None) -> RispostaModello:
        # Copia profonda: l'agente continua ad aggiungere messaggi alla stessa lista.
        self.chiamate_ricevute.append(copy.deepcopy(messaggi))
        prossimo = self.copione.pop(0)
        if isinstance(prossimo, Exception):
            raise prossimo
        if su_testo is not None and prossimo.testo:
            # Come lo streaming vero: il testo a pezzi, una parola per pezzo con gli spazi che la seguono.
            for pezzo in re.findall(r"\s+|\S+\s*", prossimo.testo):
                await su_testo(pezzo)
        return prossimo


class StrumentiFinti:
    """Strumenti con risposte predefinite per nome; registra le chiamate ricevute."""

    def __init__(self, risposte: dict[str, list[dict | Exception]], elenco: list[dict] | None = None):
        self.risposte = {nome: list(r) for nome, r in risposte.items()}
        self._elenco = elenco
        self.chiamate: list[tuple[str, dict]] = []

    async def elenco(self) -> list[dict]:
        if self._elenco is not None:
            return self._elenco
        return [
            {"type": "function", "function": {"name": nome, "description": "", "parameters": {"type": "object"}}}
            for nome in ("cerca_luoghi", "meteo", "distanza")
        ]

    async def chiama(self, nome: str, argomenti: dict) -> dict:
        self.chiamate.append((nome, argomenti))
        if not self.risposte.get(nome):
            raise AssertionError(f"StrumentiFinti: nessuna risposta rimasta per '{nome}'")
        prossima = self.risposte[nome].pop(0)
        if isinstance(prossima, Exception):
            raise prossima
        return prossima

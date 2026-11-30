"""Doppioni per i test dell'agente."""
import copy

from agente_fvg.modello import RispostaModello


class ModelloFinto:
    """Modello che segue un copione: ogni chiamata restituisce (o solleva) l'elemento successivo."""

    def __init__(self, copione: list[RispostaModello | Exception]):
        self.copione = list(copione)
        self.chiamate_ricevute: list[list[dict]] = []

    async def completa(self, messaggi: list[dict], strumenti: list[dict]) -> RispostaModello:
        # Copia profonda: l'agente continua ad aggiungere messaggi alla stessa lista.
        self.chiamate_ricevute.append(copy.deepcopy(messaggi))
        prossimo = self.copione.pop(0)
        if isinstance(prossimo, Exception):
            raise prossimo
        return prossimo

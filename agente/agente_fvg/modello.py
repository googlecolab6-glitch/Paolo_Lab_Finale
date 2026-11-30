"""Client del modello (LM Studio, API compatibile OpenAI) e tipi scambiati con il ciclo dell'agente."""
from dataclasses import dataclass
from typing import Protocol

import httpx
import openai


@dataclass
class ChiamataRichiesta:
    id: str
    nome: str
    argomenti_grezzi: str  # stringa JSON così come arriva dal modello: la validazione è dell'agente


@dataclass
class RispostaModello:
    testo: str | None
    chiamate: list[ChiamataRichiesta]


class ModelloNonRaggiungibile(Exception):
    """LM Studio spento, irraggiungibile o troppo lento."""


class ModelloLento(ModelloNonRaggiungibile):
    """Il modello c'è ma non ha risposto entro TIMEOUT_MODELLO_S (stesso codice d'errore del contratto)."""


class Modello(Protocol):
    async def completa(self, messaggi: list[dict], strumenti: list[dict]) -> RispostaModello: ...


class ModelloLMStudio:
    def __init__(self, url: str, nome: str, temperatura: float, timeout_s: float,
                 http_client: httpx.AsyncClient | None = None):
        # max_retries=0: l'SDK per default riprova 2 volte con attesa; con LM Studio spento
        # vogliamo invece fallire subito e rispondere MODELLO_NON_RAGGIUNGIBILE.
        self._client = openai.AsyncOpenAI(base_url=url, api_key="lm-studio", timeout=timeout_s,
                                          max_retries=0, http_client=http_client)
        self._nome = nome
        self._temperatura = temperatura

    async def completa(self, messaggi: list[dict], strumenti: list[dict]) -> RispostaModello:
        parametri = {}
        if strumenti:  # alcuni modelli locali si confondono con "tools": []: la chiave si omette
            parametri["tools"] = strumenti
        try:
            risposta = await self._client.chat.completions.create(
                model=self._nome, messages=messaggi, temperature=self._temperatura, **parametri)
        except openai.APITimeoutError as e:  # prima: è sottoclasse di APIConnectionError
            raise ModelloLento(str(e)) from e
        except openai.APIConnectionError as e:
            raise ModelloNonRaggiungibile(str(e)) from e
        messaggio = risposta.choices[0].message
        chiamate = [ChiamataRichiesta(tc.id, tc.function.name, tc.function.arguments)
                    for tc in (messaggio.tool_calls or [])]
        return RispostaModello(testo=messaggio.content, chiamate=chiamate)

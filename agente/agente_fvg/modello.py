"""Client del modello (LM Studio, API compatibile OpenAI) e tipi scambiati con il ciclo dell'agente."""
from collections.abc import Awaitable, Callable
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
    """LM Studio spento o irraggiungibile."""


class ModelloLento(ModelloNonRaggiungibile):
    """Il modello c'è ma non ha risposto entro TIMEOUT_MODELLO_S (stesso codice d'errore del contratto)."""


# Riceve i pezzi di testo man mano che il modello li scrive (streaming).
SuTesto = Callable[[str], Awaitable[None]]


class Modello(Protocol):
    async def completa(self, messaggi: list[dict], strumenti: list[dict],
                       su_testo: SuTesto | None = None) -> RispostaModello: ...


class ModelloLMStudio:
    def __init__(self, url: str, nome: str, temperatura: float, timeout_s: float,
                 http_client: httpx.AsyncClient | None = None):
        # max_retries=0: l'SDK per default riprova 2 volte con attesa; con LM Studio spento
        # vogliamo invece fallire subito e rispondere MODELLO_NON_RAGGIUNGIBILE.
        self._client = openai.AsyncOpenAI(base_url=url, api_key="lm-studio", timeout=timeout_s,
                                          max_retries=0, http_client=http_client)
        self._nome = nome
        self._temperatura = temperatura

    async def completa(self, messaggi: list[dict], strumenti: list[dict],
                       su_testo: SuTesto | None = None) -> RispostaModello:
        """Senza `su_testo` una sola risposta JSON; con `su_testo` streaming, e ogni pezzo di testo va a `su_testo`."""
        parametri = {}
        if strumenti:  # alcuni modelli locali si confondono con "tools": []: la chiave si omette
            parametri["tools"] = strumenti
        try:
            if su_testo is not None:
                return await self._completa_in_streaming(messaggi, parametri, su_testo)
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

    async def _completa_in_streaming(self, messaggi: list[dict], parametri: dict,
                                     su_testo: SuTesto) -> RispostaModello:
        pezzi: list[str] = []
        # Le chiamate arrivano a pezzi, per `index`: id e nome nel primo pezzo, `arguments` da concatenare.
        parziali: dict[int, dict] = {}
        stream = await self._client.chat.completions.create(
            model=self._nome, messages=messaggi, temperature=self._temperatura, stream=True, **parametri)
        try:
            async for pezzo in stream:
                if not pezzo.choices:  # alcuni server chiudono con un pezzo senza scelte (solo `usage`)
                    continue
                delta = pezzo.choices[0].delta
                # Il ragionamento di Qwen3 arriva in `reasoning_content`: non si legge, quindi non si mostra.
                if delta.content:
                    pezzi.append(delta.content)
                    await su_testo(delta.content)
                for tc in delta.tool_calls or []:
                    p = parziali.setdefault(tc.index, {"id": None, "nome": None, "argomenti": []})
                    if tc.id and p["id"] is None:
                        p["id"] = tc.id
                    if tc.function is not None:
                        if tc.function.name and p["nome"] is None:
                            p["nome"] = tc.function.name
                        if tc.function.arguments:
                            p["argomenti"].append(tc.function.arguments)
        # Durante la lettura gli errori di rete possono arrivare da httpx senza la traduzione dell'SDK.
        except httpx.TimeoutException as e:  # prima: è sottoclasse di TransportError
            raise ModelloLento(str(e)) from e
        except httpx.TransportError as e:
            raise ModelloNonRaggiungibile(str(e)) from e
        finally:
            await stream.close()
        chiamate = [ChiamataRichiesta(p["id"] or f"call_{i}", p["nome"] or "", "".join(p["argomenti"]))
                    for i, p in sorted(parziali.items())]
        return RispostaModello(testo="".join(pezzi) or None, chiamate=chiamate)

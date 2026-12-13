"""Chiamata al modello linguistico (LM Studio, API compatibile OpenAI).

Il grafo dipende solo dal protocollo `Modello`: nei test si usa un modello finto con risposte scritte a mano.
"""

from __future__ import annotations

import json
import re
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Protocol

import openai

from agent.errori import MODELLO_NON_DISPONIBILE, ErroreAgente

# Token massimi della risposta. Sul PC di prova il modello genera 2-4 token/s: il limite, insieme alla richiesta
# di ~120 parole nel prompt, serve a tenere la richiesta entro AGENT_SCADENZA_SECONDI.
MAX_TOKEN_RISPOSTA = 400


@dataclass
class ChiamataStrumento:
    id: str
    nome: str
    argomenti_grezzi: str   # come li ha scritti il modello (stringa JSON)


@dataclass
class RispostaModello:
    testo: str | None
    chiamate: list[ChiamataStrumento] = field(default_factory=list)
    durata_ms: int = 0
    token_prompt: int | None = None     # dall'usage di LM Studio, per le misure
    token_risposta: int | None = None

    def come_messaggio(self) -> dict[str, Any]:
        """Messaggio "assistant" da rimettere nella cronologia, nel formato OpenAI."""
        messaggio: dict[str, Any] = {"role": "assistant", "content": self.testo or ""}
        if self.chiamate:
            messaggio["tool_calls"] = [
                {"id": c.id, "type": "function", "function": {"name": c.nome, "arguments": c.argomenti_grezzi}}
                for c in self.chiamate]
        return messaggio


class Modello(Protocol):
    async def completa(self, messaggi: list[dict], strumenti: list[dict], timeout: float) -> RispostaModello: ...


# Rete di sicurezza: alcuni modelli Qwen, ogni tanto, scrivono la tool call nel testo invece che nel campo
# tool_calls. Nel Task 0 non è mai successo (0 su 24), ma se succede la recuperiamo invece di mostrarla.
_TOOL_CALL_NEL_TESTO = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL)


def recupera_chiamate_dal_testo(testo: str) -> list[ChiamataStrumento]:
    chiamate = []
    for blocco in _TOOL_CALL_NEL_TESTO.findall(testo or ""):
        try:
            dati = json.loads(blocco)
            chiamate.append(ChiamataStrumento(id=f"testo_{uuid.uuid4().hex[:8]}", nome=str(dati["name"]),
                                              argomenti_grezzi=json.dumps(dati.get("arguments", {}))))
        except (ValueError, KeyError, TypeError):
            continue
    return chiamate


class ModelloOpenAI:
    """Modello servito da LM Studio tramite l'API /v1/chat/completions."""

    def __init__(self, base_url: str, api_key: str, nome_modello: str) -> None:
        # max_retries=0: niente tentativi automatici, i tempi li governa la scadenza dell'agente.
        self._client = openai.AsyncOpenAI(base_url=base_url, api_key=api_key, max_retries=0)
        self._nome = nome_modello
        self._base_url = base_url

    async def completa(self, messaggi: list[dict], strumenti: list[dict], timeout: float) -> RispostaModello:
        inizio = time.monotonic()
        try:
            r = await self._client.chat.completions.create(
                model=self._nome, messages=messaggi, tools=strumenti or openai.NOT_GIVEN,
                tool_choice="auto" if strumenti else openai.NOT_GIVEN,
                temperature=0, max_tokens=MAX_TOKEN_RISPOSTA, timeout=timeout)
        except openai.APITimeoutError:
            raise ErroreAgente(MODELLO_NON_DISPONIBILE,
                               f"Il modello non ha risposto entro {timeout:.0f} secondi.") from None
        except openai.APIConnectionError:
            raise ErroreAgente(MODELLO_NON_DISPONIBILE,
                               f"LM Studio non risponde su {self._base_url}: è avviato con il server attivo?") from None
        except openai.APIStatusError as e:
            raise ErroreAgente(MODELLO_NON_DISPONIBILE,
                               f"LM Studio ha risposto con errore {e.status_code} (modello '{self._nome}' "
                               f"caricato?): {str(e)[:200]}") from None
        durata = int((time.monotonic() - inizio) * 1000)
        if not r.choices:
            raise ErroreAgente(MODELLO_NON_DISPONIBILE, "Il modello ha restituito una risposta vuota.")
        m = r.choices[0].message
        chiamate = [ChiamataStrumento(id=c.id or f"call_{uuid.uuid4().hex[:8]}", nome=c.function.name,
                                      argomenti_grezzi=c.function.arguments or "{}")
                    for c in (m.tool_calls or []) if getattr(c, "function", None)]
        testo = m.content
        if not chiamate and testo:
            chiamate = recupera_chiamate_dal_testo(testo)
            if chiamate:
                testo = _TOOL_CALL_NEL_TESTO.sub("", testo).strip() or None
        uso = getattr(r, "usage", None)
        return RispostaModello(testo=testo, chiamate=chiamate, durata_ms=durata,
                               token_prompt=getattr(uso, "prompt_tokens", None),
                               token_risposta=getattr(uso, "completion_tokens", None))

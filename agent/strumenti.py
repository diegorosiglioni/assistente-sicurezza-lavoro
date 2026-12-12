"""Collegamento agli strumenti del server MCP e regole sui loro risultati.

- `StrumentiMCP`: client MCP (streamable HTTP) aperto per la durata di una richiesta /chat.
- `esito()`: regola del campo `esito` di /chat (contratto, sezione 3).
- `per_il_modello()`: versione compatta del risultato da dare al modello (il contesto è di 8192 token).
"""

from __future__ import annotations

import json
from typing import Any, Protocol

from mcp import Client

from agent.errori import MCP_NON_DISPONIBILE, ErroreAgente

# Lunghezza massima del testo di ogni passaggio di cerca_normativa passato al modello: meno token da
# elaborare a ogni chiamata (sul PC di prova il prompt si elabora a 15-70 token/s).
MAX_CARATTERI_PASSAGGIO = 700


class Strumenti(Protocol):
    async def elenco(self) -> list[dict]: ...
    async def chiama(self, nome: str, argomenti: dict, timeout: float) -> dict: ...


def _errore(codice: str, messaggio: str) -> dict:
    return {"errore": {"codice": codice, "messaggio": messaggio}}


class StrumentiMCP:
    """Uso: `async with StrumentiMCP(url) as s: ...`. Accetta anche un MCPServer (test in-process)."""

    def __init__(self, destinazione: Any) -> None:
        self._client = Client(destinazione)
        self._definizioni: list[dict] = []

    async def __aenter__(self) -> StrumentiMCP:
        try:
            await self._client.__aenter__()
            elenco = await self._client.list_tools()
        except Exception as e:
            raise ErroreAgente(MCP_NON_DISPONIBILE,
                               f"Server MCP non raggiungibile: {type(e).__name__}: {e}") from None
        # Definizioni degli strumenti nel formato "tools" dell'API OpenAI.
        self._definizioni = [{"type": "function", "function": {
            "name": t.name, "description": t.description or "", "parameters": t.input_schema}}
            for t in elenco.tools]
        return self

    async def __aexit__(self, *dettagli: Any) -> None:
        try:
            await self._client.__aexit__(*dettagli)
        except Exception:
            pass  # chiusura della connessione: un errore qui non deve coprire la risposta

    async def elenco(self) -> list[dict]:
        return self._definizioni

    async def chiama(self, nome: str, argomenti: dict, timeout: float) -> dict:
        try:
            r = await self._client.call_tool(nome, argomenti, read_timeout_seconds=timeout)
        except Exception as e:
            raise ErroreAgente(MCP_NON_DISPONIBILE,
                               f"Chiamata allo strumento {nome} fallita: {type(e).__name__}: {e}") from None
        testo = " ".join(getattr(c, "text", "") for c in r.content).strip()
        if r.is_error:
            # Strumento sconosciuto o argomenti di tipo sbagliato: l'SDK rifiuta la chiamata.
            return _errore("CHIAMATA_NON_VALIDA", testo or "chiamata rifiutata dal server MCP")
        if isinstance(r.structured_content, dict):
            return r.structured_content
        try:
            return json.loads(testo)
        except ValueError:
            return _errore("CHIAMATA_NON_VALIDA", f"risultato non leggibile: {testo[:200]}")


def esito(nome: str, risultato: dict) -> str:
    """Regola del contratto: "vuoto" se non ha trovato nulla, "errore" per ogni altro errore, altrimenti "ok"."""
    errore = risultato.get("errore")
    if errore:
        return "vuoto" if errore.get("codice") == "NESSUN_RISULTATO" else "errore"
    if nome == "cerca_normativa" and not risultato.get("risultati"):
        return "vuoto"
    return "ok"


def per_il_modello(nome: str, risultato: dict) -> str:
    """JSON compatto del risultato: per cerca_normativa solo i campi utili a rispondere e citare."""
    if nome == "cerca_normativa" and risultato.get("risultati"):
        passaggi = []
        for r in risultato["risultati"]:
            testo = r.get("testo") or ""
            if len(testo) > MAX_CARATTERI_PASSAGGIO:
                testo = testo[:MAX_CARATTERI_PASSAGGIO] + " [...]"
            passaggi.append({"fonte": r.get("fonte"), "testo": testo, "punteggio": r.get("punteggio")})
        risultato = {"risultati": passaggi, "errore": None}
    return json.dumps(risultato, ensure_ascii=False)

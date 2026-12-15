"""API HTTP dell'agente per l'app: POST /chat e GET /health (contratto, sezione 3).

Avvio (dalla radice della repo):  python -m agent.main
Variabili: AGENT_PORT, LLM_*, AGENT_MAX_ITERAZIONI, AGENT_SCADENZA_SECONDI, MCP_URL (vedi .env.example).
"""

from __future__ import annotations

import logging
import os
import sys
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator

from agent.config import ConfigurazioneNonValida, Impostazioni
from agent.grafo import esegui
from agent.modello import Modello, ModelloOpenAI
from agent.strumenti import Strumenti, StrumentiMCP


class Messaggio(BaseModel):
    ruolo: Literal["utente", "assistente"]
    contenuto: str


class RichiestaChat(BaseModel):
    conversazione_id: str | None = None
    messaggi: list[Messaggio] = Field(min_length=1)

    @field_validator("messaggi")
    @classmethod
    def ultimo_dell_utente(cls, messaggi: list[Messaggio]) -> list[Messaggio]:
        if messaggi[-1].ruolo != "utente":
            raise ValueError("l'ultimo messaggio deve essere dell'utente")
        if not messaggi[-1].contenuto.strip():
            raise ValueError("l'ultimo messaggio è vuoto")
        return messaggi


def crea_app(imp: Impostazioni, modello: Modello,
             apri_strumenti: Callable[[], AbstractAsyncContextManager[Strumenti]]) -> FastAPI:
    """Le dipendenze si passano da fuori: nei test si usano un modello finto e il server MCP in-process."""
    app = FastAPI(title="Agente sicurezza sul lavoro")

    @app.post("/chat")
    async def chat(richiesta: RichiestaChat) -> dict:
        # Richiesta malformata → 422 (lo fa FastAPI). Ogni altro problema → HTTP 200 con il campo errore.
        messaggi = [m.model_dump() for m in richiesta.messaggi]
        return await esegui(messaggi, modello, apri_strumenti, imp)

    @app.get("/health")
    async def salute() -> dict:
        return {"stato": "ok"}

    return app


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        imp = Impostazioni.da_ambiente()
        porta = int(os.getenv("AGENT_PORT", ""))
    except (ConfigurazioneNonValida, ValueError) as e:
        print(f"Errore di configurazione: {e or 'AGENT_PORT mancante o non numerica'}", file=sys.stderr)
        return 2
    modello = ModelloOpenAI(imp.llm_base_url, imp.llm_api_key, imp.llm_model)
    app = crea_app(imp, modello, lambda: StrumentiMCP(imp.mcp_url))

    import uvicorn

    uvicorn.run(app, host=os.getenv("AGENT_HOST", "0.0.0.0"), port=porta)
    return 0


if __name__ == "__main__":
    sys.exit(main())

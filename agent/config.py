"""Configurazione dell'agente, letta solo da variabili d'ambiente (vedi .env.example)."""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigurazioneNonValida(Exception):
    """Variabile d'ambiente mancante o non valida: il servizio non può partire."""


def _testo(nome: str) -> str:
    valore = os.getenv(nome, "").strip()
    if not valore:
        raise ConfigurazioneNonValida(f"variabile d'ambiente {nome} mancante")
    return valore


def _numero(nome: str) -> float:
    try:
        valore = float(_testo(nome))
    except ValueError:
        raise ConfigurazioneNonValida(f"variabile d'ambiente {nome} non numerica") from None
    if valore <= 0:
        raise ConfigurazioneNonValida(f"variabile d'ambiente {nome} deve essere positiva")
    return valore


@dataclass(frozen=True)
class Impostazioni:
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    llm_timeout_secondi: float     # limite di UNA chiamata al modello
    max_iterazioni: int            # chiamate al modello per richiesta
    scadenza_secondi: float        # limite COMPLESSIVO di una richiesta /chat
    mcp_url: str

    @classmethod
    def da_ambiente(cls) -> Impostazioni:
        return cls(
            llm_base_url=_testo("LLM_BASE_URL"),
            llm_api_key=os.getenv("LLM_API_KEY", "").strip() or "lm-studio",  # LM Studio non verifica la chiave
            llm_model=_testo("LLM_MODEL"),
            llm_timeout_secondi=_numero("LLM_TIMEOUT_SECONDI"),
            max_iterazioni=int(_numero("AGENT_MAX_ITERAZIONI")),
            scadenza_secondi=_numero("AGENT_SCADENZA_SECONDI"),
            mcp_url=_testo("MCP_URL"),
        )

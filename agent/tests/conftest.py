"""Fixture dell'agente: modello finto con risposte scritte a mano e server MCP vero in-process."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path

import pytest

from agent.config import Impostazioni
from agent.modello import ChiamataStrumento, RispostaModello
from agent.strumenti import StrumentiMCP
from mcp_server.server import server

RADICE = Path(__file__).resolve().parents[2]
DATA_RIF = date(2026, 12, 11)


def chiamata(nome: str, **argomenti) -> ChiamataStrumento:
    return ChiamataStrumento(id=f"call_{nome}_{len(argomenti)}_{abs(hash(json.dumps(argomenti, sort_keys=True))) % 10**6}",
                             nome=nome, argomenti_grezzi=json.dumps(argomenti))


def strumento(*chiamate: ChiamataStrumento) -> RispostaModello:
    return RispostaModello(testo=None, chiamate=list(chiamate), durata_ms=5)


def finale(t: str) -> RispostaModello:
    return RispostaModello(testo=t, durata_ms=5)


class ModelloFinto:
    """Restituisce in ordine le risposte preparate. Una funzione riceve i messaggi e restituisce la risposta."""

    def __init__(self, *risposte: RispostaModello | Callable[[list[dict]], RispostaModello], attesa: float = 0):
        self.risposte = list(risposte)
        self.ricevuti: list[list[dict]] = []
        self.strumenti_ricevuti: list[list[dict]] = []
        self.attesa = attesa

    async def completa(self, messaggi: list[dict], strumenti: list[dict], timeout: float) -> RispostaModello:
        self.ricevuti.append([dict(m) for m in messaggi])
        self.strumenti_ricevuti.append(strumenti)
        if self.attesa:
            await asyncio.sleep(self.attesa)
        if not self.risposte:
            raise AssertionError("il modello finto ha esaurito le risposte")
        r = self.risposte.pop(0)
        return r(messaggi) if callable(r) else r


def risultati_strumenti(messaggi: list[dict]) -> list[dict]:
    """Contenuti dei messaggi "tool" (quello che il modello ha visto)."""
    return [json.loads(m["content"]) for m in messaggi if m["role"] == "tool"]


@pytest.fixture(scope="session")
def db_registro(tmp_path_factory) -> Path:
    db = tmp_path_factory.mktemp("registro_agente") / "registro.sqlite"
    subprocess.run([sys.executable, str(RADICE / "data/registro/genera_registro.py"), "--db", str(db),
                    "--data-riferimento", DATA_RIF.isoformat()], check=True, capture_output=True)
    return db


@pytest.fixture
def ambiente(db_registro, monkeypatch):
    monkeypatch.setenv("REGISTRO_DB_PATH", str(db_registro))
    monkeypatch.delenv("RETRIEVAL_MOCK_GUASTO", raising=False)
    monkeypatch.delenv("RETRIEVAL_SOGLIA_PUNTEGGIO", raising=False)


@pytest.fixture
def imp() -> Impostazioni:
    return Impostazioni(llm_base_url="http://modello.finto/v1", llm_api_key="x", llm_model="finto",
                        llm_timeout_secondi=60, max_iterazioni=6, scadenza_secondi=150, mcp_url="in-process")


@pytest.fixture
def apri_strumenti(ambiente):
    return lambda: StrumentiMCP(server)

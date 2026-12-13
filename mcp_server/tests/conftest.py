"""Fixture comuni: un registro generato con lo script vero, a una data di riferimento fissa."""

import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

RADICE = Path(__file__).resolve().parents[2]
SCRIPT_SEED = RADICE / "data" / "registro" / "genera_registro.py"
DATA_RIF = date(2026, 12, 11)


@pytest.fixture(scope="session")
def db_registro(tmp_path_factory) -> Path:
    """Genera il registro lanciando genera_registro.py come file, come si fa a mano e nel container."""
    db = tmp_path_factory.mktemp("registro") / "registro.sqlite"
    esito = subprocess.run(
        [sys.executable, str(SCRIPT_SEED), "--db", str(db), "--data-riferimento", DATA_RIF.isoformat()],
        capture_output=True, text=True, check=False,
    )
    assert esito.returncode == 0, esito.stderr
    return db


def pytest_configure(config):
    config.addinivalue_line("markers", "retrieval_vero: usa retrieval/search.py vero, senza il retrieval finto")


@pytest.fixture(autouse=True)
def retrieval_finto(request, monkeypatch):
    """Sostituisce cerca_normativa vera (Qdrant + LM Studio) con quella finta di mcp_server/tests/retrieval_finto.py.

    Il server MCP la importa a ogni chiamata (`from retrieval.search import cerca_normativa`), quindi vede la
    sostituzione. I test marcati `retrieval_vero` usano invece il codice vero di Diego.
    """
    if request.node.get_closest_marker("retrieval_vero"):
        return
    import retrieval.search

    from mcp_server.tests import retrieval_finto
    monkeypatch.setattr(retrieval.search, "cerca_normativa", retrieval_finto.cerca_normativa)

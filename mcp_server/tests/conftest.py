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

"""Configurazione letta dalle variabili d'ambiente (vedi .env.example nella radice della repo)."""
import os
from pathlib import Path

CONVERSAZIONI_DB_PATH = os.getenv("CONVERSAZIONI_DB_PATH", "conversazioni.sqlite")
DATABASE_URL = f"sqlite:///{CONVERSAZIONI_DB_PATH}"
AGENTE_URL = os.getenv("AGENT_URL", "http://localhost:8002")
AGENTE_TIMEOUT = float(os.getenv("AGENT_TIMEOUT_SECONDI", "180"))
# Cartella delle pagine statiche: in locale è app/frontend/static, nel container la imposta il Dockerfile.
FRONTEND_DIR = os.getenv(
    "FRONTEND_DIR", str(Path(__file__).resolve().parents[2] / "frontend" / "static")
)

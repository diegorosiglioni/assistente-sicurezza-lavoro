"""Collegamento al database delle conversazioni (file SQLite)."""
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import CONVERSAZIONI_DB_PATH, DATABASE_URL

# Crea la cartella del file (es. /data/app) se non esiste ancora.
Path(CONVERSAZIONI_DB_PATH).parent.mkdir(parents=True, exist_ok=True)

# check_same_thread=False: FastAPI esegue le richieste su thread diversi.
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """Dipendenza FastAPI: apre una sessione per la richiesta e la chiude alla fine."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

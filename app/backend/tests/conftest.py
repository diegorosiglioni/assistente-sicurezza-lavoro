"""Fixture comuni: back-end collegato a un database SQLite in memoria."""
import os
import sys
import tempfile
from pathlib import Path

# Rende importabile il pacchetto "app" anche lanciando pytest dalla radice del progetto.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Va impostato prima di importare l'app: il file vero non viene usato (i test usano un DB in memoria).
os.environ["CONVERSAZIONI_DB_PATH"] = str(Path(tempfile.gettempdir()) / "prova_conversazioni.sqlite")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app


@pytest.fixture
def client():
    # StaticPool: tutte le sessioni usano la stessa connessione, quindi lo stesso DB in memoria.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    SessioneProva = sessionmaker(bind=engine)

    def get_db_prova():
        db = SessioneProva()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = get_db_prova
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

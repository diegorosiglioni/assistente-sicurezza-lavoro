"""Back-end: API delle conversazioni sotto /api e pagine dell'interfaccia sotto /."""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.client_agente import AgenteNonDisponibile, chiama_agente, stato_agente
from app.config import FRONTEND_DIR
from app.db import Base, engine, get_db
from app.modelli import TITOLO_PREDEFINITO, Conversazione, Messaggio, adesso
from app.schemi import (
    ConversazioneBreve,
    ConversazioneCompleta,
    MessaggioOut,
    NuovoMessaggio,
    NuovoTitolo,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Crea le tabelle se non esistono (niente migrazioni: progetto didattico).
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Assistente sicurezza – app", lifespan=lifespan)

# Ruoli salvati nel DB -> ruoli del contratto /chat. I messaggi "errore" non vanno all'agente.
RUOLI_AGENTE = {"user": "utente", "assistant": "assistente"}


def trova_conversazione(db: Session, id: int) -> Conversazione:
    conversazione = db.get(Conversazione, id)
    if conversazione is None:
        raise HTTPException(status_code=404, detail="Conversazione non trovata")
    return conversazione


@app.post("/api/conversazioni", status_code=201, response_model=ConversazioneBreve)
def crea_conversazione(db: Session = Depends(get_db)):
    conversazione = Conversazione()
    db.add(conversazione)
    db.commit()
    db.refresh(conversazione)
    return conversazione


@app.get("/api/conversazioni", response_model=list[ConversazioneBreve])
def elenco_conversazioni(db: Session = Depends(get_db)):
    query = select(Conversazione).order_by(
        Conversazione.aggiornata_il.desc(), Conversazione.id.desc()
    )
    return db.scalars(query).all()


@app.get("/api/conversazioni/{id}", response_model=ConversazioneCompleta)
def dettaglio_conversazione(id: int, db: Session = Depends(get_db)):
    return trova_conversazione(db, id)


@app.patch("/api/conversazioni/{id}", response_model=ConversazioneBreve)
def rinomina_conversazione(id: int, nuovo: NuovoTitolo, db: Session = Depends(get_db)):
    # aggiornata_il non cambia: rinominare non sposta la conversazione in cima all'elenco.
    conversazione = trova_conversazione(db, id)
    conversazione.titolo = nuovo.titolo
    db.commit()
    db.refresh(conversazione)
    return conversazione


@app.delete("/api/conversazioni/{id}", status_code=204)
def elimina_conversazione(id: int, db: Session = Depends(get_db)):
    db.delete(trova_conversazione(db, id))
    db.commit()


@app.post("/api/conversazioni/{id}/messaggi")
def invia_messaggio(id: int, nuovo: NuovoMessaggio, db: Session = Depends(get_db)):
    conversazione = trova_conversazione(db, id)

    # Cronologia per l'agente: solo domande e risposte di questa conversazione, senza gli errori.
    messaggi = [
        {"ruolo": RUOLI_AGENTE[m.ruolo], "contenuto": m.contenuto}
        for m in conversazione.messaggi
        if m.ruolo in RUOLI_AGENTE
    ]
    messaggi.append({"ruolo": "utente", "contenuto": nuovo.testo})

    # Titolo automatico dal primo messaggio, ma solo se l'utente non l'ha già rinominata.
    if not conversazione.messaggi and conversazione.titolo == TITOLO_PREDEFINITO:
        conversazione.titolo = nuovo.testo[:50]
    utente = Messaggio(conversazione=conversazione, ruolo="user", contenuto=nuovo.testo)
    db.add(utente)
    db.commit()

    try:
        dati = chiama_agente(str(conversazione.id), messaggi)
        risposta = Messaggio(
            conversazione=conversazione,
            ruolo="assistant",
            contenuto=dati["risposta"],
            fonti=dati["fonti"],
            strumenti=dati["strumenti"],
        )
    except AgenteNonDisponibile as errore:
        risposta = Messaggio(conversazione=conversazione, ruolo="errore", contenuto=str(errore))

    db.add(risposta)
    conversazione.aggiornata_il = adesso()
    db.commit()
    return {
        "utente": MessaggioOut.model_validate(utente),
        "risposta": MessaggioOut.model_validate(risposta),
    }


@app.get("/api/health")
def salute(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        database = True
    except Exception:
        database = False
    stato = stato_agente()
    return {
        "backend": "ok",
        "database": database,
        "agente": isinstance(stato, dict) and stato.get("stato") == "ok",
    }


# Va montato per ultimo: le rotte /api sopra hanno la precedenza sulle pagine statiche.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

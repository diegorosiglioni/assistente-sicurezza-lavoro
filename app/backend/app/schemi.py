"""Forma dei dati in ingresso e in uscita dalle API."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator


class ConversazioneBreve(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titolo: str
    aggiornata_il: datetime


class MessaggioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ruolo: str
    contenuto: str
    fonti: list
    strumenti: list
    creato_il: datetime


class ConversazioneCompleta(ConversazioneBreve):
    messaggi: list[MessaggioOut]


class NuovoTitolo(BaseModel):
    titolo: str

    @field_validator("titolo")
    @classmethod
    def valido(cls, valore: str) -> str:
        valore = valore.strip()
        if not valore:
            raise ValueError("il titolo non può essere vuoto")
        if len(valore) > 100:  # lunghezza della colonna nel DB
            raise ValueError("il titolo può avere al massimo 100 caratteri")
        return valore


class NuovoMessaggio(BaseModel):
    testo: str

    @field_validator("testo")
    @classmethod
    def non_vuoto(cls, valore: str) -> str:
        valore = valore.strip()
        if not valore:
            raise ValueError("il messaggio non può essere vuoto")
        return valore

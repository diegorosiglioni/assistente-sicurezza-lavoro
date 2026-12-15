"""Tabelle del database: conversazioni e relativi messaggi."""
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


TITOLO_PREDEFINITO = "Nuova conversazione"


def adesso():
    return datetime.now(timezone.utc)


class Conversazione(Base):
    __tablename__ = "conversazioni"

    id: Mapped[int] = mapped_column(primary_key=True)
    titolo: Mapped[str] = mapped_column(String(100), default=TITOLO_PREDEFINITO)
    creata_il: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=adesso)
    aggiornata_il: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=adesso)

    messaggi: Mapped[list["Messaggio"]] = relationship(
        back_populates="conversazione",
        cascade="all, delete-orphan",
        order_by="Messaggio.id",
    )


class Messaggio(Base):
    __tablename__ = "messaggi"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversazione_id: Mapped[int] = mapped_column(
        ForeignKey("conversazioni.id", ondelete="CASCADE")
    )
    ruolo: Mapped[str] = mapped_column(String(20))  # user | assistant | errore
    contenuto: Mapped[str] = mapped_column(Text)
    fonti: Mapped[list] = mapped_column(JSON, default=list)
    strumenti: Mapped[list] = mapped_column(JSON, default=list)
    creato_il: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=adesso)

    conversazione: Mapped[Conversazione] = relationship(back_populates="messaggi")

"""Strumento `calcola_scadenza`: calcolo deterministico della scadenza di un corso.

Contratto: docs/contratti.md, sezione 2. Il calcolo è fatto qui, mai dal modello.
Lo strumento non solleva eccezioni: gli errori tornano nel campo `errore`.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

# Un corso è "in scadenza" se mancano da 0 a GIORNI_PREAVVISO giorni, estremi compresi.
GIORNI_PREAVVISO = 60

_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def oggi() -> date:
    """Data corrente: unico punto in cui il server legge l'orologio (comodo da sostituire nei test)."""
    return date.today()


def leggi_data(valore: Any) -> date | None:
    """Interpreta una data ISO AAAA-MM-GG; restituisce None se non è valida o non esiste (es. 2025-02-30)."""
    if not isinstance(valore, str) or not _ISO.match(valore.strip()):
        return None
    try:
        return date.fromisoformat(valore.strip())
    except ValueError:
        return None


def aggiungi_anni(d: date, anni: int) -> date:
    """Aggiunge `anni` anni a una data; il 29/02 diventa 28/02 se l'anno di arrivo non è bisestile."""
    try:
        return d.replace(year=d.year + anni)
    except ValueError:
        return d.replace(year=d.year + anni, day=28)


def _leggi_anni(valore: Any) -> int | None:
    """Accetta un intero positivo (anche scritto come stringa "5" o come 5.0); altrimenti None."""
    if isinstance(valore, bool):
        return None
    if isinstance(valore, str) and valore.strip().isdigit():
        valore = int(valore.strip())
    if isinstance(valore, float) and valore.is_integer():
        valore = int(valore)
    if isinstance(valore, int) and valore > 0:
        return valore
    return None


def _errore(messaggio: str) -> dict:
    return {"data_scadenza": None, "stato": None, "giorni_residui": None,
            "errore": {"codice": "DATA_NON_VALIDA", "messaggio": messaggio}}


def calcola_scadenza(data_corso: Any, validita_anni: Any, data_riferimento: Any = None) -> dict:
    """Calcola data di scadenza, stato (valido / in_scadenza / scaduto) e giorni residui di un corso."""
    corso = leggi_data(data_corso)
    if corso is None:
        return _errore(f"data_corso non valida: {data_corso!r} (formato AAAA-MM-GG, data esistente).")

    if validita_anni is None:
        return _errore("validita_anni assente: il corso non ha scadenza (es. formazione generale), "
                       "non serve calcolarla.")
    anni = _leggi_anni(validita_anni)
    if anni is None:
        return _errore(f"validita_anni non valida: {validita_anni!r} (serve un intero positivo).")

    if data_riferimento is None or (isinstance(data_riferimento, str) and not data_riferimento.strip()):
        rif = oggi()
    else:
        rif = leggi_data(data_riferimento)
        if rif is None:
            return _errore(f"data_riferimento non valida: {data_riferimento!r} (formato AAAA-MM-GG).")

    if corso > rif:
        return _errore(f"data_corso {corso.isoformat()} successiva alla data di riferimento "
                       f"{rif.isoformat()}: un corso non può essere svolto nel futuro.")

    try:
        scadenza = aggiungi_anni(corso, anni)
    except (ValueError, OverflowError):
        return _errore(f"validita_anni troppo grande: {anni}.")

    giorni = (scadenza - rif).days
    if giorni < 0:
        stato = "scaduto"
    elif giorni <= GIORNI_PREAVVISO:
        stato = "in_scadenza"
    else:
        stato = "valido"
    return {"data_scadenza": scadenza.isoformat(), "stato": stato, "giorni_residui": giorni, "errore": None}

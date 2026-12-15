"""Strumento `registro_formazione`: legge dal registro SQLite i dati di formazione di un dipendente.

Contratto: docs/contratti.md, sezione 2 (con le aggiunte proposte in agent/docs/proposta-contratto.md:
`validita_anni` nullable e `attrezzature_senza_corso`). Lo strumento non solleva eccezioni: gli errori
tornano nel campo `errore`.

Il registro si genera con data/registro/genera_registro.py; il percorso è in REGISTRO_DB_PATH.
"""

from __future__ import annotations

import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

# Attrezzature che richiedono un corso specifico (abilitazione), con il tipo di corso corrispondente.
# Tabella fissa: il confronto con i corsi svolti è fatto dal codice, non dal modello.
CORSO_PER_ATTREZZATURA: dict[str, str] = {
    "carrello elevatore": "Formazione carrello elevatore",
    "piattaforma di lavoro elevabile": "Formazione PLE",
    "gru per autocarro": "Formazione gru per autocarro",
}

# Parole che il modello a volte lascia nel nome ("il signor Rossi") e che non fanno parte del nome.
_PAROLE_IGNORATE = {"il", "la", "sig", "signor", "signore", "signora", "sigra", "dott", "dottor",
                    "dottore", "dottoressa", "dipendente", "lavoratore", "lavoratrice"}
_ID = re.compile(r"^d\d+$")


def _errore(codice: str, messaggio: str, **extra: Any) -> dict:
    return {"dipendente": None, "errore": {"codice": codice, "messaggio": messaggio, **extra}}


def _normalizza(testo: str) -> list[str]:
    """Minuscole, punteggiatura tolta (tranne l'apostrofo), parole di cortesia scartate."""
    parole = re.sub(r"[^\w']+", " ", testo.casefold()).split()
    return [p for p in parole if p not in _PAROLE_IGNORATE]


def _cerca(con: sqlite3.Connection, richiesta: str) -> list[sqlite3.Row]:
    """Restituisce i dipendenti che corrispondono alla richiesta (identificativo, cognome, nome o entrambi)."""
    parole = _normalizza(richiesta)
    if not parole:
        return []
    tutti = con.execute("SELECT id, nome, cognome, mansione FROM dipendenti ORDER BY id").fetchall()

    if len(parole) == 1 and _ID.match(parole[0]):
        return [r for r in tutti if r["id"].casefold() == parole[0]]

    if len(parole) == 1:
        # Prima il cognome; solo se nessun cognome corrisponde si prova il nome ("Mario").
        per_cognome = [r for r in tutti if _normalizza(r["cognome"]) == parole]
        return per_cognome or [r for r in tutti if _normalizza(r["nome"]) == parole]

    # Più parole: nome e cognome completi, in qualsiasi ordine ("Paolo Rossi" o "Rossi Paolo").
    # "Paolo Neri" non deve diventare "Paolo Rossi": niente corrispondenze parziali.
    return [r for r in tutti
            if parole in (_normalizza(f"{r['nome']} {r['cognome']}"), _normalizza(f"{r['cognome']} {r['nome']}"))]


def _scheda(con: sqlite3.Connection, riga: sqlite3.Row) -> dict:
    attrezzature = [r["attrezzatura"] for r in con.execute(
        "SELECT attrezzatura FROM attrezzature WHERE dipendente_id = ? ORDER BY rowid", (riga["id"],))]
    corsi = [{"tipo": r["tipo"], "data_svolgimento": r["data_svolgimento"], "validita_anni": r["validita_anni"]}
             for r in con.execute("SELECT tipo, data_svolgimento, validita_anni FROM corsi "
                                  "WHERE dipendente_id = ? ORDER BY data_svolgimento, rowid", (riga["id"],))]
    tipi_svolti = {c["tipo"].casefold() for c in corsi}
    senza_corso = [{"attrezzatura": a, "corso_richiesto": CORSO_PER_ATTREZZATURA[a.casefold()]}
                   for a in attrezzature
                   if a.casefold() in CORSO_PER_ATTREZZATURA
                   and CORSO_PER_ATTREZZATURA[a.casefold()].casefold() not in tipi_svolti]
    return {"id": riga["id"], "nome": riga["nome"], "cognome": riga["cognome"], "mansione": riga["mansione"],
            "attrezzature": attrezzature, "corsi": corsi, "attrezzature_senza_corso": senza_corso}


def registro_formazione(dipendente: Any, db_path: str | os.PathLike | None = None) -> dict:
    """Cerca un dipendente per nome, cognome, "nome cognome" o identificativo (es. "D007")."""
    if not isinstance(dipendente, str) or not _normalizza(dipendente):
        return _errore("DIPENDENTE_INESISTENTE", f"Nome del dipendente non valido: {dipendente!r}.")

    percorso = db_path or os.getenv("REGISTRO_DB_PATH")
    if not percorso or not Path(percorso).is_file():
        return _errore("REGISTRO_NON_DISPONIBILE",
                       "Registro della formazione non trovato: va generato con data/registro/genera_registro.py.")
    try:
        # mode=ro: lo strumento legge soltanto, e non crea un database vuoto se il file manca.
        # closing(): "with" da solo non chiude la connessione sqlite3 (su Windows il file resterebbe bloccato).
        with closing(sqlite3.connect(f"{Path(percorso).resolve().as_uri()}?mode=ro", uri=True)) as con:
            con.row_factory = sqlite3.Row
            trovati = _cerca(con, dipendente)
            if not trovati:
                return _errore("DIPENDENTE_INESISTENTE",
                               f"Nessun dipendente corrisponde a {dipendente.strip()!r} nel registro.")
            if len(trovati) > 1:
                candidati = [{"id": r["id"], "nome": r["nome"], "cognome": r["cognome"], "mansione": r["mansione"]}
                             for r in trovati]
                return _errore("NOME_AMBIGUO",
                               f"{len(trovati)} dipendenti corrispondono a {dipendente.strip()!r}: "
                               "chiedere all'utente quale intende.", candidati=candidati)
            return {"dipendente": _scheda(con, trovati[0]), "errore": None}
    except sqlite3.Error as e:
        return _errore("REGISTRO_NON_DISPONIBILE", f"Errore nella lettura del registro: {e}.")

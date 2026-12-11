"""Genera il registro SQLite della formazione (dati fittizi) per l'assistente sicurezza.

Le date dei corsi sono **relative** a una data di riferimento (predefinita: oggi), così i casi
"in regola", "in scadenza" e "scaduto" restano tali qualunque sia il giorno in cui si genera il registro.

Uso (si lancia come file, dalla radice della repo o da qualsiasi cartella):

    python data/registro/genera_registro.py [--db PERCORSO] [--data-riferimento AAAA-MM-GG] [--se-assente]

Il percorso del database si prende da --db oppure dalla variabile d'ambiente REGISTRO_DB_PATH.
Se il file esiste già viene sostituito: il registro si rigenera sempre da zero. Con --se-assente,
invece, un registro già presente e leggibile viene lasciato com'è (uso nel container: si genera al primo
avvio nel volume e non si tocca ai riavvii).

Solo libreria standard: nessuna dipendenza da installare.
"""

from __future__ import annotations

import argparse
import os
import re
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

# Validità in anni dei tipi di corso (None = nessuna scadenza, come la formazione generale).
# Valori tipici degli accordi Stato-Regioni e del DM 2/9/2021 (antincendio), usati solo per il prototipo.
VALIDITA: dict[str, int | None] = {
    "Formazione generale": None,
    "Formazione specifica rischio basso": 5,
    "Formazione specifica rischio medio": 5,
    "Formazione specifica rischio alto": 5,
    "Formazione carrello elevatore": 5,
    "Formazione PLE": 5,
    "Formazione gru per autocarro": 5,
    "Formazione preposto": 2,
    "Formazione dirigente": 5,
    "Formazione RLS": 1,
    "Addetto antincendio": 5,
    "Addetto primo soccorso": 3,
}

# Ogni corso è descritto in modo relativo alla data di riferimento:
#   - corso con scadenza:     (tipo, giorni che mancano alla scadenza; negativo = già scaduto)
#   - formazione generale:    (tipo, giorni passati dallo svolgimento)
# Le date vere si calcolano in costruisci_corsi(). I commenti indicano lo stato atteso.
DIPENDENTI: list[dict] = [
    {"id": "D001", "nome": "Giulia", "cognome": "Ferrari", "mansione": "Impiegata amministrativa",
     "attrezzature": ["videoterminale"],
     "corsi": [("Formazione generale", 2400),
               ("Formazione specifica rischio basso", 900),         # valido
               ("Addetto primo soccorso", 45)]},                    # in scadenza
    {"id": "D002", "nome": "Luca", "cognome": "Rossi", "mansione": "Manutentore",
     "attrezzature": ["piattaforma di lavoro elevabile", "trapano a colonna"],
     "corsi": [("Formazione generale", 1900),
               ("Formazione specifica rischio alto", 700),          # valido
               ("Formazione PLE", 1000)]},                          # valido: tutto in regola
    {"id": "D003", "nome": "Paolo", "cognome": "Rossi", "mansione": "Saldatore",
     "attrezzature": ["saldatrice"],
     "corsi": [("Formazione generale", 1850),
               ("Formazione specifica rischio alto", 25),           # in scadenza
               ("Addetto antincendio", 600)]},                      # valido
    {"id": "D004", "nome": "Anna", "cognome": "Verdi", "mansione": "Addetta al montaggio",
     "attrezzature": ["avvitatore pneumatico"],
     "corsi": [("Formazione generale", 2100),
               ("Formazione specifica rischio alto", -100),         # scaduto
               ("Addetto primo soccorso", 500)]},                   # valido
    {"id": "D005", "nome": "Marco", "cognome": "Colombo", "mansione": "Tornitore",
     "attrezzature": ["tornio"],
     "corsi": [("Formazione generale", 1500),
               ("Formazione specifica rischio alto", 1200)]},       # valido
    {"id": "D006", "nome": "Sara", "cognome": "Ricci", "mansione": "Capo reparto produzione",
     "attrezzature": [],
     "corsi": [("Formazione generale", 2600),
               ("Formazione specifica rischio alto", 800),          # valido
               ("Formazione preposto", -20)]},                      # scaduto
    {"id": "D007", "nome": "Mario", "cognome": "Bianchi", "mansione": "Magazziniere",
     "attrezzature": ["carrello elevatore"],
     "corsi": [("Formazione generale", 2300),
               ("Formazione specifica rischio medio", 600),         # valido
               ("Formazione carrello elevatore", -40)]},            # scaduto
    {"id": "D008", "nome": "Francesca", "cognome": "Romano", "mansione": "Addetta alla verniciatura",
     "attrezzature": ["cabina di verniciatura"],
     "corsi": [("Formazione generale", 1700),
               ("Formazione specifica rischio alto", 300)]},        # valido
    {"id": "D009", "nome": "Giorgio", "cognome": "Galli", "mansione": "Autista gruista",
     "attrezzature": ["gru per autocarro", "carrello elevatore"],
     "corsi": [("Formazione generale", 1600),
               ("Formazione specifica rischio alto", 400),          # valido
               ("Formazione gru per autocarro", 700)]},             # valido; manca il corso carrello
    {"id": "D010", "nome": "Elena", "cognome": "Conti", "mansione": "Impiegata tecnica e RLS",
     "attrezzature": ["videoterminale"],
     "corsi": [("Formazione generale", 2000),
               ("Formazione specifica rischio basso", 1500),        # valido
               ("Formazione RLS", 10)]},                            # in scadenza
    {"id": "D011", "nome": "Davide", "cognome": "Marino", "mansione": "Operaio di produzione",
     "attrezzature": ["pressa piegatrice"],
     "corsi": [("Formazione generale", 20)]},                       # neoassunto: manca la specifica
    {"id": "D012", "nome": "Chiara", "cognome": "Greco", "mansione": "Responsabile di produzione",
     "attrezzature": [],
     "corsi": [("Formazione generale", 3000),
               ("Formazione dirigente", 300),                       # valido
               ("Addetto antincendio", 60)]},                       # in scadenza (bordo: 60 giorni)
    {"id": "D013", "nome": "Stefano", "cognome": "Bruno", "mansione": "Operatore macchine CNC",
     "attrezzature": ["centro di lavoro CNC"],
     "corsi": [("Formazione generale", 1400),
               ("Formazione specifica rischio alto", 61),           # valido (bordo: 61 giorni)
               ("Addetto primo soccorso", -400)]},                  # scaduto
    {"id": "D014", "nome": "Valentina", "cognome": "Costa", "mansione": "Addetta al magazzino",
     "attrezzature": ["carrello elevatore"],
     "corsi": [("Formazione generale", 1300),
               ("Formazione specifica rischio medio", 1000),        # valido
               ("Formazione carrello elevatore", 1400)]},           # valido
    {"id": "D015", "nome": "Alessandro", "cognome": "Fontana", "mansione": "Saldatore",
     "attrezzature": ["saldatrice"],
     "corsi": [("Formazione generale", 2200),
               ("Formazione specifica rischio alto", -5),           # scaduto
               ("Addetto antincendio", 0)]},                        # in scadenza (scade oggi)
    {"id": "D016", "nome": "Roberta", "cognome": "Moretti", "mansione": "Impiegata ufficio acquisti",
     "attrezzature": ["videoterminale"],
     "corsi": [("Formazione generale", 1100),
               ("Formazione specifica rischio basso", 200)]},       # valido
]

SCHEMA = """
CREATE TABLE dipendenti (
    id        TEXT PRIMARY KEY,
    nome      TEXT NOT NULL,
    cognome   TEXT NOT NULL,
    mansione  TEXT NOT NULL
);
CREATE TABLE attrezzature (
    dipendente_id  TEXT NOT NULL REFERENCES dipendenti(id),
    attrezzatura   TEXT NOT NULL
);
CREATE TABLE corsi (
    dipendente_id     TEXT NOT NULL REFERENCES dipendenti(id),
    tipo              TEXT NOT NULL,
    data_svolgimento  TEXT NOT NULL,   -- ISO AAAA-MM-GG
    validita_anni     INTEGER          -- NULL = nessuna scadenza (formazione generale)
);
"""

ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def sposta_anni(d: date, anni: int) -> date:
    """Sposta una data di `anni` anni (anche negativi); il 29/02 diventa 28/02 negli anni non bisestili."""
    try:
        return d.replace(year=d.year + anni)
    except ValueError:
        return d.replace(year=d.year + anni, day=28)


def costruisci_corsi(corsi: list[tuple[str, int]], rif: date) -> list[tuple[str, str, int | None]]:
    """Converte i corsi relativi in (tipo, data_svolgimento ISO, validita_anni)."""
    righe = []
    for tipo, giorni in corsi:
        validita = VALIDITA[tipo]
        if validita is None:
            svolgimento = rif - timedelta(days=giorni)
        else:
            # Si parte dalla scadenza voluta e si torna indietro della validità.
            svolgimento = sposta_anni(rif + timedelta(days=giorni), -validita)
        righe.append((tipo, svolgimento.isoformat(), validita))
    return righe


def genera(db_path: Path, rif: date) -> int:
    """Crea (o ricrea) il registro in `db_path`. Restituisce il numero di dipendenti inseriti."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    try:
        with con:  # transazione: commit alla fine, rollback se qualcosa va storto
            con.executescript(SCHEMA)
            for d in DIPENDENTI:
                con.execute("INSERT INTO dipendenti VALUES (?, ?, ?, ?)",
                            (d["id"], d["nome"], d["cognome"], d["mansione"]))
                con.executemany("INSERT INTO attrezzature VALUES (?, ?)",
                                [(d["id"], a) for a in d["attrezzature"]])
                con.executemany("INSERT INTO corsi VALUES (?, ?, ?, ?)",
                                [(d["id"], *c) for c in costruisci_corsi(d["corsi"], rif)])
    finally:
        con.close()
    return len(DIPENDENTI)


def registro_presente(db_path: Path) -> bool:
    """True se il file esiste ed è un registro leggibile con almeno un dipendente."""
    if not db_path.is_file():
        return False
    try:
        con = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
        try:
            return con.execute("SELECT COUNT(*) FROM dipendenti").fetchone()[0] > 0
        finally:
            con.close()
    except sqlite3.Error:
        return False


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Genera il registro SQLite della formazione (dati fittizi).")
    p.add_argument("--db", default=os.getenv("REGISTRO_DB_PATH"),
                   help="percorso del file SQLite (predefinito: variabile REGISTRO_DB_PATH)")
    p.add_argument("--data-riferimento", default=None,
                   help="data rispetto a cui calcolare le date dei corsi, AAAA-MM-GG (predefinita: oggi)")
    p.add_argument("--se-assente", action="store_true",
                   help="non fare nulla se il registro esiste già ed è leggibile")
    a = p.parse_args(argv)

    if not a.db:
        print("Errore: indicare --db oppure la variabile d'ambiente REGISTRO_DB_PATH.", file=sys.stderr)
        return 2
    if a.data_riferimento is None:
        rif = date.today()
    else:
        try:
            if not ISO.match(a.data_riferimento):
                raise ValueError
            rif = date.fromisoformat(a.data_riferimento)
        except ValueError:
            print(f"Errore: data di riferimento non valida: {a.data_riferimento!r} (formato AAAA-MM-GG).",
                  file=sys.stderr)
            return 2

    if a.se_assente and registro_presente(Path(a.db)):
        print(f"Registro già presente in {a.db}: non rigenerato (per rigenerarlo togliere --se-assente).")
        return 0
    n = genera(Path(a.db), rif)
    print(f"Registro generato in {a.db}: {n} dipendenti, data di riferimento {rif.isoformat()}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

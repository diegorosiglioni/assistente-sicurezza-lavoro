"""Test di registro_formazione e del seed del registro (data/registro/genera_registro.py)."""

import sqlite3
import subprocess
import sys
from collections import Counter

import pytest

from mcp_server.registro import registro_formazione
from mcp_server.scadenze import calcola_scadenza

from .conftest import DATA_RIF, SCRIPT_SEED


def stati(db, dipendente: str) -> dict[str, str | None]:
    """Stato di ogni corso del dipendente, calcolato con calcola_scadenza alla data del seed."""
    scheda = registro_formazione(dipendente, db)["dipendente"]
    return {c["tipo"]: (calcola_scadenza(c["data_svolgimento"], c["validita_anni"], DATA_RIF.isoformat())["stato"]
                        if c["validita_anni"] is not None else None)
            for c in scheda["corsi"]}


# --- seed ---------------------------------------------------------------------------------------

def test_seed_ha_almeno_15_dipendenti_e_un_cognome_ambiguo(db_registro):
    with sqlite3.connect(db_registro) as con:
        righe = con.execute("SELECT nome, cognome FROM dipendenti").fetchall()
    con.close()
    assert len(righe) >= 15
    cognomi = Counter(c for _, c in righe)
    nomi = Counter(n for n, _ in righe)
    assert cognomi["Rossi"] == 2 and cognomi["Bianchi"] == 1
    assert "Neri" not in cognomi                 # casi di prova B5: dipendente inesistente
    assert nomi["Mario"] == 1                    # "Mario" deve indicare solo Mario Bianchi


def test_seed_contiene_tutti_gli_stati(db_registro):
    with sqlite3.connect(db_registro) as con:
        corsi = con.execute("SELECT data_svolgimento, validita_anni FROM corsi").fetchall()
    con.close()
    conteggio = Counter(calcola_scadenza(d, v, DATA_RIF.isoformat())["stato"] for d, v in corsi if v is not None)
    assert conteggio["valido"] and conteggio["in_scadenza"] and conteggio["scaduto"]
    # Nessun corso nel futuro rispetto alla data di riferimento.
    assert all(d <= DATA_RIF.isoformat() for d, _ in corsi)


def test_seed_casi_delle_domande_di_prova(db_registro):
    assert stati(db_registro, "D007")["Formazione carrello elevatore"] == "scaduto"            # Mario Bianchi
    assert stati(db_registro, "D003")["Formazione specifica rischio alto"] == "in_scadenza"    # Paolo Rossi
    assert set(stati(db_registro, "D002").values()) == {None, "valido"}                        # Luca Rossi
    anna = stati(db_registro, "D004")                                                          # Anna Verdi
    assert anna["Formazione specifica rischio alto"] == "scaduto"
    assert anna["Addetto primo soccorso"] == "valido"


def test_seed_bordi_dei_60_giorni(db_registro):
    assert stati(db_registro, "D012")["Addetto antincendio"] == "in_scadenza"                # 60 giorni
    assert stati(db_registro, "D013")["Formazione specifica rischio alto"] == "valido"       # 61 giorni
    assert stati(db_registro, "D015")["Addetto antincendio"] == "in_scadenza"                # scade oggi


def test_seed_e_rigenerabile(tmp_path):
    db = tmp_path / "sotto" / "registro.sqlite"
    for _ in range(2):  # la seconda volta sostituisce il file
        esito = subprocess.run([sys.executable, str(SCRIPT_SEED), "--db", str(db)], capture_output=True, text=True)
        assert esito.returncode == 0, esito.stderr
    with sqlite3.connect(db) as con:
        assert con.execute("SELECT COUNT(*) FROM dipendenti").fetchone()[0] >= 15
    con.close()


@pytest.mark.parametrize("argomenti", [["--data-riferimento", "11/12/2026"], ["--data-riferimento", "2026-02-30"]])
def test_seed_rifiuta_date_non_valide(tmp_path, argomenti):
    esito = subprocess.run([sys.executable, str(SCRIPT_SEED), "--db", str(tmp_path / "r.sqlite"), *argomenti],
                           capture_output=True, text=True)
    assert esito.returncode == 2 and "non valida" in esito.stderr


def test_seed_senza_percorso_del_db(tmp_path, monkeypatch):
    monkeypatch.delenv("REGISTRO_DB_PATH", raising=False)
    esito = subprocess.run([sys.executable, str(SCRIPT_SEED)], capture_output=True, text=True, cwd=tmp_path)
    assert esito.returncode == 2 and "REGISTRO_DB_PATH" in esito.stderr


# --- registro_formazione ------------------------------------------------------------------------

def test_formato_del_contratto(db_registro):
    r = registro_formazione("Bianchi", db_registro)
    assert r["errore"] is None
    d = r["dipendente"]
    assert (d["id"], d["nome"], d["cognome"], d["mansione"]) == ("D007", "Mario", "Bianchi", "Magazziniere")
    assert d["attrezzature"] == ["carrello elevatore"]
    assert {"tipo": "Formazione generale", "data_svolgimento": d["corsi"][0]["data_svolgimento"],
            "validita_anni": None} == d["corsi"][0]
    assert set(d["corsi"][1]) == {"tipo", "data_svolgimento", "validita_anni"}
    assert d["attrezzature_senza_corso"] == []   # il corso c'è (scaduto): non è "senza corso"


@pytest.mark.parametrize("richiesta, atteso", [
    ("D007", "D007"), ("d007", "D007"), (" Bianchi ", "D007"), ("bianchi", "D007"),
    ("Mario", "D007"), ("Mario Bianchi", "D007"), ("Bianchi Mario", "D007"), ("il signor Bianchi", "D007"),
    ("Rossi Paolo", "D003"), ("Paolo Rossi", "D003"), ("Paolo", "D003"), ("Luca Rossi", "D002"),
    ("Anna Verdi", "D004"), ("Verdi", "D004"),
])
def test_ricerca_del_dipendente(db_registro, richiesta, atteso):
    r = registro_formazione(richiesta, db_registro)
    assert r["errore"] is None and r["dipendente"]["id"] == atteso


def test_nome_ambiguo_restituisce_i_candidati(db_registro):
    r = registro_formazione("Rossi", db_registro)
    assert r["dipendente"] is None
    assert r["errore"]["codice"] == "NOME_AMBIGUO"
    assert r["errore"]["candidati"] == [
        {"id": "D002", "nome": "Luca", "cognome": "Rossi", "mansione": "Manutentore"},
        {"id": "D003", "nome": "Paolo", "cognome": "Rossi", "mansione": "Saldatore"},
    ]


@pytest.mark.parametrize("richiesta", ["Neri", "Paolo Neri", "D099", "Mario Rossi", "Bianchi Rossi", "", "   ",
                                       "signor", None, 7])
def test_dipendente_inesistente(db_registro, richiesta):
    r = registro_formazione(richiesta, db_registro)
    assert r["dipendente"] is None and r["errore"]["codice"] == "DIPENDENTE_INESISTENTE"


def test_attrezzature_senza_corso(db_registro):
    galli = registro_formazione("Galli", db_registro)["dipendente"]
    assert galli["attrezzature_senza_corso"] == [
        {"attrezzatura": "carrello elevatore", "corso_richiesto": "Formazione carrello elevatore"}]
    # Attrezzature senza abilitazione specifica (saldatrice) non compaiono.
    assert registro_formazione("D003", db_registro)["dipendente"]["attrezzature_senza_corso"] == []


def test_registro_mancante_non_solleva_eccezioni(tmp_path, monkeypatch):
    monkeypatch.delenv("REGISTRO_DB_PATH", raising=False)
    assert registro_formazione("Bianchi")["errore"]["codice"] == "REGISTRO_NON_DISPONIBILE"
    r = registro_formazione("Bianchi", tmp_path / "manca.sqlite")
    assert r["errore"]["codice"] == "REGISTRO_NON_DISPONIBILE"
    assert not (tmp_path / "manca.sqlite").exists()   # non crea un database vuoto


def test_registro_corrotto_non_solleva_eccezioni(tmp_path):
    finto = tmp_path / "rotto.sqlite"
    finto.write_text("non sono un database", encoding="utf-8")
    assert registro_formazione("Bianchi", finto)["errore"]["codice"] == "REGISTRO_NON_DISPONIBILE"


def test_percorso_dalla_variabile_d_ambiente(db_registro, monkeypatch):
    monkeypatch.setenv("REGISTRO_DB_PATH", str(db_registro))
    assert registro_formazione("Verdi")["dipendente"]["id"] == "D004"


def test_se_assente_non_rigenera_un_registro_valido(tmp_path):
    db = tmp_path / "registro.sqlite"
    lancia = lambda *extra: subprocess.run([sys.executable, str(SCRIPT_SEED), "--db", str(db), *extra],
                                           capture_output=True, text=True)
    assert lancia("--se-assente", "--data-riferimento", "2026-01-01").returncode == 0   # assente: lo crea
    prima = db.read_bytes()
    esito = lancia("--se-assente", "--data-riferimento", "2026-12-11")
    assert esito.returncode == 0 and "già presente" in esito.stdout and db.read_bytes() == prima
    assert lancia("--data-riferimento", "2026-12-11").returncode == 0                    # senza: rigenera
    assert db.read_bytes() != prima


def test_se_assente_rigenera_un_file_non_valido(tmp_path):
    db = tmp_path / "registro.sqlite"
    db.write_text("rotto", encoding="utf-8")
    esito = subprocess.run([sys.executable, str(SCRIPT_SEED), "--db", str(db), "--se-assente"],
                           capture_output=True, text=True)
    assert esito.returncode == 0 and "16 dipendenti" in esito.stdout

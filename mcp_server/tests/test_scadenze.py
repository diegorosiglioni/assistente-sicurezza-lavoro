"""Test di calcola_scadenza (contratto: docs/contratti.md, sezione 2)."""

from datetime import date

import pytest

from mcp_server import scadenze
from mcp_server.scadenze import calcola_scadenza


def test_esempio_del_contratto():
    # Esempio del contratto: corso del 15/03/2021 valido 5 anni, scaduto il 15/03/2026.
    r = calcola_scadenza("2021-03-15", 5, "2026-11-30")
    assert r == {"data_scadenza": "2026-03-15", "stato": "scaduto", "giorni_residui": -260, "errore": None}


@pytest.mark.parametrize("rif, stato, giorni", [
    ("2026-03-14", "in_scadenza", 1),
    ("2026-03-15", "in_scadenza", 0),     # scade oggi: ancora in scadenza, non scaduto
    ("2026-03-16", "scaduto", -1),
    ("2026-01-14", "in_scadenza", 60),    # bordo dei 60 giorni compreso
    ("2026-01-13", "valido", 61),
])
def test_stati_e_bordi(rif, stato, giorni):
    r = calcola_scadenza("2021-03-15", 5, rif)
    assert (r["stato"], r["giorni_residui"], r["errore"]) == (stato, giorni, None)


def test_29_febbraio_diventa_28_negli_anni_non_bisestili():
    assert calcola_scadenza("2024-02-29", 1, "2024-03-01")["data_scadenza"] == "2025-02-28"
    assert calcola_scadenza("2024-02-29", 4, "2024-03-01")["data_scadenza"] == "2028-02-29"


def test_corso_svolto_il_giorno_di_riferimento_e_valido():
    r = calcola_scadenza("2026-12-11", 1, "2026-12-11")
    assert r["stato"] == "valido" and r["errore"] is None


@pytest.mark.parametrize("data_corso, validita, rif", [
    ("15/03/2021", 5, None),          # formato non ISO
    ("2021-3-15", 5, None),
    ("2025-02-30", 5, None),          # data inesistente
    ("", 5, None),
    (None, 5, None),
    (20210315, 5, None),
    ("2021-03-15", 0, None),          # validità non positiva
    ("2021-03-15", -2, None),
    ("2021-03-15", 2.5, None),
    ("2021-03-15", True, None),
    ("2021-03-15", "cinque", None),
    ("2021-03-15", None, None),       # formazione generale: nessuna scadenza
    ("2021-03-15", 5, "31/12/2026"),  # data di riferimento non ISO
    ("2027-01-10", 5, "2026-12-11"),  # corso nel futuro rispetto al riferimento
    ("2021-03-15", 10**6, None),      # anno fuori intervallo
])
def test_errori_data_non_valida(data_corso, validita, rif):
    r = calcola_scadenza(data_corso, validita, rif)
    assert r["errore"]["codice"] == "DATA_NON_VALIDA"
    assert r["errore"]["messaggio"]
    assert r["data_scadenza"] is None and r["stato"] is None and r["giorni_residui"] is None


def test_validita_come_stringa_numerica_o_float_intero():
    assert calcola_scadenza("2021-03-15", "5", "2026-11-30")["data_scadenza"] == "2026-03-15"
    assert calcola_scadenza("2021-03-15", 5.0, "2026-11-30")["data_scadenza"] == "2026-03-15"


def test_riferimento_predefinito_usa_oggi(monkeypatch):
    monkeypatch.setattr(scadenze, "oggi", lambda: date(2026, 3, 14))
    assert calcola_scadenza("2021-03-15", 5)["giorni_residui"] == 1
    assert calcola_scadenza("2021-03-15", 5, "")["giorni_residui"] == 1


def test_data_corso_nel_futuro_rispetto_a_oggi(monkeypatch):
    monkeypatch.setattr(scadenze, "oggi", lambda: date(2026, 12, 11))
    assert calcola_scadenza("2026-12-12", 5)["errore"]["codice"] == "DATA_NON_VALIDA"

"""Test dei risultati compattati per il modello e dello schema compatto."""

import json

from agent.strumenti import compatta_schema, per_il_modello


def test_schema_compatto():
    schema = {"type": "object", "title": "xArguments", "required": ["a"], "properties": {
        "a": {"type": "string", "title": "A", "description": "d"},
        "b": {"anyOf": [{"type": "string"}, {"type": "null"}], "default": None, "title": "B", "description": "e"},
        "k": {"type": "integer", "default": 5, "title": "K"}}}
    assert compatta_schema(schema) == {"type": "object", "required": ["a"], "properties": {
        "a": {"type": "string", "description": "d"}, "b": {"type": "string", "description": "e"},
        "k": {"type": "integer", "default": 5}}}


def test_cerca_normativa_solo_fonte_e_testo():
    r = {"query": "q", "filtri": {"titolo": None, "allegato": None}, "errore": None, "risultati": [
        {"id": "art73_c4", "testo": "x" * 1000, "titolo": "III", "articolo": "73", "comma": "4",
         "fonte": "D.Lgs. 81/2008, art. 73, comma 4", "url": "u", "punteggio": 0.8}]}
    dati = json.loads(per_il_modello("cerca_normativa", r))
    assert dati == {"risultati": [{"fonte": "art. 73, comma 4", "testo": "x" * 700 + " [...]"}]}


def test_registro_con_scadenze_e_senza_campi_vuoti():
    r = {"errore": None, "dipendente": {"id": "D007", "nome": "Mario", "cognome": "Bianchi", "mansione": "M",
         "attrezzature": ["carrello elevatore"], "attrezzature_senza_corso": [], "corsi": [
             {"tipo": "Formazione generale", "data_svolgimento": "2020-01-01", "validita_anni": None},
             {"tipo": "Carrello", "data_svolgimento": "2021-11-01", "validita_anni": 5,
              "scadenza": {"data_scadenza": "2026-11-01", "stato": "scaduto", "giorni_residui": -41}},
             {"tipo": "Senza calcolo", "data_svolgimento": "2022-01-01", "validita_anni": 3}]}}
    dati = json.loads(per_il_modello("registro_formazione", r))
    assert "attrezzature_senza_corso" not in dati["dipendente"] and "errore" not in dati
    assert dati["dipendente"]["nome"] == "Mario Bianchi"
    assert dati["dipendente"]["corsi"] == [
        {"tipo": "Formazione generale", "svolto": "2020-01-01", "scadenza": "nessuna (non scade)"},
        {"tipo": "Carrello", "svolto": "2021-11-01",
         "scadenza": "SCADUTO il 2026-11-01 (41 giorni fa)"},
        {"tipo": "Senza calcolo", "svolto": "2022-01-01", "validita_anni": 3}]


def test_errori_con_candidati():
    r = {"dipendente": None, "errore": {"codice": "NOME_AMBIGUO", "messaggio": "m", "candidati": [{"id": "D002"}]}}
    assert json.loads(per_il_modello("registro_formazione", r)) == {"errore": r["errore"]}


def test_json_senza_spazi():
    assert per_il_modello("calcola_scadenza", {"stato": "valido", "errore": None}) == '{"stato":"valido"}'


def test_descrivi_scadenza():
    from agent.strumenti import descrivi_scadenza
    assert descrivi_scadenza({"data_scadenza": "2027-01-05", "stato": "in_scadenza", "giorni_residui": 24,
                              "errore": None}) == "IN SCADENZA il 2027-01-05 (tra 24 giorni)"
    assert descrivi_scadenza({"data_scadenza": "2028-01-01", "stato": "valido", "giorni_residui": 385}) \
        == "valido fino al 2028-01-01 (tra 385 giorni)"
    assert descrivi_scadenza({"errore": {"codice": "DATA_NON_VALIDA"}}) == "non calcolabile"


def test_tabella_registro():
    from agent.strumenti import tabella_registro
    t = tabella_registro({"id": "D009", "nome": "Giorgio", "cognome": "Galli", "mansione": "Autista",
                          "attrezzature": ["gru", "carrello elevatore"], "corsi": [
        {"tipo": "Formazione generale", "data_svolgimento": "2022-01-01", "validita_anni": None},
        {"tipo": "Gru", "data_svolgimento": "2023-01-01", "validita_anni": 5,
         "scadenza": {"data_scadenza": "2028-01-01", "stato": "valido", "giorni_residui": 385}}],
        "attrezzature_senza_corso": [{"attrezzatura": "carrello elevatore",
                                      "corso_richiesto": "Formazione carrello elevatore"}]})
    assert "Giorgio Galli (D009)" in t and "| Formazione generale | 2022-01-01 | non scade |" in t
    assert "✅ valido fino al 2028-01-01" in t
    assert "❌ **carrello elevatore**: NON in regola: manca il corso richiesto" in t


def test_esito_attrezzature():
    from agent.strumenti import esito_attrezzature
    scheda = {"attrezzature": ["carrello elevatore", "saldatrice", "gru per autocarro"], "attrezzature_senza_corso": [],
              "corsi": [{"tipo": "Formazione carrello elevatore", "validita_anni": 5,
                         "scadenza": {"data_scadenza": "2026-11-02", "stato": "scaduto"}},
                        {"tipo": "Formazione gru per autocarro", "validita_anni": 5,
                         "scadenza": {"data_scadenza": "2027-01-05", "stato": "in_scadenza"}}]}
    assert esito_attrezzature(scheda) == {
        "carrello elevatore": "NON in regola: corso scaduto il 2026-11-02, non può usarla",
        "gru per autocarro": "in regola fino al 2027-01-05 (corso in scadenza)"}

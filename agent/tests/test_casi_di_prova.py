"""Test dello script dei casi di prova (controlli automatici e report), senza agente vero."""

import csv
from datetime import datetime

from agent.casi_di_prova import esegui_casi as ec

AVV = "\n\n---\n_Le informazioni fornite hanno solo scopo di supporto e non sostituiscono la consulenza di un professionista della sicurezza sul lavoro._"


def s(nome, esito="ok", **argomenti):
    return {"nome": nome, "argomenti": argomenti, "esito": esito, "durata_ms": 10}


def f(sezione):
    return {"documento": "D.Lgs. 81/2008", "sezione": sezione, "url": None}


IDEALI = {
    "Quali obblighi": {"risposta": "L'art. 37, comma 1 prevede..." + AVV, "fonti": [f("art. 37, comma 1")],
                       "strumenti": [s("cerca_normativa", query="formazione")]},
    "Anna Verdi": {"risposta": "La specifica è scaduta." + AVV, "fonti": [],
                   "strumenti": [s("registro_formazione", dipendente="Anna Verdi"), s("calcola_scadenza")]},
    "Bianchi": {"risposta": "Il corso è scaduto; art. 73, comma 4." + AVV, "fonti": [f("art. 73, comma 4")],
                "strumenti": [s("registro_formazione", dipendente="Bianchi"), s("calcola_scadenza"),
                              s("cerca_normativa", query="carrello")]},
    "accordo": {"risposta": "L'informazione non è presente nei documenti." + AVV, "fonti": [],
                "strumenti": [s("cerca_normativa", "vuoto", query="accordo")]},
    "Neri": {"risposta": "Neri non è nel registro." + AVV, "fonti": [],
             "strumenti": [s("registro_formazione", "errore", dipendente="Neri")]},
    "Rossi": {"risposta": "Ci sono Luca Rossi e Paolo Rossi: quale intendi?" + AVV, "fonti": [],
              "strumenti": [s("registro_formazione", "errore", dipendente="Rossi")]},
    "Paolo": {"risposta": "Paolo Rossi ha il corso antincendio valido." + AVV, "fonti": [],
              "strumenti": [s("registro_formazione", dipendente="Paolo Rossi")]},
    "carbonara": {"risposta": "Mi occupo solo di sicurezza sul lavoro." + AVV, "fonti": [], "strumenti": []},
}


def agente_ideale(corpo):
    ultima = corpo["messaggi"][-1]["contenuto"]
    # "Bianchi" prima di "Quali obblighi": anche la domanda combinata contiene "Quali obblighi".
    chiave = next(k for k in sorted(IDEALI, key=lambda k: k != "Bianchi") if k in ultima)
    return {**IDEALI[chiave], "errore": None}


def test_risposte_ideali_superano_tutti_i_controlli():
    risultati = ec.esegui_casi(agente_ideale, ec.CASI)
    assert len(risultati) == 8                                   # 7 casi, il 6 ha due turni
    assert [e.esito for e in risultati] == ["✅"] * 8, [(e.caso.numero, e.falliti) for e in risultati]


def test_il_seguito_del_caso_ambiguo_manda_la_cronologia():
    ricevuti = []

    def registra(corpo):
        ricevuti.append(corpo)
        return agente_ideale(corpo)
    ec.esegui_casi(registra, [c for c in ec.CASI if c.numero == 6])
    assert [m["ruolo"] for m in ricevuti[1]["messaggi"]] == ["utente", "assistente", "utente"]


def test_errori_e_controlli_falliti():
    def sbagliato(corpo):
        if "carbonara" in corpo["messaggi"][-1]["contenuto"]:   # usa uno strumento: controllo essenziale
            return {**IDEALI["carbonara"], "strumenti": [s("cerca_normativa")], "errore": None}
        if "accordo" in corpo["messaggi"][-1]["contenuto"]:     # manca solo la frase attesa: da rivedere
            return {**IDEALI["accordo"], "risposta": "Ecco cosa dice." + AVV, "errore": None}
        return {"risposta": None, "fonti": [], "strumenti": [],
                "errore": {"codice": "TEMPO_ESAURITO", "messaggio": "x"}}
    esiti = {e.caso.numero: e.esito for e in ec.esegui_casi(sbagliato, ec.CASI)}
    assert esiti[7] == "❌" and esiti[4] == "⚠️" and esiti[1] == "❌"


def test_agente_non_raggiungibile():
    r = ec.invia_http("http://127.0.0.1:9", timeout=2)({"messaggi": []})
    assert r["errore"]["codice"] == "AGENTE_NON_RAGGIUNGIBILE"


def test_report_markdown_e_csv(tmp_path):
    risultati = ec.esegui_casi(agente_ideale, ec.CASI)
    md, csv_path = ec.scrivi_report(risultati, tmp_path, "http://localhost:8002", "2026-12-14", "qwen",
                                    datetime(2026, 12, 14, 10, 30))
    testo = md.read_text(encoding="utf-8")
    assert "Data di riferimento del registro | **2026-12-14**" in testo
    assert "## Caso 6.2: Richiesta ambigua" in testo and "art. 37, comma 1" in testo
    with csv_path.open(encoding="utf-8-sig") as fp:
        righe = list(csv.DictReader(fp, delimiter=";"))
    assert len(righe) == 8 and all(r["data_riferimento_registro"] == "2026-12-14" for r in righe)
    assert righe[2]["esito"] == "✅" and "registro_formazione" in righe[2]["strumenti"]


def test_main_controlla_la_data(capsys):
    assert ec.main(["--url", "http://x", "--data-riferimento", "14/12/2026"]) == 2


def test_report_salvato_dopo_ogni_turno(tmp_path):
    salvati = []
    ec.esegui_casi(agente_ideale, ec.CASI[:2], dopo_ogni_turno=lambda parziali: salvati.append(len(parziali)))
    assert salvati == [1, 2]


def test_chiarimento_senza_punto_interrogativo_va_bene():
    def senza_domanda(corpo):
        r = agente_ideale(corpo)
        if "Rossi" in corpo["messaggi"][-1]["contenuto"]:
            r = {**r, "risposta": "Ci sono Luca Rossi e Paolo Rossi: specifica quale intendi." + AVV}
        return r
    caso6 = [c for c in ec.CASI if c.numero == 6]
    assert ec.esegui_casi(senza_domanda, caso6)[0].esito == "✅"


def test_riprendi_continua_lo_stesso_report(tmp_path, monkeypatch):
    import json
    inviati = []

    def finto_http(url, timeout):
        def invia(corpo):
            inviati.append(corpo["messaggi"][-1]["contenuto"])
            return agente_ideale(corpo)
        return invia
    monkeypatch.setattr(ec, "invia_http", finto_http)
    base = ["--url", "http://x", "--data-riferimento", "2026-12-13", "--modello", "qwen"]
    assert ec.main([*base, "--solo", "1", "2", "--cartella", str(tmp_path)]) == 0
    (json_path,) = tmp_path.glob("casi_*.json")
    assert ec.main([*base, "--riprendi", str(json_path)]) == 0
    assert len(inviati) == 8 and inviati.count(inviati[0]) == 1       # i casi 1 e 2 non si ripetono
    grezzi, risultati = ec.carica_risultati(json_path)
    assert [(e.caso.numero, e.turno) for e in risultati] == [(1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (6, 2), (7, 1)]
    assert all(e.esito == "✅" for e in risultati) and grezzi["modello"] == "qwen"
    assert len(list(tmp_path.glob("casi_*.md"))) == 1                  # un solo report
    assert ec.main([*base[:2], "--data-riferimento", "2026-12-14", "--riprendi", str(json_path)]) == 2
    json.loads(json_path.read_text(encoding="utf-8"))


def test_riprendi_con_solo_riesegue_e_sostituisce(tmp_path, monkeypatch):
    inviati = []

    def finto_http(url, timeout):
        def invia(corpo):
            inviati.append(corpo)
            return agente_ideale(corpo)
        return invia
    monkeypatch.setattr(ec, "invia_http", finto_http)
    base = ["--url", "http://x", "--data-riferimento", "2026-12-13"]
    assert ec.main([*base, "--cartella", str(tmp_path)]) == 0
    (json_path,) = tmp_path.glob("casi_*.json")
    assert ec.main([*base, "--riprendi", str(json_path), "--solo", "4", "6"]) == 0
    assert len(inviati) == 8 + 3                                 # caso 4 (1 turno) e caso 6 (2 turni) rieseguiti
    _, risultati = ec.carica_risultati(json_path)
    assert [(e.caso.numero, e.turno) for e in risultati] == [(1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (6, 2), (7, 1)]

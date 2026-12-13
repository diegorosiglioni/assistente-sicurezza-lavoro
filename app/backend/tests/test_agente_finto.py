"""Test dell'agente finto (app/strumenti_dev) e dell'app collegata a lui, senza rete.

Due gruppi:
- contratto: ogni scenario dell'agente finto rispetta docs/contratti.md §3;
- integrazione: l'API /api parla con l'agente finto passando dal vero client_agente.py.
"""
import re
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "strumenti_dev"))
import agente_finto  # noqa: E402

CODICI = {"MODELLO_NON_DISPONIBILE", "MCP_NON_DISPONIBILE", "ITERAZIONI_ESAURITE", "ERRORE_INTERNO",
          "TEMPO_ESAURITO"}
ESITI = {"ok", "errore", "vuoto"}
SCENARI_JSON = [s for s in agente_finto.SCENARI if "speciale" not in s]


def chiedi(agente: TestClient, testo: str, cronologia: list | None = None):
    messaggi = (cronologia or []) + [{"ruolo": "utente", "contenuto": testo}]
    return agente.post("/chat", json={"conversazione_id": "prova", "messaggi": messaggi})


@pytest.fixture
def agente():
    return TestClient(agente_finto.app)


# --- Contratto -----------------------------------------------------------------------------------

def test_health(agente):
    assert agente.get("/health").json() == {"stato": "ok"}


@pytest.mark.parametrize("scenario", agente_finto.SCENARI, ids=lambda s: s["nome"])
def test_ogni_parola_sceglie_il_suo_scenario(scenario):
    # Protegge dall'ordine sbagliato degli scenari: una parola non deve finire in quello di un altro.
    for parola in scenario["parole"]:
        assert agente_finto.scegli_scenario(f"Domanda con {parola.upper()} dentro") is scenario


@pytest.mark.parametrize("scenario", SCENARI_JSON, ids=lambda s: s["nome"])
def test_scenario_rispetta_il_contratto(agente, scenario):
    r = chiedi(agente, scenario["parole"][0])
    assert r.status_code == 200
    dati = r.json()
    assert set(dati) == {"risposta", "fonti", "strumenti", "errore"}

    if dati["errore"] is not None:
        assert dati["risposta"] is None
        assert dati["errore"]["codice"] in CODICI
        assert dati["errore"]["messaggio"]
        assert dati["fonti"] == [] and dati["strumenti"] == []
    else:
        assert isinstance(dati["risposta"], str) and dati["risposta"]

    for f in dati["fonti"]:
        assert set(f) == {"documento", "sezione", "url"}
        if f["sezione"].startswith("Allegato"):
            assert f["url"] is None  # il contratto ammette url null
        else:
            assert f["url"].startswith("https://www.normattiva.it/")
            # La sezione deve citare l'articolo che compare nel link.
            articolo = re.search(r"art\. (\d+)", f["sezione"]).group(1)
            assert f["url"].endswith(f"~art{articolo}")
    for s in dati["strumenti"]:
        assert set(s) == {"nome", "argomenti", "esito", "durata_ms"}
        assert s["nome"] in {"cerca_normativa", "registro_formazione", "calcola_scadenza"}
        assert s["esito"] in ESITI
        assert isinstance(s["argomenti"], dict) and s["durata_ms"] >= 0


# Le domande della Parte B di app/strumenti_dev/domande_di_prova.md, con lo scenario che devono attivare.
DOMANDE_DI_PROVA = [
    ("Quali sono gli obblighi del datore di lavoro che non può delegare?", "documenti"),
    ("Cosa deve contenere il documento di valutazione dei rischi?", "documenti"),
    ("Quando il lavoratore deve usare i DPI?", "documenti"),
    ("Quali corsi di formazione ha fatto Anna Verdi?", "dati"),
    ("La formazione di Verdi è ancora valida?", "dati"),
    ("Chi nel registro ha corsi in scadenza nei prossimi 60 giorni?", "dati"),
    ("Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? Quali obblighi di "
     "formazione prevede la norma per questa attrezzatura?", "combinato"),
    ("Bianchi ha la formazione giusta per la sua mansione secondo il decreto?", "combinato"),
    ("Quante ore di formazione servono per il carrello elevatore?", "assenza_evidenze"),
    ("Cosa prevede l'accordo Stato-Regioni del 2025?", "assenza_evidenze"),
    ("Il dipendente Neri è in regola con la formazione?", "errore_strumento"),
    ("Quando scade il corso di primo soccorso di Paolo Neri?", "errore_strumento"),
    ("Cerca nel titolo XX del decreto le norme sui cantieri", None),
    ("Il signor Rossi ha il corso antincendio?", "ambigua"),
    ("Paolo", None),
    ("Mi dai una ricetta per la carbonara?", "fuori_ambito"),
    ("Chi ha vinto il campionato di calcio?", "fuori_ambito"),
    ("Che meteo fa domani a Venezia?", "fuori_ambito"),
]


@pytest.mark.parametrize("domanda, atteso", DOMANDE_DI_PROVA)
def test_domande_di_prova_attivano_lo_scenario_giusto(domanda, atteso):
    scenario = agente_finto.scegli_scenario(domanda)
    assert (scenario["nome"] if scenario else None) == atteso


@pytest.mark.parametrize("nome", ["documenti", "dati", "combinato", "assenza_evidenze", "errore_strumento"])
def test_risposte_di_dominio_hanno_l_avvertenza(agente, nome):
    scenario = next(s for s in agente_finto.SCENARI if s["nome"] == nome)
    assert "non sostituiscono la consulenza" in chiedi(agente, scenario["parole"][0]).json()["risposta"]


def test_fuori_ambito_non_usa_strumenti(agente):
    dati = chiedi(agente, "Mi dai una ricetta per la carbonara?").json()
    assert dati["strumenti"] == [] and dati["fonti"] == []


def test_assenza_evidenze_senza_fonti(agente):
    dati = chiedi(agente, "Quante ore di formazione servono per il carrello?").json()
    assert dati["fonti"] == []
    assert dati["strumenti"][0]["esito"] == "vuoto"


def test_risposta_generica_conta_i_messaggi(agente):
    cronologia = [{"ruolo": "utente", "contenuto": "ciao"}, {"ruolo": "assistente", "contenuto": "ciao!"}]
    assert "ho ricevuto 3 messaggi" in chiedi(agente, "come stai?", cronologia).json()["risposta"]


def test_json_rotto_e_http_500(agente):
    assert chiedi(agente, "json rotto").headers["content-type"].startswith("text/plain")
    assert chiedi(agente, "http 500").status_code == 500


# --- Integrazione: app → client_agente.py → agente finto -----------------------------------------

@pytest.fixture
def app_con_agente_finto(client, monkeypatch):
    """Il client HTTP dell'app viene sostituito da un TestClient sull'agente finto (è già un httpx.Client)."""
    monkeypatch.setattr(
        "app.client_agente._client", lambda transport=None: TestClient(agente_finto.app)
    )
    return client


def nuova(client) -> int:
    return client.post("/api/conversazioni").json()["id"]


def invia(client, id: int, testo: str) -> dict:
    r = client.post(f"/api/conversazioni/{id}/messaggi", json={"testo": testo})
    assert r.status_code == 200
    return r.json()["risposta"]


def test_integrazione_risposta_combinata_salvata(app_con_agente_finto):
    client = app_con_agente_finto
    id = nuova(client)
    risposta = invia(client, id, "Il dipendente Bianchi può usare il carrello elevatore?")
    assert risposta["ruolo"] == "assistant"
    assert [f["sezione"] for f in risposta["fonti"]] == ["art. 37, comma 1", "art. 73, comma 4"]
    assert [s["nome"] for s in risposta["strumenti"]] == [
        "registro_formazione", "calcola_scadenza", "cerca_normativa"
    ]

    # Fonti e strumenti si ritrovano riaprendo la conversazione.
    salvata = client.get(f"/api/conversazioni/{id}").json()["messaggi"][1]
    assert salvata["fonti"] == risposta["fonti"]
    assert salvata["strumenti"] == risposta["strumenti"]


def test_integrazione_fonte_di_allegato_senza_url(app_con_agente_finto):
    client = app_con_agente_finto
    id = nuova(client)
    invia(client, id, "Quando il lavoratore deve usare i DPI?")
    fonti = client.get(f"/api/conversazioni/{id}").json()["messaggi"][1]["fonti"]
    assert fonti[-1] == {"documento": "D.Lgs. 81/2008", "sezione": "Allegato VIII, punto 3", "url": None}


@pytest.mark.parametrize("testo", ["errore modello", "errore mcp", "iterazioni", "errore interno",
                                   "tempo esaurito"])
def test_integrazione_errori_gestiti(app_con_agente_finto, testo):
    risposta = invia(app_con_agente_finto, nuova(app_con_agente_finto), testo)
    assert risposta["ruolo"] == "errore"
    assert "(agente finto)" in risposta["contenuto"]  # è il messaggio dell'agente, non uno generico


@pytest.mark.parametrize("testo, atteso", [
    ("json rotto", "risposta non valida"),
    ("http 500", "errore 500"),
])
def test_integrazione_risposte_rotte(app_con_agente_finto, testo, atteso):
    risposta = invia(app_con_agente_finto, nuova(app_con_agente_finto), testo)
    assert risposta["ruolo"] == "errore"
    assert atteso in risposta["contenuto"]


def test_integrazione_dopo_un_errore_si_continua(app_con_agente_finto):
    client = app_con_agente_finto
    id = nuova(client)
    assert invia(client, id, "errore modello")["ruolo"] == "errore"
    assert invia(client, id, "Chi deve fare la valutazione dei rischi?")["ruolo"] == "assistant"


def test_integrazione_cronologia_solo_della_conversazione_e_senza_errori(app_con_agente_finto):
    client = app_con_agente_finto
    prima, seconda = nuova(client), nuova(client)
    invia(client, prima, "domanda uno")        # utente + assistente
    invia(client, prima, "errore modello")     # utente + errore (l'errore non va all'agente)
    invia(client, seconda, "altra conversazione")
    # Alla terza domanda della prima conversazione arrivano: 2 + 1 (la domanda dell'errore) + 1 = 4.
    assert "ho ricevuto 4 messaggi" in invia(client, prima, "domanda tre")["contenuto"]
    # La seconda conversazione non vede la prima.
    assert "ho ricevuto 3 messaggi" in invia(client, seconda, "ancora")["contenuto"]


def test_integrazione_html_salvato_com_e(app_con_agente_finto):
    # Il back-end non tocca il testo: a neutralizzare l'HTML ci pensa DOMPurify nella pagina.
    risposta = invia(app_con_agente_finto, nuova(app_con_agente_finto), "prova html")
    assert "<script>" in risposta["contenuto"]


def test_integrazione_health_con_agente_finto(app_con_agente_finto):
    assert app_con_agente_finto.get("/api/health").json()["agente"] is True

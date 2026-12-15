"""Test dell'invio messaggi (agente simulato) e dell'endpoint di salute."""
import pytest

from app.client_agente import AgenteNonDisponibile

RISPOSTA_FINTA = {
    "risposta": "Il datore di lavoro deve valutare i rischi.",
    "fonti": [{"documento": "D.Lgs. 81/2008", "sezione": "Art. 17", "url": "https://www.normattiva.it/"}],
    "strumenti": [{"nome": "cerca", "argomenti": {"q": "rischi"}, "esito": "ok", "durata_ms": 12}],
}


@pytest.fixture
def agente(monkeypatch):
    """Sostituisce l'agente: registra le chiamate e restituisce una risposta fissa."""
    chiamate = []

    def finto(conversazione_id, messaggi):
        chiamate.append({"conversazione_id": conversazione_id, "messaggi": messaggi})
        return RISPOSTA_FINTA

    monkeypatch.setattr("app.main.chiama_agente", finto)
    return chiamate


def nuova(client):
    return client.post("/api/conversazioni").json()["id"]


def invia(client, id, testo):
    return client.post(f"/api/conversazioni/{id}/messaggi", json={"testo": testo})


def test_invio_salva_utente_e_risposta(client, agente):
    id = nuova(client)
    r = invia(client, id, "Chi valuta i rischi?")
    assert r.status_code == 200
    dati = r.json()
    assert dati["utente"]["ruolo"] == "user"
    assert dati["utente"]["contenuto"] == "Chi valuta i rischi?"
    assert dati["risposta"]["ruolo"] == "assistant"
    assert dati["risposta"]["fonti"] == RISPOSTA_FINTA["fonti"]
    assert dati["risposta"]["strumenti"] == RISPOSTA_FINTA["strumenti"]
    messaggi = client.get(f"/api/conversazioni/{id}").json()["messaggi"]
    assert [m["ruolo"] for m in messaggi] == ["user", "assistant"]
    assert messaggi[1]["fonti"] == RISPOSTA_FINTA["fonti"]


def test_titolo_da_primo_messaggio(client, agente):
    id = nuova(client)
    invia(client, id, "a" * 80)
    titolo = client.get(f"/api/conversazioni/{id}").json()["titolo"]
    assert titolo == "a" * 50
    invia(client, id, "secondo messaggio")
    assert client.get(f"/api/conversazioni/{id}").json()["titolo"] == titolo


def test_messaggi_inviati_senza_errori(client, agente, monkeypatch):
    id = nuova(client)
    invia(client, id, "primo")

    def guasto(conversazione_id, messaggi):
        raise AgenteNonDisponibile("agente spento")

    monkeypatch.setattr("app.main.chiama_agente", guasto)
    invia(client, id, "secondo")

    def finto(conversazione_id, messaggi):
        agente.append({"conversazione_id": conversazione_id, "messaggi": messaggi})
        return RISPOSTA_FINTA

    monkeypatch.setattr("app.main.chiama_agente", finto)
    invia(client, id, "terzo")

    ultima = agente[-1]
    assert ultima["conversazione_id"] == str(id)
    # Formato del contratto /chat: ruoli in italiano, errori esclusi, ultimo messaggio dell'utente.
    assert ultima["messaggi"] == [
        {"ruolo": "utente", "contenuto": "primo"},
        {"ruolo": "assistente", "contenuto": RISPOSTA_FINTA["risposta"]},
        {"ruolo": "utente", "contenuto": "secondo"},
        {"ruolo": "utente", "contenuto": "terzo"},
    ]


def test_agente_non_disponibile_salva_errore(client, monkeypatch):
    def guasto(conversazione_id, messaggi):
        raise AgenteNonDisponibile("L'agente non risponde.")

    monkeypatch.setattr("app.main.chiama_agente", guasto)
    id = nuova(client)
    r = invia(client, id, "ciao")
    assert r.status_code == 200
    assert r.json()["risposta"]["ruolo"] == "errore"
    assert r.json()["risposta"]["contenuto"] == "L'agente non risponde."
    messaggi = client.get(f"/api/conversazioni/{id}").json()["messaggi"]
    assert [m["ruolo"] for m in messaggi] == ["user", "errore"]


def test_testo_vuoto_422(client, agente):
    id = nuova(client)
    assert invia(client, id, "   ").status_code == 422
    assert agente == []
    assert client.get(f"/api/conversazioni/{id}").json()["messaggi"] == []


def test_conversazione_inesistente_404(client, agente):
    assert invia(client, 999, "ciao").status_code == 404
    assert agente == []


def test_invio_aggiorna_ordine_elenco(client, agente):
    a = nuova(client)
    b = nuova(client)
    invia(client, a, "ciao")
    elenco = client.get("/api/conversazioni").json()
    assert [c["id"] for c in elenco] == [a, b]


def test_health(client, monkeypatch):
    monkeypatch.setattr("app.main.stato_agente", lambda: None)
    assert client.get("/api/health").json() == {
        "backend": "ok",
        "database": True,
        "agente": False,
    }


def test_primo_messaggio_non_sovrascrive_titolo_scelto(client, agente):
    id = nuova(client)
    client.patch(f"/api/conversazioni/{id}", json={"titolo": "Formazione Bianchi"})
    invia(client, id, "Bianchi è in regola?")
    assert client.get(f"/api/conversazioni/{id}").json()["titolo"] == "Formazione Bianchi"

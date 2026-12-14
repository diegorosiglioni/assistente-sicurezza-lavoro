"""Test del client verso il servizio agente, con risposte HTTP simulate."""
import json

import httpx
import pytest

from app import client_agente
from app.client_agente import AgenteNonDisponibile


def usa_trasporto(monkeypatch, gestore):
    """Fa passare le chiamate del client da un gestore finto invece che dalla rete."""
    trasporto = httpx.MockTransport(gestore)
    originale = client_agente._client
    monkeypatch.setattr(client_agente, "_client", lambda: originale(transport=trasporto))


def test_risposta_valida(monkeypatch):
    corpo = {
        "risposta": "ok",
        "fonti": [{"documento": "D.Lgs. 81/2008", "sezione": "art. 73, comma 4", "url": None}],
        "strumenti": [],
        "errore": None,
    }
    messaggi = [{"ruolo": "utente", "contenuto": "ciao"}]
    ricevuto = {}

    def gestore(richiesta):
        ricevuto["url"] = str(richiesta.url)
        ricevuto["json"] = json.loads(richiesta.read())
        return httpx.Response(200, json=corpo)

    usa_trasporto(monkeypatch, gestore)
    risultato = client_agente.chiama_agente("7", messaggi)
    assert risultato == {k: corpo[k] for k in ("risposta", "fonti", "strumenti")}
    assert ricevuto["url"].endswith("/chat")
    assert ricevuto["json"] == {"conversazione_id": "7", "messaggi": messaggi}


def test_errore_gestito_con_status_200(monkeypatch):
    # Contratto: l'agente segnala i propri errori con HTTP 200 e il campo "errore".
    corpo = {
        "risposta": None,
        "fonti": [],
        "strumenti": [],
        "errore": {"codice": "MODELLO_NON_DISPONIBILE", "messaggio": "LM Studio non risponde"},
    }
    usa_trasporto(monkeypatch, lambda r: httpx.Response(200, json=corpo))
    with pytest.raises(AgenteNonDisponibile, match="LM Studio non risponde"):
        client_agente.chiama_agente("1", [])


def test_status_500_con_errore(monkeypatch):
    usa_trasporto(monkeypatch, lambda r: httpx.Response(500, json={"detail": "x"}))
    with pytest.raises(AgenteNonDisponibile, match="500"):
        client_agente.chiama_agente("1", [])


def test_json_malformato(monkeypatch):
    usa_trasporto(monkeypatch, lambda r: httpx.Response(200, content=b"non json"))
    with pytest.raises(AgenteNonDisponibile):
        client_agente.chiama_agente("1", [])


def test_json_senza_risposta(monkeypatch):
    usa_trasporto(monkeypatch, lambda r: httpx.Response(200, json={"fonti": []}))
    with pytest.raises(AgenteNonDisponibile):
        client_agente.chiama_agente("1", [])


def test_timeout(monkeypatch):
    def gestore(richiesta):
        raise httpx.ReadTimeout("troppo lento", request=richiesta)

    usa_trasporto(monkeypatch, gestore)
    with pytest.raises(AgenteNonDisponibile, match="tempo"):
        client_agente.chiama_agente("1", [])


def test_stato_agente_spento(monkeypatch):
    def gestore(richiesta):
        raise httpx.ConnectError("rifiutata", request=richiesta)

    usa_trasporto(monkeypatch, gestore)
    assert client_agente.stato_agente() is None


def test_stato_agente_ok(monkeypatch):
    usa_trasporto(monkeypatch, lambda r: httpx.Response(200, json={"stato": "ok"}))
    assert client_agente.stato_agente() == {"stato": "ok"}

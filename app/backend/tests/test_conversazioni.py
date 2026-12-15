"""Test delle API delle conversazioni (crea, elenco, dettaglio, rinomina, elimina)."""


def test_crea_conversazione(client):
    r = client.post("/api/conversazioni")
    assert r.status_code == 201
    dati = r.json()
    assert dati["titolo"] == "Nuova conversazione"
    assert "id" in dati and "aggiornata_il" in dati


def test_elenco_piu_recente_in_alto(client):
    a = client.post("/api/conversazioni").json()
    b = client.post("/api/conversazioni").json()
    elenco = client.get("/api/conversazioni").json()
    assert [c["id"] for c in elenco] == [b["id"], a["id"]]


def test_dettaglio_con_messaggi_vuoti(client):
    c = client.post("/api/conversazioni").json()
    r = client.get(f"/api/conversazioni/{c['id']}")
    assert r.status_code == 200
    assert r.json()["messaggi"] == []


def test_dettaglio_inesistente_404(client):
    assert client.get("/api/conversazioni/999").status_code == 404


def test_elimina_conversazione(client):
    c = client.post("/api/conversazioni").json()
    assert client.delete(f"/api/conversazioni/{c['id']}").status_code == 204
    assert client.get(f"/api/conversazioni/{c['id']}").status_code == 404


def test_elimina_inesistente_404(client):
    assert client.delete("/api/conversazioni/999").status_code == 404


def test_pagina_principale_servita(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]


def test_rinomina_conversazione(client):
    c = client.post("/api/conversazioni").json()
    r = client.patch(f"/api/conversazioni/{c['id']}", json={"titolo": "  Carrelli elevatori  "})
    assert r.status_code == 200
    assert r.json()["titolo"] == "Carrelli elevatori"  # spazi tolti
    assert client.get(f"/api/conversazioni/{c['id']}").json()["titolo"] == "Carrelli elevatori"


def test_rinomina_non_cambia_ordine(client):
    a = client.post("/api/conversazioni").json()
    b = client.post("/api/conversazioni").json()
    client.patch(f"/api/conversazioni/{a['id']}", json={"titolo": "Vecchia"})
    elenco = client.get("/api/conversazioni").json()
    assert [c["id"] for c in elenco] == [b["id"], a["id"]]


def test_rinomina_titolo_non_valido_422(client):
    c = client.post("/api/conversazioni").json()
    assert client.patch(f"/api/conversazioni/{c['id']}", json={"titolo": "   "}).status_code == 422
    assert client.patch(f"/api/conversazioni/{c['id']}", json={"titolo": "x" * 101}).status_code == 422


def test_rinomina_inesistente_404(client):
    assert client.patch("/api/conversazioni/999", json={"titolo": "Prova"}).status_code == 404

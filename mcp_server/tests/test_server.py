"""Test del server MCP: client MCP vero collegato in-process (nessuna porta aperta)."""

import asyncio
import sys

import pytest
from mcp import Client
from starlette.testclient import TestClient

from mcp_server.server import server


def chiama(nome: str, argomenti: dict) -> tuple[bool, dict | None]:
    async def _():
        async with Client(server) as c:
            r = await c.call_tool(nome, argomenti)
            return r.is_error, r.structured_content
    return asyncio.run(_())


def test_espone_i_tre_strumenti_con_descrizioni():
    async def _():
        async with Client(server) as c:
            return (await c.list_tools()).tools
    strumenti = {t.name: t for t in asyncio.run(_())}
    assert set(strumenti) == {"registro_formazione", "calcola_scadenza", "cerca_normativa"}
    for t in strumenti.values():
        assert t.description
        assert all(p.get("description") for p in t.input_schema["properties"].values())
    assert strumenti["calcola_scadenza"].input_schema["required"] == ["data_corso", "validita_anni"]


def test_registro_formazione(db_registro, monkeypatch):
    monkeypatch.setenv("REGISTRO_DB_PATH", str(db_registro))
    errore, r = chiama("registro_formazione", {"dipendente": "Bianchi"})
    assert not errore and r["dipendente"]["id"] == "D007" and r["errore"] is None
    errore, r = chiama("registro_formazione", {"dipendente": "Rossi"})
    assert not errore and r["errore"]["codice"] == "NOME_AMBIGUO" and len(r["errore"]["candidati"]) == 2


def test_registro_senza_database(monkeypatch):
    monkeypatch.delenv("REGISTRO_DB_PATH", raising=False)
    errore, r = chiama("registro_formazione", {"dipendente": "Bianchi"})
    assert not errore and r["errore"]["codice"] == "REGISTRO_NON_DISPONIBILE"


def test_calcola_scadenza():
    errore, r = chiama("calcola_scadenza", {"data_corso": "2021-03-15", "validita_anni": 5,
                                            "data_riferimento": "2026-11-30"})
    assert not errore and r == {"data_scadenza": "2026-03-15", "stato": "scaduto", "giorni_residui": -260,
                                "errore": None}
    errore, r = chiama("calcola_scadenza", {"data_corso": "15/03/2021", "validita_anni": 5})
    assert not errore and r["errore"]["codice"] == "DATA_NON_VALIDA"


def test_argomenti_di_tipo_sbagliato_diventano_errore_mcp():
    # La validazione dei tipi la fa l'SDK prima di chiamare lo strumento: il risultato è is_error,
    # che l'agente registra con esito "errore" (non è un'eccezione verso l'agente).
    errore, _ = chiama("calcola_scadenza", {"data_corso": "2021-03-15", "validita_anni": "cinque"})
    assert errore


def test_cerca_normativa_con_il_retrieval_finto(monkeypatch):
    monkeypatch.delenv("RETRIEVAL_MOCK_GUASTO", raising=False)
    errore, r = chiama("cerca_normativa", {"query": "formazione carrello elevatore", "k": 3})
    assert not errore and r["errore"] is None and r["risultati"]
    assert {"id", "fonte", "articolo", "comma", "allegato", "url", "punteggio"} <= set(r["risultati"][0])
    errore, r = chiama("cerca_normativa", {"query": "cantieri", "titolo": "XX"})
    assert not errore and r["errore"]["codice"] == "FILTRO_NON_VALIDO"


def test_cerca_normativa_servizio_guasto(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_MOCK_GUASTO", "1")
    _, r = chiama("cerca_normativa", {"query": "formazione"})
    assert r["errore"]["codice"] == "SERVIZIO_NON_DISPONIBILE"


def test_cerca_normativa_retrieval_non_importabile(monkeypatch):
    # Simula un retrieval che non si carica (es. libreria mancante): niente eccezioni, errore del contratto.
    monkeypatch.setitem(sys.modules, "retrieval.search", None)
    _, r = chiama("cerca_normativa", {"query": "formazione", "titolo": "I"})
    assert r["errore"]["codice"] == "SERVIZIO_NON_DISPONIBILE"
    assert r["risultati"] == [] and r["filtri"] == {"titolo": "I", "allegato": None}


def test_health():
    with TestClient(server.streamable_http_app()) as http:
        r = http.get("/health")
    assert r.status_code == 200 and r.json() == {"stato": "ok"}


def test_main_senza_porta(monkeypatch):
    from mcp_server import server as modulo
    monkeypatch.delenv("MCP_PORT", raising=False)
    assert modulo.main() == 2


@pytest.mark.parametrize("nome", ["registro_formazione", "calcola_scadenza", "cerca_normativa"])
def test_nessuna_eccezione_anche_se_l_implementazione_esplode(monkeypatch, nome):
    from mcp_server import registro, scadenze

    def esplode(*a, **k):
        raise RuntimeError("guasto imprevisto")
    monkeypatch.setattr(registro, "registro_formazione", esplode)
    monkeypatch.setattr(scadenze, "calcola_scadenza", esplode)
    monkeypatch.setattr("retrieval.search.cerca_normativa", esplode)
    argomenti = {"registro_formazione": {"dipendente": "X"},
                 "calcola_scadenza": {"data_corso": "2021-03-15", "validita_anni": 5},
                 "cerca_normativa": {"query": "x"}}[nome]
    errore, r = chiama(nome, argomenti)
    assert not errore and r["errore"]["codice"] and "guasto imprevisto" in r["errore"]["messaggio"]


VARIABILI_RETRIEVAL = ("QDRANT_URL", "QDRANT_COLLECTION", "EMBEDDING_BASE_URL", "EMBEDDING_MODEL", "RERANK_BASE_URL")


@pytest.mark.retrieval_vero
def test_retrieval_vero_senza_servizi_da_errore_del_contratto(monkeypatch):
    """Retrieval vero di Diego senza Qdrant né LM Studio: SERVIZIO_NON_DISPONIBILE nel formato del contratto."""
    for v in VARIABILI_RETRIEVAL:
        monkeypatch.delenv(v, raising=False)
    errore, r = chiama("cerca_normativa", {"query": "formazione carrello elevatore", "k": 3})
    assert not errore and r["errore"]["codice"] == "SERVIZIO_NON_DISPONIBILE"
    assert r["risultati"] == [] and r["query"] == "formazione carrello elevatore"
    assert r["filtri"] == {"titolo": None, "allegato": None}


@pytest.mark.retrieval_vero
def test_retrieval_vero_controlla_i_filtri_prima_del_servizio(monkeypatch):
    for v in VARIABILI_RETRIEVAL:
        monkeypatch.delenv(v, raising=False)
    _, r = chiama("cerca_normativa", {"query": "cantieri", "titolo": "XX"})
    assert r["errore"]["codice"] == "FILTRO_NON_VALIDO"

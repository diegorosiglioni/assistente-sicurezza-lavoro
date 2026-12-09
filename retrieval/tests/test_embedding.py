"""Test di retrieval/configurazione.py e retrieval/embedding.py, senza LM Studio.

Al posto di httpx.post mettiamo una funzione finta che registra cosa le viene passato
(URL, corpo JSON, timeout) e restituisce una risposta scelta dal test.
"""

import httpx
import pytest

from retrieval import embedding
from retrieval.configurazione import ErroreConfigurazione, variabile_obbligatoria
from retrieval.embedding import ErroreEmbedding, calcola_embedding

# --- variabile_obbligatoria -------------------------------------------------------------


def test_variabile_obbligatoria_mancante_o_vuota(monkeypatch):
    # Impostata ma di soli spazi: per noi è come mancante.
    monkeypatch.setenv("QDRANT_URL", "   ")
    with pytest.raises(ErroreConfigurazione, match="QDRANT_URL"):
        variabile_obbligatoria("QDRANT_URL")
    # Del tutto assente.
    monkeypatch.delenv("QDRANT_URL")
    with pytest.raises(ErroreConfigurazione, match="QDRANT_URL"):
        variabile_obbligatoria("QDRANT_URL")


def test_variabile_obbligatoria_toglie_spazi(monkeypatch):
    monkeypatch.setenv("QDRANT_URL", " http://q:6333 ")
    assert variabile_obbligatoria("QDRANT_URL") == "http://q:6333"


# --- calcola_embedding ---------------------------------------------------------------------


@pytest.fixture
def lm_studio_finto(monkeypatch):
    """Imposta le variabili e sostituisce httpx.post con un finto.

    Restituisce un dizionario: il test mette in "risposta" cosa deve rispondere il finto
    (una httpx.Response o un'eccezione da sollevare) e legge in "chiamate" cosa ha ricevuto.
    """
    # Barra finale apposta: l'URL finale non deve avere "//".
    monkeypatch.setenv("EMBEDDING_BASE_URL", "http://lm:1234/v1/")
    monkeypatch.setenv("EMBEDDING_MODEL", "modello-finto")
    stato = {
        "chiamate": [],
        "risposta": httpx.Response(200, json={"data": [
            {"index": 0, "embedding": [1.0, 0.0]},
            {"index": 1, "embedding": [0.0, 1.0]},
        ]}),
    }

    def post_finto(url, json, timeout):
        stato["chiamate"].append({"url": url, "json": json, "timeout": timeout})
        if isinstance(stato["risposta"], Exception):
            raise stato["risposta"]
        risposta = stato["risposta"]
        # raise_for_status() vuole sapere a quale richiesta appartiene la risposta.
        risposta.request = httpx.Request("POST", url)
        return risposta

    monkeypatch.setattr(embedding.httpx, "post", post_finto)
    return stato


def test_richiesta_inviata(lm_studio_finto):
    assert calcola_embedding(["a", "b"]) == [[1.0, 0.0], [0.0, 1.0]]
    (chiamata,) = lm_studio_finto["chiamate"]
    assert chiamata["url"] == "http://lm:1234/v1/embeddings"
    assert chiamata["json"] == {"model": "modello-finto", "input": ["a", "b"]}
    assert chiamata["timeout"] == 120.0  # predefinito: quello dell'ingestion


def test_timeout_passato(lm_studio_finto):
    lm_studio_finto["risposta"] = httpx.Response(200, json={"data": [{"index": 0, "embedding": [1.0]}]})
    calcola_embedding(["a"], timeout=15.0)
    assert lm_studio_finto["chiamate"][0]["timeout"] == 15.0


def test_ordine_dal_campo_index(lm_studio_finto):
    # LM Studio potrebbe restituire i vettori in un altro ordine: fa fede "index".
    lm_studio_finto["risposta"] = httpx.Response(200, json={"data": [
        {"index": 1, "embedding": [0.0, 1.0]},
        {"index": 0, "embedding": [1.0, 0.0]},
    ]})
    assert calcola_embedding(["a", "b"]) == [[1.0, 0.0], [0.0, 1.0]]


def test_lista_vuota_nessuna_chiamata(lm_studio_finto):
    assert calcola_embedding([]) == []
    assert lm_studio_finto["chiamate"] == []


def test_variabile_mancante(lm_studio_finto, monkeypatch):
    monkeypatch.delenv("EMBEDDING_MODEL")
    with pytest.raises(ErroreConfigurazione, match="EMBEDDING_MODEL"):
        calcola_embedding(["a"])


@pytest.mark.parametrize("risposta", [
    httpx.Response(500, text="errore"),                                    # errore HTTP
    httpx.Response(200, text="non json"),                                  # JSON non valido
    httpx.Response(200, json={"data": [{"index": 0, "embedding": [1]}]}),  # 1 vettore per 2 testi
    httpx.Response(200, json={"niente": []}),                              # manca "data"
], ids=["http_500", "json_non_valido", "vettori_mancanti", "senza_data"])
def test_risposta_non_valida(risposta, lm_studio_finto):
    lm_studio_finto["risposta"] = risposta
    with pytest.raises(ErroreEmbedding):
        calcola_embedding(["a", "b"])


def test_servizio_irraggiungibile(lm_studio_finto):
    lm_studio_finto["risposta"] = httpx.ConnectError("rifiutata")
    with pytest.raises(ErroreEmbedding, match="non raggiungibile"):
        calcola_embedding(["a", "b"])


def test_errore_http_riporta_codice_e_motivo(lm_studio_finto):
    # LM Studio è acceso ma rifiuta la richiesta (es. modello non caricato o id sbagliato):
    # non è "non raggiungibile", e il motivo scritto nel corpo della risposta non va perso.
    lm_studio_finto["risposta"] = httpx.Response(400, json={"error": "Model 'modello-finto' not found"})
    with pytest.raises(ErroreEmbedding) as info:
        calcola_embedding(["a", "b"])
    messaggio = str(info.value)
    assert "400" in messaggio
    assert "Model 'modello-finto' not found" in messaggio
    assert "non raggiungibile" not in messaggio


def test_url_malformato(monkeypatch):
    # Niente finto: è il vero httpx a rifiutare la porta "abc", prima di qualsiasi rete.
    # httpx.InvalidURL NON è un httpx.HTTPError: senza una cattura apposta uscirebbe così com'è.
    monkeypatch.setenv("EMBEDDING_BASE_URL", "http://lm:abc/v1")
    monkeypatch.setenv("EMBEDDING_MODEL", "modello-finto")
    with pytest.raises(ErroreEmbedding, match="abc"):
        calcola_embedding(["a"])

"""Test di retrieval/rerank.py, senza llama-server.

Come in test_embedding.py: al posto di httpx.post mettiamo una funzione finta che registra cosa le viene
passato (URL, corpo JSON, timeout) e restituisce una risposta scelta dal test.
"""

import httpx
import pytest

from retrieval import rerank
from retrieval.configurazione import ErroreConfigurazione
from retrieval.rerank import ErroreRerank, reranker_attivo, riordina


@pytest.fixture
def reranker_finto(monkeypatch):
    """Imposta RERANK_BASE_URL e sostituisce httpx.post con un finto.

    Restituisce un dizionario: il test mette in "risposta" cosa deve rispondere il finto (una
    httpx.Response o un'eccezione da sollevare) e legge in "chiamate" cosa ha ricevuto.
    """
    # Barra finale apposta: l'URL finale non deve avere "//".
    monkeypatch.setenv("RERANK_BASE_URL", "http://rr:8081/v1/")
    stato = {
        "chiamate": [],
        # Due voti, in ordine INVERSO rispetto ai testi: l'indice 1 arriva per primo.
        "risposta": httpx.Response(200, json={"results": [
            {"index": 1, "relevance_score": 0.0},
            {"index": 0, "relevance_score": 1000.0},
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

    monkeypatch.setattr(rerank.httpx, "post", post_finto)
    return stato


# --- riordina: richiesta e voti --------------------------------------------------------------------


def test_richiesta_inviata(reranker_finto):
    riordina("domanda", ["a", "b"])
    (chiamata,) = reranker_finto["chiamate"]
    assert chiamata["url"] == "http://rr:8081/v1/rerank"
    # top_n esplicito: vogliamo TUTTI i voti, qualunque sia il valore predefinito di llama-server.
    assert chiamata["json"] == {"query": "domanda", "documents": ["a", "b"], "top_n": 2}
    assert chiamata["timeout"] == 60.0


def test_voti_nell_ordine_dei_testi(reranker_finto):
    # La risposta arriva con l'indice 1 per primo: fa fede "index", non la posizione.
    # Sigmoide: 1000 → 1, 0 → 0,5.
    assert riordina("domanda", ["a", "b"]) == [pytest.approx(1.0), 0.5]


def test_sigmoide_voto_molto_negativo(reranker_finto):
    # Con la forma 1/(1+e^-x), e^1000 andrebbe in overflow (OverflowError): serve la seconda forma.
    reranker_finto["risposta"] = httpx.Response(200, json={"results": [{"index": 0, "relevance_score": -1000.0}]})
    assert riordina("domanda", ["a"]) == [pytest.approx(0.0)]


def test_voto_intero_accettato(reranker_finto):
    # Nel JSON 0 e 0.0 sono numeri tutti e due: un voto intero va bene.
    reranker_finto["risposta"] = httpx.Response(200, json={"results": [{"index": 0, "relevance_score": 0}]})
    assert riordina("domanda", ["a"]) == [0.5]


def test_lista_vuota_nessuna_chiamata(reranker_finto):
    assert riordina("domanda", []) == []
    assert reranker_finto["chiamate"] == []


def test_variabile_mancante(reranker_finto, monkeypatch):
    monkeypatch.delenv("RERANK_BASE_URL")
    with pytest.raises(ErroreConfigurazione, match="RERANK_BASE_URL"):
        riordina("domanda", ["a"])


# --- riordina: risposte non utilizzabili -------------------------------------------------------------


def _risultati(*coppie: tuple[object, object]) -> httpx.Response:
    """Risposta 200 con un elemento {"index", "relevance_score"} per ogni coppia."""
    return httpx.Response(200, json={"results": [{"index": i, "relevance_score": v} for i, v in coppie]})


@pytest.mark.parametrize("risposta", [
    httpx.Response(500, text="errore"),
    httpx.Response(200, text="non json"),
    httpx.Response(200, json={"niente": []}),
    _risultati((0, 1.0)),                      # un voto per due testi
    _risultati((0, 1.0), (0, 2.0)),            # indice 0 due volte, l'1 manca
    _risultati((0, 1.0), (2, 2.0)),            # indice 2 con due testi (vanno da 0 a 1)
    _risultati((0, 1.0), (True, 2.0)),         # in Python True == 1: va rifiutato lo stesso
    _risultati((0, 1.0), (1, "alto")),
    _risultati((0, 1.0), (1, True)),
    # httpx 0.29 rifiuta float("inf") in json=: corpo scritto a mano, json.loads rilegge Infinity.
    httpx.Response(200, content=b'{"results": [{"index": 0, "relevance_score": Infinity},'
                                b' {"index": 1, "relevance_score": 0}]}'),
], ids=["http_500", "json_non_valido", "senza_results", "indice_mancante", "indice_ripetuto",
        "indice_fuori_intervallo", "indice_booleano", "voto_non_numerico", "voto_booleano", "voto_infinito"])
def test_risposta_non_valida(risposta, reranker_finto):
    reranker_finto["risposta"] = risposta
    with pytest.raises(ErroreRerank):
        riordina("domanda", ["a", "b"])


def test_errore_http_riporta_codice_e_motivo(reranker_finto):
    # llama-server è acceso ma rifiuta la richiesta (es. un frammento più lungo del contesto):
    # il motivo scritto nel corpo della risposta non va perso.
    reranker_finto["risposta"] = httpx.Response(500, json={"error": "input is too large"})
    with pytest.raises(ErroreRerank) as info:
        riordina("domanda", ["a", "b"])
    messaggio = str(info.value)
    assert "500" in messaggio and "input is too large" in messaggio
    assert "reranker" in messaggio.lower()


@pytest.mark.parametrize("eccezione", [httpx.ConnectError("rifiutata"), httpx.ReadTimeout("lento")],
                         ids=["rete", "timeout"])
def test_reranker_irraggiungibile(reranker_finto, eccezione):
    reranker_finto["risposta"] = eccezione
    with pytest.raises(ErroreRerank, match=r"non raggiungibile.*http://rr:8081/v1/rerank"):
        riordina("domanda", ["a", "b"])


def test_url_malformato(monkeypatch):
    # Niente finto: è il vero httpx a rifiutare la porta "abc", prima di qualsiasi rete.
    # httpx.InvalidURL NON è un httpx.HTTPError: senza una cattura apposta uscirebbe così com'è.
    monkeypatch.setenv("RERANK_BASE_URL", "http://rr:abc/v1")
    with pytest.raises(ErroreRerank, match="abc"):
        riordina("domanda", ["a"])


# --- reranker_attivo ----------------------------------------------------------------------------------


@pytest.mark.parametrize("valore, atteso", [(None, False), ("", False), ("   ", False),
                                            ("http://rr:8081/v1", True)])
def test_reranker_attivo(monkeypatch, valore, atteso):
    if valore is not None:
        monkeypatch.setenv("RERANK_BASE_URL", valore)
    assert reranker_attivo() is atteso


def test_reranker_spento_in_ogni_test():
    # Nella fase 4 Diego lancia la suite con RERANK_BASE_URL impostata: ambiente_pulito (conftest.py)
    # deve toglierla, altrimenti i test di oggi di test_search.py accenderebbero il reranker.
    # Questo test ha senso solo lanciato CON la variabile impostata (Passo 5 del Task 1 del piano).
    assert reranker_attivo() is False

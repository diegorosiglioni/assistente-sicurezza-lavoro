"""Configurazione comune dei test di retrieval.

pytest carica questo file automaticamente prima dei test della cartella.
"""

import functools
import os

import httpx
import pytest
from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse

from retrieval.ingest.chunk import crea_frammenti
from retrieval.ingest.index import collezione_completa, metadati_collezione
from retrieval.ingest.parse import PERCORSO_PREDEFINITO, leggi_decreto

# Le quattro variabili dei servizi veri (LM Studio e Qdrant).
_VARIABILI_SERVIZI = ("EMBEDDING_BASE_URL", "EMBEDDING_MODEL", "QDRANT_URL", "QDRANT_COLLECTION")

# Valori letti UNA volta, quando pytest importa questo file: cioè PRIMA che `ambiente_pulito`
# (sotto) li cancelli all'inizio di ogni test. Servono solo alla fixture `ambiente_vero`.
_AMBIENTE_ORIGINALE: dict[str, str | None] = {nome: os.environ.get(nome) for nome in _VARIABILI_SERVIZI}

# Lo stesso per il reranker, ma in una variabile A PARTE (piano della fase 3, "Scelta di Claude"):
# `ambiente_vero` salta il test se manca UNA QUALSIASI variabile di _AMBIENTE_ORIGINALE e le rimette TUTTE.
# Con RERANK_BASE_URL lì dentro, i test di oggi sul sistema vero verrebbero saltati a reranker spento e
# userebbero il reranker a reranker acceso. Serve solo alla fixture `reranker_vero`.
_RERANK_ORIGINALE: str | None = os.environ.get("RERANK_BASE_URL")

# Attesa massima per "il servizio risponde?": breve, così a servizi spenti la suite non rallenta.
_TIMEOUT_CONTROLLO = 5

# Variabili d'ambiente che cambiano il comportamento del retrieval (ricerca, embedding, Qdrant).
# Le quattro di embedding e Qdrant non hanno valori predefiniti nel codice: se un test le vuole,
# le imposta da sé (valori finti), così nessun test parla per sbaglio con i servizi veri.
_VARIABILI_RETRIEVAL = (
    "RETRIEVAL_SOGLIA_PUNTEGGIO",
    "EMBEDDING_BASE_URL",
    "EMBEDDING_MODEL",
    "QDRANT_URL",
    "QDRANT_COLLECTION",
    # Il reranker è un esperimento acceso a mano (design della fase 3, §3): spento è il predefinito anche nei
    # test, altrimenti chi lancia la suite con la variabile impostata accenderebbe il reranker nei test di oggi.
    "RERANK_BASE_URL",
    # Anche la riscrittura della query è un esperimento spento per predefinito (design del 2026-12-15): con
    # le due variabili impostate dall'esterno, i test di oggi di test_search.py chiamerebbero il modello.
    "RISCRITTURA_BASE_URL",
    "RISCRITTURA_MODEL",
    # La divisione delle domande doppie usa le variabili dell'agente (LLM_*), che nei container ci sono già
    # (design del 2026-12-15 sulle domande doppie): senza toglierle, i test di oggi chiamerebbero LM Studio.
    "LLM_BASE_URL",
    "LLM_MODEL",
    "RETRIEVAL_DIVIDI_DOMANDE",
)


def pytest_configure(config: pytest.Config) -> None:
    """Zittisce UN avviso atteso (solo quello, con il suo testo esatto).

    Nei test usiamo QdrantClient(":memory:"), che ignora gli indici sul payload e lo segnala con
    un UserWarning a ogni create_payload_index. Il Qdrant vero (Docker) li usa; in memoria i filtri
    funzionano lo stesso, solo senza indice. Qualsiasi altro avviso resta visibile.
    """
    config.addinivalue_line(
        "filterwarnings", "ignore:Payload indexes have no effect in the local Qdrant:UserWarning"
    )


@pytest.fixture(autouse=True)
def ambiente_pulito(monkeypatch: pytest.MonkeyPatch) -> None:
    """Toglie le variabili di retrieval prima di OGNI test (autouse=True).

    Così i risultati non dipendono da cosa è impostato sul PC di chi lancia i test.
    Un test che vuole una variabile la imposta da sé con monkeypatch.setenv(...);
    monkeypatch ripristina tutto automaticamente alla fine del test.
    """
    for nome in _VARIABILI_RETRIEVAL:
        monkeypatch.delenv(nome, raising=False)  # raising=False: nessun errore se non c'è


@functools.cache  # calcolato una volta sola per tutta la suite (legge e divide il decreto: ~1 s)
def _decreto_vero() -> tuple[int, str]:
    """Numero di frammenti del decreto (= punti della collezione completa) e versione del testo."""
    decreto = leggi_decreto(PERCORSO_PREDEFINITO)
    return len(crea_frammenti(decreto)), decreto.versione


@pytest.fixture
def ambiente_vero(monkeypatch: pytest.MonkeyPatch) -> None:
    """Rimette le variabili dei servizi veri, oppure SALTA il test se il sistema vero non è pronto.

    Non è autouse: la usano solo i test di test_sistema_vero.py. Gira DOPO `ambiente_pulito`
    (pytest esegue prima le fixture autouse), quindi rimette ciò che quella ha appena tolto.
    Il test si salta (skip, non fallisce) se:
    1. manca una delle quattro variabili (chi lancia i test non ha configurato il sistema vero);
    2. LM Studio non risponde a GET {EMBEDDING_BASE_URL}/models;
    3. Qdrant non risponde;
    4. la collezione non è completa (ingestion non fatta o interrotta a metà) o ha metadati diversi
       (calcolata con un altro modello o da un'altra versione del testo).
    Così chi non ha Docker né LM Studio vede la suite verde, con questi test "skipped".
    """
    mancanti = [nome for nome, valore in _AMBIENTE_ORIGINALE.items() if not valore]
    if mancanti:
        pytest.skip(f"sistema vero non configurato, mancano: {', '.join(mancanti)}")
    for nome, valore in _AMBIENTE_ORIGINALE.items():
        monkeypatch.setenv(nome, valore)  # monkeypatch le ritoglie alla fine del test

    url_embedding = _AMBIENTE_ORIGINALE["EMBEDDING_BASE_URL"].rstrip("/")
    try:
        httpx.get(f"{url_embedding}/models", timeout=_TIMEOUT_CONTROLLO).raise_for_status()
    except httpx.HTTPError as e:  # connessione rifiutata, timeout, risposta 4xx/5xx
        pytest.skip(f"LM Studio non risponde ({url_embedding}): {type(e).__name__}")

    url_qdrant = _AMBIENTE_ORIGINALE["QDRANT_URL"]
    nome = _AMBIENTE_ORIGINALE["QDRANT_COLLECTION"]
    # check_compatibility=False: niente controllo di versione all'avvio, che a Qdrant spento
    # stamperebbe un avviso "Failed to obtain server version" prima ancora dello skip.
    client = QdrantClient(url=url_qdrant, timeout=_TIMEOUT_CONTROLLO, check_compatibility=False)
    try:
        client.get_collections()  # una richiesta leggera: Qdrant risponde?
        attesi, versione = _decreto_vero()
        metadati = metadati_collezione(_AMBIENTE_ORIGINALE["EMBEDDING_MODEL"], versione)
        completa = collezione_completa(client, nome, attesi, metadati)
    except (ResponseHandlingException, UnexpectedResponse) as e:  # spento / risposta d'errore
        pytest.skip(f"Qdrant non risponde ({url_qdrant}): {type(e).__name__}")
    finally:
        client.close()
    if not completa:
        pytest.skip(
            f"collezione {nome} assente, incompleta o con metadati diversi "
            f"(attesi {attesi} punti e {metadati}): "
            "eseguire l'ingestion (python -m retrieval.ingest.index)"
        )


@pytest.fixture
def reranker_vero(monkeypatch: pytest.MonkeyPatch) -> None:
    """Rimette RERANK_BASE_URL, oppure SALTA il test se il reranker vero (llama-server) non è pronto.

    Come `ambiente_vero`, ma da sola: al reranker non servono Qdrant né LM Studio. Il test si salta se la
    variabile manca (vuota o di soli spazi conta come mancante, come in rerank.reranker_attivo) o se
    llama-server non risponde a GET {RERANK_BASE_URL}/models.
    """
    if not (_RERANK_ORIGINALE and _RERANK_ORIGINALE.strip()):
        pytest.skip("reranker non configurato, manca: RERANK_BASE_URL")
    monkeypatch.setenv("RERANK_BASE_URL", _RERANK_ORIGINALE)  # monkeypatch la ritoglie alla fine del test

    url = _RERANK_ORIGINALE.strip().rstrip("/")
    try:
        httpx.get(f"{url}/models", timeout=_TIMEOUT_CONTROLLO).raise_for_status()
    except httpx.HTTPError as e:  # connessione rifiutata, timeout, risposta 4xx/5xx
        pytest.skip(f"reranker non risponde ({url}): {type(e).__name__}")

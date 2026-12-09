"""Test di retrieval/ingest/index.py con un Qdrant in memoria e l'embedding finto (niente servizi)."""

import uuid
from dataclasses import asdict

import httpx
import pytest
from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse
from qdrant_client.models import Distance

from retrieval.ingest import index
from retrieval.ingest.index import id_punto, indicizza, main
from retrieval.tests.finti import FRAMMENTI_FINTI, embedding_finto, frammento


@pytest.fixture
def client():
    """Un Qdrant vero ma in memoria (modalità locale di qdrant-client): sparisce a fine test."""
    return QdrantClient(":memory:")


@pytest.fixture
def contatore():
    """Embedding finto che conta quante volte viene chiamato (= quanti lotti)."""
    stato = {"chiamate": 0}

    def embedding(testi: list[str]) -> list[list[float]]:
        stato["chiamate"] += 1
        return embedding_finto(testi)

    stato["funzione"] = embedding
    return stato


def test_id_punto_stabile_e_uuid():
    # Stesso id → stesso UUID (a ogni ingestion); id diversi → UUID diversi.
    assert id_punto("art73_c4") == id_punto("art73_c4") != id_punto("art73_c5")
    # uuid5 = calcolato da un nome (non casuale come uuid4).
    assert uuid.UUID(id_punto("art73_c4")).version == 5


def test_indicizza_crea_collezione(client):
    assert indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, lotto=2) == 5
    assert client.count("prova", exact=True).count == 5
    parametri = client.get_collection("prova").config.params.vectors
    assert parametri.size == 5  # 4 parole + lo 0.1: ricavata dal primo embedding, non scritta nel codice
    assert parametri.distance == Distance.COSINE


def test_payload_uguale_ad_asdict(client):
    indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto)
    (punto,) = client.retrieve("prova", [id_punto("art73_c4")], with_payload=True)
    assert punto.payload == asdict(FRAMMENTI_FINTI[1])


def test_lotti(client, contatore):
    # 5 frammenti a lotti di 2 → 2 + 2 + 1: tre chiamate all'embedding.
    indicizza(FRAMMENTI_FINTI, client, "prova", contatore["funzione"], lotto=2)
    assert contatore["chiamate"] == 3


def test_salta_se_completa(client, contatore):
    indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto)
    # Seconda volta: collezione già completa → 0 punti scritti, nessun embedding calcolato.
    assert indicizza(FRAMMENTI_FINTI, client, "prova", contatore["funzione"]) == 0
    assert contatore["chiamate"] == 0


def test_ricrea_se_incompleta(client):
    indicizza(FRAMMENTI_FINTI[:3], client, "prova", embedding_finto)  # come un'ingestion interrotta a 3 punti
    assert indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto) == 5
    assert client.count("prova", exact=True).count == 5


def test_ricrea_forzata(client, contatore):
    indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto)
    # Completa, ma con ricrea=True si rifà tutto (es. dopo un cambio di modello).
    assert indicizza(FRAMMENTI_FINTI, client, "prova", contatore["funzione"], ricrea=True) == 5
    assert contatore["chiamate"] == 1
    assert client.count("prova", exact=True).count == 5


def test_conteggio_finale_sbagliato(client):
    # Due frammenti con lo stesso id (crea_frammenti lo impedirebbe): stesso UUID, il secondo
    # sovrascrive il primo → 1 punto invece di 2. index.py deve accorgersene.
    doppi = [frammento("art1_c1", "formazione"), frammento("art1_c1", "rumore")]
    with pytest.raises(RuntimeError, match=r"1.*2"):
        indicizza(doppi, client, "prova", embedding_finto)


def test_main_senza_variabili():
    # conftest.py ha tolto le variabili: main si ferma SUBITO, prima di leggere il decreto.
    with pytest.raises(SystemExit, match="QDRANT_URL"):
        main([])


@pytest.mark.parametrize("guasto", [
    # Qdrant spento (o non ancora pronto): è l'eccezione vista davvero con una porta chiusa.
    ResponseHandlingException(httpx.ConnectError("connessione rifiutata")),
    # Qdrant risponde, ma con un errore.
    UnexpectedResponse(500, "Internal Server Error", b"guasto interno", httpx.Headers()),
], ids=["spento", "errore_500"])
def test_main_qdrant_non_disponibile(guasto, monkeypatch):
    # Come per LM Studio e le variabili mancanti: un messaggio "Errore: ..." e non un traceback.
    for nome, valore in (("QDRANT_URL", "http://qdrant:6333"), ("QDRANT_COLLECTION", "prova"),
                         ("EMBEDDING_BASE_URL", "http://lm:1234/v1"), ("EMBEDDING_MODEL", "finto")):
        monkeypatch.setenv(nome, valore)
    # Niente decreto vero (2.322 frammenti): bastano i 5 finti.
    monkeypatch.setattr(index, "leggi_decreto", lambda percorso: None)
    monkeypatch.setattr(index, "crea_frammenti", lambda decreto: FRAMMENTI_FINTI)

    class QdrantGuasto:
        def __init__(self, **argomenti):
            pass

        def collection_exists(self, nome):  # il primo contatto con Qdrant, dentro indicizza
            raise guasto

    monkeypatch.setattr(index, "QdrantClient", QdrantGuasto)
    with pytest.raises(SystemExit, match=r"^Errore: .*Qdrant.*http://qdrant:6333"):
        main([])

"""Test sul sistema vero: bge-m3 in LM Studio + la collezione vera in Qdrant.

Questi test LEGGONO SOLTANTO (nessuna scrittura nella collezione) e si SALTANO DA SOLI se i
servizi sono spenti, le variabili mancano o l'ingestion non è completa: vedi la fixture
`ambiente_vero` in conftest.py. Senza Docker e LM Studio la suite resta verde ("3 skipped").

Per farli girare davvero (PowerShell, dalla radice della repo, servizi accesi e ingestion fatta):
    $env:EMBEDDING_BASE_URL="http://localhost:1234/v1"; $env:EMBEDDING_MODEL="text-embedding-bge-m3"
    $env:QDRANT_URL="http://localhost:6333"; $env:QDRANT_COLLECTION="dlgs81_2008"
    .venv/Scripts/python -m pytest retrieval/tests/test_sistema_vero.py -v -rs

La soglia è forzata a 0 in ogni test: qui si controlla l'ORDINE dei risultati (la ricerca per
significato), non la soglia, che il compito 8 ricalibrerà senza dover cambiare questi test.
"""

import pytest

from retrieval.search import cerca_normativa


def test_carrello_elevatore_trova_art73(ambiente_vero: None, monkeypatch: pytest.MonkeyPatch) -> None:
    # "carrello" non compare in nessun articolo del decreto: l'art. 73 (attrezzature che richiedono
    # conoscenze particolari) si può trovare solo per significato, cioè grazie all'embedding.
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", "0")
    r = cerca_normativa("formazione carrello elevatore")  # k=5, il valore predefinito
    assert r["errore"] is None
    assert {"art73_c4", "art73_c5"} & {x["id"] for x in r["risultati"]}  # almeno uno tra i primi 5


def test_filtro_allegato_vero(ambiente_vero: None, monkeypatch: pytest.MonkeyPatch) -> None:
    # Il filtro si applica nel Qdrant vero (con l'indice "keyword" su "allegato").
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", "0")
    r = cerca_normativa("requisiti delle attrezzature di lavoro", allegato="VI", k=10)
    assert r["errore"] is None
    assert r["risultati"] and all(x["allegato"] == "VI" for x in r["risultati"])


def test_filtro_titolo_vero(ambiente_vero: None, monkeypatch: pytest.MonkeyPatch) -> None:
    # Titolo VIII = agenti fisici (rumore, vibrazioni...): idem, con l'indice su "titolo".
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", "0")
    r = cerca_normativa("rumore", titolo="VIII", k=10)
    assert r["errore"] is None
    assert r["risultati"] and all(x["titolo"] == "VIII" for x in r["risultati"])

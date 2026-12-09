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


def test_attrezzature_conoscenze_particolari_trova_art73(
    ambiente_vero: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    # L'art. 73 (commi 4 e 5) è la norma sulla formazione per le attrezzature che richiedono
    # "conoscenze o responsabilità particolari" (es. il carrello elevatore, ma il decreto non lo
    # nomina). Domanda con parole vicine a quelle del decreto, ma non le stesse: serve l'embedding.
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", "0")
    r = cerca_normativa("formazione per attrezzature di lavoro che richiedono conoscenze particolari")  # k=5
    assert r["errore"] is None
    assert {"art73_c4", "art73_c5"} & {x["id"] for x in r["risultati"]}  # almeno uno tra i primi 5


def test_carrello_elevatore_trova_i_carrelli(ambiente_vero: None, monkeypatch: pytest.MonkeyPatch) -> None:
    # Con le parole dell'utente la ricerca trova i passaggi che parlano davvero di carrelli (Allegato V),
    # NON l'art. 73, che è 122° (design §7.1): collegare il carrello all'art. 73 e all'Accordo
    # Stato-Regioni tocca all'agente, riformulando la domanda con le parole del decreto.
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", "0")
    r = cerca_normativa("formazione carrello elevatore")
    assert r["errore"] is None
    assert "carrell" in r["risultati"][0]["testo"].lower()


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

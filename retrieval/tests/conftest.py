"""Configurazione comune dei test di retrieval.

pytest carica questo file automaticamente prima dei test della cartella.
"""

import pytest

# Variabili d'ambiente che cambiano il comportamento del retrieval (ricerca, embedding, Qdrant).
# Le quattro di embedding e Qdrant non hanno valori predefiniti nel codice: se un test le vuole,
# le imposta da sé (valori finti), così nessun test parla per sbaglio con i servizi veri.
_VARIABILI_RETRIEVAL = (
    "RETRIEVAL_MOCK_GUASTO",
    "RETRIEVAL_SOGLIA_PUNTEGGIO",
    "EMBEDDING_BASE_URL",
    "EMBEDDING_MODEL",
    "QDRANT_URL",
    "QDRANT_COLLECTION",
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

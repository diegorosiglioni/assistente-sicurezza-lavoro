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


@pytest.fixture(autouse=True)
def ambiente_pulito(monkeypatch: pytest.MonkeyPatch) -> None:
    """Toglie le variabili di retrieval prima di OGNI test (autouse=True).

    Così i risultati non dipendono da cosa è impostato sul PC di chi lancia i test.
    Un test che vuole una variabile la imposta da sé con monkeypatch.setenv(...);
    monkeypatch ripristina tutto automaticamente alla fine del test.
    """
    for nome in _VARIABILI_RETRIEVAL:
        monkeypatch.delenv(nome, raising=False)  # raising=False: nessun errore se non c'è

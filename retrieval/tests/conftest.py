"""Configurazione comune dei test di retrieval.

pytest carica questo file automaticamente prima dei test della cartella.
"""

import pytest

# Variabili d'ambiente che cambiano il comportamento di cerca_normativa.
_VARIABILI_RETRIEVAL = ("RETRIEVAL_MOCK_GUASTO", "RETRIEVAL_SOGLIA_PUNTEGGIO")


@pytest.fixture(autouse=True)
def ambiente_pulito(monkeypatch: pytest.MonkeyPatch) -> None:
    """Toglie le variabili di retrieval prima di OGNI test (autouse=True).

    Così i risultati non dipendono da cosa è impostato sul PC di chi lancia i test.
    Un test che vuole una variabile la imposta da sé con monkeypatch.setenv(...);
    monkeypatch ripristina tutto automaticamente alla fine del test.
    """
    for nome in _VARIABILI_RETRIEVAL:
        monkeypatch.delenv(nome, raising=False)  # raising=False: nessun errore se non c'è

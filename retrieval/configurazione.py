"""Lettura delle variabili d'ambiente obbligatorie del retrieval.

Regola 7 di CLAUDE.md: la configurazione arriva solo dalle variabili d'ambiente (file .env letto da
Docker Compose). Per EMBEDDING_BASE_URL, EMBEDDING_MODEL, QDRANT_URL e QDRANT_COLLECTION non c'è
un valore predefinito nel codice: un "localhost" scritto qui, dentro un container, punterebbe al
container stesso e darebbe errori incomprensibili. Meglio fermarsi subito dicendo cosa manca.
"""

import os


class ErroreConfigurazione(Exception):
    """Una variabile d'ambiente obbligatoria manca o è vuota."""


def variabile_obbligatoria(nome: str) -> str:
    """Restituisce il valore della variabile `nome`, senza spazi agli estremi.

    Una variabile impostata ma vuota (es. `EMBEDDING_MODEL=` nel .env) o di soli spazi
    vale come mancante: in entrambi i casi non c'è un valore utilizzabile.
    """
    valore = os.environ.get(nome, "").strip()
    if not valore:
        raise ErroreConfigurazione(
            f"Variabile d'ambiente {nome} mancante o vuota: impostarla nel file .env (vedi .env.example)."
        )
    return valore

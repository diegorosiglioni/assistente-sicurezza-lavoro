"""Errori gestiti dell'agente: diventano il campo `errore` della risposta di /chat (contratto, sezione 3)."""

from __future__ import annotations


class ErroreAgente(Exception):
    """Errore con un codice del contratto di /chat."""

    def __init__(self, codice: str, messaggio: str) -> None:
        super().__init__(messaggio)
        self.codice = codice
        self.messaggio = messaggio


MODELLO_NON_DISPONIBILE = "MODELLO_NON_DISPONIBILE"
MCP_NON_DISPONIBILE = "MCP_NON_DISPONIBILE"
ITERAZIONI_ESAURITE = "ITERAZIONI_ESAURITE"
TEMPO_ESAURITO = "TEMPO_ESAURITO"
ERRORE_INTERNO = "ERRORE_INTERNO"

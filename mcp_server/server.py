"""Server MCP dell'assistente sicurezza: espone i 3 strumenti minimi con trasporto streamable HTTP.

Avvio (dalla radice della repo, così `retrieval/` è importabile):

    python -m mcp_server.server

Variabili d'ambiente: MCP_PORT (obbligatoria), MCP_HOST (predefinito 0.0.0.0, cioè tutte le
interfacce del container), REGISTRO_DB_PATH (letta da registro_formazione) e quelle di retrieval.
Endpoint MCP: http://<host>:<MCP_PORT>/mcp. Controllo di salute: GET /health → {"stato": "ok"}.

Nota: nell'SDK MCP 2.x la classe che nella versione 1 si chiamava FastMCP si chiama MCPServer.
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from pydantic import Field
from starlette.requests import Request
from starlette.responses import JSONResponse

from mcp_server import registro, scadenze

log = logging.getLogger("mcp_server")

server = MCPServer(
    name="assistente-sicurezza",
    instructions="Strumenti per il D.Lgs. 81/2008 e per il registro della formazione di un'azienda metalmeccanica.",
)

# --- Descrizioni per il modello (dal contratto, docs/contratti.md) -------------------------------

DESCRIZIONE_CERCA = (
    "Cerca passaggi del D.Lgs. 81/2008 (Testo Unico sulla salute e sicurezza nei luoghi di lavoro). "
    "Restituisce i passaggi più pertinenti con articolo, comma, titolo e punteggio. Usare i filtri "
    "titolo o allegato (numeri romani, es. \"III\", \"X-bis\") per restringere la ricerca. Citare solo "
    "articoli presenti nei risultati."
)
DESCRIZIONE_REGISTRO = (
    "Restituisce dal registro aziendale mansione, attrezzature e corsi di formazione (tipo, data di "
    "svolgimento, validità in anni; null = corso senza scadenza) di un dipendente, e le attrezzature usate "
    "senza il corso richiesto (attrezzature_senza_corso). Errori: DIPENDENTE_INESISTENTE, NOME_AMBIGUO "
    "(con l'elenco dei candidati: chiedere all'utente quale intende)."
)
DESCRIZIONE_SCADENZA = (
    "Calcola in modo deterministico la data di scadenza di un corso, lo stato (valido / in_scadenza entro "
    "60 giorni / scaduto) e i giorni residui. Usarlo sempre invece di calcolare le date a mente; non usarlo "
    "per i corsi con validita_anni null. Errore: DATA_NON_VALIDA."
)


@server.tool(description=DESCRIZIONE_REGISTRO)
def registro_formazione(
    dipendente: Annotated[str, Field(description="Nome, cognome, 'nome cognome' o identificativo (es. 'Bianchi', 'D007').")],
) -> dict[str, Any]:
    try:
        return registro.registro_formazione(dipendente)
    except Exception as e:  # rete di sicurezza: lo strumento non deve mai sollevare eccezioni
        log.exception("registro_formazione")
        return {"dipendente": None, "errore": {"codice": "REGISTRO_NON_DISPONIBILE", "messaggio": str(e)}}


@server.tool(description=DESCRIZIONE_SCADENZA)
def calcola_scadenza(
    data_corso: Annotated[str, Field(description="Data di svolgimento del corso, formato YYYY-MM-DD.")],
    validita_anni: Annotated[int, Field(description="Anni di validità del corso (intero positivo).")],
    data_riferimento: Annotated[str | None, Field(description="Facoltativa, formato YYYY-MM-DD; predefinita: oggi.")] = None,
) -> dict[str, Any]:
    try:
        return scadenze.calcola_scadenza(data_corso, validita_anni, data_riferimento)
    except Exception as e:  # rete di sicurezza
        log.exception("calcola_scadenza")
        return {"data_scadenza": None, "stato": None, "giorni_residui": None,
                "errore": {"codice": "DATA_NON_VALIDA", "messaggio": str(e)}}


@server.tool(description=DESCRIZIONE_CERCA)
def cerca_normativa(
    query: Annotated[str, Field(description="Testo della ricerca.")],
    titolo: Annotated[str | None, Field(description="Facoltativo: titolo del decreto in numeri romani (es. \"III\").")] = None,
    allegato: Annotated[str | None, Field(description="Facoltativo: allegato del decreto (es. \"VI\"). Non insieme a titolo.")] = None,
    k: Annotated[int, Field(description="Numero di risultati, 1..20 (predefinito 5).")] = 5,
) -> dict[str, Any]:
    try:
        # Import qui dentro: se il retrieval non si carica (dipendenza mancante, Qdrant giù all'avvio)
        # il server parte lo stesso e questo strumento risponde SERVIZIO_NON_DISPONIBILE.
        from retrieval.search import cerca_normativa as cerca

        return cerca(query, titolo=titolo, allegato=allegato, k=k)
    except Exception as e:
        log.exception("cerca_normativa")
        return {"query": query, "filtri": {"titolo": titolo, "allegato": allegato}, "risultati": [],
                "errore": {"codice": "SERVIZIO_NON_DISPONIBILE",
                           "messaggio": f"Ricerca nella normativa non disponibile: {type(e).__name__}: {e}"}}


@server.custom_route("/health", methods=["GET"])
async def salute(_: Request) -> JSONResponse:
    return JSONResponse({"stato": "ok"})


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    porta = os.getenv("MCP_PORT")
    if not porta or not porta.isdigit():
        print("Errore: variabile d'ambiente MCP_PORT mancante o non numerica.", file=sys.stderr)
        return 2
    if not os.getenv("REGISTRO_DB_PATH"):
        log.warning("REGISTRO_DB_PATH non impostata: registro_formazione risponderà REGISTRO_NON_DISPONIBILE.")
    server.run("streamable-http", host=os.getenv("MCP_HOST", "0.0.0.0"), port=int(porta))
    return 0


if __name__ == "__main__":
    sys.exit(main())

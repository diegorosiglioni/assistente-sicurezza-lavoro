"""Client HTTP verso il servizio agente (docs/contratti.md, sezione 3: POST /chat, GET /health)."""
import httpx

from app.config import AGENTE_TIMEOUT, AGENTE_URL


class AgenteNonDisponibile(Exception):
    """L'agente non ha dato una risposta utilizzabile; il testo è pensato per l'utente."""


def _client(transport=None) -> httpx.Client:
    # Il parametro transport serve solo ai test, per simulare le risposte.
    return httpx.Client(base_url=AGENTE_URL, timeout=AGENTE_TIMEOUT, transport=transport)


def chiama_agente(conversazione_id: str, messaggi: list[dict]) -> dict:
    """Invia la cronologia della conversazione all'agente e restituisce {risposta, fonti, strumenti}.

    messaggi: lista di {"ruolo": "utente" | "assistente", "contenuto": ...}; l'ultimo è la domanda.
    """
    try:
        with _client() as client:
            r = client.post(
                "/chat", json={"conversazione_id": conversazione_id, "messaggi": messaggi}
            )
    except httpx.TimeoutException:
        raise AgenteNonDisponibile("L'agente ha impiegato troppo tempo a rispondere.")
    except httpx.HTTPError:
        raise AgenteNonDisponibile("Impossibile contattare l'agente: il servizio è spento?")

    try:
        dati = r.json()
    except ValueError:
        dati = None

    if r.status_code != 200:
        raise AgenteNonDisponibile(f"L'agente ha risposto con errore {r.status_code}.")
    if not isinstance(dati, dict):
        raise AgenteNonDisponibile("L'agente ha inviato una risposta non valida.")
    # Errore gestito dall'agente (HTTP 200): {"codice": ..., "messaggio": ...}.
    errore = dati.get("errore")
    if errore:
        messaggio = errore.get("messaggio") if isinstance(errore, dict) else None
        raise AgenteNonDisponibile(messaggio or "L'agente ha segnalato un errore.")
    if not isinstance(dati.get("risposta"), str):
        raise AgenteNonDisponibile("L'agente ha inviato una risposta non valida.")

    return {
        "risposta": dati["risposta"],
        "fonti": dati.get("fonti") or [],
        "strumenti": dati.get("strumenti") or [],
    }


def stato_agente() -> dict | None:
    """Restituisce il JSON di GET /health dell'agente, oppure None se non risponde."""
    try:
        with _client() as client:
            r = client.get("/health", timeout=5)
        r.raise_for_status()
        return r.json()
    except (httpx.HTTPError, ValueError):
        return None

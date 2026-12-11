"""Riordino dei candidati con un reranker (bge-reranker-v2-m3 su llama-server), usato da search.py.

Esperimento misurato (compito 8, design retrieval/docs/2026-12-11-reranker-design.md): si accende solo se
RERANK_BASE_URL è impostata; spento, la ricerca resta quella di sempre.

Perché un reranker: l'embedding (embedding.py) calcola un vettore per la domanda e uno per il frammento,
SEPARATAMENTE, e la ricerca confronta i due vettori. Un reranker (cross-encoder) legge domanda e frammento
INSIEME e dà un voto di pertinenza: può portare in alto un frammento che il coseno aveva lasciato più giù.

Perché llama-server e non LM Studio: LM Studio sa calcolare embedding (un testo → un vettore) ma non sa fare
reranking (una coppia domanda-testo → un voto); llama-server (llama.cpp) sì, con l'opzione --reranking.

API di llama-server: POST {RERANK_BASE_URL}/rerank con {"query": ..., "documents": [testi], "top_n": n} e
risponde {"results": [{"index": i, "relevance_score": x}, ...]}. Il voto x è GREZZO (può essere negativo,
es. 6,05 / -0,17 / -11,04): la sigmoide lo porta nello 0..1 del contratto.
"""

import math

import httpx

from retrieval.configurazione import ErroreConfigurazione, variabile_obbligatoria

# Secondi. 50 candidati costano ~7 s con Vulkan e ~20 s sul solo processore (fase 2 del compito 8): Diego
# accetta l'attesa, ma oltre il minuto qualcosa non va ed è meglio un SERVIZIO_NON_DISPONIBILE.
TIMEOUT_RERANK: float = 60.0


class ErroreRerank(Exception):
    """Il reranker non risponde o risponde in modo non utilizzabile."""


def reranker_attivo() -> bool:
    """True se RERANK_BASE_URL è impostata e non vuota. Letta a OGNI chiamata, così i test la cambiano.

    Spento è il valore predefinito: nei container la variabile non c'è (non è in .env.example né nel Compose).
    """
    try:
        variabile_obbligatoria("RERANK_BASE_URL")
    except ErroreConfigurazione:  # manca, è vuota o di soli spazi
        return False
    return True


def _sigmoide(x: float) -> float:
    """1/(1+e^-x), scritta in due forme per non andare in overflow.

    Con x molto negativo (es. -1000) e^-x = e^1000 è troppo grande per un float: OverflowError. Per x < 0 si
    usa la forma equivalente e^x/(1+e^x) (si moltiplicano sopra e sotto per e^x), dove e^x è piccolissimo.
    """
    if x >= 0:
        return 1 / (1 + math.exp(-x))
    e = math.exp(x)
    return e / (1 + e)


def _e_numero(valore: object) -> bool:
    """True per int e float, ma non per bool (in Python True è un int: True == 1)."""
    return type(valore) in (int, float)


def riordina(domanda: str, testi: list[str], timeout: float = TIMEOUT_RERANK) -> list[float]:
    """Un voto 0..1 per ogni testo, NELLO STESSO ORDINE di `testi` (non riordina: ordina chi chiama).

    Solleva ErroreConfigurazione se manca RERANK_BASE_URL, ErroreRerank se il reranker non è raggiungibile o
    la risposta non è valida. search.py trasforma entrambi in SERVIZIO_NON_DISPONIBILE.
    """
    if not testi:
        return []  # niente da votare: inutile disturbare il reranker

    # rstrip("/"): con ".../v1/" non vogliamo ".../v1//rerank".
    url = variabile_obbligatoria("RERANK_BASE_URL").rstrip("/") + "/rerank"
    # Niente campo "model": llama-server serve un solo modello, quello con cui è stato avviato.
    corpo = {"query": domanda, "documents": testi, "top_n": len(testi)}

    try:
        risposta = httpx.post(url, json=corpo, timeout=timeout)
        risposta.raise_for_status()
    except httpx.HTTPStatusError as e:
        # Va PRIMA di HTTPError (ne è una sottoclasse): il reranker è acceso ma rifiuta la richiesta, e il
        # motivo (al massimo 200 caratteri) è nel corpo della risposta.
        raise ErroreRerank(
            f"Il reranker ha risposto con un errore (HTTP {e.response.status_code}, {url}): {e.response.text[:200]}"
        ) from e
    except (httpx.HTTPError, httpx.InvalidURL) as e:
        # HTTPError: rete giù, timeout. InvalidURL (es. porta "abc") non è un HTTPError: nominata a parte.
        raise ErroreRerank(f"Reranker non raggiungibile ({url}): {e}") from e

    try:
        risultati = risposta.json()["results"]
        voti = {elemento["index"]: elemento["relevance_score"] for elemento in risultati}
    except (ValueError, KeyError, TypeError) as e:
        # ValueError: il corpo non è JSON; KeyError/TypeError: JSON con una forma diversa.
        raise ErroreRerank(f"Risposta non valida dal reranker ({url}).") from e

    # Ogni indice da 0 a n-1 ESATTAMENTE una volta: len(risultati) == n esclude i ripetuti (nel dict uno
    # sovrascriverebbe l'altro), l'uguaglianza tra insiemi esclude mancanti e fuori intervallo.
    if (
        len(risultati) != len(testi)
        or not all(type(i) is int for i in voti)  # True passerebbe come 1
        or set(voti) != set(range(len(testi)))
    ):
        raise ErroreRerank(
            f"Risposta non valida dal reranker ({url}): indici {sorted(voti, key=str)} per {len(testi)} testi."
        )
    if not all(_e_numero(v) and math.isfinite(v) for v in voti.values()):
        raise ErroreRerank(f"Risposta non valida dal reranker ({url}): voti non numerici o infiniti.")

    return [_sigmoide(voti[i]) for i in range(len(testi))]

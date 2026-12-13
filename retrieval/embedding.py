"""Calcolo degli embedding con LM Studio (modello bge-m3), usato da index.py e da search.py.

Un'unica funzione per i due lati: i frammenti (all'ingestion) e le domande (alla ricerca) vengono
trasformati in vettori SEMPRE dallo stesso modello nello stesso modo. Se i due lati usassero
modelli o impostazioni diversi, i punteggi di somiglianza non avrebbero senso.

LM Studio espone un'API compatibile con OpenAI: POST {EMBEDDING_BASE_URL}/embeddings con
{"model": ..., "input": [testi]} e risponde {"data": [{"index": i, "embedding": [...]}, ...]}.
Basta una chiamata HTTP con httpx: niente SDK `openai`.

Con bge-m3 i testi si mandano così come sono: i prefissi "query:"/"passage:" servono solo ai
modelli della famiglia e5.
"""

import httpx

from retrieval.configurazione import variabile_obbligatoria

# Due timeout (secondi) diversi, perché le due situazioni sono diverse:
# - ingestion: un lotto di 32 frammenti ha impiegato ~6 s nella prova (design §7); 120 s lasciano
#   margine se il PC è occupato, e nessuno sta aspettando davanti allo schermo;
# - ricerca: una sola domanda breve. Dietro c'è un utente che aspetta la risposta dell'agente:
#   meglio un SERVIZIO_NON_DISPONIBILE dopo 15 s che una domanda appesa per due minuti.
TIMEOUT_INGESTIONE: float = 120.0
TIMEOUT_RICERCA: float = 15.0

# Chiave dei metadati della collezione Qdrant con il nome del modello che ha calcolato i vettori
# (il valore di EMBEDDING_MODEL all'ingestion). Sta qui e non in index.py perché la usano entrambi
# i lati: index.py la scrive, search.py la confronta con EMBEDDING_MODEL (e search.py non deve
# importare la catena dell'ingestion: parser e chunking).
METADATO_MODELLO: str = "modello_embedding"


class ErroreEmbedding(Exception):
    """LM Studio non risponde o risponde in modo non utilizzabile."""


def calcola_embedding(testi: list[str], timeout: float = TIMEOUT_INGESTIONE) -> list[list[float]]:
    """Restituisce un vettore per ogni testo, nello stesso ordine di `testi`.

    Solleva ErroreConfigurazione se mancano le variabili, ErroreEmbedding se LM Studio non è
    raggiungibile o la risposta non è valida. Chi chiama decide cosa farne: index.py si ferma,
    search.py lo trasforma in SERVIZIO_NON_DISPONIBILE.
    """
    if not testi:
        return []  # niente da calcolare: inutile disturbare LM Studio

    # Lette a ogni chiamata (non una volta all'import), così i test possono cambiarle.
    # rstrip("/"): con ".../v1/" nel .env non vogliamo ".../v1//embeddings".
    url = variabile_obbligatoria("EMBEDDING_BASE_URL").rstrip("/") + "/embeddings"
    modello = variabile_obbligatoria("EMBEDDING_MODEL")

    try:
        risposta = httpx.post(url, json={"model": modello, "input": testi}, timeout=timeout)
        risposta.raise_for_status()  # 4xx/5xx → httpx.HTTPStatusError (sottoclasse di HTTPError)
    except httpx.HTTPStatusError as e:
        # Va PRIMA di HTTPError (ne è una sottoclasse). Qui LM Studio è raggiungibile ma rifiuta la
        # richiesta (es. modello non caricato, id sbagliato): il motivo è nel corpo della risposta,
        # che teniamo (al massimo 200 caratteri) perché è l'unica spiegazione utile.
        raise ErroreEmbedding(
            f"Il servizio di embedding ha risposto con un errore (HTTP {e.response.status_code}, {url}): "
            f"{e.response.text[:200]}"
        ) from e
    except (httpx.HTTPError, httpx.InvalidURL) as e:
        # HTTPError: rete giù, timeout, indirizzo senza http://. InvalidURL (es. porta "abc") non è
        # una sottoclasse di HTTPError, per questo è nominata a parte.
        raise ErroreEmbedding(f"Servizio di embedding non raggiungibile ({url}): {e}") from e

    try:
        dati = risposta.json()["data"]
        # Fa fede il campo "index", non la posizione nella lista: l'API non promette l'ordine.
        vettori = [elemento["embedding"] for elemento in sorted(dati, key=lambda d: d["index"])]
    except (ValueError, KeyError, TypeError) as e:
        # ValueError: il corpo non è JSON; KeyError/TypeError: JSON con una forma diversa.
        raise ErroreEmbedding(f"Risposta non valida dal servizio di embedding ({url}).") from e

    # Un vettore per testo: se ne mancano, non possiamo sapere quale frammento è rimasto senza.
    if len(vettori) != len(testi):
        raise ErroreEmbedding(
            f"Risposta non valida dal servizio di embedding ({url}): "
            f"{len(vettori)} vettori per {len(testi)} testi."
        )
    return vettori

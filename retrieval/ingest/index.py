"""Indicizzazione: i frammenti del D.Lgs. 81/2008 diventano vettori bge-m3 dentro Qdrant.

Flusso: leggi_decreto (parse.py) → crea_frammenti (chunk.py) → embedding a lotti (LM Studio)
→ punti in una collezione Qdrant. Ogni punto ha:
- id: un UUID calcolato dall'id del frammento (vedi id_punto);
- vettore: l'embedding del testo del frammento;
- payload: tutti i campi del frammento (= campi del contratto tranne `punteggio`), che
  cerca_normativa restituisce così come sono.

La collezione ha anche dei metadati (vedi metadati_collezione): il modello di embedding con cui
sono stati calcolati i vettori e la versione del testo da cui vengono i frammenti.

Idempotenza ("salta solo se completa"): se la collezione esiste, ha tanti punti quanti frammenti
E gli stessi metadati (stesso modello, stessa versione), non si fa niente (un `docker compose up`
ripetuto non ricalcola 2.322 embedding). Altrimenti, per esempio dopo un'ingestion interrotta a
metà, un cambio di EMBEDDING_MODEL o un nuovo download del decreto, la collezione si cancella e si
rifà da zero. `--ricrea` serve solo per ciò che i controlli non vedono: un cambio di chunking che
non cambia il numero dei frammenti.

Prima di cominciare, main aspetta che Qdrant sia pronto (circa 30 s al massimo, vedi
attendi_qdrant): con `docker compose up` i due container partono quasi insieme.

Uso: python -m retrieval.ingest.index [percorso] [--ricrea]
Variabili d'ambiente: QDRANT_URL, QDRANT_COLLECTION, EMBEDDING_BASE_URL, EMBEDDING_MODEL.
"""

import argparse
import time
import uuid
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

import httpx
from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse
from qdrant_client.models import Distance, PayloadSchemaType, PointStruct, VectorParams

from retrieval.configurazione import ErroreConfigurazione, variabile_obbligatoria
from retrieval.embedding import METADATO_MODELLO, ErroreEmbedding, calcola_embedding
from retrieval.ingest.chunk import Frammento, crea_frammenti
from retrieval.ingest.parse import PERCORSO_PREDEFINITO, leggi_decreto

# Qdrant accetta come id dei punti solo interi senza segno o UUID: "art73_c4" non va bene.
# uuid5 calcola un UUID da un "namespace" + un nome, sempre lo stesso per lo stesso nome:
# così art73_c4 ha lo stesso UUID a ogni ingestion. Il namespace è fisso (derivato a sua volta
# da un nome): se cambiasse, cambierebbero tutti gli UUID.
# Scartati gli interi progressivi: cambierebbero se il chunking cambiasse ordine o numero.
NAMESPACE_FRAMMENTI: uuid.UUID = uuid.uuid5(uuid.NAMESPACE_URL, "dlgs81_2008")

# Frammenti per chiamata a LM Studio: nella prova un lotto da 32 ha impiegato ~6 s (design §7).
# Lotti più grandi farebbero meno chiamate ma ognuna più lunga (rischio di timeout).
DIMENSIONE_LOTTO: int = 32

# Campi su cui cerca_normativa filtra (traccia: "interrogabili con filtri sui metadati").
# Un indice "keyword" su ciascuno rende il filtro per valore esatto veloce in Qdrant.
_CAMPI_FILTRO = ("titolo", "allegato")

# Attesa di Qdrant: un tentativo ogni INTERVALLO_QDRANT secondi per al massimo
# ATTESA_MASSIMA_QDRANT secondi (più che abbastanza per un Qdrant che parte in pochi secondi).
# Il limite è sul TEMPO e non sul numero di tentativi, perché un tentativo può durare molto più
# di TIMEOUT_CONTROLLO_QDRANT: quel timeout non copre la risoluzione del nome, e con Qdrant
# spento il DNS di Docker impiega ~8 s a dire che "qdrant" non esiste (misurato nel container).
# Costanti e non variabili d'ambiente: non c'è motivo di cambiarle da un ambiente all'altro.
ATTESA_MASSIMA_QDRANT: float = 30
INTERVALLO_QDRANT: float = 2
TIMEOUT_CONTROLLO_QDRANT: float = 2

# Chiave dei metadati della collezione con la versione del testo (data del consolidato, parse.py).
# La chiave del modello, METADATO_MODELLO, sta in embedding.py perché la usa anche search.py.
METADATO_VERSIONE: str = "versione"


def id_punto(id_frammento: str) -> str:
    """UUID del punto Qdrant per il frammento `id_frammento` (stabile tra un'ingestion e l'altra)."""
    return str(uuid.uuid5(NAMESPACE_FRAMMENTI, id_frammento))


def qdrant_pronto(url: str) -> bool:
    """True se Qdrant risponde 200 su /readyz. Non solleva mai: un errore vuol dire "non ancora".

    /readyz risponde 200 solo quando Qdrant ha caricato le collezioni ("all shards are ready");
    una chiamata qualsiasi (es. l'elenco delle collezioni) potrebbe rispondere prima.
    """
    try:
        risposta = httpx.get(f"{url.rstrip('/')}/readyz", timeout=TIMEOUT_CONTROLLO_QDRANT)
    except (httpx.HTTPError, httpx.InvalidURL):  # InvalidURL non è un HTTPError (vedi embedding.py)
        return False
    return risposta.status_code == 200


def attendi_qdrant(
    url: str,
    pronto: Callable[[str], bool] = qdrant_pronto,
    dormi: Callable[[float], None] = time.sleep,
    orologio: Callable[[], float] = time.monotonic,
) -> bool:
    """Riprova `pronto(url)` finché Qdrant è pronto (True) o passano ATTESA_MASSIMA_QDRANT s (False).

    Serve perché `depends_on` nel Compose aspetta che il container di Qdrant PARTA, non che
    RISPONDA: senza attesa, l'ingestion lanciata insieme a Qdrant fallirebbe al primo contatto.
    `pronto`, `dormi` e `orologio` sono parametri perché i test non usino la rete né aspettino
    davvero. time.monotonic e non time.time: non salta se nel frattempo cambia l'ora del sistema.
    Caso peggiore: circa ATTESA_MASSIMA_QDRANT più la durata di un tentativo.
    """
    scadenza = orologio() + ATTESA_MASSIMA_QDRANT
    avvisato = False
    while True:
        if pronto(url):
            return True
        if not avvisato:
            print(f"In attesa di Qdrant ({url})...", flush=True)  # una volta sola
            avvisato = True
        if orologio() + INTERVALLO_QDRANT >= scadenza:
            return False  # dopo la pausa saremmo già oltre il limite: inutile aspettare ancora
        dormi(INTERVALLO_QDRANT)


def metadati_collezione(modello: str, versione: str) -> dict[str, str]:
    """I metadati che la collezione registra: con che modello e da quale versione del testo è fatta.

    Stanno nella collezione Qdrant (e non in un file a parte) perché nascono e spariscono con i vettori:
    ricreando il volume di Qdrant non resta un file che dice il falso.
    """
    return {METADATO_MODELLO: modello, METADATO_VERSIONE: versione}


def collezione_completa(client: QdrantClient, nome: str, attesi: int, metadati: dict[str, str]) -> bool:
    """True se la collezione `nome` esiste, ha esattamente `attesi` punti e proprio questi `metadati`.

    Una collezione creata prima che esistessero i metadati non ne ha (`metadata` è None): risulta
    incompleta e si rifà, così non resta in giro una collezione di cui non si sa il modello.
    """
    if not client.collection_exists(nome) or client.count(nome, exact=True).count != attesi:
        return False
    return (client.get_collection(nome).config.metadata or {}) == metadati


class ErroreMetadati(RuntimeError):
    """Qdrant ha creato la collezione ma non ne ha conservato i metadati (versione troppo vecchia)."""


def _crea_collezione(client: QdrantClient, nome: str, dimensione: int, metadati: dict[str, str]) -> None:
    """Crea la collezione (distanza coseno, con i metadati) e gli indici sui campi dei filtri.

    Subito dopo rilegge i metadati: un Qdrant più vecchio dei metadati delle collezioni li ignora
    senza errori. Senza questo controllo l'ingestion finirebbe "bene", ogni avvio la rifarebbe da
    capo (collezione mai completa) e ogni ricerca risponderebbe "eseguire di nuovo l'ingestion".
    Il controllo sta qui, al primo lotto, per fermarsi subito e non dopo minuti di embedding.
    """
    client.create_collection(
        nome, vectors_config=VectorParams(size=dimensione, distance=Distance.COSINE), metadata=metadati
    )
    if (client.get_collection(nome).config.metadata or {}) != metadati:
        raise ErroreMetadati(
            f"Qdrant non ha conservato i metadati della collezione {nome}: serve Qdrant >= 1.16 "
            "(aggiornare l'immagine di Qdrant)."
        )
    for campo in _CAMPI_FILTRO:
        client.create_payload_index(nome, field_name=campo, field_schema=PayloadSchemaType.KEYWORD)


def indicizza(
    frammenti: list[Frammento],
    client: QdrantClient,
    nome: str,
    embedding: Callable[[list[str]], list[list[float]]] = calcola_embedding,
    ricrea: bool = False,
    lotto: int = DIMENSIONE_LOTTO,
    *,
    metadati: dict[str, str],
) -> int:
    """Scrive i frammenti nella collezione `nome`; restituisce i punti scritti (0 se era già completa).

    `client` ed `embedding` sono parametri perché i test passano un Qdrant in memoria e un
    embedding finto; nell'uso vero sono il Qdrant del container e LM Studio.
    `metadati` (vedi metadati_collezione) è obbligatorio e si passa solo per nome (il `*` prima):
    non si può dimenticare, né scambiare con un altro parametro.
    """
    if not ricrea and collezione_completa(client, nome, len(frammenti), metadati):
        return 0
    if client.collection_exists(nome):
        client.delete_collection(nome)  # incompleta o --ricrea: si riparte da zero

    lotti = [frammenti[i:i + lotto] for i in range(0, len(frammenti), lotto)]
    for numero, gruppo in enumerate(lotti, start=1):
        vettori = embedding([f.testo for f in gruppo])
        if numero == 1:
            # La dimensione dei vettori (1.024 per bge-m3) si legge dal primo embedding:
            # cambiando modello non c'è un numero da aggiornare nel codice.
            _crea_collezione(client, nome, len(vettori[0]), metadati)
        punti = [
            PointStruct(id=id_punto(f.id), vector=vettore, payload=asdict(f))
            for f, vettore in zip(gruppo, vettori, strict=True)
        ]
        client.upsert(nome, points=punti)
        if numero % 10 == 0 or numero == len(lotti):
            print(f"  lotto {numero}/{len(lotti)}", flush=True)  # l'ingestion vera dura minuti

    # Controllo finale: se due frammenti avessero lo stesso id (stesso UUID), il secondo avrebbe
    # sovrascritto il primo in silenzio. crea_frammenti lo impedisce già, ma qui costa poco.
    scritti = client.count(nome, exact=True).count
    if scritti != len(frammenti):
        raise RuntimeError(f"Nella collezione {nome} ci sono {scritti} punti invece di {len(frammenti)}.")
    return scritti


def main(argv: list[str] | None = None) -> None:
    """Esegue l'ingestion e stampa un riepilogo. `argv` serve ai test (None = riga di comando)."""
    parser = argparse.ArgumentParser(description="Indicizzazione del D.Lgs. 81/2008 in Qdrant.")
    parser.add_argument("percorso", nargs="?", type=Path, default=PERCORSO_PREDEFINITO, help="file XML")
    parser.add_argument("--ricrea", action="store_true", help="ricrea la collezione anche se è completa")
    argomenti = parser.parse_args(argv)

    try:
        # Tutte le variabili PRIMA di leggere il decreto e di toccare Qdrant: se ne manca una
        # ci si ferma subito, senza aver cancellato niente.
        url_qdrant = variabile_obbligatoria("QDRANT_URL")
        nome = variabile_obbligatoria("QDRANT_COLLECTION")
        variabile_obbligatoria("EMBEDDING_BASE_URL")
        modello = variabile_obbligatoria("EMBEDDING_MODEL")
        if not attendi_qdrant(url_qdrant):
            raise SystemExit(
                f"Errore: Qdrant non pronto dopo circa {ATTESA_MASSIMA_QDRANT:.0f} s ({url_qdrant})."
            )

        inizio = time.perf_counter()
        decreto = leggi_decreto(argomenti.percorso)  # ValueError se manca la versione del testo
        frammenti = crea_frammenti(decreto)  # ValueError se id ripetuti
        print(f"Frammenti: {len(frammenti)}", flush=True)
        metadati = metadati_collezione(modello, decreto.versione)
        client = QdrantClient(url=url_qdrant)
        scritti = indicizza(frammenti, client, nome, ricrea=argomenti.ricrea, metadati=metadati)
    except (ErroreConfigurazione, ErroreEmbedding, ErroreMetadati) as e:
        raise SystemExit(f"Errore: {e}") from e
    except (ResponseHandlingException, UnexpectedResponse) as e:
        # ResponseHandlingException: Qdrant non risponde più (era pronto all'attesa, poi è caduto
        # o è stato riavviato). UnexpectedResponse: risponde, ma con un errore.
        raise SystemExit(f"Errore: Qdrant non raggiungibile o in errore ({url_qdrant}): {e}") from e

    dimensione = client.get_collection(nome).config.params.vectors.size
    if scritti == 0:
        print(f"Collezione {nome} già completa ({len(frammenti)} punti): niente da fare.")
    else:
        print(f"Collezione {nome}: {scritti} punti scritti.")
    print(f"Modello: {modello}. Versione del testo: {decreto.versione}.")
    print(f"Dimensione dei vettori: {dimensione}. Tempo: {time.perf_counter() - inizio:.1f} s.")


if __name__ == "__main__":
    main()

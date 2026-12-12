"""Misura delle query REALI dell'agente: quale query passa a cerca_normativa e dove finisce l'atteso.

Design: retrieval/docs/2026-12-12-query-reali-design.md; piano: retrieval/docs/2026-12-12-query-reali-piano.md.

Perché: la "forma agente" dei casi (casi.py) è un'ipotesi su come l'agente riformula la domanda. Qui si fanno
all'agente vero le domande dei casi coperti in forma utente e si leggono, dalla risposta di /chat (contratto §3),
gli `argomenti` delle chiamate a cerca_normativa: sono la query vera.

Due fasi separate, perché costano in modo molto diverso:
1. RACCOLTA (minuti: ogni domanda passa dal modello) → salvata in JSON, mai persa;
2. MISURA (secondi: solo ricerche) → rifattibile dal JSON con --da-file, anche con il reranker.

L'agente è un PARAMETRO (tipo `Agente`): i test passano una funzione finta, il comando usa `agente_http`.
"""

import json
import time
import uuid
from collections.abc import Callable
from dataclasses import asdict, dataclass

import httpx

from retrieval.valutazione.casi import CASI, Caso

# domanda dell'utente -> corpo JSON della risposta di POST /chat (contratto §3).
Agente = Callable[[str], dict]

# Attesa massima per una domanda: l'agente si ferma da solo a 150 s (TEMPO_ESAURITO), l'app aspetta 180 s.
ATTESA_AGENTE: float = 180.0


@dataclass(frozen=True)
class Chiamata:
    """Una chiamata dell'agente a cerca_normativa, con gli argomenti come li ha scritti il modello.

    I valori sono quelli GREZZI (filtri non normalizzati): la normalizzazione la fa la misura, come
    cerca_normativa. `esito` è quello di `strumenti[].esito` ("ok", "vuoto", "errore"): dice se all'agente
    sono arrivati dei passaggi. None se la risposta non lo riporta.
    """

    query: str
    titolo: str | None
    allegato: str | None
    k: int | None
    esito: str | None = None


@dataclass(frozen=True)
class Raccolta:
    """Quello che l'agente ha fatto per un caso: le sue ricerche, l'eventuale errore e quanto ci ha messo."""

    codice: str  # codice del caso, es. "D04-u"
    domanda: str
    chiamate: tuple[Chiamata, ...]
    errore: str | None  # None se l'agente ha risposto senza errore
    secondi: float


def casi_utente() -> list[Caso]:
    """I casi coperti in forma utente, nell'ordine di CASI: sono le domande come le scrive una persona."""
    return [c for c in CASI if c.tipo == "coperta" and c.forma == "utente"]


def _testo_o_none(valore: object) -> str | None:
    """Un filtro come testo (titolo=3 → "3"), None se assente: i dati grezzi si conservano, senza crash."""
    return None if valore is None else str(valore)


def estrai_chiamate(risposta: dict) -> tuple[Chiamata, ...]:
    """Le chiamate a cerca_normativa nella risposta di /chat, in ordine; () se non ce ne sono.

    Tollerante: gli argomenti li scrive il modello e possono essere strani. `query` assente (per esempio JSON
    non valido, che l'agente registra come {"_testo": ...}) diventa ""; `k` non intero diventa None.
    """
    chiamate = []
    for strumento in risposta.get("strumenti") or []:
        if not isinstance(strumento, dict) or strumento.get("nome") != "cerca_normativa":
            continue
        argomenti = strumento.get("argomenti")
        if not isinstance(argomenti, dict):
            argomenti = {}
        query = argomenti.get("query")
        k = argomenti.get("k")
        chiamate.append(Chiamata(
            query="" if query is None else str(query),
            titolo=_testo_o_none(argomenti.get("titolo")),
            allegato=_testo_o_none(argomenti.get("allegato")),
            # type(k) is int: True è un int per Python, ma non è un k valido (come in search.py).
            k=k if type(k) is int else None,
            esito=_testo_o_none(strumento.get("esito")),
        ))
    return tuple(chiamate)


def _errore_della_risposta(risposta: dict) -> str | None:
    """Il campo `errore` della risposta come "CODICE: messaggio", None se nullo."""
    errore = risposta.get("errore")
    if not errore:
        return None
    if isinstance(errore, dict):
        return f"{errore.get('codice')}: {errore.get('messaggio')}"
    return str(errore)


def raccogli(casi: list[Caso], agente: Agente,
             orologio: Callable[[], float] = time.perf_counter) -> list[Raccolta]:
    """Fa all'agente la domanda di ogni caso (conversazione nuova) e registra le sue ricerche.

    Un errore dell'agente NON ferma la raccolta (design, "Scelte di Claude"): ogni domanda costa fino a
    150 s, e perdere la raccolta per un caso non conviene. L'errore si registra nella Raccolta: un errore
    gestito (HTTP 200, campo `errore`) come "CODICE: messaggio", un'eccezione (rete, timeout, HTTP 500,
    JSON non valido) come "TipoEccezione: messaggio". Le chiamate già fatte, se la risposta le riporta,
    restano.
    """
    raccolte = []
    for caso in casi:
        inizio = orologio()
        try:
            risposta = agente(caso.domanda)
            if not isinstance(risposta, dict):
                raise TypeError(f"la risposta non è un oggetto JSON ({type(risposta).__name__})")
            chiamate = estrai_chiamate(risposta)
            errore = _errore_della_risposta(risposta)
        except Exception as e:  # noqa: BLE001 - qualunque errore dell'agente: si registra e si va avanti
            chiamate, errore = (), f"{type(e).__name__}: {e}"
        raccolte.append(Raccolta(caso.codice, caso.domanda, chiamate, errore, orologio() - inizio))
    return raccolte


def agente_http(url: str, attesa: float = ATTESA_AGENTE,
                trasporto: httpx.BaseTransport | None = None) -> Agente:
    """L'agente vero: POST {url}/chat con il solo messaggio dell'utente, in una conversazione nuova.

    `trasporto` serve solo ai test (httpx.MockTransport). Un HTTP diverso da 2xx solleva
    httpx.HTTPStatusError, che `raccogli` registra come errore del caso.
    """
    indirizzo = url.rstrip("/") + "/chat"

    def chiedi(domanda: str) -> dict:
        corpo = {
            "conversazione_id": str(uuid.uuid4()),  # nuova a ogni domanda: niente cronologia in comune
            "messaggi": [{"ruolo": "utente", "contenuto": domanda}],
        }
        with httpx.Client(timeout=attesa, transport=trasporto) as client:
            risposta = client.post(indirizzo, json=corpo)
            risposta.raise_for_status()
            return risposta.json()

    return chiedi


# --- Salvataggio della raccolta in JSON -------------------------------------------------------------


def raccolte_in_json(raccolte: list[Raccolta], intestazione: dict[str, str]) -> str:
    """La raccolta come JSON leggibile: {"intestazione": {...}, "casi": [...]}, accenti compresi."""
    dati = {"intestazione": intestazione, "casi": [asdict(r) for r in raccolte]}
    return json.dumps(dati, ensure_ascii=False, indent=2) + "\n"


def _controlla_tipo(valore: object, tipi: type | tuple[type, ...], dove: str) -> None:
    if not isinstance(valore, tipi) or isinstance(valore, bool):
        raise ValueError(f"{dove}: tipo non valido ({valore!r})")


def _chiamata_da_dict(dati: object, dove: str) -> Chiamata:
    if not isinstance(dati, dict):
        raise ValueError(f"{dove}: una chiamata deve essere un oggetto")
    _controlla_tipo(dati.get("query"), str, f"{dove}.query")
    for campo in ("titolo", "allegato", "esito"):
        if dati.get(campo) is not None:
            _controlla_tipo(dati[campo], str, f"{dove}.{campo}")
    if dati.get("k") is not None:
        _controlla_tipo(dati["k"], int, f"{dove}.k")
    return Chiamata(dati["query"], dati.get("titolo"), dati.get("allegato"), dati.get("k"), dati.get("esito"))


def raccolte_da_json(testo: str) -> list[Raccolta]:
    """Rilegge una raccolta scritta da raccolte_in_json. ValueError se il testo non è una raccolta valida.

    Il controllo è stretto: un file sbagliato deve fermare il comando subito (con --da-file), non produrre
    una misura con buchi.
    """
    try:
        dati = json.loads(testo)
    except json.JSONDecodeError as e:
        raise ValueError(f"non è JSON valido: {e}") from e
    if not isinstance(dati, dict) or not isinstance(dati.get("casi"), list):
        raise ValueError('manca la lista "casi"')
    raccolte = []
    for numero, caso in enumerate(dati["casi"]):
        dove = f"casi[{numero}]"
        if not isinstance(caso, dict):
            raise ValueError(f"{dove}: deve essere un oggetto")
        _controlla_tipo(caso.get("codice"), str, f"{dove}.codice")
        _controlla_tipo(caso.get("domanda"), str, f"{dove}.domanda")
        _controlla_tipo(caso.get("chiamate"), list, f"{dove}.chiamate")
        if caso.get("errore") is not None:
            _controlla_tipo(caso["errore"], str, f"{dove}.errore")
        _controlla_tipo(caso.get("secondi"), (int, float), f"{dove}.secondi")
        chiamate = tuple(_chiamata_da_dict(c, f"{dove}.chiamate[{i}]") for i, c in enumerate(caso["chiamate"]))
        raccolte.append(Raccolta(caso["codice"], caso["domanda"], chiamate, caso.get("errore"),
                                 float(caso["secondi"])))
    return raccolte

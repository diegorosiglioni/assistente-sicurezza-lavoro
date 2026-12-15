"""Misura delle query REALI dell'agente: quale query passa a cerca_normativa e dove finisce l'atteso.

Design: retrieval/docs/2026-12-12-query-reali-design.md; piano: retrieval/docs/2026-12-12-query-reali-piano.md.

Perché: la "forma agente" dei casi (casi.py) è un'ipotesi su come l'agente riformula la domanda. Qui si fanno
all'agente vero le domande dei casi coperti in forma utente e si leggono, dalla risposta di /chat (contratto §3),
gli `argomenti` delle chiamate a cerca_normativa: sono la query vera.

Due fasi separate, perché costano in modo molto diverso:
1. RACCOLTA (minuti: ogni domanda passa dal modello) → salvata in JSON, mai persa;
2. MISURA (secondi: solo ricerche) → rifattibile dal JSON con --da-file, anche con il reranker.

L'agente è un PARAMETRO (tipo `Agente`): i test passano una funzione finta, il comando usa `agente_http`.

Comando (dall'host, con agente, Qdrant e LM Studio accesi):
    python -m retrieval.valutazione.query_reali --nome prompt-attuale [--etichetta base|reranker|riscrittura]
                                                [--agente URL] [--da-file JSON] [--casi fissi|estesi]

--casi sceglie il gruppo di domande: "fissi" (predefinito, i 12 coperti di CASI) o "estesi" (le 30 di
CASI_ESTESI, valutazione estesa del 15/12).
"""

import argparse
import json
import re
import sys
import time
import uuid
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace
from datetime import date
from pathlib import Path
from statistics import mean

import httpx

from retrieval import search
from retrieval.valutazione import valuta
from retrieval.valutazione.casi import CASI, CASI_ESTESI, Caso
from retrieval.valutazione.valuta import CANDIDATI, CARTELLA_RISULTATI, Misura, Ricerca, misura_caso

# domanda dell'utente -> corpo JSON della risposta di POST /chat (contratto §3).
Agente = Callable[[str], dict]

# Attesa massima per una domanda: l'agente si ferma da solo a AGENT_SCADENZA_SECONDI (240 s nella prova del
# 14-15/12, TEMPO_ESAURITO) e l'app aspetta 300 s. Con meno, una risposta lenta andrebbe in timeout e il caso
# conterebbe come "senza ricerche" anche se l'agente ha cercato.
ATTESA_AGENTE: float = 300.0

# I gruppi di casi (opzione --casi): i codici non si sovrappongono (lo controlla test_valutazione_casi).
GRUPPI: dict[str, list[Caso]] = {"fissi": CASI, "estesi": CASI_ESTESI}


@dataclass(frozen=True)
class Chiamata:
    """Una chiamata dell'agente a cerca_normativa, con gli argomenti come li ha scritti il modello.

    I valori sono quelli GREZZI (filtri non normalizzati): la normalizzazione la fa la misura, come
    cerca_normativa. `esito` è quello di `strumenti[].esito` ("ok", "vuoto", "errore"): dice se all'agente
    sono arrivati dei passaggi. None se la risposta non lo riporta.
    `argomenti` è l'oggetto `argomenti` della risposta COSÌ COM'È (chiavi sbagliate o in più, tipi strani,
    {"_testo": ...} quando il modello ha scritto JSON non valido): non serve alla misura, serve a capire
    cosa ha fatto il modello quando gli altri campi non bastano. Si salva nel JSON della raccolta.
    """

    query: str
    titolo: str | None
    allegato: str | None
    k: int | None
    esito: str | None = None
    argomenti: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Raccolta:
    """Quello che l'agente ha fatto per un caso: le sue ricerche, l'eventuale errore e quanto ci ha messo."""

    codice: str  # codice del caso, es. "D04-u"
    domanda: str
    chiamate: tuple[Chiamata, ...]
    errore: str | None  # None se l'agente ha risposto senza errore
    secondi: float
    # Il campo `sezione` delle `fonti` della risposta ("art. 17, comma 1, lettera a)"), in ordine. None se non
    # salvate: raccolte scritte prima di questo campo, o nessuna risposta (eccezione).
    fonti: tuple[str, ...] | None = None


def casi_utente(gruppo: str = "fissi") -> list[Caso]:
    """I casi coperti in forma utente del gruppo, nel suo ordine: sono le domande come le scrive una persona."""
    return [c for c in GRUPPI[gruppo] if c.tipo == "coperta" and c.forma == "utente"]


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
            argomenti=dict(argomenti),  # copia: la risposta non resta legata alla Chiamata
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


def estrai_fonti(risposta: dict) -> tuple[str, ...]:
    """Le `sezione` delle `fonti` della risposta di /chat, in ordine; tollerante (altri tipi si saltano)."""
    fonti = risposta.get("fonti")
    if not isinstance(fonti, list):
        return ()
    return tuple(f["sezione"] for f in fonti if isinstance(f, dict) and isinstance(f.get("sezione"), str))


def raccogli(casi: list[Caso], agente: Agente,
             orologio: Callable[[], float] = time.perf_counter) -> list[Raccolta]:
    """Fa all'agente la domanda di ogni caso (conversazione nuova) e registra le sue ricerche.

    Un errore dell'agente NON ferma la raccolta (design, "Scelte di Claude"): ogni domanda costa fino a
    ATTESA_AGENTE (300 s), e perdere la raccolta per un caso non conviene. L'errore si registra nella Raccolta: un errore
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
            fonti: tuple[str, ...] | None = estrai_fonti(risposta)
        except Exception as e:  # noqa: BLE001 - qualunque errore dell'agente: si registra e si va avanti
            chiamate, errore, fonti = (), f"{type(e).__name__}: {e}", None
        raccolte.append(Raccolta(caso.codice, caso.domanda, chiamate, errore, orologio() - inizio, fonti))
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


def controlla_agente(url: str, attesa: float = 10.0, trasporto: httpx.BaseTransport | None = None) -> None:
    """GET {url}/health (contratto §3: {"stato": "ok"}); SystemExit se l'agente non è pronto.

    Si chiama PRIMA della raccolta: con l'agente spento tutte le domande (12 o 30) fallirebbero in un secondo e resterebbe
    una misura "ufficiale" fatta solo di errori, con un nome che quel giorno non si può più usare (regola 4).
    `trasporto` serve solo ai test.
    """
    indirizzo = url.rstrip("/") + "/health"
    try:
        with httpx.Client(timeout=attesa, transport=trasporto) as client:
            risposta = client.get(indirizzo)
            risposta.raise_for_status()
            pronto = risposta.json().get("stato") == "ok"
    except (httpx.HTTPError, ValueError, AttributeError) as e:  # rete/HTTP, JSON non valido, JSON non oggetto
        raise SystemExit(f"Errore: l'agente non risponde su {indirizzo} ({type(e).__name__}: {e}). "
                         "È acceso? (porta 8002 dall'host, opzione --agente)") from e
    if not pronto:
        raise SystemExit(f"Errore: l'agente su {indirizzo} non è pronto: {risposta.text[:200]}")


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
    # Assente nei JSON scritti prima di questo campo: vale {}.
    argomenti = dati.get("argomenti", {})
    _controlla_tipo(argomenti, dict, f"{dove}.argomenti")
    return Chiamata(dati["query"], dati.get("titolo"), dati.get("allegato"), dati.get("k"), dati.get("esito"),
                    argomenti)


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
        # Assente o null nei JSON scritti prima di questo campo: None (citazione non misurabile).
        fonti = caso.get("fonti")
        if fonti is not None:
            _controlla_tipo(fonti, list, f"{dove}.fonti")
            for i, sezione in enumerate(fonti):
                _controlla_tipo(sezione, str, f"{dove}.fonti[{i}]")
            fonti = tuple(fonti)
        raccolte.append(Raccolta(caso["codice"], caso["domanda"], chiamate, caso.get("errore"),
                                 float(caso["secondi"]), fonti))
    return raccolte


# --- Misura delle query raccolte (compito 2) ------------------------------------------------------


def copiata(query: str, domanda: str) -> bool:
    """True se la query è la domanda dell'utente copiata: uguale ignorando maiuscole, spazi agli estremi e
    punteggiatura finale ("Chi nomina il medico?" e "chi nomina il medico" sono la stessa cosa).

    È il dato che dice se all'agente serve l'istruzione di riformulare (proposta a Federica, issue #8).
    """
    def pulita(testo: str) -> str:
        return testo.strip().rstrip(".?!;:").strip().lower()

    return bool(pulita(query)) and pulita(query) == pulita(domanda)


@dataclass(frozen=True)
class RigaQuery:
    """Una riga della tabella: una ricerca dell'agente con la sua misura, accanto alle forme del caso.

    `chiamata` None: l'agente non ha cercato (o ha dato errore prima). `misura` None: niente ricerca da
    misurare, oppure argomenti che cerca_normativa avrebbe rifiutato (il motivo è in `non_misurata`).
    `utente` e `agente` sono le forme del caso in casi.py, misurate con la STESSA ricerca nella stessa
    esecuzione: i tre numeri si confrontano tra loro.
    """

    raccolta: Raccolta
    chiamata: Chiamata | None
    misura: Misura | None
    utente: Misura
    agente: Misura | None  # None se il caso non ha la forma agente in CASI
    non_misurata: str | None = None


def _filtri_validi(chiamata: Chiamata) -> tuple[str | None, str | None, str | None]:
    """(titolo, allegato, None) in forma canonica, oppure (None, None, motivo) se cerca_normativa avrebbe
    risposto con un errore invece che con dei passaggi.

    Stesse funzioni e stesso ordine di cerca_normativa (search.py): prima i parametri, poi i filtri. Senza
    normalizzare, un titolo scritto " iii " cercherebbe un valore che in Qdrant non esiste.
    """
    if "_testo" in chiamata.argomenti:  # l'agente registra così gli argomenti che non sono JSON valido
        testo = str(chiamata.argomenti["_testo"])
        return None, None, f"argomenti non JSON: {testo[:80]!r}" + (" (troncati)" if len(testo) > 80 else "")
    titolo, titolo_valido = search._normalizza_filtro(chiamata.titolo, search.TITOLI_VALIDI)
    allegato, allegato_valido = search._normalizza_filtro(chiamata.allegato, search.ALLEGATI_VALIDI)
    k = chiamata.k if chiamata.k is not None else 5  # 5 è il k predefinito del contratto
    messaggio = search._controlla_parametri(chiamata.query, titolo, allegato, k)
    if messaggio is not None:
        return None, None, messaggio
    if not titolo_valido:
        return None, None, f"titolo non valido: {chiamata.titolo!r}"
    if not allegato_valido:
        return None, None, f"allegato non valido: {chiamata.allegato!r}"
    return titolo, allegato, None  # type: ignore[return-value] - qui sono forme canoniche (str) o None


def misura_raccolte(
    raccolte: list[Raccolta], ricerca: Ricerca, misura: Callable[[Caso, Ricerca], Misura] = misura_caso,
    gruppo: str = "fissi",
) -> list[RigaQuery]:
    """Una RigaQuery per ogni ricerca dell'agente (una sola, senza chiamata, per i casi senza ricerche).

    La query vera si misura come un caso: lo stesso Caso con la domanda sostituita dalla query e i filtri
    dell'agente (stessi attesi, 50 candidati, niente soglia). `misura` è un parametro perché main passa la
    versione che ferma tutto dicendo il caso (_cerca_o_fermati di valuta.py). ValueError se un codice non è
    un caso coperto in forma utente del `gruppo`: il JSON non è una raccolta di questa valutazione.
    """
    per_codice = {c.codice: c for c in GRUPPI[gruppo]}
    righe = []
    for raccolta in raccolte:
        caso = per_codice.get(raccolta.codice)
        if caso is None or caso.tipo != "coperta" or caso.forma != "utente":
            raise ValueError(
                f"{raccolta.codice!r} non è un caso coperto in forma utente del gruppo {gruppo!r} di casi.py: "
                "la raccolta non è di questa valutazione"
            )
        # Prima le query dell'agente, poi le due forme del caso (una volta sola, anche con più ricerche).
        misurate = []
        for chiamata in raccolta.chiamate:
            titolo, allegato, motivo = _filtri_validi(chiamata)
            if motivo is not None:
                misurate.append((chiamata, None, motivo))
            else:
                reale = replace(caso, domanda=chiamata.query, titolo=titolo, allegato=allegato)
                misurate.append((chiamata, misura(reale, ricerca), None))
        utente = misura(caso, ricerca)
        forma_agente = per_codice.get(raccolta.codice.removesuffix("-u") + "-a")
        agente = misura(forma_agente, ricerca) if forma_agente is not None else None
        if not misurate:
            righe.append(RigaQuery(raccolta, None, None, utente, agente))
        righe += [RigaQuery(raccolta, c, m, utente, agente, non_misurata=motivo) for c, m, motivo in misurate]
    return righe



# --- Dove si ferma ogni domanda (valutazione estesa del 15/12) -----------------------------------
#
# Una domanda fa tre passi: 1) l'agente decide se cercare e con che k (Federica); 2) la ricerca restituisce
# i passaggi (Diego); 3) l'agente cita (Federica). Qui si dice, per ogni caso, a quale passo si è fermata.

# "art. 17, comma 1, lettera a)" (campo `sezione` delle fonti di /chat; anche con "D.Lgs. 81/2008, " davanti).
_FONTE_ARTICOLO = re.compile(
    r"art\.\s*(\d+(?:-[a-z]+)?)(?:,\s*comma\s*(\d+(?:-[a-z]+)?))?(?:,\s*lettera\s*([a-z]+(?:-[a-z]+)?)\))?\s*$"
)
# "Allegato IV", "Allegato XLIII-bis", "Allegato 3A": il numero come nel campo `allegato` del contratto.
_FONTE_ALLEGATO = re.compile(r"Allegato\s+([0-9A-Z]+(?:-[a-z]+)?)\s*$")


def id_da_fonte(sezione: str) -> str | None:
    """L'id (o il prefisso di id) del contratto §1 che corrisponde a una fonte citata; None se non si riconosce.

    "art. 17, comma 1, lettera a)" → "art17_c1_a"; "art. 73, comma 4" → "art73_c4"; "Allegato IV" → "allIV".
    """
    articolo = _FONTE_ARTICOLO.search(sezione)
    if articolo:
        numero, comma, lettera = articolo.groups()
        return f"art{numero}" + (f"_c{comma}" if comma else "") + (f"_{lettera}" if comma and lettera else "")
    allegato = _FONTE_ALLEGATO.search(sezione)
    return f"all{allegato.group(1)}" if allegato else None


def citazione(fonti: tuple[str, ...] | None, attesi: tuple[str, ...]) -> str:
    """Le fonti citate contengono un atteso? "sì", "parziale", "no"; "—" se le fonti non sono state salvate.

    - "sì": una fonte è un atteso secondo la regola del prefisso (valuta.e_atteso), oppure è un allegato che
      contiene un passaggio atteso: il contratto cita gli allegati per intero, più di così non si può;
    - "parziale": una fonte è l'articolo o il comma che contiene un atteso ("art. 28" per l'atteso art28_c2);
    - "no": nessuna delle due (anche senza fonti).
    """
    if fonti is None:
        return "—"
    ids = [i for i in (id_da_fonte(s) for s in fonti) if i is not None]
    if any(valuta.e_atteso(i, attesi) or (i.startswith("all") and any(a.startswith(i + "_") for a in attesi))
           for i in ids):
        return "sì"
    if any(a.startswith(i + "_") for i in ids for a in attesi):
        return "parziale"
    return "no"


def entro_il_k(righe_caso: list[RigaQuery]) -> bool:
    """True se almeno una ricerca del caso ha l'atteso entro il SUO k (5, il predefinito, se il k non c'è).

    È quello che l'agente ha ricevuto davvero (a meno della soglia: le posizioni sono tra 50 candidati senza
    soglia, vedi la nota nella tabella).
    """
    return any(r.chiamata is not None and r.misura is not None and r.misura.posizione is not None
               and r.misura.posizione <= (r.chiamata.k if r.chiamata.k is not None else 5)
               for r in righe_caso)


# I passi, nell'ordine della tabella: prima quelli in cui tutto va bene, poi a ritroso verso l'agente.
PASSI: tuple[str, ...] = ("ok", "cita in parte", "non cita", "ricerca non trova", "k troppo piccolo",
                          "argomenti non validi", "agente non cerca", "errore dell'agente")


def passo(righe_caso: list[RigaQuery]) -> str:
    """A quale passo si ferma il caso (uno di PASSI). Le righe sono quelle di un solo caso (misura_raccolte).

    In ordine: senza ricerche → "errore dell'agente" o "agente non cerca"; tutte le ricerche con argomenti che
    cerca_normativa rifiuterebbe → "argomenti non validi"; atteso non entro il k → "k troppo piccolo" se una
    ricerca lo aveva comunque nei primi 5, altrimenti "ricerca non trova"; poi la citazione.
    """
    raccolta = righe_caso[0].raccolta
    ricerche = [r for r in righe_caso if r.chiamata is not None]
    if not ricerche:
        return "errore dell'agente" if raccolta.errore else "agente non cerca"
    if all(r.non_misurata for r in ricerche):
        return "argomenti non validi"
    if not entro_il_k(righe_caso):
        nei_5 = any(r.misura is not None and r.misura.posizione is not None and r.misura.posizione <= 5
                    for r in ricerche)
        return "k troppo piccolo" if nei_5 else "ricerca non trova"
    esito = citazione(raccolta.fonti, righe_caso[0].utente.caso.attesi)
    return {"no": "non cita", "parziale": "cita in parte"}.get(esito, "ok")


def _righe_dove_si_ferma(gruppi: list[list[RigaQuery]]) -> list[str]:
    """La sezione "Dove si ferma ogni domanda": una riga per caso e i totali per passo."""
    righe = [
        "",
        "## Dove si ferma ogni domanda",
        "",
        "Posizioni tra 50 candidati senza soglia; \"entro il k\" usa il k della chiamata (5 se assente). La ricerca "
        "forzata è la domanda dell'utente così com'è, misurata anche quando l'agente non ha cercato.",
        "",
        "| Caso | Ha cercato | Entro il k | Citazione | Passo | Ricerca forzata: posizione "
        "| Ricerca forzata: nei primi 5 |",
        "|---|---|---|---|---|---|---|",
    ]
    passi = []
    for righe_caso in gruppi:
        raccolta, utente = righe_caso[0].raccolta, righe_caso[0].utente
        cercato = any(r.chiamata is not None for r in righe_caso)
        passi.append(passo(righe_caso))
        nei_5 = utente.posizione is not None and utente.posizione <= 5
        celle = [raccolta.codice, "sì" if cercato else "no",
                 ("sì" if entro_il_k(righe_caso) else "no") if cercato else "—",
                 citazione(raccolta.fonti, utente.caso.attesi), passi[-1], _posizione(utente),
                 "sì" if nei_5 else "no"]
        righe.append("| " + " | ".join(celle) + " |")
    righe += ["", "Totali per passo:", ""] + [f"- {p}: {passi.count(p)}" for p in PASSI] + [""]
    return righe


# --- Tabella dei risultati -----------------------------------------------------------------------


def _cella(testo: str) -> str:
    """Testo sicuro per una cella Markdown: una "|" dentro la query aprirebbe una colonna in più."""
    return testo.replace("|", "/").replace("\n", " ").strip()


def _posizione(m: Misura | None) -> str:
    return str(m.posizione) if m is not None and m.posizione is not None else "—"


def _filtri(chiamata: Chiamata) -> str:
    filtri = [f"{nome} {valore}" for nome, valore in (("titolo", chiamata.titolo), ("allegato", chiamata.allegato))
              if valore]
    return _cella(", ".join(filtri)) or "—"


def _riga(riga: RigaQuery, prima_del_caso: bool) -> str:
    """Una riga della tabella. La domanda e l'errore dell'agente compaiono solo nella prima riga del caso."""
    r, c, m = riga.raccolta, riga.chiamata, riga.misura
    note = []
    if prima_del_caso and r.errore:
        note.append(f"errore agente: {r.errore}")
    if riga.non_misurata:
        note.append(f"non misurata: {riga.non_misurata}")
    if c is None:
        query, copia, filtri, k, esito = "nessuna ricerca", "—", "—", "—", "—"
    else:
        query = _cella(c.query) or "(vuota)"
        copia = "sì" if copiata(c.query, r.domanda) else "no"
        filtri, k, esito = _filtri(c), str(c.k) if c.k is not None else "—", c.esito or "—"
    celle = [
        r.codice, _cella(r.domanda) if prima_del_caso else "", query, copia, filtri, k, esito,
        _posizione(m), (m.primo or "—") if m else "—", f"{m.punteggio_max:.2f}" if m else "—",
        _posizione(riga.utente), _posizione(riga.agente), _cella("; ".join(note)),
    ]
    return "| " + " | ".join(celle) + " |"


def _righe_riepilogo(posizioni: list[int | None]) -> list[str]:
    """Al 1° posto, nei primi 5 (quello che vede l'agente con k=5) e MRR, come riepilogo_forma di valuta.py."""
    def entro(n: int) -> int:
        return sum(1 for p in posizioni if p is not None and p <= n)

    mrr = mean(1 / p if p is not None else 0.0 for p in posizioni) if posizioni else 0.0
    return [
        f"- atteso al 1° posto: {entro(1)}, nei primi 5: {entro(5)} (su {len(posizioni)} casi)",
        f"- MRR: {mrr:.3f}",
    ]


def tabella_query_reali(intestazione: dict[str, str], righe: list[RigaQuery]) -> str:
    """Il documento dei risultati: intestazione, una riga per ricerca, riepiloghi e comportamento dell'agente.

    Il riepilogo delle query reali usa, per ogni caso, la posizione MIGLIORE tra le sue ricerche: all'agente
    basta che l'atteso arrivi in una di esse. Casi senza ricerche o con ricerche non misurate contano come
    "atteso assente".
    """
    testo = ["# Query reali dell'agente", ""]
    testo += [f"- **{chiave}**: {valore}" for chiave, valore in intestazione.items()]
    testo += [
        "",
        "## Ricerche",
        "",
        "| Caso | Domanda | Query dell'agente | Copiata | Filtri | k | Esito | Posizione | Primo | Punteggio max "
        "| Utente | Agente | Note |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    per_caso: dict[str, list[RigaQuery]] = {}
    for riga in righe:
        per_caso.setdefault(riga.raccolta.codice, []).append(riga)
    for righe_caso in per_caso.values():
        testo += [_riga(riga, prima_del_caso=i == 0) for i, riga in enumerate(righe_caso)]

    def migliore(righe_caso: list[RigaQuery]) -> int | None:
        return min((r.misura.posizione for r in righe_caso if r.misura and r.misura.posizione is not None),
                   default=None)

    gruppi = list(per_caso.values())
    raccolte = [g[0].raccolta for g in gruppi]
    chiamate = [(r, c) for r in raccolte for c in r.chiamate]
    senza = [r for r in raccolte if not r.chiamate]
    secondi = [r.secondi for r in raccolte]
    testo += ["", "## Riepilogo", "", "### Query dell'agente", ""]
    testo += _righe_riepilogo([migliore(g) for g in gruppi])
    testo.append(f"- atteso entro il k della chiamata: {sum(1 for g in gruppi if entro_il_k(g))} "
                 f"(su {len(gruppi)} casi)")
    testo += ["", "### Forma utente (stessa ricerca)", ""]
    testo += _righe_riepilogo([g[0].utente.posizione for g in gruppi])
    testo += ["", "### Forma agente (stessa ricerca)", ""]
    testo += _righe_riepilogo([g[0].agente.posizione if g[0].agente else None for g in gruppi])
    testo += [
        "",
        "### Comportamento dell'agente",
        "",
        f"- casi senza ricerche: {len(senza)} (di cui con errore dell'agente: {sum(1 for r in senza if r.errore)})",
        f"- casi con errore dell'agente: {sum(1 for r in raccolte if r.errore)}",
        f"- ricerche: {len(chiamate)} (in media {len(chiamate) / len(raccolte) if raccolte else 0:.1f} per caso)",
        f"- query copiate dalla domanda: {sum(1 for r, c in chiamate if copiata(c.query, r.domanda))} "
        f"su {len(chiamate)}",
        f"- ricerche non misurate (argomenti non validi): {sum(1 for r in righe if r.non_misurata)}",
        f"- tempo dell'agente per domanda: medio {mean(secondi):.0f} s, massimo {max(secondi):.0f} s"
        if secondi else "- tempo dell'agente per domanda: nessuna domanda",
    ]
    testo += _righe_dove_si_ferma(gruppi)
    return "\n".join(testo)


# --- Il comando (compito 3) -----------------------------------------------------------------------

# Dall'host: 127.0.0.1 e non localhost (su Windows localhost prova prima IPv6: ~2 s in più a richiesta).
AGENTE_PREDEFINITO: str = "http://127.0.0.1:8002"

# Il nome finisce nei nomi dei file: solo minuscole, cifre e trattini interni (niente "../", spazi, "_").
_NOME_VALIDO = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


def _nome(valore: str) -> str:
    """Tipo argparse per --nome: un valore non valido ferma il comando con un messaggio (SystemExit)."""
    if not _NOME_VALIDO.fullmatch(valore):
        raise argparse.ArgumentTypeError(
            f"{valore!r} non valido: solo lettere minuscole, cifre e trattini (es. prompt-attuale)"
        )
    return valore


def _leggi_da_file(percorso: Path, gruppo: str = "fissi") -> list[Raccolta]:
    """La raccolta salvata da un'esecuzione precedente. SystemExit chiaro se il file non va bene.

    Si controllano anche i codici dei casi: un JSON che non è di questa valutazione deve fermare il comando
    PRIMA di qualunque ricerca (punto 4 di revisione del piano).
    """
    try:
        raccolte = raccolte_da_json(percorso.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:  # file inesistente/illeggibile, JSON non valido o non una raccolta
        raise SystemExit(f"Errore: --da-file {percorso}: {e}") from e
    validi = {c.codice for c in casi_utente(gruppo)}
    sconosciuti = [r.codice for r in raccolte if r.codice not in validi]
    if sconosciuti:
        raise SystemExit(
            f"Errore: --da-file {percorso}: casi che non sono coperti in forma utente nel gruppo {gruppo!r} "
            f"(opzione --casi): {', '.join(sconosciuti)}"
        )
    return raccolte


def _con_avanzamento(agente: Agente, casi: list[Caso]) -> Agente:
    """Lo stesso agente, ma stampa "[3/12] D03-u ..." prima di ogni domanda: la raccolta dura minuti."""
    numeri = {c.domanda: (i, c.codice) for i, c in enumerate(casi, start=1)}

    def chiedi(domanda: str) -> dict:
        numero, codice = numeri.get(domanda, (0, "?"))
        print(f"[{numero}/{len(casi)}] {codice}: domanda all'agente...", flush=True)
        return agente(domanda)

    return chiedi


def _scrivi(percorso: Path, testo: str) -> None:
    """"x": crea il file e fallisce se esiste (regola 4, anche se due misure partono insieme).
    newline="\n": su Windows niente CRLF nei file versionati."""
    percorso.parent.mkdir(parents=True, exist_ok=True)
    with open(percorso, "x", encoding="utf-8", newline="\n") as f:
        f.write(testo)


def main(argv: list[str] | None = None, cartella: Path = CARTELLA_RISULTATI, oggi: date | None = None,
         agente: Agente | None = None) -> Path:
    """Raccoglie le query dell'agente (o le rilegge con --da-file), le misura e scrive i risultati.

    `cartella`, `oggi` e `agente` servono ai test (agente None = l'agente vero all'indirizzo di --agente).
    Restituisce il percorso del .md scritto. L'ordine conta: tutto quello che può fallire in fretta (argomenti,
    file, servizi, file già esistenti, prima ricerca) si controlla PRIMA delle domande all'agente, che
    costano minuti; la raccolta si salva PRIMA delle misure, così un errore della ricerca non la perde.
    """
    parser = argparse.ArgumentParser(description="Misura delle query reali dell'agente (design 2026-12-12).")
    parser.add_argument("--nome", required=True, type=_nome, help="nome della misura, es. prompt-attuale")
    parser.add_argument("--etichetta", default="base", choices=valuta.RICERCHE, help="quale ricerca misurare")
    parser.add_argument("--agente", default=AGENTE_PREDEFINITO, help="indirizzo dell'agente (POST /chat)")
    parser.add_argument("--da-file", type=Path, help="rilegge una raccolta JSON invece di chiamare l'agente")
    parser.add_argument("--casi", default="fissi", choices=GRUPPI, help="gruppo di domande (casi.py)")
    argomenti = parser.parse_args(argv)
    gruppo = argomenti.casi
    ricerca = valuta.RICERCHE[argomenti.etichetta]
    punteggio = valuta.PUNTEGGI[argomenti.etichetta]
    oggi = oggi or date.today()
    sys.stdout.reconfigure(encoding="utf-8")  # console di Windows: "—", "°", "sì"

    raccolte = _leggi_da_file(argomenti.da_file, gruppo) if argomenti.da_file else None
    servizi = valuta.controlla_servizi(argomenti.etichetta)

    prefisso = f"{oggi.isoformat()}-query-reali-{argomenti.nome}"
    percorso_json = cartella / f"{prefisso}.json"
    percorso_md = cartella / f"{prefisso}-{argomenti.etichetta}.md"
    # PRIMA di qualunque domanda o ricerca: regola 4, mai sovrascrivere una misura. Con --da-file il .json
    # non si scrive, quindi non conta.
    da_scrivere = [percorso_md] if raccolte is not None else [percorso_json, percorso_md]
    for percorso in da_scrivere:
        if percorso.exists():
            raise SystemExit(f"Errore: {percorso} esiste già: le misure non si sovrascrivono (regola 4).")

    # Riscaldamento PRIMA dell'agente: se embedding o reranker non rispondono ci si ferma ora, non dopo la
    # raccolta. Il primo embedding di LM Studio può essere lento: questa ricerca non entra nelle misure.
    valuta._cerca_o_fermati(casi_utente(gruppo)[0], ricerca, riscaldamento=True)

    if raccolte is None:
        casi = casi_utente(gruppo)
        indirizzo = argomenti.agente
        if agente is None:  # l'agente vero: prima di cominciare, deve essere acceso
            controlla_agente(indirizzo)
        raccolte = raccogli(casi, _con_avanzamento(agente or agente_http(indirizzo), casi))
        intestazione_json = {"data": oggi.isoformat(), "commit": valuta._commit(), "nome": argomenti.nome,
                             "casi": gruppo, "agente": indirizzo}
        _scrivi(percorso_json, raccolte_in_json(raccolte, intestazione_json))
        print(f"Scritto {percorso_json}")
        origine = str(percorso_json)
    else:
        indirizzo = "— (raccolta letta da file)"
        origine = str(argomenti.da_file)

    # Tutti i casi in errore (es. modello non caricato): la raccolta resta (dice cosa è successo), ma una
    # tabella di soli errori non è una misura e userebbe il nome per tutto il giorno.
    if raccolte and all(r.errore for r in raccolte):
        raise SystemExit(f"Errore: l'agente ha dato errore in tutti i {len(raccolte)} casi (il primo: "
                         f"{raccolte[0].errore}); tabella non scritta. Controllare agente e LM Studio.")

    righe = misura_raccolte(raccolte, ricerca, misura=valuta._cerca_o_fermati, gruppo=gruppo)
    intestazione = {
        "data": oggi.isoformat(),
        "commit": valuta._commit(),
        "nome": argomenti.nome,
        "casi": gruppo,
        "etichetta": argomenti.etichetta,
        "punteggio": punteggio,
        "agente": indirizzo,
        "raccolta": origine,
        **servizi,
        "candidati": str(CANDIDATI),
    }
    testo = tabella_query_reali(intestazione, righe)
    _scrivi(percorso_md, testo)
    print(testo)
    print(f"Scritto {percorso_md}")
    return percorso_md


if __name__ == "__main__":
    main()

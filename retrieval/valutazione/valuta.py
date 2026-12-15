"""Misura della ricerca sui casi fissi di casi.py: posizione dell'atteso, riepilogo, tabella Markdown.

Design: retrieval/docs/2026-12-09-valutazione-ricerca-design.md. Le REGOLE FISSE DEL CONFRONTO sono nel §3
(casi scritti prima delle misure e mai ritoccati, stessi criteri, un file per misura); le misure nel §6.2.

La funzione di ricerca è un PARAMETRO (tipo `Ricerca`), scelta con --etichetta: "base" (la ricerca di oggi,
solo coseno), "reranker" (gli stessi candidati riordinati dal reranker, fase 3: design
retrieval/docs/2026-12-11-reranker-design.md, §6.4) o "riscrittura" (domanda + query riscritte dal modello,
fuse con la RRF: design retrieval/docs/2026-12-15-riscrittura-query-design.md) o "doppie" (una ricerca per
parte delle domande doppie, scelta a turno: design retrieval/docs/2026-12-15-domande-doppie-design.md). Le
funzioni di misura e riepilogo sono "pure" (niente servizi, niente file): i test le provano con ricerche e
orologi finti.
"""

import argparse
import re
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from statistics import mean

from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse

from retrieval import divisione, riscrittura, search
from retrieval.configurazione import ErroreConfigurazione, variabile_obbligatoria
from retrieval.ingest.chunk import crea_frammenti
from retrieval.ingest.index import collezione_completa, metadati_collezione
from retrieval.ingest.parse import PERCORSO_PREDEFINITO, leggi_decreto
from retrieval.valutazione.casi import CASI, Caso

# (query, titolo, allegato, n) -> [(id, punteggio), ...] dal punteggio più alto.
Ricerca = Callable[[str, str | None, str | None, int], list[tuple[str, float]]]

# Candidati chiesti a ogni ricerca (design §6.2): più dei 20 del contratto, per vedere anche gli attesi
# finiti in basso; la soglia non si applica (si valuta dopo, sui punteggi massimi).
# Deve restare uguale a search.CANDIDATI_RERANK (lo controlla un test): la misura "reranker" vale per
# cerca_normativa solo se il reranker vede gli stessi candidati.
CANDIDATI: int = 50

# Le due forme dei casi coperti (casi.py): il riepilogo le tiene separate.
FORME: tuple[str, ...] = ("utente", "agente")
TIPI: tuple[str, ...] = ("coperta", "non_coperta", "fuori_tema")


def e_atteso(id_frammento: str, attesi: tuple[str, ...]) -> bool:
    """True se `id_frammento` è uno degli attesi: uguale al prefisso o con il prefisso seguito da "_".

    Il "_" conta: "art28_c2" prende art28_c2 e la lettera art28_c2_a, ma non il comma art28_c20;
    "art7" non prende art73_c4.
    """
    return any(id_frammento == p or id_frammento.startswith(p + "_") for p in attesi)


def posizione(risultati: list[tuple[str, float]], attesi: tuple[str, ...]) -> int | None:
    """Posto (1 = primo) del primo risultato atteso; None se non c'è o se il caso non ha attesi."""
    for numero, (id_frammento, _punteggio) in enumerate(risultati, start=1):
        if e_atteso(id_frammento, attesi):
            return numero
    return None  # con attesi=() nessun id è atteso: si arriva qui


@dataclass(frozen=True)
class Misura:
    """Il risultato di un caso: dove sta l'atteso e quale, il punteggio più alto, il primo id, il tempo."""

    caso: Caso
    posizione: int | None
    # L'id vero dell'atteso trovato (es. art73_c4_b per l'atteso "art73"), None se assente. Con più attesi
    # dice quale è salito: serve al confronto con il reranker (fase 4).
    trovato: str | None
    punteggio_max: float  # 0.0 se la ricerca non ha restituito niente
    primo: str | None
    millisecondi: float


def misura_caso(caso: Caso, ricerca: Ricerca, orologio: Callable[[], float] = time.perf_counter) -> Misura:
    """Esegue la ricerca del caso (con i suoi filtri e CANDIDATI risultati) e ne misura il tempo.

    `orologio` è un parametro perché i test passano un orologio finto (tempi scritti a mano).
    """
    inizio = orologio()
    risultati = ricerca(caso.domanda, caso.titolo, caso.allegato, CANDIDATI)
    millisecondi = (orologio() - inizio) * 1000
    pos = posizione(risultati, caso.attesi)
    return Misura(
        caso=caso,
        posizione=pos,
        trovato=risultati[pos - 1][0] if pos is not None else None,  # pos parte da 1, l'indice da 0
        # max e non il primo: con l'etichetta "doppie" i risultati sono nell'ordine dei turni, e il primo è il
        # massimo della PRIMA parte. Per le altre etichette (già ordinate) è lo stesso numero.
        punteggio_max=max((p for _id, p in risultati), default=0.0),
        primo=risultati[0][0] if risultati else None,
        millisecondi=millisecondi,
    )


@dataclass(frozen=True)
class RiepilogoForma:
    """I numeri di una forma (utente o agente), design §6.2."""

    totale: int  # casi coperti della forma
    al_primo: int
    nei_5: int  # quello che vede l'agente con il k=5 predefinito del contratto
    nei_20: int  # il k massimo del contratto
    nei_50: int
    mrr: float  # media di 1/posizione (0 se assente): alto = atteso in alto
    min_pertinenti: float  # il più basso punteggio massimo tra i coperti della forma
    max_estranei: float  # il più alto punteggio massimo tra non coperti e fuori tema
    separa: bool  # True se una soglia può tenere tutti i coperti e scartare tutti gli estranei


def riepilogo_forma(misure: list[Misura], forma: str) -> RiepilogoForma:
    """Riepilogo dei casi coperti della `forma` data.

    Gli estranei (non coperti e fuori tema) hanno solo la forma utente, ma si confrontano con entrambe le
    forme: la soglia è una sola e deve funzionare qualunque sia la domanda.
    """
    coperti = [m for m in misure if m.caso.tipo == "coperta" and m.caso.forma == forma]
    estranei = [m for m in misure if m.caso.tipo != "coperta"]
    posizioni = [m.posizione for m in coperti]

    def entro(n: int) -> int:
        return sum(1 for p in posizioni if p is not None and p <= n)

    # default=0.0: senza casi (non succede con CASI, ma una lista vuota non deve far crollare il riepilogo).
    min_pertinenti = min((m.punteggio_max for m in coperti), default=0.0)
    max_estranei = max((m.punteggio_max for m in estranei), default=0.0)
    return RiepilogoForma(
        totale=len(coperti),
        al_primo=entro(1),
        nei_5=entro(5),
        nei_20=entro(20),
        nei_50=entro(CANDIDATI),
        mrr=mean(1 / p if p is not None else 0.0 for p in posizioni) if posizioni else 0.0,
        min_pertinenti=min_pertinenti,
        max_estranei=max_estranei,
        separa=min_pertinenti > max_estranei,
    )


def _riga_caso(m: Misura) -> str:
    """Una riga della tabella dei casi. Per i casi senza attesi posizione e "nei primi 5" non hanno senso: "—"."""
    coperto = m.caso.tipo == "coperta"
    pos = str(m.posizione) if m.posizione is not None else "—"
    nei_5 = ("sì" if m.posizione is not None and m.posizione <= 5 else "no") if coperto else "—"
    return (
        f"| {m.caso.codice} | {m.caso.tipo} | {m.caso.forma} | {pos} | {m.trovato or '—'} | {nei_5} "
        f"| {m.punteggio_max:.2f} "
        f"| {m.primo or '—'} | {m.millisecondi:.0f} |"
    )


def _righe_riepilogo(r: RiepilogoForma) -> list[str]:
    if r.separa:
        soglia = f"una soglia tra {r.max_estranei:.2f} e {r.min_pertinenti:.2f} li separa"
    else:
        soglia = "nessuna soglia li separa"
    return [
        f"- atteso al 1° posto: {r.al_primo}, nei primi 5: {r.nei_5}, nei primi 20: {r.nei_20}, "
        f"nei primi 50: {r.nei_50} (su {r.totale})",
        f"- MRR: {r.mrr:.3f}",
        f"- punteggio massimo più basso tra i coperti {r.min_pertinenti:.2f}, più alto tra non coperti e fuori "
        f"tema {r.max_estranei:.2f}: {soglia}",
    ]


def _righe_soglia(misure: list[Misura], soglia: float, voti_reranker: bool) -> list[str]:
    """La sezione "Soglia attuale".

    Nella misura "base" i punteggi sono coseni: si conta quanti casi la soglia scarterebbe, per tipo.
    Con `voti_reranker=True` (ogni etichetta diversa da "base": voti del reranker, RRF della riscrittura) i
    punteggi NON sono coseni, mentre la soglia agisce sul coseno prima del riordino o della fusione: contarli
    contro la soglia darebbe un numero senza senso. Nessun rimando alla misura base: con la riscrittura le
    query nuove portano candidati diversi, quindi i casi scartati non sarebbero più gli stessi.
    """
    if voti_reranker:
        return [
            f"### Soglia attuale ({soglia:.2f}, sul coseno)",
            "",
            "- i punteggi di questa misura non sono coseni (vedi «punteggio» nell'intestazione); la soglia "
            "agisce sul coseno, prima del riordino o della fusione",
        ]
    scartati = {tipo: sum(1 for m in misure if m.caso.tipo == tipo and m.punteggio_max < soglia) for tipo in TIPI}
    return [
        f"### Soglia attuale ({soglia:.2f})",
        "",
        "- casi scartati (punteggio massimo sotto la soglia): "
        + ", ".join(f"{tipo} {n}" for tipo, n in scartati.items()),
    ]


def tabella_markdown(
    intestazione: dict[str, str], misure: list[Misura], soglia: float, voti_reranker: bool = False
) -> str:
    """Il documento dei risultati: intestazione, una riga per caso, riepilogo per forma, soglia e tempi.

    `soglia` è quella di search.py al momento della misura. `voti_reranker=True` quando i punteggi non sono
    coseni (ogni etichetta diversa da "base"): cambia solo la sezione della soglia (vedi _righe_soglia);
    posizioni, MRR e "una soglia li separa?" valgono anche su voti e RRF.
    """
    righe = ["# Valutazione della ricerca", ""]
    righe += [f"- **{chiave}**: {valore}" for chiave, valore in intestazione.items()]
    righe += [
        "",
        "## Casi",
        "",
        "| Codice | Tipo | Forma | Posizione | Atteso trovato | Nei primi 5 | Punteggio max | Primo risultato | ms |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    righe += [_riga_caso(m) for m in misure]
    righe += ["", "## Riepilogo"]
    for forma in FORME:
        righe += ["", f"### Forma {forma}", ""] + _righe_riepilogo(riepilogo_forma(misure, forma))

    millisecondi = [m.millisecondi for m in misure]
    righe += [""] + _righe_soglia(misure, soglia, voti_reranker)
    righe += [
        "",
        "### Tempi",
        "",
        f"- per ricerca: medio {mean(millisecondi):.0f} ms, massimo {max(millisecondi):.0f} ms"
        if millisecondi else "- per ricerca: nessuna misura",
        "",
    ]
    return "\n".join(righe)


# --- Il comando: python -m retrieval.valutazione.valuta --etichetta base --------------------------

# I file dei risultati (versionati): uno per misura, AAAA-MM-GG-<etichetta>.md, mai sovrascritti.
CARTELLA_RISULTATI: Path = Path(__file__).parent / "risultati"


def ricerca_base(query: str, titolo: str | None, allegato: str | None, n: int) -> list[tuple[str, float]]:
    """La ricerca di oggi (embedding + Qdrant), senza soglia e con `n` candidati.

    Si chiama search._cerca e non cerca_normativa (design §7): il contratto limita k a 20 e applica la
    soglia, mentre qui servono 50 candidati e tutti i punteggi. Gli errori non diventano un campo
    `errore`: si propagano, e main si ferma dicendo in quale caso.
    """
    return [(r["id"], r["punteggio"]) for r in search._cerca(query, titolo, allegato, n)]


def ricerca_reranker(query: str, titolo: str | None, allegato: str | None, n: int) -> list[tuple[str, float]]:
    """Gli stessi `n` candidati di ricerca_base, riordinati dal reranker: [(id, voto), ...] dal voto più alto.

    Usa search._riordina, la STESSA funzione di cerca_normativa: si misura quello che riceverebbe l'agente.
    Niente soglia, come base: il reranker riordina tutti gli `n` candidati, così le posizioni 1-50 delle due
    misure sono confrontabili (stessi criteri, regola 2 del confronto).
    Limite (design del reranker, §6.4): in cerca_normativa i candidati con coseno sotto la soglia vengono tolti
    PRIMA del riordino. Un atteso con coseno sotto soglia che qui il reranker porta in alto non arriverebbe
    all'agente.
    """
    riordinati = search._riordina(query, search._cerca(query, titolo, allegato, n))
    return [(r["id"], r["punteggio"]) for r in riordinati]


def ricerca_riscrittura(query: str, titolo: str | None, allegato: str | None, n: int) -> list[tuple[str, float]]:
    """La domanda più le query riscritte dal modello, `n` candidati per query, fusi con la RRF: i primi `n`.

    Usa riscrittura.riscrivi, search._cerca_piu e search._fondi_rrf, le STESSE funzioni di cerca_normativa.
    Due differenze volute:
    - NESSUN ripiego: se la riscrittura non riesce l'errore si propaga e _cerca_o_fermati ferma la misura.
      Ripiegare sulla sola domanda vorrebbe dire misurare la ricerca di oggi chiamandola "riscrittura".
    - niente soglia, come base e reranker: le posizioni 1-50 restano confrontabili tra le misure.
    Se il modello non dà query nuove resta una lista sola: niente fusione, i punteggi restano coseni (come
    in cerca_normativa).
    """
    tutte = [query, *riscrittura.riscrivi(query)]  # la domanda originale sempre per prima
    liste = search._cerca_piu(tutte, titolo, allegato, n)
    risultati = search._fondi_rrf(liste) if len(liste) > 1 else liste[0]
    return [(r["id"], r["punteggio"]) for r in risultati[:n]]


def ricerca_doppie(query: str, titolo: str | None, allegato: str | None, n: int) -> list[tuple[str, float]]:
    """Domanda doppia: una ricerca per parte (`n` candidati ciascuna) e gli `n` risultati scelti a turno.

    Usa divisione.dividi, search._cerca_piu e search._scegli_a_turno, le STESSE funzioni di cerca_normativa.
    I risultati restano NELL'ORDINE DEI TURNI (cerca_normativa li riordina per punteggio solo dopo aver scelto i
    suoi k): così i primi k di questa lista sono esattamente i frammenti che l'agente riceverebbe, e "un atteso
    tra i primi 3" vuol dire "l'agente lo vede con k=3". Domanda singola: la ricerca di oggi (ricerca_base).
    Come per la riscrittura, NESSUN ripiego: se la divisione non riesce l'errore si propaga e la misura si
    ferma (ripiegare vorrebbe dire misurare "base" chiamandola "doppie").
    Niente soglia, come le altre etichette (posizioni 1-50 confrontabili). Limite: in cerca_normativa una parte
    con tutti i coseni sotto la soglia lascia i suoi turni alle altre, qui no; la misura è quindi prudente.
    """
    parti = divisione.dividi(query)
    if not parti:
        return ricerca_base(query, titolo, allegato, n)
    scelti = search._scegli_a_turno(search._cerca_piu(parti, titolo, allegato, n), n)
    return [(r["id"], r["punteggio"]) for r in scelti]


# Etichetta → ricerca da misurare. "base" deve restare, così la misura di oggi si può rifare uguale anche
# dopo (regola 1 del confronto); "reranker" è la misura della fase 4; "riscrittura" l'esperimento della
# lezione 8 (design 2026-12-15); "doppie" la divisione delle domande doppie (design 2026-12-15).
RICERCHE: dict[str, Ricerca] = {
    "base": ricerca_base, "reranker": ricerca_reranker, "riscrittura": ricerca_riscrittura,
    "doppie": ricerca_doppie,
}

# Etichetta → che cosa è il "punteggio" nel file dei risultati: coseni, voti e RRF non sono la stessa scala,
# e chi legge un file deve saperlo (anti-obiettivo del design del reranker: non mescolarli).
PUNTEGGI: dict[str, str] = {
    "base": "coseno",
    "reranker": "voto del reranker (sigmoide)",
    "riscrittura": "RRF normalizzato (domanda + query riscritte)",
    "doppie": "coseno (una ricerca per parte, scelta a turno)",
}

# Le etichette i cui punteggi sono coseni: per loro la sezione della soglia conta i casi scartati (_righe_soglia).
ETICHETTE_COSENO: frozenset[str] = frozenset({"base", "doppie"})


def controlla_servizi(etichetta: str) -> dict[str, str]:
    """Controlla variabili e collezione prima di misurare; restituisce le righe per l'intestazione.

    La collezione deve essere COMPLETA (stessi frammenti e stessi metadati dell'ingestion: modello e versione
    del testo): su una collezione parziale le posizioni non varrebbero nulla. LM Studio e il reranker non si
    chiamano qui: se sono spenti, si ferma la ricerca di riscaldamento, con il suo messaggio.
    Con `etichetta` "reranker" serve anche RERANK_BASE_URL; con "base" non si legge (base non dipende dal
    reranker). Con "riscrittura" servono RISCRITTURA_BASE_URL e RISCRITTURA_MODEL: senza, la riscrittura è
    spenta e si misurerebbe la ricerca di oggi con un altro nome. Con "doppie", per lo stesso motivo, servono
    LLM_BASE_URL e LLM_MODEL e RETRIEVAL_DIVIDI_DOMANDE non a "0". In caso di problema SystemExit("Errore: ..."),
    come index.py.
    """
    try:
        url = variabile_obbligatoria("QDRANT_URL")
        nome = variabile_obbligatoria("QDRANT_COLLECTION")
        # La usa la ricerca: meglio fermarsi subito se manca. Va anche nell'intestazione: su Windows
        # "localhost" costa ~2 s per ricerca in più di "127.0.0.1" (IPv6 provato per primo), quindi i
        # tempi di due misure si confrontano solo con lo stesso indirizzo.
        embedding_url = variabile_obbligatoria("EMBEDDING_BASE_URL")
        modello = variabile_obbligatoria("EMBEDDING_MODEL")
        # Stesso motivo per l'indirizzo del reranker (anche i suoi tempi dipendono da localhost/127.0.0.1).
        reranker = (
            {"rerank_base_url": variabile_obbligatoria("RERANK_BASE_URL")} if etichetta == "reranker" else {}
        )
        # Indirizzo (tempi, come sopra) e modello (le query riscritte dipendono dal modello).
        riscrittura_righe = (
            {
                "riscrittura_base_url": variabile_obbligatoria("RISCRITTURA_BASE_URL"),
                "riscrittura_model": variabile_obbligatoria("RISCRITTURA_MODEL"),
            }
            if etichetta == "riscrittura" else {}
        )
        # Con "doppie" le variabili dell'agente (indirizzo per i tempi, modello perché le parti dipendono dal
        # modello) e l'interruttore non a "0": a divisione spenta si misurerebbe "base" con un altro nome.
        doppie_righe = (
            {
                "llm_base_url": variabile_obbligatoria("LLM_BASE_URL"),
                "llm_model": variabile_obbligatoria("LLM_MODEL"),
            }
            if etichetta == "doppie" else {}
        )
        if etichetta == "doppie" and not divisione.divisione_attiva():
            raise ErroreConfigurazione("RETRIEVAL_DIVIDI_DOMANDE vale \"0\": la divisione è spenta.")
    except ErroreConfigurazione as e:
        raise SystemExit(f"Errore: {e}") from e

    decreto = leggi_decreto(PERCORSO_PREDEFINITO)
    attesi = len(crea_frammenti(decreto))
    # check_compatibility=False: niente richiesta di versione in più (come search.py).
    client = QdrantClient(url=url, check_compatibility=False)
    try:
        completa = collezione_completa(client, nome, attesi, metadati_collezione(modello, decreto.versione))
    except (ResponseHandlingException, UnexpectedResponse) as e:
        raise SystemExit(f"Errore: Qdrant non raggiungibile ({url}): {e}") from e
    if not completa:
        raise SystemExit(
            f"Errore: la collezione {nome} non è completa (servono {attesi} punti con modello {modello} e "
            f"versione {decreto.versione}): rilanciare l'ingestion (python -m retrieval.ingest.index)."
        )
    return {
        "modello": modello, "versione": decreto.versione, "collezione": nome, "punti": str(attesi),
        "embedding_base_url": embedding_url, "qdrant_url": url, **reranker, **riscrittura_righe, **doppie_righe,
    }


# Cosa conta come "codice della ricerca" per il segno -modificato. ":(top)" fa partire i percorsi dalla
# radice della repo (git gira in retrieval/valutazione: "retrieval" da solo vorrebbe dire
# retrieval/valutazione/retrieval). Esclusi i risultati (nella fase 4 la misura "reranker" parte con il file
# "base" del giorno non ancora committato) e i documenti (l'HANDOFF cambia durante la sessione).
_CODICE_DELLA_RICERCA: tuple[str, ...] = (
    ":(top)retrieval",
    ":(top,exclude)retrieval/valutazione/risultati",
    ":(top,exclude)retrieval/docs",
)


def _commit(cartella: Path = Path(__file__).parent) -> str:
    """Commit corrente (git rev-parse --short HEAD), per sapere quale codice ha prodotto la misura.

    Con "-modificato" in fondo se il codice della ricerca ha modifiche non committate o file nuovi non
    ancora aggiunti: la misura allora non viene esattamente da quel commit. `cartella` serve ai test.
    """
    def git(*argomenti: str) -> str:
        return subprocess.run(
            ["git", *argomenti], capture_output=True, text=True, check=True, cwd=cartella,
        ).stdout.strip()

    try:
        commit = git("rev-parse", "--short", "HEAD")
        # --porcelain: una riga per file cambiato, compresi i nuovi non tracciati ("??"); vuoto = pulito.
        modifiche = git("status", "--porcelain", "--", *_CODICE_DELLA_RICERCA)
    except (OSError, subprocess.CalledProcessError):
        return "sconosciuto"  # git assente o non è una repo: la misura vale lo stesso
    return f"{commit}-modificato" if modifiche else commit


def _cerca_o_fermati(caso: Caso, ricerca: Ricerca, riscaldamento: bool = False) -> Misura:
    """misura_caso, ma un errore della ricerca ferma tutto dicendo dove (niente misure a metà).

    Con `riscaldamento=True` il messaggio dice "(riscaldamento)": quella ricerca usa la domanda del primo
    caso ma non è il caso, e dire "caso D01-u" farebbe cercare il problema nel posto sbagliato.
    """
    try:
        return misura_caso(caso, ricerca)
    except Exception as e:  # noqa: BLE001 - qualunque errore: la misura non sarebbe completa
        dove = "riscaldamento" if riscaldamento else f"caso {caso.codice}"
        # str(e) e non e: un'eccezione è sempre "vera", anche senza messaggio; la stringa vuota no.
        raise SystemExit(f"Errore durante la ricerca ({dove}): {str(e) or type(e).__name__}") from e


# Il suffisso finisce nel nome del file: solo minuscole, cifre e trattini interni (niente "../", spazi, "_"), la
# stessa regola di --nome di query_reali.py (ripetuta qui: query_reali importa valuta, non il contrario).
_SUFFISSO_VALIDO = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


def suffisso_valido(valore: str) -> str:
    """Tipo argparse per --suffisso: un valore non valido ferma il comando con un messaggio (SystemExit)."""
    if not _SUFFISSO_VALIDO.fullmatch(valore):
        raise argparse.ArgumentTypeError(
            f"{valore!r} non valido: solo lettere minuscole, cifre e trattini (es. regola)"
        )
    return valore


def con_suffisso(nome: str, suffisso: str | None) -> str:
    """`nome` o `nome-suffisso`: serve a rifare una misura lo stesso giorno senza sovrascrivere la prima."""
    return f"{nome}-{suffisso}" if suffisso else nome


def main(argv: list[str] | None = None, cartella: Path = CARTELLA_RISULTATI, oggi: date | None = None) -> Path:
    """Misura la ricerca scelta da --etichetta su tutti i CASI e scrive il file dei risultati.

    `argv`, `cartella` e `oggi` servono ai test (None = riga di comando, cartella vera, data di oggi).
    Restituisce il percorso del file scritto.
    """
    parser = argparse.ArgumentParser(description="Valutazione della ricerca sui casi fissi (design §6-§7).")
    parser.add_argument("--etichetta", required=True, choices=RICERCHE, help="quale ricerca misurare")
    parser.add_argument("--suffisso", type=suffisso_valido, default=None,
                        help="aggiunto al nome del file, per rifare una misura lo stesso giorno (es. regola)")
    argomenti = parser.parse_args(argv)
    etichetta = argomenti.etichetta
    ricerca = RICERCHE[etichetta]
    # Letto SUBITO (dalla revisione finale): un'etichetta senza tipo di punteggio ferma tutto qui, non dopo
    # tutte le ricerche (minuti con il reranker) perdendo la misura.
    punteggio = PUNTEGGI[etichetta]
    oggi = oggi or date.today()

    servizi = controlla_servizi(etichetta)
    percorso = cartella / f"{oggi.isoformat()}-{con_suffisso(etichetta, argomenti.suffisso)}.md"
    if percorso.exists():  # PRIMA di qualunque ricerca: regola 4, mai sovrascrivere una misura
        raise SystemExit(f"Errore: {percorso} esiste già: le misure non si sovrascrivono (regola 4 del design).")

    # Riscaldamento: il primo embedding di LM Studio può essere lento (modello che "si sveglia");
    # questa ricerca non entra nei tempi né nei risultati.
    _cerca_o_fermati(CASI[0], ricerca, riscaldamento=True)
    misure = [_cerca_o_fermati(caso, ricerca) for caso in CASI]

    intestazione = {
        "data": oggi.isoformat(),
        "commit": _commit(),
        "etichetta": etichetta,
        "punteggio": punteggio,
        **servizi,
        "soglia": f"{search._soglia():.2f}",
        "candidati": str(CANDIDATI),
    }
    # Solo in "base" e "doppie" i punteggi sono coseni; reranker (voti) e riscrittura (RRF) hanno la sezione neutra.
    testo = tabella_markdown(
        intestazione, misure, search._soglia(), voti_reranker=etichetta not in ETICHETTE_COSENO
    )
    cartella.mkdir(parents=True, exist_ok=True)
    # "x": crea il file e fallisce se esiste già (seconda protezione, se due misure partono insieme).
    # newline="\n": su Windows niente CRLF nel file versionato.
    with open(percorso, "x", encoding="utf-8", newline="\n") as f:
        f.write(testo)
    sys.stdout.reconfigure(encoding="utf-8")  # console di Windows: "—", "°", "sì"
    print(testo)
    print(f"Scritto {percorso}")
    return percorso


if __name__ == "__main__":
    main()

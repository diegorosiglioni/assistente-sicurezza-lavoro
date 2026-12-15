"""Misura delle domande doppie: copertura delle 12 domande di CASI_DOPPI e giudizi del modello sulle singole.

Design: retrieval/docs/2026-12-15-domande-doppie-design.md, "Misura e criterio" (fissato PRIMA della misura).

- ``--etichetta base|doppie``: per ogni domanda doppia, la posizione del primo atteso di OGNI parte tra i 50
  risultati della ricerca scelta (le stesse ricerche di valuta.py: "base" è quella di oggi, "doppie" una
  ricerca per parte con scelta a turno). Una domanda è **coperta** se ogni parte ha un atteso tra i primi 3 (il k
  dell'agente); si riporta anche entro 5. Criterio 1 del design: "doppie" almeno +2 coperte rispetto a "base".
- ``--giudizi``: per ogni domanda singola in forma utente (casi coperti di CASI e CASI_ESTESI) le parti date dal
  modello; conta quante singole giudica doppie (informazione, non criterio) e quanto costa una chiamata.

Riusa posizione, _commit, controlla_servizi, RICERCHE e PUNTEGGI di valuta.py (stesse regole: casi fissi, un file
per misura mai sovrascritto, un errore ferma la misura dicendo il caso).

    python -m retrieval.valutazione.doppie --etichetta base
    python -m retrieval.valutazione.doppie --etichetta doppie
    python -m retrieval.valutazione.doppie --giudizi
"""

import argparse
import os
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from statistics import mean

from retrieval import divisione
from retrieval.valutazione import valuta
from retrieval.valutazione.casi import CASI, CASI_DOPPI, CASI_ESTESI, Caso, CasoDoppio
from retrieval.valutazione.valuta import CANDIDATI, Ricerca, posizione

# Il k dell'agente (copertura del criterio) e il k predefinito del contratto (riportato accanto).
K_AGENTE: int = 3
K_CONTRATTO: int = 5

# Solo queste due: il criterio confronta la ricerca di oggi con la divisione (reranker e riscrittura spenti).
ETICHETTE: tuple[str, ...] = ("base", "doppie")


def copertura(posizioni: list[int | None] | tuple[int | None, ...], k: int) -> bool:
    """True se OGNI parte ha un atteso entro i primi `k` risultati (posizione non None e al massimo k)."""
    return all(p is not None and p <= k for p in posizioni)


@dataclass(frozen=True)
class MisuraDoppia:
    """Una domanda doppia misurata: per ogni parte dove sta il suo primo atteso, e il tempo della ricerca."""

    codice: str
    posizioni: tuple[int | None, ...]  # una per parte, nell'ordine di CasoDoppio.parti; None = non tra i 50
    secondi: float  # con "doppie" comprende la chiamata al modello che divide


def misura_doppio(
    caso: CasoDoppio, ricerca: Ricerca, orologio: Callable[[], float] = time.perf_counter
) -> MisuraDoppia:
    """Cerca la domanda intera (senza filtri, CANDIDATI risultati) e trova la posizione degli attesi di ogni parte.

    È la domanda INTERA che si cerca: dividerla tocca alla ricerca ("doppie"), come in cerca_normativa.
    `orologio` è un parametro perché i test passano un orologio finto (come misura_caso di valuta.py).
    """
    inizio = orologio()
    risultati = ricerca(caso.domanda, None, None, CANDIDATI)
    secondi = orologio() - inizio
    return MisuraDoppia(
        codice=caso.codice,
        posizioni=tuple(posizione(risultati, attesi) for attesi in caso.parti),
        secondi=secondi,
    )


# --- Tabelle ------------------------------------------------------------------------------------------


def _si_no(valore: bool) -> str:
    return "sì" if valore else "no"


def _intestazione(titolo: str, intestazione: dict[str, str]) -> list[str]:
    return [f"# {titolo}", ""] + [f"- **{chiave}**: {valore}" for chiave, valore in intestazione.items()]


def _righe_tempi(secondi: list[float], cosa: str) -> list[str]:
    if not secondi:
        return [f"- {cosa}: nessuna misura"]
    return [f"- {cosa}: medio {mean(secondi):.1f} s, massimo {max(secondi):.1f} s"]


def tabella_copertura(intestazione: dict[str, str], misure: list[MisuraDoppia]) -> str:
    """Il documento della copertura: intestazione, una riga per domanda doppia, totali e tempi."""
    righe = _intestazione("Copertura delle domande doppie", intestazione)
    righe += [
        "",
        "## Domande doppie",
        "",
        f"| Codice | Posizioni per parte | Coperta entro {K_AGENTE} | Coperta entro {K_CONTRATTO} | s |",
        "|---|---|---|---|---|",
    ]
    for m in misure:
        posizioni = ", ".join(str(p) if p is not None else "—" for p in m.posizioni)
        righe.append(
            f"| {m.codice} | {posizioni} | {_si_no(copertura(m.posizioni, K_AGENTE))} "
            f"| {_si_no(copertura(m.posizioni, K_CONTRATTO))} | {m.secondi:.1f} |"
        )
    entro_agente = sum(copertura(m.posizioni, K_AGENTE) for m in misure)
    entro_contratto = sum(copertura(m.posizioni, K_CONTRATTO) for m in misure)
    righe += [
        "",
        "## Riepilogo",
        "",
        f"- coperte entro {K_AGENTE}: {entro_agente} su {len(misure)}, "
        f"entro {K_CONTRATTO}: {entro_contratto} su {len(misure)}",
        *_righe_tempi([m.secondi for m in misure], "secondi per domanda"),
        "",
    ]
    return "\n".join(righe)


def tabella_giudizi(intestazione: dict[str, str], giudizi: list[tuple[Caso, list[str], float]]) -> str:
    """Il documento dei giudizi: per ogni domanda singola le parti date dal modello ("—" = singola)."""
    righe = _intestazione("Giudizi del modello sulle domande singole", intestazione)
    righe += ["", "## Domande singole", "", "| Codice | Domanda | Parti | s |", "|---|---|---|---|"]
    for caso, parti, secondi in giudizi:
        righe.append(f"| {caso.codice} | {caso.domanda} | {' / '.join(parti) or '—'} | {secondi:.1f} |")
    doppie = sum(1 for _caso, parti, _secondi in giudizi if parti)
    righe += [
        "",
        "## Riepilogo",
        "",
        f"- singole giudicate doppie: {doppie} su {len(giudizi)}",
        *_righe_tempi([s for _caso, _parti, s in giudizi], "secondi per chiamata"),
        "",
    ]
    return "\n".join(righe)


# --- Il comando --------------------------------------------------------------------------------------


def _fermati(dove: str, e: Exception) -> SystemExit:
    """Il SystemExit che ferma la misura dicendo dove (come _cerca_o_fermati di valuta.py)."""
    return SystemExit(f"Errore durante la misura ({dove}): {str(e) or type(e).__name__}")


def _misura_copertura(etichetta: str, inizio: dict[str, str]) -> str:
    """Misura la copertura con la ricerca `etichetta`; restituisce il testo del file (`inizio`: data e commit)."""
    ricerca = valuta.RICERCHE[etichetta]
    punteggio = valuta.PUNTEGGI[etichetta]
    servizi = valuta.controlla_servizi(etichetta)

    def misura_o_fermati(caso: CasoDoppio, dove: str) -> MisuraDoppia:
        try:
            return misura_doppio(caso, ricerca)
        except Exception as e:  # noqa: BLE001 - qualunque errore: la misura non sarebbe completa
            raise _fermati(dove, e) from e

    # Riscaldamento (il primo embedding e la prima chiamata al modello possono essere lenti): non entra.
    misura_o_fermati(CASI_DOPPI[0], "riscaldamento")
    misure = [misura_o_fermati(caso, f"caso {caso.codice}") for caso in CASI_DOPPI]
    intestazione = {**inizio, "etichetta": etichetta, "punteggio": punteggio, **servizi, "candidati": str(CANDIDATI)}
    return tabella_copertura(intestazione, misure)


def _singole() -> list[Caso]:
    """Le domande singole giudicate da --giudizi: i casi coperti in forma utente, fissi ed estesi."""
    return [c for c in CASI + CASI_ESTESI if c.tipo == "coperta" and c.forma == "utente"]


def _misura_giudizi(inizio: dict[str, str]) -> str:
    """Chiede al modello di dividere ogni domanda singola; restituisce il testo del file.

    Nessun ripiego: un errore del modello ferma la misura dicendo il caso.
    """
    if not divisione.divisione_attiva():
        raise SystemExit(
            "Errore: divisione spenta: servono LLM_BASE_URL e LLM_MODEL (e RETRIEVAL_DIVIDI_DOMANDE non a \"0\")."
        )
    singole = _singole()

    def dividi_o_fermati(caso: Caso, dove: str) -> tuple[list[str], float]:
        inizio = time.perf_counter()
        try:
            parti = divisione.dividi(caso.domanda)
        except Exception as e:  # noqa: BLE001
            raise _fermati(dove, e) from e
        return parti, time.perf_counter() - inizio

    dividi_o_fermati(singole[0], "riscaldamento")
    giudizi = [(caso, *dividi_o_fermati(caso, f"caso {caso.codice}")) for caso in singole]
    # Indirizzo (tempi) e modello (i giudizi dipendono dal modello), come controlla_servizi per "doppie".
    intestazione = {**inizio, "llm_base_url": os.environ["LLM_BASE_URL"], "llm_model": os.environ["LLM_MODEL"]}
    return tabella_giudizi(intestazione, giudizi)


def main(argv: list[str] | None = None, cartella: Path = valuta.CARTELLA_RISULTATI, oggi: date | None = None) -> Path:
    """Scrive il file della misura scelta e ne restituisce il percorso.

    `argv`, `cartella` e `oggi` servono ai test (None = riga di comando, cartella vera, data di oggi).
    """
    parser = argparse.ArgumentParser(description="Misura delle domande doppie (design del 2026-12-15).")
    scelta = parser.add_mutually_exclusive_group(required=True)
    scelta.add_argument("--etichetta", choices=ETICHETTE, help="copertura delle 12 domande doppie con questa ricerca")
    scelta.add_argument("--giudizi", action="store_true", help="quante domande singole il modello giudica doppie")
    argomenti = parser.parse_args(argv)
    oggi = oggi or date.today()

    nome = "giudizi-singole" if argomenti.giudizi else f"copertura-{argomenti.etichetta}"
    percorso = cartella / f"{oggi.isoformat()}-{nome}.md"
    if percorso.exists():  # PRIMA di qualunque ricerca o chiamata: una misura non si sovrascrive
        raise SystemExit(f"Errore: {percorso} esiste già: le misure non si sovrascrivono (regola 4 del design).")

    # Data e commit in cima all'intestazione, come in valuta.py.
    inizio = {"data": oggi.isoformat(), "commit": valuta._commit()}
    testo = _misura_giudizi(inizio) if argomenti.giudizi else _misura_copertura(argomenti.etichetta, inizio)

    cartella.mkdir(parents=True, exist_ok=True)
    # "x": fallisce se il file esiste già (seconda protezione); newline="\n": niente CRLF nel file versionato.
    with open(percorso, "x", encoding="utf-8", newline="\n") as f:
        f.write(testo)
    sys.stdout.reconfigure(encoding="utf-8")  # console di Windows: "—", "sì"
    print(testo)
    print(f"Scritto {percorso}")
    return percorso


if __name__ == "__main__":
    main()

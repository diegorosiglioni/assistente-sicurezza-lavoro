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

Regola sulle parti incomplete (design retrieval/docs/2026-12-15-domande-doppie-regola-design.md):

- ``--gruppo nuove``: le domande congelate in quel design. Con ``--etichetta`` la copertura delle 8 doppie
  (P01-P08) e, con la stessa ricerca, la posizione dell'atteso delle 15 singole (S01-S15: nei primi 5, MRR); con
  ``--giudizi`` le 15 singole. È la misura che decide (criterio 1 del design della regola).
- ``--suffisso``: per rifare lo stesso giorno una misura del gruppo vecchio (con la regola) senza sovrascrivere.

    python -m retrieval.valutazione.doppie --gruppo nuove --etichetta base
    python -m retrieval.valutazione.doppie --gruppo nuove --etichetta doppie
    python -m retrieval.valutazione.doppie --gruppo nuove --giudizi
    python -m retrieval.valutazione.doppie --etichetta doppie --suffisso regola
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
from retrieval.valutazione.casi import (
    CASI,
    CASI_DOPPI,
    CASI_DOPPI_NUOVI,
    CASI_ESTESI,
    CASI_SINGOLI_NUOVI,
    Caso,
    CasoDoppio,
)
from retrieval.valutazione.valuta import CANDIDATI, Ricerca, posizione

# Il k dell'agente (copertura del criterio) e il k predefinito del contratto (riportato accanto).
K_AGENTE: int = 3
K_CONTRATTO: int = 5

# Solo queste due: il criterio confronta la ricerca di oggi con la divisione (reranker e riscrittura spenti).
ETICHETTE: tuple[str, ...] = ("base", "doppie")
# "vecchie": le domande del design di partenza; "nuove": quelle congelate nel design della regola sulle parti
# incomplete (2026-12-15-domande-doppie-regola-design.md), che decidono la misura della regola.
GRUPPI: tuple[str, ...] = ("vecchie", "nuove")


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


def righe_singole(misure: list[valuta.Misura]) -> list[str]:
    """La sezione delle singole nuove: posizione dell'atteso, riepilogo (nei primi 5, MRR) e tempi.

    Niente righe sulla soglia di valuta.py: tra le nuove non ci sono domande non coperte o fuori tema.
    """
    righe = ["", "## Domande singole nuove", "", f"| Codice | Posizione | Nei primi {K_CONTRATTO} | s |",
             "|---|---|---|---|"]
    for m in misure:
        dentro = m.posizione is not None and m.posizione <= K_CONTRATTO
        righe.append(f"| {m.caso.codice} | {m.posizione or '—'} | {_si_no(dentro)} | {m.millisecondi / 1000:.1f} |")
    r = valuta.riepilogo_forma(misure, "utente")
    righe += [
        "",
        f"- atteso al 1° posto: {r.al_primo}, nei primi {K_CONTRATTO}: {r.nei_5}, nei primi {CANDIDATI}: "
        f"{r.nei_50} (su {r.totale})",
        f"- MRR: {r.mrr:.3f}",
        *_righe_tempi([m.millisecondi / 1000 for m in misure], "secondi per domanda singola"),
        "",
    ]
    return righe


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


def _misura_copertura(etichetta: str, inizio: dict[str, str], gruppo: str) -> str:
    """Misura la copertura con la ricerca `etichetta`; restituisce il testo del file (`inizio`: data e commit).

    Gruppo "vecchie": le 12 doppie di CASI_DOPPI. Gruppo "nuove": le 8 doppie di CASI_DOPPI_NUOVI e, con la stessa
    ricerca, le 15 singole di CASI_SINGOLI_NUOVI (posizione del loro atteso, come valuta.py).
    """
    ricerca = valuta.RICERCHE[etichetta]
    punteggio = valuta.PUNTEGGI[etichetta]
    servizi = valuta.controlla_servizi(etichetta)
    doppie = CASI_DOPPI_NUOVI if gruppo == "nuove" else CASI_DOPPI
    singole = CASI_SINGOLI_NUOVI if gruppo == "nuove" else []

    def misura_o_fermati(caso: CasoDoppio, dove: str) -> MisuraDoppia:
        try:
            return misura_doppio(caso, ricerca)
        except Exception as e:  # noqa: BLE001 - qualunque errore: la misura non sarebbe completa
            raise _fermati(dove, e) from e

    def misura_singola_o_fermati(caso: Caso) -> valuta.Misura:
        try:
            return valuta.misura_caso(caso, ricerca)
        except Exception as e:  # noqa: BLE001
            raise _fermati(f"caso {caso.codice}", e) from e

    # Riscaldamento (il primo embedding e la prima chiamata al modello possono essere lenti): non entra.
    misura_o_fermati(doppie[0], "riscaldamento")
    misure = [misura_o_fermati(caso, f"caso {caso.codice}") for caso in doppie]
    misure_singole = [misura_singola_o_fermati(caso) for caso in singole]
    intestazione = {
        **inizio, "gruppo": gruppo, "etichetta": etichetta, "punteggio": punteggio, **servizi,
        "candidati": str(CANDIDATI),
    }
    testo = tabella_copertura(intestazione, misure)
    return testo + "\n".join(righe_singole(misure_singole)) if singole else testo


def _singole(gruppo: str) -> list[Caso]:
    """Le domande singole giudicate da --giudizi: "vecchie" i casi coperti in forma utente, fissi ed estesi;
    "nuove" le 15 di CASI_SINGOLI_NUOVI."""
    if gruppo == "nuove":
        return CASI_SINGOLI_NUOVI
    return [c for c in CASI + CASI_ESTESI if c.tipo == "coperta" and c.forma == "utente"]


def _misura_giudizi(inizio: dict[str, str], gruppo: str) -> str:
    """Chiede al modello di dividere ogni domanda singola; restituisce il testo del file.

    Nessun ripiego: un errore del modello ferma la misura dicendo il caso.
    """
    if not divisione.divisione_attiva():
        raise SystemExit(
            "Errore: divisione spenta: servono LLM_BASE_URL e LLM_MODEL (e RETRIEVAL_DIVIDI_DOMANDE non a \"0\")."
        )
    singole = _singole(gruppo)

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
    parser.add_argument("--gruppo", choices=GRUPPI, default="vecchie",
                        help="vecchie: M01-M12 e le 42 singole; "
                             "nuove: P01-P08 e S01-S15 (regola sulle parti incomplete)")
    parser.add_argument("--suffisso", type=valuta.suffisso_valido, default=None,
                        help="aggiunto al nome del file, per rifare una misura lo stesso giorno (es. regola)")
    argomenti = parser.parse_args(argv)
    oggi = oggi or date.today()

    # "-nuove" nel nome del file per il gruppo nuovo: i file del gruppo vecchio mantengono i nomi di prima.
    if argomenti.giudizi:
        nome = "giudizi-nuove" if argomenti.gruppo == "nuove" else "giudizi-singole"
    else:
        nome = f"copertura-{'nuove-' if argomenti.gruppo == 'nuove' else ''}{argomenti.etichetta}"
    percorso = cartella / f"{oggi.isoformat()}-{valuta.con_suffisso(nome, argomenti.suffisso)}.md"
    if percorso.exists():  # PRIMA di qualunque ricerca o chiamata: una misura non si sovrascrive
        raise SystemExit(f"Errore: {percorso} esiste già: le misure non si sovrascrivono (regola 4 del design).")

    # Data e commit in cima all'intestazione, come in valuta.py.
    inizio = {"data": oggi.isoformat(), "commit": valuta._commit()}
    if argomenti.giudizi:
        testo = _misura_giudizi(inizio, argomenti.gruppo)
    else:
        testo = _misura_copertura(argomenti.etichetta, inizio, argomenti.gruppo)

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

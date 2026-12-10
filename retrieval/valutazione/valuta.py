"""Misura della ricerca sui casi fissi di casi.py: posizione dell'atteso, riepilogo, tabella Markdown.

Design: retrieval/docs/2026-12-09-valutazione-ricerca-design.md. Le REGOLE FISSE DEL CONFRONTO sono nel §3
(casi scritti prima delle misure e mai ritoccati, stessi criteri, un file per misura); le misure nel §6.2.

La funzione di ricerca è un PARAMETRO (tipo `Ricerca`): oggi è la ricerca vera di search.py, nella fase 4
sarà quella con il reranker, senza cambiare niente qui. Le funzioni di questo modulo sono "pure" (niente
servizi, niente file): i test le provano con ricerche e orologi finti.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass
from statistics import mean

from retrieval.valutazione.casi import Caso

# (query, titolo, allegato, n) -> [(id, punteggio), ...] dal punteggio più alto.
Ricerca = Callable[[str, str | None, str | None, int], list[tuple[str, float]]]

# Candidati chiesti a ogni ricerca (design §6.2): più dei 20 del contratto, per vedere anche gli attesi
# finiti in basso; la soglia non si applica (si valuta dopo, sui punteggi massimi).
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
    """Il risultato di un caso: dove sta l'atteso, il punteggio più alto, il primo id, il tempo."""

    caso: Caso
    posizione: int | None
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
    return Misura(
        caso=caso,
        posizione=posizione(risultati, caso.attesi),
        punteggio_max=risultati[0][1] if risultati else 0.0,  # i risultati arrivano già ordinati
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
        f"| {m.caso.codice} | {m.caso.tipo} | {m.caso.forma} | {pos} | {nei_5} | {m.punteggio_max:.2f} "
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


def tabella_markdown(intestazione: dict[str, str], misure: list[Misura], soglia: float) -> str:
    """Il documento dei risultati: intestazione, una riga per caso, riepilogo per forma, soglia e tempi.

    `soglia` è quella di search.py al momento della misura: si conta quanti casi scarterebbe, per tipo.
    """
    righe = ["# Valutazione della ricerca", ""]
    righe += [f"- **{chiave}**: {valore}" for chiave, valore in intestazione.items()]
    righe += [
        "",
        "## Casi",
        "",
        "| Codice | Tipo | Forma | Posizione | Nei primi 5 | Punteggio max | Primo risultato | ms |",
        "|---|---|---|---|---|---|---|---|",
    ]
    righe += [_riga_caso(m) for m in misure]
    righe += ["", "## Riepilogo"]
    for forma in FORME:
        righe += ["", f"### Forma {forma}", ""] + _righe_riepilogo(riepilogo_forma(misure, forma))

    scartati = {tipo: sum(1 for m in misure if m.caso.tipo == tipo and m.punteggio_max < soglia) for tipo in TIPI}
    millisecondi = [m.millisecondi for m in misure]
    righe += [
        "",
        f"### Soglia attuale ({soglia:.2f})",
        "",
        "- casi scartati (punteggio massimo sotto la soglia): "
        + ", ".join(f"{tipo} {n}" for tipo, n in scartati.items()),
        "",
        "### Tempi",
        "",
        f"- per ricerca: medio {mean(millisecondi):.0f} ms, massimo {max(millisecondi):.0f} ms"
        if millisecondi else "- per ricerca: nessuna misura",
        "",
    ]
    return "\n".join(righe)

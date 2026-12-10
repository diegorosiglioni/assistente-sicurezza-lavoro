"""Test delle misure della valutazione (retrieval/valutazione/valuta.py), senza servizi.

Ricerche e orologi sono finti, con valori scritti a mano: così si controllano posizione, riepilogo e tabella
senza Qdrant né LM Studio (la misura vera è un comando lanciato a mano, design §8).
"""

import pytest

from retrieval.valutazione.casi import Caso
from retrieval.valutazione.valuta import (
    CANDIDATI,
    Misura,
    e_atteso,
    misura_caso,
    posizione,
    riepilogo_forma,
    tabella_markdown,
)


def _coperto(codice: str, forma: str = "utente") -> Caso:
    return Caso(codice, "coperta", forma, f"domanda {codice}", attesi=("art17",))


def _estraneo(codice: str, tipo: str = "fuori_tema") -> Caso:
    return Caso(codice, tipo, "utente", f"domanda {codice}")


def _misura(caso: Caso, pos: int | None, massimo: float, millisecondi: float = 100.0) -> Misura:
    return Misura(caso=caso, posizione=pos, punteggio_max=massimo, primo="art1", millisecondi=millisecondi)


# --- e_atteso e posizione --------------------------------------------------------------------


def test_e_atteso():
    assert e_atteso("art28_c2", ("art28_c2",))  # uguale al prefisso
    assert e_atteso("art28_c2_a", ("art28_c2",))  # una lettera del comma atteso
    assert not e_atteso("art28_c20", ("art28_c2",))  # un altro comma che comincia con le stesse cifre
    assert not e_atteso("art73_c4", ("art7",))  # un altro articolo
    assert e_atteso("allIV_p3", ("allIV",))  # un blocco dell'allegato atteso


def test_posizione():
    risultati = [(f"art{n}", 0.5) for n in range(1, 11)]  # art1 ... art10
    assert posizione(risultati, ("art1",)) == 1
    assert posizione(risultati, ("art7",)) == 7
    assert posizione(risultati, ("art99",)) is None  # assente
    assert posizione(risultati, ()) is None  # caso non coperto: nessun atteso
    assert posizione(risultati, ("art9", "art4")) == 4  # più attesi: il primo che compare


# --- misura_caso ------------------------------------------------------------------------------


def test_misura_caso():
    ricevuti = []

    def ricerca(query, titolo, allegato, n):
        ricevuti.append((query, titolo, allegato, n))
        return [("art17", 0.71), ("art18_c1_a", 0.65)]

    tempi = iter([10.0, 10.25])  # orologio finto: inizio e fine, in secondi
    caso = Caso("D01-a", "coperta", "agente", "obblighi non delegabili", attesi=("art17",), titolo="I")
    misura = misura_caso(caso, ricerca, orologio=lambda: next(tempi))

    assert misura == Misura(caso=caso, posizione=1, punteggio_max=0.71, primo="art17", millisecondi=250.0)
    assert ricevuti == [("obblighi non delegabili", "I", None, 50)]
    assert CANDIDATI == 50


def test_misura_caso_senza_risultati():
    tempi = iter([0.0, 0.1])
    misura = misura_caso(_coperto("D01-u"), lambda q, t, a, n: [], orologio=lambda: next(tempi))
    assert misura.posizione is None
    assert misura.punteggio_max == 0.0
    assert misura.primo is None


# --- riepilogo_forma --------------------------------------------------------------------------


def _misure_esempio(massimi_estranei: tuple[float, float]) -> list[Misura]:
    """Coperti utente alle posizioni 1, 3, 12, assente (massimi 0.74, 0.60, 0.45, 0.42) più due estranei."""
    coperti = [
        _misura(_coperto("D01-u"), 1, 0.74),
        _misura(_coperto("D02-u"), 3, 0.60),
        _misura(_coperto("D03-u"), 12, 0.45),
        _misura(_coperto("D04-u"), None, 0.42),
    ]
    estranei = [
        _misura(_estraneo("N01", "non_coperta"), None, massimi_estranei[0]),
        _misura(_estraneo("F01"), None, massimi_estranei[1]),
    ]
    return coperti + estranei


def test_riepilogo_forma():
    r = riepilogo_forma(_misure_esempio((0.50, 0.38)), "utente")
    assert (r.totale, r.al_primo, r.nei_5, r.nei_20, r.nei_50) == (4, 1, 2, 3, 3)
    assert r.mrr == pytest.approx((1 + 1 / 3 + 1 / 12 + 0) / 4)
    assert r.min_pertinenti == 0.42
    assert r.max_estranei == 0.50
    assert r.separa is False


def test_riepilogo_forma_separa():
    r = riepilogo_forma(_misure_esempio((0.38, 0.32)), "utente")
    assert r.max_estranei == 0.38
    assert r.separa is True  # 0.42 > 0.38


def test_riepilogo_solo_della_forma():
    misure = _misure_esempio((0.50, 0.38)) + [_misura(_coperto("D01-a", "agente"), 1, 0.30)]
    utente = riepilogo_forma(misure, "utente")
    assert utente.totale == 4  # il caso agente non entra
    assert utente.min_pertinenti == 0.42  # e nemmeno il suo massimo 0.30
    agente = riepilogo_forma(misure, "agente")
    assert (agente.totale, agente.al_primo, agente.min_pertinenti) == (1, 1, 0.30)
    assert agente.max_estranei == 0.50  # gli estranei contano per entrambe le forme


# --- tabella_markdown -------------------------------------------------------------------------


def test_tabella_markdown():
    misure = _misure_esempio((0.50, 0.38)) + [
        _misura(_coperto("D01-a", "agente"), 2, 0.81, millisecondi=40.0),
        _misura(_coperto("D02-a", "agente"), 7, 0.55, millisecondi=400.0),
    ]
    intestazione = {"Data": "2026-12-10", "Commit": "abc1234"}
    testo = tabella_markdown(intestazione, misure, soglia=0.40)

    assert "- **Data**: 2026-12-10" in testo
    assert "- **Commit**: abc1234" in testo
    # Una riga per caso: codice, tipo, forma, posizione, nei primi 5, punteggio massimo, primo, millisecondi.
    assert "| D01-u | coperta | utente | 1 | sì | 0.74 | art1 | 100 |" in testo
    assert "| D03-u | coperta | utente | 12 | no | 0.45 | art1 | 100 |" in testo
    assert "| D04-u | coperta | utente | — | no | 0.42 | art1 | 100 |" in testo
    assert "| F01 | fuori_tema | utente | — | — | 0.38 | art1 | 100 |" in testo  # niente "nei primi 5"
    assert "| D02-a | coperta | agente | 7 | no | 0.55 | art1 | 400 |" in testo
    # Riepilogo per forma: utente non separa (0.42 < 0.50), agente sì (0.55 > 0.50).
    assert "### Forma utente" in testo and "### Forma agente" in testo
    assert "nessuna soglia li separa" in testo
    assert "una soglia tra 0.50 e 0.55 li separa" in testo
    # Soglia passata (0.40): scarta i casi con punteggio massimo < 0.40, per tipo.
    assert "coperta 0, non_coperta 0, fuori_tema 1" in testo
    # Tempi su tutte le misure: (6 × 100 + 40 + 400) / 8 = 130.
    assert "medio 130 ms, massimo 400 ms" in testo


def test_tabella_markdown_mrr():
    testo = tabella_markdown({}, _misure_esempio((0.50, 0.38)), soglia=0.35)
    assert "MRR: 0.354" in testo  # (1 + 1/3 + 1/12) / 4 = 0.3541...
    assert "al 1° posto: 1, nei primi 5: 2, nei primi 20: 3, nei primi 50: 3 (su 4)" in testo

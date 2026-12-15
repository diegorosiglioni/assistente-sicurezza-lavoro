"""Test della misura delle domande doppie (retrieval/valutazione/doppie.py), senza servizi.

Ricerche, orologi e divisione sono finti, con valori scritti a mano (come test_valutazione.py).
"""

from datetime import date

import pytest

from retrieval import divisione
from retrieval.valutazione import doppie, valuta
from retrieval.valutazione.casi import (
    CASI,
    CASI_DOPPI,
    CASI_DOPPI_NUOVI,
    CASI_ESTESI,
    CASI_SINGOLI_NUOVI,
    CasoDoppio,
)
from retrieval.valutazione.doppie import MisuraDoppia, copertura, main, misura_doppio

OGGI = date(2026, 12, 15)
INTESTAZIONE_FINTA = {"modello": "modello-finto", "collezione": "prova", "punti": "2322"}

# Le domande singole giudicate da --giudizi: i casi coperti in forma utente, fissi ed estesi.
SINGOLE = [c for c in CASI + CASI_ESTESI if c.tipo == "coperta" and c.forma == "utente"]


# --- copertura e misura_doppio --------------------------------------------------------------------


def test_copertura():
    # Coperta = OGNI parte ha un atteso entro k.
    assert copertura([1, 3], 3) is True
    assert copertura([1, 4], 3) is False
    assert copertura([None, 1], 3) is False
    assert copertura([1, 4], 5) is True


def test_misura_doppio_posizioni_per_parte():
    ricevuti = []

    def ricerca(query, titolo, allegato, n):
        ricevuti.append((query, titolo, allegato, n))
        return [("art9_c1", 0.9), ("art3_c1", 0.8), ("art1_c2", 0.7)]

    tempi = iter([10.0, 16.5])  # orologio finto: inizio e fine, in secondi
    caso = CasoDoppio("X01", "domanda doppia", (("art1",), ("art2", "art3"), ("art7",)))
    misura = misura_doppio(caso, ricerca, orologio=lambda: next(tempi))
    # Per ogni parte la posizione del PRIMO dei suoi attesi; None se nessuno è tra i risultati.
    assert misura == MisuraDoppia(codice="X01", posizioni=(3, 2, None), secondi=6.5)
    # La domanda intera, senza filtri, con i 50 candidati della valutazione.
    assert ricevuti == [("domanda doppia", None, None, valuta.CANDIDATI)]


# --- main: copertura delle 12 domande doppie -------------------------------------------------------


@pytest.fixture
def ricerca_finta(monkeypatch):
    """Sostituisce la ricerca "doppie" e il controllo dei servizi; registra le domande ricevute.

    Gli attesi della prima parte di M01 (allIV_p25) al 1° posto, quelli della seconda (art15_c2) al 4°: M01 è
    coperta entro 5 ma non entro 3. Per gli altri casi nessun atteso.
    """
    chiamate: list[str] = []

    def ricerca(query, titolo, allegato, n):
        chiamate.append(query)
        return [("allIV_p25", 0.7), ("x1", 0.6), ("x2", 0.6), ("art15_c2", 0.5)]

    monkeypatch.setitem(valuta.RICERCHE, "doppie", ricerca)
    monkeypatch.setattr(valuta, "controlla_servizi", lambda etichetta: dict(INTESTAZIONE_FINTA))
    return chiamate


def test_main_scrive_il_file_e_non_sovrascrive(ricerca_finta, tmp_path):
    scritto = main(["--etichetta", "doppie"], cartella=tmp_path, oggi=OGGI)
    assert scritto == tmp_path / "2026-12-15-copertura-doppie.md"
    testo = scritto.read_text(encoding="utf-8")
    assert "- **etichetta**: doppie" in testo
    assert "- **punteggio**: coseno (una ricerca per parte, scelta a turno)" in testo
    assert "- **modello**: modello-finto" in testo
    for caso in CASI_DOPPI:
        assert f"| {caso.codice} |" in testo
    assert "| M01 | 1, 4 | no | sì |" in testo
    assert "coperte entro 3: 0 su 12, entro 5: 1 su 12" in testo
    # Riscaldamento (la domanda di M01) e poi i 12 casi.
    assert ricerca_finta == [CASI_DOPPI[0].domanda] + [c.domanda for c in CASI_DOPPI]

    # Regola 4 della valutazione: una misura non si sovrascrive, e ci si ferma prima di cercare.
    ricerca_finta.clear()
    with pytest.raises(SystemExit, match="esiste già"):
        main(["--etichetta", "doppie"], cartella=tmp_path, oggi=OGGI)
    assert ricerca_finta == []


def test_main_base(ricerca_finta, monkeypatch, tmp_path):
    # La stessa misura con la ricerca di oggi: il punto di partenza del criterio (+2 coperte).
    monkeypatch.setitem(valuta.RICERCHE, "base", valuta.RICERCHE["doppie"])
    scritto = main(["--etichetta", "base"], cartella=tmp_path, oggi=OGGI)
    assert scritto.name == "2026-12-15-copertura-base.md"
    assert "- **punteggio**: coseno\n" in scritto.read_text(encoding="utf-8")


def test_main_etichette_ammesse(ricerca_finta, tmp_path):
    with pytest.raises(SystemExit):
        main(["--etichetta", "reranker"], cartella=tmp_path, oggi=OGGI)


def test_main_errore_ferma_dicendo_il_caso(monkeypatch, tmp_path):
    # Un errore della ricerca (per esempio della divisione: nessun ripiego) ferma la misura dicendo il caso,
    # e nessun file viene scritto.
    chiamate = []

    def ricerca(query, titolo, allegato, n):
        chiamate.append(query)
        if len(chiamate) == 3:  # riscaldamento, M01, poi M02 si guasta
            raise divisione.ErroreDivisione("risposta non valida")
        return []

    monkeypatch.setitem(valuta.RICERCHE, "doppie", ricerca)
    monkeypatch.setattr(valuta, "controlla_servizi", lambda etichetta: dict(INTESTAZIONE_FINTA))
    with pytest.raises(SystemExit, match=r"caso M02\): risposta non valida"):
        main(["--etichetta", "doppie"], cartella=tmp_path, oggi=OGGI)
    assert list(tmp_path.iterdir()) == []


# --- main --giudizi: quante domande singole il modello giudica doppie -------------------------------


def _divisione_finta(monkeypatch, doppie_per_domanda: dict[str, list[str]]) -> list[str]:
    """Accende la divisione; dividi restituisce le parti scelte per domanda ([] per le altre)."""
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:1234/v1")
    monkeypatch.setenv("LLM_MODEL", "modello-che-divide")
    domande: list[str] = []

    def dividi_finta(domanda):
        domande.append(domanda)
        return list(doppie_per_domanda.get(domanda, []))

    monkeypatch.setattr(divisione, "dividi", dividi_finta)
    return domande


def test_main_giudizi(monkeypatch, tmp_path):
    prima = SINGOLE[0]
    domande = _divisione_finta(monkeypatch, {prima.domanda: ["parte uno?", "parte due?"]})
    scritto = main(["--giudizi"], cartella=tmp_path, oggi=OGGI)
    assert scritto == tmp_path / "2026-12-15-giudizi-singole.md"
    testo = scritto.read_text(encoding="utf-8")
    assert "- **llm_model**: modello-che-divide" in testo
    assert f"| {prima.codice} |" in testo and "parte uno? / parte due?" in testo
    assert f"singole giudicate doppie: 1 su {len(SINGOLE)}" in testo
    # Riscaldamento e poi tutte le singole in forma utente (fisse ed estese), nessun'altra.
    assert domande == [prima.domanda] + [c.domanda for c in SINGOLE]
    assert len(SINGOLE) == 42

    with pytest.raises(SystemExit, match="esiste già"):
        main(["--giudizi"], cartella=tmp_path, oggi=OGGI)


def test_main_giudizi_divisione_spenta(tmp_path):
    # Senza LLM_* (le toglie conftest.py) non c'è niente da giudicare: ci si ferma subito.
    with pytest.raises(SystemExit, match=r"^Errore: .*LLM_BASE_URL"):
        main(["--giudizi"], cartella=tmp_path, oggi=OGGI)


def test_main_giudizi_errore_ferma_dicendo_il_caso(monkeypatch, tmp_path):
    _divisione_finta(monkeypatch, {})
    chiamate = []

    def dividi_guasta(domanda):
        chiamate.append(domanda)
        if len(chiamate) == 2:  # dopo il riscaldamento, la prima singola
            raise divisione.ErroreDivisione("timeout")
        return []

    monkeypatch.setattr(divisione, "dividi", dividi_guasta)
    with pytest.raises(SystemExit, match=rf"caso {SINGOLE[0].codice}\): timeout"):
        main(["--giudizi"], cartella=tmp_path, oggi=OGGI)
    assert list(tmp_path.iterdir()) == []


def test_main_serve_etichetta_o_giudizi(tmp_path):
    with pytest.raises(SystemExit):
        main([], cartella=tmp_path, oggi=OGGI)
    with pytest.raises(SystemExit):
        main(["--etichetta", "doppie", "--giudizi"], cartella=tmp_path, oggi=OGGI)


def test_modulo_importabile():
    # doppie.py riusa le funzioni di valuta.py, non le copia.
    assert doppie.posizione is valuta.posizione


# --- --suffisso e --gruppo nuove (regola sulle parti incomplete, design 2026-12-15-domande-doppie-regola-design.md) ---


def test_main_suffisso(ricerca_finta, monkeypatch, tmp_path):
    # Copertura: la stessa misura rifatta lo stesso giorno con la regola ha un file suo.
    scritto = main(["--etichetta", "doppie", "--suffisso", "regola"], cartella=tmp_path, oggi=OGGI)
    assert scritto == tmp_path / "2026-12-15-copertura-doppie-regola.md"
    ricerca_finta.clear()
    with pytest.raises(SystemExit, match="esiste già"):
        main(["--etichetta", "doppie", "--suffisso", "regola"], cartella=tmp_path, oggi=OGGI)
    assert ricerca_finta == []  # fermo prima di cercare

    # Giudizi: stesso suffisso.
    _divisione_finta(monkeypatch, {})
    scritto = main(["--giudizi", "--suffisso", "regola"], cartella=tmp_path, oggi=OGGI)
    assert scritto == tmp_path / "2026-12-15-giudizi-singole-regola.md"

    with pytest.raises(SystemExit):
        main(["--etichetta", "doppie", "--suffisso", "a/b"], cartella=tmp_path, oggi=OGGI)


def test_main_gruppo_nuove(ricerca_finta, tmp_path):
    scritto = main(["--gruppo", "nuove", "--etichetta", "doppie"], cartella=tmp_path, oggi=OGGI)
    assert scritto == tmp_path / "2026-12-15-copertura-nuove-doppie.md"
    testo = scritto.read_text(encoding="utf-8")
    for caso in CASI_DOPPI_NUOVI + CASI_SINGOLI_NUOVI:
        assert f"| {caso.codice} |" in testo, caso.codice
    assert "coperte entro 3: 0 su 8, entro 5: 0 su 8" in testo
    # Le singole nuove: la ricerca finta non restituisce nessun loro atteso.
    assert "## Domande singole nuove" in testo
    assert "nei primi 5: 0" in testo and "(su 15)" in testo
    assert "- MRR: 0.000" in testo
    # Solo le domande nuove (riscaldamento con la prima doppia nuova), nessuna delle 12 vecchie.
    attese = [CASI_DOPPI_NUOVI[0].domanda] + [c.domanda for c in CASI_DOPPI_NUOVI + CASI_SINGOLI_NUOVI]
    assert ricerca_finta == attese
    assert not set(ricerca_finta) & {c.domanda for c in CASI_DOPPI}


def test_main_gruppo_nuove_posizioni_delle_singole(monkeypatch, tmp_path):
    # S01 ha il suo atteso (art63_c2) al 2° posto: nei primi 5, MRR = (1/2) / 15.
    def ricerca(query, titolo, allegato, n):
        return [("x1", 0.9), ("art63_c2", 0.8)]

    monkeypatch.setitem(valuta.RICERCHE, "base", ricerca)
    monkeypatch.setattr(valuta, "controlla_servizi", lambda etichetta: dict(INTESTAZIONE_FINTA))
    testo = main(["--gruppo", "nuove", "--etichetta", "base"], cartella=tmp_path, oggi=OGGI).read_text(
        encoding="utf-8")
    assert "nei primi 5: 1" in testo
    assert f"- MRR: {0.5 / 15:.3f}" in testo


def test_main_giudizi_nuove(monkeypatch, tmp_path):
    prima = CASI_SINGOLI_NUOVI[0]
    domande = _divisione_finta(monkeypatch, {prima.domanda: ["parte uno di prova?", "parte due di prova?"]})
    scritto = main(["--gruppo", "nuove", "--giudizi"], cartella=tmp_path, oggi=OGGI)
    assert scritto == tmp_path / "2026-12-15-giudizi-nuove.md"
    testo = scritto.read_text(encoding="utf-8")
    assert "singole giudicate doppie: 1 su 15" in testo
    assert domande == [prima.domanda] + [c.domanda for c in CASI_SINGOLI_NUOVI]

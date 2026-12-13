"""Riconoscimento delle domande su atti diversi dal D.Lgs. 81/2008."""

import pytest

from agent.domande import FRASE_ATTO_ESTERNO, atto_esterno, risposta_atto_esterno


@pytest.mark.parametrize("domanda", [
    "Cosa prevede l'accordo Stato-Regioni del 2025 sulla durata dei corsi di formazione?",
    "Cosa dice l'accordo stato regioni sulla formazione dei preposti?",
    "Cosa prevede l'art. 2087 del codice civile?",
    "Quali reati prevede il codice penale per gli infortuni?",
    "Cosa stabilisce la legge n. 123/2007?",
    "Cosa dice la L. 123/2007?",
    "Il D.Lgs. 106/2009 cosa ha cambiato?",
    "Cosa prevede il decreto ministeriale 388/2003 sul primo soccorso?",
    "Cosa dice il DPR 177/2011?",
    "E il decreto 81/2015?",
])
def test_atti_esterni(domanda):
    assert atto_esterno(domanda)


@pytest.mark.parametrize("domanda", [
    "Quali obblighi ha il datore di lavoro sulla formazione dei lavoratori?",
    "Cosa prevede il D.Lgs. 81/2008 sulla formazione?",
    "Cosa dice il decreto 81/08 sui DPI?",
    "Cosa prevede il decreto legislativo 9 aprile 2008, n. 81 all'art. 37?",
    "Cosa prevede il decreto sulla formazione?",
    "Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? Quali obblighi di formazione prevede "
    "la norma per questa attrezzatura?",
    "Il signor Rossi ha il corso antincendio?",
    "Mi dai la ricetta della carbonara?",
    "Cosa dice l'art. 37, comma 2?",
])
def test_domande_sul_decreto(domanda):
    assert not atto_esterno(domanda)


def test_risposta_atto_esterno():
    testo, sezioni = risposta_atto_esterno([
        {"fonte": "D.Lgs. 81/2008, art. 37, comma 2", "testo": "La durata, i contenuti minimi " * 20}])
    assert testo.startswith(FRASE_ATTO_ESTERNO) and "- **art. 37, comma 2**: «La durata" in testo
    assert "…»" in testo and sezioni == "art. 37, comma 2"
    assert risposta_atto_esterno([]) == (FRASE_ATTO_ESTERNO, "")

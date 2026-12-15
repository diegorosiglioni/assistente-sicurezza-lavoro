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



def test_testo_domanda():
    from agent.domande import testo_domanda
    assert testo_domanda(["Quali obblighi ha il datore di lavoro?"]) == "Quali obblighi ha il datore di lavoro?"
    assert testo_domanda(["Il signor Rossi ha il corso antincendio?", "Paolo"]) == \
        "Il signor Rossi ha il corso antincendio? Paolo"
    assert testo_domanda(["Paolo"]) == "Paolo"
    assert testo_domanda(["Prima domanda lunga abbastanza", "Seconda domanda anche lei lunga"]) == \
        "Seconda domanda anche lei lunga"
    assert testo_domanda([]) == ""


def test_nome_nella_conversazione():
    from agent.domande import nome_nella_conversazione as nome
    assert nome("Niccolò Fabbri", ["Niccolo FABBRI è in regola?"])          # accenti e maiuscole
    assert nome("Fabbri", ["Fabbrì?"])
    assert nome("D007", ["e d007?"])
    assert nome("Paolo Rossi", ["Il signor Rossi?", "Paolo"])               # parole in messaggi diversi
    assert nome("signor Bianchi", ["Bianchi è in regola?"])                 # cortesia ignorata
    assert not nome("Doe John", ["Chi usa i carrelli elevatori deve avere un corso?"])
    assert not nome("Paolo Rossi", ["Il signor Rossi?"])                    # "Paolo" non detto dall'utente
    assert not nome("", ["Rossi"]) and not nome("signor", ["signor Rossi"])



def test_parte_normativa():
    from agent.grafo import parte_normativa
    assert parte_normativa("Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? Quali obblighi "
                           "di formazione prevede la norma per questa attrezzatura?") == \
        "Quali obblighi di formazione prevede la norma per questa attrezzatura?"
    assert parte_normativa("Anna Verdi deve usare l'imbracatura anticaduta: quali obblighi di formazione e "
                           "addestramento prevede la norma per questi DPI?") == \
        "quali obblighi di formazione e addestramento prevede la norma per questi DPI?"
    assert parte_normativa("Quali obblighi ha il datore di lavoro?") == "Quali obblighi ha il datore di lavoro?"
    assert parte_normativa("Paolo") == "Paolo"                                     # nessuna frase normativa



def test_riferimenti_senza_strumento():
    from agent.domande import riferimenti_senza_strumento as senza
    strumenti = {"registro_formazione", "calcola_scadenza", "cerca_normativa"}
    assert senza("DIPENDENTE_INESISTENTE. Non trovo Anna Verdi.", strumenti, set()) == \
        {"DIPENDENTE_INESISTENTE": "registro_formazione"}
    assert senza('Chiama registro_formazione (dipendente: "Anna Verdi").', strumenti, set()) == \
        {"registro_formazione": "registro_formazione"}
    assert senza("Nessun risultato (NESSUN_RISULTATO).", strumenti, {"registro_formazione"}) == \
        {"NESSUN_RISULTATO": "cerca_normativa"}
    assert senza("Errore CHIAMATA_NON_VALIDA.", strumenti, set()) == {"CHIAMATA_NON_VALIDA": None}
    # Con lo strumento chiamato in questa richiesta, codici e nomi sono ammessi.
    assert senza("Neri non c'è (DIPENDENTE_INESISTENTE).", strumenti, {"registro_formazione"}) == {}
    assert senza("Errore CHIAMATA_NON_VALIDA.", strumenti, {"calcola_scadenza"}) == {}
    # Testo normale: maiuscole senza trattino basso, articoli, "NON in regola".
    assert senza("**NON** in regola: art. 73, comma 4 del D.Lgs. 81/2008 (DPI).", strumenti, set()) == {}
    assert senza("", strumenti, set()) == {}


def test_regola_5_senza_codici():
    from agent.prompt import ISTRUZIONI
    from agent.domande import CODICI_PER_STRUMENTO
    assert not any(c in ISTRUZIONI for codici in CODICI_PER_STRUMENTO.values() for c in codici)



def test_data_nella_conversazione():
    from agent.domande import data_nella_conversazione as data
    assert data("2024-03-01", ["corso del 2024-03-01"])
    assert data("2024-03-01", ["corso del 1/3/2024"]) and data("2024-03-01", ["corso del 01.03.2024"])
    assert data("2024-03-01", ["corso del 1 Marzo 2024"])
    assert not data("2023-11-15", ["Il signor Rossi ha il corso antincendio?", "Paolo"])
    assert not data("2024-03-01", ["corso del 2024-03-02"])
    assert not data("", ["2024-03-01"]) and not data("ieri", ["ieri"])



def test_candidato_scelto():
    from agent.domande import candidato_scelto
    from agent.strumenti import elenco_candidati
    elenco = elenco_candidati([{"richiesta": "Rossi", "candidati": [
        {"id": "D002", "nome": "Luca", "cognome": "Rossi", "mansione": "Manutentore"},
        {"id": "D003", "nome": "Paolo", "cognome": "Rossi", "mansione": "Saldatore"}]}])
    assert candidato_scelto(elenco, "Paolo") == "Paolo Rossi"
    assert candidato_scelto(elenco, "d002") == "Luca Rossi"
    assert candidato_scelto(elenco, "Rossi Paolo") == "Paolo Rossi"
    assert candidato_scelto(elenco, "signor Paolo") == "Paolo Rossi"
    assert candidato_scelto(elenco, "Rossi") is None                 # due candidati
    assert candidato_scelto(elenco, "Neri") is None                  # nessuno
    assert candidato_scelto(elenco, "Paolo ha la PLE?") is None      # domanda nuova
    assert candidato_scelto(elenco, "") is None
    assert candidato_scelto("Quale Rossi? Luca (D002) o Paolo (D003)?", "Paolo") is None   # testo del modello

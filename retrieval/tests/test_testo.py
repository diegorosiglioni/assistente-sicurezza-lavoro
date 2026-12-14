"""Test delle funzioni di pulizia del testo (retrieval/ingest/testo.py).

Sono funzioni su semplici stringhe: i test non hanno bisogno di XML.
"""

from retrieval.ingest.testo import (
    converti_accenti,
    nome_leggibile,
    numeri_note,
    pulisci_testo,
    valori_modificati,
)


# --- valori_modificati -----------------------------------------------------------


def test_valori_modificati_sono_i_numeri_senza_nota() -> None:
    # "((20))" non ha la nota 20: è un valore. "((6))" ha la nota 6: è un rinvio, quindi non compare.
    testo = "non superiore a ((20)) centimetri. elementi inefficienti. ((6))"
    assert valori_modificati(testo, frozenset({"6"})) == ["20"]


# --- numeri_note -----------------------------------------------------------------


def test_numeri_note_trova_tutte_le_note() -> None:
    testo = (
        "elementi inefficienti. ((6))\n"
        "-------------\nAGGIORNAMENTO (6)\nIl D.Lgs. 3 agosto 2009, n. 106 ha disposto...\n"
        "-------------\nAGGIORNAMENTO (15)\nLa L. 7 luglio 2009, n. 88 ha disposto..."
    )
    assert numeri_note(testo) == frozenset({"6", "15"})


def test_numeri_note_ignora_cio_che_non_e_una_nota() -> None:
    # Testo vero ("MODULO DI AGGIORNAMENTO"), un valore "((20))" e un rinvio "(14)": nessuna nota.
    testo = "7. MODULO DI AGGIORNAMENTO\nnon superiore a ((20)) centimetri. (14)"
    assert numeri_note(testo) == frozenset()


# --- pulisci_testo ---------------------------------------------------------------


def test_toglie_marcatori_e_rinvii_e_compatta_spazi() -> None:
    # "((15))" è un rinvio alla nota 15, che esiste: deve sparire del tutto, senza lasciare "15".
    assert (
        pulisci_testo("((Ogni lavoratore))  deve\n prendersi cura ((15))", note=frozenset({"15"}))
        == "Ogni lavoratore deve prendersi cura"
    )


def test_tiene_il_numero_modificato_se_non_ce_la_nota() -> None:
    # Art. 138, comma 2: "((20))" è il valore modificato, non un rinvio (non esiste una nota 20).
    assert (
        pulisci_testo("non superiore a ((20)) centimetri.")
        == "non superiore a 20 centimetri."
    )


def test_tiene_il_numero_se_le_note_hanno_altri_numeri() -> None:
    # Conta il numero della nota, non il fatto che ci siano note: la 15 non rende "((20))" un rinvio.
    assert (
        pulisci_testo("non superiore a ((20)) centimetri.", note=frozenset({"15"}))
        == "non superiore a 20 centimetri."
    )


def test_taglia_la_nota_aggiornamento_fino_alla_fine() -> None:
    assert (
        pulisci_testo("testo vero. ---------------- AGGIORNAMENTO (6) Il D. Lgs. 3 agosto 2009")
        == "testo vero."
    )


def test_non_taglia_modulo_di_aggiornamento() -> None:
    # "AGGIORNAMENTO" senza la riga di trattini e il numero tra parentesi è testo vero.
    assert pulisci_testo("6. MODULO DI AGGIORNAMENTO I datori") == "6. MODULO DI AGGIORNAMENTO I datori"


def test_a_capo_conserva_le_righe_non_vuote() -> None:
    # Negli allegati gli a capo separano i punti: con a_capo=True restano.
    assert (
        pulisci_testo("1.1 Prima  riga\n\n   1.2 Seconda\n((\n", a_capo=True)
        == "1.1 Prima riga\n1.2 Seconda"
    )


def test_pulisci_testo_converte_anche_gli_accenti() -> None:
    assert pulisci_testo("((E' vietato))") == "È vietato"


# --- converti_accenti ------------------------------------------------------------


def test_accenti_gravi() -> None:
    assert (
        converti_accenti("e' attivita' piu' puo' cio' cioe' Si' da' la'")
        == "è attività più può ciò cioè Sì dà là"
    )


def test_accenti_acuti() -> None:
    assert (
        converti_accenti("nonche' affinche' perche' sempreche' ne' se'")
        == "nonché affinché perché sempreché né sé"
    )


def test_accenti_maiuscoli() -> None:
    assert converti_accenti("E' ATTIVITA'") == "È ATTIVITÀ"


def test_accento_dopo_elisione() -> None:
    # "c'e'" compare 5 volte nel decreto: l'apostrofo di "c'" è un'elisione, non una virgoletta.
    assert converti_accenti("se c'e' pericolo") == "se c'è pericolo"


def test_eccezioni_e_apostrofi_veri_restano() -> None:
    # po' è corretto; gru', autogru', occorrere' sono refusi dell'originale (lasciati come sono);
    # 'raccomandato' usa l'apostrofo come virgoletta; dell'uso è un'elisione.
    testo = "un po' piu' in basso; gru'; autogru'; occorrere' prevedere; 'raccomandato' significa; dell'uso"
    assert converti_accenti(testo) == (
        "un po' più in basso; gru'; autogru'; occorrere' prevedere; 'raccomandato' significa; dell'uso"
    )


# --- nome_leggibile --------------------------------------------------------------


def test_nome_leggibile() -> None:
    assert nome_leggibile("PRINCIPI COMUNI") == "Principi comuni"
    assert nome_leggibile("VIABILITÀ NEI CANTIERI") == "Viabilità nei cantieri"
    # Già scritti in maiuscole e minuscole: restano come sono.
    assert nome_leggibile("Sistema istituzionale") == "Sistema istituzionale"
    assert nome_leggibile("CONTENUTI MINIMI DEL Pi.M.U.S.") == "CONTENUTI MINIMI DEL Pi.M.U.S."

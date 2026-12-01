"""Test del parser (retrieval/ingest/parse.py) con piccoli XML scritti a mano.

Ogni test riproduce un caso irregolare del file vero. I test sul file vero sono in
test_parse_decreto.py.
"""

from retrieval.ingest.parse import dividi_intestazione

# --- dividi_intestazione ---------------------------------------------------------


def test_titolo_e_capo_nella_stessa_intestazione() -> None:
    assert dividi_intestazione("Titolo I", "PRINCIPI COMUNI Capo I Disposizioni generali") == [
        ("Titolo", "I", "Principi comuni"),
        ("Capo", "I", "Disposizioni generali"),
    ]


def test_capo_e_sezione() -> None:
    assert dividi_intestazione(
        "Capo III", "Gestione della prevenzione nei luoghi di lavoro Sezione I MISURE DI TUTELA E OBBLIGHI"
    ) == [
        ("Capo", "III", "Gestione della prevenzione nei luoghi di lavoro"),
        ("Sezione", "I", "Misure di tutela e obblighi"),
    ]


def test_marcatori_e_bis() -> None:
    assert dividi_intestazione(
        "((Titolo X-bis", "PROTEZIONE DALLE FERITE DA TAGLIO E DA PUNTA NEL SETTORE OSPEDALIERO E SANITARIO))"
    ) == [("Titolo", "X-bis", "Protezione dalle ferite da taglio e da punta nel settore ospedaliero e sanitario")]


def test_capo_senza_nome() -> None:
    assert dividi_intestazione("Titolo X", "ESPOSIZIONE AD AGENTI BIOLOGICI Capo I") == [
        ("Titolo", "X", "Esposizione ad agenti biologici"),
        ("Capo", "I", None),
    ]


def test_punto_finale_tolto_dal_nome() -> None:
    assert dividi_intestazione("((Sezione IV", "Ponteggi in legname e altre opere provvisionali.))") == [
        ("Sezione", "IV", "Ponteggi in legname e altre opere provvisionali")
    ]


def test_intestazione_senza_livello_restituisce_lista_vuota() -> None:
    assert dividi_intestazione("", "Testo qualsiasi") == []

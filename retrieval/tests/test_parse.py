"""Test del parser (retrieval/ingest/parse.py) con piccoli XML scritti a mano.

Ogni test riproduce un caso irregolare del file vero. I test sul file vero sono in
test_parse_decreto.py.
"""

import xml.etree.ElementTree as ET

from retrieval.ingest.parse import Comma, Lettera, Posizione, dividi_intestazione, leggi_articolo

# Spazio dei nomi di Akoma Ntoso: tutti i tag dell'XML di Normattiva sono in questo namespace.
NS = "http://docs.oasis-open.org/legaldocml/ns/akn/3.0"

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


# --- leggi_articolo ----------------------------------------------------------------

POS = Posizione("I", "Principi comuni", "III", "Gestione della prevenzione nei luoghi di lavoro")


def _articolo(interno: str, numero: str = "Art. 20.") -> ET.Element:
    """Costruisce un <article> con numero e rubrica fissi e i paragrafi dati."""
    return ET.fromstring(
        f'<article xmlns="{NS}"><num>{numero}</num><heading> Obblighi dei lavoratori</heading>{interno}</article>'
    )


def _par(testo: str, num: str | None = None) -> str:
    """Un <paragraph> con <content>; senza num se num è None (i casi irregolari)."""
    parte_num = f"<num>{num}</num>" if num is not None else ""
    return f"<paragraph>{parte_num}<content><p>{testo}</p></content></paragraph>"


def test_comma_semplice() -> None:
    avvisi: list[str] = []
    art = leggi_articolo(_articolo(_par("Ogni lavoratore deve ((prendersi)) cura", "1.")), POS, avvisi)
    assert art.numero == "20"
    assert art.rubrica == "Obblighi dei lavoratori"
    assert (art.titolo, art.capo, art.sezione) == ("I", "III", None)
    assert art.capo_nome == "Gestione della prevenzione nei luoghi di lavoro"
    assert art.commi == [Comma("1", "Ogni lavoratore deve prendersi cura", [])]
    assert art.abrogato is False
    assert avvisi == []


def test_comma_con_lettere() -> None:
    lista = (
        "<paragraph><num>2.</num><list><intro><p>I lavoratori devono: </p></intro>"
        "<point><num>a)</num><content><p>contribuire</p></content></point>"
        "<point><num>b-bis)</num><content><p>osservare</p></content></point>"
        "</list></paragraph>"
    )
    art = leggi_articolo(_articolo(lista), POS, [])
    assert art.commi == [
        Comma("2", "I lavoratori devono:", [Lettera("a", "contribuire"), Lettera("b-bis", "osservare")])
    ]


def test_scarta_segnaposto_e_note() -> None:
    avvisi: list[str] = []
    interno = (
        _par("((")
        + _par("Ogni lavoratore", "1.")
        + _par("))")
        + _par("---------- AGGIORNAMENTO (6) Il D.Lgs. 3 agosto 2009, n. 106 ha disposto")
    )
    art = leggi_articolo(_articolo(interno), POS, avvisi)
    assert art.commi == [Comma("1", "Ogni lavoratore", [])]
    assert avvisi == []


def test_numero_dentro_il_testo() -> None:
    art = leggi_articolo(_articolo(_par("((4-bis. Il Ministero della salute))")), POS, [])
    assert art.commi == [Comma("4-bis", "Il Ministero della salute", [])]


def test_lettera_isolata_riattaccata() -> None:
    interno = _par("il datore comunica:", "6.") + _par("a) le motivazioni;") + _par("b) il livello;")
    art = leggi_articolo(_articolo(interno), POS, [])
    assert art.commi == [
        Comma("6", "il datore comunica:", [Lettera("a", "le motivazioni;"), Lettera("b", "il livello;")])
    ]


def test_lettera_isolata_senza_comma_prima() -> None:
    avvisi: list[str] = []
    art = leggi_articolo(_articolo(_par("a) qualcosa")), POS, avvisi)
    assert art.commi == []
    assert len(avvisi) == 1 and "art. 20" in avvisi[0]


def test_unico_comma_senza_numero() -> None:
    avvisi: list[str] = []
    art = leggi_articolo(_articolo(_par("((La sorveglianza sanitaria viene effettuata))")), POS, avvisi)
    assert art.commi == [Comma(None, "La sorveglianza sanitaria viene effettuata", [])]
    assert avvisi == []


def test_testo_senza_numero_dopo_altri_commi() -> None:
    avvisi: list[str] = []
    art = leggi_articolo(_articolo(_par("Primo comma", "1.") + _par("Testo strano")), POS, avvisi)
    assert art.commi == [Comma("1", "Primo comma", []), Comma(None, "Testo strano", [])]
    assert len(avvisi) == 1 and "art. 20" in avvisi[0]


def test_articolo_abrogato() -> None:
    art = leggi_articolo(_articolo(_par("((ARTICOLO ABROGATO DAL D.LGS. 3 AGOSTO 2009, N. 106))")), POS, [])
    assert art.abrogato is True
    assert art.commi == []


def test_ignora_note_all_articolo() -> None:
    nota = "<section><heading>Note all'art. 20</heading><content><p>nota</p></content></section>"
    art = leggi_articolo(_articolo(_par("Ogni lavoratore", "1.") + nota), POS, [])
    assert art.commi == [Comma("1", "Ogni lavoratore", [])]


def test_numero_bis() -> None:
    art = leggi_articolo(_articolo(_par("Testo", "1."), numero="Art. 73-bis."), POS, [])
    assert art.numero == "73-bis"

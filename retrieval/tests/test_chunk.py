"""Test unitari di chunk.py su articoli e allegati costruiti a mano.

I valori attesi sono scritti qui, non presi dal parser né da chunk.py: così un test dice cosa
DEVE uscire (formati del contratto, docs/contratti.md su main), non cosa esce oggi.
"""

from dataclasses import FrozenInstanceError, fields

import pytest

from retrieval.ingest.chunk import Frammento, frammenti_articolo
from retrieval.ingest.parse import Articolo, Comma, Lettera

TITOLO_NOME = "Uso delle attrezzature di lavoro e dei dispositivi di protezione individuale"
CAPO_NOME = "Uso delle attrezzature di lavoro"
URL_BASE = "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art"


def _articolo(
    numero: str,
    rubrica: str,
    commi: list[Comma],
    abrogato: bool = False,
    sezione: str | None = None,
    sezione_nome: str | None = None,
) -> Articolo:
    """Un articolo finto del Titolo III, Capo I (come l'art. 73 vero)."""
    return Articolo(
        numero=numero,
        rubrica=rubrica,
        titolo="III",
        titolo_nome=TITOLO_NOME,
        capo="I",
        capo_nome=CAPO_NOME,
        sezione=sezione,
        sezione_nome=sezione_nome,
        commi=commi,
        abrogato=abrogato,
    )


# --- Struttura del frammento ------------------------------------------------------------


def test_campi_come_il_contratto() -> None:
    # Stessi nomi e stesso ordine dei campi del contratto (senza "punteggio", che nasce dalla ricerca).
    assert [c.name for c in fields(Frammento)] == [
        "id", "testo", "titolo", "titolo_nome", "capo", "capo_nome", "sezione", "sezione_nome",
        "articolo", "articolo_rubrica", "comma", "allegato", "fonte", "url",
    ]  # fmt: skip
    frammento = frammenti_articolo(_articolo("73", "R", [Comma("4", "Testo.", [])]))[0]
    with pytest.raises(FrozenInstanceError):
        frammento.testo = "x"  # type: ignore[misc]


# --- Commi senza lettere ----------------------------------------------------------------


def test_comma_semplice() -> None:
    rubrica = "Informazione, formazione e addestramento"
    articolo = _articolo("73", rubrica, [Comma("4", "Il datore di lavoro provvede.", [])])
    assert frammenti_articolo(articolo) == [
        Frammento(
            id="art73_c4",
            testo="Art. 73 - Informazione, formazione e addestramento\n4. Il datore di lavoro provvede.",
            titolo="III",
            titolo_nome=TITOLO_NOME,
            capo="I",
            capo_nome=CAPO_NOME,
            sezione=None,
            sezione_nome=None,
            articolo="73",
            articolo_rubrica=rubrica,
            comma="4",
            allegato=None,
            fonte="D.Lgs. 81/2008, art. 73, comma 4",
            url=URL_BASE + "73",
        )
    ]


def test_sezione_nei_metadati() -> None:
    articolo = _articolo(
        "37", "Formazione dei lavoratori", [Comma("1", "Testo.", [])],
        sezione="IV", sezione_nome="Formazione, informazione e addestramento",
    )  # fmt: skip
    frammento = frammenti_articolo(articolo)[0]
    assert frammento.sezione == "IV"
    assert frammento.sezione_nome == "Formazione, informazione e addestramento"


def test_comma_abrogato_escluso() -> None:
    commi = [Comma("5", "COMMA ABROGATO DAL D.LGS. 3 AGOSTO 2009, N. 106", []), Comma("6", "Testo.", [])]
    assert [f.id for f in frammenti_articolo(_articolo("3", "R", commi))] == ["art3_c6"]


def test_articolo_abrogato() -> None:
    articolo = _articolo("1", "R", [Comma("1", "Testo.", [])], abrogato=True)
    assert frammenti_articolo(articolo) == []


def test_url_senza_trattini() -> None:
    # Su Normattiva "~art3bis" apre l'art. 3-bis, mentre "~art3-bis" aprirebbe l'art. 3.
    frammento = frammenti_articolo(_articolo("3-bis", "R", [Comma("1", "Testo.", [])]))[0]
    assert frammento.id == "art3-bis_c1"
    assert frammento.url is not None and frammento.url.endswith("~art3bis")
    frammento = frammenti_articolo(_articolo("286-septies", "R", [Comma("1", "Testo.", [])]))[0]
    assert frammento.url is not None and frammento.url.endswith("~art286septies")


def test_comma_3_1() -> None:
    frammento = frammenti_articolo(_articolo("18", "R", [Comma("3.1", "Testo.", [])]))[0]
    assert frammento.id == "art18_c3.1"
    assert frammento.fonte == "D.Lgs. 81/2008, art. 18, comma 3.1"


def test_comma_senza_numero() -> None:
    # Oggi non succede (dopo la correzione dei commi incollati), ma il contratto lo prevede.
    frammento = frammenti_articolo(_articolo("5", "Rubrica", [Comma(None, "Testo.", [])]))[0]
    assert frammento.id == "art5"
    assert frammento.fonte == "D.Lgs. 81/2008, art. 5"
    assert frammento.testo == "Art. 5 - Rubrica\nTesto."
    assert frammento.comma is None


# --- Commi con lettere ------------------------------------------------------------------

_INTRO = "Ai fini del presente decreto si intende per:"


def test_comma_con_lettere() -> None:
    lettere = [
        Lettera("a", "«lavoratore»: persona che svolge un'attività;"),
        Lettera("b-bis", "«preposto»: persona che sovrintende;"),
    ]
    frammenti = frammenti_articolo(_articolo("2", "Definizioni", [Comma("1", _INTRO, lettere)]))
    assert [f.id for f in frammenti] == ["art2_c1_a", "art2_c1_b-bis"]
    secondo = frammenti[1]
    assert secondo.testo == (
        "Art. 2 - Definizioni\n1. Ai fini del presente decreto si intende per:\n"
        "b-bis) «preposto»: persona che sovrintende;"
    )
    assert secondo.fonte == "D.Lgs. 81/2008, art. 2, comma 1, lettera b-bis)"
    assert secondo.comma == "1"


_SOPPRESSA = Lettera("b", "LETTERA SOPPRESSA DAL D.LGS. 3 AGOSTO 2009, N. 106")
_ABROGATA = Lettera("c", "LETTERA ABROGATA DALLA L. 17 OTTOBRE 2017, N. 161")


def test_lettere_soppresse_escluse() -> None:
    lettere = [Lettera("a", "Testo."), _SOPPRESSA, _ABROGATA]
    frammenti = frammenti_articolo(_articolo("2", "R", [Comma("1", _INTRO, lettere)]))
    assert [f.id for f in frammenti] == ["art2_c1_a"]


def test_tutte_le_lettere_soppresse() -> None:
    # L'introduzione da sola non diventa un frammento: "si intende per:" senza seguito non serve a niente.
    articolo = _articolo("2", "R", [Comma("1", _INTRO, [_SOPPRESSA, _ABROGATA])])
    assert frammenti_articolo(articolo) == []

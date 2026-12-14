"""Test di chunk.py sul file VERO (data/raw/dlgs81_2008_akn.xml).

I valori attesi non vengono da chunk.py: sono i valori del contratto (ALLEGATI_VALIDI), i metadati già
verificati a mano su Normattiva per il mock e i conteggi fatti sul file nel design
(retrieval/docs/2026-12-08-chunk-design.md, sezioni 5.3 e 5.8; precisazioni del piano).
Se uno di questi test fallisce si cerca la causa (systematic-debugging): mai adattare il test al risultato.
"""

import re
from collections import defaultdict

import pytest

from retrieval.ingest.chunk import LIMITE_CARATTERI, Frammento, crea_frammenti, main
from retrieval.ingest.parse import PERCORSO_PREDEFINITO, Decreto, leggi_decreto
from retrieval.search import ALLEGATI_VALIDI

# I 13 commi senza lettere che superano il limite (design, sezione 5.3).
COMMI_LUNGHI = {
    ("3", "2"), ("3", "10"), ("3", "12-bis"), ("9", "3"), ("11", "4-bis"), ("13", "6-bis"), ("14", "1"),
    ("18", "3.1"), ("19", "1"), ("26", "3"), ("37", "11"), ("237", "1"), ("300", "1"),
}  # fmt: skip

# Allegati senza testo per il contratto: abrogato (XXXIX) o pubblicati solo come immagine.
ALLEGATI_SENZA_TESTO = {"3A", "VII", "XXXVII", "XXXVIII", "XXXIX", "XLIII", "XLV", "LI"}


@pytest.fixture(scope="module")
def decreto() -> Decreto:
    """Il decreto letto una sola volta per tutti i test del file (scope="module")."""
    return leggi_decreto(PERCORSO_PREDEFINITO)


@pytest.fixture(scope="module")
def frammenti(decreto: Decreto) -> list[Frammento]:
    return crea_frammenti(decreto)


def _per_id(frammenti: list[Frammento]) -> dict[str, Frammento]:
    return {f.id: f for f in frammenti}


# --- Metadati verificati per il mock -----------------------------------------------------


def test_art73_c4_come_nel_mock(frammenti: list[Frammento]) -> None:
    frammento = _per_id(frammenti)["art73_c4"]
    assert frammento.testo.startswith(
        "Art. 73 - Informazione, formazione e addestramento\n4. Il datore di lavoro provvede "
    )
    assert frammento.fonte == "D.Lgs. 81/2008, art. 73, comma 4"
    assert (frammento.titolo, frammento.capo) == ("III", "I")
    assert frammento.url is not None and frammento.url.endswith("~art73")


def test_art37_sezione_iv(frammenti: list[Frammento]) -> None:
    dell_art37 = [f for f in frammenti if f.articolo == "37"]
    assert dell_art37
    for f in dell_art37:
        assert f.sezione == "IV"
        assert f.sezione_nome == "Formazione, informazione e addestramento"


def test_art2_c1_aa(frammenti: list[Frammento]) -> None:
    frammento = _per_id(frammenti)["art2_c1_aa"]
    assert frammento.fonte == "D.Lgs. 81/2008, art. 2, comma 1, lettera aa)"
    assert frammento.comma == "1"


def test_art29_c7_lettere(frammenti: list[Frammento]) -> None:
    # La lettera c) del comma 7 è soppressa: niente frammento.
    ids = set(_per_id(frammenti))
    assert {"art29_c7_a", "art29_c7_b"} <= ids
    assert "art29_c7_c" not in ids


# --- Proprietà di tutti i frammenti ------------------------------------------------------


def test_versione_in_tutti(frammenti: list[Frammento]) -> None:
    assert {f.versione for f in frammenti} == {"2026-04-07"}


def test_id_tutti_diversi(frammenti: list[Frammento]) -> None:
    # In Qdrant un id ripetuto sovrascriverebbe il frammento precedente.
    ids = [f.id for f in frammenti]
    assert len(ids) == len(set(ids))


def test_oltre_il_limite_solo_art2_c1_a(frammenti: list[Frammento]) -> None:
    # Unica eccezione voluta (design 5.2, punto 4): la lettera a) dell'art. 2 c.1 resta intera.
    assert [f.id for f in frammenti if len(f.testo) > LIMITE_CARATTERI] == ["art2_c1_a"]


_MARCATORE = re.compile(r"^(?:[\w.-]+\. |[a-z]{1,2}(?:-[a-z]+)?\) )")


# Inizio di un testo non più in vigore: più largo dei tre marcatori che chunk.py esclude ("COMMA ABROGATO",
# "LETTERA SOPPRESSA", "LETTERA ABROGATA"), così se un XML aggiornato usa una variante nuova (es. "COMMA
# SOPPRESSO") il test se ne accorge invece di lasciarla entrare in Qdrant come norma vigente (revisione
# finale, minore 3). Solo a inizio riga: "PERIODO SOPPRESSO" e "NUMERO SOPPRESSO" dentro un testo vigente
# sono limiti noti (README).
_ABROGATO = re.compile(r"^(?:COMMA|LETTERA|NUMERO|PERIODO|ARTICOLO)\s+(?:SOPPRESS|ABROGAT)")


def test_nessun_testo_abrogato(frammenti: list[Frammento]) -> None:
    for f in frammenti:
        if f.articolo is None:
            continue
        for riga in f.testo.split("\n")[1:]:  # ogni riga dopo l'intestazione "Art. N - ..."
            assert not _ABROGATO.match(_MARCATORE.sub("", riga)), f.id  # senza "4. " o "aa) " davanti


def test_conteggi(frammenti: list[Frammento]) -> None:
    ids = [f.id for f in frammenti]
    assert sum(bool(re.fullmatch(r"art[^_]+_c[^_]+", i)) for i in ids) == 876  # commi interi
    assert sum(bool(re.fullmatch(r"art[^_]+_c[^_]+_(?!p\d+$)[^_]+", i)) for i in ids) == 1065  # lettere
    divisi = {(f.articolo, f.comma) for f in frammenti if re.fullmatch(r"art.+_p\d+", f.id)}
    assert divisi == COMMI_LUNGHI
    assert {f.allegato for f in frammenti if f.allegato} == set(ALLEGATI_VALIDI) - ALLEGATI_SENZA_TESTO


# --- Conservazione del testo -------------------------------------------------------------


def test_parti_conservano_il_testo(decreto: Decreto, frammenti: list[Frammento]) -> None:
    # Unendo le parti (senza intestazione e prefisso) si riottiene il comma, a meno degli spazi nei tagli.
    parti: dict[tuple[str | None, str | None], list[str]] = defaultdict(list)
    for f in frammenti:
        if re.fullmatch(r"art.+_p\d+", f.id):
            riga = f.testo.split("\n", 1)[1]
            for prefisso in (f"{f.comma}. [...] ", f"{f.comma}. "):
                if riga.startswith(prefisso):
                    parti[(f.articolo, f.comma)].append(riga.removeprefix(prefisso))
                    break
            else:
                pytest.fail(f"{f.id}: prefisso inatteso")
    for articolo in decreto.articoli:
        for comma in articolo.commi:
            if (articolo.numero, comma.numero) in COMMI_LUNGHI:
                unite = " ".join(parti[(articolo.numero, comma.numero)])
                assert unite.split() == comma.testo.split(), f"art. {articolo.numero} c.{comma.numero}"


def test_allegati_conservano_le_righe(decreto: Decreto, frammenti: list[Frammento]) -> None:
    righe_per_allegato: dict[str, list[str]] = defaultdict(list)
    for f in frammenti:
        if f.allegato is not None:
            righe_per_allegato[f.allegato] += f.testo.split("\n")[1:]  # senza l'intestazione
    for allegato in decreto.allegati:
        if allegato.abrogato or allegato.solo_immagini:
            continue
        attese = [riga for riga in allegato.testo.split("\n") if riga.strip()]
        assert righe_per_allegato[allegato.numero] == attese, f"Allegato {allegato.numero}"


# --- Comando di controllo (python -m retrieval.ingest.chunk) -----------------------------


def test_main_conteggi(capsys: pytest.CaptureFixture[str]) -> None:
    main([])
    uscita = capsys.readouterr().out
    assert any(riga.startswith("Frammenti: ") for riga in uscita.splitlines())
    assert "art2_c1_a" in uscita  # nell'elenco di quelli oltre il limite


def test_main_id(capsys: pytest.CaptureFixture[str]) -> None:
    main(["--id", "art2_c1_aa"])
    assert "fonte: D.Lgs. 81/2008, art. 2, comma 1, lettera aa)" in capsys.readouterr().out


def test_main_articolo(capsys: pytest.CaptureFixture[str]) -> None:
    main(["--articolo", "29"])
    uscita = capsys.readouterr().out
    assert "art29_c7_a" in uscita
    assert "art29_c7_c" not in uscita


def test_main_id_inesistente(capsys: pytest.CaptureFixture[str]) -> None:
    # Un valore sbagliato dà un messaggio, non un'eccezione.
    main(["--id", "art999_c1"])
    assert "Frammento art999_c1 non trovato." in capsys.readouterr().out
    main(["--articolo", "999"])
    assert "Articolo 999 non trovato." in capsys.readouterr().out

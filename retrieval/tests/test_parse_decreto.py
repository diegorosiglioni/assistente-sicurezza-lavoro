"""Test del parser sul file VERO (data/raw/dlgs81_2008_akn.xml).

I valori attesi non vengono dal parser: sono i valori del contratto (TITOLI_VALIDI, ALLEGATI_VALIDI),
conteggi fatti sul file e metadati già verificati a mano su Normattiva per il mock.
Se uno di questi test fallisce si cerca la causa (systematic-debugging): mai adattare il test al risultato.
"""

import re

import pytest

from retrieval.ingest.parse import (
    ALLEGATI_SOLO_IMMAGINI,
    PERCORSO_PREDEFINITO,
    Articolo,
    Comma,
    Decreto,
    leggi_decreto,
    main,
)
from retrieval.search import ALLEGATI_VALIDI, TITOLI_VALIDI


@pytest.fixture(scope="module")
def decreto() -> Decreto:
    """Il decreto letto una sola volta per tutti i test del file (scope="module")."""
    return leggi_decreto(PERCORSO_PREDEFINITO)


def _articolo(decreto: Decreto, numero: str) -> Articolo:
    return next(a for a in decreto.articoli if a.numero == numero)


def _comma(articolo: Articolo, numero: str) -> Comma:
    return next(c for c in articolo.commi if c.numero == numero)


def _tutti_i_testi(decreto: Decreto) -> list[str]:
    """Ogni testo del decreto: allegati, rubriche, commi e lettere."""
    testi = [a.testo for a in decreto.allegati]
    for articolo in decreto.articoli:
        testi.append(articolo.rubrica)
        for comma in articolo.commi:
            testi.append(comma.testo)
            testi.extend(lettera.testo for lettera in comma.lettere)
    return testi


def test_titoli_come_nel_contratto(decreto: Decreto) -> None:
    # dict.fromkeys tiene i valori distinti nell'ordine in cui compaiono.
    assert list(dict.fromkeys(a.titolo for a in decreto.articoli)) == TITOLI_VALIDI


def test_allegati_come_nel_contratto(decreto: Decreto) -> None:
    assert [a.numero for a in decreto.allegati] == ALLEGATI_VALIDI


def test_numero_articoli(decreto: Decreto) -> None:
    assert len(decreto.articoli) == 321
    # 6 articoli "ARTICOLO ABROGATO" (contati sul file il 2026-12-01; il design diceva 8 per errore).
    assert [a.numero for a in decreto.articoli if a.abrogato] == ["103", "166", "171", "179", "265", "303"]
    assert len({a.numero for a in decreto.articoli}) == 321  # numeri unici


def test_art20_come_nel_mock(decreto: Decreto) -> None:
    art = _articolo(decreto, "20")
    assert (art.titolo, art.titolo_nome) == ("I", "Principi comuni")
    assert (art.capo, art.capo_nome) == ("III", "Gestione della prevenzione nei luoghi di lavoro")
    assert (art.sezione, art.sezione_nome) == ("I", "Misure di tutela e obblighi")
    assert art.rubrica == "Obblighi dei lavoratori"
    assert art.commi[0].testo.startswith("Ogni lavoratore deve prendersi cura della propria salute")


def test_art73_comma_4(decreto: Decreto) -> None:
    art = _articolo(decreto, "73")
    assert (art.titolo, art.capo, art.sezione) == ("III", "I", None)
    assert "attrezzature in modo idoneo e sicuro" in _comma(art, "4").testo


def test_art37_comma_2_lettere(decreto: Decreto) -> None:
    assert [l.numero for l in _comma(_articolo(decreto, "37"), "2").lettere] == ["a", "b", "b-bis"]


def test_art208_lettere_riattaccate(decreto: Decreto) -> None:
    assert [l.numero for l in _comma(_articolo(decreto, "208"), "6").lettere] == list("abcdefg")


def test_art2_nota_tolta(decreto: Decreto) -> None:
    art = _articolo(decreto, "2")
    testi = [c.testo for c in art.commi] + [l.testo for c in art.commi for l in c.lettere]
    assert not any("AGGIORNAMENTO" in t for t in testi)


@pytest.mark.parametrize(
    ("articolo", "atteso"),
    [
        # Valori scritti a mano dalle intestazioni dei <chapter> dell'XML (num | heading), non dal parser.
        # Un <chapter> apre due livelli: "Capo IV | Disposizioni penali Sezione I SANZIONI".
        ("55", ("I", "IV", "Disposizioni penali", "I", "Sanzioni")),
        # Un nuovo Titolo azzera la sezione (prima: Capo IV, Sezione II). "Titolo II | ... Capo I ...".
        ("62", ("II", "I", "Disposizioni generali", None, None)),
        # Un nuovo Capo azzera la sezione (prima: Sezione VIII). "Capo III | Sanzioni".
        ("157", ("IV", "III", "Sanzioni", None, None)),
        # Sezione tra "((...))" con il punto finale: "((Sezione IV | Ponteggi in legname ... provvisionali.))".
        (
            "122",
            (
                "IV",
                "II",
                "Norme per la prevenzione degli infortuni sul lavoro nelle costruzioni e nei lavori in quota",
                "IV",
                "Ponteggi in legname e altre opere provvisionali",
            ),
        ),
        # Capo senza nome: "Titolo X | ESPOSIZIONE AD AGENTI BIOLOGICI Capo I".
        ("266", ("X", "I", None, None, None)),
        # Titolo senza capi, dopo il Capo IV del Titolo X: "((Titolo X-bis | PROTEZIONE ...))".
        ("286-bis", ("X-bis", None, None, None, None)),
        # Capo tra "((...))": "((Capo III | Sanzioni))".
        ("297", ("XI", "III", "Sanzioni", None, None)),
    ],
)
def test_posizione_nei_livelli(decreto: Decreto, articolo: str, atteso: tuple[str | None, ...]) -> None:
    art = _articolo(decreto, articolo)
    assert (art.titolo, art.capo, art.capo_nome, art.sezione, art.sezione_nome) == atteso


def test_art138_tiene_il_valore_modificato(decreto: Decreto) -> None:
    # XML: "non superiore a <ins>((20))</ins> centimetri." -> "((20))" è un valore, non esiste una nota 20.
    assert "non superiore a 20 centimetri" in _comma(_articolo(decreto, "138"), "2").testo


def test_allegato_I_bis_tiene_il_valore_modificato(decreto: Decreto) -> None:
    # Tabella della patente a crediti: la fattispecie 21 toglie "((5))" crediti; la riga dopo è la 22.
    allegato = next(a for a in decreto.allegati if a.numero == "I-bis")
    assert "per ciascun lavoratore:\n5\n22\n" in allegato.testo


def test_avvisi_del_file_vero(decreto: Decreto) -> None:
    # Esattamente 3 avvisi, tutti verificati a mano sull'XML il 2026-12-01: la Sezione II senza Sezione I
    # (Titolo IX, Capo II) e i due "((N))" senza nota, tenuti come valori. Un avviso nuovo va guardato.
    assert len(decreto.avvisi) == 3
    assert any("Titolo IX" in avviso for avviso in decreto.avvisi)
    assert any(avviso.startswith("art. 138: ((20))") for avviso in decreto.avvisi)
    assert any(avviso.startswith("allegato I-bis: ((5))") for avviso in decreto.avvisi)


@pytest.mark.parametrize(
    ("articolo", "comma", "fine"),
    [
        ("137", "1", "elementi inefficienti."),  # XML: "inefficienti. ((6))", nota 6 nell'articolo
        ("232", "1", "politiche sociali."),  # XML: "sociali. ((59))", nota 59
        ("30", "5-ter", "bilancio dell'INAIL."),  # XML: "INAIL. ((70))", nota 70
    ],
)
def test_rinvii_a_nota_tolti(decreto: Decreto, articolo: str, comma: str, fine: str) -> None:
    assert _comma(_articolo(decreto, articolo), comma).testo.endswith(fine)


def test_art233_sezione_mancante(decreto: Decreto) -> None:
    art = _articolo(decreto, "233")
    assert (art.titolo, art.capo, art.sezione) == ("IX", "II", None)
    assert any("Titolo IX" in avviso for avviso in decreto.avvisi)


def test_testo_pulito(decreto: Decreto) -> None:
    rimasti: set[str] = set()
    for testo in _tutti_i_testi(decreto):
        assert "((" not in testo and "))" not in testo
        assert "AGGIORNAMENTO (" not in testo
        # Vocale + apostrofo non seguito da lettera, anche nelle parole di una lettera ("e'", "c'e'"),
        # e anche dopo una vocale già accentata ("attività'": accento convertito ma apostrofo rimasto).
        rimasti.update(
            m.lower() for m in re.findall(r"(\w*[aeiouàèéìòù])'(?![A-Za-z])", testo, re.IGNORECASE)
        )
    # "attività": refuso dell'originale nell'Allegato XXXV ("dell'attivita'' svolta", due apostrofi),
    # lasciato com'è come "gru'" e "occorrere'".
    assert rimasti <= {"po", "gru", "autogru", "occorrere", "raccomandato", "attività"}


def test_allegati_speciali(decreto: Decreto) -> None:
    assert {a.numero for a in decreto.allegati if a.solo_immagini} == ALLEGATI_SOLO_IMMAGINI
    assert [a.numero for a in decreto.allegati if a.abrogato] == ["XXXIX"]
    nomi = {a.numero: a.nome for a in decreto.allegati}
    assert nomi["VI"] == "Disposizioni concernenti l'uso delle attrezzature di lavoro"
    assert nomi["XVII"] == "Idoneità tecnico professionale"


def test_comando_di_controllo(capsys: pytest.CaptureFixture[str]) -> None:
    # capsys cattura ciò che main() stampa, così il test può leggerlo.
    main(["--articolo", "73"])
    uscita = capsys.readouterr().out
    assert "Articoli: 321" in uscita
    assert "Allegati: 55" in uscita
    assert "Art. 73 - Informazione, formazione e addestramento" in uscita

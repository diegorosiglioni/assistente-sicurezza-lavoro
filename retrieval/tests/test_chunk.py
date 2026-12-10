"""Test unitari di chunk.py su articoli e allegati costruiti a mano.

I valori attesi sono scritti qui, non presi dal parser né da chunk.py: così un test dice cosa
DEVE uscire (formati del contratto, docs/contratti.md su main), non cosa esce oggi.
"""

from dataclasses import FrozenInstanceError, fields

import pytest

from retrieval.ingest.chunk import (
    LIMITE_CARATTERI,
    Frammento,
    crea_frammenti,
    dividi_in_frasi,
    dividi_in_parti,
    frammenti_allegato,
    frammenti_articolo,
    raggruppa,
)
from retrieval.ingest.parse import Allegato, Articolo, Comma, Decreto, Lettera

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
        "articolo", "articolo_rubrica", "comma", "allegato", "fonte", "url", "versione",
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


# --- Divisione dei testi lunghi ---------------------------------------------------------


def test_raggruppa_entro_lo_spazio() -> None:
    # "aaa bbb" sono 7 caratteri: ci stanno; aggiungere " ccc" porterebbe a 11.
    assert raggruppa(["aaa", "bbb", "ccc"], 7, " ") == ["aaa bbb", "ccc"]


def test_raggruppa_pezzo_troppo_lungo() -> None:
    # Un pezzo più lungo dello spazio sta da solo e non "trascina" il successivo.
    assert raggruppa(["aaaaaaaaaa", "b"], 5, " ") == ["aaaaaaaaaa", "b"]


def test_dividi_in_frasi() -> None:
    # Si taglia dopo . ; : se poi viene una maiuscola, una virgoletta o un marcatore di lettera ("c) ").
    assert dividi_in_frasi("Uno. Due; Tre: «Quattro» b) cinque; c) sei.") == [
        "Uno.",
        "Due;",
        "Tre:",
        "«Quattro» b) cinque;",
        "c) sei.",
    ]


def test_frasi_non_divise() -> None:
    # Abbreviazioni seguite da una cifra o da una minuscola qualunque non chiudono la frase.
    testo = "Visto il D.Lgs. 81, art. 3, lettera a) del decreto, ecc. e altro."
    assert dividi_in_frasi(testo) == [testo]


def test_frase_lunga_divisa_alle_virgole() -> None:
    assert dividi_in_parti("alfa beta, gamma delta, epsilon.", 12) == [
        "alfa beta,",
        "gamma delta,",
        "epsilon.",
    ]


def test_pezzo_lungo_diviso_tra_parole() -> None:
    assert dividi_in_parti("parolalunga altraparola fine", 12) == ["parolalunga", "altraparola", "fine"]


def test_parola_piu_lunga_dello_spazio() -> None:
    # Una "parola" più lunga dello spazio (es. un indirizzo web) resta intera: nessun ciclo infinito.
    assert dividi_in_parti("supercalifragilistico breve", 5) == ["supercalifragilistico", "breve"]


def test_comma_lungo_in_parti() -> None:
    testo_comma = " ".join(f"Frase numero {i} del comma lungo." for i in range(80))
    articolo = _articolo("19", "Obblighi del preposto", [Comma("1", testo_comma, [])])
    frammenti = frammenti_articolo(articolo)
    n = len(frammenti)
    assert n >= 2
    assert [f.id for f in frammenti] == [f"art19_c1_p{k}" for k in range(1, n + 1)]
    for f in frammenti:
        assert f.fonte == "D.Lgs. 81/2008, art. 19, comma 1"  # la fonte cita il comma, non la parte
        assert len(f.testo) <= LIMITE_CARATTERI
    assert frammenti[0].testo.startswith("Art. 19 - Obblighi del preposto\n1. Frase numero 0 ")
    assert frammenti[1].testo.startswith("Art. 19 - Obblighi del preposto\n1. [...] Frase numero ")
    # Togliendo intestazione e prefisso, le parti unite ridanno il comma (a meno degli spazi nei tagli).
    parti = []
    for f in frammenti:
        riga = f.testo.split("\n", 1)[1]
        prefisso = "1. [...] " if riga.startswith("1. [...] ") else "1. "
        parti.append(riga.removeprefix(prefisso))
    assert " ".join(parti).split() == testo_comma.split()


def test_limite_compreso() -> None:
    # Intestazione "Art. 9 - R\n1. " = 14 caratteri: con 1.486 caratteri di testo si arriva a 1.500 esatti.
    articolo = _articolo("9", "R", [Comma("1", "a" * 1486, [])])
    assert [f.id for f in frammenti_articolo(articolo)] == ["art9_c1"]
    # 1.499 caratteri di testo (1.513 in tutto): oltre il limite, due parti.
    articolo = _articolo("9", "R", [Comma("1", ("abcd " * 300).strip(), [])])
    assert [f.id for f in frammenti_articolo(articolo)] == ["art9_c1_p1", "art9_c1_p2"]


def test_comma_senza_numero_lungo_resta_intero() -> None:
    # Il contratto non ha un formato di id per le parti di un comma senza numero ("art5"): diviso, darebbe
    # id duplicati (in Qdrant l'ultimo sovrascrive gli altri). Resta un frammento solo. Oggi non succede.
    articolo = _articolo("5", "R", [Comma(None, ("abcd " * 400).strip(), [])])
    assert [f.id for f in frammenti_articolo(articolo)] == ["art5"]


def test_comma_senza_numero_con_lettere() -> None:
    # Stesso motivo del test sopra: un frammento per lettera darebbe id tutti "art5" (il contratto non ha un
    # formato per le lettere di un comma senza numero). Resta un frammento solo con introduzione e lettere,
    # senza le lettere soppresse. Oggi non succede: il parser attacca al comma precedente una lettera
    # finita in un paragrafo a sé, anche se quel comma non ha numero (revisione finale, importante 1).
    lettere = [Lettera("a", "prima;"), _SOPPRESSA, Lettera("b", "seconda.")]
    frammenti = frammenti_articolo(_articolo("5", "R", [Comma(None, "Si intende per:", lettere)]))
    assert [f.id for f in frammenti] == ["art5"]
    assert frammenti[0].testo == "Art. 5 - R\nSi intende per:\na) prima;\nb) seconda."
    assert frammenti[0].fonte == "D.Lgs. 81/2008, art. 5"


# --- Allegati ---------------------------------------------------------------------------


def _allegato(
    numero: str, nome: str | None, testo: str, abrogato: bool = False, solo_immagini: bool = False
) -> Allegato:
    return Allegato(numero=numero, nome=nome, testo=testo, abrogato=abrogato, solo_immagini=solo_immagini)


def test_allegato_a_blocchi() -> None:
    righe = [f"riga {i} " + "x" * 90 for i in range(40)]
    testo = "1. AMBIENTI DI LAVORO\n\n" + "\n".join(righe)
    frammenti = frammenti_allegato(_allegato("IV", "Requisiti dei luoghi di lavoro", testo))
    n = len(frammenti)
    assert n >= 2
    assert [f.id for f in frammenti] == [f"allIV_p{k}" for k in range(1, n + 1)]
    righe_dei_blocchi: list[str] = []
    for f in frammenti:
        assert f.testo.startswith("Allegato IV - Requisiti dei luoghi di lavoro\n")
        assert "\n\n" not in f.testo  # le righe vuote si saltano
        assert len(f.testo) <= LIMITE_CARATTERI
        righe_dei_blocchi += f.testo.split("\n")[1:]
        assert f.fonte == "D.Lgs. 81/2008, Allegato IV"
        assert f.allegato == "IV"
        metadati_degli_articoli = (
            f.url, f.titolo, f.titolo_nome, f.capo, f.capo_nome, f.sezione, f.sezione_nome,
            f.articolo, f.articolo_rubrica, f.comma,
        )  # fmt: skip
        assert metadati_degli_articoli == (None,) * 10
    # Nessuna riga persa né spezzata, nello stesso ordine.
    assert righe_dei_blocchi == ["1. AMBIENTI DI LAVORO", *righe]


def test_allegato_senza_nome() -> None:
    frammento = frammenti_allegato(_allegato("XX", None, "Riga."))[0]
    assert frammento.testo == "Allegato XX\nRiga."


def test_riga_piu_lunga_del_limite() -> None:
    # Una riga non si spezza mai: se è più lunga del limite resta da sola in un blocco.
    frammenti = frammenti_allegato(_allegato("V", "R", "corta\n" + "y" * 2000 + "\nfinale"))
    assert len(frammenti) == 3
    assert frammenti[1].testo == "Allegato V - R\n" + "y" * 2000


def test_allegato_escluso() -> None:
    assert frammenti_allegato(_allegato("XXXIX", "R", "Testo.", abrogato=True)) == []
    assert frammenti_allegato(_allegato("VII", "R", "Testo.", solo_immagini=True)) == []


def test_allegato_vuoto() -> None:
    assert frammenti_allegato(_allegato("V", "R", "\n\n")) == []


def test_id_allegato_bis() -> None:
    assert frammenti_allegato(_allegato("I-bis", "R", "Riga."))[0].id == "allI-bis_p1"


def test_crea_frammenti_ordine() -> None:
    # Prima gli articoli, poi gli allegati; l'articolo abrogato non dà frammenti.
    decreto = Decreto(
        articoli=[
            _articolo("73", "R", [Comma("1", "Testo.", [])]),
            _articolo("74", "R", [Comma("1", "Testo.", [])], abrogato=True),
        ],
        allegati=[_allegato("IV", "R", "Riga.")],
        avvisi=[],
        versione="2026-04-07",
    )
    assert [f.id for f in crea_frammenti(decreto)] == ["art73_c1", "allIV_p1"]


def test_crea_frammenti_versione() -> None:
    # La versione del decreto arriva in ogni frammento, sia di articolo sia di allegato.
    decreto = Decreto(
        articoli=[_articolo("73", "R", [Comma("1", "Testo.", [])])],
        allegati=[_allegato("IV", "R", "Riga.")],
        avvisi=[],
        versione="2026-04-07",
    )
    assert {f.versione for f in crea_frammenti(decreto)} == {"2026-04-07"}


def test_id_ripetuti_errore() -> None:
    # Due commi senza numero nello stesso articolo darebbero due "art5": in Qdrant il secondo sovrascriverebbe
    # il primo, perdendo testo in silenzio. Meglio fermare l'ingestion con gli id ripetuti nel messaggio.
    # Oggi non succede (il parser lo segnala solo con un avviso; revisione finale, importante 1).
    commi = [Comma(None, "Primo.", []), Comma(None, "Secondo.", [])]
    decreto = Decreto(articoli=[_articolo("5", "R", commi)], allegati=[], avvisi=[], versione="2026-04-07")
    with pytest.raises(ValueError, match="art5"):
        crea_frammenti(decreto)

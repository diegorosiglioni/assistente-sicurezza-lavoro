"""Test del controllo delle citazioni e della costruzione delle fonti."""

import pytest

from agent.citazioni import Citazione, estrai_citazioni, verifica

A = lambda articolo, comma=None: Citazione(articolo=articolo, comma=comma)  # noqa: E731
ALL = lambda x: Citazione(allegato=x)  # noqa: E731


@pytest.mark.parametrize("testo, attese", [
    ("Secondo l'art. 37, comma 1, il datore di lavoro...", [A("37", "1")]),
    ("art. 73 comma 4 e art. 71", [A("73", "4"), A("71")]),
    ("l'articolo 37 prevede", [A("37")]),
    ("Gli artt. 36 e 37 disciplinano", [A("36"), A("37")]),
    ("articoli 18, 37 e 73", [A("18"), A("37"), A("73")]),
    ("art. 37, commi 1 e 2", [A("37", "1"), A("37", "2")]),
    ("il comma 2 dell'art. 37", [A("37", "2")]),
    ("il comma 4 dell’articolo 73", [A("73", "4")]),
    ("art. 73-bis, comma 4-bis", [A("73-bis", "4-bis")]),
    ("Art. 3 bis", [A("3-bis")]),
    ("Si veda l'Allegato VI, punto 1.3", [ALL("VI")]),
    ("allegati XLIII-bis e 3B", [ALL("XLIII-bis"), ALL("3B")]),
    ("**art. 37, comma 1** e Allegato VI", [A("37", "1"), ALL("VI")]),
    ("D.Lgs. 81/2008, art. 73, comma 5", [A("73", "5")]),
    ("art. 37 e art. 37, comma 1", [A("37"), A("37", "1")]),
    ("Nessun riferimento normativo qui, solo 37 corsi e 2 commi.", []),
    ("L'allegato illustra", []),
])
def test_estrai_citazioni(testo, attese):
    assert estrai_citazioni(testo) == attese


PASSAGGI = [
    {"articolo": "37", "comma": "1", "allegato": None, "fonte": "D.Lgs. 81/2008, art. 37, comma 1", "url": "u37-1"},
    {"articolo": "37", "comma": "2", "allegato": None, "fonte": "D.Lgs. 81/2008, art. 37, comma 2", "url": None},
    {"articolo": "73", "comma": "4", "allegato": None, "fonte": "D.Lgs. 81/2008, art. 73, comma 4", "url": "u73-4"},
    {"articolo": None, "comma": None, "allegato": "VI", "fonte": "D.Lgs. 81/2008, Allegato VI, punto 1.3", "url": "uVI"},
]


def test_verifica_costruisce_le_fonti_nell_ordine_di_citazione():
    fonti, non_verificate = verifica("Vedi art. 73, comma 4 e l'art. 37, comma 2; inoltre l'Allegato VI.", PASSAGGI)
    assert non_verificate == []
    assert fonti == [
        {"documento": "D.Lgs. 81/2008", "sezione": "art. 73, comma 4", "url": "u73-4"},
        {"documento": "D.Lgs. 81/2008", "sezione": "art. 37, comma 2", "url": None},
        {"documento": "D.Lgs. 81/2008", "sezione": "Allegato VI, punto 1.3", "url": "uVI"},
    ]


def test_articolo_senza_comma_usa_tutti_i_commi_trovati_senza_duplicati():
    fonti, _ = verifica("L'art. 37 e poi ancora l'art. 37, comma 1.", PASSAGGI)
    assert [f["sezione"] for f in fonti] == ["art. 37, comma 1", "art. 37, comma 2"]


def test_citazioni_non_presenti_nei_passaggi():
    fonti, non_verificate = verifica("Art. 37, comma 3; art. 18; Allegato XXXIII; art. 73, comma 4.", PASSAGGI)
    assert [str(c) for c in non_verificate] == ["art. 37, comma 3", "art. 18", "Allegato XXXIII"]
    assert [f["sezione"] for f in fonti] == ["art. 73, comma 4"]


def test_senza_passaggi_ogni_citazione_e_non_verificata():
    fonti, non_verificate = verifica("art. 37", [])
    assert fonti == [] and non_verificate == [A("37")]


def test_nessuna_avvertenza_aggiunta_dal_codice():
    # L'avvertenza sul professionista è fissa nell'interfaccia (app), non in ogni risposta.
    import agent.citazioni as c
    assert not hasattr(c, "con_avvertenza") and not hasattr(c, "AVVERTENZA")


def test_commi_numerati_con_il_punto_e_lettere():
    # Contratto (PR #4): commi "3.1" (artt. 18 e 99) e fonti con la lettera ("art. 2, comma 1, lettera aa)").
    from agent.citazioni import Citazione, estrai_citazioni, verifica
    assert estrai_citazioni("Lo prevede l'art. 18, comma 3.1.") == [Citazione(articolo="18", comma="3.1")]
    assert estrai_citazioni("Il comma 3.1 dell'art. 18 lo dice.") == [Citazione(articolo="18", comma="3.1")]
    assert estrai_citazioni("Vedi art. 37, comma 2. Il datore...") == [Citazione(articolo="37", comma="2")]
    passaggi = [{"fonte": "D.Lgs. 81/2008, art. 18, comma 3.1", "articolo": "18", "comma": "3.1", "url": None},
                {"fonte": "D.Lgs. 81/2008, art. 2, comma 1, lettera aa)", "articolo": "2", "comma": "1", "url": None}]
    fonti, non_verificate = verifica("Art. 18, comma 3.1 e art. 2, comma 1, lettera aa).", passaggi)
    assert [f["sezione"] for f in fonti] == ["art. 18, comma 3.1", "art. 2, comma 1, lettera aa)"]
    assert non_verificate == []

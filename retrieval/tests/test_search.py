"""Test di cerca_normativa (retrieval/search.py) rispetto al contratto (docs/contratti.md, sezione 1)."""

from retrieval.search import ALLEGATI_VALIDI, TITOLI_VALIDI

# --- Valori validi dei filtri -------------------------------------------------------------


def test_titoli_validi():
    # 14 titoli: da I a XIII più il X-bis, subito dopo il X (ordine del decreto).
    assert len(TITOLI_VALIDI) == 14
    assert TITOLI_VALIDI[0] == "I" and TITOLI_VALIDI[-1] == "XIII"
    assert TITOLI_VALIDI.index("X-bis") == TITOLI_VALIDI.index("X") + 1


def test_allegati_validi():
    # 55 allegati, senza doppioni; l'allegato III vigente è diviso in 3A e 3B.
    assert len(ALLEGATI_VALIDI) == len(set(ALLEGATI_VALIDI)) == 55
    assert ALLEGATI_VALIDI[:5] == ["I", "I-bis", "II", "3A", "3B"]
    assert ALLEGATI_VALIDI[-1] == "LI"
    assert {"XLIII-bis", "XLIII-ter"} <= set(ALLEGATI_VALIDI) and "III" not in ALLEGATI_VALIDI

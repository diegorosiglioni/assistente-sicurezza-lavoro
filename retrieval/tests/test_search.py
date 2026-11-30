"""Test di cerca_normativa (retrieval/search.py) rispetto al contratto (docs/contratti.md, sezione 1)."""

import pytest

from retrieval.search import ALLEGATI_VALIDI, TITOLI_VALIDI, cerca_normativa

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


# --- Compito 2: forma della risposta e PARAMETRI_NON_VALIDI ---------------------------------

def test_risposta_ha_le_chiavi_del_contratto():
    r = cerca_normativa("formazione")
    assert set(r) == {"query", "filtri", "risultati", "errore"}
    assert r["filtri"] == {"titolo": None, "allegato": None}


@pytest.mark.parametrize("query", ["", "   ", None, 42])
def test_query_vuota_o_non_stringa(query):
    r = cerca_normativa(query)
    assert r["errore"]["codice"] == "PARAMETRI_NON_VALIDI" and r["risultati"] == []


@pytest.mark.parametrize("k", [0, 21, -1, "5", 2.5, True])
def test_k_fuori_intervallo_o_non_intero(k):
    # True è escluso di proposito: in Python bool è una sottoclasse di int (True == 1).
    assert cerca_normativa("formazione", k=k)["errore"]["codice"] == "PARAMETRI_NON_VALIDI"


@pytest.mark.parametrize("k", [1, 20])
def test_k_agli_estremi_accettato(k):
    assert cerca_normativa("formazione", k=k)["errore"] is None


def test_titolo_e_allegato_insieme():
    r = cerca_normativa("formazione", titolo="III", allegato="VI")
    assert r["errore"]["codice"] == "PARAMETRI_NON_VALIDI"
    assert set(r["errore"]) == {"codice", "messaggio"}


# --- Compito 3: filtri e FILTRO_NON_VALIDO --------------------------------------------------


@pytest.mark.parametrize("ricevuto,canonico", [(" iii ", "III"), ("x-BIS", "X-bis")])
def test_titolo_normalizzato(ricevuto, canonico):
    r = cerca_normativa("formazione", titolo=ricevuto)
    assert r["errore"] is None or r["errore"]["codice"] == "NESSUN_RISULTATO"
    assert r["filtri"] == {"titolo": canonico, "allegato": None}


def test_allegato_normalizzato():
    assert cerca_normativa("valori", allegato="xliii-TER")["filtri"]["allegato"] == "XLIII-ter"


@pytest.mark.parametrize("vuoto", ["", "  "])
def test_filtro_vuoto_equivale_a_nessun_filtro(vuoto):
    r = cerca_normativa("attrezzature", titolo=vuoto, allegato="VI")
    assert r["errore"] is None
    assert r["filtri"] == {"titolo": None, "allegato": "VI"}


@pytest.mark.parametrize("titolo", ["XIV", "3", 3, "ABC"])
def test_titolo_inesistente(titolo):
    e = cerca_normativa("formazione", titolo=titolo)["errore"]
    assert e["codice"] == "FILTRO_NON_VALIDO" and e["valori_validi"] == TITOLI_VALIDI


@pytest.mark.parametrize("allegato", ["LII", "III"])
def test_allegato_inesistente(allegato):
    e = cerca_normativa("formazione", allegato=allegato)["errore"]
    assert e["codice"] == "FILTRO_NON_VALIDO" and e["valori_validi"] == ALLEGATI_VALIDI

"""Test di cerca_normativa (retrieval/search.py) rispetto al contratto (docs/contratti.md, sezione 1)."""

import pytest

from retrieval.search import _FRAMMENTI, ALLEGATI_VALIDI, TITOLI_VALIDI, cerca_normativa

# Campi di ogni risultato, come da contratto.
CAMPI = {"id", "testo", "titolo", "titolo_nome", "capo", "capo_nome", "sezione", "sezione_nome",
         "articolo", "articolo_rubrica", "comma", "allegato", "fonte", "url", "punteggio"}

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


# --- Compito 4: corpus vero, punteggio e ricerca --------------------------------------------


def test_corpus_rispetta_il_contratto():
    assert len(_FRAMMENTI) == 10
    for f in _FRAMMENTI:
        assert set(f) == CAMPI - {"punteggio"}
        assert "((" not in f["testo"] and "))" not in f["testo"]
        if f["allegato"] is None:
            assert f["id"] == f"art{f['articolo']}_c{f['comma']}"
            assert f["fonte"] == f"D.Lgs. 81/2008, art. {f['articolo']}, comma {f['comma']}"
            assert f["testo"].startswith(f"Art. {f['articolo']} - {f['articolo_rubrica']}\n{f['comma']}.")
        else:
            assert f["id"].startswith(f"all{f['allegato']}_p") and f["titolo"] is None


def test_testo_verbatim_art73_c4():
    f = next(x for x in _FRAMMENTI if x["id"] == "art73_c4")
    assert "conoscenze e responsabilita' particolari di cui all'articolo 71, comma 7" in f["testo"]


def test_carrello_elevatore_trova_art73():
    r = cerca_normativa("formazione carrello elevatore")
    ids = [x["id"] for x in r["risultati"]]
    assert r["errore"] is None and "art73_c4" in ids and "art71_c7" in ids
    assert all(set(x) == CAMPI for x in r["risultati"])
    assert all("carrello" not in x["testo"].lower() for x in r["risultati"])  # parole chiave mai restituite


def test_risultati_ordinati_e_sopra_soglia():
    p = [x["punteggio"] for x in cerca_normativa("formazione dei lavoratori")["risultati"]]
    assert len(p) >= 2 and p == sorted(p, reverse=True) and min(p) >= 0.45


def test_filtro_titolo_applicato():
    r = cerca_normativa("formazione lavoratori", titolo="III")
    assert r["risultati"] and all(x["titolo"] == "III" for x in r["risultati"])


def test_filtro_allegato_applicato():
    r = cerca_normativa("attrezzature di lavoro", allegato="VI")
    assert [x["id"] for x in r["risultati"]] == ["allVI_p1"]


def test_sezione_valorizzata():
    r = cerca_normativa("formazione lavoratori", titolo="I")
    art37 = next(x for x in r["risultati"] if x["id"] == "art37_c1")
    assert art37["sezione"] == "IV"


def test_k_limita_i_risultati():
    assert len(cerca_normativa("formazione lavoratori", k=1)["risultati"]) == 1


def test_corpus_non_modificato():
    cerca_normativa("formazione carrello elevatore")
    assert all("punteggio" not in f for f in _FRAMMENTI)


# --- Compito 5: soglia configurabile e NESSUN_RISULTATO -------------------------------------


def test_domanda_fuori_tema_bloccata_dalla_soglia():
    # Verifica lo STRUMENTO: anche se l'agente cerca quando non dovrebbe, la soglia non restituisce nulla.
    r = cerca_normativa("come si prepara la carbonara")
    assert r["risultati"] == [] and r["errore"]["codice"] == "NESSUN_RISULTATO"
    assert "soglia 0.45" in r["errore"]["messaggio"]


def test_domanda_pertinente_ma_non_coperta():
    # Caso realistico: l'agente fa bene a cercare, ma il D.Lgs. 81/2008 non contiene la risposta.
    assert cerca_normativa("Quanti giorni di ferie spettano?")["errore"]["codice"] == "NESSUN_RISULTATO"


def test_solo_parole_vuote():
    assert cerca_normativa("il di la")["errore"]["codice"] == "NESSUN_RISULTATO"


def test_allegato_valido_senza_frammenti():
    e = cerca_normativa("attrezzature", allegato="VII")["errore"]
    assert e["codice"] == "NESSUN_RISULTATO" and "punteggio massimo 0.00" in e["messaggio"]


def test_soglia_da_variabile_ambiente(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", "1.01")
    r = cerca_normativa("formazione carrello elevatore")
    assert r["errore"]["codice"] == "NESSUN_RISULTATO" and "< soglia 1.01" in r["errore"]["messaggio"]


@pytest.mark.parametrize("valore", ["abc", "nan", ""])
def test_soglia_non_numerica_usa_predefinita(monkeypatch, valore):
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", valore)
    assert cerca_normativa("formazione carrello elevatore")["errore"] is None


# --- Compito 6: guasto simulato (SERVIZIO_NON_DISPONIBILE) ----------------------------------


def test_guasto_simulato(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_MOCK_GUASTO", "1")
    r = cerca_normativa("formazione carrello elevatore")
    assert r["errore"]["codice"] == "SERVIZIO_NON_DISPONIBILE" and r["risultati"] == []


def test_parametri_controllati_prima_del_guasto(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_MOCK_GUASTO", "1")
    assert cerca_normativa("")["errore"]["codice"] == "PARAMETRI_NON_VALIDI"


def test_guasto_disattivato_con_valore_diverso_da_1(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_MOCK_GUASTO", "0")
    assert cerca_normativa("formazione carrello elevatore")["errore"] is None

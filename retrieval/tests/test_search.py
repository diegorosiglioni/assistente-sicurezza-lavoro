"""Test di cerca_normativa (retrieval/search.py) rispetto al contratto (docs/contratti.md, sezione 1)."""

import logging

import pytest
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

from retrieval import divisione, rerank, riscrittura, search
from retrieval.configurazione import ErroreConfigurazione
from retrieval.embedding import ErroreEmbedding
from retrieval.ingest.index import indicizza
from retrieval.search import ALLEGATI_VALIDI, TITOLI_VALIDI, cerca_normativa
from retrieval.tests.finti import FRAMMENTI_FINTI, METADATI_FINTI, embedding_finto

# Il vero _crea_client, preso all'import: la fixture qui sotto lo sostituisce in ogni test.
_CREA_CLIENT_VERO = search._crea_client
# La vera _cerca_piu, presa all'import: la spia dei test del reranker e della riscrittura la chiama dopo aver
# registrato k. È _cerca_piu e non _cerca perché cerca_normativa chiama lei (una o più query).
_CERCA_PIU_VERA = search._cerca_piu

# Campi di ogni risultato, come da contratto.
CAMPI = {"id", "testo", "titolo", "titolo_nome", "capo", "capo_nome", "sezione", "sezione_nome",
         "articolo", "articolo_rubrica", "comma", "allegato", "fonte", "url", "versione", "punteggio"}


@pytest.fixture(autouse=True)
def servizi_finti(monkeypatch):
    """Per OGNI test: Qdrant in memoria con i 5 frammenti finti ed embedding finto (niente servizi veri).

    search.py crea il client con _crea_client() e calcola l'embedding con calcola_embedding():
    li sostituiamo entrambi. Un test può poi cambiarli di nuovo (es. un embedding che solleva).
    """
    monkeypatch.setenv("QDRANT_COLLECTION", "prova")
    monkeypatch.setenv("EMBEDDING_MODEL", METADATI_FINTI["modello_embedding"])  # lo stesso della collezione
    client = QdrantClient(":memory:")
    indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, metadati=METADATI_FINTI)
    monkeypatch.setattr(search, "_crea_client", lambda: client)
    monkeypatch.setattr(search, "calcola_embedding", lambda testi, timeout: embedding_finto(testi))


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


# --- Ricerca vera: embedding + Qdrant (con i servizi finti della fixture) ------------------
# Punteggi calcolati a mano con embedding_finto (retrieval/tests/finti.py), es. "formazione":
#   query [1,0,0,0,0.1]; art37_c1 [1,0,0,0,0.1] → coseno 1.0;
#   art73_c4 [1,1,0,0,0.1] → 1.01 / (1.005 * 1.418) = 0.71; gli altri 0.01.


def test_risultati_ordinati_e_sopra_soglia():
    r = cerca_normativa("formazione")
    assert r["errore"] is None
    assert [x["id"] for x in r["risultati"]] == ["art37_c1", "art73_c4"]
    assert [x["punteggio"] for x in r["risultati"]] == [1.0, 0.71]
    assert set(r["risultati"][0]) == CAMPI


def test_risultato_ha_i_campi_del_frammento():
    # Il payload torna così com'è, più il punteggio.
    (primo, _) = cerca_normativa("formazione")["risultati"]
    assert primo["fonte"] == "fonte di art37_c1" and primo["titolo"] == "I" and primo["allegato"] is None


def test_filtro_titolo():
    r = cerca_normativa("formazione", titolo="III")
    assert [x["id"] for x in r["risultati"]] == ["art73_c4"]


def test_filtro_allegato():
    r = cerca_normativa("attrezzature", allegato="VI")
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("allVI_p1", 1.0)]


def test_k_limita():
    assert [x["id"] for x in cerca_normativa("formazione", k=1)["risultati"]] == ["art37_c1"]


def test_fuori_tema_nessun_risultato():
    # "carbonara" non contiene nessuna parola finta: [0,0,0,0,0.1]. Il massimo è con art37_c1:
    # 0.01 / (0.1 * 1.005) = 0.10 < 0.35.
    r = cerca_normativa("carbonara")
    assert r["risultati"] == []
    e = r["errore"]
    assert e["codice"] == "NESSUN_RISULTATO" and "0.10 < soglia 0.35" in e["messaggio"]


def test_allegato_senza_frammenti():
    # Allegato valido ma senza frammenti (nel decreto vero: solo immagini) → nessun punto trovato.
    e = cerca_normativa("formazione", allegato="VII")["errore"]
    assert e["codice"] == "NESSUN_RISULTATO" and "punteggio massimo 0.00" in e["messaggio"]


def test_soglia_da_variabile_ambiente(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", "1.01")
    e = cerca_normativa("formazione")["errore"]
    assert e["codice"] == "NESSUN_RISULTATO" and "soglia 1.01" in e["messaggio"]


@pytest.mark.parametrize("valore", ["abc", "nan", ""])
def test_soglia_non_numerica_usa_predefinita(monkeypatch, valore):
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", valore)
    assert cerca_normativa("formazione")["errore"] is None


def test_punteggio_negativo_diventa_zero(monkeypatch):
    # Vettore "opposto" a tutti i frammenti: coseni negativi, ma il contratto vuole 0..1.
    monkeypatch.setattr(search, "calcola_embedding", lambda testi, timeout: [[-1.0, 0.0, 0.0, 0.0, -0.1]])
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", "0")
    r = cerca_normativa("qualsiasi")
    assert r["risultati"] and all(x["punteggio"] >= 0.0 for x in r["risultati"])


# --- SERVIZIO_NON_DISPONIBILE e "mai eccezioni" ---------------------------------------------


def _servizio_non_disponibile(r: dict) -> str:
    """Controlla la forma dell'errore di servizio e ne restituisce il messaggio."""
    assert r["risultati"] == []
    assert r["errore"]["codice"] == "SERVIZIO_NON_DISPONIBILE"
    return r["errore"]["messaggio"]


def test_collezione_inesistente(monkeypatch):
    monkeypatch.setenv("QDRANT_COLLECTION", "altra")
    assert "ingestion" in _servizio_non_disponibile(cerca_normativa("formazione"))


def test_modello_diverso(monkeypatch):
    # La collezione della fixture è stata calcolata con "modello-finto": i vettori di un altro
    # modello non sono confrontabili, anche se avessero la stessa dimensione.
    monkeypatch.setenv("EMBEDDING_MODEL", "altro-modello")
    messaggio = _servizio_non_disponibile(cerca_normativa("formazione"))
    assert "modello-finto" in messaggio and "altro-modello" in messaggio and "ingestion" in messaggio


def test_collezione_senza_modello(monkeypatch):
    # Collezione creata prima di questo controllo (senza metadati): non si sa con quale modello.
    client = QdrantClient(":memory:")
    client.create_collection("prova", vectors_config=VectorParams(size=5, distance=Distance.COSINE))
    monkeypatch.setattr(search, "_crea_client", lambda: client)
    messaggio = _servizio_non_disponibile(cerca_normativa("formazione"))
    # "non indica il modello": distingue questo ramo da "collezione inesistente" e da "modello diverso",
    # che contengono anche loro la parola "ingestion".
    assert "non indica il modello" in messaggio and "ingestion" in messaggio


def test_modello_controllato_prima_dell_embedding(monkeypatch):
    # Con il modello sbagliato LM Studio non va nemmeno chiamato.
    monkeypatch.setenv("EMBEDDING_MODEL", "altro-modello")

    def embedding_vietato(testi, timeout):
        raise AssertionError("embedding chiamato")

    monkeypatch.setattr(search, "calcola_embedding", embedding_vietato)
    assert "altro-modello" in _servizio_non_disponibile(cerca_normativa("formazione"))


def test_variabile_mancante(monkeypatch):
    monkeypatch.delenv("QDRANT_COLLECTION")
    assert "QDRANT_COLLECTION" in _servizio_non_disponibile(cerca_normativa("formazione"))


def test_embedding_non_disponibile(monkeypatch):
    def guasto(testi, timeout):
        raise ErroreEmbedding("giù")

    monkeypatch.setattr(search, "calcola_embedding", guasto)
    assert "giù" in _servizio_non_disponibile(cerca_normativa("formazione"))


def test_client_senza_controllo_di_versione(monkeypatch):
    # Con check_compatibility attivo, ogni QdrantClient avvia un thread che chiede la versione al
    # server; search.py crea un client a OGNI ricerca: sarebbe una richiesta in più per domanda
    # (e un avviso in inglese a Qdrant spento). Registriamo gli argomenti senza creare client veri.
    ricevuti = {}

    class QdrantClientFinto:
        def __init__(self, **argomenti):
            ricevuti.update(argomenti)

    monkeypatch.setenv("QDRANT_URL", "http://qdrant:6333")
    monkeypatch.setattr(search, "QdrantClient", QdrantClientFinto)
    _CREA_CLIENT_VERO()
    assert ricevuti["url"] == "http://qdrant:6333"
    assert ricevuti.get("check_compatibility") is False


def test_qdrant_non_raggiungibile(monkeypatch):
    class QdrantSpento:
        def collection_exists(self, nome):
            raise ConnectionError("rifiutata")

    monkeypatch.setattr(search, "_crea_client", lambda: QdrantSpento())
    _servizio_non_disponibile(cerca_normativa("formazione"))


def test_collezione_incompatibile(monkeypatch):
    # Es. LM Studio ha caricato un altro modello ma EMBEDDING_MODEL ha il nome giusto (LM Studio usa
    # il modello caricato): il controllo del modello passa, la domanda ha 3 numeri, la collezione 5.
    monkeypatch.setattr(search, "calcola_embedding", lambda testi, timeout: [[1.0, 0.0, 0.0]])
    _servizio_non_disponibile(cerca_normativa("formazione"))


def test_mai_eccezioni(monkeypatch):
    # Un errore imprevisto in una parte qualsiasi (qui il controllo dei parametri) non deve uscire.
    def rotto(*argomenti):
        raise RuntimeError("imprevisto")

    monkeypatch.setattr(search, "_controlla_parametri", rotto)
    r = cerca_normativa("formazione")
    _servizio_non_disponibile(r)
    assert set(r) == {"query", "filtri", "risultati", "errore"}


def test_parametri_controllati_prima_del_servizio(monkeypatch):
    # Servizio non configurato, ma la query vuota si segnala per prima (ordine dei controlli).
    monkeypatch.delenv("QDRANT_COLLECTION")
    assert cerca_normativa("")["errore"]["codice"] == "PARAMETRI_NON_VALIDI"


# --- Riordino con il reranker (RERANK_BASE_URL, design della fase 3 §5) ----------------------
# Il reranker vero non serve: rerank.riordina è sostituita da una funzione che dà voti scelti
# dal test. Con "formazione" passano la soglia solo art37_c1 (coseno 1,0) e art73_c4 (0,71).


def _reranker_finto(monkeypatch, voti: dict[str, float]) -> list[tuple[str, list[str]]]:
    """Accende il reranker con voti scelti per testo; restituisce le chiamate ricevute (domanda, testi)."""
    monkeypatch.setenv("RERANK_BASE_URL", "http://rr-finto:8081/v1")
    chiamate = []

    def riordina_finta(domanda, testi):
        chiamate.append((domanda, list(testi)))
        return [voti[t] for t in testi]

    monkeypatch.setattr(rerank, "riordina", riordina_finta)
    return chiamate


def _spia_su_cerca(monkeypatch) -> list[int]:
    """Sostituisce search._cerca_piu con una spia che registra k e chiama la vera; restituisce i k ricevuti."""
    ricevuti = []

    def spia(query, titolo, allegato, k):
        ricevuti.append(k)
        return _CERCA_PIU_VERA(query, titolo, allegato, k)

    monkeypatch.setattr(search, "_cerca_piu", spia)
    return ricevuti


VOTI = {"formazione dei lavoratori": 0.2, "formazione sulle attrezzature": 0.876}


def test_reranker_spento_non_chiamato(monkeypatch):
    # Senza RERANK_BASE_URL la ricerca è quella di oggi: k a Qdrant e nessuna chiamata al reranker.
    def non_chiamare(domanda, testi):
        raise AssertionError("il reranker spento non va chiamato")

    monkeypatch.setattr(rerank, "riordina", non_chiamare)
    k_ricevuti = _spia_su_cerca(monkeypatch)
    r = cerca_normativa("formazione")
    assert r["errore"] is None
    assert [x["id"] for x in r["risultati"]] == ["art37_c1", "art73_c4"]
    assert [x["punteggio"] for x in r["risultati"]] == [1.0, 0.71]
    assert k_ricevuti == [5]


def test_reranker_riordina_e_taglia_a_k(monkeypatch):
    # Il voto porta art73_c4 davanti; k=1 tiene solo il primo; punteggio = voto a 2 decimali.
    _reranker_finto(monkeypatch, VOTI)
    k_ricevuti = _spia_su_cerca(monkeypatch)
    r = cerca_normativa("formazione", k=1)
    assert [x["id"] for x in r["risultati"]] == ["art73_c4"]
    assert [x["punteggio"] for x in r["risultati"]] == [0.88]
    assert k_ricevuti == [search.CANDIDATI_RERANK] == [50]


def test_reranker_riceve_solo_i_candidati_sopra_soglia(monkeypatch):
    # I tre frammenti con coseno 0,01 sono tolti dalla soglia PRIMA del riordino.
    chiamate = _reranker_finto(monkeypatch, VOTI)
    cerca_normativa("formazione")
    assert chiamate == [("formazione", ["formazione dei lavoratori", "formazione sulle attrezzature"])]


def test_reranker_ordina_con_il_voto_non_arrotondato(monkeypatch):
    # 0,701 e 0,704 arrotondati sono entrambi 0,70: l'ordine lo decide il voto vero.
    _reranker_finto(monkeypatch, {"formazione dei lavoratori": 0.701, "formazione sulle attrezzature": 0.704})
    r = cerca_normativa("formazione")
    assert [x["id"] for x in r["risultati"]] == ["art73_c4", "art37_c1"]
    assert [x["punteggio"] for x in r["risultati"]] == [0.70, 0.70]


def test_reranker_parita_resta_l_ordine_del_coseno(monkeypatch):
    _reranker_finto(monkeypatch, {"formazione dei lavoratori": 0.5, "formazione sulle attrezzature": 0.5})
    r = cerca_normativa("formazione")
    assert [x["id"] for x in r["risultati"]] == ["art37_c1", "art73_c4"]
    assert [x["punteggio"] for x in r["risultati"]] == [0.5, 0.5]


def test_reranker_k_maggiore_dei_candidati(monkeypatch):
    # Solo 2 candidati sopra soglia e k=20: si restituiscono i 2, senza errori.
    _reranker_finto(monkeypatch, VOTI)
    r = cerca_normativa("formazione", k=20)
    assert r["errore"] is None and len(r["risultati"]) == 2


def test_reranker_nessun_candidato_sopra_soglia(monkeypatch):
    # Come oggi: NESSUN_RISULTATO con il punteggio massimo del coseno, e il reranker non si chiama.
    chiamate = _reranker_finto(monkeypatch, VOTI)
    e = cerca_normativa("carbonara")["errore"]
    assert e["codice"] == "NESSUN_RISULTATO" and "0.10 < soglia 0.35" in e["messaggio"]
    assert chiamate == []


def test_reranker_non_disponibile(monkeypatch):
    # Reranker acceso che non risponde: errore all'agente, nessun ripiego sull'ordine del coseno.
    monkeypatch.setenv("RERANK_BASE_URL", "http://rr-finto:8081/v1")

    def giu(domanda, testi):
        raise rerank.ErroreRerank("reranker giù (http://rr-finto:8081/v1/rerank)")

    monkeypatch.setattr(rerank, "riordina", giu)
    assert "reranker giù" in _servizio_non_disponibile(cerca_normativa("formazione"))


def test_reranker_meno_voti_dei_candidati(monkeypatch):
    # Dalla revisione finale (minore 1): oggi rerank.riordina garantisce un voto per testo, ma _riordina ha due
    # chiamanti e un finto o una modifica futura potrebbero dare meno voti. Senza controllo, zip si fermerebbe
    # al più corto e un candidato sparirebbe in silenzio: deve diventare un errore per l'agente.
    monkeypatch.setenv("RERANK_BASE_URL", "http://rr-finto:8081/v1")
    monkeypatch.setattr(rerank, "riordina", lambda domanda, testi: [0.9])  # 1 voto per 2 candidati
    _servizio_non_disponibile(cerca_normativa("formazione"))


def test_reranker_risultato_con_i_campi_del_contratto(monkeypatch):
    _reranker_finto(monkeypatch, VOTI)
    r = cerca_normativa("formazione")
    assert set(r["risultati"][0]) == CAMPI


# --- Riscrittura della query e fusione RRF (design del 2026-12-15) -----------------------------------
# Il modello di riscrittura vero non serve: riscrittura.riscrivi è sostituita da una funzione che restituisce
# query scelte dal test. Punteggi coseno con embedding_finto, come sopra:
#   "formazione"   → art37_c1 1,0; art73_c4 0,71; gli altri 0,01;
#   "attrezzature" → allVI_p1 1,0; art73_c4 0,71; gli altri 0,01;
#   "rumore"       → art190_c1 1,0; gli altri 0,01.
# RRF: ogni lista dà 1/(60 + posto) a ogni frammento; il punteggio è la somma diviso il massimo possibile
# (1° in tutte le liste: numero di liste / 61).


def _riscrittura_finta(monkeypatch, nuove: list[str] | Exception) -> list[str]:
    """Accende la riscrittura con query (o un errore) scelte dal test; restituisce le domande ricevute."""
    monkeypatch.setenv("RISCRITTURA_BASE_URL", "http://lm-finto:1234/v1")
    monkeypatch.setenv("RISCRITTURA_MODEL", "modello-finto")
    domande = []

    def riscrivi_finta(domanda):
        domande.append(domanda)
        if isinstance(nuove, Exception):
            raise nuove
        return list(nuove)

    monkeypatch.setattr(riscrittura, "riscrivi", riscrivi_finta)
    return domande


def test_fondi_rrf():
    # a: 1/61; b: 1/62 + 1/61; c: 1/62. Diviso 2/61: b 0,99; a 0,5; c 0,49.
    a, b, c = ({"id": x, "punteggio": p} for x, p in (("a", 0.9), ("b", 0.8), ("c", 0.6)))
    fusi = search._fondi_rrf([[a, b], [{**b, "punteggio": 0.7}, c]])
    assert [(r["id"], r["punteggio"]) for r in fusi] == [("b", 0.99), ("a", 0.5), ("c", 0.49)]


def test_fondi_rrf_parita_vince_il_coseno():
    # Stesso RRF (1° in una lista ciascuno): passa davanti chi ha il coseno migliore.
    fusi = search._fondi_rrf([[{"id": "a", "punteggio": 0.5}], [{"id": "b", "punteggio": 0.9}]])
    assert [r["id"] for r in fusi] == ["b", "a"]


def test_fondi_rrf_parita_completa_prima_comparsa():
    fusi = search._fondi_rrf([[{"id": "a", "punteggio": 0.9}], [{"id": "b", "punteggio": 0.9}]])
    assert [r["id"] for r in fusi] == ["a", "b"]


def test_fondi_rrf_non_cambia_le_liste_ricevute():
    lista = [{"id": "a", "punteggio": 0.9}]
    search._fondi_rrf([lista, []])
    assert lista == [{"id": "a", "punteggio": 0.9}]


def test_riscrittura_spenta_non_chiama_il_modello(monkeypatch):
    def non_chiamare(domanda):
        raise AssertionError("la riscrittura spenta non va chiamata")

    monkeypatch.setattr(riscrittura, "riscrivi", non_chiamare)
    r = cerca_normativa("formazione")
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art37_c1", 1.0), ("art73_c4", 0.71)]


def test_riscrittura_fonde_i_risultati(monkeypatch):
    # art73_c4 è 2° in tutte e due le liste: 2/62 diviso 2/61 = 0,98. art37_c1 e allVI_p1 sono 1° in una
    # lista sola: 0,5; a parità (anche di coseno, 1,0) vince la prima comparsa.
    domande = _riscrittura_finta(monkeypatch, ["attrezzature"])
    r = cerca_normativa("formazione")
    assert r["errore"] is None
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [
        ("art73_c4", 0.98), ("art37_c1", 0.5), ("allVI_p1", 0.5),
    ]
    assert set(r["risultati"][0]) == CAMPI
    assert r["query"] == "formazione"  # il risultato riporta la domanda ricevuta, non le riscritte
    assert domande == ["formazione"]


def test_riscrittura_rispetta_k(monkeypatch):
    _riscrittura_finta(monkeypatch, ["attrezzature"])
    ids = [x["id"] for x in cerca_normativa("formazione", k=2)["risultati"]]
    assert ids == ["art73_c4", "art37_c1"]


def test_riscrittura_con_filtro(monkeypatch):
    # Il filtro vale per TUTTE le query: con il titolo I, "attrezzature" non trova allVI_p1 (è un allegato).
    _riscrittura_finta(monkeypatch, ["attrezzature"])
    r = cerca_normativa("formazione", titolo="I")
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art37_c1", 0.5)]


def test_riscrittura_soglia_per_lista(monkeypatch):
    # art190_c1 ha 0,01 nella lista di "formazione" ma 1,0 in quella di "rumore": entra nei risultati.
    _riscrittura_finta(monkeypatch, ["rumore"])
    r = cerca_normativa("formazione")
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [
        ("art37_c1", 0.5), ("art190_c1", 0.5), ("art73_c4", 0.49),
    ]


def test_riscrittura_vuota_ricerca_di_oggi(monkeypatch):
    # Nessuna query nuova: niente fusione, i punteggi restano i coseni.
    _riscrittura_finta(monkeypatch, [])
    k_ricevuti = _spia_su_cerca(monkeypatch)
    r = cerca_normativa("formazione")
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art37_c1", 1.0), ("art73_c4", 0.71)]
    assert k_ricevuti == [5]


@pytest.mark.parametrize("guasto", [riscrittura.ErroreRiscrittura("x"), ErroreConfigurazione("y"), RuntimeError("z")],
                         ids=["riscrittura", "configurazione", "imprevisto"])
def test_riscrittura_guasta_ripiego(monkeypatch, caplog, guasto):
    # Mai un errore verso l'agente per colpa della riscrittura: si cerca con la sola domanda, e lo si scrive
    # nel log.
    _riscrittura_finta(monkeypatch, guasto)
    with caplog.at_level(logging.WARNING, logger="retrieval.search"):
        r = cerca_normativa("formazione")
    assert r["errore"] is None
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art37_c1", 1.0), ("art73_c4", 0.71)]
    avvisi = [x for x in caplog.records if x.levelno == logging.WARNING]
    assert len(avvisi) == 1 and "riscrittura non riuscita" in avvisi[0].getMessage()


def test_riscrittura_query_usate_nel_log(monkeypatch, caplog):
    _riscrittura_finta(monkeypatch, ["attrezzature"])
    with caplog.at_level(logging.INFO, logger="retrieval.search"):
        cerca_normativa("formazione")
    assert any("formazione" in x.getMessage() and "attrezzature" in x.getMessage() for x in caplog.records)


def test_riscrittura_embedding_guasto(monkeypatch):
    # Un guasto dell'embedding o di Qdrant NON è un ripiego: è SERVIZIO_NON_DISPONIBILE, come oggi.
    _riscrittura_finta(monkeypatch, ["attrezzature"])

    def guasto(testi, timeout):
        raise ErroreEmbedding("giù")

    monkeypatch.setattr(search, "calcola_embedding", guasto)
    assert "giù" in _servizio_non_disponibile(cerca_normativa("formazione"))


def test_riscrittura_un_solo_embedding(monkeypatch):
    # Domanda e query riscritte in UNA chiamata a LM Studio, non una per query.
    _riscrittura_finta(monkeypatch, ["attrezzature"])
    chiamate = []

    def spia(testi, timeout):
        chiamate.append(list(testi))
        return embedding_finto(testi)

    monkeypatch.setattr(search, "calcola_embedding", spia)
    cerca_normativa("formazione")
    assert chiamate == [["formazione", "attrezzature"]]


def test_riscrittura_nessun_risultato(monkeypatch):
    # Tutte e due le query fuori tema: NESSUN_RISULTATO con il massimo tra le liste (0,10, coseno).
    _riscrittura_finta(monkeypatch, ["altra estranea"])
    e = cerca_normativa("parola estranea")["errore"]
    assert e["codice"] == "NESSUN_RISULTATO" and "0.10 < soglia 0.35" in e["messaggio"]


def test_riscrittura_candidati(monkeypatch):
    # Con la fusione servono più candidati per lista (un frammento al 7° posto di una lista può salire):
    # 50 come per il reranker. Spenta, k come oggi.
    _riscrittura_finta(monkeypatch, ["attrezzature"])
    k_ricevuti = _spia_su_cerca(monkeypatch)
    cerca_normativa("formazione", k=2)
    assert k_ricevuti == [search.CANDIDATI_RERANK]


def test_riscrittura_con_il_reranker(monkeypatch):
    # Accesi insieme (non misurato): il reranker riordina i candidati FUSI rispetto alla domanda ORIGINALE.
    _riscrittura_finta(monkeypatch, ["attrezzature"])
    chiamate = _reranker_finto(monkeypatch, {"formazione dei lavoratori": 0.9, "formazione sulle attrezzature": 0.1,
                                             "attrezzature di lavoro": 0.5})
    r = cerca_normativa("formazione")
    assert chiamate == [("formazione", ["formazione sulle attrezzature", "formazione dei lavoratori",
                                        "attrezzature di lavoro"])]
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [
        ("art37_c1", 0.9), ("allVI_p1", 0.5), ("art73_c4", 0.1),
    ]


# --- Domande doppie: una ricerca per parte e scelta a turno (design del 2026-12-15) -------------------
# Il modello vero non serve: divisione.dividi è sostituita da una funzione che restituisce parti scelte dal test.
# Coseni calcolati a mano (vettori [formazione, attrezzature, rumore, valori, 0.1]):
#   "formazione"      → art37_c1 1,0; art73_c4 √(1,01/2,01) = 0,71; gli altri 0,01;
#   "rumore"          → art190_c1 1,0; gli altri 0,01;
#   "rumore valori"   → art190_c1 e allXLIII-ter_p1 1,01/(√2,01·√1,01) = 0,71; gli altri 0,01;
#   "parola estranea" → tutti 0,10 (sotto la soglia 0,35).
# DOMANDA_DOPPIA non contiene nessuna delle parole finte: cercata intera darebbe NESSUN_RISULTATO, quindi un
# test che trova risultati prova che si è cercato con le parti.
DOMANDA_DOPPIA = "domanda doppia di prova"


def _divisione_finta(monkeypatch, parti: list[str] | Exception) -> list[str]:
    """Accende la divisione con parti (o un errore) scelte dal test; restituisce le domande ricevute."""
    monkeypatch.setenv("LLM_BASE_URL", "http://lm-finto:1234/v1")
    monkeypatch.setenv("LLM_MODEL", "modello-finto")
    domande = []

    def dividi_finta(domanda):
        domande.append(domanda)
        if isinstance(parti, Exception):
            raise parti
        return list(parti)

    monkeypatch.setattr(divisione, "dividi", dividi_finta)
    return domande


def _frammenti(*ids: str) -> list[dict]:
    """Risultati minimi per _scegli_a_turno: basta l'id."""
    return [{"id": i} for i in ids]


def test_a_turno_alterna_le_liste():
    a, b, c = _frammenti("a", "b", "c")
    x, y = _frammenti("x", "y")
    assert search._scegli_a_turno([[a, b, c], [x, y]], 4) == [a, x, b, y]


def test_a_turno_salta_i_doppioni():
    # a è il 1° di tutte e due le liste: compare una volta sola e al suo posto entra il successivo del turno.
    a, b, c = _frammenti("a", "b", "c")
    assert search._scegli_a_turno([[a, b], [a, c]], 3) == [a, b, c]


def test_a_turno_lista_finita():
    a, x, y, z = _frammenti("a", "x", "y", "z")
    assert search._scegli_a_turno([[a], [x, y, z]], 3) == [a, x, y]
    assert search._scegli_a_turno([[], [x]], 3) == [x]


def test_a_turno_non_cambia_le_liste():
    prima, seconda = _frammenti("a", "b"), _frammenti("a", "c")
    search._scegli_a_turno([prima, seconda], 1)
    assert prima == _frammenti("a", "b") and seconda == _frammenti("a", "c")


def test_divisione_spenta_non_chiama_il_modello(monkeypatch):
    # Variabili LLM_* assenti (le toglie conftest.py): la ricerca di oggi, il modello non si chiama.
    domande = []
    monkeypatch.setattr(divisione, "dividi", lambda domanda: domande.append(domanda) or ["formazione", "rumore"])
    r = cerca_normativa("formazione")
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art37_c1", 1.0), ("art73_c4", 0.71)]
    assert domande == []


def test_divisione_con_interruttore_a_zero(monkeypatch):
    # LLM_* impostate ma RETRIEVAL_DIVIDI_DOMANDE=0: spenta (per la demo, senza cambiare codice).
    domande = _divisione_finta(monkeypatch, ["formazione", "rumore"])
    monkeypatch.setenv("RETRIEVAL_DIVIDI_DOMANDE", "0")
    r = cerca_normativa("formazione")
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art37_c1", 1.0), ("art73_c4", 0.71)]
    assert domande == []


def test_domanda_doppia_una_ricerca_per_parte(monkeypatch):
    # k=2: un posto per parte (il 1° di "formazione" e il 1° di "rumore"); punteggi = coseni delle parti.
    domande = _divisione_finta(monkeypatch, ["formazione", "rumore"])
    r = cerca_normativa(DOMANDA_DOPPIA, k=2)
    assert r["errore"] is None
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art37_c1", 1.0), ("art190_c1", 1.0)]
    assert set(r["risultati"][0]) == CAMPI
    assert r["query"] == DOMANDA_DOPPIA  # il risultato riporta la domanda ricevuta, non le parti
    assert domande == [DOMANDA_DOPPIA]


def test_domanda_doppia_ordinata_per_punteggio(monkeypatch):
    # A turno: 1° di "rumore valori" (0,71), 1° di "formazione" (1,0), 2° di "rumore valori" (0,71).
    # Il contratto vuole i risultati dal punteggio più alto: art37_c1 passa davanti.
    _divisione_finta(monkeypatch, ["rumore valori", "formazione"])
    risultati = cerca_normativa(DOMANDA_DOPPIA, k=3)["risultati"]
    assert [x["punteggio"] for x in risultati] == [1.0, 0.71, 0.71]
    assert risultati[0]["id"] == "art37_c1"
    assert {x["id"] for x in risultati[1:]} == {"art190_c1", "allXLIII-ter_p1"}


def test_parte_senza_risultati(monkeypatch):
    # "parola estranea" non ha nulla sopra la soglia: i posti vanno all'altra parte, nessun NESSUN_RISULTATO.
    _divisione_finta(monkeypatch, ["formazione", "parola estranea"])
    r = cerca_normativa(DOMANDA_DOPPIA, k=2)
    assert r["errore"] is None
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art37_c1", 1.0), ("art73_c4", 0.71)]


def test_stesso_frammento_in_cima_a_due_parti(monkeypatch):
    # Review Focus 3, attraverso cerca_normativa: le due parti contengono "formazione" e nessun'altra parola finta,
    # quindi hanno lo stesso vettore e le stesse liste (art37_c1 1,0; art73_c4 0,71). art37_c1 compare una volta
    # sola e al suo posto entra il successivo (art73_c4), non un doppione.
    _divisione_finta(monkeypatch, ["formazione", "formazione e obblighi"])
    r = cerca_normativa(DOMANDA_DOPPIA, k=2)
    assert r["errore"] is None
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art37_c1", 1.0), ("art73_c4", 0.71)]


def test_divisione_tutte_le_parti_senza_risultati(monkeypatch):
    # Nessuna parte sopra la soglia: NESSUN_RISULTATO come oggi, con il massimo tra le liste (0,10).
    _divisione_finta(monkeypatch, ["parola estranea", "altra estranea"])
    e = cerca_normativa(DOMANDA_DOPPIA)["errore"]
    assert e["codice"] == "NESSUN_RISULTATO" and "0.10 < soglia 0.35" in e["messaggio"]


def test_divisione_singola_ricerca_di_oggi(monkeypatch):
    # dividi → []: domanda singola, la ricerca di oggi con lo stesso k.
    domande = _divisione_finta(monkeypatch, [])
    k_ricevuti = _spia_su_cerca(monkeypatch)
    r = cerca_normativa("formazione")
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art37_c1", 1.0), ("art73_c4", 0.71)]
    assert k_ricevuti == [5]
    assert domande == ["formazione"]


@pytest.mark.parametrize("guasto", [divisione.ErroreDivisione("x"), ErroreConfigurazione("y"), RuntimeError("z")],
                         ids=["divisione", "configurazione", "imprevisto"])
def test_divisione_guasta_ripiego(monkeypatch, caplog, guasto):
    # Mai un errore verso l'agente per colpa della divisione: si cerca con la domanda intera, e lo si scrive nel
    # log.
    _divisione_finta(monkeypatch, guasto)
    with caplog.at_level(logging.WARNING, logger="retrieval.search"):
        r = cerca_normativa("formazione")
    assert r["errore"] is None
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art37_c1", 1.0), ("art73_c4", 0.71)]
    avvisi = [x for x in caplog.records if x.levelno == logging.WARNING]
    assert len(avvisi) == 1 and "divisione non riuscita" in avvisi[0].getMessage()


def test_divisione_parti_nel_log(monkeypatch, caplog):
    _divisione_finta(monkeypatch, ["formazione", "rumore"])
    with caplog.at_level(logging.INFO, logger="retrieval.search"):
        cerca_normativa(DOMANDA_DOPPIA)
    assert any("formazione" in x.getMessage() and "rumore" in x.getMessage() for x in caplog.records)


@pytest.mark.parametrize("argomenti,codice", [({"titolo": "XXX"}, "FILTRO_NON_VALIDO"),
                                              ({"k": 0}, "PARAMETRI_NON_VALIDI")])
def test_parametri_non_validi_senza_chiamare_il_modello(monkeypatch, argomenti, codice):
    # I controlli vengono PRIMA della divisione: un errore del contratto non costa secondi di modello.
    domande = _divisione_finta(monkeypatch, ["formazione", "rumore"])
    assert cerca_normativa(DOMANDA_DOPPIA, **argomenti)["errore"]["codice"] == codice
    assert domande == []


def test_divisione_con_filtro(monkeypatch):
    # Il filtro vale per TUTTE le parti: con il titolo I, "attrezzature" non trova allVI_p1 (allegato) e
    # art73_c4 (titolo III); resta solo art37_c1 dalla parte "formazione".
    _divisione_finta(monkeypatch, ["formazione", "attrezzature"])
    r = cerca_normativa(DOMANDA_DOPPIA, titolo="I")
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art37_c1", 1.0)]


def test_divisione_non_usata_con_la_riscrittura(monkeypatch):
    # Riscrittura accesa: la divisione non si usa (esperimenti separati, misurati uno per volta).
    domande = _divisione_finta(monkeypatch, ["formazione", "rumore"])
    _riscrittura_finta(monkeypatch, [])
    cerca_normativa("formazione")
    assert domande == []


def test_divisione_non_usata_con_il_reranker(monkeypatch):
    domande = _divisione_finta(monkeypatch, ["formazione", "rumore"])
    _reranker_finto(monkeypatch, VOTI)
    cerca_normativa("formazione")
    assert domande == []

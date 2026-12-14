"""Test di retrieval/ingest/index.py con un Qdrant in memoria e l'embedding finto (niente servizi)."""

import uuid
from dataclasses import asdict

import httpx
import pytest
from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse
from qdrant_client.models import Distance, PointStruct, VectorParams

from retrieval.ingest import index
from retrieval.ingest.index import ErroreMetadati, id_punto, indicizza, main, metadati_collezione
from retrieval.ingest.parse import Decreto
from retrieval.tests.finti import FRAMMENTI_FINTI, METADATI_FINTI, embedding_finto, frammento


# Decreto finto per i test di main che non leggono il file vero (i frammenti arrivano da FRAMMENTI_FINTI).
DECRETO_VUOTO = Decreto(articoli=[], allegati=[], avvisi=[], versione=METADATI_FINTI["versione"])


@pytest.fixture
def client():
    """Un Qdrant vero ma in memoria (modalità locale di qdrant-client): sparisce a fine test."""
    return QdrantClient(":memory:")


@pytest.fixture
def contatore():
    """Embedding finto che conta quante volte viene chiamato (= quanti lotti)."""
    stato = {"chiamate": 0}

    def embedding(testi: list[str]) -> list[list[float]]:
        stato["chiamate"] += 1
        return embedding_finto(testi)

    stato["funzione"] = embedding
    return stato


def test_id_punto_stabile_e_uuid():
    # Stesso id → stesso UUID (a ogni ingestion); id diversi → UUID diversi.
    assert id_punto("art73_c4") == id_punto("art73_c4") != id_punto("art73_c5")
    # uuid5 = calcolato da un nome (non casuale come uuid4).
    assert uuid.UUID(id_punto("art73_c4")).version == 5


def test_indicizza_crea_collezione(client):
    assert indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, lotto=2, metadati=METADATI_FINTI) == 5
    assert client.count("prova", exact=True).count == 5
    parametri = client.get_collection("prova").config.params.vectors
    assert parametri.size == 5  # 4 parole + lo 0.1: ricavata dal primo embedding, non scritta nel codice
    assert parametri.distance == Distance.COSINE


def test_payload_uguale_ad_asdict(client):
    indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, metadati=METADATI_FINTI)
    (punto,) = client.retrieve("prova", [id_punto("art73_c4")], with_payload=True)
    assert punto.payload == asdict(FRAMMENTI_FINTI[1])


def test_lotti(client, contatore):
    # 5 frammenti a lotti di 2 → 2 + 2 + 1: tre chiamate all'embedding.
    indicizza(FRAMMENTI_FINTI, client, "prova", contatore["funzione"], lotto=2, metadati=METADATI_FINTI)
    assert contatore["chiamate"] == 3


def test_salta_se_completa(client, contatore):
    indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, metadati=METADATI_FINTI)
    # Seconda volta: collezione già completa → 0 punti scritti, nessun embedding calcolato.
    assert indicizza(FRAMMENTI_FINTI, client, "prova", contatore["funzione"], metadati=METADATI_FINTI) == 0
    assert contatore["chiamate"] == 0


def test_ricrea_se_incompleta(client):
    # Come un'ingestion interrotta a 3 punti (i metadati ci sono già dal primo lotto, il numero no).
    indicizza(FRAMMENTI_FINTI[:3], client, "prova", embedding_finto, metadati=METADATI_FINTI)
    assert indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, metadati=METADATI_FINTI) == 5
    assert client.count("prova", exact=True).count == 5


def test_ricrea_forzata(client, contatore):
    indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, metadati=METADATI_FINTI)
    # Completa, ma con ricrea=True si rifà tutto (es. dopo un cambio di chunking che non cambia il numero).
    scritti = indicizza(FRAMMENTI_FINTI, client, "prova", contatore["funzione"], ricrea=True, metadati=METADATI_FINTI)
    assert scritti == 5
    assert contatore["chiamate"] == 1
    assert client.count("prova", exact=True).count == 5


# --- Metadati della collezione (modello di embedding e versione del testo) ----------------------


def test_metadati_nella_collezione(client):
    indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, metadati=METADATI_FINTI)
    assert client.get_collection("prova").config.metadata == METADATI_FINTI


def test_metadati_collezione():
    assert metadati_collezione("bge", "2026-04-07") == {"modello_embedding": "bge", "versione": "2026-04-07"}


@pytest.mark.parametrize("chiave", ["modello_embedding", "versione"])
def test_ricrea_se_metadati_diversi(client, contatore, chiave):
    # Stesso numero di punti ma un altro modello (o un'altra versione del testo): i vettori o i testi
    # non sono più quelli giusti, la collezione si rifà da sola (prima serviva ricordarsi --ricrea).
    indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, metadati=METADATI_FINTI)
    altri = {**METADATI_FINTI, chiave: "diverso"}
    assert indicizza(FRAMMENTI_FINTI, client, "prova", contatore["funzione"], metadati=altri) == 5
    assert client.get_collection("prova").config.metadata == altri


def test_ricrea_se_collezione_senza_metadati(client):
    # Come la collezione di prima di questa modifica: stessi 5 punti, nessun metadato.
    client.create_collection("prova", vectors_config=VectorParams(size=5, distance=Distance.COSINE))
    vettori = embedding_finto([f.testo for f in FRAMMENTI_FINTI])
    client.upsert("prova", points=[
        PointStruct(id=id_punto(f.id), vector=v, payload=asdict(f)) for f, v in zip(FRAMMENTI_FINTI, vettori)
    ])
    assert indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, metadati=METADATI_FINTI) == 5


def test_qdrant_che_non_conserva_i_metadati(client, contatore, monkeypatch):
    # Un Qdrant vecchio (prima dei metadati delle collezioni) ignora il campo senza errori: lo
    # simuliamo togliendo `metadata` alla creazione. Senza controllo l'ingestion finirebbe "bene",
    # ogni avvio la rifarebbe da capo e ogni ricerca direbbe "eseguire di nuovo l'ingestion".
    crea_vera = client.create_collection

    def crea_senza_metadati(*argomenti, metadata=None, **altri):
        return crea_vera(*argomenti, **altri)

    monkeypatch.setattr(client, "create_collection", crea_senza_metadati)
    with pytest.raises(ErroreMetadati, match=r"Qdrant >= 1\.16"):
        indicizza(FRAMMENTI_FINTI, client, "prova", contatore["funzione"], lotto=2, metadati=METADATI_FINTI)
    assert contatore["chiamate"] == 1  # fermo al primo lotto, non dopo tutti gli embedding (3 lotti)


def test_main_errore_metadati(monkeypatch):
    # Come gli altri errori previsti: "Errore: ..." e non un traceback.
    _imposta_variabili(monkeypatch)
    monkeypatch.setattr(index, "attendi_qdrant", lambda url: True)
    monkeypatch.setattr(index, "leggi_decreto", lambda percorso: DECRETO_VUOTO)
    monkeypatch.setattr(index, "crea_frammenti", lambda decreto: FRAMMENTI_FINTI)
    monkeypatch.setattr(index, "QdrantClient", lambda **argomenti: None)  # non usato: indicizza è finta

    def indicizza_senza_metadati(*argomenti, **altri):
        raise ErroreMetadati("Qdrant non ha conservato i metadati della collezione prova.")

    monkeypatch.setattr(index, "indicizza", indicizza_senza_metadati)
    with pytest.raises(SystemExit, match=r"^Errore: Qdrant non ha conservato i metadati"):
        main([])


def test_conteggio_finale_sbagliato(client):
    # Due frammenti con lo stesso id (crea_frammenti lo impedirebbe): stesso UUID, il secondo
    # sovrascrive il primo → 1 punto invece di 2. index.py deve accorgersene.
    doppi = [frammento("art1_c1", "formazione"), frammento("art1_c1", "rumore")]
    with pytest.raises(RuntimeError, match=r"1.*2"):
        indicizza(doppi, client, "prova", embedding_finto, metadati=METADATI_FINTI)


def _imposta_variabili(monkeypatch) -> None:
    """Le 4 variabili che main controlla, con valori finti (conftest.py le toglie a ogni test)."""
    for nome, valore in (("QDRANT_URL", "http://qdrant:6333"), ("QDRANT_COLLECTION", "prova"),
                         ("EMBEDDING_BASE_URL", "http://lm:1234/v1"), ("EMBEDDING_MODEL", "finto")):
        monkeypatch.setenv(nome, valore)


def test_main_senza_variabili():
    # conftest.py ha tolto le variabili: main si ferma SUBITO, prima di leggere il decreto.
    with pytest.raises(SystemExit, match="QDRANT_URL"):
        main([])


@pytest.mark.parametrize("mancante", ["QDRANT_COLLECTION", "EMBEDDING_BASE_URL", "EMBEDDING_MODEL"])
def test_main_controlla_le_variabili_prima_di_attendere_qdrant(mancante, monkeypatch):
    # Guasto che questo test cattura: attendi_qdrant spostato prima della lettura di tutte le
    # variabili. Un .env incompleto si scoprirebbe solo dopo ~30 s di attesa (o mai, con Qdrant
    # spento). test_main_senza_variabili non basta: lì manca già QDRANT_URL, la prima letta.
    _imposta_variabili(monkeypatch)
    monkeypatch.delenv(mancante)

    def attesa_vietata(url):
        raise AssertionError("attendi_qdrant chiamata prima di aver controllato tutte le variabili")

    monkeypatch.setattr(index, "attendi_qdrant", attesa_vietata)
    with pytest.raises(SystemExit, match=mancante):
        main([])


@pytest.mark.parametrize("guasto", [
    # Qdrant spento (o non ancora pronto): è l'eccezione vista davvero con una porta chiusa.
    ResponseHandlingException(httpx.ConnectError("connessione rifiutata")),
    # Qdrant risponde, ma con un errore.
    UnexpectedResponse(500, "Internal Server Error", b"guasto interno", httpx.Headers()),
], ids=["spento", "errore_500"])
def test_main_qdrant_non_disponibile(guasto, monkeypatch):
    # Come per LM Studio e le variabili mancanti: un messaggio "Errore: ..." e non un traceback.
    _imposta_variabili(monkeypatch)
    # Qui conta il primo contatto DOPO l'attesa: senza questa riga il test aspetterebbe ~30 s
    # veri un "qdrant:6333" che non esiste.
    monkeypatch.setattr(index, "attendi_qdrant", lambda url: True)
    # Niente decreto vero (2.322 frammenti): bastano i 5 finti.
    monkeypatch.setattr(index, "leggi_decreto", lambda percorso: DECRETO_VUOTO)  # main ne legge la versione
    monkeypatch.setattr(index, "crea_frammenti", lambda decreto: FRAMMENTI_FINTI)

    class QdrantGuasto:
        def __init__(self, **argomenti):
            pass

        def collection_exists(self, nome):  # il primo contatto con Qdrant, dentro indicizza
            raise guasto

    monkeypatch.setattr(index, "QdrantClient", QdrantGuasto)
    with pytest.raises(SystemExit, match=r"^Errore: .*Qdrant.*http://qdrant:6333"):
        main([])


# --- Attesa di Qdrant (compito 7) -------------------------------------------------------------

class _Risposta:
    """Basta lo status_code: qdrant_pronto non guarda altro."""
    def __init__(self, codice: int) -> None:
        self.status_code = codice


@pytest.mark.parametrize("esito, atteso", [
    (200, True),
    (503, False),                                   # Qdrant risponde ma sta ancora caricando
    (httpx.ConnectError("rifiutata"), False),       # Qdrant spento o non ancora in ascolto
], ids=["pronto", "non_pronto", "spento"])
def test_qdrant_pronto(esito, atteso, monkeypatch):
    chiamate = []
    def get_finto(url, timeout):
        chiamate.append(url)
        if isinstance(esito, Exception):
            raise esito
        return _Risposta(esito)
    monkeypatch.setattr(index.httpx, "get", get_finto)
    assert index.qdrant_pronto("http://qdrant:6333/") is atteso   # barra finale apposta
    assert chiamate == ["http://qdrant:6333/readyz"]


def test_attendi_qdrant_pronto_subito(capsys):
    pause = []
    assert index.attendi_qdrant("http://q", pronto=lambda url: True, dormi=pause.append) is True
    assert pause == []
    assert capsys.readouterr().out == ""                         # niente messaggio di attesa


def test_attendi_qdrant_pronto_al_terzo_tentativo(capsys):
    esiti = iter([False, False, True])
    pause = []
    assert index.attendi_qdrant("http://q", pronto=lambda url: next(esiti), dormi=pause.append) is True
    assert pause == [index.INTERVALLO_QDRANT] * 2
    assert capsys.readouterr().out.count("In attesa di Qdrant") == 1


class _OrologioFinto:
    """Tempo finto per attendi_qdrant: avanza solo quando un tentativo o una pausa "consumano" secondi."""
    def __init__(self) -> None:
        self.adesso = 0.0

    def __call__(self) -> float:
        return self.adesso

    def avanza(self, secondi: float) -> None:
        self.adesso += secondi


def test_attendi_qdrant_mai_pronto():
    orologio, tentativi, pause = _OrologioFinto(), [], []
    def pronto(url):
        tentativi.append(orologio())
        return False
    def dormi(secondi):
        pause.append(secondi)
        orologio.avanza(secondi)
    assert index.attendi_qdrant("http://q", pronto=pronto, dormi=dormi, orologio=orologio) is False
    assert tentativi == [2.0 * i for i in range(15)]             # tentativi istantanei a 0, 2, ..., 28 s
    assert len(pause) == 14                                      # nessuna pausa dopo l'ultimo


def test_attendi_qdrant_tentativi_lenti():
    # Visto davvero (Task 2, Passo 7): con Qdrant spento e --no-deps il nome "qdrant" non esiste
    # e il DNS impiega ~8 s a dirlo, a ogni tentativo. Il limite è sul TEMPO, non sui tentativi:
    # con 15 tentativi fissi l'attesa durava quasi 2 minuti invece di circa 30 s.
    orologio, tentativi = _OrologioFinto(), []
    def pronto(url):
        tentativi.append(orologio())
        orologio.avanza(8)
        return False
    assert index.attendi_qdrant("http://q", pronto=pronto, dormi=orologio.avanza, orologio=orologio) is False
    assert tentativi == [0, 10, 20]                              # 8 s di tentativo + 2 s di pausa
    assert orologio() <= index.ATTESA_MASSIMA_QDRANT + 8         # al massimo un tentativo oltre i 30 s


def test_main_qdrant_non_pronto(monkeypatch):
    _imposta_variabili(monkeypatch)
    monkeypatch.setattr(index, "attendi_qdrant", lambda url: False)
    def decreto_vietato(percorso):
        raise AssertionError("il decreto non va letto se Qdrant non è pronto")
    monkeypatch.setattr(index, "leggi_decreto", decreto_vietato)
    with pytest.raises(SystemExit, match=r"^Errore: Qdrant non pronto dopo circa 30 s \(http://qdrant:6333\)\.$"):
        main([])

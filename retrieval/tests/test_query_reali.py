"""Test della misura delle query reali (retrieval/valutazione/query_reali.py), senza servizi.

L'agente è un parametro: qui è una funzione finta che restituisce risposte di /chat scritte a mano (contratto
§3), oppure un httpx.MockTransport per controllare la richiesta HTTP. Niente agente, Qdrant né LM Studio.
"""

import json

import httpx
import pytest

from retrieval.valutazione.casi import CASI
from retrieval.valutazione.query_reali import (
    Chiamata,
    Raccolta,
    agente_http,
    casi_utente,
    estrai_chiamate,
    raccogli,
    raccolte_da_json,
    raccolte_in_json,
)


def _risposta(*strumenti: dict, errore: dict | None = None) -> dict:
    """Una risposta di /chat (contratto §3) con gli strumenti dati."""
    return {"risposta": None if errore else "testo", "fonti": [], "strumenti": list(strumenti), "errore": errore}


def _strumento(nome: str, esito: str = "ok", **argomenti: object) -> dict:
    return {"nome": nome, "argomenti": argomenti, "esito": esito, "durata_ms": 10}


def _orologio(*tempi: float):
    """Orologio finto: restituisce i tempi dati, uno a chiamata."""
    valori = iter(tempi)
    return lambda: next(valori)


# --- Casi --------------------------------------------------------------------------------------


def test_casi_utente():
    casi = casi_utente()
    assert len(casi) == 12
    assert all(c.tipo == "coperta" and c.forma == "utente" for c in casi)
    assert casi[0].codice == "D01-u"
    # Stesso ordine di CASI: la tabella si legge accanto alle misure di valuta.py.
    assert [c.codice for c in casi] == [c.codice for c in CASI if c.tipo == "coperta" and c.forma == "utente"]


# --- Estrazione delle chiamate -------------------------------------------------------------------


def test_estrai_chiamate_solo_cerca_normativa():
    risposta = _risposta(
        _strumento("registro_formazione", dipendente="Bianchi"),
        _strumento("cerca_normativa", query="a", k=5),
        _strumento("cerca_normativa", esito="vuoto", query="b", titolo="III"),
    )
    assert estrai_chiamate(risposta) == (
        Chiamata("a", None, None, 5, esito="ok"),
        Chiamata("b", "III", None, None, esito="vuoto"),
    )


def test_estrai_chiamate_risposta_di_errore():
    errore = {"codice": "TEMPO_ESAURITO", "messaggio": "oltre 150 s"}
    assert estrai_chiamate(_risposta(errore=errore)) == ()
    assert estrai_chiamate({"risposta": None, "errore": errore}) == ()  # senza la chiave "strumenti"
    assert estrai_chiamate({"strumenti": None}) == ()


def test_estrai_chiamate_query_non_stringa():
    assert estrai_chiamate(_risposta(_strumento("cerca_normativa", query=7))) == (
        Chiamata("7", None, None, None, esito="ok"),
    )


def test_estrai_chiamate_argomenti_strani():
    # JSON non valido dal modello: l'agente registra {"_testo": ...} (agent/grafo.py) ed esito "errore".
    non_json = {"nome": "cerca_normativa", "argomenti": {"_testo": "{query: x"}, "esito": "errore"}
    # Filtro numerico e k non intero: si conservano come testo / None, senza eccezioni.
    strani = _strumento("cerca_normativa", query="q", titolo=3, allegato="", k="5")
    booleano = _strumento("cerca_normativa", query="q", k=True)  # bool è un int per Python: non vale
    senza_argomenti = {"nome": "cerca_normativa"}
    assert estrai_chiamate(_risposta(non_json, strani, booleano, senza_argomenti)) == (
        Chiamata("", None, None, None, esito="errore"),
        Chiamata("q", "3", "", None, esito="ok"),
        Chiamata("q", None, None, None, esito="ok"),
        Chiamata("", None, None, None, esito=None),
    )


# --- Raccolta ------------------------------------------------------------------------------------


def test_raccogli_registra_le_chiamate():
    caso = casi_utente()[0]
    domande = []

    def agente(domanda: str) -> dict:
        domande.append(domanda)
        return _risposta(_strumento("cerca_normativa", query="obblighi non delegabili", k=5))

    raccolte = raccogli([caso], agente, orologio=_orologio(0.0, 2.5))
    assert domande == [caso.domanda]  # all'agente arriva la domanda dell'utente, così com'è
    assert raccolte == [
        Raccolta(caso.codice, caso.domanda, (Chiamata("obblighi non delegabili", None, None, 5, esito="ok"),),
                 None, 2.5),
    ]


def test_raccogli_errore_gestito_non_ferma():
    primo, secondo = casi_utente()[:2]

    def agente(domanda: str) -> dict:
        if domanda == primo.domanda:
            return _risposta(errore={"codice": "TEMPO_ESAURITO", "messaggio": "oltre 150 s"})
        return _risposta(_strumento("cerca_normativa", query="dvr"))

    raccolte = raccogli([primo, secondo], agente, orologio=_orologio(0.0, 150.0, 150.0, 151.0))
    assert [r.codice for r in raccolte] == [primo.codice, secondo.codice]
    assert raccolte[0].errore == "TEMPO_ESAURITO: oltre 150 s"
    assert raccolte[0].chiamate == ()
    assert raccolte[1].errore is None
    assert raccolte[1].chiamate == (Chiamata("dvr", None, None, None, esito="ok"),)


def test_raccogli_errore_gestito_tiene_le_chiamate_fatte():
    # Errore non nullo ma con strumenti già registrati: le ricerche fatte restano nella raccolta.
    (caso,) = casi_utente()[:1]
    risposta = _risposta(_strumento("cerca_normativa", query="x"), errore={"codice": "C", "messaggio": "m"})
    (raccolta,) = raccogli([caso], lambda d: risposta, orologio=_orologio(0.0, 1.0))
    assert raccolta.errore == "C: m"
    assert raccolta.chiamate == (Chiamata("x", None, None, None, esito="ok"),)


def test_raccogli_eccezione_non_ferma():
    primo, secondo = casi_utente()[:2]

    def agente(domanda: str) -> dict:
        if domanda == primo.domanda:
            raise httpx.ConnectError("rifiutata")
        return _risposta()

    raccolte = raccogli([primo, secondo], agente, orologio=_orologio(0.0, 0.1, 0.1, 0.2))
    assert raccolte[0].errore == "ConnectError: rifiutata"
    assert raccolte[0].chiamate == ()
    assert raccolte[1].codice == secondo.codice
    assert raccolte[1].errore is None


def test_raccogli_risposta_non_dizionario():
    # JSON valido ma non un oggetto (es. una lista): errore registrato, niente crash.
    (raccolta,) = raccogli(casi_utente()[:1], lambda d: [], orologio=_orologio(0.0, 1.0))
    assert raccolta.errore is not None
    assert raccolta.chiamate == ()


# --- Agente HTTP ---------------------------------------------------------------------------------


def test_agente_http():
    richieste = []

    def gestore(richiesta: httpx.Request) -> httpx.Response:
        richieste.append(richiesta)
        return httpx.Response(200, json=_risposta(_strumento("cerca_normativa", query="q")))

    agente = agente_http("http://agente:8002", trasporto=httpx.MockTransport(gestore))
    risposta = agente("Chi nomina il medico?")

    assert risposta["strumenti"][0]["argomenti"] == {"query": "q"}
    (richiesta,) = richieste
    assert richiesta.method == "POST"
    assert str(richiesta.url) == "http://agente:8002/chat"
    corpo = json.loads(richiesta.content)
    assert corpo["messaggi"] == [{"ruolo": "utente", "contenuto": "Chi nomina il medico?"}]
    assert isinstance(corpo["conversazione_id"], str) and corpo["conversazione_id"]


def test_agente_http_barra_finale():
    richieste = []

    def gestore(richiesta: httpx.Request) -> httpx.Response:
        richieste.append(richiesta)
        return httpx.Response(200, json=_risposta())

    agente_http("http://agente:8002/", trasporto=httpx.MockTransport(gestore))("d")
    assert str(richieste[0].url) == "http://agente:8002/chat"


def test_agente_http_conversazioni_nuove():
    # Ogni domanda è una conversazione nuova: id diversi.
    ids = []

    def gestore(richiesta: httpx.Request) -> httpx.Response:
        ids.append(json.loads(richiesta.content)["conversazione_id"])
        return httpx.Response(200, json=_risposta())

    agente = agente_http("http://agente:8002", trasporto=httpx.MockTransport(gestore))
    agente("a")
    agente("b")
    assert len(set(ids)) == 2


def test_agente_http_errore_http():
    agente = agente_http("http://agente:8002", trasporto=httpx.MockTransport(lambda r: httpx.Response(500)))
    with pytest.raises(httpx.HTTPStatusError):
        agente("d")


# --- JSON ------------------------------------------------------------------------------------------


def test_json_andata_e_ritorno():
    raccolte = [
        Raccolta("D01-u", "Domanda è", (Chiamata("q", "III", None, 5, esito="ok"),
                                        Chiamata("r", None, "IV", None, esito=None)), None, 2.5),
        Raccolta("D02-u", "Altra", (), "TEMPO_ESAURITO: oltre 150 s", 150.0),
    ]
    testo = raccolte_in_json(raccolte, {"nome": "prova", "agente": "http://127.0.0.1:8002"})
    assert raccolte_da_json(testo) == raccolte
    dati = json.loads(testo)
    assert dati["intestazione"] == {"nome": "prova", "agente": "http://127.0.0.1:8002"}
    assert "Domanda è" in testo  # ensure_ascii=False: gli accenti restano leggibili


@pytest.mark.parametrize("testo", ["{}", "non json", "[]", '{"casi": [{"codice": "D01-u"}]}',
                                   '{"casi": [{"codice": "D01-u", "domanda": "d", "chiamate": [7], '
                                   '"errore": null, "secondi": 1}]}'])
def test_json_non_valido(testo):
    with pytest.raises(ValueError):
        raccolte_da_json(testo)

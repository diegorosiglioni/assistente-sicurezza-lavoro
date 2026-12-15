"""Test della misura delle query reali (retrieval/valutazione/query_reali.py), senza servizi.

L'agente è un parametro: qui è una funzione finta che restituisce risposte di /chat scritte a mano (contratto
§3), oppure un httpx.MockTransport per controllare la richiesta HTTP. Niente agente, Qdrant né LM Studio.
"""

import json
from datetime import date

import httpx
import pytest

from retrieval.valutazione.casi import CASI, Caso
from retrieval.valutazione.query_reali import (
    Chiamata,
    Raccolta,
    RigaQuery,
    agente_http,
    casi_utente,
    controlla_agente,
    copiata,
    estrai_chiamate,
    misura_raccolte,
    raccogli,
    raccolte_da_json,
    raccolte_in_json,
    main,
    tabella_query_reali,
)
from retrieval.valutazione import query_reali, valuta
from retrieval.valutazione.valuta import CANDIDATI, Misura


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
        Chiamata("a", None, None, 5, esito="ok", argomenti={"query": "a", "k": 5}),
        Chiamata("b", "III", None, None, esito="vuoto", argomenti={"query": "b", "titolo": "III"}),
    )


def test_estrai_chiamate_risposta_di_errore():
    errore = {"codice": "TEMPO_ESAURITO", "messaggio": "oltre 150 s"}
    assert estrai_chiamate(_risposta(errore=errore)) == ()
    assert estrai_chiamate({"risposta": None, "errore": errore}) == ()  # senza la chiave "strumenti"
    assert estrai_chiamate({"strumenti": None}) == ()


def test_estrai_chiamate_query_non_stringa():
    assert estrai_chiamate(_risposta(_strumento("cerca_normativa", query=7))) == (
        Chiamata("7", None, None, None, esito="ok", argomenti={"query": 7}),
    )


def test_estrai_chiamate_argomenti_strani():
    # JSON non valido dal modello: l'agente registra {"_testo": ...} (agent/grafo.py) ed esito "errore".
    non_json = {"nome": "cerca_normativa", "argomenti": {"_testo": "{query: x"}, "esito": "errore"}
    # Filtro numerico e k non intero: si conservano come testo / None, senza eccezioni.
    strani = _strumento("cerca_normativa", query="q", titolo=3, allegato="", k="5")
    booleano = _strumento("cerca_normativa", query="q", k=True)  # bool è un int per Python: non vale
    senza_argomenti = {"nome": "cerca_normativa"}
    assert estrai_chiamate(_risposta(non_json, strani, booleano, senza_argomenti)) == (
        Chiamata("", None, None, None, esito="errore", argomenti={"_testo": "{query: x"}),
        Chiamata("q", "3", "", None, esito="ok", argomenti={"query": "q", "titolo": 3, "allegato": "", "k": "5"}),
        Chiamata("q", None, None, None, esito="ok", argomenti={"query": "q", "k": True}),
        Chiamata("", None, None, None, esito=None, argomenti={}),
    )


def test_estrai_chiamate_conserva_gli_argomenti_grezzi():
    # Chiavi sbagliate o in più: niente si perde (design: la raccolta si salva "così com'è").
    strumento = _strumento("cerca_normativa", testo="dpi", k=7.5)
    (chiamata,) = estrai_chiamate(_risposta(strumento))
    assert chiamata.argomenti == {"testo": "dpi", "k": 7.5}
    assert chiamata.query == "" and chiamata.k is None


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
        Raccolta(caso.codice, caso.domanda, (Chiamata("obblighi non delegabili", None, None, 5, esito="ok",
                                                      argomenti={"query": "obblighi non delegabili", "k": 5}),),
                 None, 2.5, fonti=()),  # la risposta finta ha "fonti": []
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
    assert raccolte[1].chiamate == (Chiamata("dvr", None, None, None, esito="ok", argomenti={"query": "dvr"}),)


def test_raccogli_errore_gestito_tiene_le_chiamate_fatte():
    # Errore non nullo ma con strumenti già registrati: le ricerche fatte restano nella raccolta.
    (caso,) = casi_utente()[:1]
    risposta = _risposta(_strumento("cerca_normativa", query="x"), errore={"codice": "C", "messaggio": "m"})
    (raccolta,) = raccogli([caso], lambda d: risposta, orologio=_orologio(0.0, 1.0))
    assert raccolta.errore == "C: m"
    assert raccolta.chiamate == (Chiamata("x", None, None, None, esito="ok", argomenti={"query": "x"}),)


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
        Raccolta("D01-u", "Domanda è", (Chiamata("q", "III", None, 5, esito="ok",
                                                 argomenti={"query": "q", "titolo": "III", "k": 5, "extra": [1]}),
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


def test_json_vecchio_senza_argomenti():
    # Un JSON scritto prima del campo "argomenti" si rilegge con argomenti vuoti.
    testo = ('{"casi": [{"codice": "D01-u", "domanda": "d", "chiamate": [{"query": "q", "titolo": null, '
             '"allegato": null, "k": 5, "esito": "ok"}], "errore": null, "secondi": 1}]}')
    (raccolta,) = raccolte_da_json(testo)
    assert raccolta.chiamate[0].argomenti == {}


def test_json_argomenti_non_oggetto():
    testo = ('{"casi": [{"codice": "D01-u", "domanda": "d", "chiamate": [{"query": "q", "argomenti": [1]}], '
             '"errore": null, "secondi": 1}]}')
    with pytest.raises(ValueError, match="argomenti"):
        raccolte_da_json(testo)


# --- Misura (compito 2) ---------------------------------------------------------------------------


def test_copiata():
    domanda = "Chi deve nominare il medico competente?"
    assert copiata("chi deve nominare il medico competente", domanda)
    assert copiata("  Chi deve nominare il medico competente?  ", domanda)
    assert copiata("Chi deve nominare il medico competente.", domanda)
    assert not copiata("nomina del medico competente", domanda)
    assert not copiata("", domanda)


class RicercaFinta:
    """Ricerca finta: registra gli argomenti ricevuti e restituisce i risultati scritti a mano per query."""

    def __init__(self, risultati: dict[str, list[tuple[str, float]]] | None = None):
        self.risultati = risultati or {}
        self.chiamate: list[tuple] = []

    def __call__(self, query, titolo, allegato, n):
        self.chiamate.append((query, titolo, allegato, n))
        return self.risultati.get(query, [])


def _caso(codice: str) -> Caso:
    return next(c for c in CASI if c.codice == codice)


def test_misura_raccolte_una_riga_per_ricerca():
    d07u, d07a = _caso("D07-u"), _caso("D07-a")
    ricerca = RicercaFinta({
        "medico competente nomina": [("art41_c1", 0.7), ("art18_c1_a", 0.6)],
        d07u.domanda: [("art18_c1_a", 0.5)],
    })
    raccolta = Raccolta("D07-u", d07u.domanda, (
        Chiamata("medico competente nomina", "I", None, 5, esito="ok"),
        Chiamata("obblighi del datore", None, None, None, esito="vuoto"),
    ), None, 3.0)

    righe = misura_raccolte([raccolta], ricerca)

    assert len(righe) == 2
    assert [r.chiamata for r in righe] == list(raccolta.chiamate)
    assert righe[0].misura.caso.domanda == "medico competente nomina"
    assert righe[0].misura.posizione == 2
    assert righe[0].misura.caso.attesi == d07u.attesi  # stessi attesi del caso
    assert righe[1].misura.posizione is None
    assert righe[0].utente.caso.codice == "D07-u" and righe[0].utente.posizione == 1
    assert righe[0].agente.caso.codice == "D07-a"
    assert righe[1].utente is righe[0].utente  # forme del caso misurate una volta sola
    # Le ricerche dell'agente con i SUOI filtri e i candidati della valutazione; poi utente e agente.
    assert ("medico competente nomina", "I", None, CANDIDATI) in ricerca.chiamate
    assert ("obblighi del datore", None, None, CANDIDATI) in ricerca.chiamate
    assert (d07a.domanda, d07a.titolo, d07a.allegato, CANDIDATI) in ricerca.chiamate
    assert len(ricerca.chiamate) == 4


def test_misura_raccolte_normalizza_i_filtri():
    # Come cerca_normativa: " iii " vale "III", "" vale nessun filtro.
    ricerca = RicercaFinta()
    raccolta = Raccolta("D01-u", "d", (Chiamata("q", " iii ", "", 5),), None, 1.0)
    misura_raccolte([raccolta], ricerca)
    assert ricerca.chiamate[0] == ("q", "III", None, CANDIDATI)


@pytest.mark.parametrize("chiamata, motivo", [
    (Chiamata("", None, None, None), "query"),
    (Chiamata("   ", None, None, None), "query"),
    (Chiamata("q", "XXX", None, None), "titolo"),
    (Chiamata("q", None, "III", None), "allegato"),
    (Chiamata("q", "I", "IV", None), "un solo filtro"),
])
def test_misura_raccolte_argomenti_non_validi(chiamata, motivo):
    # cerca_normativa avrebbe risposto con un errore: l'agente non ha ricevuto passaggi, non si misura.
    ricerca = RicercaFinta()
    (riga,) = misura_raccolte([Raccolta("D01-u", "d", (chiamata,), None, 1.0)], ricerca)
    assert riga.chiamata == chiamata
    assert riga.misura is None
    assert motivo in riga.non_misurata
    assert all(c[0] != chiamata.query for c in ricerca.chiamate)  # solo le forme utente e agente


def test_misura_raccolte_argomenti_non_json():
    # Il modello ha scritto argomenti non JSON: il motivo deve dirlo, non "query vuota".
    chiamata = Chiamata("", None, None, None, "errore", argomenti={"_testo": "{query: dpi, k: 5"})
    (riga,) = misura_raccolte([Raccolta("D01-u", "d", (chiamata,), None, 1.0)], RicercaFinta())
    assert riga.misura is None
    assert "argomenti non JSON" in riga.non_misurata
    assert "{query: dpi, k: 5" in riga.non_misurata


def test_misura_raccolte_senza_ricerche():
    (riga,) = misura_raccolte([Raccolta("D02-u", "d", (), "TEMPO_ESAURITO: oltre 150 s", 150.0)], RicercaFinta())
    assert riga.chiamata is None
    assert riga.misura is None
    assert riga.utente.caso.codice == "D02-u"


def test_misura_raccolte_codice_sconosciuto():
    with pytest.raises(ValueError, match="X99-u"):
        misura_raccolte([Raccolta("X99-u", "d", (), None, 1.0)], RicercaFinta())


def test_misura_raccolte_usa_la_funzione_di_misura_data():
    # main passa _cerca_o_fermati di valuta.py: un errore della ricerca ferma tutto nominando il caso.
    misurati = []

    def misura(caso, ricerca):
        misurati.append(caso.codice)
        return Misura(caso, None, None, 0.0, None, 1.0)

    misura_raccolte([Raccolta("D03-u", "d", (Chiamata("q", None, None, 5),), None, 1.0)], RicercaFinta(),
                    misura=misura)
    assert misurati == ["D03-u", "D03-u", "D03-a"]  # la query vera (con il codice del caso), utente, agente


# --- Tabella (compito 2) -------------------------------------------------------------------------


def _misura(caso: Caso, pos: int | None, massimo: float = 0.5, primo: str = "art1") -> Misura:
    return Misura(caso, pos, "atteso" if pos else None, massimo, primo, 100.0)


def _righe_della_tabella() -> list[RigaQuery]:
    """Quattro casi: A due ricerche (7 e 2), B errore senza ricerche, C atteso al 1°, D argomenti non validi."""
    a_u, a_a = _caso("D01-u"), _caso("D01-a")
    b_u, b_a = _caso("D02-u"), _caso("D02-a")
    c_u, c_a = _caso("D03-u"), _caso("D03-a")
    d_u, d_a = _caso("D04-u"), _caso("D04-a")
    ra = Raccolta("D01-u", a_u.domanda, (Chiamata(a_u.domanda, None, None, 5, "ok"),
                                         Chiamata("obblighi | datore", "I", None, None, "ok")), None, 10.0)
    rb = Raccolta("D02-u", b_u.domanda, (), "TEMPO_ESAURITO: oltre 150 s", 150.0)
    rc = Raccolta("D03-u", c_u.domanda, (Chiamata("dpi uso", None, None, 5, "ok"),), None, 8.0)
    rd = Raccolta("D04-u", d_u.domanda, (Chiamata("carrello", "XXX", None, 5, "errore"),), None, 9.0)
    ua, aa = _misura(a_u, 3), _misura(a_a, 1)
    ub, ab = _misura(b_u, None), _misura(b_a, 2)
    uc, ac = _misura(c_u, 1), _misura(c_a, 1)
    ud, ad = _misura(d_u, 20), _misura(d_a, None)
    return [
        RigaQuery(ra, ra.chiamate[0], _misura(a_u, 7, 0.61, "art18_c1"), ua, aa),
        RigaQuery(ra, ra.chiamate[1], _misura(a_u, 2), ua, aa),
        RigaQuery(rb, None, None, ub, ab),
        RigaQuery(rc, rc.chiamate[0], _misura(c_u, 1), uc, ac),
        RigaQuery(rd, rd.chiamate[0], None, ud, ad, non_misurata="titolo non valido: 'XXX'"),
    ]


def _sezione(testo: str, titolo: str) -> str:
    """Il testo della sezione "### <titolo>" fino alla sezione successiva."""
    return testo.split(f"### {titolo}")[1].split("###")[0]


def test_tabella_query_reali_righe():
    testo = tabella_query_reali({"nome": "prova", "etichetta": "base"}, _righe_della_tabella())
    assert "- **nome**: prova" in testo
    # Solo la sezione "Ricerche": quella "Dove si ferma ogni domanda" ha una riga per caso.
    ricerche = testo.split("## Ricerche")[1].split("## Riepilogo")[0]
    righe = [r for r in ricerche.splitlines() if r.startswith("| D0")]
    assert len(righe) == 5  # una per ricerca, una per il caso senza ricerche
    assert "| D01-u |" in righe[0] and "| sì |" in righe[0] and "| 7 |" in righe[0] and "| 0.61 |" in righe[0]
    assert "obblighi / datore" in righe[1] and "| no |" in righe[1] and "titolo I" in righe[1]
    assert "| 2 |" in righe[1]
    assert "nessuna ricerca" in righe[2] and "errore agente: TEMPO_ESAURITO: oltre 150 s" in righe[2]
    assert "non misurata: titolo non valido" in righe[4] and "| errore |" in righe[4]
    # La | dentro la query non aggiunge colonne.
    assert righe[1].count("|") == righe[0].count("|") == righe[2].count("|")


def test_tabella_query_reali_riepilogo_sulla_posizione_migliore():
    testo = tabella_query_reali({"nome": "prova"}, _righe_della_tabella())
    reali = _sezione(testo, "Query dell'agente")
    # Posizioni migliori per caso: A 2 (non 7), B assente, C 1, D non misurata → al 1° 1, nei 5 2, MRR 1.5/4.
    assert "atteso al 1° posto: 1, nei primi 5: 2 (su 4 casi)" in reali
    assert "MRR: 0.375" in reali
    utente = _sezione(testo, "Forma utente (stessa ricerca)")
    assert "atteso al 1° posto: 1, nei primi 5: 2 (su 4 casi)" in utente  # 3, —, 1, 20
    assert "MRR: 0.346" in utente
    agente = _sezione(testo, "Forma agente (stessa ricerca)")
    assert "atteso al 1° posto: 2, nei primi 5: 3 (su 4 casi)" in agente  # 1, 2, 1, —
    assert "MRR: 0.625" in agente


def test_tabella_query_reali_conteggi():
    altro = _sezione(tabella_query_reali({}, _righe_della_tabella()), "Comportamento dell'agente")
    assert "casi senza ricerche: 1 (di cui con errore dell'agente: 1)" in altro
    assert "ricerche: 4 (in media 1.0 per caso)" in altro  # 4 ricerche su 4 casi
    assert "query copiate dalla domanda: 1 su 4" in altro
    assert "ricerche non misurate (argomenti non validi): 1" in altro


# --- Comando (compito 3) --------------------------------------------------------------------------

OGGI = date(2026, 12, 13)


class AgenteFinto:
    """Agente finto: per ogni domanda una ricerca con la domanda in minuscolo (cioè copiata)."""

    def __init__(self):
        self.domande: list[str] = []

    def __call__(self, domanda: str) -> dict:
        self.domande.append(domanda)
        return _risposta(_strumento("cerca_normativa", query=domanda.lower(), k=5))


@pytest.fixture
def servizi_finti(monkeypatch):
    """Niente Qdrant, LM Studio né git: servizi, commit e ricerca "base" finti."""
    ricerca = RicercaFinta()
    monkeypatch.setattr(valuta, "controlla_servizi", lambda etichetta: {"collezione": "finta", "punti": "3"})
    monkeypatch.setattr(valuta, "_commit", lambda: "abc1234")
    monkeypatch.setitem(valuta.RICERCHE, "base", ricerca)
    return ricerca


def test_main_scrive_json_e_tabella(servizi_finti, tmp_path):
    agente = AgenteFinto()
    percorso = main(["--nome", "prova"], cartella=tmp_path, oggi=OGGI, agente=agente)

    assert percorso == tmp_path / "2026-12-13-query-reali-prova-base.md"
    assert len(agente.domande) == 12
    raccolte = raccolte_da_json((tmp_path / "2026-12-13-query-reali-prova.json").read_text(encoding="utf-8"))
    assert [r.codice for r in raccolte] == [c.codice for c in casi_utente()]
    testo = percorso.read_text(encoding="utf-8")
    for chiave in ("nome", "etichetta", "agente", "commit", "candidati", "raccolta", "collezione"):
        assert f"- **{chiave}**:" in testo
    assert "- **commit**: abc1234" in testo
    assert "query copiate dalla domanda: 12 su 12" in testo
    # Riscaldamento (1) + per caso: query reale, forma utente, forma agente.
    assert len(servizi_finti.chiamate) == 1 + 12 * 3


def test_main_non_sovrascrive_il_json(servizi_finti, tmp_path):
    (tmp_path / "2026-12-13-query-reali-prova.json").write_text("{}", encoding="utf-8")
    agente = AgenteFinto()
    with pytest.raises(SystemExit, match="esiste già"):
        main(["--nome", "prova"], cartella=tmp_path, oggi=OGGI, agente=agente)
    assert agente.domande == []
    assert servizi_finti.chiamate == []


def test_main_non_sovrascrive_la_tabella(servizi_finti, tmp_path):
    (tmp_path / "2026-12-13-query-reali-prova-base.md").write_text("", encoding="utf-8")
    agente = AgenteFinto()
    with pytest.raises(SystemExit, match="esiste già"):
        main(["--nome", "prova"], cartella=tmp_path, oggi=OGGI, agente=agente)
    assert agente.domande == []
    assert not (tmp_path / "2026-12-13-query-reali-prova.json").exists()


def test_main_da_file(servizi_finti, tmp_path):
    raccolte = [Raccolta("D07-u", _caso("D07-u").domanda, (Chiamata("nomina medico", None, None, 5, "ok"),),
                         None, 12.0)]
    sorgente = tmp_path / "raccolta.json"
    sorgente.write_text(raccolte_in_json(raccolte, {"nome": "vecchia"}), encoding="utf-8")
    agente = AgenteFinto()

    percorso = main(["--nome", "prova", "--da-file", str(sorgente)], cartella=tmp_path, oggi=OGGI, agente=agente)

    assert agente.domande == []  # l'agente non si chiama
    assert not (tmp_path / "2026-12-13-query-reali-prova.json").exists()  # nessuna nuova raccolta
    testo = percorso.read_text(encoding="utf-8")
    assert "nomina medico" in testo
    assert str(sorgente) in testo  # l'intestazione dice da quale raccolta viene la misura


def test_main_da_file_non_sovrascrive_ma_ignora_il_json(servizi_finti, tmp_path):
    # Con --da-file il .json del giorno non si scrive: se esiste già non è un problema.
    sorgente = tmp_path / "2026-12-13-query-reali-prova.json"
    sorgente.write_text(raccolte_in_json([], {}), encoding="utf-8")
    percorso = main(["--nome", "prova", "--da-file", str(sorgente)], cartella=tmp_path, oggi=OGGI,
                    agente=AgenteFinto())
    assert percorso.exists()


@pytest.mark.parametrize("contenuto", [None, "non json", '{"casi": [{"codice": "X99-u", "domanda": "d", '
                                                        '"chiamate": [], "errore": null, "secondi": 1}]}'])
def test_main_da_file_non_valido(servizi_finti, tmp_path, contenuto):
    sorgente = tmp_path / "raccolta.json"
    if contenuto is not None:  # None: file inesistente
        sorgente.write_text(contenuto, encoding="utf-8")
    with pytest.raises(SystemExit, match="da-file"):
        main(["--nome", "prova", "--da-file", str(sorgente)], cartella=tmp_path, oggi=OGGI, agente=AgenteFinto())
    assert servizi_finti.chiamate == []  # fermo prima di qualunque ricerca


@pytest.mark.parametrize("nome", ["../x", "Prova", "", "a b", "a_b", "-a"])
def test_main_nome_non_valido(servizi_finti, tmp_path, nome):
    with pytest.raises(SystemExit):
        main(["--nome", nome], cartella=tmp_path, oggi=OGGI, agente=AgenteFinto())
    assert list(tmp_path.iterdir()) == []


def test_main_servizi_spenti_prima_dell_agente(monkeypatch, tmp_path):
    def spenti(etichetta):
        raise SystemExit("Errore: Qdrant non raggiungibile")

    monkeypatch.setattr(valuta, "controlla_servizi", spenti)
    agente = AgenteFinto()
    with pytest.raises(SystemExit, match="Qdrant"):
        main(["--nome", "prova"], cartella=tmp_path, oggi=OGGI, agente=agente)
    assert agente.domande == []


def test_main_riscaldamento_prima_dell_agente(servizi_finti, monkeypatch, tmp_path):
    # LM Studio spento: la prima ricerca fallisce e ci si ferma PRIMA di minuti di domande all'agente.
    def spenta(query, titolo, allegato, n):
        raise ConnectionError("LM Studio spento")

    monkeypatch.setitem(valuta.RICERCHE, "base", spenta)
    agente = AgenteFinto()
    with pytest.raises(SystemExit, match="riscaldamento"):
        main(["--nome", "prova"], cartella=tmp_path, oggi=OGGI, agente=agente)
    assert agente.domande == []


def test_main_errore_ricerca_ferma(servizi_finti, monkeypatch, tmp_path):
    domanda_d02 = _caso("D02-u").domanda

    def ricerca(query, titolo, allegato, n):
        if query == domanda_d02.lower():  # la query "reale" del caso D02-u
            raise RuntimeError("Qdrant caduto")
        return []

    monkeypatch.setitem(valuta.RICERCHE, "base", ricerca)
    with pytest.raises(SystemExit, match="D02-u"):
        main(["--nome", "prova"], cartella=tmp_path, oggi=OGGI, agente=AgenteFinto())
    # La raccolta (minuti di agente) resta salvata: si riparte con --da-file. La tabella no.
    assert (tmp_path / "2026-12-13-query-reali-prova.json").exists()
    assert not (tmp_path / "2026-12-13-query-reali-prova-base.md").exists()


# --- Agente acceso prima della raccolta (revisione finale) ---------------------------------------


def test_controlla_agente_acceso():
    richieste = []

    def gestore(richiesta: httpx.Request) -> httpx.Response:
        richieste.append(richiesta)
        return httpx.Response(200, json={"stato": "ok"})

    controlla_agente("http://agente:8002/", trasporto=httpx.MockTransport(gestore))
    assert richieste[0].method == "GET"
    assert str(richieste[0].url) == "http://agente:8002/health"


@pytest.mark.parametrize("gestore", [
    lambda r: httpx.Response(500),
    lambda r: httpx.Response(200, json={"stato": "avvio"}),
    lambda r: httpx.Response(200, text="non json"),
])
def test_controlla_agente_non_pronto(gestore):
    with pytest.raises(SystemExit, match="agente"):
        controlla_agente("http://agente:8002", trasporto=httpx.MockTransport(gestore))


def test_controlla_agente_spento():
    def rifiuta(richiesta: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("rifiutata")

    with pytest.raises(SystemExit, match="127.0.0.1:9"):
        controlla_agente("http://127.0.0.1:9", trasporto=httpx.MockTransport(rifiuta))


def test_main_agente_vero_spento_si_ferma_prima(servizi_finti, monkeypatch, tmp_path):
    # Senza agente finto, main controlla /health dell'agente vero PRIMA delle domande: spento → niente file.
    controllati = []

    def spento(url):
        controllati.append(url)
        raise SystemExit(f"Errore: l'agente non risponde su {url}")

    monkeypatch.setattr(query_reali, "controlla_agente", spento)
    with pytest.raises(SystemExit, match="agente"):
        main(["--nome", "prova", "--agente", "http://127.0.0.1:9"], cartella=tmp_path, oggi=OGGI)
    assert controllati == ["http://127.0.0.1:9"]
    assert list(tmp_path.iterdir()) == []


def test_main_da_file_non_controlla_l_agente(servizi_finti, monkeypatch, tmp_path):
    def mai(url):
        raise AssertionError("con --da-file l'agente non serve")

    monkeypatch.setattr(query_reali, "controlla_agente", mai)
    sorgente = tmp_path / "raccolta.json"
    sorgente.write_text(raccolte_in_json([Raccolta("D01-u", "d", (), None, 1.0)], {}), encoding="utf-8")
    assert main(["--nome", "prova", "--da-file", str(sorgente)], cartella=tmp_path, oggi=OGGI).exists()


def test_main_tutti_i_casi_in_errore(servizi_finti, tmp_path):
    # Agente che risponde sempre con un errore (es. modello non caricato): la raccolta resta (costa poco e
    # dice cosa è successo), ma la tabella no, così il nome non si "brucia" con una misura vuota.
    def agente(domanda: str) -> dict:
        return _risposta(errore={"codice": "MODELLO_NON_DISPONIBILE", "messaggio": "LM Studio non risponde"})

    with pytest.raises(SystemExit, match="MODELLO_NON_DISPONIBILE"):
        main(["--nome", "prova"], cartella=tmp_path, oggi=OGGI, agente=agente)
    assert (tmp_path / "2026-12-13-query-reali-prova.json").exists()
    assert not (tmp_path / "2026-12-13-query-reali-prova-base.md").exists()


# --- Casi estesi (valutazione estesa del 15/12) ---------------------------------------------------


def test_casi_utente_estesi():
    from retrieval.valutazione.casi import CASI_ESTESI

    assert [c.codice for c in casi_utente("estesi")] == [c.codice for c in CASI_ESTESI]
    # Senza argomento: i casi fissi di prima, il comando di prima non cambia.
    assert casi_utente() == casi_utente("fissi")


def test_misura_raccolte_estesi():
    (riga,) = misura_raccolte([Raccolta("E01-u", "d", (Chiamata("riunione", None, None, 5),), None, 1.0)],
                              RicercaFinta(), gruppo="estesi")
    assert riga.utente.caso.codice == "E01-u"
    assert riga.agente is None  # i casi estesi non hanno la forma agente


def test_misura_raccolte_gruppo_sbagliato():
    # Un caso esteso letto come caso fisso: la raccolta non è di quel gruppo.
    with pytest.raises(ValueError, match="E01-u"):
        misura_raccolte([Raccolta("E01-u", "d", (), None, 1.0)], RicercaFinta())


def test_main_casi_estesi(servizi_finti, tmp_path):
    agente = AgenteFinto()
    main(["--nome", "estesi", "--casi", "estesi"], cartella=tmp_path, oggi=OGGI, agente=agente)

    assert len(agente.domande) == 30
    raccolte = raccolte_da_json((tmp_path / "2026-12-13-query-reali-estesi.json").read_text(encoding="utf-8"))
    assert [r.codice for r in raccolte] == [c.codice for c in casi_utente("estesi")]
    # Riscaldamento (1) + per caso: query reale e forma utente (nessuna forma agente).
    assert len(servizi_finti.chiamate) == 1 + 30 * 2
    assert servizi_finti.chiamate[0][0] == casi_utente("estesi")[0].domanda  # riscaldamento sul gruppo scelto


def test_main_da_file_gruppo_sbagliato(servizi_finti, tmp_path):
    # Una raccolta dei casi fissi riletta con --casi estesi: errore chiaro, prima di qualunque ricerca.
    file = tmp_path / "raccolta.json"
    file.write_text(raccolte_in_json([Raccolta("D01-u", "d", (), None, 1.0)], {}), encoding="utf-8")
    with pytest.raises(SystemExit, match="D01-u"):
        main(["--nome", "x", "--casi", "estesi", "--da-file", str(file)], cartella=tmp_path, oggi=OGGI)
    assert servizi_finti.chiamate == []


def test_attesa_agente_300():
    # L'agente si ferma da solo a AGENT_SCADENZA_SECONDI=240 s: chi misura deve aspettare di più.
    assert query_reali.ATTESA_AGENTE == 300.0


# --- Fonti citate e "dove si ferma ogni domanda" (valutazione estesa, Task 3) -------------------


@pytest.mark.parametrize("sezione, atteso", [
    ("art. 17, comma 1, lettera a)", "art17_c1_a"),
    ("art. 73, comma 4", "art73_c4"),
    ("art. 3-bis", "art3-bis"),
    ("art. 28, comma 3-bis", "art28_c3-bis"),
    ("art. 2, comma 1, lettera b-bis)", "art2_c1_b-bis"),
    ("Allegato IV", "allIV"),
    ("Allegato XLIII-bis", "allXLIII-bis"),
    ("Allegato 3A", "all3A"),
    ("D.Lgs. 81/2008, art. 73, comma 4", "art73_c4"),  # anche con il documento davanti (campo `fonte`)
    ("testo libero", None),
    ("", None),
])
def test_id_da_fonte(sezione, atteso):
    assert query_reali.id_da_fonte(sezione) == atteso


@pytest.mark.parametrize("fonti, attesi, esito", [
    (("art. 17, comma 1, lettera a)",), ("art17",), "sì"),
    (("Allegato IV",), ("allIV_p2",), "sì"),  # gli allegati si citano per intero (contratto)
    (("art. 28",), ("art28_c2",), "parziale"),
    (("art. 17, comma 1",), ("art17_c1_a",), "parziale"),
    (("art. 42, comma 1",), ("art37_c1",), "no"),
    (("art. 73, comma 4",), ("art73_c4-bis",), "no"),  # regola del prefisso: c4 non è c4-bis
    (("testo libero", "art. 35, comma 4"), ("art35_c1", "art35_c4"), "sì"),
    (("Allegato V",), ("allIV_p2",), "no"),
    ((), ("art17",), "no"),
    (None, ("art17",), "—"),  # raccolte vecchie: fonti non salvate, non misurabile
])
def test_citazione(fonti, attesi, esito):
    assert query_reali.citazione(fonti, attesi) == esito


def _caso_esteso(codice: str) -> Caso:
    from retrieval.valutazione.casi import CASI_ESTESI

    return next(c for c in CASI_ESTESI if c.codice == codice)


def _righe_caso(*ricerche: tuple[int | None, int | None], fonti: tuple[str, ...] | None = ("art. 35, comma 1",),
                errore: str | None = None, non_misurata: bool = False) -> list[RigaQuery]:
    """Le righe di E01-u (attesi art35_c1, art35_c4): una per ricerca (k, posizione), una sola se nessuna."""
    caso = _caso_esteso("E01-u")
    chiamate = tuple(Chiamata("riunione", None, None, k) for k, _ in ricerche)
    raccolta = Raccolta("E01-u", caso.domanda, chiamate, errore, 1.0, fonti)
    utente = _misura(caso, 2)
    if not ricerche:
        return [RigaQuery(raccolta, None, None, utente, None)]
    return [RigaQuery(raccolta, c, None if non_misurata else _misura(caso, pos), utente, None,
                      non_misurata="titolo non valido" if non_misurata else None)
            for c, (_, pos) in zip(chiamate, ricerche)]


def test_entro_il_k_piu_ricerche():
    # k=3 con l'atteso al 4° non basta, ma la seconda ricerca (k assente = 5) lo ha al 5°.
    assert query_reali.entro_il_k(_righe_caso((3, 4), (None, 5)))
    assert not query_reali.entro_il_k(_righe_caso((3, 4)))
    assert not query_reali.entro_il_k(_righe_caso((None, 6)))  # k assente vale 5, non "tutti i candidati"
    assert not query_reali.entro_il_k(_righe_caso((5, None)))
    assert not query_reali.entro_il_k(_righe_caso())


@pytest.mark.parametrize("righe, passo", [
    (_righe_caso((5, 1)), "ok"),
    (_righe_caso((5, 1), fonti=None), "ok"),  # citazione non misurabile: ci si ferma alla ricerca
    (_righe_caso((5, 1), fonti=("art. 35",)), "cita in parte"),
    (_righe_caso((5, 1), fonti=("art. 42, comma 1",)), "non cita"),
    (_righe_caso((5, 1), fonti=()), "non cita"),
    (_righe_caso((3, 4)), "k troppo piccolo"),
    (_righe_caso((5, 9)), "ricerca non trova"),
    (_righe_caso((5, None)), "ricerca non trova"),
    (_righe_caso((5, None), non_misurata=True), "argomenti non validi"),
    (_righe_caso(), "agente non cerca"),
    (_righe_caso(errore="TEMPO_ESAURITO: oltre 240 s", fonti=()), "errore dell'agente"),
    # Errore DOPO una ricerca riuscita: conta la ricerca (le fonti vuote dicono "non cita").
    (_righe_caso((5, 1), errore="TEMPO_ESAURITO: oltre 240 s", fonti=()), "non cita"),
])
def test_passo(righe, passo):
    assert query_reali.passo(righe) == passo


def test_estrai_fonti():
    risposta = {"fonti": [{"documento": "D.Lgs. 81/2008", "sezione": "art. 17, comma 1"}, {"documento": "x"},
                          "non un oggetto", {"sezione": 3}, {"sezione": "Allegato IV"}]}
    assert query_reali.estrai_fonti(risposta) == ("art. 17, comma 1", "Allegato IV")
    assert query_reali.estrai_fonti({}) == ()
    assert query_reali.estrai_fonti({"fonti": "art. 17"}) == ()


def test_raccogli_salva_le_fonti():
    def agente(domanda):
        if "rotto" in domanda:
            raise httpx.ReadTimeout("scaduto")
        return {**_risposta(), "fonti": [{"documento": "D.Lgs. 81/2008", "sezione": "art. 35, comma 1"}]}

    casi = [replace_domanda(_caso_esteso("E01-u"), "riunione"), replace_domanda(_caso_esteso("E02-u"), "rotto")]
    buona, rotta = raccogli(casi, agente, orologio=_orologio(0, 1, 1, 2))
    assert buona.fonti == ("art. 35, comma 1",)
    assert rotta.fonti is None  # nessuna risposta: non si sa che cosa avrebbe citato


def replace_domanda(caso: Caso, domanda: str) -> Caso:
    from dataclasses import replace

    return replace(caso, domanda=domanda)


def test_fonti_json_andata_e_ritorno():
    raccolte = [Raccolta("E01-u", "d", (), None, 1.0, ("art. 35, comma 1",)), Raccolta("E02-u", "d", (), None, 1.0)]
    assert raccolte_da_json(raccolte_in_json(raccolte, {})) == raccolte


def test_json_vecchio_senza_fonti():
    testo = json.dumps({"casi": [{"codice": "D01-u", "domanda": "d", "chiamate": [], "errore": None, "secondi": 1}]})
    (raccolta,) = raccolte_da_json(testo)
    assert raccolta.fonti is None


@pytest.mark.parametrize("fonti", ["art. 17", [3], {"sezione": "art. 17"}])
def test_json_fonti_non_valide(fonti):
    testo = json.dumps({"casi": [{"codice": "D01-u", "domanda": "d", "chiamate": [], "errore": None, "secondi": 1,
                                  "fonti": fonti}]})
    with pytest.raises(ValueError, match="fonti"):
        raccolte_da_json(testo)


def test_tabella_dove_si_ferma():
    # _righe_della_tabella: A entro il k (2° con k assente), B errore senza ricerche, C al 1°, D non misurata.
    testo = tabella_query_reali({}, _righe_della_tabella())
    assert "- atteso entro il k della chiamata: 2 (su 4 casi)" in _sezione(testo, "Query dell'agente")
    sezione = testo.split("## Dove si ferma ogni domanda")[1]
    righe = [r for r in sezione.splitlines() if r.startswith("| D0")]
    assert len(righe) == 4  # una per caso, non per ricerca
    assert righe[0] == "| D01-u | sì | sì | — | ok | 3 | sì |"
    assert righe[1] == "| D02-u | no | — | — | errore dell'agente | — | no |"
    assert righe[3] == "| D04-u | sì | no | — | argomenti non validi | 20 | no |"
    for riga in ("- ok: 2", "- errore dell'agente: 1", "- argomenti non validi: 1", "- ricerca non trova: 0"):
        assert riga in sezione
    assert "senza soglia" in sezione

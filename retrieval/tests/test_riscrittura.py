"""Test di retrieval/riscrittura.py, senza LM Studio.

Come in test_rerank.py: al posto di httpx.post mettiamo una funzione finta che registra cosa le viene
passato (URL, corpo JSON, timeout) e restituisce una risposta scelta dal test.
"""

import json

import httpx
import pytest

from retrieval import riscrittura
from retrieval.configurazione import ErroreConfigurazione
from retrieval.riscrittura import ErroreRiscrittura, riscrittura_attiva, riscrivi


def _risposta_modello(contenuto: str) -> httpx.Response:
    """Risposta 200 nella forma di /chat/completions, con `contenuto` come testo del messaggio."""
    return httpx.Response(200, json={"choices": [{"message": {"content": contenuto}}]})


@pytest.fixture
def riscrittura_finta(monkeypatch):
    """Imposta le due variabili e sostituisce httpx.post con un finto.

    Restituisce un dizionario: il test mette in "risposta" cosa deve rispondere il finto (una
    httpx.Response o un'eccezione da sollevare) e legge in "chiamate" cosa ha ricevuto.
    """
    # Barra finale apposta: l'URL finale non deve avere "//".
    monkeypatch.setenv("RISCRITTURA_BASE_URL", "http://lm:1234/v1/")
    monkeypatch.setenv("RISCRITTURA_MODEL", "modello-finto")
    stato = {
        "chiamate": [],
        "risposta": _risposta_modello(json.dumps({"query": ["a", "b"]})),
    }

    def post_finto(url, json, timeout):
        stato["chiamate"].append({"url": url, "json": json, "timeout": timeout})
        if isinstance(stato["risposta"], Exception):
            raise stato["risposta"]
        risposta = stato["risposta"]
        # raise_for_status() vuole sapere a quale richiesta appartiene la risposta.
        risposta.request = httpx.Request("POST", url)
        return risposta

    monkeypatch.setattr(riscrittura.httpx, "post", post_finto)
    return stato


# --- riscrittura_attiva -------------------------------------------------------------------------------


@pytest.mark.parametrize("base_url, modello, atteso", [
    (None, None, False),
    ("http://lm:1234/v1", None, False),
    (None, "modello", False),
    ("http://lm:1234/v1", "   ", False),   # di soli spazi vale come vuota
    ("http://lm:1234/v1", "modello", True),
], ids=["nessuna", "solo_base_url", "solo_model", "model_di_spazi", "tutte_e_due"])
def test_attiva_solo_con_le_due_variabili(monkeypatch, base_url, modello, atteso):
    if base_url is not None:
        monkeypatch.setenv("RISCRITTURA_BASE_URL", base_url)
    if modello is not None:
        monkeypatch.setenv("RISCRITTURA_MODEL", modello)
    assert riscrittura_attiva() is atteso


def test_spenta_in_ogni_test():
    # ambiente_pulito (conftest.py) toglie le due variabili: chi lancia la suite con la riscrittura
    # accesa non deve cambiare i test di oggi di test_search.py.
    assert riscrittura_attiva() is False


# --- riscrivi: richiesta e query ---------------------------------------------------------------------


def test_richiesta_inviata(riscrittura_finta):
    riscrivi("domanda")
    (chiamata,) = riscrittura_finta["chiamate"]
    assert chiamata["url"] == "http://lm:1234/v1/chat/completions"
    corpo = chiamata["json"]
    assert corpo["model"] == "modello-finto"
    assert corpo["temperature"] == 0
    # Prima il prompt di sistema, poi la domanda così com'è.
    assert corpo["messages"][0]["role"] == "system"
    assert corpo["messages"][-1] == {"role": "user", "content": "domanda"}
    # Schema JSON (lezione 8, slide 14): il modello deve rispondere {"query": [...]}.
    assert corpo["response_format"]["type"] == "json_schema"
    schema = corpo["response_format"]["json_schema"]["schema"]
    assert schema["required"] == ["query"]
    assert chiamata["timeout"] == 60.0


def test_prompt_senza_esempi_dei_casi_di_prova(riscrittura_finta):
    # Il prompt non deve suggerire le parole dei casi di prova: la misura premierebbe un prompt su misura.
    riscrivi("domanda")
    sistema = riscrittura_finta["chiamate"][0]["json"]["messages"][0]["content"].casefold()
    for parola in ("agenti chimici", "sanzion", "saldatur", "marcatura", "rumore"):
        assert parola not in sistema


def _prompt_inviato(riscrittura_finta) -> str:
    riscrivi("domanda")
    return riscrittura_finta["chiamate"][0]["json"]["messages"][0]["content"]


def test_prompt_senza_domande_dei_casi_di_prova(riscrittura_finta):
    # Guardia per l'esempio del prompt (prompt 2, 15/12): non deve copiare nessuna domanda dei casi di prova.
    from retrieval.valutazione.casi import CASI, CASI_ESTESI

    sistema = _prompt_inviato(riscrittura_finta).casefold()
    for caso in [*CASI, *CASI_ESTESI]:
        assert caso.domanda.casefold() not in sistema, caso.codice


def test_prompt_chiede_frasi_complete(riscrittura_finta):
    # Diagnosi del 15/12: con il primo prompt il modello spezzava la domanda in parole singole ("obbligo",
    # "uso", "RSPP"), che trovano frammenti qualsiasi e con la RRF mettono in minoranza la domanda originale.
    sistema = _prompt_inviato(riscrittura_finta).casefold()
    assert "frase completa" in sistema
    assert "non spezzare" in sistema
    # Il vecchio invito "una query per parte" il modello lo leggeva come "una query per concetto".
    assert "per parte" not in sistema


def test_prompt_esempio_valido(riscrittura_finta):
    # L'esempio deve rispettare lo schema che chiediamo (un modello imita l'esempio, anche negli errori)
    # e mostrare frasi complete, non parole singole.
    import re

    sistema = _prompt_inviato(riscrittura_finta)
    trovato = re.search(r'\{"query": \[.*?\]\}', sistema)
    assert trovato, "nel prompt manca l'esempio di risposta JSON"
    query = json.loads(trovato.group())["query"]
    assert 1 <= len(query) <= riscrittura.MAX_QUERY
    for q in query:
        assert len(q.split()) >= 6, q


def test_query_restituite(riscrittura_finta):
    assert riscrivi("domanda") == ["a", "b"]


def test_pulizia(riscrittura_finta):
    # Spazi agli estremi tolti; vuote, doppioni (senza badare a maiuscole), la domanda stessa e le non
    # stringhe scartate; al massimo 3.
    riscrittura_finta["risposta"] = _risposta_modello(
        json.dumps({"query": [" a ", "", "A", "  Domanda ", 3, "b", "c", "d"]})
    )
    assert riscrivi("domanda") == ["a", "b", "c"]


def test_spazi_interni_contano_come_uno(riscrittura_finta):
    # "obblighi  del   datore" e "obblighi del datore" sono la stessa query: la seconda è un doppione.
    riscrittura_finta["risposta"] = _risposta_modello(
        json.dumps({"query": ["obblighi  del   datore", "Obblighi del datore", "la  domanda"]})
    )
    assert riscrivi("La domanda") == ["obblighi  del   datore"]


def test_troncate_a_200_caratteri(riscrittura_finta):
    riscrittura_finta["risposta"] = _risposta_modello(json.dumps({"query": ["x" * 500]}))
    assert riscrivi("domanda") == ["x" * 200]


def test_nessuna_query_nuova_lista_vuota(riscrittura_finta):
    # Il modello ripete la domanda: nessuna query nuova, ma non è un errore.
    riscrittura_finta["risposta"] = _risposta_modello(json.dumps({"query": ["domanda"]}))
    assert riscrivi("domanda") == []


# --- riscrivi: risposte non utilizzabili --------------------------------------------------------------


@pytest.mark.parametrize("contenuto", [
    "non json",
    '```json\n{"query": ["a"]}\n```',   # alcuni modelli ignorano response_format: non si indovina
    "[]",
    '{"query": "a"}',
    "{}",
], ids=["non_json", "blocco_markdown", "lista", "query_stringa", "senza_query"])
def test_risposta_non_valida(riscrittura_finta, contenuto):
    riscrittura_finta["risposta"] = _risposta_modello(contenuto)
    with pytest.raises(ErroreRiscrittura):
        riscrivi("domanda")


@pytest.mark.parametrize("risposta", [
    httpx.Response(200, json={}),
    httpx.Response(200, json={"choices": []}),
    httpx.Response(200, json={"choices": [{"message": {"content": None}}]}),
    httpx.Response(200, text="non json"),
], ids=["senza_choices", "choices_vuota", "content_null", "corpo_non_json"])
def test_corpo_non_valido(riscrittura_finta, risposta):
    riscrittura_finta["risposta"] = risposta
    with pytest.raises(ErroreRiscrittura):
        riscrivi("domanda")


def test_errore_http(riscrittura_finta):
    riscrittura_finta["risposta"] = httpx.Response(500, text="guasto")
    with pytest.raises(ErroreRiscrittura) as info:
        riscrivi("domanda")
    assert "500" in str(info.value) and "guasto" in str(info.value)


@pytest.mark.parametrize("eccezione", [httpx.ConnectError("rifiutata"), httpx.ReadTimeout("lento")],
                         ids=["rete", "timeout"])
def test_non_raggiungibile(riscrittura_finta, eccezione):
    riscrittura_finta["risposta"] = eccezione
    with pytest.raises(ErroreRiscrittura, match=r"non raggiungibile.*http://lm:1234/v1/chat/completions"):
        riscrivi("domanda")


def test_url_malformato(monkeypatch):
    # Niente finto: è il vero httpx a rifiutare la porta "abc" (InvalidURL non è un HTTPError).
    monkeypatch.setenv("RISCRITTURA_BASE_URL", "http://lm:abc/v1")
    monkeypatch.setenv("RISCRITTURA_MODEL", "modello")
    with pytest.raises(ErroreRiscrittura, match="abc"):
        riscrivi("domanda")


@pytest.mark.parametrize("mancante", ["RISCRITTURA_BASE_URL", "RISCRITTURA_MODEL"])
def test_variabile_mancante(riscrittura_finta, monkeypatch, mancante):
    monkeypatch.delenv(mancante)
    with pytest.raises(ErroreConfigurazione, match=mancante):
        riscrivi("domanda")
    assert riscrittura_finta["chiamate"] == []

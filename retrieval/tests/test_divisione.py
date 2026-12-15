"""Test di retrieval/divisione.py, senza LM Studio.

Stesso schema di test_riscrittura.py: al posto di httpx.post mettiamo una funzione finta che registra cosa le
viene passato (URL, corpo JSON, timeout) e restituisce una risposta scelta dal test.
"""

import json

import httpx
import pytest

from retrieval import divisione
from retrieval.configurazione import ErroreConfigurazione
from retrieval.divisione import MAX_CARATTERI, MAX_PARTI, ErroreDivisione, divisione_attiva, dividi


def _risposta_modello(contenuto: str | None) -> httpx.Response:
    """Risposta 200 nella forma di /chat/completions, con `contenuto` come testo del messaggio."""
    return httpx.Response(200, json={"choices": [{"message": {"content": contenuto}}]})


def _risposta_json(doppia: object, parti: object) -> httpx.Response:
    """Risposta del modello con il JSON {"doppia": ..., "parti": ...}."""
    return _risposta_modello(json.dumps({"doppia": doppia, "parti": parti}))


@pytest.fixture
def divisione_finta(monkeypatch):
    """Imposta le variabili LLM_* e sostituisce httpx.post con un finto.

    Restituisce un dizionario: il test mette in "risposta" cosa deve rispondere il finto (una httpx.Response o
    un'eccezione da sollevare) e legge in "chiamate" cosa ha ricevuto.
    """
    # Barra finale apposta: l'URL finale non deve avere "//".
    monkeypatch.setenv("LLM_BASE_URL", "http://lm:1234/v1/")
    monkeypatch.setenv("LLM_MODEL", "modello-finto")
    stato = {"chiamate": [], "risposta": _risposta_json(False, [])}

    def post_finto(url, json, timeout):
        stato["chiamate"].append({"url": url, "json": json, "timeout": timeout})
        if isinstance(stato["risposta"], Exception):
            raise stato["risposta"]
        risposta = stato["risposta"]
        # raise_for_status() vuole sapere a quale richiesta appartiene la risposta.
        risposta.request = httpx.Request("POST", url)
        return risposta

    monkeypatch.setattr(divisione.httpx, "post", post_finto)
    return stato


# --- divisione_attiva ---------------------------------------------------------------------------------


@pytest.mark.parametrize("base_url, modello, atteso", [
    (None, None, False),
    ("http://lm:1234/v1", None, False),
    (None, "modello", False),
    ("http://lm:1234/v1", "   ", False),   # di soli spazi vale come vuota
    ("http://lm:1234/v1", "modello", True),
], ids=["nessuna", "solo_base_url", "solo_model", "model_di_spazi", "tutte_e_due"])
def test_attiva_solo_con_le_due_variabili(monkeypatch, base_url, modello, atteso):
    if base_url is not None:
        monkeypatch.setenv("LLM_BASE_URL", base_url)
    if modello is not None:
        monkeypatch.setenv("LLM_MODEL", modello)
    assert divisione_attiva() is atteso


@pytest.mark.parametrize("interruttore, atteso", [
    ("0", False),
    ("1", True),
    (None, True),   # assente = accesa (design, "Quando è accesa")
], ids=["zero", "uno", "assente"])
def test_spenta_con_interruttore_a_zero(monkeypatch, interruttore, atteso):
    monkeypatch.setenv("LLM_BASE_URL", "http://lm:1234/v1")
    monkeypatch.setenv("LLM_MODEL", "modello")
    if interruttore is not None:
        monkeypatch.setenv("RETRIEVAL_DIVIDI_DOMANDE", interruttore)
    assert divisione_attiva() is atteso


def test_spenta_in_ogni_test():
    # ambiente_pulito (conftest.py) toglie le variabili LLM_*: chi lancia la suite con quelle variabili
    # impostate non deve far chiamare LM Studio ai test di oggi.
    assert divisione_attiva() is False


# --- dividi: richiesta --------------------------------------------------------------------------------


def test_corpo_della_richiesta(divisione_finta):
    dividi("domanda")
    (chiamata,) = divisione_finta["chiamate"]
    assert chiamata["url"] == "http://lm:1234/v1/chat/completions"
    corpo = chiamata["json"]
    assert corpo["model"] == "modello-finto"
    assert corpo["temperature"] == 0
    assert corpo["max_tokens"] == 150
    # Prima il prompt di sistema, poi la domanda così com'è.
    assert corpo["messages"][0]["role"] == "system"
    assert corpo["messages"][-1] == {"role": "user", "content": "domanda"}
    assert corpo["response_format"]["type"] == "json_schema"
    schema = corpo["response_format"]["json_schema"]["schema"]
    assert sorted(schema["required"]) == ["doppia", "parti"]
    assert chiamata["timeout"] == 20.0


def test_prompt_senza_esempi_dei_casi_di_prova(divisione_finta):
    # Il prompt non deve suggerire le parole delle domande doppie di prova (M01-M12) né quelle della prova del
    # §8.4: la misura premierebbe un prompt su misura.
    dividi("domanda")
    sistema = divisione_finta["chiamate"][0]["json"]["messages"][0]["content"].casefold()
    for parola in ("medico", "visita", "rspp", "dpi", "rumore", "cantiere", "estintor"):
        assert parola not in sistema


# --- dividi: risposte del modello ---------------------------------------------------------------------


def test_domanda_doppia(divisione_finta):
    divisione_finta["risposta"] = _risposta_json(True, ["Chi nomina il medico?", "Ogni quanto la visita?"])
    assert dividi("Chi nomina il medico e ogni quanto la visita?") == [
        "Chi nomina il medico?",
        "Ogni quanto la visita?",
    ]


@pytest.mark.parametrize("parti", [[], ["a", "b"]], ids=["senza_parti", "parti_ma_non_doppia"])
def test_domanda_singola(divisione_finta, parti):
    # "doppia: false" decide: anche se il modello scrive delle parti, la domanda resta singola.
    divisione_finta["risposta"] = _risposta_json(False, parti)
    assert dividi("domanda") == []


@pytest.mark.parametrize("parti", [
    ["Chi nomina il medico?"],
    ["Chi nomina il medico?", "  chi  NOMINA il medico? "],
    ["La domanda", "la  domanda"],
], ids=["una_parte", "parti_uguali", "uguali_alla_domanda"])
def test_una_parte_sola_e_singola(divisione_finta, parti):
    # Meno di 2 parti valide dopo la pulizia = domanda singola (Review Focus 4).
    divisione_finta["risposta"] = _risposta_json(True, parti)
    assert dividi("La domanda") == []


def test_pulizia_delle_parti(divisione_finta):
    # Non stringhe e vuote scartate, spazi agli estremi tolti, troncate a MAX_CARATTERI, al massimo MAX_PARTI.
    divisione_finta["risposta"] = _risposta_json(
        True, [3, "", "   ", " a ", None, "x" * 500, "b", "c", "d"]
    )
    parti = dividi("domanda")
    assert parti == ["a", "x" * MAX_CARATTERI, "b"]
    assert len(parti) == MAX_PARTI


# --- dividi: errori -----------------------------------------------------------------------------------


@pytest.mark.parametrize("risposta", [
    httpx.Response(500, text="guasto"),
    httpx.ConnectError("rifiutata"),
    httpx.ReadTimeout("lento"),
    _risposta_modello("non json"),
    _risposta_modello(None),
    _risposta_json(True, "a"),
    _risposta_modello(json.dumps({"parti": ["a", "b"]})),
    _risposta_json("sì", ["a", "b"]),   # lo schema dice bool: una stringa non si interpreta
    httpx.Response(200, json={"choices": []}),
], ids=["http_500", "rete", "timeout", "non_json", "content_null", "parti_non_lista", "doppia_mancante",
        "doppia_non_booleana", "choices_vuota"])
def test_errori(divisione_finta, risposta):
    divisione_finta["risposta"] = risposta
    with pytest.raises(ErroreDivisione):
        dividi("domanda")


def test_errore_http_con_motivo(divisione_finta):
    # Il motivo del rifiuto (es. modello non caricato) è nel corpo: deve arrivare nel messaggio, e quindi nel log.
    divisione_finta["risposta"] = httpx.Response(500, text="guasto")
    with pytest.raises(ErroreDivisione) as info:
        dividi("domanda")
    assert "500" in str(info.value) and "guasto" in str(info.value)


@pytest.mark.parametrize("mancante", ["LLM_BASE_URL", "LLM_MODEL"])
def test_variabile_mancante(divisione_finta, monkeypatch, mancante):
    monkeypatch.delenv(mancante)
    with pytest.raises(ErroreConfigurazione, match=mancante):
        dividi("domanda")
    assert divisione_finta["chiamate"] == []

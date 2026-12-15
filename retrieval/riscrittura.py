"""Riscrittura della domanda in query di ricerca con un LLM (LM Studio), usata da search.py.

Esperimento (design retrieval/docs/2026-12-15-riscrittura-query-design.md; lezione 8, slide 10, 11 e 14): si
accende solo se RISCRITTURA_BASE_URL e RISCRITTURA_MODEL sono impostate tutte e due; spenta, la ricerca resta
quella di sempre.

Perché riscrivere: l'utente scrive "chi salda respira i fumi", il decreto parla di "agenti chimici pericolosi".
L'embedding avvicina le frasi con un significato simile, ma quando le PAROLE sono molto diverse il frammento
giusto può finire oltre il 50° posto, dove nemmeno il reranker lo vede (riordina solo i candidati già trovati).
Un LLM che conosce il linguaggio giuridico può tradurre la domanda in 1–3 query "con le parole del decreto".
La domanda originale non si butta: search.py cerca con lei E con le query riscritte, e fonde le liste (RRF).

API (compatibile OpenAI, come LM Studio): POST {RISCRITTURA_BASE_URL}/chat/completions con il prompt e
"response_format" con uno schema JSON, così il modello è vincolato a rispondere {"query": ["...", ...]}.
Il testo del messaggio (choices[0].message.content) è a sua volta una stringa JSON da leggere.
"""

import json

import httpx

from retrieval.configurazione import ErroreConfigurazione, variabile_obbligatoria

# Secondi. Un modello 7B locale risponde in pochi secondi; oltre il minuto qualcosa non va.
TIMEOUT_RISCRITTURA: float = 60.0
# Al massimo 3 query nuove: ognuna costa una ricerca su Qdrant in più, e più liste diluiscono la RRF.
MAX_QUERY: int = 3
# Una query di ricerca è una frase breve: un testo più lungo vuol dire che il modello sta "rispondendo".
MAX_CARATTERI: int = 200

# Il prompt NON contiene esempi presi dai casi di prova (design, "Misura"): altrimenti la misura premierebbe
# un prompt adattato alle domande che già conosciamo. L'esempio è sul rischio elettrico, argomento che non
# compare in nessun caso (test_prompt_senza_domande_dei_casi_di_prova).
# Prompt 2 (15/12, dopo la diagnosi in valutazione-ricerca.md §8.3): con il primo ("query brevi", "una query
# per parte") il modello spezzava la domanda in parole singole ("obbligo", "uso"), che trovano frammenti
# qualsiasi e con la RRF mettono in minoranza la domanda originale. Ora: frasi complete, più query solo per
# richieste distinte, un esempio che mostra la forma della risposta.
PROMPT_SISTEMA: str = (
    "Trasformi domande sulla salute e sicurezza sul lavoro in query di ricerca per il testo del D.Lgs. 81/2008. "
    "Ogni query è una frase completa di 6-15 parole che riformula TUTTA la richiesta con le parole che userebbe "
    "il decreto: lessico tecnico e giuridico invece delle parole di tutti i giorni (chi ha l'obbligo, su che "
    "cosa, che cosa prevede). Non spezzare la domanda in parole o concetti singoli: una query di una o due "
    "parole non serve. Scrivi una query per ogni richiesta distinta della domanda; se la richiesta è una sola, "
    "scrivi una o due formulazioni della stessa richiesta. Al massimo 3 query. Non scrivere nomi di persone, di "
    "aziende o di luoghi. "
    "Esempio. Domanda: «Chi lavora vicino ai cavi della corrente rischia la scossa: cosa deve fare il "
    "titolare?» Risposta: "
    '{"query": ["obblighi del datore di lavoro per la protezione dei lavoratori dai rischi di natura '
    'elettrica", "misure di sicurezza per i lavori in prossimità di parti attive di impianti elettrici"]}. '
    "Rispondi solo con il JSON richiesto."
)

# Schema JSON della risposta (lezione 8, slide 14): un oggetto con una lista di stringhe "query".
SCHEMA_RISPOSTA: dict = {
    "type": "object",
    "properties": {"query": {"type": "array", "items": {"type": "string"}}},
    "required": ["query"],
}


class ErroreRiscrittura(Exception):
    """Il modello di riscrittura non risponde o risponde in modo non utilizzabile."""


def riscrittura_attiva() -> bool:
    """True se RISCRITTURA_BASE_URL e RISCRITTURA_MODEL sono impostate e non vuote. Lette a OGNI chiamata.

    Spenta è il valore predefinito: nei container le variabili non ci sono (non sono in .env.example né nel
    Compose). Due variabili proprie, come RERANK_BASE_URL, per non dipendere da quelle dell'agente.
    """
    try:
        variabile_obbligatoria("RISCRITTURA_BASE_URL")
        variabile_obbligatoria("RISCRITTURA_MODEL")
    except ErroreConfigurazione:  # una delle due manca, è vuota o di soli spazi
        return False
    return True


def _chiave(testo: str) -> str:
    """Forma di confronto: spazi ripetuti ridotti a uno, senza badare alle maiuscole.

    Serve a riconoscere i doppioni e la domanda stessa ("Obblighi  del datore" = "obblighi del datore").
    """
    return " ".join(testo.split()).casefold()


def _pulisci(domanda: str, query: list[object]) -> list[str]:
    """Le query utilizzabili, nell'ordine dato dal modello.

    Scarta le non stringhe, le vuote, i doppioni e quelle uguali alla domanda (cercarle di nuovo non aggiunge
    nulla); toglie gli spazi agli estremi; ne tiene al massimo MAX_QUERY, troncate a MAX_CARATTERI.
    """
    viste = {_chiave(domanda)}
    nuove: list[str] = []
    for q in query:
        if not isinstance(q, str):
            continue
        chiave = _chiave(q)
        if not chiave or chiave in viste:
            continue
        viste.add(chiave)
        nuove.append(q.strip()[:MAX_CARATTERI])
        if len(nuove) == MAX_QUERY:
            break
    return nuove


def riscrivi(domanda: str, timeout: float = TIMEOUT_RISCRITTURA) -> list[str]:
    """Da 0 a MAX_QUERY query di ricerca NUOVE per `domanda` (mai la domanda stessa).

    Una lista vuota non è un errore: il modello ha risposto bene ma non ha trovato altro da dire.
    Solleva ErroreConfigurazione se manca una delle due variabili, ErroreRiscrittura se il modello non è
    raggiungibile o la risposta non è valida. search.py, in tutti e due i casi, cerca con la sola domanda.
    """
    # rstrip("/"): con ".../v1/" non vogliamo ".../v1//chat/completions".
    url = variabile_obbligatoria("RISCRITTURA_BASE_URL").rstrip("/") + "/chat/completions"
    modello = variabile_obbligatoria("RISCRITTURA_MODEL")
    corpo = {
        "model": modello,
        "temperature": 0,  # la stessa domanda deve dare (per quanto possibile) le stesse query
        "messages": [
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": domanda},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "query_di_ricerca", "schema": SCHEMA_RISPOSTA},
        },
    }

    try:
        risposta = httpx.post(url, json=corpo, timeout=timeout)
        risposta.raise_for_status()
    except httpx.HTTPStatusError as e:
        # Va PRIMA di HTTPError (ne è una sottoclasse): il server è acceso ma rifiuta la richiesta (es. modello
        # non caricato), e il motivo (al massimo 200 caratteri) è nel corpo della risposta.
        raise ErroreRiscrittura(
            f"Il modello di riscrittura ha risposto con un errore (HTTP {e.response.status_code}, {url}): "
            f"{e.response.text[:200]}"
        ) from e
    except (httpx.HTTPError, httpx.InvalidURL) as e:
        # HTTPError: rete giù, timeout. InvalidURL (es. porta "abc") non è un HTTPError: nominata a parte.
        raise ErroreRiscrittura(f"Modello di riscrittura non raggiungibile ({url}): {e}") from e

    try:
        contenuto = risposta.json()["choices"][0]["message"]["content"]
        # Il testo del messaggio è JSON a sua volta. Un blocco ```json ... ``` (modello che ignora
        # response_format) qui non è JSON: si rifiuta invece di indovinare.
        query = json.loads(contenuto)["query"]
    except (ValueError, KeyError, IndexError, TypeError) as e:
        # ValueError: non è JSON; KeyError/IndexError/TypeError: JSON con una forma diversa (anche content null).
        raise ErroreRiscrittura(f"Risposta non valida dal modello di riscrittura ({url}).") from e
    if not isinstance(query, list):
        raise ErroreRiscrittura(f"Risposta non valida dal modello di riscrittura ({url}): 'query' non è una lista.")

    return _pulisci(domanda, query)

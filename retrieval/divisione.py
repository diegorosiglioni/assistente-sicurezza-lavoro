"""Divisione di una domanda doppia in domande singole con un LLM (LM Studio), usata da search.py.

Perché (design retrieval/docs/2026-12-15-domande-doppie-design.md; prova in valutazione-ricerca.md §8.4): con una
domanda che ne contiene due ("chi deve fare X e ogni quanto?") una sola ricerca trova gli articoli di TUTTE E DUE
le parti tra i primi 5 solo in 1 caso su 3, perché una parte prende i posti dell'altra. Le parti cercate da sole
trovano l'articolo giusto in alto. Quindi: il modello dice se la domanda è doppia e, se sì, la riscrive come 2–3
domande complete; search.py fa una ricerca per parte e sceglie i risultati a turno.

Perché un modello e non delle regole (taglio sui "?" o su "e chi"): nei nostri casi la seconda parte dipende dalla
prima ("Ogni quanto?", "Che requisiti servono?"). Tagliata da sola sarebbe una mezza domanda; il modello invece la
completa con l'argomento della prima.

Regola sulle parti incomplete (design retrieval/docs/2026-12-15-domande-doppie-regola-design.md): nella misura il
7B NON completava sempre la seconda parte ("Ogni quanto?" restava così) e tagliava alcune domande singole a metà
("Elena Conti è RLS:" / "ha diritto..."). Cercata da sola, una parte così porta frammenti a caso. Quindi, nel codice
e non nel prompt: una parte con meno di 4 parole, che comincia con la minuscola o che finisce con ":" si cerca con
la domanda intera al suo posto (parte_incompleta, _completa).

Quando è accesa: se LLM_BASE_URL e LLM_MODEL sono impostate (sono le variabili dell'agente: nei container ci sono
già, perché mcp_server legge tutto .env) e RETRIEVAL_DIVIDI_DOMANDE non vale "0" (interruttore per spegnerla
nella demo senza toccare il codice).

API (compatibile OpenAI, come LM Studio e come riscrittura.py): POST {LLM_BASE_URL}/chat/completions con
"response_format" e uno schema JSON, così il modello è vincolato a rispondere {"doppia": ..., "parti": [...]}.
Il testo del messaggio (choices[0].message.content) è a sua volta una stringa JSON da leggere.

Modulo autonomo (non una funzione HTTP in comune con riscrittura.py): il codice ripetuto è poco, e così la
riscrittura, già unita e misurata, resta com'è.
"""

import json
import os

import httpx

from retrieval.configurazione import ErroreConfigurazione, variabile_obbligatoria

# Secondi. È una chiamata su OGNI ricerca: oltre 20 s conviene rinunciare e cercare con la domanda intera.
TIMEOUT_DIVISIONE: float = 20.0
# Bastano per due o tre domande brevi nel JSON. È anche la difesa contro il 7B che "deraglia" (cinese e simboli
# ripetuti fino al tetto dei token, valutazione-ricerca.md §8.3.2): con un tetto basso si ferma presto.
MAX_TOKEN: int = 150
# Ogni parte è una ricerca in più e prende posti alle altre: con k=3 più di 3 parti non avrebbero posto.
MAX_PARTI: int = 3
# Una domanda è una frase: un testo più lungo vuol dire che il modello sta "rispondendo".
MAX_CARATTERI: int = 200
# Sotto le 4 parole una parte non si capisce da sola ("Ogni quanto?"). È la stessa soglia di PAROLE_MINIME_DOMANDA
# dell'agente (che sotto le 4 parole considera una domanda non autonoma), ripetuta e non importata: retrieval/ non
# dipende da agent/.
PAROLE_MINIME: int = 4

# Il prompt NON contiene esempi presi dalle domande di prova (design, "Come funziona"): altrimenti la misura
# premierebbe un prompt adattato alle domande che già conosciamo. L'unico esempio è di un altro campo (un contratto
# d'affitto): se il modello lo copiasse si vedrebbe subito, e non suggerisce parole del decreto.
#
# Scelto da Diego (2026-12-15) dopo una prova a mano con qwen2.5-7b-instruct-1m su 7 domande con testo diverso
# dalle 12 di misura (M01-M12) e da casi.py; 3 però hanno lo stesso argomento di casi della misura (scale
# portatili ~ M04 parte 2, uscita di emergenza ~ E15-u, formazione dei lavoratori ~ D05): lo si cita nella
# misura. 4 versioni provate:
# - una prima versione generica ("ripeti l'argomento in ogni parte") divideva per sbaglio 2 domande singole su 3
#   (inventava sotto-domande) e riformulava male ("Ogni quanto va fatta" -> "Quanto tempo fa");
#   da qui "non inventare domande" e "con le sue parole";
# - "con le sue parole" da solo lasciava mezze domande ("E quando va aggiornato?"): da qui la richiesta che ogni
#   parte si capisca da sola, con un esempio completo (uno schema astratto, "Chi fa <argomento>?", veniva copiato).
# Con questa versione: 6 giuste su 7; resta incompleta "Chi li controlla?" (pronome riferito alla prima parte).
PROMPT_SISTEMA: str = (
    "Ricevi un messaggio sulla salute e sicurezza sul lavoro. Devi solo dire se l'utente ha fatto due o più "
    "domande distinte nello stesso messaggio. "
    "È doppia solo se l'utente chiede esplicitamente cose diverse, per esempio con due punti interrogativi o con "
    "due richieste unite da \"e\". Una domanda su un solo argomento è singola anche se l'argomento ha più "
    "aspetti: non inventare domande che l'utente non ha scritto. "
    "Se è doppia, rispondi con doppia true e scrivi in parti ogni domanda dell'utente con le sue parole. Ogni "
    "parte deve capirsi letta da sola: se l'utente usa un pronome o sottintende l'argomento, scrivi l'argomento. "
    "Esempio di un altro campo: \"Chi firma il contratto di affitto? E quando scade?\" ha le parti \"Chi firma il "
    "contratto di affitto?\" e \"Quando scade il contratto di affitto?\". Al massimo 3 parti. "
    "Se è singola, rispondi con doppia false e parti vuota. "
    "Non rispondere alla domanda. Rispondi solo con il JSON richiesto."
)

# Schema JSON della risposta (lezione 8, slide 14): un oggetto con il giudizio e la lista delle parti.
SCHEMA_RISPOSTA: dict = {
    "type": "object",
    "properties": {
        "doppia": {"type": "boolean"},
        "parti": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["doppia", "parti"],
}


class ErroreDivisione(Exception):
    """Il modello non risponde o risponde in modo non utilizzabile."""


def divisione_attiva() -> bool:
    """True se LLM_BASE_URL e LLM_MODEL sono impostate e non vuote e RETRIEVAL_DIVIDI_DOMANDE non vale "0".

    Lette a OGNI chiamata, come per il reranker e la riscrittura: si accende e si spegne senza riavviare.
    """
    if os.environ.get("RETRIEVAL_DIVIDI_DOMANDE", "").strip() == "0":
        return False
    try:
        variabile_obbligatoria("LLM_BASE_URL")
        variabile_obbligatoria("LLM_MODEL")
    except ErroreConfigurazione:  # una delle due manca, è vuota o di soli spazi
        return False
    return True


def _chiave(testo: str) -> str:
    """Forma di confronto: spazi ripetuti ridotti a uno, senza badare alle maiuscole (come in riscrittura.py).

    Serve a riconoscere i doppioni e la domanda stessa ("Chi  NOMINA" = "chi nomina").
    """
    return " ".join(testo.split()).casefold()


def _pulisci(domanda: str, parti: list[object]) -> list[str]:
    """Le parti utilizzabili, nell'ordine dato dal modello; [] se ne restano meno di 2.

    Scarta le non stringhe, le vuote, i doppioni e quelle uguali alla domanda; toglie gli spazi agli estremi; ne
    tiene al massimo MAX_PARTI, troncate a MAX_CARATTERI. Una "doppia" con una parte sola (o con due parti uguali,
    o uguali alla domanda) è in pratica una domanda singola: si cerca con la domanda intera, come oggi.
    """
    viste = {_chiave(domanda)}
    pulite: list[str] = []
    for parte in parti:
        if not isinstance(parte, str):
            continue
        tagliata = parte.strip()[:MAX_CARATTERI]
        # Due chiavi, come in riscrittura.py: quella del testo troncato (due parti uguali nei primi MAX_CARATTERI
        # diventerebbero la stessa ricerca) e quella del testo intero (la domanda lunga ripetuta, troncata, non
        # sembrerebbe più la domanda).
        chiavi = {_chiave(parte), _chiave(tagliata)}
        if not _chiave(tagliata) or chiavi & viste:
            continue
        viste |= chiavi
        pulite.append(tagliata)
        if len(pulite) == MAX_PARTI:
            break
    return pulite if len(pulite) >= 2 else []


def parte_incompleta(parte: str) -> bool:
    """True se la parte non si capisce letta da sola (regola del design 2026-12-15-domande-doppie-regola-design.md).

    Tre segni, basta uno:
    - meno di PAROLE_MINIME parole: "Ogni quanto?", "Che requisiti servono?" (manca l'argomento);
    - comincia con una lettera minuscola: è il seguito di una frase tagliata ("che non può delegare?");
    - finisce con ":": è l'inizio di una frase tagliata ("Elena Conti è RLS:").
    Una cifra o una virgoletta all'inizio non sono "minuscole": per quel segno la parte resta completa.
    """
    testo = parte.strip()  # non ci si fida di chi chiama: "RLS:  " deve finire con ":"
    return len(testo.split()) < PAROLE_MINIME or testo[:1].islower() or testo.endswith(":")


def _completa(domanda: str, parti: list[str]) -> list[str]:
    """Le parti con la domanda intera al posto di ogni parte incompleta; [] se restano meno di 2 ricerche diverse.

    Perché la domanda intera e non niente: la parte incompleta di solito contiene una richiesta vera ("Ogni
    quanto?") che senza il suo argomento porterebbe frammenti a caso; la domanda intera è la ricerca di oggi, che
    quella richiesta la contiene con l'argomento. I doppioni (due parti incomplete) si tolgono con _chiave.
    """
    intera = domanda.strip()
    viste: set[str] = set()
    complete: list[str] = []
    for parte in parti:
        ricerca = intera if parte_incompleta(parte) else parte
        if _chiave(ricerca) in viste:
            continue
        viste.add(_chiave(ricerca))
        complete.append(ricerca)
    return complete if len(complete) >= 2 else []


def dividi(domanda: str, timeout: float = TIMEOUT_DIVISIONE) -> list[str]:
    """Le ricerche da fare per `domanda` (da 2 a MAX_PARTI) se è doppia, [] se è singola.

    Una parte incompleta (parte_incompleta) è sostituita dalla domanda intera; se così restano meno di 2 ricerche
    diverse, [] come per una domanda singola.

    Solleva ErroreConfigurazione se manca una delle due variabili LLM_*, ErroreDivisione se il modello non è
    raggiungibile o la risposta non è valida. search.py, in tutti e due i casi, cerca con la domanda intera.
    """
    # rstrip("/"): con ".../v1/" non vogliamo ".../v1//chat/completions".
    url = variabile_obbligatoria("LLM_BASE_URL").rstrip("/") + "/chat/completions"
    modello = variabile_obbligatoria("LLM_MODEL")
    corpo = {
        "model": modello,
        "temperature": 0,  # la stessa domanda deve dare (per quanto possibile) la stessa divisione
        "max_tokens": MAX_TOKEN,
        "messages": [
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": domanda},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "divisione_domanda", "schema": SCHEMA_RISPOSTA},
        },
    }

    try:
        risposta = httpx.post(url, json=corpo, timeout=timeout)
        risposta.raise_for_status()
    except httpx.HTTPStatusError as e:
        # Va PRIMA di HTTPError (ne è una sottoclasse): il server è acceso ma rifiuta la richiesta (es. modello
        # non caricato), e il motivo (al massimo 200 caratteri) è nel corpo della risposta.
        raise ErroreDivisione(
            f"Il modello di divisione ha risposto con un errore (HTTP {e.response.status_code}, {url}): "
            f"{e.response.text[:200]}"
        ) from e
    except (httpx.HTTPError, httpx.InvalidURL) as e:
        # HTTPError: rete giù, timeout. InvalidURL (es. porta "abc") non è un HTTPError: nominata a parte.
        raise ErroreDivisione(f"Modello di divisione non raggiungibile ({url}): {e}") from e

    try:
        contenuto = risposta.json()["choices"][0]["message"]["content"]
        dati = json.loads(contenuto)  # il testo del messaggio è JSON a sua volta
        doppia = dati["doppia"]
        parti = dati["parti"]
    except (ValueError, KeyError, IndexError, TypeError) as e:
        # ValueError: non è JSON (anche una risposta troncata da max_tokens); KeyError/IndexError/TypeError: JSON
        # con una forma diversa (anche content null).
        raise ErroreDivisione(f"Risposta non valida dal modello di divisione ({url}).") from e
    # Lo schema chiede un booleano e una lista: un "sì" o una stringa al posto della lista non si interpretano.
    if not isinstance(doppia, bool) or not isinstance(parti, list):
        raise ErroreDivisione(
            f"Risposta non valida dal modello di divisione ({url}): 'doppia' non è un booleano o 'parti' non è "
            "una lista."
        )

    # "doppia: false" decide da solo: eventuali parti scritte lo stesso si ignorano. Prima la pulizia, poi la regola
    # sulle parti incomplete (che può rimettere la domanda intera, tolta da _pulisci come doppione).
    return _completa(domanda, _pulisci(domanda, parti)) if doppia else []

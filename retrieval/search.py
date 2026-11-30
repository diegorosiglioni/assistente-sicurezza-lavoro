"""Strumento di ricerca ``cerca_normativa`` sul D.Lgs. 81/2008.

Contratto: ``docs/contratti.md``, sezione 1. Il server MCP (Federica) importa questa funzione con
``from retrieval.search import cerca_normativa`` e la espone all'agente senza cambiarne il formato.

QUESTA È LA VERSIONE MOCK (provvisoria). Il file contiene due tipi di parti:

- parti VERE, che resteranno nella versione definitiva: valori validi dei filtri, controllo dei
  parametri, soglia di punteggio, costruzione della risposta nel formato del contratto;
- parti FINTE, che verranno sostituite da embedding + Qdrant: un piccolo corpus di commi scritto nel
  codice e un punteggio calcolato contando le parole in comune tra domanda e testo.
"""

# --- Valori validi dei filtri (parte VERA) -------------------------------------------------
# Ricavati dal testo vigente scaricato da Normattiva (data/raw/dlgs81_2008_akn.xml, vigenza
# 2026-11-30) e riportati nel contratto. Scritti per esteso, nell'ordine del decreto: forme come
# "X-bis" o "3A" non si possono generare con una semplice funzione per i numeri romani.

TITOLI_VALIDI: list[str] = [
    "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "X-bis", "XI", "XII", "XIII",
]

ALLEGATI_VALIDI: list[str] = [
    "I", "I-bis", "II", "3A", "3B",  # l'allegato III vigente è diviso in 3A e 3B
    "IV", "V", "VI", "VII", "VIII", "IX", "X",
    "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX",
    "XXI", "XXII", "XXIII", "XXIV", "XXV", "XXVI", "XXVII", "XXVIII", "XXIX", "XXX",
    "XXXI", "XXXII", "XXXIII", "XXXIV", "XXXV", "XXXVI", "XXXVII", "XXXVIII", "XXXIX", "XL",
    "XLI", "XLII", "XLIII", "XLIII-bis", "XLIII-ter", "XLIV", "XLV", "XLVI", "XLVII", "XLVIII",
    "XLIX", "L", "LI",
]

# Limiti del parametro k (numero di risultati), come da contratto.
K_MINIMO: int = 1
K_MASSIMO: int = 20


# --- Costruzione della risposta (parte VERA) ---------------------------------------------
# Ogni uscita di cerca_normativa passa da qui: così la forma del dict è sempre quella del contratto.


def _errore(codice: str, messaggio: str, **altri_campi: object) -> dict:
    """Oggetto ``errore`` del contratto: ``{codice, messaggio}`` più eventuali campi extra.

    ``altri_campi`` serve solo a FILTRO_NON_VALIDO, che aggiunge ``valori_validi``.
    """
    return {"codice": codice, "messaggio": messaggio, **altri_campi}


def _risposta(
    query: object,
    titolo: str | None,
    allegato: str | None,
    risultati: list[dict],
    errore: dict | None,
) -> dict:
    """Dict di risposta con esattamente le quattro chiavi del contratto."""
    return {
        "query": query,  # restituita così come è arrivata, anche se non valida
        "filtri": {"titolo": titolo, "allegato": allegato},
        "risultati": risultati,
        "errore": errore,
    }


# --- Controllo dei parametri (parte VERA) -------------------------------------------------


def _controlla_parametri(query: object, titolo: object, allegato: object, k: object) -> str | None:
    """Restituisce il messaggio di errore se i parametri non sono validi, altrimenti ``None``.

    I messaggi sono letti dal modello: devono dire cosa correggere, così può riprovare da solo.
    """
    if not isinstance(query, str) or not query.strip():
        return f"La query deve essere un testo non vuoto (ricevuto: {query!r})."
    # type(k) is int e non isinstance(k, int): bool è una sottoclasse di int, quindi
    # isinstance(True, int) è vero e k=True passerebbe come k=1.
    if type(k) is not int or not K_MINIMO <= k <= K_MASSIMO:
        return f"k deve essere un numero intero tra {K_MINIMO} e {K_MASSIMO} (ricevuto: {k!r})."
    # Basta che entrambi siano "pieni": una stringa vuota o di soli spazi vale come nessun filtro.
    if _pieno(titolo) and _pieno(allegato):
        return (
            "Usare un solo filtro tra 'titolo' e 'allegato': i frammenti degli articoli non hanno "
            "allegato e quelli degli allegati non hanno titolo, quindi insieme non trovano mai nulla."
        )
    return None


def _pieno(valore: object) -> bool:
    """Vero se il filtro è stato davvero indicato (non None, non stringa vuota o di soli spazi)."""
    if valore is None:
        return False
    return not (isinstance(valore, str) and not valore.strip())


# --- Funzione pubblica ----------------------------------------------------------------------


def cerca_normativa(
    query: str,
    titolo: str | None = None,
    allegato: str | None = None,
    k: int = 5,
) -> dict:
    """Cerca passaggi del D.Lgs. 81/2008 (contratto: docs/contratti.md, sezione 1).

    Non solleva mai eccezioni: gli errori sono restituiti nel campo ``errore``.
    Ordine dei controlli: parametri → filtri → servizio → ricerca → soglia.
    """
    messaggio = _controlla_parametri(query, titolo, allegato, k)
    if messaggio is not None:
        return _risposta(query, titolo, allegato, [], _errore("PARAMETRI_NON_VALIDI", messaggio))

    return _risposta(query, titolo, allegato, [], None)

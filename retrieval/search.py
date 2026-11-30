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
    titolo: object,  # forma canonica, None, oppure il valore non valido così come è arrivato
    allegato: object,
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
    # Qui titolo e allegato sono già normalizzati: None vuol dire "nessun filtro".
    if titolo is not None and allegato is not None:
        return (
            "Usare un solo filtro tra 'titolo' e 'allegato': i frammenti degli articoli non hanno "
            "allegato e quelli degli allegati non hanno titolo, quindi insieme non trovano mai nulla."
        )
    return None


# --- Filtri (parte VERA) ---------------------------------------------------------------------


def _normalizza_filtro(valore: object, validi: list[str]) -> tuple[object, bool]:
    """Porta un filtro alla forma canonica del contratto.

    Restituisce ``(forma_canonica, True)`` se il valore è valido, ``(valore_ricevuto, False)`` se no.
    ``None``, ``""`` e stringhe di soli spazi valgono come "nessun filtro": ``(None, True)``.
    Il confronto ignora maiuscole/minuscole e spazi agli estremi: ``" x-BIS "`` → ``"X-bis"``.
    """
    if valore is None or (isinstance(valore, str) and not valore.strip()):
        return None, True
    cercato = str(valore).strip().upper()  # str(): anche un numero (titolo=3) si confronta senza crash
    for canonico in validi:
        if canonico.upper() == cercato:
            return canonico, True
    return valore, False


def _messaggio_filtro(nome: str, valore: object) -> str:
    """Messaggio per FILTRO_NON_VALIDO, con un suggerimento per l'errore più probabile."""
    messaggio = f"Valore non valido per il filtro '{nome}': {valore!r}. Usare uno dei valori_validi."
    if nome == "allegato" and str(valore).strip().upper() == "III":
        messaggio += " Nel testo vigente l'allegato III è diviso in '3A' e '3B'."
    return messaggio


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
    # 0. Normalizzazione dei filtri, prima di tutto: così in "filtri" va sempre la forma canonica
    #    (o il valore ricevuto, se non è valido) e "" conta come nessun filtro in ogni controllo.
    titolo, titolo_valido = _normalizza_filtro(titolo, TITOLI_VALIDI)
    allegato, allegato_valido = _normalizza_filtro(allegato, ALLEGATI_VALIDI)

    # 1. Parametri.
    messaggio = _controlla_parametri(query, titolo, allegato, k)
    if messaggio is not None:
        return _risposta(query, titolo, allegato, [], _errore("PARAMETRI_NON_VALIDI", messaggio))

    # 2. Filtri: l'errore riporta l'elenco completo, così il modello può scegliere un valore giusto.
    if not titolo_valido:
        errore = _errore(
            "FILTRO_NON_VALIDO", _messaggio_filtro("titolo", titolo), valori_validi=list(TITOLI_VALIDI)
        )
        return _risposta(query, titolo, allegato, [], errore)
    if not allegato_valido:
        errore = _errore(
            "FILTRO_NON_VALIDO",
            _messaggio_filtro("allegato", allegato),
            valori_validi=list(ALLEGATI_VALIDI),
        )
        return _risposta(query, titolo, allegato, [], errore)

    return _risposta(query, titolo, allegato, [], None)

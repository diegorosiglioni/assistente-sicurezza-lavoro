# Retrieval FINTO per i test di agent/ e mcp_server/ (Federica), sostituito a retrieval.search.cerca_normativa
# con un monkeypatch nei conftest. È la copia, senza modifiche, del mock di Diego che era in main fino al
# 13/12/2026 (commit c7619b4, retrieval/search.py): stesso formato del contratto (docs/contratti.md, sezione 1),
# corpus di 10 commi veri, punteggio a parole in comune, RETRIEVAL_SOGLIA_PUNTEGGIO e RETRIEVAL_MOCK_GUASTO=1.
# Serve perché il retrieval vero ha bisogno di Qdrant e LM Studio, che nei test non ci sono.
# Il file vero di Diego (retrieval/search.py) non viene toccato.

"""Strumento di ricerca ``cerca_normativa`` sul D.Lgs. 81/2008.

Contratto: ``docs/contratti.md``, sezione 1. Il server MCP (Federica) importa questa funzione con
``from retrieval.search import cerca_normativa`` e la espone all'agente senza cambiarne il formato.

QUESTA È LA VERSIONE MOCK (provvisoria). Il file contiene due tipi di parti:

- parti VERE, che resteranno nella versione definitiva: valori validi dei filtri, controllo dei
  parametri, soglia di punteggio, costruzione della risposta nel formato del contratto;
- parti FINTE, che verranno sostituite da embedding + Qdrant: un piccolo corpus di commi scritto nel
  codice e un punteggio calcolato contando le parole in comune tra domanda e testo.
"""

import math
import os
import re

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

# Soglia minima di punteggio: i passaggi sotto non sono restituiti.
SOGLIA_PREDEFINITA: float = 0.45



def _soglia() -> float:
    """Soglia letta da RETRIEVAL_SOGLIA_PUNTEGGIO a OGNI chiamata (così i test possono cambiarla).

    Se la variabile manca, è vuota o non è un numero finito ("abc", "nan") si usa la predefinita:
    una configurazione sbagliata non deve mai far sollevare un'eccezione verso l'agente.
    """
    try:
        valore = float(os.environ.get("RETRIEVAL_SOGLIA_PUNTEGGIO", ""))
    except ValueError:
        return SOGLIA_PREDEFINITA
    return valore if math.isfinite(valore) else SOGLIA_PREDEFINITA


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


# --- Corpus e punteggio (parte FINTA: verrà sostituita da embedding + Qdrant) ---------------
# 10 frammenti VERI, copiati verbatim da data/raw/dlgs81_2008_akn.xml (vigenza 2026-11-30) con uno
# script usa e getta: spazi compattati e tolti solo i marcatori di modifica "((" e "))".
# Gli accenti restano scritti come apostrofi ("affinche'"), come nel testo Normattiva.
# Ogni frammento ha tutti i campi del risultato del contratto tranne "punteggio", che si aggiunge
# alla ricerca (su una copia, così il corpus non cambia mai).

_FRAMMENTI: list[dict] = [
    {
        "id": "art20_c1",
        "testo": (
            "Art. 20 - Obblighi dei lavoratori\n1. Ogni lavoratore deve prendersi cura della propria "
            "salute e sicurezza e di quella delle altre persone presenti sul luogo di lavoro, su cui "
            "ricadono gli effetti delle sue azioni o omissioni, conformemente alla sua formazione, "
            "alle istruzioni e ai mezzi forniti dal datore di lavoro."
        ),
        "titolo": "I",
        "titolo_nome": "Principi comuni",
        "capo": "III",
        "capo_nome": "Gestione della prevenzione nei luoghi di lavoro",
        "sezione": "I",
        "sezione_nome": "Misure di tutela e obblighi",
        "articolo": "20",
        "articolo_rubrica": "Obblighi dei lavoratori",
        "comma": "1",
        "allegato": None,
        "fonte": "D.Lgs. 81/2008, art. 20, comma 1",
        "url": "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art20",
    },
    {
        "id": "art36_c1",
        "testo": (
            "Art. 36 - Informazione ai lavoratori\n1. Il datore di lavoro provvede affinche' ciascun "
            "lavoratore riceva una adeguata informazione: a) sui rischi per la salute e sicurezza sul "
            "lavoro connessi alla attivita' della impresa in generale; b) sulle procedure che "
            "riguardano il primo soccorso, la lotta antincendio, l'evacuazione dei luoghi di lavoro; "
            "c) sui nominativi dei lavoratori incaricati di applicare le misure di cui agli articoli "
            "45 e 46; d) sui nominativi del responsabile e degli addetti del servizio di prevenzione "
            "e protezione, e del medico competente."
        ),
        "titolo": "I",
        "titolo_nome": "Principi comuni",
        "capo": "III",
        "capo_nome": "Gestione della prevenzione nei luoghi di lavoro",
        "sezione": "IV",
        "sezione_nome": "Formazione, informazione e addestramento",
        "articolo": "36",
        "articolo_rubrica": "Informazione ai lavoratori",
        "comma": "1",
        "allegato": None,
        "fonte": "D.Lgs. 81/2008, art. 36, comma 1",
        "url": "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art36",
    },
    {
        "id": "art37_c1",
        "testo": (
            "Art. 37 - Formazione dei lavoratori e dei loro rappresentanti\n1. Il datore di lavoro "
            "assicura che ciascun lavoratore riceva una formazione sufficiente ed adeguata in materia "
            "di salute e sicurezza, anche rispetto alle conoscenze linguistiche, con particolare "
            "riferimento a: a) concetti di rischio, danno, prevenzione, protezione, organizzazione "
            "della prevenzione aziendale, diritti e doveri dei vari soggetti aziendali, organi di "
            "vigilanza, controllo, assistenza; b) rischi riferiti alle mansioni e ai possibili danni "
            "e alle conseguenti misure e procedure di prevenzione e protezione caratteristici del "
            "settore o comparto di appartenenza dell'azienda."
        ),
        "titolo": "I",
        "titolo_nome": "Principi comuni",
        "capo": "III",
        "capo_nome": "Gestione della prevenzione nei luoghi di lavoro",
        "sezione": "IV",
        "sezione_nome": "Formazione, informazione e addestramento",
        "articolo": "37",
        "articolo_rubrica": "Formazione dei lavoratori e dei loro rappresentanti",
        "comma": "1",
        "allegato": None,
        "fonte": "D.Lgs. 81/2008, art. 37, comma 1",
        "url": "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art37",
    },
    {
        "id": "art37_c2",
        "testo": (
            "Art. 37 - Formazione dei lavoratori e dei loro rappresentanti\n2. La durata, i contenuti "
            "minimi e le modalita' della formazione di cui al comma 1 sono definiti mediante accordo "
            "in sede di Conferenza permanente per i rapporti tra lo Stato, le regioni e le province "
            "autonome di Trento e di Bolzano adottato, previa consultazione delle parti sociali, "
            "entro il termine di dodici mesi dalla data di entrata in vigore del presente decreto "
            "legislativo. Entro il 30 giugno 2022, la Conferenza permanente per i rapporti tra lo "
            "Stato, le regioni e le province autonome di Trento e di Bolzano adotta un accordo nel "
            "quale provvede all'accorpamento, alla rivisitazione e alla modifica degli accordi "
            "attuativi del presente decreto in materia di formazione, in modo da garantire: a) "
            "l'individuazione della durata, dei contenuti minimi e delle modalita' della formazione "
            "obbligatoria a carico del datore di lavoro; b) l'individuazione delle modalita' della "
            "verifica finale di apprendimento obbligatoria per i discenti di tutti i percorsi "
            "formativi e di aggiornamento obbligatori in materia di salute e sicurezza sul lavoro e "
            "delle modalita' delle verifiche di efficacia della formazione durante lo svolgimento "
            "della prestazione lavorativa; b-bis) il monitoraggio dell'applicazione degli accordi in "
            "materia di formazione, nonche' il controllo sulle attivita' formative e sul rispetto "
            "della normativa di riferimento, sia da parte dei soggetti che erogano la formazione, sia "
            "da parte dei soggetti destinatari della stessa."
        ),
        "titolo": "I",
        "titolo_nome": "Principi comuni",
        "capo": "III",
        "capo_nome": "Gestione della prevenzione nei luoghi di lavoro",
        "sezione": "IV",
        "sezione_nome": "Formazione, informazione e addestramento",
        "articolo": "37",
        "articolo_rubrica": "Formazione dei lavoratori e dei loro rappresentanti",
        "comma": "2",
        "allegato": None,
        "fonte": "D.Lgs. 81/2008, art. 37, comma 2",
        "url": "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art37",
    },
    {
        "id": "art71_c7",
        "testo": (
            "Art. 71 - Obblighi del datore di lavoro\n7. Qualora le attrezzature richiedano per il "
            "loro impiego conoscenze o responsabilita' particolari in relazione ai loro rischi "
            "specifici, il datore di lavoro prende le misure necessarie affinche': a) l'uso "
            "dell'attrezzatura di lavoro sia riservato ai lavoratori allo scopo incaricati che "
            "abbiano ricevuto una informazione, formazione ed addestramento adeguati; b) in caso di "
            "riparazione, di trasformazione o manutenzione, i lavoratori interessati siano "
            "qualificati in maniera specifica per svolgere detti compiti."
        ),
        "titolo": "III",
        "titolo_nome": "Uso delle attrezzature di lavoro e dei dispositivi di protezione individuale",
        "capo": "I",
        "capo_nome": "Uso delle attrezzature di lavoro",
        "sezione": None,
        "sezione_nome": None,
        "articolo": "71",
        "articolo_rubrica": "Obblighi del datore di lavoro",
        "comma": "7",
        "allegato": None,
        "fonte": "D.Lgs. 81/2008, art. 71, comma 7",
        "url": "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art71",
    },
    {
        "id": "art73_c4",
        "testo": (
            "Art. 73 - Informazione, formazione e addestramento\n4. Il datore di lavoro provvede "
            "affinche' i lavoratori incaricati dell'uso delle attrezzature che richiedono conoscenze "
            "e responsabilita' particolari di cui all'articolo 71, comma 7, ricevano una formazione, "
            "informazione ed addestramento adeguati e specifici, tali da consentire l'utilizzo delle "
            "attrezzature in modo idoneo e sicuro, anche in relazione ai rischi che possano essere "
            "causati ad altre persone."
        ),
        "titolo": "III",
        "titolo_nome": "Uso delle attrezzature di lavoro e dei dispositivi di protezione individuale",
        "capo": "I",
        "capo_nome": "Uso delle attrezzature di lavoro",
        "sezione": None,
        "sezione_nome": None,
        "articolo": "73",
        "articolo_rubrica": "Informazione, formazione e addestramento",
        "comma": "4",
        "allegato": None,
        "fonte": "D.Lgs. 81/2008, art. 73, comma 4",
        "url": "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art73",
    },
    {
        "id": "art73_c5",
        "testo": (
            "Art. 73 - Informazione, formazione e addestramento\n5. In sede di Conferenza permanente "
            "per i rapporti tra Stato, le regioni e le province autonome di Trento e di Bolzano sono "
            "individuate le attrezzature di lavoro per le quali e' richiesta una specifica "
            "abilitazione degli operatori nonche' le modalita' per il riconoscimento di tale "
            "abilitazione, i soggetti formatori, la durata, gli indirizzi ed i requisiti minimi di "
            "validita' della formazione e le condizioni considerate equivalenti alla specifica "
            "abilitazione."
        ),
        "titolo": "III",
        "titolo_nome": "Uso delle attrezzature di lavoro e dei dispositivi di protezione individuale",
        "capo": "I",
        "capo_nome": "Uso delle attrezzature di lavoro",
        "sezione": None,
        "sezione_nome": None,
        "articolo": "73",
        "articolo_rubrica": "Informazione, formazione e addestramento",
        "comma": "5",
        "allegato": None,
        "fonte": "D.Lgs. 81/2008, art. 73, comma 5",
        "url": "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art73",
    },
    {
        "id": "art77_c5",
        "testo": (
            "Art. 77 - Obblighi del datore di lavoro\n5. In ogni caso l'addestramento e' "
            "indispensabile: a) per ogni DPI che, ai sensi del decreto legislativo 4 dicembre 1992, "
            "n. 475, appartenga alla terza categoria; b) per i dispositivi di protezione dell'udito."
        ),
        "titolo": "III",
        "titolo_nome": "Uso delle attrezzature di lavoro e dei dispositivi di protezione individuale",
        "capo": "II",
        "capo_nome": "Uso dei dispositivi di protezione individuale",
        "sezione": None,
        "sezione_nome": None,
        "articolo": "77",
        "articolo_rubrica": "Obblighi del datore di lavoro",
        "comma": "5",
        "allegato": None,
        "fonte": "D.Lgs. 81/2008, art. 77, comma 5",
        "url": "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art77",
    },
    {
        "id": "allVI_p1",
        "testo": (
            "Allegato VI - Disposizioni concernenti l'uso delle attrezzature di lavoro\n1.1 Le "
            "attrezzature di lavoro devono essere installate, disposte e usate in maniera tale da "
            "ridurre i rischi per i loro utilizzatori e per le altre persone, ad esempio facendo in "
            "modo che vi sia sufficiente spazio disponibile tra i loro elementi mobili e gli elementi "
            "fissi o mobili circostanti e che tutte le energie e sostanze utilizzate o prodotte "
            "possano essere addotte e/o estratte in modo sicuro."
        ),
        "titolo": None,
        "titolo_nome": None,
        "capo": None,
        "capo_nome": None,
        "sezione": None,
        "sezione_nome": None,
        "articolo": None,
        "articolo_rubrica": None,
        "comma": None,
        "allegato": "VI",
        "fonte": "D.Lgs. 81/2008, Allegato VI, punto 1.1",
        "url": None,
    },
    {
        "id": "allXXXIII_p1",
        "testo": (
            "Allegato XXXIII - Movimentazione manuale dei carichi\n1. CARATTERISTICHE DEL CARICO La "
            "movimentazione manuale di un carico puo' costituire un rischio di patologie da "
            "sovraccarico biomeccanico, in particolare dorso-lombari nei seguenti casi: - il carico "
            "e' troppo pesante; - e' ingombrante o difficile da afferrare; - e' in equilibrio "
            "instabile o il suo contenuto rischia di spostarsi; - e' collocato in una posizione tale "
            "per cui deve essere tenuto o maneggiato a una certa distanza dal tronco o con una "
            "torsione o inclinazione del tronco; - puo', a motivo della struttura esterna e/o della "
            "consistenza, comportare lesioni per il lavoratore, in particolare in caso di urto."
        ),
        "titolo": None,
        "titolo_nome": None,
        "capo": None,
        "capo_nome": None,
        "sezione": None,
        "sezione_nome": None,
        "articolo": None,
        "articolo_rubrica": None,
        "comma": None,
        "allegato": "XXXIII",
        "fonte": "D.Lgs. 81/2008, Allegato XXXIII, punto 1",
        "url": None,
    },
]

# Parole in più usate SOLO per il punteggio e mai restituite. Simulano la ricerca "per significato"
# che farà l'embedding: "carrello" non compare in nessun articolo del decreto, ma la domanda tipica
# della demo ("Bianchi può usare il carrello elevatore?") deve trovare gli artt. 71 e 73.
_PAROLE_CHIAVE_FINTE: dict[str, str] = {
    "art71_c7": "carrello elevatore muletto",
    "art73_c4": "carrello elevatore muletto",
    "art73_c5": "carrello elevatore muletto",
    "art37_c1": "corso",
}

# Parole troppo comuni per dire qualcosa sull'argomento della domanda (oltre a quelle di 1-2
# lettere, già scartate dalla lunghezza): articoli, preposizioni articolate, parole interrogative.
_PAROLE_VUOTE: frozenset[str] = frozenset(
    """
    il lo la gli le un uno una del dello della dei degli delle al allo alla ai agli alle
    dal dallo dalla dai dagli dalle nel nello nella nei negli nelle sul sullo sulla sui sugli sulle
    con per tra fra che chi cosa quale quali come quando quanto dove deve devono sono essere
    puo può non anche suo sua suoi sue loro questo questa
    """.split()
)


def _parole_significative(testo: str) -> set[str]:
    """Parole del testo in minuscolo, senza quelle di 2 lettere o meno e senza le parole vuote.

    La regex ``\\w+`` prende lettere e cifre, quindi "responsabilita'" diventa "responsabilita".
    """
    return {p for p in re.findall(r"\w+", testo.lower()) if len(p) > 2 and p not in _PAROLE_VUOTE}


def _punteggio(query: str, frammento: dict) -> float:
    """Quota delle parole significative della domanda presenti nel frammento (0..1, 2 decimali).

    Esempio: "formazione carrello elevatore" sull'art. 73 c.4 → 3 parole su 3 (due grazie alle parole
    chiave finte) → 1.0. Una domanda senza parole significative ("il di la") vale 0.0: niente
    divisione per zero.
    """
    parole_query = _parole_significative(query)
    if not parole_query:
        return 0.0
    parole_frammento = _parole_significative(
        frammento["testo"] + " " + _PAROLE_CHIAVE_FINTE.get(frammento["id"], "")
    )
    return round(len(parole_query & parole_frammento) / len(parole_query), 2)


def _cerca(query: str, titolo: str | None, allegato: str | None) -> list[dict]:
    """Tutti i frammenti che rispettano i filtri, con il punteggio, dal più alto al più basso.

    Nella versione vera questa funzione diventerà: embedding della domanda + ricerca in Qdrant.
    """
    candidati = [
        f
        for f in _FRAMMENTI
        if (titolo is None or f["titolo"] == titolo) and (allegato is None or f["allegato"] == allegato)
    ]
    # {**f, ...} crea una COPIA del frammento: _FRAMMENTI non viene mai modificato.
    risultati = [{**f, "punteggio": _punteggio(query, f)} for f in candidati]
    # sorted() è stabile: a parità di punteggio resta l'ordine del decreto.
    return sorted(risultati, key=lambda r: r["punteggio"], reverse=True)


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

    # 3. Servizio. PARTE FINTA: nella versione vera questo errore nasce quando Qdrant o il modello di
    #    embedding non rispondono; qui si simula con RETRIEVAL_MOCK_GUASTO=1, così Federica può provare
    #    come reagisce l'agente. Si legge a ogni chiamata, come la soglia.
    if os.environ.get("RETRIEVAL_MOCK_GUASTO") == "1":
        errore = _errore(
            "SERVIZIO_NON_DISPONIBILE",
            "Servizio di ricerca non disponibile (simulato con RETRIEVAL_MOCK_GUASTO=1).",
        )
        return _risposta(query, titolo, allegato, [], errore)

    # 4. Ricerca.
    trovati = _cerca(query, titolo, allegato)

    # 5. Soglia: meglio nessun risultato che un passaggio poco pertinente, che spingerebbe l'agente
    #    a citare un articolo che non risponde alla domanda (regola 6 di CLAUDE.md).
    soglia = _soglia()
    sopra_soglia = [r for r in trovati if r["punteggio"] >= soglia]
    if not sopra_soglia:
        # trovati è vuoto se il filtro esclude tutto (es. allegato "VII", solo immagini): niente max([]).
        massimo = trovati[0]["punteggio"] if trovati else 0.0
        messaggio = (
            f"Nessun passaggio pertinente trovato "
            f"(punteggio massimo {massimo:.2f} < soglia {soglia:.2f})."
        )
        return _risposta(query, titolo, allegato, [], _errore("NESSUN_RISULTATO", messaggio))

    return _risposta(query, titolo, allegato, sopra_soglia[:k], None)

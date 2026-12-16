"""Strumento di ricerca ``cerca_normativa`` sul D.Lgs. 81/2008.

Contratto: ``docs/contratti.md``, sezione 1. Il server MCP (Federica) importa questa funzione con
``from retrieval.search import cerca_normativa`` e la espone all'agente senza cambiarne il formato.

Come funziona:
1. si controlla che la collezione esista e che sia stata calcolata con il modello EMBEDDING_MODEL
   (index.py lo registra nei metadati della collezione: vettori di modelli diversi non sono
   confrontabili);
2. la domanda diventa un vettore con lo stesso modello usato per i frammenti (bge-m3 via LM Studio,
   ``retrieval/embedding.py``);
3. Qdrant restituisce i frammenti con i vettori più vicini (somiglianza coseno), filtrati per titolo
   o allegato;
4. si tengono quelli sopra la soglia;
5. se RERANK_BASE_URL è impostata (esperimento, spento nei container): al punto 3 si chiedono 50
   candidati invece di k, e dopo la soglia un reranker (``retrieval/rerank.py``) dà un voto a ogni
   candidato rimasto; si tengono i primi k dal voto più alto;
6. se RISCRITTURA_BASE_URL e RISCRITTURA_MODEL sono impostate (esperimento, spento nei container):
   prima del punto 2 un LLM (``retrieval/riscrittura.py``) scrive 1-3 query con le parole del decreto;
   i punti 2-4 si fanno per la domanda E per ognuna di queste query (50 candidati per lista), e le
   liste si fondono con la RRF (``_fondi_rrf``): ``punteggio`` diventa il voto RRF normalizzato 0..1.
   Se la riscrittura non riesce si cerca con la sola domanda (avviso nel log), mai un errore.
7. se LLM_BASE_URL e LLM_MODEL sono impostate e RETRIEVAL_DIVIDI_DOMANDE non vale "0" (e reranker e
   riscrittura sono spenti): prima del punto 2 un LLM (``retrieval/divisione.py``) dice se la domanda è
   doppia ("chi deve fare X e ogni quanto?") e, se sì, la riscrive come 2-3 domande complete. I punti 2-4 si
   fanno per OGNI parte (la domanda intera si cerca solo al posto di una parte incompleta, regola in
   ``divisione.py``), k candidati per lista; i k risultati si scelgono a
   turno tra le liste (``_scegli_a_turno``: il 1° di ogni parte, poi il 2°...) e si ordinano per punteggio,
   che resta il coseno. Così ogni parte ha almeno un posto. Domanda singola o divisione non riuscita: la
   ricerca dei punti 1-4 con la domanda intera (avviso nel log se non riesce), mai un errore.
I frammenti in Qdrant li scrive ``retrieval/ingest/index.py`` (ingestion).

Variabili d'ambiente (lette a ogni chiamata): QDRANT_URL, QDRANT_COLLECTION, EMBEDDING_BASE_URL,
EMBEDDING_MODEL (per l'embedding della domanda e per il controllo del modello),
RETRIEVAL_SOGLIA_PUNTEGGIO (facoltativa), RERANK_BASE_URL (facoltativa: se manca o è vuota, niente
riordino), RISCRITTURA_BASE_URL e RISCRITTURA_MODEL (facoltative: se una manca, niente riscrittura),
LLM_BASE_URL e LLM_MODEL (quelle dell'agente, già in .env: se una manca, niente divisione) e
RETRIEVAL_DIVIDI_DOMANDE (facoltativa: "0" spegne la divisione; assente = accesa).

Regola 5 di CLAUDE.md: questa funzione non solleva MAI eccezioni verso l'agente; ogni problema
diventa un campo ``errore`` del risultato.
"""

import logging
import math
import os

# Import in cima (design §7-bis): se qdrant-client manca, il server MCP non parte e lo si vede
# subito. È un errore di installazione, non un errore dello strumento durante una chiamata.
from qdrant_client import QdrantClient, models

# "from retrieval import rerank" e non "from retrieval.rerank import riordina": il nome non si
# confonde con _riordina qui sotto, e i test sostituiscono rerank.riordina con un finto. Lo stesso
# per riscrittura.riscrivi e divisione.dividi.
from retrieval import divisione, rerank, riscrittura
from retrieval.configurazione import ErroreConfigurazione, variabile_obbligatoria
from retrieval.embedding import METADATO_MODELLO, TIMEOUT_RICERCA, ErroreEmbedding, calcola_embedding

# Log del modulo ("retrieval.search"): ci finiscono le query usate dalla riscrittura e i suoi ripieghi.
log = logging.getLogger(__name__)

# --- Valori validi dei filtri ----------------------------------------------------------------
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

# Soglia minima di punteggio (coseno di bge-m3): i passaggi sotto non sono restituiti.
# DEFINITIVA (Diego, 2026-12-13; numeri in docs/valutazione-ricerca.md, §5). Nessuna soglia separa le
# domande coperte dal decreto da quelle non coperte: la coperta più bassa arriva a 0,44, le non coperte
# fino a 0,66 ("accordo Stato-Regioni del 2025"). Alzarla scarterebbe solo i fuori tema (0,33–0,41),
# con 2 centesimi di margine sulle coperte. 0,35 scarta solo il palesemente estraneo: la pertinenza la
# giudica l'agente.
SOGLIA_PREDEFINITA: float = 0.35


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

# Candidati chiesti a Qdrant quando il reranker è acceso (design della fase 3, §4 D-E). Il reranker
# può solo riordinare quello che riceve: più candidati, più occasioni di portare in alto un frammento
# che il coseno aveva messo lontano. 50 invece di 20 (~7 s invece di ~3 s con Vulkan): decisione di
# Diego, il tempo di risposta conta meno. FISSO, non proporzionale a k: con il k=5 predefinito un
# 2×k darebbe al reranker solo 10 candidati.
CANDIDATI_RERANK: int = 50

# Costante della RRF (lezione 8, slide 11; il valore usato di solito). Più è alta, meno conta la differenza
# tra il 1° e il 2° posto di una lista: 1/61 contro 1/62.
COSTANTE_RRF: int = 60


# --- Costruzione della risposta -----------------------------------------------------------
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


# --- Controllo dei parametri ----------------------------------------------------------------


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


# --- Filtri -------------------------------------------------------------------------------------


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


# --- Ricerca: embedding della domanda + Qdrant ------------------------------------------------


class ErroreServizio(Exception):
    """Qdrant risponde, ma la ricerca non si può fare (es. collezione non ancora creata)."""


def _crea_client() -> QdrantClient:
    """Client Qdrant, creato a ogni chiamata (semplice; costa poco rispetto all'embedding).

    Funzione a parte perché i test la sostituiscono con un Qdrant in memoria.

    check_compatibility=False: altrimenti ogni client avvia un thread che chiede la versione al
    server, cioè una richiesta in più a OGNI ricerca (e un avviso in inglese se Qdrant è spento).
    Il controllo di versione resta in index.py, che crea un solo client per tutta l'ingestion.
    """
    return QdrantClient(
        url=variabile_obbligatoria("QDRANT_URL"), timeout=int(TIMEOUT_RICERCA), check_compatibility=False
    )


def _controlla_modello(client: QdrantClient, nome: str) -> None:
    """Solleva ErroreServizio se la collezione è stata calcolata con un modello diverso da EMBEDDING_MODEL.

    Vettori di modelli diversi non sono confrontabili, anche con la stessa dimensione: Qdrant
    risponderebbe lo stesso, con risultati senza senso. Il modello lo registra index.py nei metadati
    della collezione. Il controllo si fa PRIMA dell'embedding: con il modello sbagliato è inutile
    chiamare LM Studio.
    """
    # metadata è None per una collezione creata senza metadati (prima di questo controllo).
    registrato = (client.get_collection(nome).config.metadata or {}).get(METADATO_MODELLO)
    configurato = variabile_obbligatoria("EMBEDDING_MODEL")
    if registrato is None:
        raise ErroreServizio(
            f"La collezione {nome} non indica il modello di embedding con cui è stata calcolata: "
            "eseguire di nuovo l'ingestion (python -m retrieval.ingest.index)."
        )
    if registrato != configurato:
        raise ErroreServizio(
            f"La collezione {nome} è stata calcolata con il modello '{registrato}', ma EMBEDDING_MODEL è "
            f"'{configurato}': eseguire di nuovo l'ingestion (python -m retrieval.ingest.index) oppure "
            "correggere EMBEDDING_MODEL."
        )


def _cerca_piu(query: list[str], titolo: str | None, allegato: str | None, k: int) -> list[list[dict]]:
    """Per OGNI query, i `k` frammenti più vicini (filtrati), con il punteggio, dal più alto al più basso.

    Una lista per query, nello stesso ordine. Un solo client, un solo controllo del modello e UNA sola
    chiamata all'embedding per tutte le query (calcola_embedding accetta una lista di testi), poi una
    ricerca in Qdrant per vettore con gli stessi filtri. Con una query sola è la ricerca di sempre.
    Solleva eccezioni (configurazione, embedding, Qdrant): le trasforma in errori cerca_normativa.
    """
    nome = variabile_obbligatoria("QDRANT_COLLECTION")
    client = _crea_client()
    # Controllo esplicito: senza, query_points darebbe un errore tecnico poco chiaro.
    if not client.collection_exists(nome):
        raise ErroreServizio(
            f"Collezione {nome} inesistente in Qdrant: eseguire l'ingestion (python -m retrieval.ingest.index)."
        )
    _controlla_modello(client, nome)

    # Stesso modello dei frammenti (vedi embedding.py), ma con il timeout corto della ricerca.
    # calcola_embedding controlla che i vettori siano tanti quanti i testi (ErroreEmbedding se no).
    vettori = calcola_embedding(query, timeout=TIMEOUT_RICERCA)

    # Filtro sul payload (valore esatto, già in forma canonica). Al massimo uno dei due è valorizzato:
    # _controlla_parametri rifiuta titolo e allegato insieme. Vale per TUTTE le query.
    filtro = None
    for campo, valore in (("titolo", titolo), ("allegato", allegato)):
        if valore is not None:
            filtro = models.Filter(must=[models.FieldCondition(key=campo, match=models.MatchValue(value=valore))])

    liste = []
    for vettore in vettori:
        punti = client.query_points(nome, query=vettore, query_filter=filtro, limit=k, with_payload=True).points
        # Qdrant li restituisce già dal più vicino. Il coseno va da -1 a 1, il contratto vuole 0..1:
        # un valore negativo (testo "opposto") diventa 0. Due decimali, come nel mock.
        liste.append([{**punto.payload, "punteggio": round(max(punto.score, 0.0), 2)} for punto in punti])
    return liste


def _cerca(query: str, titolo: str | None, allegato: str | None, k: int) -> list[dict]:
    """I `k` frammenti più vicini a UNA domanda: _cerca_piu con una query sola (la usa la valutazione)."""
    return _cerca_piu([query], titolo, allegato, k)[0]


# --- Riscrittura della query e fusione RRF (esperimento, design del 2026-12-15) ---------------------


def _query_riscritte(query: str) -> list[str]:
    """Le query riscritte dal modello (0..3), oppure [] se la riscrittura è spenta o non riesce.

    Se non riesce (modello spento, risposta non valida, variabile mancante, qualunque altro errore) si cerca
    con la sola domanda, cioè la ricerca di oggi, e lo si scrive nel log: la riscrittura è un aiuto, non deve
    MAI far arrivare un errore all'agente (design, "Ripieghi").
    """
    if not riscrittura.riscrittura_attiva():
        return []
    try:
        nuove = riscrittura.riscrivi(query)
    except Exception as e:  # noqa: BLE001 - voluto: qualunque guasto della riscrittura porta al ripiego
        log.warning("riscrittura non riuscita, si cerca con la sola domanda: %s: %s", type(e).__name__, e)
        return []
    if nuove:
        log.info("query usate: %r", [query, *nuove])
    return nuove


def _fondi_rrf(liste: list[list[dict]]) -> list[dict]:
    """Fonde più liste di risultati con la Reciprocal Rank Fusion (lezione 8, slide 11).

    Ogni lista dà a ogni suo frammento 1 / (COSTANTE_RRF + posto), con il posto che parte da 1; il voto di un
    frammento è la somma sulle liste in cui compare. Conta il POSTO, non il coseno: un frammento che compare
    in alto in più liste vince, anche se in nessuna ha il coseno più alto.

    Ogni frammento compare una volta sola (per `id`). Ordine: voto RRF decrescente; a parità, coseno migliore
    tra le liste; a parità anche di quello, prima comparsa (sorted è stabile). Il `punteggio` diventa il voto
    RRF diviso il massimo possibile (1° in tutte le liste: len(liste) / (COSTANTE_RRF + 1)), cioè 0..1 e
    ordinato dal più alto, come vuole il contratto. Funzione pura: nessun taglio a k, liste ricevute intatte.
    """
    voti: dict[str, float] = {}  # dict: l'ordine di inserimento è l'ordine di prima comparsa
    coseno: dict[str, float] = {}
    frammenti: dict[str, dict] = {}
    for lista in liste:
        for posto, risultato in enumerate(lista, start=1):
            id_frammento = risultato["id"]
            voti[id_frammento] = voti.get(id_frammento, 0.0) + 1 / (COSTANTE_RRF + posto)
            coseno[id_frammento] = max(coseno.get(id_frammento, 0.0), risultato["punteggio"])
            frammenti.setdefault(id_frammento, risultato)

    massimo = len(liste) / (COSTANTE_RRF + 1)
    ordinati = sorted(voti, key=lambda i: (voti[i], coseno[i]), reverse=True)
    return [{**frammenti[i], "punteggio": round(voti[i] / massimo, 2)} for i in ordinati]


# --- Domande doppie: una ricerca per parte e scelta a turno (design del 2026-12-15) -------------------


def _parti(query: str) -> list[str]:
    """Le parti della domanda (2..3) se è doppia, oppure [] se la divisione è spenta, la domanda è singola o la
    divisione non riesce.

    Come _query_riscritte: se non riesce (modello spento, risposta non valida, variabile mancante, qualunque
    altro errore) si cerca con la domanda intera, cioè la ricerca di oggi, e lo si scrive nel log. La divisione
    è un aiuto, non deve MAI far arrivare un errore all'agente (design, punto 3).
    """
    if not divisione.divisione_attiva():
        return []
    try:
        parti = divisione.dividi(query)
    except Exception as e:  # noqa: BLE001 - voluto: qualunque guasto della divisione porta al ripiego
        log.warning("divisione non riuscita, si cerca con la domanda intera: %s: %s", type(e).__name__, e)
        return []
    if parti:
        log.info("parti usate: %r", parti)
    return parti


def _scegli_a_turno(liste: list[list[dict]], k: int) -> list[dict]:
    """Al massimo `k` risultati presi a turno dalle liste: il 1° di ogni lista, poi il 2° di ogni lista, ...

    Così ogni parte di una domanda doppia ha almeno un posto (se ha risultati): con una lista unica ordinata per
    coseno, la parte con i coseni più alti prenderebbe tutti i posti. Un frammento già preso si salta (stesso
    `id` in due liste: compare una volta), una lista finita si salta. Restituisce i risultati nell'ordine dei
    turni (l'ordine per punteggio lo fa chi chiama). Funzione pura: liste ricevute intatte.
    """
    scelti: list[dict] = []
    presi: set[str] = set()
    lunghezza_massima = max((len(lista) for lista in liste), default=0)
    for posto in range(lunghezza_massima):  # posto 0: il 1° di ogni lista; posto 1: il 2°; ...
        for lista in liste:
            if posto >= len(lista) or lista[posto]["id"] in presi:
                continue
            presi.add(lista[posto]["id"])
            scelti.append(lista[posto])
            if len(scelti) == k:
                return scelti
    return scelti


def _riordina(query: str, risultati: list[dict]) -> list[dict]:
    """I risultati riordinati dal voto del reranker più alto, con ``punteggio`` = voto (0..1, 2 decimali).

    Restituisce una NUOVA lista (quella ricevuta non cambia) con tutti i risultati: il taglio a k lo
    fa chi chiama. La usano cerca_normativa e la valutazione (etichetta "reranker"), così si misura
    proprio quello che riceverebbe l'agente.
    Solleva ErroreRerank / ErroreConfigurazione se il reranker non risponde o manca la variabile.
    """
    # Il reranker legge lo stesso testo da cui è stato calcolato l'embedding (intestazione compresa).
    voti = rerank.riordina(query, [r["testo"] for r in risultati])
    # Si ordina sul voto NON arrotondato (0,704 batte 0,701 anche se entrambi diventano 0,70).
    # sorted è stabile anche con reverse=True: a parità di voto resta l'ordine del coseno.
    # strict=True: se i voti non sono tanti quanti i risultati, ValueError (che cerca_normativa trasforma in
    # SERVIZIO_NON_DISPONIBILE) invece di perdere in silenzio i risultati in più.
    coppie = sorted(zip(voti, risultati, strict=True), key=lambda coppia: coppia[0], reverse=True)
    return [{**risultato, "punteggio": round(voto, 2)} for voto, risultato in coppie]


# --- Funzione pubblica ----------------------------------------------------------------------


def cerca_normativa(
    query: str,
    titolo: str | None = None,
    allegato: str | None = None,
    k: int = 5,
) -> dict:
    """Cerca passaggi del D.Lgs. 81/2008 (contratto: docs/contratti.md, sezione 1).

    Non solleva mai eccezioni: gli errori sono restituiti nel campo ``errore``.
    Questo è il ``try/except`` di sicurezza: anche un errore imprevisto in una parte qualsiasi (un
    caso a cui non abbiamo pensato) arriva all'agente come SERVIZIO_NON_DISPONIBILE, non come crash.
    """
    try:
        return _cerca_normativa(query, titolo, allegato, k)
    except Exception as e:  # noqa: BLE001 - voluto: è l'ultima rete di sicurezza
        errore = _errore(
            "SERVIZIO_NON_DISPONIBILE", f"Errore imprevisto nel servizio di ricerca: {type(e).__name__}."
        )
        return _risposta(query, titolo, allegato, [], errore)


def _cerca_normativa(query: object, titolo: object, allegato: object, k: object) -> dict:
    """Il corpo di cerca_normativa.

    Ordine dei controlli: parametri → filtri → servizio e ricerca → soglia → riordino (solo se il
    reranker è acceso).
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

    # 3-4. Servizio e ricerca. Gli errori previsti hanno già un messaggio chiaro (quale variabile
    #      manca, LM Studio non raggiungibile, ingestion non eseguita); per gli altri (Qdrant spento,
    #      collezione incompatibile...) basta il tipo: il messaggio è letto dal modello, niente
    #      dettagli tecnici lunghi.
    #      Il reranker si guarda UNA volta, qui: decide quanti candidati chiedere e se riordinare,
    #      così le due scelte non possono essere diverse nella stessa ricerca.
    #      La riscrittura (se accesa) aggiunge alla domanda 1-3 query: si cerca con tutte. Sta FUORI dal
    #      try qui sotto: un suo guasto non diventa mai SERVIZIO_NON_DISPONIBILE, ma un ripiego sulla sola
    #      domanda (_query_riscritte). Con più query la fusione RRF ha bisogno di più candidati per lista
    #      (un frammento al 10° posto di una lista può salire): 50, come per il reranker.
    #      La divisione delle domande doppie (se accesa) si usa solo con reranker e riscrittura spenti: sono
    #      esperimenti separati, misurati uno per volta. Con parti, una ricerca per PARTE (la domanda intera
    #      solo al posto di una parte incompleta, vedi divisione.py), k candidati per lista: al massimo k ne
    #      restano comunque dopo la scelta a turno. Come
    #      la riscrittura, sta fuori dal try: un suo guasto è un ripiego sulla domanda intera (_parti).
    attivo = rerank.reranker_attivo()
    query_usate = [query, *_query_riscritte(query)]
    fusione = len(query_usate) > 1
    parti = [] if (attivo or riscrittura.riscrittura_attiva()) else _parti(query)
    try:
        if parti:
            liste = _cerca_piu(parti, titolo, allegato, k)
        else:
            liste = _cerca_piu(query_usate, titolo, allegato, CANDIDATI_RERANK if (attivo or fusione) else k)
    except (ErroreConfigurazione, ErroreEmbedding, ErroreServizio) as e:
        return _risposta(query, titolo, allegato, [], _errore("SERVIZIO_NON_DISPONIBILE", str(e)))
    except Exception as e:  # noqa: BLE001
        messaggio = f"Servizio di ricerca non disponibile (Qdrant o embedding): {type(e).__name__}."
        return _risposta(query, titolo, allegato, [], _errore("SERVIZIO_NON_DISPONIBILE", messaggio))

    # 5. Soglia: meglio nessun risultato che un passaggio poco pertinente, che spingerebbe l'agente
    #    a citare un articolo che non risponde alla domanda (regola 6 di CLAUDE.md).
    #    Si applica al coseno di OGNI lista, prima della fusione: dopo, i punteggi sono RRF.
    soglia = _soglia()
    sopra_soglia = [[r for r in lista if r["punteggio"] >= soglia] for lista in liste]
    if not any(sopra_soglia):
        # Una lista è vuota se il filtro esclude tutto (es. allegato "VII", solo immagini): default=0.0.
        massimo = max((lista[0]["punteggio"] for lista in liste if lista), default=0.0)
        messaggio = (
            f"Nessun passaggio pertinente trovato "
            f"(punteggio massimo {massimo:.2f} < soglia {soglia:.2f})."
        )
        return _risposta(query, titolo, allegato, [], _errore("NESSUN_RISULTATO", messaggio))

    # 6a. Domanda doppia: k posti a turno tra le parti, poi in ordine di punteggio (coseno) decrescente.
    #     Si ordina DOPO la scelta, non prima: ordinando prima, la parte con i coseni più alti prenderebbe
    #     tutti i posti (proprio il problema che la divisione risolve). E si ordina perché il contratto §1
    #     vuole i risultati "ordinati dal più alto". sorted è stabile: a parità resta l'ordine dei turni.
    if parti:
        scelti = _scegli_a_turno(sopra_soglia, k)
        ordinati = sorted(scelti, key=lambda r: r["punteggio"], reverse=True)
        return _risposta(query, titolo, allegato, ordinati, None)

    # 6b. Fusione (solo con più query): una lista sola, ordinata dal voto RRF, senza doppioni.
    candidati = _fondi_rrf(sopra_soglia) if fusione else sopra_soglia[0]

    if not attivo:
        return _risposta(query, titolo, allegato, candidati[:k], None)

    # 7. Riordino (reranker acceso): solo i candidati sopra la soglia del coseno (fusi, se c'è la
    #    riscrittura), rispetto alla domanda ORIGINALE, poi i primi k.
    #    Se il reranker non risponde, errore e NESSUN ripiego sull'ordine del coseno (design §4 C):
    #    è un esperimento da misurare, un guasto nascosto falserebbe il confronto. Gli errori
    #    imprevisti li prende la rete di sicurezza di cerca_normativa.
    try:
        riordinati = _riordina(query, candidati)[:k]
    except (ErroreConfigurazione, rerank.ErroreRerank) as e:
        return _risposta(query, titolo, allegato, [], _errore("SERVIZIO_NON_DISPONIBILE", str(e)))
    return _risposta(query, titolo, allegato, riordinati, None)

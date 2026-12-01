"""Lettura strutturata del D.Lgs. 81/2008 dall'XML Akoma Ntoso di Normattiva.

`leggi_decreto(percorso)` restituisce il decreto come oggetti Python: per ogni articolo il Titolo, il
Capo e la Sezione in cui si trova, la rubrica e i commi (con le lettere separate); più gli Allegati.
Il testo è già pulito (vedi `testo.py`). Ciò che non si riesce a interpretare con certezza non viene
scartato in silenzio: finisce in `Decreto.avvisi`.

Design: retrieval/docs/2026-12-01-parse-design.md.
"""

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from retrieval.ingest.testo import nome_leggibile, pulisci_testo

# Spazio dei nomi di Akoma Ntoso: tutti i tag dell'XML di Normattiva sono in questo namespace.
NS = "http://docs.oasis-open.org/legaldocml/ns/akn/3.0"

# --- Dati restituiti -------------------------------------------------------------


@dataclass
class Lettera:
    numero: str  # "a", "b-bis", "ll" (senza la parentesi)
    testo: str


@dataclass
class Comma:
    numero: str | None  # "1", "4-bis"; None se l'articolo ha un unico comma senza numero
    testo: str  # se il comma ha lettere, è l'introduzione ("I lavoratori devono:")
    lettere: list[Lettera]  # vuota se il comma non ha lettere


@dataclass
class Articolo:
    numero: str  # "20", "73-bis", "286-septies"
    rubrica: str  # "Obblighi dei lavoratori"
    titolo: str  # "I" ... "XIII", "X-bis"
    titolo_nome: str  # "Principi comuni"
    capo: str | None  # None nei titoli senza capi (X-bis, XII, XIII)
    capo_nome: str | None  # None se il capo non ha nome (Titolo X, Capo I)
    sezione: str | None
    sezione_nome: str | None
    commi: list[Comma]
    abrogato: bool  # True per gli articoli "ARTICOLO ABROGATO ..."


@dataclass
class Allegato:
    numero: str  # forma del contratto: "VI", "I-bis", "3A", "XLIII-ter"
    nome: str | None  # "Disposizioni concernenti l'uso delle attrezzature di lavoro"
    testo: str  # testo intero pulito, con gli a capo che separano i punti
    abrogato: bool  # es. Allegato XXXIX
    solo_immagini: bool  # allegati pubblicati solo come immagine (3A, VII, ...)


@dataclass
class Decreto:
    articoli: list[Articolo]
    allegati: list[Allegato]
    avvisi: list[str]  # casi non interpretabili con certezza


@dataclass(frozen=True)
class Posizione:
    """Dove ci troviamo nel decreto mentre lo scorriamo: Titolo, Capo e Sezione correnti.

    frozen=True: non si modifica, se ne crea una nuova con dataclasses.replace (più sicuro,
    perché ogni articolo conserva la posizione che aveva quando è stato letto).
    """

    titolo: str
    titolo_nome: str
    capo: str | None = None
    capo_nome: str | None = None
    sezione: str | None = None
    sezione_nome: str | None = None


# --- Intestazioni di titoli, capi e sezioni --------------------------------------

# Una parola di livello seguita da un numero romano, eventualmente "-bis"/"-ter":
# "Titolo I", "Capo III", "Sezione IV", "Titolo X-bis". Le maiuscole contano: "Capo", non "CAPO".
_LIVELLO = re.compile(r"\b(Titolo|Capo|Sezione)\s+([IVXL]+(?:-(?:bis|ter))?)\b")


def dividi_intestazione(num: str, heading: str) -> list[tuple[str, str, str | None]]:
    """Divide l'intestazione di un <chapter> nei livelli che apre.

    Un <chapter> può aprirne due insieme: "Titolo I" + "PRINCIPI COMUNI Capo I Disposizioni generali"
    -> [("Titolo", "I", "Principi comuni"), ("Capo", "I", "Disposizioni generali")].
    Il nome di ogni livello è il testo fino al livello successivo; se manca, None.
    """
    testo = pulisci_testo(f"{num} {heading}")
    trovati = list(_LIVELLO.finditer(testo))
    livelli: list[tuple[str, str, str | None]] = []
    for i, trovato in enumerate(trovati):
        # Il nome finisce dove inizia il livello successivo (o alla fine del testo).
        fine = trovati[i + 1].start() if i + 1 < len(trovati) else len(testo)
        nome = testo[trovato.end() : fine].strip().rstrip(".").strip()
        livelli.append((trovato.group(1), trovato.group(2), nome_leggibile(nome) if nome else None))
    return livelli


# --- Articoli, commi e lettere ---------------------------------------------------

# "Art. 20." -> "20"; "Art. 73-bis." -> "73-bis"
_NUMERO_ARTICOLO = re.compile(r"Art\.\s*(\d+(?:-[a-z]+)?)\.?")

# Per i paragrafi SENZA <num>: il numero del comma o la lettera sono all'inizio del testo.
_COMMA_NEL_TESTO = re.compile(r"^(\d+(?:-[a-z]+)?)\.\s+")  # "4-bis. Il Ministero..."
_LETTERA_NEL_TESTO = re.compile(r"^([a-z]{1,2}(?:-[a-z]+)?)\)\s+")  # "a) le motivazioni..."


def _tag(nome: str) -> str:
    """Nome completo di un tag Akoma Ntoso: ElementTree vuole il namespace tra graffe."""
    return f"{{{NS}}}{nome}"


def _testo(elemento: ET.Element | None) -> str:
    """Tutto il testo di un elemento, compreso quello dei tag figli, già pulito ("" se manca)."""
    if elemento is None:
        return ""
    return pulisci_testo("".join(elemento.itertext()))


def _comma_numerato(paragrafo: ET.Element, num: ET.Element) -> Comma:
    """Paragrafo regolare: <num> + <content>, oppure <num> + <list> (introduzione + lettere)."""
    numero = _testo(num).rstrip(".")  # "4-bis." -> "4-bis"
    lista = paragrafo.find(_tag("list"))
    if lista is None:
        return Comma(numero, _testo(paragrafo.find(_tag("content"))), [])
    lettere = [
        Lettera(_testo(punto.find(_tag("num"))).rstrip(")"), _testo(punto.find(_tag("content"))))
        for punto in lista.findall(_tag("point"))
    ]
    return Comma(numero, _testo(lista.find(_tag("intro"))), lettere)


def leggi_articolo(elemento: ET.Element, posizione: Posizione, avvisi: list[str]) -> Articolo:
    """Legge un <article>: numero, rubrica, commi e lettere, nella posizione data.

    I casi che non si sanno interpretare con certezza vengono aggiunti ad `avvisi`, mai scartati in silenzio.
    """
    testo_num = _testo(elemento.find(_tag("num")))
    trovato = _NUMERO_ARTICOLO.search(testo_num)
    numero = trovato.group(1) if trovato else testo_num

    def avvisa(descrizione: str, testo: str) -> None:
        avvisi.append(f"art. {numero}: {descrizione} ({testo[:60]})")

    if trovato is None:
        avvisa("numero dell'articolo non riconosciuto", testo_num)

    commi: list[Comma] = []
    abrogato = False
    # findall cerca solo tra i figli diretti: le <section> con le "Note all'art. N" restano fuori.
    for paragrafo in elemento.findall(_tag("paragraph")):
        num = paragrafo.find(_tag("num"))
        if num is not None:
            commi.append(_comma_numerato(paragrafo, num))
            continue

        # Paragrafo senza <num>: si decide guardando il testo pulito. L'ordine dei controlli conta.
        testo = _testo(paragrafo)
        if not testo:  # era solo "((" o "))" o una nota AGGIORNAMENTO
            continue
        if testo.startswith("ARTICOLO ABROGATO"):
            abrogato = True
        elif corrispondenza := _COMMA_NEL_TESTO.match(testo):
            commi.append(Comma(corrispondenza.group(1), testo[corrispondenza.end() :], []))
        elif corrispondenza := _LETTERA_NEL_TESTO.match(testo):
            # Lettera finita in un paragrafo a sé (artt. 208, 212): appartiene al comma precedente.
            if commi:
                commi[-1].lettere.append(Lettera(corrispondenza.group(1), testo[corrispondenza.end() :]))
            else:
                avvisa("lettera senza un comma prima a cui attaccarla", testo)
        else:
            commi.append(Comma(None, testo, []))

    # Un comma senza numero va bene solo se è l'unico dell'articolo (art. 211).
    if len(commi) > 1:
        for comma in commi:
            if comma.numero is None:
                avvisa("comma senza numero in un articolo con più commi", comma.testo)

    return Articolo(
        numero=numero,
        rubrica=_testo(elemento.find(_tag("heading"))),  # "" negli articoli abrogati
        titolo=posizione.titolo,
        titolo_nome=posizione.titolo_nome,
        capo=posizione.capo,
        capo_nome=posizione.capo_nome,
        sezione=posizione.sezione,
        sezione_nome=posizione.sezione_nome,
        commi=commi,
        abrogato=abrogato,
    )


# --- Allegati ----------------------------------------------------------------------

# Allegati validi ma senza testo indicizzabile: pubblicati come immagine ("Parte di provvedimento in
# formato grafico"). Elenco preso dal contratto (docs/contratti.md); XXXIX è abrogato e si riconosce a parte.
# Fisso e non dedotto dal testo: XXXVII e LI hanno qualche riga vera (titoli, didascalie) oltre alle immagini.
ALLEGATI_SOLO_IMMAGINI: frozenset[str] = frozenset({"3A", "VII", "XXXVII", "XXXVIII", "XLIII", "XLV", "LI"})

# Nomi per cui la regola automatica non regge, verificati a mano sul file il 2026-12-01.
_NOMI_CORRETTI: dict[str, str | None] = {
    # La prima riga è un frammento di tabella: "(Malattia professionale correlate all'amianto".
    "XLIII-ter": None,
    # La riga del nome continua con "OSSERVAZIONE PRELIMINARE.".
    "XLIX": "Ripartizione delle aree in cui possono formarsi atmosfere esplosive",
    # Refuso dell'originale "Dl" (D + elle minuscola) al posto di "DI": il nome non risulta tutto maiuscolo.
    "XXVIII": (
        "Prescrizioni per la segnalazione di ostacoli e di punti di pericolo "
        "e per la segnalazione delle vie di circolazione"
    ),
    # Sigla mista "Pi.M.U.S.": il nome non è tutto maiuscolo e il punto finale è della sigla.
    "XXII": "Contenuti minimi del Pi.M.U.S.",
}

# Prime righe che sono già testo dell'allegato e non un nome.
_NON_NOMI = ("A.", "Parte", "|", "ALLEGATO ABROGATO")


def numero_allegato(nome_xml: str) -> str:
    """Nome dell'XML -> numero nella forma del contratto.

    "Allegato VI" -> "VI"; "Allegato I bis" -> "I-bis"; "Allegato III-Allegato 3A" -> "3A".
    """
    numero = nome_xml.rsplit("Allegato ", 1)[-1]  # testo dopo l'ULTIMO "Allegato "
    return numero.strip().replace(" ", "-")


def _nome_allegato(numero: str, righe: list[str]) -> str | None:
    """Il nome è la prima riga del testo, saltando i rinvii "(articolo 14, comma 1)"."""
    if numero in _NOMI_CORRETTI:
        return _NOMI_CORRETTI[numero]
    for riga in righe:
        if riga.lower().startswith("(articol"):
            continue
        if riga.startswith(_NON_NOMI):  # startswith accetta una tupla: vero se inizia con uno qualsiasi
            return None
        return nome_leggibile(riga.rstrip("."))
    return None


def leggi_allegato(doc: ET.Element) -> Allegato:
    """Legge un <doc name="Allegato ..."> degli <attachments>."""
    numero = numero_allegato(doc.get("name", ""))
    corpo = doc.find(_tag("mainBody"))
    testo_intero = pulisci_testo("".join(corpo.itertext()) if corpo is not None else "", a_capo=True)
    righe = testo_intero.split("\n")[1:]  # la prima riga è "ALLEGATO VI": la togliamo
    testo = "\n".join(righe)
    return Allegato(
        numero=numero,
        nome=_nome_allegato(numero, righe),
        testo=testo,
        abrogato=testo.startswith("ALLEGATO ABROGATO"),
        solo_immagini=numero in ALLEGATI_SOLO_IMMAGINI,
    )

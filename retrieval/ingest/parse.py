"""Lettura strutturata del D.Lgs. 81/2008 dall'XML Akoma Ntoso di Normattiva.

`leggi_decreto(percorso)` restituisce il decreto come oggetti Python: per ogni articolo il Titolo, il
Capo e la Sezione in cui si trova, la rubrica e i commi (con le lettere separate); più gli Allegati.
Il testo è già pulito (vedi `testo.py`). Ciò che non si riesce a interpretare con certezza non viene
scartato in silenzio: finisce in `Decreto.avvisi`.

Design: retrieval/docs/2026-12-01-parse-design.md.
"""

import argparse
import datetime
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from pathlib import Path

from retrieval.ingest.testo import nome_leggibile, numeri_note, pulisci_testo, valori_modificati

# Spazio dei nomi di Akoma Ntoso: tutti i tag dell'XML di Normattiva sono in questo namespace.
NS = "http://docs.oasis-open.org/legaldocml/ns/akn/3.0"

# --- Dati restituiti -------------------------------------------------------------


@dataclass
class Lettera:
    numero: str  # "a", "b-bis", "ll" (senza la parentesi)
    testo: str


@dataclass
class Comma:
    # "1", "4-bis", "3.1". None solo se l'XML non dà il numero e il comma non viene separato (articolo non
    # in COMMI_INCOLLATI, o separazione non riuscita: allora c'è un avviso). Nel decreto vigente non succede
    # mai: l'unico caso, art. 211, diventa "1".
    numero: str | None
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
    versione: str  # data (ISO AAAA-MM-GG) del testo consolidato, es. "2026-04-07"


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


def _testo_grezzo(elemento: ET.Element | None) -> str:
    """Tutto il testo di un elemento, compreso quello dei tag figli, così com'è ("" se manca).

    Serve dove il testo va guardato prima della pulizia: note di articoli e allegati (numeri_note,
    valori_modificati), intestazioni dei livelli (dividi_intestazione), messaggi degli avvisi.
    """
    return "".join(elemento.itertext()) if elemento is not None else ""


def _testo(elemento: ET.Element | None, note: frozenset[str] = frozenset()) -> str:
    """Tutto il testo di un elemento, già pulito ("" se manca).

    `note`: numeri delle note dell'articolo che contiene l'elemento (vedi testo.numeri_note).
    """
    return pulisci_testo(_testo_grezzo(elemento), note=note)


def _comma_numerato(paragrafo: ET.Element, num: ET.Element, note: frozenset[str]) -> Comma:
    """Paragrafo regolare: <num> + <content>, oppure <num> + <list> (introduzione + lettere)."""
    numero = _testo(num).rstrip(".")  # "4-bis." -> "4-bis"
    lista = paragrafo.find(_tag("list"))
    if lista is None:
        return Comma(numero, _testo(paragrafo.find(_tag("content")), note), [])
    lettere = [
        Lettera(_testo(punto.find(_tag("num"))).rstrip(")"), _testo(punto.find(_tag("content")), note))
        for punto in lista.findall(_tag("point"))
    ]
    return Comma(numero, _testo(lista.find(_tag("intro")), note), lettere)


# --- Commi "incollati" -------------------------------------------------------------

# Commi che l'XML di Normattiva lascia DENTRO un altro comma (o dentro la sua ultima lettera). Anche sul
# sito la struttura è questa, ma ogni comma comincia con il suo numero: sono commi veri. Verificati sulle
# pagine di Normattiva il 2026-12-08 (design: retrieval/docs/2026-12-08-commi-incollati-design.md).
# Chiave: (articolo, comma che li contiene); valore: numeri dei commi da staccare, in ordine.
# Elenco fisso e non una regola automatica: "numero seguito da punto" darebbe falsi positivi
# (l'art. 300 cita tra virgolette i commi di un'altra legge, l'art. 139 rinvia al "punto 2.2.2.").
COMMI_INCOLLATI: dict[tuple[str, str | None], list[str]] = {
    ("18", "3"): ["3.1", "3.2", "3.3"],  # numerati proprio così nella legge
    ("29", "4"): ["5", "6", "6-bis", "6-ter", "6-quater", "7"],  # le lettere a)-c) sono del comma 7
    ("99", "1"): ["1.1"],  # finito dentro la lettera c) del comma 1
    ("211", None): ["2", "3"],  # comma senza numero: diventa il comma "1"
}


def _marcatore(numero: str) -> re.Pattern[str]:
    """Inizio del comma `numero` dentro un testo: "5.", "6-bis.", "3.1.".

    Preceduto da uno spazio e seguito (con o senza spazio) da una maiuscola: così si trova anche
    "5.Fermo", scritto senza spazio nell'originale, ma "3." non riconosce l'inizio di "3.1." (dopo il
    punto c'è "1") e "6." non riconosce "6-bis." (dopo il 6 c'è il trattino).
    Solo maiuscole A-Z, senza accenti: basta per i 4 casi dell'elenco. Un caso nuovo il cui comma
    comincia con "È" o con "«" non verrebbe trovato: il comma resterebbe intero, con un avviso.
    """
    return re.compile(rf"(?<=\s){re.escape(numero)}\.(?=\s?[A-Z])")


def _taglia(testo: str, numeri: list[str]) -> list[str] | None:
    """Divide `testo` nei punti dei marcatori: [testo prima del primo, pezzo del 1° numero, ...].

    None se un marcatore non compare esattamente una volta o se i marcatori non sono in ordine: in quel
    caso non si sa dove tagliare con certezza e non si taglia.
    """
    posizioni: list[re.Match[str]] = []
    for numero in numeri:
        trovati = list(_marcatore(numero).finditer(testo))
        if len(trovati) != 1:
            return None
        posizioni.append(trovati[0])
    if any(prima.start() >= dopo.start() for prima, dopo in zip(posizioni, posizioni[1:])):
        return None
    pezzi = [testo[: posizioni[0].start()]]
    for i, trovato in enumerate(posizioni):
        fine = posizioni[i + 1].start() if i + 1 < len(posizioni) else len(testo)
        pezzi.append(testo[trovato.end() : fine])
    return [pezzo.strip() for pezzo in pezzi]


def _separa(comma: Comma, numeri: list[str]) -> list[Comma] | None:
    """Il comma diviso nei commi `numeri`, oppure None se non si riesce a dividerlo con certezza."""
    # Un comma senza numero seguito da "2." è il comma 1 (art. 211, decisione di Diego).
    primo = comma.numero if comma.numero is not None else "1"

    # Di solito i commi sono incollati nel testo del comma (artt. 18, 29, 211): le eventuali lettere
    # vengono dopo l'ultimo pezzo, quindi appartengono all'ultimo nuovo comma (art. 29 -> comma 7).
    if _marcatore(numeri[0]).search(comma.testo) or not comma.lettere:
        pezzi = _taglia(comma.testo, numeri)
        if pezzi is None:
            return None
        nuovi = [Comma(primo, pezzi[0], [])] + [Comma(n, p, []) for n, p in zip(numeri, pezzi[1:])]
        nuovi[-1].lettere = comma.lettere
        return nuovi

    # Altrimenti sono nell'ultima lettera (art. 99): la lettera tiene il pezzo iniziale.
    ultima = comma.lettere[-1]
    pezzi = _taglia(ultima.testo, numeri)
    if pezzi is None:
        return None
    lettere = comma.lettere[:-1] + [Lettera(ultima.numero, pezzi[0])]
    return [Comma(primo, comma.testo, lettere)] + [Comma(n, p, []) for n, p in zip(numeri, pezzi[1:])]


def separa_commi_incollati(
    numero_articolo: str,
    commi: list[Comma],
    avvisi: list[str],
    casi: dict[tuple[str, str | None], list[str]] = COMMI_INCOLLATI,
) -> list[Comma]:
    """Nuovo elenco di commi in cui i casi noti di `casi` sono separati nei commi veri, nell'ordine.

    Se un caso noto non si riesce a dividere con certezza, il comma resta com'è e si aggiunge un avviso:
    mai perdere o spostare testo in silenzio. `casi` è un parametro solo perché i test possano passare
    tabelle finte.
    """
    risultato: list[Comma] = []
    for comma in commi:
        numeri = casi.get((numero_articolo, comma.numero))
        nuovi = _separa(comma, numeri) if numeri else [comma]
        if nuovi is None:
            avvisi.append(
                f"art. {numero_articolo}: commi incollati non separati nel comma {comma.numero or '-'} "
                f"(i marcatori {numeri!r} devono comparire una volta sola e in ordine)"
            )
            nuovi = [comma]
        risultato.extend(nuovi)
    return risultato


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

    # Le note "AGGIORNAMENTO (N)" stanno fuori dai commi che le richiamano: si cercano nell'articolo intero,
    # poi si passano a ogni comma perché "((N))" sia tolto solo se è davvero un rinvio a una nota.
    grezzo = _testo_grezzo(elemento)
    note = numeri_note(grezzo)
    for valore in valori_modificati(grezzo, note):
        avvisi.append(f"art. {numero}: (({valore})) tenuto come valore, manca la nota AGGIORNAMENTO ({valore})")

    commi: list[Comma] = []
    abrogato = False
    # findall cerca solo tra i figli diretti: le <section> con le "Note all'art. N" restano fuori.
    for paragrafo in elemento.findall(_tag("paragraph")):
        num = paragrafo.find(_tag("num"))
        if num is not None:
            commi.append(_comma_numerato(paragrafo, num, note))
            continue

        # Paragrafo senza <num>: si decide guardando il testo pulito. L'ordine dei controlli conta.
        testo = _testo(paragrafo, note)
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

    # Commi che l'XML lascia dentro un altro (artt. 18, 29, 99, 211): separati qui, PRIMA del controllo
    # sotto, perché l'art. 211 ha un comma senza numero che dopo la separazione diventa il comma "1".
    commi = separa_commi_incollati(numero, commi, avvisi)

    # Dopo la separazione un comma senza numero va bene solo se è l'unico dell'articolo: nel decreto vigente
    # non ne resta nessuno, ma un XML aggiornato potrebbe averne.
    if len(commi) > 1:
        for comma in commi:
            if comma.numero is None:
                avvisa("comma senza numero in un articolo con più commi", comma.testo)

    return Articolo(
        numero=numero,
        rubrica=_testo(elemento.find(_tag("heading")), note),  # "" negli articoli abrogati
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


def leggi_allegato(doc: ET.Element, avvisi: list[str]) -> Allegato:
    """Legge un <doc name="Allegato ..."> degli <attachments>.

    Se la prima riga non è l'intestazione ("ALLEGATO VI") la tiene e lo aggiunge ad `avvisi`.
    """
    numero = numero_allegato(doc.get("name", ""))
    corpo = doc.find(_tag("mainBody"))
    grezzo = _testo_grezzo(corpo)
    # Qui le note stanno nello stesso testo che si pulisce, ma il criterio è lo stesso degli articoli.
    note = numeri_note(grezzo)
    for valore in valori_modificati(grezzo, note):
        avvisi.append(
            f"allegato {numero}: (({valore})) tenuto come valore, manca la nota AGGIORNAMENTO ({valore})"
        )
    testo_intero = pulisci_testo(grezzo, a_capo=True, note=note)
    righe = testo_intero.split("\n")
    # La prima riga è l'intestazione, "Allegato" + il numero ("ALLEGATO VI", "Allegato 3A"): si toglie, ma
    # solo se è esattamente quella (sul file vero lo è in tutti i 55 allegati). Basta che inizi con
    # "allegato" non basterebbe: "ALLEGATO ABROGATO DAL ..." verrebbe tolta. Se non lo è, resta: meglio
    # una riga in più che testo vero perso in silenzio.
    if not testo_intero:
        avvisi.append(f"allegato {numero}: senza testo")
    elif righe[0].lower() == f"allegato {numero}".lower():
        righe = righe[1:]
    else:
        avvisi.append(f"allegato {numero}: la prima riga non è l'intestazione, tenuta ({righe[0][:60]})")
    testo = "\n".join(righe)
    return Allegato(
        numero=numero,
        nome=_nome_allegato(numero, righe),
        testo=testo,
        abrogato=testo.startswith("ALLEGATO ABROGATO"),
        solo_immagini=numero in ALLEGATI_SOLO_IMMAGINI,
    )


# --- Il decreto intero ---------------------------------------------------------------

# Il file nella repo, ricavato dalla posizione di questo file (retrieval/ingest/parse.py -> radice
# della repo): nessun percorso assoluto scritto nel codice. Usato dal comando di controllo e dai test.
PERCORSO_PREDEFINITO: Path = Path(__file__).resolve().parents[2] / "data" / "raw" / "dlgs81_2008_akn.xml"


def _apri_livello(
    posizione: Posizione | None, livello: str, numero: str, nome: str | None, avvisi: list[str]
) -> Posizione | None:
    """Nuova posizione dopo l'apertura di un livello. Titolo azzera capo e sezione; Capo azzera la sezione."""
    if livello == "Titolo":
        return Posizione(numero, nome or "")
    if posizione is None:
        avvisi.append(f"{livello} {numero} aperto prima di qualsiasi Titolo")
        return None
    if livello == "Capo":
        return replace(posizione, capo=numero, capo_nome=nome, sezione=None, sezione_nome=None)
    # Sezione. Nel Titolo IX, Capo II l'XML apre la Sezione II senza una Sezione I: lo segnaliamo
    # e gli articoli prima restano con sezione None (non inventiamo una sezione che il testo non dice).
    if numero != "I" and posizione.sezione is None:
        avvisi.append(
            f"Titolo {posizione.titolo}, Capo {posizione.capo}: si apre la Sezione {numero} senza le precedenti"
        )
    return replace(posizione, sezione=numero, sezione_nome=nome)


def _leggi_versione(radice: ET.Element, percorso: Path) -> str:
    """Data del testo consolidato (ultima modifica incorporata), in formato ISO "AAAA-MM-GG".

    Si legge da act/meta/identification/FRBRExpression/FRBRdate con il percorso esplicito: nel file ci sono
    altri FRBRdate (quello di FRBRWork è la data del decreto originale, 2008-04-09) e un FRBRExpression per
    ogni allegato. Se manca o non è una data valida si solleva ValueError: meglio fermare l'ingestion che
    scrivere frammenti senza versione.
    """
    percorso_tag = "/".join(_tag(t) for t in ("act", "meta", "identification", "FRBRExpression", "FRBRdate"))
    elemento = radice.find(percorso_tag)
    data = elemento.get("date") if elemento is not None else None
    if data is None:
        raise ValueError(f"{percorso}: manca la data del testo (FRBRExpression/FRBRdate)")
    try:
        # fromisoformat controlla anche che la data esista (niente mese 13); isoformat la riscrive uguale.
        return datetime.date.fromisoformat(data).isoformat()
    except ValueError:
        raise ValueError(f"{percorso}: data del testo non valida in FRBRExpression/FRBRdate: {data!r}") from None


def leggi_decreto(percorso: Path) -> Decreto:
    """Legge tutto il decreto: articoli con la loro posizione, allegati e avvisi.

    Nell'XML i <chapter> sono piatti (una "Sezione II" viene DOPO il suo Capo, non dentro): per sapere
    dove si trova un articolo si scorrono i <chapter> in ordine ricordando cosa si è aperto prima.
    """
    radice = ET.parse(percorso).getroot()
    versione = _leggi_versione(radice, percorso)
    avvisi: list[str] = []
    articoli: list[Articolo] = []
    posizione: Posizione | None = None

    for capitolo in radice.iterfind(f".//{_tag('body')}/{_tag('chapter')}"):
        livelli = dividi_intestazione(
            _testo_grezzo(capitolo.find(_tag("num"))), _testo_grezzo(capitolo.find(_tag("heading")))
        )
        if not livelli:
            avvisi.append(f"intestazione senza Titolo, Capo o Sezione ({_testo_grezzo(capitolo)[:60]})")
        for livello, numero, nome in livelli:
            posizione = _apri_livello(posizione, livello, numero, nome, avvisi)

        for elemento in capitolo.findall(_tag("article")):
            if posizione is None:
                avvisi.append(f"articolo fuori da un Titolo, non letto ({_testo_grezzo(elemento)[:60]})")
                continue
            articoli.append(leggi_articolo(elemento, posizione, avvisi))

    allegati = [leggi_allegato(doc, avvisi) for doc in radice.iterfind(f".//{_tag('attachments')}//{_tag('doc')}")]
    return Decreto(articoli=articoli, allegati=allegati, avvisi=avvisi, versione=versione)


# --- Comando di controllo ------------------------------------------------------------


def main(argv: list[str] | None = None) -> None:
    """Stampa statistiche, avvisi e un articolo, per controllare a occhio il risultato del parser.

    Uso: python -m retrieval.ingest.parse [percorso] [--articolo 37]
    `argv` serve ai test (None = argomenti veri della riga di comando).
    """
    parser = argparse.ArgumentParser(description="Controllo del parser del D.Lgs. 81/2008.")
    parser.add_argument("percorso", nargs="?", type=Path, default=PERCORSO_PREDEFINITO, help="file XML")
    parser.add_argument("--articolo", default="20", help='articolo da stampare, es. "37" o "73-bis"')
    argomenti = parser.parse_args(argv)

    decreto = leggi_decreto(argomenti.percorso)
    articoli, allegati = decreto.articoli, decreto.allegati
    commi = [c for a in articoli for c in a.commi]

    print(f"Versione del testo: {decreto.versione}")
    print(f"Titoli: {len({a.titolo for a in articoli})}")
    print(f"Articoli: {len(articoli)} (abrogati: {sum(a.abrogato for a in articoli)})")
    print(f"Commi: {len(commi)}, lettere: {sum(len(c.lettere) for c in commi)}")
    print(
        f"Allegati: {len(allegati)} (abrogati: {sum(a.abrogato for a in allegati)}, "
        f"solo immagini: {sum(a.solo_immagini for a in allegati)})"
    )
    print(f"Avvisi: {len(decreto.avvisi)}")
    for avviso in decreto.avvisi:
        print(f"  - {avviso}")

    scelto = next((a for a in articoli if a.numero == argomenti.articolo), None)
    if scelto is None:
        print(f"\nArticolo {argomenti.articolo} non trovato.")
        return
    print(f"\nArt. {scelto.numero} - {scelto.rubrica}")
    print(f"Titolo {scelto.titolo} ({scelto.titolo_nome})")
    if scelto.capo:
        print(f"Capo {scelto.capo} ({scelto.capo_nome})")
    if scelto.sezione:
        print(f"Sezione {scelto.sezione} ({scelto.sezione_nome})")
    for comma in scelto.commi:
        print(f"\n  [{comma.numero or '-'}] {comma.testo}")
        for lettera in comma.lettere:
            print(f"      {lettera.numero}) {lettera.testo}")


if __name__ == "__main__":
    # Accenti leggibili anche quando l'uscita è rediretta su file o in una pipe (su Windows
    # altrimenti si userebbe la codifica di sistema).
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    main()

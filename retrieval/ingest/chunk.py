"""Divisione del D.Lgs. 81/2008 in frammenti da indicizzare ("chunking").

`cerca_normativa` restituisce passaggi del decreto, ognuno con la citazione (`fonte`) che l'agente riporta
all'utente. Questo modulo trasforma il `Decreto` letto da `parse.py` (articoli → commi → lettere, allegati)
nei frammenti con i metadati del contratto (`docs/contratti.md` su `main`, sezione 1), pronti per
`index.py`, che li trasformerà in vettori e li scriverà in Qdrant.

Regole principali (design: `retrieval/docs/2026-12-08-chunk-design.md`):
- un frammento per comma; nei commi con lettere un frammento per lettera, con l'introduzione del comma
  ripetuta (così la citazione arriva alla lettera: "art. 2, comma 1, lettera aa)");
- i commi oltre `LIMITE_CARATTERI` divisi in parti per frasi; gli allegati in blocchi di righe;
- il testo abrogato o soppresso non diventa un frammento (l'agente lo citerebbe come norma in vigore).

`chunk.py` non legge file: riceve il `Decreto` già letto (tranne `main`, il comando di controllo).
"""

import argparse
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from retrieval.ingest.parse import PERCORSO_PREDEFINITO, Allegato, Articolo, Decreto, leggi_decreto

# Lunghezza massima del testo di un frammento, intestazione compresa. È l'unico punto in cui sta il
# limite: 1.500 caratteri sono circa 375 token in italiano, sotto i 512 che molti modelli di embedding
# multilingue accettano. Da ricontrollare con il modello scelto nel compito 5 (index.py).
LIMITE_CARATTERI = 1500


@dataclass(frozen=True)
class Frammento:
    """Un passaggio del decreto con i metadati del contratto (tutti i campi tranne `punteggio`).

    Stessi nomi e stesso ordine del contratto: `index.py` userà `dataclasses.asdict(frammento)` come
    payload di Qdrant. `frozen=True`: un frammento non si modifica dopo la creazione.
    """

    id: str  # "art73_c4", "art2_c1_aa", "art19_c1_p2", "allIV_p12"
    testo: str  # intestazione + testo
    titolo: str | None  # "III"; None per gli allegati
    titolo_nome: str | None
    capo: str | None  # None per gli allegati e per gli articoli senza capo
    capo_nome: str | None
    sezione: str | None  # "IV"; None se il capo non ha sezioni e per gli allegati
    sezione_nome: str | None
    articolo: str | None  # "73", "3-bis"; None per gli allegati
    articolo_rubrica: str | None
    comma: str | None  # "4", "4-bis", "3.1"; None per gli allegati
    allegato: str | None  # "IV", "I-bis", "3A"; None per gli articoli
    fonte: str  # "D.Lgs. 81/2008, art. 73, comma 4"
    url: str | None  # pagina Normattiva dell'articolo; None per gli allegati
    # Data del testo consolidato ("2026-04-07"), uguale per tutti. Predefinito None perché frammenti_articolo
    # e frammenti_allegato lavorano su un solo articolo/allegato e non conoscono il decreto: la versione la
    # mette crea_frammenti, l'unica che produce i frammenti per Qdrant. In Qdrant non arriva mai None.
    versione: str | None = None


# --- Formati del contratto ----------------------------------------------------------------
# Tutti i formati di `id`, `fonte` e `url` stanno qui (docs/contratti.md su main, sezione 1):
# se Federica chiede di cambiarne uno, si tocca solo questa sezione.

_URL_NORMATTIVA = "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art"


def _id(articolo: str, comma: str | None, lettera: str | None = None, parte: int | None = None) -> str:
    """`art73_c4`, `art2_c1_aa` (lettera), `art19_c1_p2` (parte di un comma lungo); `art5` senza comma."""
    if comma is None:
        return f"art{articolo}"
    risultato = f"art{articolo}_c{comma}"
    if lettera is not None:
        risultato += f"_{lettera}"
    if parte is not None:
        risultato += f"_p{parte}"
    return risultato


def _fonte(articolo: str, comma: str | None, lettera: str | None = None) -> str:
    """La citazione pronta: `"D.Lgs. 81/2008, art. 2, comma 1, lettera aa)"`. Le parti citano il comma."""
    risultato = f"D.Lgs. 81/2008, art. {articolo}"
    if comma is not None:
        risultato += f", comma {comma}"
    if lettera is not None:
        risultato += f", lettera {lettera})"
    return risultato


def _url(articolo: str) -> str:
    """Pagina Normattiva dell'articolo, numero senza trattini.

    Verificato su Normattiva il 2026-12-08: `~art3bis` apre l'art. 3-bis, mentre `~art3-bis` apre l'art. 3.
    """
    return _URL_NORMATTIVA + articolo.replace("-", "")


def _id_allegato(numero: str, blocco: int) -> str:
    """`allIV_p12`, `allI-bis_p1`: k-esimo blocco di righe dell'allegato, da 1."""
    return f"all{numero}_p{blocco}"


def _fonte_allegato(numero: str) -> str:
    """`"D.Lgs. 81/2008, Allegato IV"`: gli allegati si citano per intero."""
    return f"D.Lgs. 81/2008, Allegato {numero}"


# --- Divisione dei testi lunghi -----------------------------------------------------------
# Serve ai 13 commi senza lettere che superano il limite (design, sezione 5.3); `raggruppa` serve anche ai
# blocchi di righe degli allegati (`frammenti_allegato`).

# Fine di una frase: ". ", "; " o ": " seguiti da
#   - una maiuscola, anche accentata ("... lavoro. Il datore"),
#   - una virgoletta o una parentesi aperta ("...: «formazione»", "...; (14)"),
#   - un marcatore di lettera ("...; b) verificare", "...; aa) ", "...; b-bis) "): nei commi con le lettere
#     scritte dentro il testo (artt. 19 c.1, 37 c.11, 237 c.1) ogni voce dell'elenco comincia così.
# Non tagliano: "D.Lgs. 81", "art. 3", "n. 185" (dopo il punto c'è una cifra), "ecc. e" (minuscola che non
# è un marcatore di lettera). Il taglio cade sugli spazi, che spariscono: la punteggiatura resta alla frase.
_FINE_FRASE = re.compile(r"(?<=[.;:])\s+(?=[A-ZÀ-Ý\"“«(]|[a-z]{1,2}(?:-[a-z]+)?\)\s)")

# Dopo una virgola: per le frasi che da sole superano il limite (oggi art. 3 c.2 e art. 11 c.4-bis).
_DOPO_VIRGOLA = re.compile(r"(?<=,)\s+")


def raggruppa(pezzi: list[str], spazio: int, separatore: str) -> list[str]:
    """Unisce pezzi consecutivi con `separatore` finché la lunghezza resta entro `spazio` (raggruppamento goloso).

    Un pezzo più lungo di `spazio` sta da solo: non si perde testo e non si entra in un ciclo infinito.
    """
    gruppi: list[str] = []
    for pezzo in pezzi:
        if gruppi and len(gruppi[-1]) + len(separatore) + len(pezzo) <= spazio:
            gruppi[-1] += separatore + pezzo
        else:
            gruppi.append(pezzo)
    return gruppi


def dividi_in_frasi(testo: str) -> list[str]:
    """Le frasi di un testo, tagliato con `_FINE_FRASE`."""
    return _FINE_FRASE.split(testo)


def dividi_in_parti(testo: str, spazio: int) -> list[str]:
    """Divide un testo in parti lunghe al massimo `spazio`, tagliando nel punto più "naturale" possibile.

    Prima le frasi; una frase troppo lunga si taglia dopo le virgole; un pezzo ancora troppo lungo tra le
    parole. Una parola più lunga di `spazio` resta intera (unico caso di parte oltre lo spazio).
    """
    pezzi: list[str] = []
    for frase in dividi_in_frasi(testo):
        if len(frase) <= spazio:
            pezzi.append(frase)
            continue
        for pezzo in _DOPO_VIRGOLA.split(frase):
            if len(pezzo) <= spazio:
                pezzi.append(pezzo)
            else:
                pezzi.extend(pezzo.split())
    return raggruppa(pezzi, spazio, " ")


# --- Articoli -----------------------------------------------------------------------------

# Testi che indicano una parte non più in vigore: niente frammento.
_COMMA_ABROGATO = "COMMA ABROGATO"
_LETTERA_ESCLUSA = ("LETTERA SOPPRESSA", "LETTERA ABROGATA")


def _intestazione_articolo(articolo: Articolo) -> str:
    """`"Art. 73 - Informazione, formazione e addestramento"`: apre il testo di ogni frammento."""
    return f"Art. {articolo.numero} - {articolo.rubrica}"


def frammenti_articolo(articolo: Articolo) -> list[Frammento]:
    """I frammenti di un articolo: uno per comma, oppure uno per lettera nei commi con lettere."""
    if articolo.abrogato:
        return []

    intestazione = _intestazione_articolo(articolo)

    def frammento(comma: str | None, testo: str, id_frammento: str, fonte: str) -> Frammento:
        # Metadati comuni a tutti i frammenti dell'articolo; cambiano solo comma, testo, id e fonte.
        # ("id_frammento" e non "id": "id" nasconderebbe la funzione id() di Python.)
        return Frammento(
            id=id_frammento,
            testo=testo,
            titolo=articolo.titolo,
            titolo_nome=articolo.titolo_nome,
            capo=articolo.capo,
            capo_nome=articolo.capo_nome,
            sezione=articolo.sezione,
            sezione_nome=articolo.sezione_nome,
            articolo=articolo.numero,
            articolo_rubrica=articolo.rubrica,
            comma=comma,
            allegato=None,
            fonte=fonte,
            url=_url(articolo.numero),
        )

    risultato: list[Frammento] = []
    for comma in articolo.commi:
        if comma.testo.startswith(_COMMA_ABROGATO):
            continue
        # "4. Il datore di lavoro...": il numero del comma davanti al testo (niente se il comma non ha numero).
        riga_comma = comma.testo if comma.numero is None else f"{comma.numero}. {comma.testo}"

        if not comma.lettere:
            testo = f"{intestazione}\n{riga_comma}"
            # Comma oltre il limite: in parti. Tutte le parti hanno lo stesso spazio, calcolato sul prefisso
            # più lungo ("1. [...] "). Un comma senza numero non si divide: il contratto non ha un formato di
            # `id` per le sue parti, e id duplicati in Qdrant si sovrascriverebbero (oggi non succede).
            if len(testo) > LIMITE_CARATTERI and comma.numero is not None:
                spazio = LIMITE_CARATTERI - len(f"{intestazione}\n{comma.numero}. [...] ")
                parti = dividi_in_parti(comma.testo, spazio)
                # Una parte sola (testo indivisibile): resta un frammento normale, senza "_p1".
                if len(parti) > 1:
                    for k, parte in enumerate(parti, start=1):
                        # "[...]" dice al lettore (e al modello) che il comma comincia prima.
                        segno = "" if k == 1 else "[...] "
                        risultato.append(
                            frammento(
                                comma.numero,
                                f"{intestazione}\n{comma.numero}. {segno}{parte}",
                                _id(articolo.numero, comma.numero, parte=k),
                                _fonte(articolo.numero, comma.numero),  # la fonte cita il comma intero
                            )
                        )
                    continue
            risultato.append(
                frammento(
                    comma.numero,
                    testo,
                    _id(articolo.numero, comma.numero),
                    _fonte(articolo.numero, comma.numero),
                )
            )
            continue

        lettere = [lettera for lettera in comma.lettere if not lettera.testo.startswith(_LETTERA_ESCLUSA)]
        if not lettere:  # tutte soppresse: l'introduzione da sola non serve
            continue

        # Comma senza numero con lettere: un frammento solo con tutte le lettere. Uno per lettera darebbe id
        # tutti "art5" (il contratto non ha un formato per queste lettere). Oggi non succede.
        if comma.numero is None:
            righe_lettere = "\n".join(f"{lettera.numero}) {lettera.testo}" for lettera in lettere)
            risultato.append(
                frammento(
                    None,
                    f"{intestazione}\n{riga_comma}\n{righe_lettere}",
                    _id(articolo.numero, None),
                    _fonte(articolo.numero, None),
                )
            )
            continue

        # Comma con lettere: un frammento per lettera, con l'introduzione del comma ripetuta, così ogni
        # lettera si capisce da sola ("si intende per: ... aa) «formazione»: ...").
        for lettera in lettere:
            testo = f"{intestazione}\n{riga_comma}\n{lettera.numero}) {lettera.testo}"
            risultato.append(
                frammento(
                    comma.numero,
                    testo,
                    _id(articolo.numero, comma.numero, lettera=lettera.numero),
                    _fonte(articolo.numero, comma.numero, lettera=lettera.numero),
                )
            )
    return risultato


# --- Allegati -----------------------------------------------------------------------------


def frammenti_allegato(allegato: Allegato) -> list[Frammento]:
    """I frammenti di un allegato: blocchi di righe consecutive, ognuno entro il limite.

    Gli allegati non hanno commi: elenchi, punti, tabelle disegnate con caratteri. Per questo si divide per
    righe e non per frasi, e una riga non si spezza mai (una riga più lunga del limite resta da sola; oggi
    non succede). Esclusi gli allegati abrogati (XXXIX) e quelli pubblicati solo come immagine.
    """
    if allegato.abrogato or allegato.solo_immagini:
        return []

    if allegato.nome is None:  # 6 allegati con testo non hanno nome
        intestazione = f"Allegato {allegato.numero}"
    else:
        intestazione = f"Allegato {allegato.numero} - {allegato.nome}"

    righe = [riga for riga in allegato.testo.split("\n") if riga.strip()]  # le righe vuote si saltano
    spazio = LIMITE_CARATTERI - len(intestazione + "\n")
    return [
        Frammento(
            id=_id_allegato(allegato.numero, k),
            testo=f"{intestazione}\n{blocco}",
            titolo=None,
            titolo_nome=None,
            capo=None,
            capo_nome=None,
            sezione=None,
            sezione_nome=None,
            articolo=None,
            articolo_rubrica=None,
            comma=None,
            allegato=allegato.numero,
            fonte=_fonte_allegato(allegato.numero),
            url=None,  # Normattiva non ha un indirizzo stabile per il singolo allegato
        )
        for k, blocco in enumerate(raggruppa(righe, spazio, "\n"), start=1)
    ]


# --- Decreto intero -----------------------------------------------------------------------


def crea_frammenti(decreto: Decreto) -> list[Frammento]:
    """Tutti i frammenti del decreto: prima gli articoli, poi gli allegati, nell'ordine del testo.

    Ogni frammento riceve `decreto.versione` (data del testo consolidato).

    Solleva `ValueError` se due frammenti hanno lo stesso `id` (es. due commi senza numero nello stesso
    articolo, oggi non succede): in Qdrant il secondo sovrascriverebbe il primo e si perderebbe testo in
    silenzio. Meglio fermare l'ingestion. (Non è uno strumento dell'agente: la regola "niente eccezioni"
    di CLAUDE.md vale per `cerca_normativa`, non qui.)
    """
    frammenti: list[Frammento] = []
    for articolo in decreto.articoli:
        frammenti.extend(frammenti_articolo(articolo))
    for allegato in decreto.allegati:
        frammenti.extend(frammenti_allegato(allegato))

    conteggi = Counter(f.id for f in frammenti)
    ripetuti = sorted(id_frammento for id_frammento, quanti in conteggi.items() if quanti > 1)
    if ripetuti:
        raise ValueError(f"id di frammento ripetuti (in Qdrant si sovrascriverebbero): {', '.join(ripetuti)}")
    # replace: Frammento è frozen, se ne crea una copia con la versione.
    return [replace(f, versione=decreto.versione) for f in frammenti]


# --- Comando di controllo -----------------------------------------------------------------


def _tipo(frammento: Frammento) -> str:
    """Il tipo di un frammento, per i conteggi del comando."""
    if frammento.allegato is not None:
        return "blocchi di allegato"
    if re.search(r"_p\d+$", frammento.id):
        return "parti di commi lunghi"
    # Un comma intero ha proprio l'id del comma; una lettera ha in più "_{lettera}".
    if frammento.articolo is not None and frammento.id != _id(frammento.articolo, frammento.comma):
        return "lettere"
    return "commi interi"


def main(argv: list[str] | None = None) -> None:
    """Stampa conteggi e frammenti, per controllare a occhio il risultato del chunking.

    Uso: python -m retrieval.ingest.chunk [percorso] [--id art2_c1_aa] [--articolo 29]
    Senza opzioni: conteggi per tipo e `id` dei frammenti oltre il limite. I testi si stampano interi.
    `argv` serve ai test (None = argomenti veri della riga di comando).
    """
    parser = argparse.ArgumentParser(description="Controllo del chunking del D.Lgs. 81/2008.")
    parser.add_argument("percorso", nargs="?", type=Path, default=PERCORSO_PREDEFINITO, help="file XML")
    parser.add_argument("--id", help='frammento da stampare con tutti i campi, es. "art2_c1_aa"')
    parser.add_argument("--articolo", help='articolo di cui stampare i frammenti, es. "29" o "3-bis"')
    argomenti = parser.parse_args(argv)

    frammenti = crea_frammenti(leggi_decreto(argomenti.percorso))

    if argomenti.id is not None:
        scelto = next((f for f in frammenti if f.id == argomenti.id), None)
        if scelto is None:
            print(f"Frammento {argomenti.id} non trovato.")
            return
        for nome, valore in asdict(scelto).items():
            print(f"{nome}: {valore}")
        return

    if argomenti.articolo is not None:
        dell_articolo = [f for f in frammenti if f.articolo == argomenti.articolo]
        if not dell_articolo:
            print(f"Articolo {argomenti.articolo} non trovato.")
            return
        for f in dell_articolo:
            print(f"\n[{f.id}] ({len(f.testo)} caratteri)\n{f.testo}")
        return

    print(f"Frammenti: {len(frammenti)}")
    for tipo, quanti in Counter(_tipo(f) for f in frammenti).items():
        print(f"  {tipo}: {quanti}")
    oltre = [f"{f.id} ({len(f.testo)})" for f in frammenti if len(f.testo) > LIMITE_CARATTERI]
    print(f"Oltre il limite di {LIMITE_CARATTERI} caratteri: {', '.join(oltre) or 'nessuno'}")


if __name__ == "__main__":
    # Accenti leggibili anche quando l'uscita è rediretta su file o in una pipe (su Windows
    # altrimenti si userebbe la codifica di sistema).
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    main()

"""Divisione del D.Lgs. 81/2008 in frammenti da indicizzare ("chunking").

`cerca_normativa` restituisce passaggi del decreto, ognuno con la citazione (`fonte`) che l'agente riporta
all'utente. Questo modulo trasforma il `Decreto` letto da `parse.py` (articoli → commi → lettere, allegati)
nei frammenti con i metadati del contratto (`docs/contratti.md` su `main`, sezione 1), pronti per
`index.py`, che li trasformerà in vettori e li scriverà in Qdrant.

Regole principali (design: `retrieval/docs/2026-12-08-chunk-design.md`):
- un frammento per comma; nei commi con lettere un frammento per lettera, con l'introduzione del comma
  ripetuta (così la citazione arriva alla lettera: "art. 2, comma 1, lettera aa)");
- il testo abrogato o soppresso non diventa un frammento (l'agente lo citerebbe come norma in vigore).

`chunk.py` non legge file: riceve il `Decreto` già letto.
"""

from dataclasses import dataclass

from retrieval.ingest.parse import Articolo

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

    def frammento(comma: str | None, testo: str, id: str, fonte: str) -> Frammento:
        # Metadati comuni a tutti i frammenti dell'articolo; cambiano solo comma, testo, id e fonte.
        return Frammento(
            id=id,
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
            risultato.append(
                frammento(
                    comma.numero,
                    testo,
                    _id(articolo.numero, comma.numero),
                    _fonte(articolo.numero, comma.numero),
                )
            )
            continue

        # Comma con lettere: un frammento per lettera, con l'introduzione del comma ripetuta, così ogni
        # lettera si capisce da sola ("si intende per: ... aa) «formazione»: ...").
        for lettera in comma.lettere:
            if lettera.testo.startswith(_LETTERA_ESCLUSA):
                continue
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

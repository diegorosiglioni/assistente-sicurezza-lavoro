"""Lettura strutturata del D.Lgs. 81/2008 dall'XML Akoma Ntoso di Normattiva.

`leggi_decreto(percorso)` restituisce il decreto come oggetti Python: per ogni articolo il Titolo, il
Capo e la Sezione in cui si trova, la rubrica e i commi (con le lettere separate); più gli Allegati.
Il testo è già pulito (vedi `testo.py`). Ciò che non si riesce a interpretare con certezza non viene
scartato in silenzio: finisce in `Decreto.avvisi`.

Design: retrieval/docs/2026-12-01-parse-design.md.
"""

import re
from dataclasses import dataclass

from retrieval.ingest.testo import nome_leggibile, pulisci_testo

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

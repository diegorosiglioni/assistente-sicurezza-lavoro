"""Dati e funzioni finte per i test di index.py e search.py, senza LM Studio.

L'embedding finto è fatto apposta perché i punteggi si possano calcolare a mano: ogni testo
diventa un vettore di 5 numeri, uno per ciascuna parola di PAROLE_FINTE (1 se il testo la
contiene, 0 se no) più uno 0.1 fisso. Lo 0.1 evita il vettore tutto zero, per il quale la
somiglianza coseno non è definita (si dividerebbe per zero).

Esempio: "formazione sulle attrezzature" → [1, 1, 0, 0, 0.1].
"""

from retrieval.ingest.chunk import Frammento

PAROLE_FINTE = ("formazione", "attrezzature", "rumore", "valori")


def embedding_finto(testi: list[str]) -> list[list[float]]:
    """Stessa firma di calcola_embedding (senza timeout): un vettore di 5 numeri per testo."""
    return [[float(parola in testo.lower()) for parola in PAROLE_FINTE] + [0.1] for testo in testi]


def frammento(id_frammento: str, testo: str, titolo: str | None = None, allegato: str | None = None) -> Frammento:
    """Un Frammento con i soli campi che servono ai test; gli altri a None."""
    return Frammento(
        id=id_frammento, testo=testo, titolo=titolo, titolo_nome=None, capo=None, capo_nome=None,
        sezione=None, sezione_nome=None, articolo=None, articolo_rubrica=None, comma=None,
        allegato=allegato, fonte=f"fonte di {id_frammento}", url=None, versione="2026-04-07",
    )


# Metadati della collezione finta (index.metadati_collezione): modello dell'embedding finto e versione
# dei frammenti finti. search.py li confronta con EMBEDDING_MODEL, che i test impostano a "modello-finto".
METADATI_FINTI: dict[str, str] = {"modello_embedding": "modello-finto", "versione": "2026-04-07"}


# Cinque frammenti: tre articoli (con titolo) e due allegati, per provare i filtri.
FRAMMENTI_FINTI: list[Frammento] = [
    frammento("art37_c1", "formazione dei lavoratori", titolo="I"),           # [1, 0, 0, 0, 0.1]
    frammento("art73_c4", "formazione sulle attrezzature", titolo="III"),     # [1, 1, 0, 0, 0.1]
    frammento("art190_c1", "rumore", titolo="VIII"),                          # [0, 0, 1, 0, 0.1]
    frammento("allVI_p1", "attrezzature di lavoro", allegato="VI"),           # [0, 1, 0, 0, 0.1]
    frammento("allXLIII-ter_p1", "valori limite", allegato="XLIII-ter"),      # [0, 0, 0, 1, 0.1]
]

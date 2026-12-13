"""Riconoscimento deterministico di alcuni tipi di domanda (nessun modello coinvolto).

- `testo_domanda()`: la domanda da usare come query di cerca_normativa (con la precedente se l'ultima è corta);
- `nome_nella_conversazione()`: il dipendente passato a registro_formazione è stato nominato dall'utente?
- `atto_esterno()`: la domanda nomina un atto diverso dal D.Lgs. 81/2008 (accordo Stato-Regioni, codice civile o
  penale, legge o decreto con numero diverso da 81/2008). Nei casi di prova il modello 7B attribuiva a quell'atto il
  testo degli articoli del decreto (caso 4, "accordo Stato-Regioni del 2025"); la risposta la costruisce il codice.
"""

from __future__ import annotations

import re
import unicodedata

FRASE_ATTO_ESTERNO = ("L'atto richiesto non è tra i documenti disponibili: l'assistente copre solo il "
                      "D.Lgs. 81/2008.")
INTRO_PASSAGGI = ("Passaggi del **D.Lgs. 81/2008** sullo stesso tema (testo del decreto, non dell'atto "
                  "richiesto):")
MAX_CARATTERI_ESTRATTO = 200

_ATTI_SENZA_NUMERO = re.compile(
    r"accord[oi]\s+(?:in\s+conferenza\s+)?stato[\s-]*regioni|codice\s+(?:civile|penale)", re.IGNORECASE)

# Legge o decreto con numero: "legge n. 123/2007", "L. 123/2007", "D.Lgs. 106/2009", "decreto ministeriale 388/2003",
# "DPR 177/2011", "decreto legislativo 9 aprile 2008, n. 81" (data facoltativa prima del numero).
_ATTO_NUMERATO = re.compile(
    r"\b(?:legge|l\.|decret[oi](?:\s+(?:legislativ[oi]|legge|ministerial[ei]|del\s+presidente\s+della\s+repubblica))?"
    r"|d\.\s?lgs\.?|dlgs|d\.\s?l\.|d\.\s?m\.|d\.?\s?p\.?\s?r\.?)"
    r"\s*(?:del\s+)?(?:\d{1,2}\s+[a-z]+\s+\d{4},?\s*)?(?:n\.?|numero)?\s*(\d+)(?:\s*/\s*(\d{2,4}))?",
    re.IGNORECASE)


def atto_esterno(domanda: str) -> bool:
    """Vero se la domanda nomina un atto diverso dal D.Lgs. 81/2008."""
    testo = domanda or ""
    if _ATTI_SENZA_NUMERO.search(testo):
        return True
    for m in _ATTO_NUMERATO.finditer(testo):
        numero, anno = m.group(1), m.group(2)
        if numero != "81" or (anno is not None and anno not in ("2008", "08")):
            return True
    return False


def risposta_atto_esterno(passaggi: list[dict]) -> tuple[str, str]:
    """(testo della risposta, elenco delle sole sezioni per il calcolo delle fonti).

    Gli estratti sono testo del decreto: non passano dal controllo delle citazioni, che si fa solo sulle sezioni.
    """
    if not passaggi:
        return FRASE_ATTO_ESTERNO, ""
    righe, sezioni = [FRASE_ATTO_ESTERNO, "", INTRO_PASSAGGI], []
    for p in passaggi:
        sezione = (p.get("fonte") or "").removeprefix("D.Lgs. 81/2008, ")
        estratto = " ".join((p.get("testo") or "").split())
        if len(estratto) > MAX_CARATTERI_ESTRATTO:
            estratto = estratto[:MAX_CARATTERI_ESTRATTO].rsplit(" ", 1)[0] + "…"
        righe.append(f"- **{sezione}**: «{estratto}»")
        sezioni.append(sezione)
    return "\n".join(righe), "\n".join(sezioni)


# --- Domanda per la ricerca ------------------------------------------------------------------------

# Sotto questo numero di parole l'ultimo messaggio è un seguito ("Paolo", "e per i preposti?"): la domanda vera
# è quella precedente più questa.
PAROLE_MINIME_DOMANDA = 4


def testo_domanda(messaggi_utente: list[str]) -> str:
    """Domanda dell'utente da usare come query di cerca_normativa e per riconoscere il tipo di domanda.

    Nella prova del 13/12 con il retrieval vero il modello cercava "carrelli elevatori" e otteneva passaggi poco
    utili (Allegato V); con la domanda intera il retrieval trova l'art. 73, comma 1 e l'Allegato XXI.
    """
    messaggi = [m.strip() for m in messaggi_utente if m and m.strip()]
    if not messaggi:
        return ""
    if len(messaggi[-1].split()) < PAROLE_MINIME_DOMANDA and len(messaggi) > 1:
        return f"{messaggi[-2]} {messaggi[-1]}"
    return messaggi[-1]


# --- Nomi dei dipendenti ---------------------------------------------------------------------------

# Parole che il modello può mettere davanti al nome ("signor Rossi"): non devono comparire nella conversazione.
_PAROLE_DI_CORTESIA = frozenset({"signor", "signora", "signore", "sig", "sigra", "ra", "dott", "dottor", "dottore",
                                 "dottoressa", "ing", "il", "la", "lo", "dipendente", "lavoratore", "lavoratrice"})


def _parole(testo: str) -> list[str]:
    """Parole in minuscolo e senza accenti ("Niccolò" → "niccolo")."""
    testo = unicodedata.normalize("NFKD", (testo or "").casefold())
    testo = "".join(c for c in testo if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", testo)


def nome_nella_conversazione(dipendente: str, messaggi_utente: list[str]) -> bool:
    """Vero se ogni parola del nome (o l'ID, es. "D007") compare in almeno un messaggio dell'utente.

    Nella prova del 13/12 il modello ha chiamato registro_formazione con un nome inventato ("Doe John") per una
    domanda che non parlava di nessun dipendente. Le parole possono stare in messaggi diversi: "Rossi" nella prima
    domanda e "Paolo" nella risposta al chiarimento.
    """
    cercate = [p for p in _parole(dipendente) if p not in _PAROLE_DI_CORTESIA]
    if not cercate:
        return False
    presenti = {p for m in messaggi_utente for p in _parole(m)}
    return all(p in presenti for p in cercate)

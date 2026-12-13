"""Riconoscimento deterministico di alcuni tipi di domanda (nessun modello coinvolto).

- `atto_esterno()`: la domanda nomina un atto diverso dal D.Lgs. 81/2008 (accordo Stato-Regioni, codice civile o
  penale, legge o decreto con numero diverso da 81/2008). Nei casi di prova il modello 7B attribuiva a quell'atto il
  testo degli articoli del decreto (caso 4, "accordo Stato-Regioni del 2025"); la risposta la costruisce il codice.
"""

from __future__ import annotations

import re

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

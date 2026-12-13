"""Controllo delle citazioni nel codice (requisito 5 e regola 6 di CLAUDE.md).

Ogni articolo, comma o allegato citato nella risposta deve comparire nei passaggi restituiti da
`cerca_normativa` durante la stessa richiesta. Da qui si costruisce anche il campo `fonti` di /chat:
`{"documento": "D.Lgs. 81/2008", "sezione": ..., "url": ...}` (contratto, sezione 3).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

DOCUMENTO = "D.Lgs. 81/2008"
_PREFISSO_FONTE = DOCUMENTO + ", "

AVVERTENZA = ("_Le informazioni fornite hanno solo scopo di supporto e non sostituiscono la consulenza "
              "di un professionista della sicurezza sul lavoro._")

_SUFFISSO = r"(?:[\s-]?(?:bis|ter|quater|quinquies|sexies|septies|octies|novies|decies)\b)?"
_NUM = r"\d+" + _SUFFISSO
_LISTA = _NUM + r"(?:\s*(?:,|\be\b|\bed\b)\s*" + _NUM + r")*"
# Commi: anche "3.1" (artt. 18 e 99 sono numerati così; contratto, campo "comma"). Dopo il punto serve una cifra,
# così il punto a fine frase ("comma 3. Il...") non viene preso.
_NUM_COMMA = r"\d+(?:\.\d+)?" + _SUFFISSO
_LISTA_COMMI = _NUM_COMMA + r"(?:\s*(?:,|\be\b|\bed\b)\s*" + _NUM_COMMA + r")*"
_ARTICOLO = r"(?:artt?\.|articol[oi]\b)"
_ROMANO = r"(?:[IVXL]+(?:-(?:bis|ter))?|3[AB])"

_RE_ARTICOLI = re.compile(r"(?i:" + _ARTICOLO + r")\s*(" + _LISTA + ")", re.IGNORECASE)
_RE_COMMI_DOPO = re.compile(r"\s*,?\s*(?:comm[ai]\b|co\.)\s*(" + _LISTA_COMMI + ")", re.IGNORECASE)
_RE_COMMI_PRIMA = re.compile(r"\bcomm[ai]\s*(" + _LISTA_COMMI + r")\s*,?\s*(?:dell['’]\s*|del\s+)" + _ARTICOLO
                             + r"\s*(" + _NUM + ")", re.IGNORECASE)
_RE_ALLEGATI = re.compile(r"\b(?i:allegat[oi])\s+(" + _ROMANO + r"(?:\s*(?:,|\be\b)\s*" + _ROMANO + r")*)\b")
_RE_SEPARATORE = re.compile(r"\s*(?:,|\be\b|\bed\b)\s*", re.IGNORECASE)


@dataclass(frozen=True)
class Citazione:
    articolo: str | None = None
    comma: str | None = None
    allegato: str | None = None

    def __str__(self) -> str:
        if self.allegato:
            return f"Allegato {self.allegato}"
        return f"art. {self.articolo}" + (f", comma {self.comma}" if self.comma else "")


def _norm(numero: str | None) -> str | None:
    """"4 bis" / "4bis" / "4-BIS" → "4-bis"."""
    if numero is None:
        return None
    m = re.fullmatch(r"(\d+)\s*-?\s*([a-z]*)", numero.strip().lower())
    if not m:
        return numero.strip().lower()
    return m.group(1) + (f"-{m.group(2)}" if m.group(2) else "")


def _norm_allegato(valore: str | None) -> str | None:
    if valore is None:
        return None
    base, _, suffisso = valore.strip().partition("-")
    return base.upper() + (f"-{suffisso.lower()}" if suffisso else "")


def _elenco(testo: str) -> list[str]:
    return [p for p in _RE_SEPARATORE.split(testo.strip()) if p]


def estrai_citazioni(testo: str) -> list[Citazione]:
    """Citazioni di articoli, commi e allegati nel testo, nell'ordine in cui compaiono (senza duplicati)."""
    trovate: list[tuple[int, Citazione]] = []
    coperti: list[tuple[int, int]] = []

    # "comma 2 dell'art. 37": il comma viene prima dell'articolo.
    for m in _RE_COMMI_PRIMA.finditer(testo):
        articolo = _norm(m.group(2))
        for comma in _elenco(m.group(1)):
            trovate.append((m.start(), Citazione(articolo=articolo, comma=_norm(comma))))
        coperti.append((m.start(), m.end()))

    # "art. 37, comma 2", "artt. 36 e 37", "articolo 73": il comma (facoltativo) vale per l'ultimo articolo.
    for m in _RE_ARTICOLI.finditer(testo):
        if any(a <= m.start() < b for a, b in coperti):
            continue
        articoli = [_norm(a) for a in _elenco(m.group(1))]
        commi_m = _RE_COMMI_DOPO.match(testo, m.end())
        commi = [_norm(c) for c in _elenco(commi_m.group(1))] if commi_m else []
        for articolo in articoli[:-1]:
            trovate.append((m.start(), Citazione(articolo=articolo)))
        if commi:
            for comma in commi:
                trovate.append((m.start(), Citazione(articolo=articoli[-1], comma=comma)))
        else:
            trovate.append((m.start(), Citazione(articolo=articoli[-1])))

    for m in _RE_ALLEGATI.finditer(testo):
        for allegato in _elenco(m.group(1)):
            trovate.append((m.start(), Citazione(allegato=_norm_allegato(allegato))))

    risultato: list[Citazione] = []
    for _, c in sorted(trovate, key=lambda x: x[0]):
        if c not in risultato:
            risultato.append(c)
    return risultato


def _corrisponde(c: Citazione, passaggio: dict) -> bool:
    if c.allegato:
        return _norm_allegato(passaggio.get("allegato")) == c.allegato
    if _norm(passaggio.get("articolo")) != c.articolo:
        return False
    return c.comma is None or _norm(passaggio.get("comma")) == c.comma


def verifica(testo: str, passaggi: list[dict]) -> tuple[list[dict], list[Citazione]]:
    """Restituisce (fonti per /chat, citazioni NON presenti nei passaggi di cerca_normativa)."""
    fonti: list[dict] = []
    non_verificate: list[Citazione] = []
    for c in estrai_citazioni(testo):
        corrispondenti = [p for p in passaggi if _corrisponde(c, p)]
        if not corrispondenti:
            non_verificate.append(c)
        for p in corrispondenti:
            fonte = p.get("fonte") or ""
            sezione = fonte[len(_PREFISSO_FONTE):] if fonte.startswith(_PREFISSO_FONTE) else fonte
            if sezione and all(f["sezione"] != sezione for f in fonti):
                fonti.append({"documento": DOCUMENTO, "sezione": sezione, "url": p.get("url")})
    return fonti, non_verificate


def nota_citazioni_non_verificate(non_verificate: list[Citazione]) -> str:
    elenco = ", ".join(str(c) for c in non_verificate)
    return (f"⚠️ **Attenzione:** questi riferimenti non compaiono nei passaggi del D.Lgs. 81/2008 recuperati "
            f"per questa domanda e non sono stati verificati: {elenco}.")


def con_avvertenza(testo: str) -> str:
    """Aggiunge sempre, una sola volta, l'avvertenza sul professionista."""
    testo = (testo or "").rstrip()
    if AVVERTENZA in testo:
        return testo
    return f"{testo}\n\n---\n{AVVERTENZA}" if testo else AVVERTENZA

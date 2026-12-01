"""Pulizia del testo del D.Lgs. 81/2008 letto dall'XML di Normattiva.

Solo funzioni su stringhe (niente XML), così si testano in una riga. Le usa `parse.py`.

Cosa c'è da pulire nel testo di Normattiva:
- `((` e `))` racchiudono le parti modificate da leggi successive: sono marcatori, non testo;
- `((15))` è un rinvio a una nota: va tolto del tutto, numero compreso;
- `---- AGGIORNAMENTO (6) ...` è una nota redazionale messa in fondo: va tolta fino alla fine;
- le lettere accentate sono scritte con l'apostrofo (`e'`, `attivita'`, `perche'`): le convertiamo
  in accenti veri, più vicini alle domande degli utenti e più leggibili nelle fonti mostrate.
"""

import re

# Nota redazionale: riga di trattini + "AGGIORNAMENTO (n)" + testo della nota, sempre in fondo.
# Senza trattini e numero (es. "MODULO DI AGGIORNAMENTO") è testo vero e non si tocca.
# re.DOTALL: il "." prende anche gli a capo, così si taglia fino alla fine del testo.
_NOTA_AGGIORNAMENTO = re.compile(r"-{3,}\s*AGGIORNAMENTO\s*\(\d+\).*", re.DOTALL)

# Rinvio a nota, es. "((15))". Va tolto PRIMA dei marcatori, altrimenti resterebbe "15".
_RINVIO_NOTA = re.compile(r"\(\(\d+\)\)")

# Marcatori di modifica.
_MARCATORE = re.compile(r"\(\(|\)\)")

# Parola che finisce con vocale + apostrofo, con l'apostrofo NON seguito da una lettera
# (così "dell'uso" resta com'è: lì l'apostrofo è un'elisione).
# Inizio della parola: non preceduto da una lettera (altrimenti si partirebbe a metà parola),
# né da un apostrofo di apertura come in "'raccomandato'" (virgoletta, non accento).
# Un apostrofo di elisione prima della parola invece va bene: "c'e'" -> "c'è", "l'unita'" -> "l'unità".
#   (?<=\w')      preceduto da lettera + apostrofo (elisione)   oppure
#   (?<![\w'])    non preceduto né da lettera né da apostrofo
# Gruppo 1: la parola senza l'ultima vocale; gruppo 2: l'ultima vocale.
_ACCENTO = re.compile(r"(?:(?<=\w')|(?<![\w']))(\w*?)([aeiouAEIOU])'(?![A-Za-z])")

# Parole con vocale + apostrofo da NON convertire: "po'" è corretto così;
# "gru'", "autogru'" e "occorrere'" sono refusi dell'originale, lasciati come sono.
_SENZA_ACCENTO = {"po", "gru", "autogru", "occorrere"}

_ACCENTO_GRAVE = {"a": "à", "e": "è", "i": "ì", "o": "ò", "u": "ù"}


def _metti_accento(corrispondenza: re.Match[str]) -> str:
    """Sostituisce una parola trovata da _ACCENTO con la sua forma accentata."""
    parola, vocale = corrispondenza.group(1), corrispondenza.group(2)
    intera = (parola + vocale).lower()
    if intera in _SENZA_ACCENTO:
        return corrispondenza.group(0)  # invariata, apostrofo compreso
    # Accento acuto solo per -ché (perché, nonché, affinché...), né, sé; altrimenti grave.
    if intera.endswith("che") or intera in {"ne", "se"}:
        accentata = "é"
    else:
        accentata = _ACCENTO_GRAVE[vocale.lower()]
    if vocale.isupper():  # "E'" -> "È", "ATTIVITA'" -> "ATTIVITÀ"
        accentata = accentata.upper()
    return parola + accentata


def converti_accenti(testo: str) -> str:
    """Converte gli apostrofi usati come accenti in lettere accentate ("e'" -> "è")."""
    return _ACCENTO.sub(_metti_accento, testo)


def pulisci_testo(testo: str, a_capo: bool = False) -> str:
    """Toglie marcatori, rinvii e note, converte gli accenti e compatta gli spazi.

    Con `a_capo=True` (usato per gli allegati) gli a capo restano, perché separano i punti:
    ogni riga viene compattata e le righe vuote eliminate.
    """
    testo = _NOTA_AGGIORNAMENTO.sub("", testo)
    testo = _RINVIO_NOTA.sub("", testo)
    testo = _MARCATORE.sub("", testo)
    testo = converti_accenti(testo)
    if a_capo:
        righe = (" ".join(riga.split()) for riga in testo.splitlines())
        testo = "\n".join(riga for riga in righe if riga)
    else:
        testo = " ".join(testo.split())  # split() senza argomenti divide su ogni spazio bianco
    return testo.strip()


def nome_leggibile(nome: str) -> str:
    """Nomi scritti tutti in maiuscolo -> prima lettera maiuscola, resto minuscolo.

    "PRINCIPI COMUNI" -> "Principi comuni". I nomi già misti restano come sono.
    """
    tutto_maiuscolo = any(c.isalpha() for c in nome) and nome == nome.upper()
    if tutto_maiuscolo:
        return nome[:1].upper() + nome[1:].lower()
    return nome

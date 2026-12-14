"""Pulizia del testo del D.Lgs. 81/2008 letto dall'XML di Normattiva.

Solo funzioni su stringhe (niente XML), così si testano in una riga. Le usa `parse.py`.

Cosa c'è da pulire nel testo di Normattiva:
- `((` e `))` racchiudono le parti modificate da leggi successive: sono marcatori, non testo;
- `((15))` è un rinvio a una nota se la nota 15 esiste (va tolto del tutto, numero compreso),
  altrimenti è un valore modificato da tenere: art. 138 c.2 "non superiore a ((20)) centimetri";
- `---- AGGIORNAMENTO (6) ...` è una nota redazionale messa in fondo: va tolta fino alla fine;
- le lettere accentate sono scritte con l'apostrofo (`e'`, `attivita'`, `perche'`): le convertiamo
  in accenti veri, più vicini alle domande degli utenti e più leggibili nelle fonti mostrate.
"""

import re

# Nota redazionale: riga di trattini + "AGGIORNAMENTO (n)" + testo della nota, sempre in fondo.
# Senza trattini e numero (es. "MODULO DI AGGIORNAMENTO") è testo vero e non si tocca.
# re.DOTALL: il "." prende anche gli a capo, così si taglia fino alla fine del testo.
_NOTA_AGGIORNAMENTO = re.compile(r"-{3,}\s*AGGIORNAMENTO\s*\(\d+\).*", re.DOTALL)

# Stessa intestazione, senza il ".*" finale: trova il numero di OGNI nota (gruppo 1).
# Sul file vero tutte le 51 note "AGGIORNAMENTO (N)" sono precedute dai trattini (verificato il 2026-12-01).
_NUMERO_NOTA = re.compile(r"-{3,}\s*AGGIORNAMENTO\s*\((\d+)\)")

# Numero tra doppie parentesi, es. "((15))". Può essere due cose diverse:
# - un rinvio alla nota "AGGIORNAMENTO (15)": va tolto del tutto, numero compreso;
# - un valore modificato da una legge successiva, es. art. 138 c.2 "non superiore a ((20)) centimetri"
#   o la tabella dell'Allegato I-bis: va tenuto ("20").
# Si distinguono solo guardando se la nota esiste (parametro `note` di pulisci_testo).
# Limite: un valore uguale al numero di una nota dello stesso elemento verrebbe tolto (sul file vero
# non succede, verificato il 2026-12-01); i valori tenuti finiscono negli avvisi (valori_modificati).
# Va trattato PRIMA dei marcatori, altrimenti resterebbe "15" anche per i rinvii.
_NUMERO_TRA_DOPPIE = re.compile(r"\(\((\d+)\)\)")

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


def numeri_note(testo: str) -> frozenset[str]:
    """Numeri delle note "AGGIORNAMENTO (N)" presenti nel testo grezzo di un articolo o allegato.

    Serve a pulisci_testo per distinguere un rinvio "((15))" (la nota 15 esiste) da un valore "((20))".
    Va chiamata sul testo dell'elemento INTERO: negli articoli le note stanno fuori dai commi.
    """
    return frozenset(_NUMERO_NOTA.findall(testo))


def valori_modificati(testo: str, note: frozenset[str]) -> list[str]:
    """Numeri "((N))" del testo che NON sono rinvii (manca la nota N): pulisci_testo li tiene come valori.

    È una deduzione (vedi _NUMERO_TRA_DOPPIE), per questo parse.py li mette negli avvisi.
    """
    return [numero for numero in _NUMERO_TRA_DOPPIE.findall(testo) if numero not in note]


def pulisci_testo(testo: str, a_capo: bool = False, note: frozenset[str] = frozenset()) -> str:
    """Toglie marcatori, rinvii e note, converte gli accenti e compatta gli spazi.

    Con `a_capo=True` (usato per gli allegati) gli a capo restano, perché separano i punti:
    ogni riga viene compattata e le righe vuote eliminate.

    `note` sono i numeri delle note "AGGIORNAMENTO (N)" dell'articolo o allegato da cui viene il testo:
    "((N))" si toglie come rinvio solo se N è tra queste; altrimenti è un valore e resta "N".
    """

    def rinvio_o_valore(corrispondenza: re.Match[str]) -> str:
        if corrispondenza.group(1) in note:
            return ""  # rinvio a una nota che esiste: via
        return corrispondenza.group(0)  # valore: restano "((20))", le parentesi le toglie _MARCATORE

    testo = _NOTA_AGGIORNAMENTO.sub("", testo)
    testo = _NUMERO_TRA_DOPPIE.sub(rinvio_o_valore, testo)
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

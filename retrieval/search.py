"""Strumento di ricerca ``cerca_normativa`` sul D.Lgs. 81/2008.

Contratto: ``docs/contratti.md``, sezione 1. Il server MCP (Federica) importa questa funzione con
``from retrieval.search import cerca_normativa`` e la espone all'agente senza cambiarne il formato.

QUESTA È LA VERSIONE MOCK (provvisoria). Il file contiene due tipi di parti:

- parti VERE, che resteranno nella versione definitiva: valori validi dei filtri, controllo dei
  parametri, soglia di punteggio, costruzione della risposta nel formato del contratto;
- parti FINTE, che verranno sostituite da embedding + Qdrant: un piccolo corpus di commi scritto nel
  codice e un punteggio calcolato contando le parole in comune tra domanda e testo.
"""

# --- Valori validi dei filtri (parte VERA) -------------------------------------------------
# Ricavati dal testo vigente scaricato da Normattiva (data/raw/dlgs81_2008_akn.xml, vigenza
# 2026-11-30) e riportati nel contratto. Scritti per esteso, nell'ordine del decreto: forme come
# "X-bis" o "3A" non si possono generare con una semplice funzione per i numeri romani.

TITOLI_VALIDI: list[str] = [
    "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "X-bis", "XI", "XII", "XIII",
]

ALLEGATI_VALIDI: list[str] = [
    "I", "I-bis", "II", "3A", "3B",  # l'allegato III vigente è diviso in 3A e 3B
    "IV", "V", "VI", "VII", "VIII", "IX", "X",
    "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX",
    "XXI", "XXII", "XXIII", "XXIV", "XXV", "XXVI", "XXVII", "XXVIII", "XXIX", "XXX",
    "XXXI", "XXXII", "XXXIII", "XXXIV", "XXXV", "XXXVI", "XXXVII", "XXXVIII", "XXXIX", "XL",
    "XLI", "XLII", "XLIII", "XLIII-bis", "XLIII-ter", "XLIV", "XLV", "XLVI", "XLVII", "XLVIII",
    "XLIX", "L", "LI",
]

"""Riconoscimento deterministico di alcuni tipi di domanda (nessun modello coinvolto).

- `testo_domanda()`: la domanda da usare come query di cerca_normativa (con la precedente se l'ultima è corta);
- `nome_nella_conversazione()`: il dipendente passato a registro_formazione è stato nominato dall'utente?
- `candidato_scelto()`: la risposta dell'utente sceglie uno dei candidati dell'elenco scritto dal codice?
- `data_nella_conversazione()`: la data passata a calcola_scadenza è stata scritta dall'utente?
- `riferimenti_senza_strumento()`: codici di errore e nomi di strumenti scritti nella risposta senza che lo
  strumento sia stato chiamato in questa richiesta;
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



# --- Codici e strumenti nominati senza chiamata -------------------------------------------------------

# Codici di errore di ciascuno strumento (contratto, mcp_server, retrieval e blocchi dell'agente). Prova del 14/12:
# a «Chi è Anna Verdi?» il 7B ha risposto "DIPENDENTE_INESISTENTE" senza chiamare registro_formazione (il codice
# lo prendeva dalla regola 5 del prompt), e a «Anna Verdi è in regola?» ha scritto "Chiama registro_formazione…"
# nel testo invece di chiamarlo.
CODICI_PER_STRUMENTO: dict[str, frozenset[str]] = {
    "registro_formazione": frozenset({"DIPENDENTE_INESISTENTE", "NOME_AMBIGUO", "REGISTRO_NON_DISPONIBILE",
                                      "DIPENDENTE_NON_INDICATO"}),
    "calcola_scadenza": frozenset({"DATA_NON_VALIDA", "ARGOMENTI_NON_VALIDI", "DATA_CORSO_NON_INDICATA"}),
    "cerca_normativa": frozenset({"NESSUN_RISULTATO", "SERVIZIO_NON_DISPONIBILE", "FILTRO_NON_VALIDO",
                                  "PARAMETRI_NON_VALIDI", "RICERCA_NON_NECESSARIA"}),
}
# Un codice in MAIUSCOLO con trattino basso ("NOME_AMBIGUO"). Quelli non in tabella (CHIAMATA_NON_VALIDA,
# STRUMENTO_SCONOSCIUTO…) possono venire da qualsiasi strumento: basta che ne sia stato chiamato uno.
_CODICE = re.compile(r"\b[A-Z]{2,}(?:_[A-Z]+)+\b")


def riferimenti_senza_strumento(testo: str, strumenti: set[str], chiamati: set[str]) -> dict[str, str | None]:
    """Codici e nomi di strumenti nel testo senza la chiamata dello strumento in questa richiesta.

    `strumenti`: nomi degli strumenti disponibili; `chiamati`: quelli chiamati in questa richiesta (anche se
    bloccati dal codice o forzati). Restituisce {riferimento: strumento che andava chiamato, oppure None se ne
    bastava uno qualsiasi}.
    """
    testo = testo or ""
    trovati: dict[str, str | None] = {}
    for m in _CODICE.finditer(testo):
        codice = m.group()
        strumento = next((s for s, codici in CODICI_PER_STRUMENTO.items() if codice in codici), None)
        mancante = (strumento not in chiamati) if strumento else not chiamati
        if mancante:
            trovati.setdefault(codice, strumento)
    for nome in sorted(strumenti):
        if nome not in chiamati and re.search(rf"\b{re.escape(nome)}\b", testo):
            trovati.setdefault(nome, nome)
    return trovati



# --- Date scritte dall'utente ------------------------------------------------------------------------

_MESI = {m: i for i, m in enumerate(["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
                                     "agosto", "settembre", "ottobre", "novembre", "dicembre"], start=1)}
_DATA_ISO = re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b")
_DATA_NUMERICA = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b")                # 15/03/2021, 15.3.2021
_DATA_A_PAROLE = re.compile(r"\b(\d{1,2})\s+(" + "|".join(_MESI) + r")\s+(\d{4})\b")  # 15 marzo 2021


def _date_nel_testo(testo: str) -> set[tuple[int, int, int]]:
    """Date del testo come (anno, mese, giorno), nei formati ISO, numerico italiano e a parole."""
    testo = (testo or "").casefold()
    date = {(int(a), int(m), int(g)) for a, m, g in _DATA_ISO.findall(testo)}
    date |= {(int(a), int(m), int(g)) for g, m, a in _DATA_NUMERICA.findall(testo)}
    date |= {(int(a), _MESI[m], int(g)) for g, m, a in _DATA_A_PAROLE.findall(testo)}
    return date


def data_nella_conversazione(data_corso: str, messaggi_utente: list[str]) -> bool:
    """Vero se la data passata a calcola_scadenza compare in un messaggio dell'utente (in qualsiasi formato).

    Caso 6.2 del 14/12: dopo «Paolo» il modello non ha consultato il registro e ha chiamato calcola_scadenza con
    una data inventata (2023-11-15, il corso vero è del 2023-08-05), rispondendo "scaduto". Le scadenze dei corsi
    del registro le calcola già il codice: al modello calcola_scadenza serve solo per date scritte dall'utente.
    """
    cercate = _date_nel_testo(str(data_corso))
    if not cercate:
        return False
    presenti = set().union(*(_date_nel_testo(m) for m in messaggi_utente)) if messaggi_utente else set()
    return cercate <= presenti



# --- Risposta a un chiarimento sul nome ---------------------------------------------------------------

# Elenco scritto dal codice dopo NOME_AMBIGUO (agent/strumenti.py, elenco_candidati): formato fisso, con l'ID.
MARCATORE_ELENCO = "(elenco del sistema):"
_RIGA_CANDIDATO = re.compile(r"^- (.+?) \((D\d+), [^)\n]*\)\s*$", re.MULTILINE)


def candidato_scelto(messaggio_assistente: str, risposta_utente: str) -> str | None:
    """Nome completo del candidato scelto, se la risposta dell'utente ne indica esattamente uno.

    Caso 6.2 del 14/12: dopo l'elenco «Luca Rossi (D002…) / Paolo Rossi (D003…)» e la risposta «Paolo», il 7B a
    volte non consultava il registro e inventava la data del corso. Si usa solo l'elenco scritto dal codice nel
    messaggio precedente dell'assistente, mai il testo libero del modello. La risposta deve contenere solo parole del
    nome, del cognome o l'ID di un candidato (parole di cortesia escluse): «Paolo», «D003», «Paolo Rossi». Con zero
    o più candidati («Rossi», «il secondo», una domanda nuova) restituisce None e il flusso resta quello normale.
    """
    testo = messaggio_assistente or ""
    if MARCATORE_ELENCO not in testo:
        return None
    elenco = testo[testo.index(MARCATORE_ELENCO):]
    parole = {p for p in _parole(risposta_utente) if p not in _PAROLE_DI_CORTESIA}
    if not parole:
        return None
    scelti = []
    for nome, identificativo in _RIGA_CANDIDATO.findall(elenco):
        if parole <= set(_parole(nome)) | set(_parole(identificativo)) and nome not in scelti:
            scelti.append(nome)
    return scelti[0] if len(scelti) == 1 else None

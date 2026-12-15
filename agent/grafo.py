"""Grafo dell'agente (LangGraph): alterna il modello e gli strumenti MCP, poi verifica le citazioni.

  domanda su un atto diverso dal D.Lgs. 81/2008 ──► atto_esterno (cerca_normativa + risposta del codice) ──► fine

        ┌────────────┐  tool call   ┌─────────────┐
 ──►    │  modello   │ ───────────► │  strumenti  │
        └────────────┘ ◄─────────── └─────────────┘
              │ risposta finale
              ▼
        ┌────────────┐  citazioni non verificate (una sola correzione, se c'è tempo)
        │  verifica  │ ──────────────────────────────────────────────► modello
        └────────────┘
              │
              ▼ fine

Limiti (tutti da variabili d'ambiente): AGENT_MAX_ITERAZIONI chiamate al modello, LLM_TIMEOUT_SECONDI per
ogni chiamata, AGENT_SCADENZA_SECONDI per l'intera richiesta. Gli errori gestiti diventano il campo
`errore` della risposta di /chat (contratto, sezione 3).
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import date
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from agent import citazioni, domande, prompt
from agent.config import Impostazioni
from agent.errori import (ERRORE_INTERNO, ITERAZIONI_ESAURITE, MODELLO_NON_DISPONIBILE, TEMPO_ESAURITO,
                          ErroreAgente)
from agent.modello import Modello
from agent.strumenti import (Strumenti, argomenti_scadenza_vuoti, elenco_candidati, esito, per_il_modello,
                             tabella_registro)

log = logging.getLogger("agent")

# Cronologia passata al modello: ultimi messaggi della conversazione, entro un limite di caratteri,
# per restare nel contesto di 8192 token insieme a istruzioni, strumenti e risultati.
MAX_MESSAGGI_STORIA = 8
MAX_CARATTERI_STORIA = 6000
# Una correzione delle citazioni si tenta solo se resta almeno questo tempo (una chiamata lenta dura ~30 s).
MARGINE_CORREZIONE_SECONDI = 45
# Chiamata a registro_formazione fatta dal codice dopo la risposta a un chiarimento sul nome (caso 6.2).
ID_CHIARIMENTO = "chiarimento_nome"

# Domande sulla norma riconosciute dal codice (parole tipiche di una domanda di normativa). Se il modello risponde
# a una di queste senza aver chiamato cerca_normativa, la ricerca la fa il codice (vedi `nodo_modello`).
PAROLE_NORMATIVA = re.compile(
    r"\b(norm[ae]|normativ\w*|obblig\w*|prev(?:ede|edono|ist[oaie])|decret\w*|d\.\s?lgs|articol[oi]|art\.|"
    r"legg[ei]|accord[oi]|prescri\w*|sanzion\w*|requisit\w*|allegat[oi])", re.IGNORECASE)
MAX_CARATTERI_RICERCA_FORZATA = 300

# Domande combinate (un dipendente e la norma, caso 3): misure del 13/12 con il retrieval vero su 5 domande
# (carrello, PLE, preposto, DPI, gru). Con la domanda intera la parte sul dipendente ("Bianchi può continuare a
# usare il carrello?") porta in cima l'Allegato V; con la sola frase normativa e k=5 l'art. 73 entra nei risultati
# per carrello (4 passaggi pertinenti su 5) e PLE (3 su 5), senza peggiorare preposto, DPI e gru.
K_DOMANDE_COMBINATE = 5
_FINE_FRASE = re.compile(r"(?<=[?.!:;])\s+")


def domanda_di_normativa(testo: str) -> bool:
    return bool(PAROLE_NORMATIVA.search(testo or ""))


def parte_normativa(testo: str) -> str:
    """Solo le frasi con parole di normativa ("Bianchi può usare il carrello? Cosa prevede la norma per questa
    attrezzatura?" → "Cosa prevede la norma per questa attrezzatura?"). Se nessuna o tutte: il testo intero."""
    frasi = [f.strip() for f in _FINE_FRASE.split(testo or "") if f.strip()]
    normative = [f for f in frasi if domanda_di_normativa(f)]
    return " ".join(normative) if normative else (testo or "")


class Stato(TypedDict, total=False):
    messaggi: list[dict]          # cronologia nel formato OpenAI (system, user, assistant, tool)
    chiamate: list[dict]          # tool call dell'ultima risposta del modello
    testo: str | None             # testo dell'ultima risposta del modello
    registro: list[dict]          # strumenti invocati, per il campo "strumenti" di /chat
    passaggi: list[dict]          # passaggi restituiti da cerca_normativa in questa richiesta
    domanda: str                  # ultimo messaggio dell'utente (per la ricerca forzata)
    ricerca_forzata: bool         # il codice ha già chiamato cerca_normativa al posto del modello
    ambigui: list[dict]           # NOME_AMBIGUO ricevuti: {"richiesta", "candidati"}
    messaggi_utente: list[str]    # tutti i messaggi dell'utente della conversazione (per i controlli deterministici)
    assistente_precedente: str    # ultimo messaggio dell'assistente prima della domanda (elenco dei candidati)
    schede: list[dict]            # dipendenti trovati da registro_formazione, con le scadenze calcolate
    iterazioni: int               # chiamate al modello fatte
    correzioni: int               # correzioni delle citazioni chieste al modello
    correzioni_strumenti: int     # nuovi giri chiesti per codici/strumenti scritti senza chiamata
    da_correggere: bool
    risposta: str
    fonti: list[dict]
    durate_modello_ms: list[int]  # per le misure dei tempi (Task 4)


def prepara_messaggi(messaggi_chat: list[dict], oggi: date) -> list[dict]:
    """Converte i messaggi di /chat nel formato OpenAI e tiene solo la parte recente della cronologia."""
    ruoli = {"utente": "user", "assistente": "assistant"}
    convertiti = [{"role": ruoli[m["ruolo"]], "content": m["contenuto"]} for m in messaggi_chat]
    tenuti: list[dict] = []
    caratteri = 0
    for m in reversed(convertiti[-MAX_MESSAGGI_STORIA:]):
        caratteri += len(m["content"])
        if tenuti and caratteri > MAX_CARATTERI_STORIA:
            break  # l'ultimo messaggio dell'utente si tiene sempre
        tenuti.insert(0, m)
    while tenuti and tenuti[0]["role"] != "user":
        tenuti.pop(0)  # la cronologia deve iniziare da un messaggio dell'utente
    return [{"role": "system", "content": prompt.istruzioni(oggi)}, *tenuti]


def costruisci_grafo(modello: Modello, strumenti: Strumenti, definizioni: list[dict], imp: Impostazioni,
                     scadenza: float) -> Any:
    """`scadenza`: istante (time.monotonic) entro cui la richiesta deve finire."""
    nomi_validi = {d["function"]["name"] for d in definizioni}

    def tempo_residuo() -> float:
        residuo = scadenza - time.monotonic()
        if residuo <= 0:
            raise ErroreAgente(TEMPO_ESAURITO, f"Superato il tempo massimo di {imp.scadenza_secondi:.0f} secondi "
                                               "per la richiesta.")
        return residuo

    async def nodo_modello(stato: Stato) -> Stato:
        iterazioni = stato.get("iterazioni", 0)
        if iterazioni >= imp.max_iterazioni:
            raise ErroreAgente(ITERAZIONI_ESAURITE, f"Raggiunto il limite di {imp.max_iterazioni} chiamate al "
                                                    "modello senza una risposta finale.")
        residuo = tempo_residuo()
        limite = min(imp.llm_timeout_secondi, residuo)
        try:
            r = await modello.completa(stato["messaggi"], definizioni, timeout=limite)
        except ErroreAgente as e:
            # Se il modello è andato in timeout perché era finito il tempo complessivo, l'errore è TEMPO_ESAURITO.
            if e.codice == MODELLO_NON_DISPONIBILE and limite < imp.llm_timeout_secondi \
                    and time.monotonic() >= scadenza - 1:
                raise ErroreAgente(TEMPO_ESAURITO, f"Superato il tempo massimo di {imp.scadenza_secondi:.0f} "
                                                   "secondi per la richiesta.") from None
            raise
        log.info("chiamata al modello n. %d: %d ms, %d tool call", iterazioni + 1, r.durata_ms, len(r.chiamate))
        domanda = stato.get("domanda") or domanda_corrente(stato)
        chiamate = [{"id": c.id, "nome": c.nome, "argomenti_grezzi": c.argomenti_grezzi} for c in r.chiamate]
        messaggio, testo, forzata = r.come_messaggio(), r.testo, False
        if serve_ricerca_forzata(stato, chiamate, domanda):
            # Ricerca forzata: nei casi di prova il modello 7B, davanti a domande su atti diversi dal decreto
            # (es. "accordo Stato-Regioni 2025"), rispondeva senza cercare nonostante la regola 1 del prompt
            # (3 giri di correzione del prompt senza risultato). La risposta senza ricerca si scarta: il codice
            # chiama cerca_normativa con la domanda dell'utente e il modello risponde sui risultati.
            log.info("domanda di normativa senza ricerca: cerca_normativa chiamata dal codice")
            argomenti = {"query": domanda[:MAX_CARATTERI_RICERCA_FORZATA], "k": 3}
            chiamate = [{"id": f"ricerca_forzata_{iterazioni + 1}", "nome": "cerca_normativa",
                         "argomenti_grezzi": json.dumps(argomenti, ensure_ascii=False)}]
            messaggio = {"role": "assistant", "content": "", "tool_calls": [
                {"id": c["id"], "type": "function", "function": {"name": c["nome"], "arguments": c["argomenti_grezzi"]}}
                for c in chiamate]}
            testo, forzata = None, True
        return {
            "messaggi": [*stato["messaggi"], messaggio],
            "chiamate": chiamate,
            "testo": testo,
            "domanda": domanda,
            "ricerca_forzata": stato.get("ricerca_forzata", False) or forzata,
            "iterazioni": iterazioni + 1,
            "durate_modello_ms": [*stato.get("durate_modello_ms", []), r.durata_ms],
        }

    def serve_ricerca_forzata(stato: Stato, chiamate: list[dict], domanda: str) -> bool:
        """Vero se il modello dà la risposta finale a una domanda di normativa senza aver mai cercato."""
        return (not chiamate and "cerca_normativa" in nomi_validi and not stato.get("ricerca_forzata")
                and not stato.get("correzioni")
                and all(s["nome"] != "cerca_normativa" for s in stato.get("registro", []))
                and domanda_di_normativa(domanda)
                and stato.get("iterazioni", 0) + 1 < imp.max_iterazioni
                and scadenza - time.monotonic() > MARGINE_CORREZIONE_SECONDI)

    async def aggiungi_scadenze(risultato: dict, registro: list[dict]) -> dict:
        """Calcola nel codice, con calcola_scadenza via MCP, la scadenza di ogni corso con validità.

        Le misure reali hanno mostrato che il modello, pur istruito, a volte salta calcola_scadenza e
        "calcola" a mente (sbagliando). Così il calcolo è sempre deterministico e si risparmia anche una
        chiamata al modello. Le chiamate compaiono nel registro degli strumenti come le altre.
        """
        if "calcola_scadenza" not in nomi_validi:
            return risultato
        dipendente = dict(risultato["dipendente"])
        corsi = []
        for corso in dipendente["corsi"]:
            corso = dict(corso)
            if corso.get("validita_anni") is not None:
                argomenti = {"data_corso": corso["data_svolgimento"], "validita_anni": corso["validita_anni"]}
                inizio = time.monotonic()
                calcolo = await strumenti.chiama("calcola_scadenza", argomenti, timeout=tempo_residuo())
                registro.append({"nome": "calcola_scadenza", "argomenti": argomenti,
                                 "esito": esito("calcola_scadenza", calcolo),
                                 "durata_ms": int((time.monotonic() - inizio) * 1000)})
                corso["scadenza"] = calcolo if calcolo.get("errore") else {
                    k: calcolo.get(k) for k in ("data_scadenza", "stato", "giorni_residui")}
            corsi.append(corso)
        dipendente["corsi"] = corsi
        return {**risultato, "dipendente": dipendente}

    def domanda_corrente(stato: Stato) -> str:
        """Domanda dell'utente (con la precedente se l'ultima è un seguito corto)."""
        utente = stato.get("messaggi_utente") or [m["content"] for m in stato["messaggi"] if m["role"] == "user"][-1:]
        return domande.testo_domanda(utente)

    def dipendente_in_gioco(stato: Stato, registro: list[dict]) -> bool:
        """registro_formazione chiamato in questa richiesta, prima o nella stessa risposta del modello."""
        return any(x["nome"] == "registro_formazione" for x in registro) \
            or any(c["nome"] == "registro_formazione" for c in stato.get("chiamate", []))

    def ricerca_non_pertinente(stato: Stato, domanda: str, registro: list[dict]) -> bool:
        """Domanda solo sul registro (caso 6.2): nessuna parola di normativa e la richiesta riguarda un dipendente."""
        return dipendente_in_gioco(stato, registro) and not domanda_di_normativa(domanda)

    async def nodo_strumenti(stato: Stato) -> Stato:
        messaggi = list(stato["messaggi"])
        domanda = domanda_corrente(stato)
        messaggi_utente = stato.get("messaggi_utente") or [domanda]
        registro = list(stato.get("registro", []))
        passaggi = list(stato.get("passaggi", []))
        schede = list(stato.get("schede", []))
        ambigui = list(stato.get("ambigui", []))
        for c in stato["chiamate"]:
            inizio = time.monotonic()
            try:
                argomenti = json.loads(c["argomenti_grezzi"] or "{}")
                if not isinstance(argomenti, dict):
                    raise ValueError
            except ValueError:
                argomenti = {"_testo": c["argomenti_grezzi"]}
                risultato = {"errore": {"codice": "ARGOMENTI_NON_VALIDI",
                                        "messaggio": "Gli argomenti non sono un oggetto JSON valido."}}
            else:
                if c["nome"] not in nomi_validi:
                    risultato = {"errore": {"codice": "STRUMENTO_SCONOSCIUTO",
                                            "messaggio": f"Lo strumento {c['nome']} non esiste. "
                                                         f"Strumenti disponibili: {', '.join(sorted(nomi_validi))}."}}
                elif c["id"] != ID_CHIARIMENTO and (bloccata := motivo_blocco(
                        stato, c["nome"], argomenti, domanda, messaggi_utente, registro)):
                    # Chiamata bloccata dal codice: non parte e non compare tra gli strumenti invocati;
                    # il modello riceve l'errore con l'indicazione di cosa fare.
                    log.info("%s bloccata (%s): %s", c["nome"], bloccata["codice"], argomenti)
                    messaggi.append({"role": "tool", "tool_call_id": c["id"],
                                     "content": per_il_modello(c["nome"], {"errore": bloccata})})
                    continue
                else:
                    if c["nome"] == "cerca_normativa" and domanda:
                        # (a) La query è la domanda dell'utente; i filtri e k scelti dal modello restano.
                        # Domanda combinata (dipendente + norma, caso 3): solo la parte normativa e k=5.
                        query, k = domanda, argomenti.get("k")
                        if dipendente_in_gioco(stato, registro) and domanda_di_normativa(domanda):
                            query, k = parte_normativa(domanda), K_DOMANDE_COMBINATE
                        query = query[:MAX_CARATTERI_RICERCA_FORZATA]
                        if argomenti.get("query") != query:
                            log.info("query del modello %r sostituita con %r", argomenti.get("query"), query)
                        argomenti = {**argomenti, "query": query, **({"k": k} if k is not None else {})}
                    risultato = await strumenti.chiama(c["nome"], argomenti, timeout=tempo_residuo())
            durata = int((time.monotonic() - inizio) * 1000)
            registro.append({"nome": c["nome"], "argomenti": argomenti, "esito": esito(c["nome"], risultato),
                             "durata_ms": durata})
            if c["nome"] == "registro_formazione" and (risultato.get("dipendente") or {}).get("corsi"):
                risultato = await aggiungi_scadenze(risultato, registro)
                if all(s.get("id") != risultato["dipendente"].get("id") for s in schede):
                    schede.append(risultato["dipendente"])
            if c["nome"] == "cerca_normativa":
                passaggi.extend(risultato.get("risultati") or [])
            errore = risultato.get("errore") or {}
            if c["nome"] == "registro_formazione" and errore.get("codice") == "NOME_AMBIGUO" \
                    and errore.get("candidati"):
                ids = [x.get("id") for x in errore["candidati"]]
                if all([x.get("id") for x in a["candidati"]] != ids for a in ambigui):
                    ambigui.append({"richiesta": str(argomenti.get("dipendente", "")).strip(),
                                    "candidati": errore["candidati"]})
            messaggi.append({"role": "tool", "tool_call_id": c["id"], "content": per_il_modello(c["nome"], risultato)})
        return {"messaggi": messaggi, "registro": registro, "passaggi": passaggi, "schede": schede,
                "ambigui": ambigui, "chiamate": []}

    def strumenti_chiamati(stato: Stato) -> set[str]:
        """Strumenti eseguiti davvero in questa richiesta (il registro degli strumenti di /chat, comprese la ricerca
        forzata e le scadenze calcolate dal codice). Le chiamate bloccate dal codice non contano: nel caso 6.2 del
        14/12 una calcola_scadenza bloccata lasciava passare una risposta con la data inventata."""
        return {s["nome"] for s in stato.get("registro", [])}

    def controlla_strumenti_non_chiamati(stato: Stato, testo: str) -> Stato | None:
        """Codici di errore o nomi di strumenti scritti senza aver chiamato lo strumento (prova del 14/12: il 7B
        rispondeva "DIPENDENTE_INESISTENTE" a «Chi è Anna Verdi?» senza consultare il registro). La prima volta
        un nuovo giro con il modello; se si ripete, o non c'è tempo, una risposta fissa al posto di quella
        inventata."""
        senza = domande.riferimenti_senza_strumento(testo, nomi_validi, strumenti_chiamati(stato))
        if not senza:
            return None
        registro_saltato = "registro_formazione" in senza.values()
        fatte = stato.get("correzioni_strumenti", 0)
        if fatte == 0 and stato.get("iterazioni", 0) < imp.max_iterazioni \
                and scadenza - time.monotonic() > MARGINE_CORREZIONE_SECONDI:
            log.info("risposta con %s senza chiamare lo strumento: nuovo giro", list(senza))
            richiesta = (prompt.CORREZIONE_REGISTRO_NON_CONSULTATO if registro_saltato else
                         prompt.CORREZIONE_STRUMENTI_NON_CHIAMATI.format(elenco=", ".join(senza)))
            # La risposta del modello è già nei messaggi (nodo_modello): si aggiunge solo la richiesta.
            return {"messaggi": [*stato["messaggi"], {"role": "user", "content": richiesta}],
                    "correzioni_strumenti": fatte + 1, "da_correggere": True}
        log.info("risposta con %s senza chiamare lo strumento: risposta fissa", list(senza))
        fissa = prompt.RISPOSTA_REGISTRO_NON_CONSULTATO if registro_saltato else prompt.RISPOSTA_STRUMENTI_NON_CHIAMATI
        return {"risposta": citazioni.con_avvertenza(fissa), "fonti": [], "da_correggere": False}

    async def nodo_verifica(stato: Stato) -> Stato:
        if stato.get("ambigui") and not stato.get("schede"):
            # Nome ambiguo e nessun dipendente trovato: il testo del modello si scarta (caso 6.1 del 14/12: il 7B
            # inventava corsi e date per i candidati) e resta l'elenco costruito dal codice.
            log.info("nome ambiguo senza scheda: risposta con il solo elenco dei candidati")
            return {"risposta": citazioni.con_avvertenza(elenco_candidati(stato["ambigui"])), "fonti": [],
                    "da_correggere": False}
        testo = (stato.get("testo") or "").strip() or "Non sono riuscito a formulare una risposta."
        if (esito_controllo := controlla_strumenti_non_chiamati(stato, testo)) is not None:
            return esito_controllo
        fonti, non_verificate = citazioni.verifica(testo, stato.get("passaggi", []))
        correzioni = stato.get("correzioni", 0)
        if non_verificate and correzioni == 0 and stato.get("iterazioni", 0) < imp.max_iterazioni \
                and scadenza - time.monotonic() > MARGINE_CORREZIONE_SECONDI:
            log.info("citazioni non verificate, chiedo una correzione: %s", non_verificate)
            modello_testo = prompt.CORREZIONE_CITAZIONI if stato.get("passaggi") else prompt.CORREZIONE_SENZA_RICERCA
            richiesta = modello_testo.format(elenco=", ".join(map(str, non_verificate)))
            return {"messaggi": [*stato["messaggi"], {"role": "user", "content": richiesta}],
                    "correzioni": correzioni + 1, "da_correggere": True}
        if non_verificate:
            testo = f"{testo}\n\n{citazioni.nota_citazioni_non_verificate(non_verificate)}"
        for scheda in stato.get("schede", []):
            testo = f"{testo}\n\n{tabella_registro(scheda)}"
        return {"risposta": citazioni.con_avvertenza(testo), "fonti": fonti, "da_correggere": False}

    def motivo_blocco(stato: Stato, nome: str, argomenti: dict, domanda: str, messaggi_utente: list[str],
                      registro: list[dict]) -> dict | None:
        """Errore da dare al modello se la chiamata non deve partire, altrimenti None. Regole deterministiche:

        - calcola_scadenza senza data o validità (caso 6.1);
        - calcola_scadenza con una data che l'utente non ha scritto (data inventata, caso 6.2 del 14/12). Le
          chiamate del codice (aggiungi_scadenze) non passano di qui e non sono mai bloccate;
        - registro_formazione con un dipendente che l'utente non ha nominato (nome inventato dal modello);
        - cerca_normativa su una domanda solo di registro (caso 6.2).
        """
        if nome == "calcola_scadenza" and argomenti_scadenza_vuoti(argomenti):
            return {"codice": "ARGOMENTI_NON_VALIDI", "messaggio": "Servono data_corso e validita_anni. Le scadenze "
                    "dei corsi del registro sono già calcolate dal sistema."}
        if nome == "calcola_scadenza" and not domande.data_nella_conversazione(
                str(argomenti.get("data_corso", "")), messaggi_utente):
            return {"codice": "DATA_CORSO_NON_INDICATA", "messaggio": f"L'utente non ha scritto la data "
                    f"'{argomenti.get('data_corso', '')}'. Non inventare date: per i corsi di un dipendente chiama "
                    "registro_formazione, che restituisce le scadenze già calcolate dal sistema."}
        if nome == "registro_formazione" and not domande.nome_nella_conversazione(
                str(argomenti.get("dipendente", "")), messaggi_utente):
            return {"codice": "DIPENDENTE_NON_INDICATO", "messaggio": f"L'utente non ha nominato il dipendente "
                    f"'{argomenti.get('dipendente', '')}'. Non cercare nel registro: chiedi all'utente di quale "
                    "dipendente parla (nome e cognome o ID)."}
        if nome == "cerca_normativa" and ricerca_non_pertinente(stato, domanda, registro):
            return {"codice": "RICERCA_NON_NECESSARIA", "messaggio": "La domanda riguarda solo il registro della "
                    "formazione: rispondi con i dati del registro, senza cercare nella normativa."}
        return None

    def candidato_dal_chiarimento(stato: Stato) -> str | None:
        utente = stato.get("messaggi_utente") or []
        if not utente:
            return None
        return domande.candidato_scelto(stato.get("assistente_precedente", ""), utente[-1])

    async def nodo_chiarimento(stato: Stato) -> Stato:
        """La risposta dell'utente sceglie un solo candidato dell'elenco del codice: registro_formazione la chiama il
        codice con il nome completo, senza passare dal modello (caso 6.2 del 14/12)."""
        nome = candidato_dal_chiarimento(stato)
        log.info("chiarimento sul nome: registro_formazione chiamata dal codice per %r", nome)
        argomenti = json.dumps({"dipendente": nome}, ensure_ascii=False)
        return {"messaggi": [*stato["messaggi"], {"role": "assistant", "content": "", "tool_calls": [
                    {"id": ID_CHIARIMENTO, "type": "function",
                     "function": {"name": "registro_formazione", "arguments": argomenti}}]}],
                "chiamate": [{"id": ID_CHIARIMENTO, "nome": "registro_formazione", "argomenti_grezzi": argomenti}]}

    async def nodo_atto_esterno(stato: Stato) -> Stato:
        """Domanda su un atto diverso dal D.Lgs. 81/2008: risposta costruita dal codice, senza il modello.

        Si cerca comunque nel decreto (con la domanda dell'utente) per mostrare i passaggi collegati, dichiarati
        come testo del decreto: così nessun testo viene attribuito all'atto richiesto (caso 4).
        """
        domanda = domanda_corrente(stato)
        registro: list[dict] = []
        passaggi: list[dict] = []
        if "cerca_normativa" in nomi_validi:
            argomenti = {"query": domanda[:MAX_CARATTERI_RICERCA_FORZATA], "k": 3}
            inizio = time.monotonic()
            risultato = await strumenti.chiama("cerca_normativa", argomenti, timeout=tempo_residuo())
            registro.append({"nome": "cerca_normativa", "argomenti": argomenti,
                             "esito": esito("cerca_normativa", risultato),
                             "durata_ms": int((time.monotonic() - inizio) * 1000)})
            passaggi = risultato.get("risultati") or []
        testo, sezioni = domande.risposta_atto_esterno(passaggi)
        fonti, _ = citazioni.verifica(sezioni, passaggi)
        log.info("domanda su un atto esterno: risposta del codice con %d passaggi", len(passaggi))
        return {"registro": registro, "passaggi": passaggi, "domanda": domanda,
                "risposta": citazioni.con_avvertenza(testo), "fonti": fonti}

    grafo = StateGraph(Stato)
    grafo.add_node("atto_esterno", nodo_atto_esterno)
    grafo.add_node("chiarimento", nodo_chiarimento)
    grafo.add_node("modello", nodo_modello)
    grafo.add_node("strumenti", nodo_strumenti)
    grafo.add_node("verifica", nodo_verifica)
    def inizio(s: Stato) -> str:
        if domande.atto_esterno(s["messaggi"][-1]["content"]):
            return "atto_esterno"
        return "chiarimento" if candidato_dal_chiarimento(s) else "modello"

    grafo.add_conditional_edges(START, inizio, ["atto_esterno", "chiarimento", "modello"])
    grafo.add_edge("atto_esterno", END)
    grafo.add_edge("chiarimento", "strumenti")
    grafo.add_conditional_edges("modello", lambda s: "strumenti" if s.get("chiamate") else "verifica",
                                ["strumenti", "verifica"])
    grafo.add_edge("strumenti", "modello")
    grafo.add_conditional_edges("verifica", lambda s: "modello" if s.get("da_correggere") else END,
                                ["modello", END])
    return grafo.compile()


def _risposta_errore(codice: str, messaggio: str, registro: list[dict]) -> dict:
    return {"risposta": None, "fonti": [], "strumenti": registro, "errore": {"codice": codice, "messaggio": messaggio}}


async def esegui(messaggi_chat: list[dict], modello: Modello,
                 apri_strumenti: Callable[[], AbstractAsyncContextManager[Strumenti]],
                 imp: Impostazioni, oggi: date | None = None) -> dict:
    """Esegue l'agente su una conversazione e restituisce il corpo della risposta di /chat. Non solleva eccezioni."""
    inizio = time.monotonic()
    scadenza = inizio + imp.scadenza_secondi
    stato: Stato = {"messaggi": prepara_messaggi(messaggi_chat, oggi or date.today()),
                    "messaggi_utente": [m["contenuto"] for m in messaggi_chat if m["ruolo"] == "utente"],
                    "assistente_precedente": next((m["contenuto"] for m in reversed(messaggi_chat[:-1])
                                                   if m["ruolo"] == "assistente"), "")}
    ultimo: dict[str, Any] = {}
    try:
        async with asyncio.timeout(imp.scadenza_secondi):
            async with apri_strumenti() as strumenti:
                definizioni = await strumenti.elenco()
                grafo = costruisci_grafo(modello, strumenti, definizioni, imp, scadenza)
                # astream con stream_mode="values": dopo ogni nodo ricevo lo stato completo, così in caso di
                # errore so comunque quali strumenti erano già stati chiamati.
                async for valori in grafo.astream(stato, {"recursion_limit": 4 * imp.max_iterazioni + 10},
                                                  stream_mode="values"):
                    ultimo = valori
    except ErroreAgente as e:
        log.warning("errore gestito %s: %s", e.codice, e.messaggio)
        return _risposta_errore(e.codice, e.messaggio, ultimo.get("registro", []))
    except TimeoutError:
        return _risposta_errore(TEMPO_ESAURITO, f"Superato il tempo massimo di {imp.scadenza_secondi:.0f} secondi "
                                                "per la richiesta.", ultimo.get("registro", []))
    except Exception as e:  # qualsiasi altro problema: risposta gestita, mai un 500
        log.exception("errore interno")
        return _risposta_errore(ERRORE_INTERNO, f"Errore interno dell'agente: {type(e).__name__}: {e}",
                                ultimo.get("registro", []))
    durate = ultimo.get("durate_modello_ms", [])
    log.info("richiesta completata in %d ms: %d chiamate al modello (%s ms), %d strumenti",
             int((time.monotonic() - inizio) * 1000), len(durate), durate, len(ultimo.get("registro", [])))
    return {"risposta": ultimo.get("risposta"), "fonti": ultimo.get("fonti", []),
            "strumenti": ultimo.get("registro", []), "errore": None}

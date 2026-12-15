"""Collegamento agli strumenti del server MCP e regole sui loro risultati.

- `StrumentiMCP`: client MCP (streamable HTTP) aperto per la durata di una richiesta /chat.
- `esito()`: regola del campo `esito` di /chat (contratto, sezione 3).
- `per_il_modello()`: versione compatta del risultato da dare al modello (il contesto è di 8192 token).
"""

from __future__ import annotations

import json
from typing import Any, Protocol

from mcp import Client

from agent.errori import MCP_NON_DISPONIBILE, ErroreAgente

# Lunghezza massima del testo di ogni passaggio di cerca_normativa passato al modello: meno token da
# elaborare a ogni chiamata (sul PC di prova il prompt si elabora a 15-70 token/s).
MAX_CARATTERI_PASSAGGIO = 700


class Strumenti(Protocol):
    async def elenco(self) -> list[dict]: ...
    async def chiama(self, nome: str, argomenti: dict, timeout: float) -> dict: ...


def _errore(codice: str, messaggio: str) -> dict:
    return {"errore": {"codice": codice, "messaggio": messaggio}}


class StrumentiMCP:
    """Uso: `async with StrumentiMCP(url) as s: ...`. Accetta anche un MCPServer (test in-process)."""

    def __init__(self, destinazione: Any) -> None:
        self._client = Client(destinazione)
        self._definizioni: list[dict] = []

    async def __aenter__(self) -> StrumentiMCP:
        try:
            await self._client.__aenter__()
            elenco = await self._client.list_tools()
        except Exception as e:
            raise ErroreAgente(MCP_NON_DISPONIBILE,
                               f"Server MCP non raggiungibile: {type(e).__name__}: {e}") from None
        # Definizioni degli strumenti nel formato "tools" dell'API OpenAI.
        # Ordine fisso (per nome): le definizioni sono parte del prefisso del prompt, che deve restare
        # identico a ogni chiamata perché LM Studio ne riusi la cache.
        self._definizioni = [{"type": "function", "function": {
            "name": t.name, "description": t.description or "", "parameters": compatta_schema(t.input_schema)}}
            for t in sorted(elenco.tools, key=lambda t: t.name)]
        return self

    async def __aexit__(self, *dettagli: Any) -> None:
        try:
            await self._client.__aexit__(*dettagli)
        except Exception:
            pass  # chiusura della connessione: un errore qui non deve coprire la risposta

    async def elenco(self) -> list[dict]:
        return self._definizioni

    async def chiama(self, nome: str, argomenti: dict, timeout: float) -> dict:
        try:
            r = await self._client.call_tool(nome, argomenti, read_timeout_seconds=timeout)
        except Exception as e:
            raise ErroreAgente(MCP_NON_DISPONIBILE,
                               f"Chiamata allo strumento {nome} fallita: {type(e).__name__}: {e}") from None
        testo = " ".join(getattr(c, "text", "") for c in r.content).strip()
        if r.is_error:
            # Strumento sconosciuto o argomenti di tipo sbagliato: l'SDK rifiuta la chiamata.
            return _errore("CHIAMATA_NON_VALIDA", testo or "chiamata rifiutata dal server MCP")
        if isinstance(r.structured_content, dict):
            return r.structured_content
        try:
            return json.loads(testo)
        except ValueError:
            return _errore("CHIAMATA_NON_VALIDA", f"risultato non leggibile: {testo[:200]}")


def compatta_schema(schema: Any) -> Any:
    """Toglie dallo schema JSON quello che non serve al modello e costa token.

    - i "title" generati da pydantic ("Data Corso", "registro_formazioneArguments");
    - `anyOf: [{type: X}, {type: null}]` dei parametri facoltativi → `type: X` (resta facoltativo perché non è
      in "required"), insieme al `default: null`.
    """
    if isinstance(schema, list):
        return [compatta_schema(x) for x in schema]
    if not isinstance(schema, dict):
        return schema
    risultato = {k: compatta_schema(v) for k, v in schema.items() if k != "title"}
    varianti = risultato.get("anyOf")
    if isinstance(varianti, list):
        non_nulle = [v for v in varianti if v != {"type": "null"}]
        if len(non_nulle) == 1 and len(varianti) == 2:
            del risultato["anyOf"]
            risultato.update(non_nulle[0])
            if risultato.get("default", "") is None:
                del risultato["default"]
    return risultato


def descrivi_scadenza(scadenza: dict | None) -> str:
    """Scadenza in parole, per il modello e per la tabella: i giorni negativi ("-40") il modello 7B li
    leggeva come "mancano 40 giorni"; scritto per esteso non c'è ambiguità."""
    if not scadenza or scadenza.get("errore") or not scadenza.get("data_scadenza"):
        return "non calcolabile"
    data, giorni = scadenza["data_scadenza"], scadenza.get("giorni_residui") or 0
    if scadenza.get("stato") == "scaduto":
        return f"SCADUTO il {data} ({-giorni} giorni fa)"
    if scadenza.get("stato") == "in_scadenza":
        return f"IN SCADENZA il {data} (tra {giorni} giorni)"
    return f"valido fino al {data} (tra {giorni} giorni)"


def esito_attrezzature(scheda: dict) -> dict[str, str]:
    """Per ogni attrezzatura che richiede un corso, dice se il dipendente è in regola. Calcolato dal codice.

    Il corso richiesto è quello senza corso (attrezzature_senza_corso) oppure quello il cui tipo contiene il nome
    dell'attrezzatura ("Formazione carrello elevatore" per "carrello elevatore"). Le misure hanno mostrato che il
    modello 7B, davanti a "può continuare a usare il carrello?", rispondeva "sì" anche con il corso scaduto.
    """
    esiti: dict[str, str] = {}
    mancanti = {a["attrezzatura"] for a in scheda.get("attrezzature_senza_corso") or []}
    for attrezzatura in scheda.get("attrezzature") or []:
        if attrezzatura in mancanti:
            esiti[attrezzatura] = "NON in regola: manca il corso richiesto"
            continue
        corso = next((c for c in scheda.get("corsi") or [] if attrezzatura.casefold() in (c.get("tipo") or "").casefold()), None)
        if corso is None or corso.get("validita_anni") is None:
            continue  # attrezzatura senza corso specifico obbligatorio
        sc = corso.get("scadenza") or {}
        if sc.get("stato") == "scaduto":
            esiti[attrezzatura] = f"NON in regola: corso scaduto il {sc.get('data_scadenza')}, non può usarla"
        elif sc.get("stato") == "in_scadenza":
            esiti[attrezzatura] = f"in regola fino al {sc.get('data_scadenza')} (corso in scadenza)"
        elif sc.get("stato") == "valido":
            esiti[attrezzatura] = f"in regola fino al {sc.get('data_scadenza')}"
    return esiti


def tabella_registro(scheda: dict) -> str:
    """Tabella Markdown del registro, generata dal codice e aggiunta alla risposta: i fatti (date e stati
    calcolati da calcola_scadenza) arrivano all'utente corretti qualunque cosa scriva il modello."""
    simboli = {"scaduto": "❌", "in_scadenza": "⚠️", "valido": "✅"}
    righe = [f"**Dal registro della formazione** (stati calcolati dal sistema): {scheda.get('nome')} "
             f"{scheda.get('cognome')} ({scheda.get('id')}), {scheda.get('mansione')}", "",
             "| Corso | Svolto il | Stato |", "|---|---|---|"]
    for c in scheda.get("corsi") or []:
        if c.get("validita_anni") is None:
            stato = "non scade"
        else:
            sc = c.get("scadenza") or {}
            stato = f"{simboli.get(sc.get('stato'), '')} {descrivi_scadenza(sc)}".strip()
        righe.append(f"| {c.get('tipo')} | {c.get('data_svolgimento')} | {stato} |")
    for attrezzatura, giudizio in esito_attrezzature(scheda).items():
        simbolo = "❌" if giudizio.startswith("NON") else "✅"
        righe.append(f"\n{simbolo} **{attrezzatura}**: {giudizio}.")
    return "\n".join(righe)


def elenco_candidati(ambigui: list[dict]) -> str:
    """Elenco dei dipendenti candidati dopo NOME_AMBIGUO, generato dal codice e aggiunto alla risposta: nei casi
    di prova il modello chiedeva "quale Rossi?" senza nominare i candidati."""
    righe = []
    for a in ambigui:
        righe.append(f"**Nel registro ci sono più dipendenti per \"{a['richiesta']}\"** (elenco del sistema):")
        righe += [f"- {c.get('nome')} {c.get('cognome')} ({c.get('id')}, {c.get('mansione')})" for c in a["candidati"]]
    righe.append("\nQuale intendi? Puoi rispondere con il nome completo o con l'ID.")
    return "\n".join(righe)


def argomenti_scadenza_vuoti(argomenti: dict) -> bool:
    """calcola_scadenza senza data del corso o senza validità: nei casi di prova il modello la chiamava così dopo
    NOME_AMBIGUO. La chiamata non parte (le scadenze dei corsi del registro le calcola già il codice)."""
    return (not argomenti or not str(argomenti.get("data_corso") or "").strip()
            or argomenti.get("validita_anni") in (None, ""))


def _compatto(dati: Any) -> str:
    return json.dumps(dati, ensure_ascii=False, separators=(",", ":"))


def esito(nome: str, risultato: dict) -> str:
    """Regola del contratto: "vuoto" se non ha trovato nulla, "errore" per ogni altro errore, altrimenti "ok"."""
    errore = risultato.get("errore")
    if errore:
        return "vuoto" if errore.get("codice") == "NESSUN_RISULTATO" else "errore"
    if nome == "cerca_normativa" and not risultato.get("risultati"):
        return "vuoto"
    return "ok"


def per_il_modello(nome: str, risultato: dict) -> str:
    """JSON compatto con i soli campi utili al modello (meno token da elaborare a ogni chiamata).

    - cerca_normativa: per ogni passaggio solo "fonte" (senza il prefisso "D.Lgs. 81/2008, ") e "testo" troncato;
    - registro_formazione: i corsi con la scadenza calcolata dal codice; niente validita_anni (già usata per il
      calcolo), niente campi vuoti;
    - errori: solo il campo "errore" (con candidati o valori validi, se ci sono).
    """
    errore = risultato.get("errore")
    if errore:
        return _compatto({"errore": errore})
    if nome == "cerca_normativa":
        passaggi = []
        for r in risultato.get("risultati") or []:
            testo = r.get("testo") or ""
            if len(testo) > MAX_CARATTERI_PASSAGGIO:
                testo = testo[:MAX_CARATTERI_PASSAGGIO] + " [...]"
            fonte = (r.get("fonte") or "").removeprefix("D.Lgs. 81/2008, ")
            passaggi.append({"fonte": fonte, "testo": testo})
        return _compatto({"risultati": passaggi})
    if nome == "registro_formazione" and risultato.get("dipendente"):
        d = risultato["dipendente"]
        corsi = []
        for c in d.get("corsi") or []:
            corso = {"tipo": c.get("tipo"), "svolto": c.get("data_svolgimento")}
            if c.get("validita_anni") is None:
                corso["scadenza"] = "nessuna (non scade)"
            elif c.get("scadenza"):
                corso["scadenza"] = descrivi_scadenza(c["scadenza"])
            else:  # scadenza non calcolata (strumento non disponibile): almeno la validità
                corso["validita_anni"] = c["validita_anni"]
            corsi.append(corso)
        scheda = {"id": d.get("id"), "nome": f"{d.get('nome')} {d.get('cognome')}", "mansione": d.get("mansione"),
                  "attrezzature": d.get("attrezzature"), "corsi": corsi}
        if d.get("attrezzature_senza_corso"):
            scheda["attrezzature_senza_corso"] = d["attrezzature_senza_corso"]
        if esiti := esito_attrezzature(d):
            scheda["esito_attrezzature"] = esiti
        return _compatto({"dipendente": scheda})
    return _compatto({k: v for k, v in risultato.items() if k != "errore"})

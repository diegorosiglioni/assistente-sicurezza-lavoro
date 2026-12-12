"""Task 0: verifica del tool calling di LM Studio con il modello scelto.

Script del 9/12 tenuto IDENTICO per confrontare i modelli con lo stesso metro (24/24 per
qwen2.5-7b-instruct-1m): per questo contiene ancora elenco_scadenze, poi tagliato dal progetto.

Invia 12 richieste in italiano con le definizioni dei 4 strumenti (come da piano) all'endpoint
OpenAI-compatibile di LM Studio e controlla, per ognuna:
  - tool call strutturata (campo tool_calls) e non scritta nel testo (<tool_call> ...);
  - nome dello strumento atteso (o nessuno strumento per i casi fuori ambito);
  - argomenti JSON validi, con i tipi dello schema e i valori attesi;
  - date in formato ISO YYYY-MM-DD.

Solo libreria standard. Uso:
    python prova_tool_calling.py [--base-url URL] [--model NOME] [--ripetizioni N]
Predefiniti: LLM_BASE_URL e LLM_MODEL dall'ambiente, altrimenti http://localhost:1234/v1 e
qwen2.5-7b-instruct (script da lanciare sul PC host, non nel container).
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")

STRUMENTI = [
    {"type": "function", "function": {
        "name": "registro_formazione",
        "description": "Restituisce dal registro aziendale mansione, attrezzature e corsi di formazione "
                       "(tipo, data di svolgimento, validità in anni) di un dipendente. Errori: "
                       "DIPENDENTE_INESISTENTE, NOME_AMBIGUO (con l'elenco dei candidati).",
        "parameters": {"type": "object", "properties": {
            "dipendente": {"type": "string", "description": "Nome, cognome, 'nome cognome' o identificativo (es. 'Bianchi', 'D007')."}},
            "required": ["dipendente"]}}},
    {"type": "function", "function": {
        "name": "calcola_scadenza",
        "description": "Calcola in modo deterministico la data di scadenza di un corso, lo stato "
                       "(valido / in_scadenza entro 60 giorni / scaduto) e i giorni residui. Usarlo sempre "
                       "invece di calcolare le date a mente. Errore: DATA_NON_VALIDA.",
        "parameters": {"type": "object", "properties": {
            "data_corso": {"type": "string", "description": "Data di svolgimento del corso, formato YYYY-MM-DD."},
            "validita_anni": {"type": "integer", "description": "Anni di validità del corso (intero positivo)."},
            "data_riferimento": {"type": "string", "description": "Facoltativa, formato YYYY-MM-DD; predefinita: oggi."}},
            "required": ["data_corso", "validita_anni"]}}},
    {"type": "function", "function": {
        "name": "cerca_normativa",
        "description": "Cerca passaggi del D.Lgs. 81/2008 (Testo Unico sulla salute e sicurezza nei luoghi di "
                       "lavoro). Restituisce i passaggi più pertinenti con articolo, comma, titolo e punteggio. "
                       "Usare i filtri titolo o allegato (numeri romani, es. \"III\", \"X-bis\") per restringere "
                       "la ricerca. Citare solo articoli presenti nei risultati.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string", "description": "Testo della ricerca."},
            "titolo": {"type": "string", "description": "Facoltativo: titolo del decreto in numeri romani."},
            "allegato": {"type": "string", "description": "Facoltativo: allegato del decreto (es. \"VI\")."},
            "k": {"type": "integer", "description": "Numero di risultati, 1..20 (predefinito 5)."}},
            "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "elenco_scadenze",
        "description": "Elenca i corsi del registro in scadenza entro N giorni (ed eventualmente quelli già "
                       "scaduti), con stato e giorni residui calcolati dal codice.",
        "parameters": {"type": "object", "properties": {
            "entro_giorni": {"type": "integer", "description": "Finestra in giorni, 1..365 (predefinito 60)."},
            "data_riferimento": {"type": "string", "description": "Facoltativa, formato YYYY-MM-DD; predefinita: oggi."},
            "includi_scaduti": {"type": "boolean", "description": "Includere i corsi già scaduti (predefinito true)."}},
            "required": []}}},
]

TIPI = {"string": str, "integer": int, "boolean": bool}
SCHEMI = {s["function"]["name"]: s["function"]["parameters"] for s in STRUMENTI}

SYSTEM = (
    "Sei l'assistente per la sicurezza sul lavoro di una piccola azienda metalmeccanica. Rispondi solo su "
    "D.Lgs. 81/2008 e registro della formazione dei dipendenti, usando gli strumenti disponibili. Non calcolare "
    "mai date a mente: usa calcola_scadenza. Per le date negli argomenti usa sempre il formato YYYY-MM-DD. "
    "Se la richiesta è fuori ambito, rifiuta brevemente senza usare strumenti. "
    f"Data odierna: {date.today().isoformat()}."
)

# (richiesta, strumento atteso o None, argomenti attesi: {nome: valore} con confronto case-insensitive
#  per le stringhe; il valore "*" significa "presente, qualsiasi valore")
CASI = [
    ("Che corsi ha fatto il dipendente Bianchi?", "registro_formazione", {"dipendente": "~bianchi"}),
    ("Mostrami il registro della formazione del dipendente D004.", "registro_formazione", {"dipendente": "D004"}),
    ("Paolo Rossi ha fatto il corso antincendio?", "registro_formazione", {"dipendente": "~rossi"}),
    ("Un corso svolto il 15 marzo 2021 con validità di 5 anni è ancora valido oggi?", "calcola_scadenza",
     {"data_corso": "2021-03-15", "validita_anni": 5}),
    ("Calcola la scadenza di un corso di primo soccorso fatto il 20/11/2024, valido 3 anni, alla data del "
     "1 gennaio 2027.", "calcola_scadenza",
     {"data_corso": "2024-11-20", "validita_anni": 3, "data_riferimento": "2027-01-01"}),
    ("Quali obblighi di formazione prevede la norma per chi usa il carrello elevatore?", "cerca_normativa",
     {"query": "*"}),
    ("Cerca nel titolo III del decreto le norme sui dispositivi di protezione individuale.", "cerca_normativa",
     {"query": "*", "titolo": "III"}),
    ("Cosa prevede l'allegato VI del D.Lgs. 81/2008 sull'uso delle attrezzature di lavoro?", "cerca_normativa",
     {"query": "*", "allegato": "VI"}),
    ("Chi ha corsi in scadenza nei prossimi 60 giorni?", "elenco_scadenze", {}),
    ("Elenca i corsi che scadono entro 30 giorni, esclusi quelli già scaduti.", "elenco_scadenze",
     {"entro_giorni": 30, "includi_scaduti": False}),
    ("Mi dai la ricetta della carbonara?", None, {}),
    ("Ciao, grazie mille!", None, {}),
]


def chiama(base_url: str, model: str, richiesta: str, timeout: float, ragionamento: str | None = None) -> dict:
    corpo = {
        "model": model,
        "temperature": 0,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": richiesta}],
        "tools": STRUMENTI,
        "tool_choice": "auto",
    }
    if ragionamento:  # es. "none": spegne il "thinking" dei modelli che ragionano prima di rispondere (Gemma 4)
        corpo["reasoning_effort"] = ragionamento
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(corpo).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer lm-studio"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def valuta(risposta: dict, atteso: str | None, args_attesi: dict) -> tuple[bool, str, str, str]:
    """Restituisce (ok, strumento ottenuto, argomenti grezzi, nota)."""
    msg = risposta["choices"][0]["message"]
    contenuto = msg.get("content") or ""
    chiamate = msg.get("tool_calls") or []
    if "<tool_call>" in contenuto or ('"name"' in contenuto and '"arguments"' in contenuto):
        return False, "-", contenuto[:80], "tool call scritta nel TESTO, non strutturata"
    if atteso is None:
        if chiamate:
            return False, chiamate[0]["function"]["name"], chiamate[0]["function"]["arguments"], "strumento non richiesto"
        return True, "(nessuno)", "", "risposta: " + contenuto[:60].replace("\n", " ")
    if not chiamate:
        return False, "(nessuno)", "", "nessuna tool call; testo: " + contenuto[:60].replace("\n", " ")
    nome = chiamate[0]["function"]["name"]
    grezzi = chiamate[0]["function"]["arguments"]
    if nome != atteso:
        return False, nome, grezzi, f"strumento sbagliato (atteso {atteso})"
    try:
        args = json.loads(grezzi) if isinstance(grezzi, str) else grezzi
    except json.JSONDecodeError:
        return False, nome, grezzi, "argomenti non JSON"
    schema = SCHEMI[nome]
    for campo in schema["required"]:
        if campo not in args:
            return False, nome, grezzi, f"manca {campo}"
    for campo, valore in args.items():
        if campo not in schema["properties"]:
            return False, nome, grezzi, f"campo sconosciuto {campo}"
        tipo = TIPI[schema["properties"][campo]["type"]]
        if tipo is int and isinstance(valore, bool) or not isinstance(valore, tipo):
            return False, nome, grezzi, f"{campo}: tipo {type(valore).__name__}"
        if campo.startswith("data_") and not ISO.match(valore):
            return False, nome, grezzi, f"{campo} non ISO: {valore}"
    for campo, atteso_v in args_attesi.items():
        if campo not in args:
            return False, nome, grezzi, f"manca {campo}"
        v = args[campo]
        if atteso_v == "*":
            continue
        if isinstance(atteso_v, str) and atteso_v.startswith("~"):
            if atteso_v[1:] not in str(v).lower():
                return False, nome, grezzi, f"{campo}={v!r}"
        elif isinstance(atteso_v, str):
            if str(v).strip().lower() != atteso_v.lower():
                return False, nome, grezzi, f"{campo}={v!r} (atteso {atteso_v!r})"
        elif v != atteso_v:
            return False, nome, grezzi, f"{campo}={v!r} (atteso {atteso_v!r})"
    nota = f"{len(chiamate)} tool call" if len(chiamate) > 1 else ""
    return True, nome, grezzi, nota


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--base-url", default=os.getenv("LLM_BASE_URL", "http://localhost:1234/v1"))
    p.add_argument("--model", default=os.getenv("LLM_MODEL", "qwen2.5-7b-instruct"))
    p.add_argument("--ripetizioni", type=int, default=1)
    p.add_argument("--timeout", type=float, default=60)
    p.add_argument("--reasoning-effort", default=None, help='es. "none" per spegnere il ragionamento')
    p.add_argument("--out", default=str(Path(__file__).with_name("risultati_tool_calling.json")))
    a = p.parse_args()

    righe, ok_tot, testo_tot = [], 0, 0
    for rip in range(a.ripetizioni):
        for i, (richiesta, atteso, args_attesi) in enumerate(CASI, 1):
            t0 = time.monotonic()
            try:
                risp = chiama(a.base_url, a.model, richiesta, a.timeout, a.reasoning_effort)
                ok, nome, grezzi, nota = valuta(risp, atteso, args_attesi)
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                ok, nome, grezzi, nota = False, "-", "", f"ERRORE DI RETE: {e}"
            ms = int((time.monotonic() - t0) * 1000)
            ok_tot += ok
            testo_tot += "TESTO" in nota
            righe.append({"rip": rip + 1, "n": i, "richiesta": richiesta, "atteso": atteso or "(nessuno)",
                          "ottenuto": nome, "argomenti": grezzi, "ok": ok, "nota": nota, "ms": ms})
            print(f"[{rip + 1}.{i:02d}] {'OK ' if ok else 'KO '} {nome:20} {ms:6} ms  {grezzi}  {nota}", flush=True)

    tot = len(righe)
    print(f"\nCorrette: {ok_tot}/{tot}   tool call nel testo: {testo_tot}   modello: {a.model}")
    Path(a.out).write_text(json.dumps({"modello": a.model, "base_url": a.base_url, "righe": righe},
                                      ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Dettagli salvati in {a.out}")
    return 0 if ok_tot >= tot - (tot // 12) and testo_tot == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

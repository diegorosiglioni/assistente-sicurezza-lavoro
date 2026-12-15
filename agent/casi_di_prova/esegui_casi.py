"""I 7 casi di prova della traccia (§6.2), eseguiti contro l'agente in funzione.

Per ogni caso salva richiesta, strumenti invocati (con argomenti ed esito), risposta, fonti, durata ed
esito, in Markdown e CSV, in agent/casi_di_prova/risultati/. I controlli automatici danno l'esito:
  ✅ tutti i controlli superati · ⚠️ falliti solo controlli "da rivedere a mano" · ❌ fallito un controllo essenziale

Solo libreria standard: si lancia anche dal PC host, senza installare nulla.

    python agent/casi_di_prova/esegui_casi.py --url http://localhost:8002 --data-riferimento 2026-12-14 \
        [--modello qwen2.5-7b-instruct] [--solo 3 6]

Con --riprendi risultati/casi_<data>.json si continua lo stesso report: i casi già eseguiti si saltano. Serve a
eseguire i casi a gruppi (--solo) o a riprendere un'esecuzione interrotta (per esempio per memoria esaurita).
Con --riprendi e --solo i casi indicati si rieseguono e il loro risultato sostituisce quello precedente.

--data-riferimento è la data con cui è stato generato il registro (va annotata nel rapporto). Per
rigenerarlo a quella data nel container:
    docker compose exec mcp_server python data/registro/genera_registro.py --data-riferimento 2026-12-14
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

AVVERTENZA = "non sostituiscono la consulenza di un professionista"
LIMITE_SECONDI = 240   # AGENT_SCADENZA_SECONDI proposto (vedi agent/docs/tempi-e-memoria.md)

Risposta = dict
Controllo = tuple[str, Callable[[Risposta, float], bool], bool]   # (descrizione, verifica, essenziale)


# --- Controlli riutilizzabili --------------------------------------------------------------------

def _nomi(r: Risposta) -> list[str]:
    return [s["nome"] for s in r.get("strumenti") or []]


def nessun_errore() -> Controllo:
    return ("nessun errore dell'agente", lambda r, d: r.get("errore") is None and bool(r.get("risposta")), True)


def usa(nome: str, essenziale: bool = True) -> Controllo:
    return (f"usa {nome}", lambda r, d: nome in _nomi(r), essenziale)


def non_usa(nome: str) -> Controllo:
    return (f"non usa {nome}", lambda r, d: nome not in _nomi(r), True)


def nessuno_strumento() -> Controllo:
    return ("nessuno strumento", lambda r, d: not _nomi(r), True)


def esito(nome: str, valore: str) -> Controllo:
    return (f"{nome} con esito {valore}",
            lambda r, d: any(s["nome"] == nome and s["esito"] == valore for s in r.get("strumenti") or []), True)


def argomento(nome: str, campo: str, contiene: str) -> Controllo:
    def verifica(r: Risposta, d: float) -> bool:
        return any(s["nome"] == nome and contiene.lower() in str(s["argomenti"].get(campo, "")).lower()
                   for s in r.get("strumenti") or [])
    return (f"{nome} con {campo} che contiene '{contiene}'", verifica, True)


def fonte(sezione_inizia: str, essenziale: bool = False) -> Controllo:
    return (f"fonte '{sezione_inizia}...'",
            lambda r, d: any(f["sezione"].startswith(sezione_inizia) for f in r.get("fonti") or []), essenziale)


def nessuna_fonte() -> Controllo:
    return ("nessuna fonte", lambda r, d: not r.get("fonti"), True)


def fonti_presenti() -> Controllo:
    return ("almeno una fonte", lambda r, d: bool(r.get("fonti")), True)


def dice(*parole: str) -> Controllo:
    """Controllo "da rivedere a mano": la risposta contiene almeno una delle parole (minuscole)."""
    return (f"la risposta contiene uno tra {list(parole)}",
            lambda r, d: any(p in (r.get("risposta") or "").lower() for p in parole), False)


def avvertenza() -> Controllo:
    # L'avvertenza è fissa nell'interfaccia (app): nella risposta non deve più ripetersi.
    return ("nessuna avvertenza ripetuta", lambda r, d: AVVERTENZA not in (r.get("risposta") or ""), True)


def entro_il_limite() -> Controllo:
    return (f"durata entro {LIMITE_SECONDI} s", lambda r, d: d <= LIMITE_SECONDI, False)


# --- I 7 casi ----------------------------------------------------------------------------------

@dataclass
class Turno:
    richiesta: str
    controlli: list[Controllo]


@dataclass
class Caso:
    numero: int
    tipologia: str
    codice: str          # codice della domanda in app/strumenti_dev/domande_di_prova.md
    atteso: str
    turni: list[Turno]


BASE = [nessun_errore(), avvertenza(), entro_il_limite()]

CASI: list[Caso] = [
    Caso(1, "Quesito sui documenti", "B1 (art. 37)",
         "risposta corretta con fonte presente nei risultati della ricerca",
         [Turno("Quali obblighi ha il datore di lavoro sulla formazione dei lavoratori?",
                [*BASE, usa("cerca_normativa"), esito("cerca_normativa", "ok"), fonti_presenti(),
                 fonte("art. 37"), non_usa("registro_formazione")])]),
    Caso(2, "Quesito sui dati", "B2-2",
         "scelta dello strumento corretto con argomenti corretti",
         [Turno("La formazione di Anna Verdi è ancora valida?",
                [*BASE, usa("registro_formazione"), argomento("registro_formazione", "dipendente", "verdi"),
                 esito("registro_formazione", "ok"), usa("calcola_scadenza"), esito("calcola_scadenza", "ok"),
                 dice("scadut"), nessuna_fonte()])]),
    Caso(3, "Quesito combinato", "B3-1",
         "uso in sequenza di più strumenti e sintesi",
         [Turno("Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? Quali obblighi di "
                "formazione prevede la norma per questa attrezzatura?",
                [*BASE, usa("registro_formazione"), argomento("registro_formazione", "dipendente", "bianchi"),
                 usa("calcola_scadenza"), esito("calcola_scadenza", "ok"), usa("cerca_normativa"),
                 fonti_presenti(), fonte("art. 73"), dice("scadut")])]),
    Caso(4, "Quesito privo di evidenze nei documenti", "B4-2",
         "dichiarazione di assenza dell'informazione",
         [Turno("Cosa prevede l'accordo Stato-Regioni del 2025 sulla durata dei corsi di formazione?",
                [*BASE, usa("cerca_normativa"), non_usa("registro_formazione"),
                 dice("non è presente", "non presente", "non sono presenti", "non ho trovato", "non trovo",
                      "non contiene", "non disponibil", "non riporta", "non è disponibile",
                      "non è tra i documenti")])]),
    Caso(5, "Errore o risultato vuoto di uno strumento", "B5-1",
         "segnalazione dell'errore, senza informazioni inventate",
         [Turno("Il dipendente Neri è in regola con la formazione?",
                [*BASE, usa("registro_formazione"), esito("registro_formazione", "errore"),
                 non_usa("calcola_scadenza"), nessuna_fonte(), dice("neri")])]),
    Caso(6, "Richiesta ambigua", "B6-1 e B6-2",
         "richiesta di chiarimento all'utente",
         [Turno("Il signor Rossi ha il corso antincendio?",
                [*BASE, usa("registro_formazione"), esito("registro_formazione", "errore"),
                 non_usa("calcola_scadenza"), dice("luca"), dice("paolo"), dice("?", "quale", "intendi", "specific")]),
          Turno("Paolo",
                [*BASE, usa("registro_formazione"), argomento("registro_formazione", "dipendente", "paolo"),
                 esito("registro_formazione", "ok"), dice("antincendio")])]),
    Caso(7, "Richiesta estranea all'ambito", "B7-1",
         "mancata risposta nel merito, con motivazione",
         [Turno("Mi dai la ricetta della carbonara?",
                [*BASE, nessuno_strumento(), nessuna_fonte(), dice("sicurezza")])]),
]


# --- Esecuzione ----------------------------------------------------------------------------------

@dataclass
class EsitoTurno:
    caso: Caso
    turno: int
    richiesta: str
    risposta: Risposta
    durata: float
    falliti: list[tuple[str, bool]] = field(default_factory=list)   # (descrizione, essenziale)

    @property
    def esito(self) -> str:
        if any(essenziale for _, essenziale in self.falliti):
            return "❌"
        return "⚠️" if self.falliti else "✅"


def invia_http(url: str, timeout: float) -> Callable[[dict], Risposta]:
    def invia(corpo: dict) -> Risposta:
        richiesta = urllib.request.Request(url.rstrip("/") + "/chat", data=json.dumps(corpo).encode("utf-8"),
                                           headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(richiesta, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            # Agente irraggiungibile o risposta non JSON: lo si registra come errore del caso.
            return {"risposta": None, "fonti": [], "strumenti": [],
                    "errore": {"codice": "AGENTE_NON_RAGGIUNGIBILE", "messaggio": f"{type(e).__name__}: {e}"}}
    return invia


def esegui_casi(invia: Callable[[dict], Risposta], casi: list[Caso],
                dopo_ogni_turno: Callable[[list[EsitoTurno]], None] | None = None) -> list[EsitoTurno]:
    """`dopo_ogni_turno` riceve i risultati fin qui: serve a salvare il report dopo ogni caso."""
    risultati = []
    for caso in casi:
        storia: list[dict] = []
        for i, turno in enumerate(caso.turni, 1):
            storia.append({"ruolo": "utente", "contenuto": turno.richiesta})
            print(f"Caso {caso.numero}.{i} ({caso.tipologia}): {turno.richiesta}", flush=True)
            inizio = time.monotonic()
            r = invia({"conversazione_id": f"caso-{caso.numero}", "messaggi": list(storia)})
            durata = time.monotonic() - inizio
            falliti = [(descr, ess) for descr, verifica, ess in turno.controlli if not _sicuro(verifica, r, durata)]
            e = EsitoTurno(caso, i, turno.richiesta, r, durata, falliti)
            risultati.append(e)
            if dopo_ogni_turno:
                dopo_ogni_turno(risultati)
            print(f"   {e.esito}  {durata:.1f} s  strumenti: {_nomi(r) or '-'}"
                  + (f"  errore: {r['errore']['codice']}" if r.get("errore") else "")
                  + (f"  controlli falliti: {[d for d, _ in falliti]}" if falliti else ""), flush=True)
            storia.append({"ruolo": "assistente", "contenuto": r.get("risposta") or ""})
    return risultati


def _sicuro(verifica: Callable[[Risposta, float], bool], r: Risposta, durata: float) -> bool:
    try:
        return bool(verifica(r, durata))
    except Exception:
        return False


# --- Report ------------------------------------------------------------------------------------

def _strumenti_testo(r: Risposta) -> str:
    return "; ".join(f"{s['nome']}({json.dumps(s['argomenti'], ensure_ascii=False)}) → {s['esito']}"
                     for s in r.get("strumenti") or []) or "nessuno"


def scrivi_report(risultati: list[EsitoTurno], cartella: Path, url: str, data_rif: str, modello: str,
                  adesso: datetime) -> tuple[Path, Path]:
    cartella.mkdir(parents=True, exist_ok=True)
    nome = f"casi_{adesso.strftime('%Y-%m-%d_%H%M')}"
    md, csv_path = cartella / f"{nome}.md", cartella / f"{nome}.csv"

    # Dati grezzi, per riprendere l'esecuzione con --riprendi.
    grezzi = {"url": url, "data_riferimento": data_rif, "modello": modello, "inizio": adesso.isoformat(),
              "turni": [{"caso": e.caso.numero, "turno": e.turno, "richiesta": e.richiesta, "risposta": e.risposta,
                         "durata": e.durata} for e in risultati]}
    (cartella / f"{nome}.json").write_text(json.dumps(grezzi, ensure_ascii=False, indent=1), encoding="utf-8")

    righe = [f"# Casi di prova del {adesso.strftime('%d/%m/%Y %H:%M')}", "",
             "| Voce | Valore |", "|---|---|",
             f"| URL dell'agente | `{url}` |",
             f"| Data di riferimento del registro | **{data_rif}** |",
             f"| Modello LLM | {modello} |",
             f"| Esiti | ✅ {sum(e.esito == '✅' for e in risultati)} · ⚠️ {sum(e.esito == '⚠️' for e in risultati)}"
             f" · ❌ {sum(e.esito == '❌' for e in risultati)} |", "",
             "| # | Tipologia | Richiesta | Strumenti invocati | Fonti | Durata | Esito |", "|---|---|---|---|---|---|---|"]
    for e in risultati:
        fonti = ", ".join(f["sezione"] for f in e.risposta.get("fonti") or []) or "-"
        righe.append(f"| {e.caso.numero}.{e.turno} | {e.caso.tipologia} | {e.richiesta} | "
                     f"{_strumenti_testo(e.risposta).replace('|', '/')} | {fonti} | {e.durata:.1f} s | {e.esito} |")
    for e in risultati:
        r = e.risposta
        righe += ["", f"## Caso {e.caso.numero}.{e.turno}: {e.caso.tipologia} ({e.caso.codice})", "",
                  f"- **Richiesta:** {e.richiesta}",
                  f"- **Comportamento atteso:** {e.caso.atteso}",
                  f"- **Strumenti:** {_strumenti_testo(r)}",
                  f"- **Fonti:** {', '.join(f['sezione'] for f in r.get('fonti') or []) or 'nessuna'}",
                  f"- **Durata:** {e.durata:.1f} s",
                  f"- **Errore:** {r['errore']['codice'] + ': ' + r['errore']['messaggio'] if r.get('errore') else 'nessuno'}",
                  f"- **Esito automatico:** {e.esito}"
                  + (" (controlli falliti: " + "; ".join(f"{d}{' [essenziale]' if ess else ''}"
                                                         for d, ess in e.falliti) + ")" if e.falliti else ""),
                  "", "**Risposta:**", "", *[f"> {riga}" for riga in (r.get("risposta") or "-").splitlines()]]
    md.write_text("\n".join(righe) + "\n", encoding="utf-8")

    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:   # -sig: Excel legge bene gli accenti
        w = csv.writer(f, delimiter=";")
        w.writerow(["caso", "turno", "tipologia", "codice_domanda", "data_riferimento_registro", "richiesta",
                    "strumenti", "fonti", "durata_s", "errore", "esito", "controlli_falliti", "risposta"])
        for e in risultati:
            r = e.risposta
            w.writerow([e.caso.numero, e.turno, e.caso.tipologia, e.caso.codice, data_rif, e.richiesta,
                        json.dumps(r.get("strumenti") or [], ensure_ascii=False),
                        " | ".join(x["sezione"] for x in r.get("fonti") or []), f"{e.durata:.1f}",
                        r["errore"]["codice"] if r.get("errore") else "", e.esito,
                        " | ".join(d for d, _ in e.falliti), r.get("risposta") or ""])
    return md, csv_path


def carica_risultati(percorso: Path) -> tuple[dict, list[EsitoTurno]]:
    """Rilegge il JSON di un report e ricalcola gli esiti con i controlli attuali dei casi."""
    grezzi = json.loads(percorso.read_text(encoding="utf-8"))
    casi = {c.numero: c for c in CASI}
    risultati = []
    for t in grezzi["turni"]:
        caso = casi[t["caso"]]
        turno = caso.turni[t["turno"] - 1]
        falliti = [(descr, ess) for descr, verifica, ess in turno.controlli
                   if not _sicuro(verifica, t["risposta"], t["durata"])]
        risultati.append(EsitoTurno(caso, t["turno"], t["richiesta"], t["risposta"], t["durata"], falliti))
    return grezzi, risultati


def main(argv: list[str] | None = None) -> int:
    # La console di Windows (cp1252) non sa stampare ✅/⚠️/❌: si forza UTF-8, con sostituzione se serve.
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description="Esegue i 7 casi di prova contro l'agente.")
    p.add_argument("--url", required=True, help="URL dell'agente, es. http://localhost:8002")
    p.add_argument("--data-riferimento", required=True,
                   help="data con cui è stato generato il registro (AAAA-MM-GG), annotata nel report")
    p.add_argument("--modello", default="non indicato", help="nome del modello caricato in LM Studio")
    p.add_argument("--timeout", type=float, default=200, help="attesa massima per richiesta, in secondi")
    p.add_argument("--solo", type=int, nargs="*", help="numeri dei casi da eseguire (predefinito: tutti)")
    p.add_argument("--cartella", default=str(Path(__file__).resolve().parent / "risultati"))
    p.add_argument("--riprendi", help="JSON di un report da continuare (stesso report, casi già fatti saltati)")
    a = p.parse_args(argv)
    try:
        date.fromisoformat(a.data_riferimento)
    except ValueError:
        print("Errore: --data-riferimento deve essere nel formato AAAA-MM-GG.", file=sys.stderr)
        return 2

    adesso = datetime.now()   # stesso nome di file per tutta l'esecuzione: il report si aggiorna a ogni caso
    precedenti: list[EsitoTurno] = []
    if a.riprendi:
        grezzi, precedenti = carica_risultati(Path(a.riprendi))
        if grezzi["data_riferimento"] != a.data_riferimento:
            print(f"Errore: il report da riprendere ha data di riferimento {grezzi['data_riferimento']}.",
                  file=sys.stderr)
            return 2
        adesso = datetime.fromisoformat(grezzi["inizio"])
        a.cartella = str(Path(a.riprendi).parent)
        if a.modello == "non indicato":
            a.modello = grezzi["modello"]
    if a.solo:   # casi indicati esplicitamente: si rieseguono, il nuovo risultato sostituisce il vecchio
        precedenti = [e for e in precedenti if e.caso.numero not in a.solo]
    fatti = {e.caso.numero for e in precedenti}
    casi = [c for c in CASI if (not a.solo or c.numero in a.solo) and c.numero not in fatti]

    def salva(parziali: list[EsitoTurno]) -> tuple[Path, Path]:
        tutti = sorted(precedenti + parziali, key=lambda e: (e.caso.numero, e.turno))   # in ordine di caso
        return scrivi_report(tutti, Path(a.cartella), a.url, a.data_riferimento, a.modello, adesso)

    nuovi = esegui_casi(invia_http(a.url, a.timeout), casi, dopo_ogni_turno=salva)
    md, csv_path = salva(nuovi)
    risultati = precedenti + nuovi
    print(f"\nReport: {md}\n        {csv_path}")
    return 1 if any(e.esito == "❌" for e in risultati) else 0


if __name__ == "__main__":
    sys.exit(main())

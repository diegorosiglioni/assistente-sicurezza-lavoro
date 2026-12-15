"""Prova sulle domande doppie (15/12): come si comporta l'agente vero con una domanda che ne contiene due.

Prova osservativa, non una misura: manda ogni domanda a POST /chat dell'agente (porta 8002 dell'host) e salva
risposta, fonti e strumenti chiamati (con gli argomenti, quindi query e filtri). Commento in
retrieval/docs/valutazione-ricerca.md, §8.4. Con temperatura 0 le ripetizioni sono uguali.

Uso dall'host, con `docker compose up` e LM Studio accesi:
    python retrieval/valutazione/domande_doppie_agente.py <file.json>                 # le tre domande doppie
    python retrieval/valutazione/domande_doppie_agente.py <file.json> "domanda" ...   # domande scelte (le metà)
"""

import json
import sys
import time

import httpx

URL_CHAT = "http://127.0.0.1:8002/chat"  # dall'host: 127.0.0.1, non localhost (IPv6 su Windows, ~2 s in più)

DOMANDE = [
    "Il datore di lavoro può delegare la valutazione dei rischi? E chi elegge il rappresentante dei lavoratori per la sicurezza?",
    "Quali sono gli obblighi del preposto e quali sanzioni rischia se non li rispetta?",
    "Ogni quanto va fatta la visita medica periodica e chi nomina il medico competente?",
]


def main(percorso: str, domande: list[str]) -> None:
    risultati = []
    for domanda in domande:
        inizio = time.perf_counter()
        r = httpx.post(URL_CHAT, json={"messaggi": [{"ruolo": "utente", "contenuto": domanda}]}, timeout=600)
        secondi = time.perf_counter() - inizio
        corpo = r.json()
        risultati.append({"domanda": domanda, "secondi": round(secondi, 1), "http": r.status_code, **corpo})
        print(f"\n=== {domanda}  ({secondi:.1f} s, HTTP {r.status_code})")
        for s in corpo.get("strumenti") or []:
            print(f"  STRUMENTO {s['nome']} {json.dumps(s['argomenti'], ensure_ascii=False)} -> {s['esito']}")
        print("  FONTI:", [f["sezione"] for f in corpo.get("fonti") or []])
        print("  ERRORE:", corpo.get("errore"))
        print("  RISPOSTA:\n" + (corpo.get("risposta") or ""))
    with open(percorso, "w", encoding="utf-8", newline="\n") as f:
        json.dump(risultati, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or DOMANDE)

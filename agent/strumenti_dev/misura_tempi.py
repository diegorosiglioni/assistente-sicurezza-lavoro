"""Misura dei tempi reali dell'agente con LM Studio (Task 4).

1. durata di UNA chiamata al modello con il prompt vero e le definizioni degli strumenti;
2. caso Bianchi (B3-1): numero di chiamate al modello, durata di ognuna, durata totale, strumenti usati.

Usa il server MCP in-process (registro generato al volo + cerca_normativa di retrieval/), quindi serve solo
LM Studio acceso. Si lancia dalla radice della repo, in un ambiente con agent/requirements-dev.txt:

    LLM_BASE_URL=http://localhost:1234/v1 LLM_MODEL=qwen2.5-7b-instruct python -m agent.strumenti_dev.misura_tempi

Dal container usare LLM_BASE_URL=http://host.docker.internal:1234/v1.
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

from agent.config import Impostazioni
from agent.errori import ErroreAgente
from agent.grafo import esegui, prepara_messaggi
from agent.modello import ModelloOpenAI, RispostaModello
from agent.strumenti import StrumentiMCP

DOMANDA_BIANCHI = ("Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? "
                   "Quali obblighi di formazione prevede la norma per questa attrezzatura?")


class ModelloCronometrato(ModelloOpenAI):
    def __init__(self, *a, **k) -> None:
        super().__init__(*a, **k)
        self.durate: list[int] = []

    async def completa(self, messaggi, strumenti, timeout) -> RispostaModello:
        r = await super().completa(messaggi, strumenti, timeout)
        self.durate.append(r.durata_ms)
        print(f"  chiamata {len(self.durate)}: {r.durata_ms / 1000:.1f} s, token prompt {r.token_prompt}, "
              f"token risposta {r.token_risposta}, tool call: {[c.nome for c in r.chiamate] or '-'}", flush=True)
        return r


async def principale() -> int:
    radice = Path(__file__).resolve().parents[2]
    db = Path(tempfile.mkdtemp()) / "registro.sqlite"
    subprocess.run([sys.executable, str(radice / "data/registro/genera_registro.py"), "--db", str(db)], check=True)
    os.environ["REGISTRO_DB_PATH"] = str(db)
    from mcp_server.server import server

    imp = Impostazioni(
        llm_base_url=os.environ["LLM_BASE_URL"], llm_api_key=os.getenv("LLM_API_KEY", "lm-studio"),
        llm_model=os.environ["LLM_MODEL"], llm_timeout_secondi=float(os.getenv("LLM_TIMEOUT_SECONDI", "60")),
        max_iterazioni=int(os.getenv("AGENT_MAX_ITERAZIONI", "6")),
        scadenza_secondi=float(os.getenv("AGENT_SCADENZA_SECONDI", "150")), mcp_url="in-process")
    print(f"Modello: {imp.llm_model} su {imp.llm_base_url}; limiti: {imp.llm_timeout_secondi:.0f} s per chiamata, "
          f"{imp.max_iterazioni} iterazioni, {imp.scadenza_secondi:.0f} s per richiesta\n")

    # 1. Una chiamata singola con prompt vero e strumenti.
    modello = ModelloCronometrato(imp.llm_base_url, imp.llm_api_key, imp.llm_model)
    async with StrumentiMCP(server) as s:
        definizioni = await s.elenco()
    messaggi = prepara_messaggi([{"ruolo": "utente", "contenuto": "Che corsi ha fatto il dipendente Bianchi?"}],
                                date.today())
    caratteri = len(json.dumps(messaggi, ensure_ascii=False)) + len(json.dumps(definizioni, ensure_ascii=False))
    print(f"1) Chiamata singola (prompt + strumenti ≈ {caratteri} caratteri, ≈ {caratteri // 4} token):")
    try:
        await modello.completa(messaggi, definizioni, imp.llm_timeout_secondi)
    except ErroreAgente as e:
        print(f"Errore {e.codice}: {e.messaggio}")
        return 1

    # 2. Caso Bianchi completo.
    print("\n2) Caso Bianchi (B3-1):")
    modello.durate.clear()
    inizio = time.monotonic()
    r = await esegui([{"ruolo": "utente", "contenuto": DOMANDA_BIANCHI}], modello, lambda: StrumentiMCP(server), imp)
    totale = time.monotonic() - inizio
    print(f"\nChiamate al modello: {len(modello.durate)}  (durate: {[round(d / 1000, 1) for d in modello.durate]} s)")
    print(f"Durata totale: {totale:.1f} s su {imp.scadenza_secondi:.0f} s disponibili")
    print("Strumenti:", [(x["nome"], x["argomenti"], x["esito"]) for x in r["strumenti"]])
    print("Errore:", r["errore"])
    print("Fonti:", [f["sezione"] for f in r["fonti"]])
    print("\nRisposta:\n" + (r["risposta"] or "-"))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(principale()))

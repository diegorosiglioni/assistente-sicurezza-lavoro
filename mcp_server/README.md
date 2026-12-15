# mcp_server/: Server MCP

**Proprietaria:** Federica (`federicacanton25`). Servizio Docker: `mcp_server` (porta 8001).

## Responsabilità

Espone via MCP gli strumenti minimi della traccia, ognuno con nome, descrizione, parametri tipizzati,
formato del risultato e condizioni di errore ([`docs/contratti.md`](../docs/contratti.md)):

| Strumento | Implementazione |
|---|---|
| `cerca_normativa` | importa `retrieval/search.py` (Diego), senza cambiare il formato del risultato |
| `registro_formazione` | [`registro.py`](registro.py): query sul registro SQLite (`REGISTRO_DB_PATH`) |
| `calcola_scadenza` | [`scadenze.py`](scadenze.py): calcolo deterministico delle date in Python |

`apri_segnalazione` (facoltativo) è stato tagliato per i tempi di consegna.

Il Dockerfile usa come contesto la **radice della repo**, per poter copiare anche `retrieval/`.

## Strumenti sui dati strutturati

- **`registro_formazione(dipendente)`**: cerca per identificativo (`D007`), cognome, nome o
  "nome cognome" in qualsiasi ordine. Una sola parola si confronta prima con i cognomi e poi con i nomi;
  più parole devono corrispondere a nome e cognome completi ("Paolo Neri" non diventa "Paolo Rossi").
  Restituisce anche `attrezzature_senza_corso`, calcolato con la tabella fissa
  `CORSO_PER_ATTREZZATURA`. Errori: `DIPENDENTE_INESISTENTE`, `NOME_AMBIGUO` (con `candidati` dentro
  `errore`), `REGISTRO_NON_DISPONIBILE`.
- **`calcola_scadenza(data_corso, validita_anni, data_riferimento=None)`**: scadenza = data del corso +
  validità (29/02 → 28/02 negli anni non bisestili); `in_scadenza` se mancano da 0 a 60 giorni, estremi
  compresi. Errore `DATA_NON_VALIDA` per date non ISO o inesistenti, validità non positiva o assente, corso
  successivo alla data di riferimento.

Nessuno dei due solleva eccezioni: gli errori tornano sempre nel campo `errore`.

## Test

Dalla radice della repo:

```bash
pip install -r mcp_server/requirements-dev.txt
python -m pytest mcp_server/tests
```

I test generano il registro lanciando `data/registro/genera_registro.py` con data di riferimento fissa.

## Server

[`server.py`](server.py) usa l'SDK MCP 2.x (`MCPServer`, che nella versione 1 si chiamava FastMCP) con
trasporto **streamable HTTP**.

```bash
MCP_PORT=8001 REGISTRO_DB_PATH=data/registro/registro.sqlite python -m mcp_server.server
```

- Endpoint MCP: `http://<host>:8001/mcp`; salute: `GET /health` → `{"stato": "ok"}`.
- `cerca_normativa` importa `retrieval.search` **dentro** lo strumento: se il retrieval non si carica il
  server parte lo stesso e lo strumento risponde `SERVIZIO_NON_DISPONIBILE`. Ogni strumento ha anche
  un `try/except` di sicurezza: nessuna eccezione arriva all'agente.
- Argomenti di tipo sbagliato (es. `validita_anni: "cinque"`) sono rifiutati dall'SDK prima dello
  strumento: l'agente li registra con esito `errore`.
- Dipendenze in [`requirements.txt`](requirements.txt); quelle di `retrieval/` sono ricavate dai suoi
  import (oggi solo libreria standard) più `qdrant-client` 1.20.1, compatibile con Qdrant v1.20.3.

## Docker

Il [`Dockerfile`](Dockerfile) (Python 3.12, contesto = radice della repo):

- installa [`requirements.txt`](requirements.txt) e, **se esiste**, anche `retrieval/requirements.txt` di
  Diego (per ultimo, così le sue versioni hanno la precedenza);
- copia `mcp_server/`, `retrieval/` e `data/registro/genera_registro.py`;
- all'avvio esegue `genera_registro.py --se-assente`: il registro si crea **al primo avvio** nel volume
  `registro_data` (`REGISTRO_DB_PATH`) e **non** si rigenera ai riavvii;
- gira come utente senza privilegi, espone la porta 8001, `HEALTHCHECK` su `GET /health`.

Per rigenerare il registro (es. a una data nota per i casi di prova):

```bash
docker compose exec mcp_server python data/registro/genera_registro.py --data-riferimento 2026-12-14
```

Le date del registro sono relative al giorno di generazione: se il volume resta per settimane, gli stati
"in scadenza" e "scaduto" si spostano. Prima dei casi di prova conviene rigenerarlo.

## Stato

- [x] `registro_formazione` e `calcola_scadenza` con test
- [x] server MCP con i 3 strumenti (cerca_normativa usa il mock di Diego finché non c'è quella vera)
- [x] gestione degli errori secondo contratto
- [x] Dockerfile reale con healthcheck e registro generato al primo avvio

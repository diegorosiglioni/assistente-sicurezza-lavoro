# mcp_server/: Server MCP

**Proprietaria:** Federica (`federicacanton25`). Servizio Docker: `mcp_server` (porta 8001).

## Responsabilità

Espone via MCP gli strumenti minimi della traccia, ognuno con nome, descrizione, parametri tipizzati,
formato del risultato e condizioni di errore ([`docs/contratti.md`](../docs/contratti.md)):

| Strumento | Implementazione |
|---|---|
| `cerca_normativa` | importa `retrieval/search.py` (Diego), senza cambiare il formato del risultato |
| `registro_formazione` | query sul registro SQLite (`REGISTRO_DB_PATH`) |
| `calcola_scadenza` | calcolo deterministico delle date in Python |
| `apri_segnalazione` | facoltativo, solo previa conferma esplicita dell'utente |

Il Dockerfile usa come contesto la **radice della repo**, per poter copiare anche `retrieval/`.

## Stato

- [ ] server MCP con i 3 strumenti (cerca_normativa può usare il mock di Diego)
- [ ] gestione degli errori secondo contratto
- [ ] Dockerfile reale

# Integrazione in locale (13/12): branch `agent/integrazione`

Obiettivo: unire in locale contratto, agente, retrieval vero e app su un branch `agent/integrazione` creato da
`origin/main`, provare `docker compose up` e i 7 casi. **Niente push su main**; il branch di integrazione
serve solo per la prova (si pubblica solo se il gruppo lo decide).

Prova del 13/12: le quattro unioni sotto, nell'ordine indicato, sono **senza conflitti** (provate in un
worktree temporaneo, poi rimosso).

## 1. Cosa serve da Diego (retrieval)

| Cosa | Stato al 13/12 | Da chiedere |
|---|---|---|
| Branch del retrieval vero | `retrieval/indicizzazione` (343a807, contiene chunking e indicizzazione; PR #10/#12 aperte) | conferma che è quello da unire |
| `search.py` vero | su `retrieval/indicizzazione`; **non ha più il mock** (`RETRIEVAL_MOCK_GUASTO`) | – (impatto sui miei test, vedi §3) |
| `retrieval/requirements.txt` | `qdrant-client>=1.16`, `httpx>=0.27` (senza versione fissa) | fissare `qdrant-client==1.20.1`, `httpx==0.29.0` |
| Indice Qdrant | collezione `dlgs81_2008`, creata da `ingest` (`python -m retrieval.ingest.index`) | durata dell'ingestion sul nostro PC, quando farla (prima della demo) |
| Modello di embedding | `text-embedding-bge-m3` in LM Studio: **non è scaricato su questo PC** (c'è solo nomic-embed) | da dove scaricarlo, nome esatto, quantizzazione |
| Soglia | `RETRIEVAL_SOGLIA_PUNTEGGIO`: 0.35 in main, 0.45 sul suo branch, predefinita 0.35 | valore per la demo |
| Reranker | facoltativo (`RERANK_BASE_URL`, llama-server separato) | **spento per la demo** (memoria: vedi `tempi-e-memoria.md`) |

Variabili del retrieval (in `.env`, già in `.env.example` di main):

```ini
QDRANT_URL=http://qdrant:6333
QDRANT_COLLECTION=dlgs81_2008
EMBEDDING_BASE_URL=http://host.docker.internal:1234/v1
EMBEDDING_MODEL=text-embedding-bge-m3
RETRIEVAL_K_PREDEFINITO=5
RETRIEVAL_SOGLIA_PUNTEGGIO=0.35     # da confermare con Diego
# RERANK_BASE_URL non impostata: reranker spento
```

## 2. Cosa serve da Gabriele (app e compose)

| Cosa | Stato al 13/12 | Da chiedere |
|---|---|---|
| Branch dell'app | `app/mock-interfaccia` (c7ba1df, PR #7 aperta): interfaccia, client verso `/chat`, agente finto solo per i suoi test | conferma che è quello da unire |
| `docker-compose.yml` | su quel branch: usa il **mio** `agent/Dockerfile` e `mcp_server/Dockerfile`, healthcheck di `mcp_server` e `agent`, `app` dipende da `agent` sano | ok; `ingest` non è una dipendenza di `mcp_server`: l'ingestion si lancia a mano prima |
| `AGENT_TIMEOUT_SECONDI` | 300 nella PR del contratto | che il client lo legga dal `.env` |
| Indicatore di attesa | da fare | testo "fino a 4 minuti", invio disattivato durante l'attesa |

## 3. Cosa devo fare io sul branch di integrazione

1. Adattare i miei test al `search.py` vero: oggi `agent/tests/conftest.py` e `mcp_server/tests/test_server.py`
   usano il mock (`RETRIEVAL_MOCK_GUASTO`, risultati finti). Soluzione: un `cerca_normativa` finto definito nei
   miei test (monkeypatch di `retrieval.search.cerca_normativa`), così i test non dipendono da Qdrant e LM Studio.
2. Verificare che `cerca_normativa` vera restituisca il formato del contratto (`fonte`, `articolo`, `comma`,
   `allegato`, `testo`, `url`, `versione`) che usano `per_il_modello()` e il controllo delle citazioni.
3. Rilanciare i 7 casi con il retrieval vero (`--riprendi` permette di farlo a gruppi).

## 4. Comandi (Git Bash, dalla radice della repo)

```bash
# 0. Lavoro locale salvato, niente modifiche in sospeso
git status --short                      # deve essere vuoto

# 1. Branch di integrazione da main aggiornato (main non viene toccato)
git fetch origin
git switch -c agent/integrazione origin/main

# 2. Unioni, nell'ordine (provate il 13/12: nessun conflitto)
git merge --no-ff origin/docs/contratto-agente-strumenti -m "integrazione: contratto agente e strumenti"
git merge --no-ff origin/agent/tempi-e-scadenze         -m "integrazione: agente e server MCP"
git merge --no-ff origin/retrieval/indicizzazione       -m "integrazione: retrieval vero"
git merge --no-ff origin/app/mock-interfaccia           -m "integrazione: app e compose"
# Se un merge si ferma per conflitti: git status, risolvere, git add <file>, git commit
# (oppure git merge --abort per tornare indietro).

# 3. Configurazione
cp .env.example .env                    # poi controllare le variabili del §1 e i limiti 120/240/300

# 4. LM Studio sull'host: 7B e bge-m3 caricati (una sola istanza ciascuno)
lms ps

# 5. Build, Qdrant, ingestion (una volta, prima della demo), poi tutto il sistema
docker compose build
docker compose up -d qdrant
docker compose run --rm ingest          # crea la collezione dlgs81_2008 (--ricrea per rifarla)
docker compose up -d
docker compose ps                       # mcp_server e agent "healthy"

# 6. Registro alla data di oggi e casi di prova
docker compose exec mcp_server python data/registro/genera_registro.py --data-riferimento $(date +%F)
python agent/casi_di_prova/esegui_casi.py --url http://localhost:8002 --data-riferimento $(date +%F) \
    --modello "qwen2.5-7b-instruct-1m, retrieval vero" --timeout 280 --solo 1 2
python agent/casi_di_prova/esegui_casi.py --url http://localhost:8002 --data-riferimento $(date +%F) \
    --timeout 280 --riprendi agent/casi_di_prova/risultati/casi_<data_ora>.json   # i casi rimanenti

# 7. Per tornare al proprio lavoro (il branch di integrazione resta locale)
git switch agent/tempi-e-scadenze
```

Per eliminare il branch di prova: `git branch -D agent/integrazione` (solo locale).

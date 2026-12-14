# Proposta per il README: sezioni da completare

> **Bozza di Federica**, da proporre a Diego e Gabriele. `README.md` è un file condiviso e qui **non** è stato
> modificato. I testi sotto sostituiscono le sezioni indicate. Dati presi dalla prova sullo stack integrato del
> 13-14/12 (branch `agent/integrazione`). La sezione "Ingestion dei documenti" resta a Diego (vigenza e comando):
> qui c'è solo quello che serve all'avvio.

---

## Sezione "Scelte tecniche" (sostituisce la tabella "proposte, da confermare")

### Scelte tecniche

| Ambito | Scelta | Motivazione |
|---|---|---|
| Linguaggio | Python 3.12 per tutti i componenti | un solo linguaggio per il gruppo; librerie mature per LLM, MCP e retrieval |
| Modello linguistico | `qwen2.5-7b-instruct-1m` (Q4_K_M) in LM Studio, contesto 8192, solo CPU | 24/24 nella prova del tool calling (gemma-4-e2b 22/24 senza ragionamento, qwen2.5-3b 20/24); gira in 4,7 GB sul PC del progetto |
| Framework agente | LangGraph | il ciclo modello ↔ strumenti è un grafo esplicito: i controlli deterministici (ricerca forzata, verifica delle citazioni) sono nodi del codice, non istruzioni al modello |
| Server MCP | SDK MCP ufficiale per Python (FastMCP), trasporto streamable HTTP | protocollo richiesto dalla traccia; gli strumenti girano in un servizio separato, raggiungibile via HTTP dall'agente |
| Embedding | `text-embedding-bge-m3` (GGUF Q8_0) in LM Studio, vettori da 1024 | multilingue, adatto al testo normativo italiano; servito dallo stesso LM Studio del modello, senza un altro servizio |
| Database vettoriale | Qdrant 1.20.3 (versione fissa) | filtri sui metadati (titolo, allegato) e metadati della collezione per l'ingestione idempotente; versione fissa perché è quella provata |
| Backend app | FastAPI | API JSON semplice e validata (Pydantic), lo stesso framework dell'agente |
| Frontend | HTML/JS servito dal backend, Markdown con `marked` + `DOMPurify` | nessuna build; le risposte in Markdown sono rese in modo sicuro |
| DB conversazioni e registro | SQLite su volume Docker | un file, nessun servizio in più; i dati sopravvivono ai riavvii dei container |

---

## Sezione "Avvio" (sostituisce quella attuale)

### Avvio

**Requisiti di memoria.** Sul PC del progetto (16 GB di RAM, nessuna GPU) lo stack completo usa circa 11-12 GB:
modello 7B in LM Studio ~4,7 GB, bge-m3 ~0,6 GB, VM di Docker 1-1,5 GB, container ~0,5 GB, il resto Windows e
programmi. Margine piccolo: prima della demo chiudere i programmi che non servono.

Consigliato su Windows: limitare la memoria di Docker con `C:\Users\<utente>\.wslconfig` (file personale, non
della repo), poi `wsl --shutdown` e riavvio di Docker Desktop:

```ini
[wsl2]
memory=4GB
swap=4GB

[experimental]
autoMemoryReclaim=gradual
```

**1. LM Studio** (sull'host). Caricare **una sola istanza** di ciascun modello e avviare il server locale
(Developer → Start Server, porta 1234):

| Modello | Nome in LM Studio (= variabile in `.env`) | Contesto | Note |
|---|---|---|---|
| chat con tool calling | `qwen2.5-7b-instruct-1m` (`LLM_MODEL`) | **8192** | Q4_K_M, GPU offload 0 sul PC del progetto |
| embedding | `text-embedding-bge-m3` (`EMBEDDING_MODEL`) | **2048** | da `gpustack/bge-m3-GGUF`, Q8_0 |

Da riga di comando:

```bash
lms load qwen2.5-7b-instruct-1m --context-length 8192 -y
lms load text-embedding-bge-m3 --context-length 2048 -y
lms ps          # devono comparire esattamente questi due modelli
```

**2. Configurazione.** `cp .env.example .env` e controllare che `LLM_MODEL` e `EMBEDDING_MODEL` coincidano con i
nomi mostrati da `lms ps`.

**3. Ingestione, prima dell'avvio** (una volta sola: ~6-7 minuti sul PC del progetto, 2.322 frammenti):

```bash
docker compose run --rm ingest
```

Se la collezione è già completa finisce in pochi secondi senza ricalcolare nulla.

**4. Avvio dell'intero sistema:**

```bash
docker compose up -d --build
docker compose ps        # mcp_server e agent devono risultare "healthy"
```

Interfaccia: <http://localhost:8000>. Il registro della formazione viene generato al primo avvio di `mcp_server`
(vedi "Dati strutturati").

**Tempi di risposta.** Solo CPU: una domanda richiede in genere **40-130 s** (generazione a 2,6-4,4 token/s).
L'interfaccia mostra un testo di attesa; oltre 240 s l'agente risponde con `TEMPO_ESAURITO`, l'app attende fino a
300 s.

---

## Sezione "Casi di prova e limiti noti" (sostituisce quella attuale)

### Casi di prova e limiti noti

I 7 casi di prova richiesti dalla traccia, la scelta del modello, i parametri usati e i limiti noti sono nel
[rapporto di valutazione](docs/rapporto_valutazione.md).

Per rieseguire i casi sullo stack avviato (registro a una data fissa, così i risultati sono riproducibili):

```bash
docker compose exec mcp_server python data/registro/genera_registro.py --data-riferimento 2026-12-13
python agent/casi_di_prova/esegui_casi.py --url http://localhost:8002 --data-riferimento 2026-12-13 \
    --modello qwen2.5-7b-instruct-1m
```

Lo script gira sull'host (Python 3.12) e scrive i report (Markdown, CSV, JSON) in `agent/casi_di_prova/risultati/`.
I 7 casi durano circa 10 minuti.

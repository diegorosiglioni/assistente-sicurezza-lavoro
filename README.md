# Assistente per la sicurezza sul lavoro (Traccia A)

Prototipo di **assistente agentico con recupero documentale** per il responsabile della sicurezza di una
piccola azienda metalmeccanica fittizia. L'assistente:

- risponde a quesiti sul **D.Lgs. 81/2008** (Testo Unico sicurezza), citando **articolo e comma**;
- verifica, sul **registro della formazione** aziendale (dati fittizi), la regolarità della formazione dei dipendenti.

Progetto finale del corso. Consegna: **16 dicembre 2026**. Traccia completa: [`docs/traccia/`](docs/traccia/);
requisiti riassunti e assegnati: [`docs/requisiti.md`](docs/requisiti.md).

> ⚠️ Le risposte dell'assistente non sostituiscono la consulenza di un professionista.

---

## Gruppo e ruoli

| Componente | Ruolo | Cartelle di competenza | GitHub |
|---|---|---|---|
| Diego | **Documenti e retrieval** | `retrieval/`, `data/raw/` | `diegorosiglioni` |
| Federica | **Agente e strumenti** | `agent/`, `mcp_server/`, `data/registro/` | `federicacanton25` |
| Gabriele | **Applicazione** | `app/`, `docker-compose.yml` | `gabrielefranz25-create` |

File condivisi (modificabili solo via PR approvata dagli interessati): `README.md`, `CLAUDE.md`,
`.env.example`, `docs/`. Dettagli in [`docs/workflow-git.md`](docs/workflow-git.md).

---

## Architettura

```
 [Browser] ──► app (Gabriele) ──HTTP POST /chat──► agent (Federica) ──► LM Studio (sul PC host, API OpenAI)
                  │                                   │
          DB conversazioni                      MCP server (Federica)
          (volume Docker)                        ├─ registro_formazione ─► SQLite registro (Federica)
                                                 ├─ calcola_scadenza     (deterministico, solo codice)
                                                 └─ cerca_normativa ─────► retrieval (Diego) ─► Qdrant (Diego)
```

| Servizio Docker | Proprietario | Porta | Descrizione |
|---|---|---|---|
| `qdrant` | Diego | 6333 | Database vettoriale con i frammenti del D.Lgs. 81/2008 |
| `ingest` | Diego | – | Esecuzione singola: parsing, chunking, embedding, indicizzazione. Salta se l'indice esiste già |
| `mcp_server` | Federica | 8001 | Server MCP con i 3 strumenti minimi |
| `agent` | Federica | 8002 | Ciclo dell'agente + API `POST /chat` |
| `app` | Gabriele | 8000 | Interfaccia web + API conversazioni + DB conversazioni |

LM Studio **non** gira in Docker: è avviato sul PC host ed è raggiunto dai container tramite
`host.docker.internal`.

### Contratti tra i componenti

I formati scambiati tra i componenti sono definiti in [`docs/contratti.md`](docs/contratti.md):

1. `cerca_normativa` → risultato della ricerca (Diego → Federica)
2. `registro_formazione`, `calcola_scadenza` → risultati degli strumenti (Federica)
3. `POST /chat` → messaggi tra interfaccia e agente (Federica ↔ Gabriele)

**I contratti si modificano prima nel documento, con l'accordo di chi li usa, e solo dopo nel codice.**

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

> Righe di Diego e Gabriele da confermare in revisione della PR (embedding, database vettoriale, backend app, frontend, DB conversazioni).

---

## Prerequisiti

- Docker Desktop (con Docker Compose v2)
- LM Studio, con:
  - un modello di chat caricato (vedi `LLM_MODEL` in `.env.example`)
  - il server locale avviato (Developer → Start Server, porta predefinita `1234`)
- Git

## Configurazione

```bash
cp .env.example .env
# modificare .env se necessario (nome del modello, porte...)
```

## Ingestion dei documenti

- **Fonte:** D.Lgs. 9 aprile 2008, n. 81, testo vigente da Normattiva in formato Akoma Ntoso
  (`data/raw/dlgs81_2008_akn.xml`)
- **Data di vigenza del testo utilizzato:** 2026-11-30 (ultima modifica incorporata: 2026-04-07)
- **Prerequisito:** in LM Studio il modello di embedding `text-embedding-bge-m3` caricato (contesto ≥ 2.048 token)
- **Comando:** l'ingestion parte da sola con `docker compose up` (servizio `ingest`, che poi esce). A mano:

```bash
docker compose run --rm ingest              # salta se la collezione è già completa (~3 s)
docker compose run --rm ingest --ricrea     # rifà tutto: 2.322 frammenti in ~7 minuti
```

Dettagli (chunking, metadati, ricerca): [`retrieval/README.md`](retrieval/README.md).

## Dati strutturati (registro della formazione)

Il registro della formazione è un database **SQLite con dati fittizi**: 16 dipendenti di
un'azienda metalmeccanica, con mansione, attrezzature usate e corsi svolti (tipo, data di svolgimento,
validità in anni; la formazione generale non scade).

```bash
python data/registro/genera_registro.py --db data/registro/registro.sqlite [--data-riferimento AAAA-MM-GG]
```

Le date sono **relative** alla data di riferimento (predefinita: oggi), quindi i casi restano gli
stessi in qualunque giorno si generi il registro:

- **in regola**: es. Luca Rossi (D002), Valentina Costa (D014);
- **in scadenza** (entro 60 giorni): es. Paolo Rossi (D003, formazione specifica), Elena Conti (D010, RLS);
- **scaduti**: es. Mario Bianchi (D007, carrello elevatore), Anna Verdi (D004, formazione specifica);
- **nome ambiguo**: due dipendenti di cognome Rossi; **dipendente inesistente**: Neri.

Nel container `mcp_server` il registro si genera **al primo avvio** nel volume `registro_data` e non si
rigenera ai riavvii. Per rigenerarlo a una data nota (es. prima dei casi di prova):

```bash
docker compose exec mcp_server python data/registro/genera_registro.py --data-riferimento AAAA-MM-GG
```

Lo stato di un corso (valido / in scadenza / scaduto) è sempre calcolato dal codice
(`calcola_scadenza`), mai dal modello. Elenco completo: [`data/registro/README.md`](data/registro/README.md).

## Avvio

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

**Tempi di risposta.** Solo CPU: una domanda richiede in genere **25-135 s** (generazione a 2,6-4,4 token/s; misure del 14 e 15/12).
L'interfaccia mostra un testo di attesa; oltre 240 s l'agente risponde con `TEMPO_ESAURITO`, l'app attende fino a
300 s.

## Casi di prova e limiti noti

I 7 casi di prova richiesti dalla traccia, la scelta del modello, i parametri usati e i limiti noti sono nel
[rapporto di valutazione](docs/rapporto_valutazione.md).

Per rieseguire i casi sullo stack avviato (registro a una data fissa, così i risultati sono riproducibili):

```bash
docker compose exec mcp_server python data/registro/genera_registro.py --data-riferimento 2026-12-15
python agent/casi_di_prova/esegui_casi.py --url http://localhost:8002 --data-riferimento 2026-12-15 \
    --modello qwen2.5-7b-instruct-1m
```

Lo script gira sull'host (Python 3.12) e scrive i report (Markdown, CSV, JSON) in `agent/casi_di_prova/risultati/`.
I 7 casi durano circa 8-10 minuti.

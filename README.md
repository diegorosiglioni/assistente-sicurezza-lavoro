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

### Scelte tecniche (proposte, da confermare da parte del proprietario)

| Ambito | Proposta | Stato |
|---|---|---|
| Linguaggio | Python 3.12 per tutti i componenti | proposta |
| Modello linguistico | LM Studio, modello con supporto ai tool call (es. Qwen 2.5/3 7B Instruct) | da decidere (Federica) |
| Framework agente | LangGraph | da decidere (Federica) |
| Server MCP | SDK MCP Python (FastMCP), trasporto streamable HTTP | da decidere (Federica) |
| Embedding | modello multilingue (bge-m3 o multilingual-e5) | da decidere (Diego) |
| Database vettoriale | Qdrant | proposta (Diego) |
| Backend app | FastAPI | da decidere (Gabriele) |
| Frontend | HTML/JS (con libreria Markdown) servito dal backend | da decidere (Gabriele) |
| DB conversazioni | SQLite su volume Docker (in alternativa Postgres) | da decidere (Gabriele) |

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

```bash
docker compose up --build
```

Interfaccia: <http://localhost:8000>

## Casi di prova e limiti noti

Vedi [`docs/rapporto_valutazione.md`](docs/rapporto_valutazione.md).

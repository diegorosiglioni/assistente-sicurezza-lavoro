# retrieval/: Documenti e retrieval

**Proprietario:** Diego (`diegorosiglioni`). Servizio Docker: `ingest` (+ `qdrant`).

## Responsabilità

Acquisizione, pulizia, chunking, metadati, embedding e indicizzazione del D.Lgs. 81/2008;
strumento di ricerca `cerca_normativa` (contratto: [`docs/contratti.md`](../docs/contratti.md), sezione 1).

## Struttura prevista

```
retrieval/
├── Dockerfile             immagine del servizio "ingest" (segnaposto per ora)
├── requirements-dev.txt   dipendenze solo per lo sviluppo (pytest)
├── docs/                  design, piani e handoff del lavoro su retrieval
├── ingest/
│   ├── parse.py           testo Normattiva → Titolo / Capo / Articolo / Comma / Allegato
│   ├── chunk.py           frammenti con metadati
│   └── index.py           embedding + scrittura in Qdrant (idempotente)
├── search.py              cerca_normativa(query, titolo, allegato, k) -> dict  (ora: MOCK in costruzione)
└── tests/                 test pytest (conftest.py azzera le variabili RETRIEVAL_* prima di ogni test)
```

## Test

```bash
python -m venv .venv                                              # una volta sola, dalla radice della repo
.venv/Scripts/python -m pip install -r retrieval/requirements-dev.txt
.venv/Scripts/python -m pytest retrieval/tests -v
```

`search.py` è importato dal server MCP di Federica: deve restare una funzione pura Python
configurata solo da variabili d'ambiente (`QDRANT_URL`, `QDRANT_COLLECTION`, `EMBEDDING_MODEL`,
`RETRIEVAL_SOGLIA_PUNTEGGIO`).

## Metadati minimi per frammento (traccia §2.2)

titolo, capo, articolo, comma **oppure** allegato. Filtri obbligatori: per **titolo** e per **allegato**.

## Stato

- [x] download del testo vigente (`data/raw/dlgs81_2008_akn.xml`, vigenza 2026-11-30) e ricognizione
      della struttura (note in [`data/raw/README.md`](../data/raw/README.md))
- [ ] mock di `cerca_normativa`: in corso, compito 1 di 6 fatto
      (piano: [`docs/2026-11-30-mock-cerca-normativa-piano.md`](docs/2026-11-30-mock-cerca-normativa-piano.md))
- [ ] parsing
- [ ] chunking e metadati
- [ ] embedding e indicizzazione
- [ ] ricerca con filtri, soglia ed errori
- [ ] Dockerfile reale

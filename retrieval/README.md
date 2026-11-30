# retrieval/: Documenti e retrieval

**Proprietario:** Diego (`diegorosiglioni`). Servizio Docker: `ingest` (+ `qdrant`).

## Responsabilità

Acquisizione, pulizia, chunking, metadati, embedding e indicizzazione del D.Lgs. 81/2008;
strumento di ricerca `cerca_normativa` (contratto: [`docs/contratti.md`](../docs/contratti.md), sezione 1).

## Struttura prevista

```
retrieval/
├── Dockerfile        immagine del servizio "ingest" (segnaposto per ora)
├── ingest/
│   ├── parse.py      testo Normattiva → Titolo / Capo / Articolo / Comma / Allegato
│   ├── chunk.py      frammenti con metadati
│   └── index.py      embedding + scrittura in Qdrant (idempotente)
├── search.py         cerca_normativa(query, titolo, allegato, k) -> dict
└── tests/
```

`search.py` è importato dal server MCP di Federica: deve restare una funzione pura Python
configurata solo da variabili d'ambiente (`QDRANT_URL`, `QDRANT_COLLECTION`, `EMBEDDING_MODEL`,
`RETRIEVAL_SOGLIA_PUNTEGGIO`).

## Metadati minimi per frammento (traccia §2.2)

titolo, capo, articolo, comma **oppure** allegato. Filtri obbligatori: per **titolo** e per **allegato**.

## Stato

- [ ] mock di `cerca_normativa`
- [ ] download e parsing
- [ ] chunking e metadati
- [ ] embedding e indicizzazione
- [ ] ricerca con filtri, soglia ed errori
- [ ] Dockerfile reale

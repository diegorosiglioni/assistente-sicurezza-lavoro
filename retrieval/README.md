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
├── search.py              cerca_normativa(query, titolo, allegato, k) -> dict  (ora: MOCK, vedi sotto)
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

## Mock di `cerca_normativa`

Versione provvisoria che rispetta già il contratto (`docs/contratti.md`, sezione 1, nella versione del
branch `docs/contratto-cerca-normativa`), errori compresi. Serve a Federica per integrare lo strumento
nel server MCP senza aspettare parsing, embedding e Qdrant. Solo libreria standard.

```python
from retrieval.search import cerca_normativa

risposta = cerca_normativa("formazione carrello elevatore", titolo="III", k=2)
# {"query": ..., "filtri": {"titolo": "III", "allegato": None}, "risultati": [...], "errore": None}
```

Non solleva mai eccezioni: ogni problema arriva nel campo `errore`.

### Cosa è vero e cosa è finto

| Parte | Resta nella versione vera? |
|---|---|
| Valori validi dei filtri (14 titoli, 55 allegati), normalizzazione (`" x-BIS "` → `"X-bis"`, `""` = nessun filtro) | sì |
| Controlli dei parametri e dei filtri, soglia, forma della risposta, ordine dei controlli (parametri → filtri → servizio → ricerca → soglia) | sì |
| Corpus: **10 commi veri** scritti nel codice, copiati verbatim da `data/raw/dlgs81_2008_akn.xml` (artt. 20, 36, 37 c.1–2, 71 c.7, 73 c.4–5, 77 c.5; Allegati VI p.1.1 e XXXIII p.1) | no → embedding + Qdrant |
| Punteggio = quota delle parole significative della domanda presenti nel frammento | no → similarità del coseno |
| **Parole chiave nascoste**: `carrello elevatore muletto` su artt. 71 c.7, 73 c.4 e 73 c.5, `corso` su art. 37 c.1 | no → le sostituisce l'embedding |
| `RETRIEVAL_MOCK_GUASTO=1` → `SERVIZIO_NON_DISPONIBILE` | no → nella vera: Qdrant irraggiungibile |

Perché le parole chiave nascoste: "carrello" non compare in nessun articolo del decreto, quindi con le sole
parole in comune la domanda della demo ("Bianchi può usare il carrello elevatore?") non troverebbe nulla.
Le parole chiave servono **solo** al punteggio e non vengono mai restituite nel `testo`: simulano ciò che
l'embedding farà per significato.

### Variabili d'ambiente (lette a ogni chiamata)

| Variabile | Effetto | Predefinito |
|---|---|---|
| `RETRIEVAL_SOGLIA_PUNTEGGIO` | punteggio minimo per restituire un passaggio; se non è un numero si usa 0.45 | `0.45` |
| `RETRIEVAL_MOCK_GUASTO` | **solo mock**: con `1` ogni ricerca valida risponde `SERVIZIO_NON_DISPONIBILE` | assente |

### Un esempio per ogni codice di errore

| Chiamata | `errore.codice` |
|---|---|
| `cerca_normativa("")`, `cerca_normativa("formazione", k=0)`, `cerca_normativa("formazione", titolo="III", allegato="VI")` | `PARAMETRI_NON_VALIDI` |
| `cerca_normativa("formazione", titolo="XIV")`, `cerca_normativa("formazione", allegato="III")` (va usato `3A`/`3B`) | `FILTRO_NON_VALIDO` (con `valori_validi`) |
| `cerca_normativa("Quanti giorni di ferie spettano?")`: domanda pertinente ma non coperta dal decreto | `NESSUN_RISULTATO` |
| `RETRIEVAL_MOCK_GUASTO=1`, poi `cerca_normativa("formazione carrello elevatore")` | `SERVIZIO_NON_DISPONIBILE` |

## Query per la valutazione

Domande **pertinenti ma non coperte** dal D.Lgs. 81/2008: il sistema deve rispondere che il decreto non
contiene la risposta (`NESSUN_RISULTATO`), senza inventare articoli. Serviranno al compito 8 (rapporto di
valutazione), insieme alle domande coperte.

- Quanti giorni di ferie spettano? (materia del contratto collettivo, non del decreto)
- Si può fumare in ufficio? (divieto di fumo: legge n. 3/2003, non il D.Lgs. 81/2008)
- Quante ore dura il corso per il carrello elevatore? (durata fissata dall'Accordo Stato-Regioni richiamato
  dall'art. 73, comma 5: il decreto dice **chi** la stabilisce, non **quanto** dura)

## Metadati minimi per frammento (traccia §2.2)

titolo, capo, articolo, comma **oppure** allegato. Filtri obbligatori: per **titolo** e per **allegato**.

## Stato

- [x] download del testo vigente (`data/raw/dlgs81_2008_akn.xml`, vigenza 2026-11-30) e ricognizione
      della struttura (note in [`data/raw/README.md`](../data/raw/README.md))
- [x] mock di `cerca_normativa` (47 test verdi;
      piano: [`docs/2026-11-30-mock-cerca-normativa-piano.md`](docs/2026-11-30-mock-cerca-normativa-piano.md))
- [ ] parsing
- [ ] chunking e metadati
- [ ] embedding e indicizzazione
- [ ] ricerca con filtri, soglia ed errori
- [ ] Dockerfile reale

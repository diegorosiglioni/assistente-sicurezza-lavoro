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
│   ├── testo.py           pulizia del testo: marcatori, note, apostrofi → accenti
│   ├── parse.py           XML Normattiva → Titolo / Capo / Sezione / Articolo / Comma / Lettera / Allegato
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

## Ingestion

### Parsing (`ingest/testo.py`, `ingest/parse.py`)

`leggi_decreto(percorso)` legge `data/raw/dlgs81_2008_akn.xml` e restituisce il decreto come oggetti
Python (`dataclass`): 321 articoli, ognuno con Titolo, Capo e Sezione (numero e nome), rubrica, commi e
lettere separate, più i 55 allegati. Niente file intermedi: `chunk.py` importerà direttamente il risultato.
Design: [`docs/2026-12-01-parse-design.md`](docs/2026-12-01-parse-design.md); piano:
[`docs/2026-12-01-parse-piano.md`](docs/2026-12-01-parse-piano.md).

Comando di controllo (statistiche, avvisi e un articolo completo):

```bash
.venv/Scripts/python -m retrieval.ingest.parse --articolo 37
```

Decisioni principali:

- **Pulizia** (`testo.py`): via i marcatori di modifica `((` `))` e le note `---- AGGIORNAMENTO (n) ...`
  (sempre in fondo al testo: si taglia fino alla fine). Un numero tra doppie parentesi `((15))` si toglie
  solo se l'articolo o l'allegato ha la nota `AGGIORNAMENTO (15)` (è un rinvio); altrimenti è un valore
  modificato e resta: art. 138 c.2 "non superiore a ((20)) centimetri" → "20 centimetri".
- **Accenti**: nel file le lettere accentate sono scritte con l'apostrofo (`e'`, `attivita'`, `perche'`).
  Vocale + apostrofo a fine parola diventa accento: acuto per `-ché`, `né`, `sé`, grave negli altri casi
  (anche dopo un'elisione: `l'attivita'` → `l'attività`, `c'e'` → `c'è`). Restano come sono `po'` e i
  refusi dell'originale `gru'`, `autogru'`, `occorrere'`, e le virgolette (`'raccomandato'`).
- **Titoli, capi e sezioni**: nell'XML i `<chapter>` sono piatti e uno può aprire due livelli
  ("Titolo I PRINCIPI COMUNI Capo I ..."): si scorrono in ordine ricordando la posizione corrente.
  Nomi in maiuscolo resi leggibili (`PRINCIPI COMUNI` → `Principi comuni`).
- **Commi irregolari**: numero dentro il testo (`((4-bis. ...`), lettere in paragrafi separati (artt. 208,
  212: riattaccate al comma precedente), 6 articoli abrogati.
- **Commi "incollati"**: negli artt. 18, 29, 99 e 211 l'XML lascia alcuni commi dentro il comma precedente
  (es. art. 29: i commi 5–7 sono nel testo del comma 4). Su Normattiva sono commi veri: si separano con
  l'elenco fisso `COMMI_INCOLLATI` (non con una regola automatica, che sbaglierebbe sugli artt. 139 e 300).
  Il comma senza numero dell'art. 211 diventa il comma "1". In tutto **1.114 commi**, tutti con un numero.
  Design: [`docs/2026-12-08-commi-incollati-design.md`](docs/2026-12-08-commi-incollati-design.md).
- **Allegati**: numero nella forma del contratto (`I-bis`, `3A`, `XLIII-ter`), testo intero con gli a capo
  (la divisione in punti è di `chunk.py`; la prima riga "ALLEGATO X" si toglie solo dopo averla controllata,
  altrimenti resta e va negli avvisi), nome dalla prima riga con 4 correzioni a mano (XXII, XXVIII,
  XLIII-ter, XLIX). `solo_immagini` sugli allegati elencati nel contratto, `abrogato` su XXXIX.
- **Avvisi**: ciò che non si interpreta con certezza va in `Decreto.avvisi`, mai scartato in silenzio. Oggi
  ci sono 3 avvisi, tutti verificati e corretti: nel Titolo IX, Capo II l'XML apre la Sezione II senza una
  Sezione I (gli artt. 233–234 restano senza sezione); `((20))` nell'art. 138 e `((5))` nell'Allegato I-bis
  sono tenuti come valori perché non hanno una nota (vedi "Pulizia"). Un avviso nuovo va guardato a mano.
- **Da sapere per il chunking**: alcune lettere sono scritte dentro il testo del comma, senza struttura
  nell'XML (es. art. 37, comma 11: "contenuti minimi:a) ... b) ..."); restano nel testo del comma.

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
- [x] parsing (`ingest/parse.py`, 140 test verdi in tutto; piani:
      [`docs/2026-12-01-parse-piano.md`](docs/2026-12-01-parse-piano.md),
      [`docs/2026-12-08-commi-incollati-piano.md`](docs/2026-12-08-commi-incollati-piano.md))
- [ ] chunking e metadati
- [ ] embedding e indicizzazione
- [ ] ricerca con filtri, soglia ed errori
- [ ] Dockerfile reale

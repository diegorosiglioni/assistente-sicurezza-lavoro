# Design: versione del testo e modello di embedding nei metadati

Data: 2026-12-10. Stato: **da approvare** (Diego). Modifica piccola: design breve.

## Perché

Il confronto con le slide del corso (L7, slide 13 e 16; slide 23, riga "errore di dimensione") ha mostrato due
mancanze:

- ogni frammento deve dire **di quale versione del testo** fa parte (slide 13, campo `version`);
- la collezione deve dire **con quale modello di embedding** è stata calcolata (slide 16). Oggi, se si cambia
  `EMBEDDING_MODEL` con un modello della stessa dimensione, né l'ingestion né la ricerca se ne accorgono: i
  punteggi perdono senso in silenzio.

Si può cambiare il contratto di `cerca_normativa`: Federica non ha ancora cominciato a usarlo (Diego, 2026-12-10).

## Obiettivi

1. Campo `versione` in ogni frammento (payload Qdrant e risultato di `cerca_normativa`).
2. Metadati della collezione Qdrant: modello di embedding e versione del testo.
3. L'ingestion rifà la collezione quando modello o versione non coincidono (non solo quando cambia il numero di
   punti): la collezione di oggi, senza metadati, viene rifatta da sola al primo `docker compose up`.
4. `cerca_normativa` rifiuta di cercare in una collezione calcolata con un modello diverso da `EMBEDDING_MODEL`.

## Non obiettivi

- **Nessun filtro per versione**: c'è una sola versione del testo.
- `fonte` non cambia (la citazione resta "D.Lgs. 81/2008, art. 73, comma 4").
- Nessuna gestione di più versioni insieme nella stessa collezione.

## Approcci considerati

| Approccio | Scelto? | Perché |
|---|---|---|
| **A. Versione = data del testo consolidato letta dall'XML** (`FRBRExpression/FRBRdate`, oggi `2026-04-07`); metadati nella collezione Qdrant | **sì** (Diego) | Il dato viene dal file: non può andare fuori sincronia. I metadati stanno con i vettori: sopravvivono e spariscono con la collezione |
| B. Versione = data di vigenza 2026-11-30 | no (Diego) | Non è nell'XML (solo nell'URL di download e nel README): andrebbe scritta a mano nel codice o in una variabile e potrebbe diventare falsa dopo un nuovo download |
| Metadati in un file accanto alla collezione | no | Si separano dai vettori: ricreando il volume di Qdrant il file direbbe il falso |

La data di vigenza 2026-11-30 resta nel README (`data/raw/README.md`, requisito della traccia).

## Come (decisioni)

- **`parse.py`**: `Decreto` ha un nuovo campo `versione: str` (ISO `AAAA-MM-GG`), letto da
  `FRBRExpression/FRBRdate/@date`. Se manca o non è una data valida, la lettura si ferma con un errore chiaro
  (scelta di Claude: meglio fermare l'ingestion che scrivere frammenti senza versione).
- **`chunk.py`**: `Frammento` ha il campo `versione` (dopo `url`, ultimo del contratto), uguale per tutti i
  frammenti; arriva nel payload con `asdict` come gli altri.
- **`index.py`**: la collezione si crea con
  `metadata={"modello_embedding": <EMBEDDING_MODEL>, "versione": <versione>}`.
  `collezione_completa` diventa vera solo se esiste **e** numero di punti, `modello_embedding` e `versione`
  coincidono. Altrimenti si rifà (comportamento attuale per le collezioni incomplete). Il riepilogo finale stampa
  anche modello e versione.
- **`search.py`**: prima dell'embedding della domanda legge i metadati della collezione. Se `modello_embedding`
  manca o è diverso da `EMBEDDING_MODEL` → `SERVIZIO_NON_DISPONIBILE` con un messaggio che dice quale modello è
  registrato, quale è configurato e di rieseguire l'ingestion. Costo: una richiesta a Qdrant per ricerca
  (millisecondi, contro i secondi dell'embedding). La versione **non** si controlla nella ricerca: arriva già
  nel payload di ogni risultato.
- **Contratto** (`docs/contratti.md`, sezione 1, letto da `origin/main`): nuovo campo `versione` (string, data
  ISO del testo consolidato da cui viene il frammento) nell'esempio e nella tabella "Note sui campi". Branch
  separato `docs/contratto-versione` da `origin/main`, PR a parte, come le modifiche precedenti.
- **`requirements.txt`**: alzare il minimo di `qdrant-client` alla prima versione che supporta `metadata` in
  `create_collection` (verificare quale).
- **README**: `retrieval/README.md` (payload, idempotenza, nuovo errore della ricerca) e `data/raw/README.md`
  (da dove viene la versione).

## Vincoli

- TDD (test prima del codice), test esistenti tutti verdi.
- Va fatto **prima** delle misure della fase 1 del compito 8: le misure si fanno sulla collezione definitiva.
  I casi di `retrieval/valutazione/casi.py` non cambiano.
- Il server Qdrant è `qdrant/qdrant:latest`: supporta i metadati della collezione; da confermare nella prova sul
  sistema vero.

## Lasciato a chi scrive il piano

- Dove si trovano i metadati in `CollectionInfo` di `qdrant-client` 1.20 e se il Qdrant in memoria dei test li
  conserva (se no, come provarli).
- Versione minima di `qdrant-client` da mettere in `requirements.txt`.
- Testo esatto dei messaggi d'errore.

# Piano: versione del testo e modello di embedding nei metadati

> **Per chi esegue:** SKILL OBBLIGATORIA: superpowers:executing-plans (scelta di Diego: in questa sessione,
> passo per passo, **pausa alla fine di ogni Task** con riepilogo). I passi usano le caselle (`- [ ]`).

**Obiettivo:** ogni frammento porta la `versione` del testo (data del consolidato letta dall'XML) e la collezione
Qdrant registra modello di embedding e versione; l'ingestion rifà la collezione se non coincidono, la ricerca
rifiuta un modello diverso da `EMBEDDING_MODEL`.

**Architettura:** `parse.py` legge la data e la mette in `Decreto.versione`; `crea_frammenti` la copia in ogni
`Frammento` (campo con predefinito `None`, così le funzioni sui singoli articoli e i loro test non cambiano);
`index.py` crea la collezione con `metadata` e la considera completa solo se numero di punti **e** metadati
coincidono; `search.py` confronta il modello registrato con `EMBEDDING_MODEL` prima dell'embedding della domanda.

**Tecnologie:** Python 3.12, qdrant-client (`metadata` in `create_collection` da **1.16.0**, verificato: 1.15.1
non ce l'ha; il Qdrant in memoria dei test lo conserva in `get_collection(nome).config.metadata`), pytest.

**Design:** [`2026-12-10-metadati-versione-modello-design.md`](2026-12-10-metadati-versione-modello-design.md)
(approvato da Diego il 2026-12-10).

## Vincoli globali

- Versione = `FRBRdate/@date` di `akomaNtoso/act/meta/identification/FRBRExpression` (oggi `2026-04-07`).
  **Attenzione:** nel file ci sono **56** `FRBRExpression` (una per allegato): usare il percorso esplicito
  dall'`act`, mai `.//FRBRExpression`.
- Chiavi dei metadati della collezione: `"modello_embedding"` e `"versione"`. Nome del campo dei frammenti e del
  contratto: `versione` (string, ISO `AAAA-MM-GG`).
- Nessun filtro per versione; `fonte` invariata.
- Regola 5 di CLAUDE.md: `cerca_normativa` non solleva eccezioni; il modello diverso è `SERVIZIO_NON_DISPONIBILE`.
- Il contratto si modifica **da `origin/main`** (la copia locale di `docs/contratti.md` è vecchia), su
  `docs/contratto-versione`. Push e PR solo con un sì esplicito di Diego.
- Nomi, commenti e messaggi in italiano, type hint; ogni test nuovo visto fallire prima.
- Test: `.venv/Scripts/python -m pytest retrieval/tests -q` (il 2026-12-10, dopo `d510573`: **224 passed,
  4 skipped**; da riverificare all'inizio).
- Ordine rispetto al compito 8: questo piano si esegue **prima** dei Task 2–4 del piano della fase 1
  (`2026-12-10-valutazione-ricerca-piano.md`), così la misura vera si fa sulla collezione definitiva. Il vincolo
  "non si cambia `search.py`" di quel piano vale per quel piano, non per questo.

## Punti da sorvegliare (non coperti da un test dedicato oltre a quelli indicati)

1. **Qdrant del container che non conserva i metadati** (versione vecchia dell'immagine): `collezione_completa`
   sarebbe sempre falsa e ogni `docker compose up` rifarebbe 2.322 embedding. Si verifica nel Task 6 (la seconda
   ingestion deve dire "già completa").
2. **Data presa dall'allegato sbagliato**: coperta dal test sul file vero (Task 1, `2026-04-07`) più il percorso
   esplicito.
3. **`EMBEDDING_MODEL` scritto diversamente** (maiuscole, prefisso): il confronto è esatto, di proposito; il
   messaggio deve mostrare **entrambi** i nomi, così si capisce subito (test nel Task 4).
4. **Collezione creata prima di questa modifica** (senza metadati): l'ingestion la rifà (Task 3), la ricerca dà un
   messaggio chiaro invece di un errore tecnico (Task 4).
5. **Ingestion interrotta a metà**: i metadati ci sono già dal primo lotto, ma il numero di punti no → si rifà
   (test esistente `test_ricrea_se_incompleta`, deve restare verde).

---

### Task 1: `parse.py` legge la versione

**File:**
- Modifica: `retrieval/ingest/parse.py` (`Decreto`, `leggi_decreto`)
- Test: `retrieval/tests/test_parse.py`, `retrieval/tests/test_parse_decreto.py`
- Modifica (solo adeguamento): `retrieval/tests/test_chunk.py` (i due `Decreto(...)` di `test_crea_frammenti_ordine`
  e `test_id_ripetuti_errore`: aggiungere `versione="2026-04-07"`)

**Interfacce:**
- Produce: `Decreto.versione: str` (campo obbligatorio, dopo `avvisi`), ISO `AAAA-MM-GG`.
  `leggi_decreto(percorso)` solleva `ValueError` se la data manca o non è valida; il messaggio nomina il file e
  il tag (`FRBRExpression/FRBRdate`).

- [ ] **Passo 1: verificare il punto di partenza.** `.venv/Scripts/python -m pytest retrieval/tests -q` e annotare
  il numero di test.
- [ ] **Passo 2: adeguare l'aiuto `_decreto` di `test_parse.py`** con un parametro `versione: str | None =
  "2026-04-07"`: se non è `None` scrive
  `<meta><identification><FRBRExpression><FRBRdate date="{versione}" name=""/></FRBRExpression></identification></meta>`
  come primo figlio di `<act>`; se è `None` non scrive `<meta>`.
- [ ] **Passo 3: scrivere i test che falliscono.**

```python
def test_versione_letta_dal_meta(tmp_path: Path) -> None:
    percorso = _decreto(tmp_path, _capitolo("Titolo I", "PRINCIPI COMUNI Capo I Disposizioni generali", "1"))
    assert leggi_decreto(percorso).versione == "2026-04-07"

def test_versione_mancante_errore(tmp_path: Path) -> None:
    percorso = _decreto(tmp_path, _capitolo(...stesso...), versione=None)
    with pytest.raises(ValueError, match="FRBRdate"):
        leggi_decreto(percorso)

def test_versione_non_valida_errore(tmp_path: Path) -> None:
    percorso = _decreto(tmp_path, _capitolo(...stesso...), versione="2026-13-45")
    with pytest.raises(ValueError, match="2026-13-45"):
        leggi_decreto(percorso)
```

  In `test_parse_decreto.py`: `test_versione_del_file_vero(decreto)` → `decreto.versione == "2026-04-07"`.
  (Usare per `_capitolo` gli stessi argomenti dei test `leggi_decreto` già presenti.)
- [ ] **Passo 4: eseguirli e vederli fallire** (`AttributeError`/`TypeError` su `versione`).
- [ ] **Passo 5: implementare** `_leggi_versione(radice: ET.Element, percorso: Path) -> str` in `parse.py`:
  `radice.find(...)` con il percorso esplicito `act/meta/identification/FRBRExpression/FRBRdate` (tag con
  `_tag`), attributo `date`, validato con `datetime.date.fromisoformat` e restituito come `.isoformat()`.
  `leggi_decreto` la chiama e la passa a `Decreto`. Aggiungere `versione` nella stampa di `main` (una riga).
- [ ] **Passo 6: tutta la suite verde.**
- [ ] **Passo 7: commit** `retrieval: versione del testo letta dall'XML (Decreto.versione)`.

### Task 2: `versione` in ogni frammento

**File:**
- Modifica: `retrieval/ingest/chunk.py` (`Frammento`, `crea_frammenti`, docstring)
- Modifica: `retrieval/tests/finti.py` (`frammento(...)` passa `versione="2026-04-07"`)
- Test: `retrieval/tests/test_chunk.py`, `retrieval/tests/test_chunk_decreto.py`, `retrieval/tests/test_search.py`
  (`CAMPI` + `"versione"`)

**Interfacce:**
- Consuma: `Decreto.versione` (Task 1).
- Produce: `Frammento.versione: str | None = None`, **ultimo campo** (dopo `url`, come nel contratto).
  `crea_frammenti` restituisce frammenti con `versione == decreto.versione` (via `dataclasses.replace`);
  `frammenti_articolo`/`frammenti_allegato` restano invariati (`versione=None`). Commento accanto al campo: perché
  il predefinito (i frammenti senza versione esistono solo dentro `chunk.py`, mai in Qdrant).

- [ ] **Passo 1: test che falliscono.**
  - `test_chunk.py::test_crea_frammenti_versione`: un `Decreto` con un articolo e un allegato e
    `versione="2026-04-07"` → `{f.versione for f in crea_frammenti(decreto)} == {"2026-04-07"}`.
  - `test_chunk_decreto.py::test_versione_in_tutti` → tutti i frammenti del file vero hanno `"2026-04-07"`.
  - `test_search.py`: `CAMPI` con `"versione"` (`test_risultato_ha_i_campi_del_frammento` deve fallire).
- [ ] **Passo 2: vederli fallire.**
- [ ] **Passo 3: implementare** il campo e la copia in `crea_frammenti`; aggiornare `finti.frammento`.
- [ ] **Passo 4: tutta la suite verde** (in particolare `test_comma_semplice` resta uguale grazie al predefinito,
  `test_payload_uguale_ad_asdict` include la versione).
- [ ] **Passo 5: commit** `retrieval: campo versione nei frammenti`.

### Task 3: metadati della collezione e completezza in `index.py`

**File:**
- Modifica: `retrieval/embedding.py` (costante), `retrieval/ingest/index.py`, `retrieval/tests/conftest.py`
  (`ambiente_vero`), `retrieval/requirements.txt` (`qdrant-client>=1.16`)
- Modifica: `retrieval/tests/finti.py` (`METADATI_FINTI`)
- Test: `retrieval/tests/test_index.py`, `retrieval/tests/test_search.py` (fixture `servizi_finti`)

**Interfacce:**
- Produce:
  - `embedding.METADATO_MODELLO: str = "modello_embedding"` (in `embedding.py` perché lo usano sia `index.py` sia
    `search.py`, e `search.py` non deve importare la catena dell'ingestion).
  - `index.METADATO_VERSIONE: str = "versione"`.
  - `index.metadati_collezione(modello: str, versione: str) -> dict[str, str]`.
  - `index.collezione_completa(client, nome, attesi: int, metadati: dict[str, str]) -> bool`: esiste **e**
    `count == attesi` **e** `(get_collection(nome).config.metadata or {}) == metadati`.
  - `index.indicizza(frammenti, client, nome, embedding=calcola_embedding, ricrea=False, lotto=DIMENSIONE_LOTTO,
    *, metadati: dict[str, str]) -> int`: `metadati` obbligatorio e solo per nome (non si può dimenticare);
    `_crea_collezione(client, nome, dimensione, metadati)` passa `metadata=metadati`.
  - `finti.METADATI_FINTI = {"modello_embedding": "modello-finto", "versione": "2026-04-07"}`.

- [ ] **Passo 1: adeguare le chiamate esistenti** a `indicizza` (10 in `test_index.py`, 1 in `test_search.py`)
  con `metadati=METADATI_FINTI`. Nella fixture `servizi_finti` aggiungere anche
  `monkeypatch.setenv("EMBEDDING_MODEL", METADATI_FINTI["modello_embedding"])` (serve dal Task 4).
- [ ] **Passo 2: test che falliscono** in `test_index.py`:

```python
def test_metadati_nella_collezione(client):
    indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, metadati=METADATI_FINTI)
    assert client.get_collection("prova").config.metadata == METADATI_FINTI

def test_metadati_collezione():
    assert metadati_collezione("bge", "2026-04-07") == {"modello_embedding": "bge", "versione": "2026-04-07"}

@pytest.mark.parametrize("chiave", ["modello_embedding", "versione"])
def test_ricrea_se_metadati_diversi(client, contatore, chiave):
    indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, metadati=METADATI_FINTI)
    altri = {**METADATI_FINTI, chiave: "diverso"}
    assert indicizza(FRAMMENTI_FINTI, client, "prova", contatore["funzione"], metadati=altri) == 5
    assert client.get_collection("prova").config.metadata == altri

def test_ricrea_se_collezione_senza_metadati(client):
    # Come la collezione di prima di questa modifica: stessi 5 punti, nessun metadato.
    client.create_collection("prova", vectors_config=VectorParams(size=5, distance=Distance.COSINE))
    client.upsert("prova", points=[PointStruct(id=id_punto(f.id), vector=v, payload=asdict(f))
                                   for f, v in zip(FRAMMENTI_FINTI, embedding_finto([f.testo for f in FRAMMENTI_FINTI]))])
    assert indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, metadati=METADATI_FINTI) == 5
```

  `test_salta_se_completa` resta com'è (stessi metadati → 0).
- [ ] **Passo 3: vederli fallire.**
- [ ] **Passo 4: implementare** costanti, `metadati_collezione`, `collezione_completa`, `indicizza`,
  `_crea_collezione`. In `main`: tenere il `Decreto` in una variabile, calcolare
  `metadati_collezione(variabile_obbligatoria("EMBEDDING_MODEL"), decreto.versione)`, passarlo a `indicizza` e
  stampare nel riepilogo `Modello: <modello>. Versione del testo: <versione>.`. Aggiornare il docstring del modulo
  (paragrafo "Idempotenza": completa = stesso numero di punti **e** stessi metadati; `--ricrea` serve solo per un
  cambio di chunking che non cambia il numero).
- [ ] **Passo 5: `conftest.ambiente_vero`**: `_frammenti_attesi()` diventa `_decreto_vero() -> tuple[int, str]`
  (numero di frammenti e versione, sempre con `functools.cache`) e `collezione_completa` riceve
  `metadati_collezione(_AMBIENTE_ORIGINALE["EMBEDDING_MODEL"], versione)`. Messaggio dello skip: "assente,
  incompleta o con metadati diversi".
- [ ] **Passo 6: `requirements.txt`**: `qdrant-client>=1.16` con il motivo nel commento (metadati della collezione).
- [ ] **Passo 7: tutta la suite verde.**
- [ ] **Passo 8: commit** `retrieval: modello e versione nei metadati della collezione`.

### Task 4: `cerca_normativa` controlla il modello

**File:**
- Modifica: `retrieval/search.py` (`_cerca`, docstring del modulo)
- Test: `retrieval/tests/test_search.py`

**Interfacce:**
- Consuma: `embedding.METADATO_MODELLO` (Task 3).
- Produce: in `_cerca`, dopo `collection_exists` e **prima** di `calcola_embedding`: modello registrato =
  `(client.get_collection(nome).config.metadata or {}).get(METADATO_MODELLO)`, configurato =
  `variabile_obbligatoria("EMBEDDING_MODEL")`. Se diversi → `raise ErroreServizio(...)` (diventa
  `SERVIZIO_NON_DISPONIBILE` con il messaggio, come oggi per la collezione inesistente). Due messaggi:
  - registrato `None`: `"La collezione {nome} non indica il modello di embedding con cui è stata calcolata: eseguire di nuovo l'ingestion (python -m retrieval.ingest.index)."`
  - diverso: `"La collezione {nome} è stata calcolata con il modello '{registrato}', ma EMBEDDING_MODEL è '{configurato}': eseguire di nuovo l'ingestion (python -m retrieval.ingest.index) oppure correggere EMBEDDING_MODEL."`

- [ ] **Passo 1: test che falliscono.**

```python
def test_modello_diverso(monkeypatch):
    monkeypatch.setenv("EMBEDDING_MODEL", "altro-modello")
    messaggio = _servizio_non_disponibile(cerca_normativa("formazione"))
    assert "modello-finto" in messaggio and "altro-modello" in messaggio and "ingestion" in messaggio

def test_collezione_senza_modello(monkeypatch):
    client = QdrantClient(":memory:")
    client.create_collection("prova", vectors_config=VectorParams(size=5, distance=Distance.COSINE))
    monkeypatch.setattr(search, "_crea_client", lambda: client)
    assert "ingestion" in _servizio_non_disponibile(cerca_normativa("formazione"))

def test_modello_controllato_prima_dell_embedding(monkeypatch):
    # Con il modello sbagliato LM Studio non va nemmeno chiamato.
    monkeypatch.setenv("EMBEDDING_MODEL", "altro-modello")
    def embedding_vietato(testi, timeout):
        raise AssertionError("embedding chiamato")
    monkeypatch.setattr(search, "calcola_embedding", embedding_vietato)
    assert "altro-modello" in _servizio_non_disponibile(cerca_normativa("formazione"))
```

- [ ] **Passo 2: vederli fallire.**
- [ ] **Passo 3: implementare** il controllo; aggiornare il docstring del modulo (elenco dei passi e
  `EMBEDDING_MODEL` usata anche per il controllo).
- [ ] **Passo 4: tutta la suite verde.**
- [ ] **Passo 5: commit** `retrieval: cerca_normativa rifiuta una collezione calcolata con un altro modello`.

### Task 5: contratto (`docs/contratto-versione`)

**File:**
- Modifica: `docs/contratti.md` **sul branch `docs/contratto-versione` creato da `origin/main`**

- [ ] **Passo 1:** `git switch -c docs/contratto-versione origin/main` (il lavoro di `retrieval/indicizzazione` è
  tutto committato: controllare con `git status` prima).
- [ ] **Passo 2:** sezione 1: nell'esempio JSON aggiungere `"versione": "2026-04-07"` dopo `"url"`; nella tabella
  "Note sui campi" una riga: `versione` | string | data (ISO `AAAA-MM-GG`) del testo consolidato da cui viene il
  frammento (ultima modifica incorporata, letta dall'XML di Normattiva); uguale per tutti i frammenti; non è un
  filtro.
- [ ] **Passo 3:** commit `docs: campo versione nei risultati di cerca_normativa`; tornare su
  `retrieval/indicizzazione`. **Niente push**: chiedere a Diego.

### Task 6: documentazione e prova sul sistema vero

**File:**
- Modifica: `retrieval/README.md` (payload con `versione`, metadati della collezione, idempotenza, nuovo errore
  della ricerca, `qdrant-client>=1.16`), `data/raw/README.md` (la colonna "Ultima modifica incorporata" è il valore
  di `versione` e da dove si legge), `retrieval/docs/HANDOFF.md` (sessione, stato, PR del contratto da aprire)

- [ ] **Passo 1: README** aggiornati.
- [ ] **Passo 2: prova sul sistema vero** (servono Docker e LM Studio con bge-m3: **con Diego**), con i comandi
  della sezione "Prova sul sistema vero" di `retrieval/README.md`:
  1. `docker compose up -d qdrant`, poi ingestion: deve **rifare** la collezione da sola (non ha metadati) e
     stampare `Modello: text-embedding-bge-m3. Versione del testo: 2026-04-07.`;
  2. seconda ingestion: `già completa` (verifica il punto 1 da sorvegliare);
  3. `curl -s http://localhost:6333/collections/$QDRANT_COLLECTION` mostra i due metadati;
  4. `cerca_normativa("formazione carrello elevatore")` con `EMBEDDING_MODEL` giusto: risultati con
     `versione`; con `EMBEDDING_MODEL=altro`: `SERVIZIO_NON_DISPONIBILE` con i due nomi;
  5. suite completa con le variabili vere: i 4 test di `test_sistema_vero.py` **passed**, non skipped.
- [ ] **Passo 3: commit** `retrieval: documentazione di versione e metadati della collezione`.

# Piano: indicizzazione (`index.py`) e ricerca vera (`cerca_normativa`)

> **Per chi esegue:** usare `superpowers:executing-plans` **in questa sessione** (preferenza di Diego: niente
> subagenti per il lavoro), con **pausa alla fine di ogni Task**. I passi usano le caselle (`- [ ]`).

**Obiettivo:** trasformare i 2.322 frammenti di `chunk.py` in vettori `bge-m3` dentro Qdrant (idempotente) e
sostituire il mock di `cerca_normativa` con la ricerca vera, senza cambiare il contratto.

**Architettura:** un modulo comune (`retrieval/embedding.py`) chiama `/v1/embeddings` di LM Studio; `index.py`
scrive i frammenti in una collezione Qdrant con point id `uuid5` e payload `asdict(frammento)`; `search.py` tiene
le parti VERE del mock e sostituisce `_cerca` con embedding della domanda + `query_points` filtrato. I test usano
`QdrantClient(":memory:")` e un embedding finto; pochi test sul sistema vero si saltano da soli.

**Tecnologie:** Python 3.12, `qdrant-client`, `httpx`, LM Studio (`text-embedding-bge-m3`), Qdrant in Docker,
pytest.

**Design:** `retrieval/docs/2026-12-08-indicizzazione-ricerca-design.md` (approvato da Diego il 2026-12-08).
Contratto: `git show origin/main:docs/contratti.md` (sezione 1), **non** la copia del branch.

## Vincoli globali

- Configurazione solo da variabili d'ambiente, **senza valori predefiniti nel codice** per `EMBEDDING_BASE_URL`,
  `EMBEDDING_MODEL`, `QDRANT_URL`, `QDRANT_COLLECTION`; variabile mancante o vuota → messaggio che la nomina.
- Niente `python-dotenv`, niente SDK `openai`, niente URL `localhost` nel codice (solo nei test sul sistema vero
  e nei comandi del README).
- `SOGLIA_PREDEFINITA = 0.35` (provvisoria); `RETRIEVAL_SOGLIA_PUNTEGGIO` letta a ogni chiamata come oggi.
- `bge-m3`: **nessun prefisso** ai testi; dimensione dei vettori ricavata dal primo embedding, mai scritta.
- Distanza **coseno**; indici `keyword` su `titolo` e `allegato`; payload = `dataclasses.asdict(frammento)`.
- Point id = `str(uuid.uuid5(NAMESPACE_FRAMMENTI, frammento.id))` con
  `NAMESPACE_FRAMMENTI = uuid.uuid5(uuid.NAMESPACE_URL, "dlgs81_2008")`.
- `cerca_normativa` non solleva **mai** eccezioni; firma, campi e codici di errore del contratto invariati.
- `punteggio` = `round(max(score, 0.0), 2)`; soglia applicata nel codice, non con `score_threshold`.
- `LIMITE_CARATTERI = 1500` resta in `chunk.py`, invariato.
- Lingua: commenti, messaggi e nomi in italiano; type hint; commit `retrieval: <cosa fa>` con la riga
  `Co-Authored-By`.
- Il mock resta in `main`: **niente push né PR** in questo piano senza l'ok esplicito di Diego (la PR arriva
  dopo il compito 7).
- Test: `.venv/Scripts/python -m pytest retrieval/tests -q`; test di regressione aggiunti dopo il codice
  "rotti apposta" per vederli fallire.

## Attenzione in revisione

1. **LM Studio risponde con meno vettori dei testi, o in ordine diverso** → `ErroreEmbedding` se il numero non
   torna; ordine ricostruito dal campo `index` (test nel Task 1).
2. **Variabile impostata ma vuota o di soli spazi** (`EMBEDDING_MODEL=`) → trattata come mancante (Task 1).
3. **`EMBEDDING_BASE_URL` con la barra finale** (`.../v1/`) → URL `.../v1/embeddings`, senza `//` (Task 1).
4. **Ingestion interrotta a metà e rilanciata** → collezione incompleta ricreata da zero, non saltata (Task 2).
5. **Collezione esistente ma incompatibile** (es. vettori di dimensione diversa dopo un cambio di modello) →
   `query_points` solleva, `cerca_normativa` restituisce `SERVIZIO_NON_DISPONIBILE` (Task 3).

---

### Task 1: dipendenze, configurazione ed embedding

**File:**
- Crea: `retrieval/requirements.txt`, `retrieval/configurazione.py`, `retrieval/embedding.py`
- Crea: `retrieval/tests/test_embedding.py`
- Modifica: `retrieval/tests/conftest.py` (variabili da pulire)

**Interfacce prodotte:**
- `retrieval/configurazione.py`: `class ErroreConfigurazione(Exception)`;
  `variabile_obbligatoria(nome: str) -> str` (valore senza spazi agli estremi; mancante o vuota →
  `ErroreConfigurazione` con messaggio
  `f"Variabile d'ambiente {nome} mancante o vuota: impostarla nel file .env (vedi .env.example)."`).
- `retrieval/embedding.py`: `class ErroreEmbedding(Exception)`; `TIMEOUT_INGESTIONE: float = 120.0`;
  `TIMEOUT_RICERCA: float = 15.0`;
  `calcola_embedding(testi: list[str], timeout: float = TIMEOUT_INGESTIONE) -> list[list[float]]`.

- [ ] **Passo 1: dipendenze.** `retrieval/requirements.txt` con `qdrant-client>=1.12` e `httpx>=0.27`, e un
  commento in testa (servono a `ingest` e al server MCP di Federica). Installare:
  `.venv/Scripts/python -m pip install -r retrieval/requirements.txt`.
  Atteso: `.venv/Scripts/python -c "import qdrant_client, httpx"` senza errori.

- [ ] **Passo 2: `conftest.py`.** Aggiungere a `_VARIABILI_RETRIEVAL` `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`,
  `QDRANT_URL`, `QDRANT_COLLECTION` (`RETRIEVAL_MOCK_GUASTO` resta fino al Task 3).

- [ ] **Passo 3: test che falliscono** in `retrieval/tests/test_embedding.py`. Una fixture imposta
  `EMBEDDING_BASE_URL=http://lm:1234/v1/` (con la barra) e `EMBEDDING_MODEL=modello-finto`; un finto `httpx.post`
  (con `monkeypatch.setattr(embedding.httpx, "post", ...)`) registra URL, `json` e `timeout` e restituisce un
  `httpx.Response(..., request=httpx.Request("POST", url))`.

  ```python
  def test_variabile_obbligatoria_mancante_o_vuota(monkeypatch):
      monkeypatch.setenv("QDRANT_URL", "   ")
      with pytest.raises(ErroreConfigurazione, match="QDRANT_URL"):
          variabile_obbligatoria("QDRANT_URL")
      monkeypatch.delenv("QDRANT_URL")
      with pytest.raises(ErroreConfigurazione, match="QDRANT_URL"):
          variabile_obbligatoria("QDRANT_URL")

  def test_variabile_obbligatoria_toglie_spazi(monkeypatch):
      monkeypatch.setenv("QDRANT_URL", " http://q:6333 ")
      assert variabile_obbligatoria("QDRANT_URL") == "http://q:6333"

  def test_richiesta_inviata(...):      # url == "http://lm:1234/v1/embeddings" (niente "//"),
                                        # json == {"model": "modello-finto", "input": ["a", "b"]}, timeout == 120.0
  def test_timeout_passato(...):        # calcola_embedding(["a"], timeout=15.0) → timeout == 15.0
  def test_ordine_dal_campo_index(...): # data = [{"index": 1, "embedding": [0, 1]}, {"index": 0, "embedding": [1, 0]}]
                                        # → [[1, 0], [0, 1]]
  def test_lista_vuota_nessuna_chiamata(...):  # calcola_embedding([]) == [] e httpx.post mai chiamato
  def test_variabile_mancante(...):     # senza EMBEDDING_MODEL → ErroreConfigurazione con "EMBEDDING_MODEL"
  @pytest.mark.parametrize("risposta", [
      httpx.Response(500, text="errore"),                                  # errore HTTP
      httpx.Response(200, text="non json"),                                # JSON non valido
      httpx.Response(200, json={"data": [{"index": 0, "embedding": [1]}]}),  # 1 vettore per 2 testi
      httpx.Response(200, json={"niente": []}),                            # manca "data"
  ])
  def test_risposta_non_valida(risposta, ...):  # calcola_embedding(["a", "b"]) → ErroreEmbedding
  def test_servizio_irraggiungibile(...):       # il finto post solleva httpx.ConnectError("rifiutata")
                                                # → ErroreEmbedding con "non raggiungibile" nel messaggio
  ```

- [ ] **Passo 4:** `.venv/Scripts/python -m pytest retrieval/tests/test_embedding.py -q`. Atteso: FAIL
  (`ModuleNotFoundError: retrieval.configurazione`).

- [ ] **Passo 5: codice.** `configurazione.py` e `embedding.py` con le interfacce sopra. In `calcola_embedding`:
  `rstrip("/")` sull'URL base; variabili lette **a ogni chiamata**; `httpx.post(..., timeout=timeout)` +
  `raise_for_status()`; `httpx.HTTPError` → `ErroreEmbedding` "non raggiungibile" con l'URL; JSON non valido,
  `data` mancante o numero di vettori diverso da `len(testi)` → `ErroreEmbedding` "risposta non valida";
  ordinamento per `index`. Commento sui due timeout (una domanda dell'utente non deve restare appesa).

- [ ] **Passo 6:** stessa suite del Passo 4 → PASS; poi tutta la suite (`-q`) → 184 + i nuovi, tutti verdi.

- [ ] **Passo 7: commit.** `git add retrieval/requirements.txt retrieval/configurazione.py retrieval/embedding.py
  retrieval/tests/test_embedding.py retrieval/tests/conftest.py` →
  `retrieval: configurazione ed embedding con LM Studio (bge-m3)`.

### Task 2: `index.py` (scrittura idempotente in Qdrant)

**File:**
- Crea: `retrieval/ingest/index.py`, `retrieval/tests/finti.py`, `retrieval/tests/test_index.py`
- Modifica: `retrieval/README.md` (sezione "Indicizzazione": comando, variabili, idempotenza, `--ricrea`)

**Interfacce:**
- Usa: `calcola_embedding`, `TIMEOUT_INGESTIONE`, `ErroreEmbedding` (Task 1); `variabile_obbligatoria`,
  `ErroreConfigurazione` (Task 1); `Frammento`, `crea_frammenti` (`chunk.py`); `leggi_decreto`,
  `PERCORSO_PREDEFINITO` (`parse.py`).
- Produce (`retrieval/ingest/index.py`):
  - `NAMESPACE_FRAMMENTI: uuid.UUID`, `DIMENSIONE_LOTTO: int = 32`
  - `id_punto(id_frammento: str) -> str`
  - `collezione_completa(client: QdrantClient, nome: str, attesi: int) -> bool` (esiste **e**
    `client.count(nome, exact=True).count == attesi`)
  - `indicizza(frammenti: list[Frammento], client: QdrantClient, nome: str, embedding: Callable[[list[str]],
    list[list[float]]] = calcola_embedding, ricrea: bool = False, lotto: int = DIMENSIONE_LOTTO) -> int`:
    numero di punti scritti, **0 se la collezione era già completa**
  - `main(argv: list[str] | None = None) -> None`: `python -m retrieval.ingest.index [percorso] [--ricrea]`
- Produce (`retrieval/tests/finti.py`, usato anche dal Task 3):
  - `PAROLE_FINTE = ("formazione", "attrezzature", "rumore", "valori")`
  - `embedding_finto(testi: list[str]) -> list[list[float]]`: per ogni testo
    `[float(p in testo.lower()) for p in PAROLE_FINTE] + [0.1]` (lo `0.1` evita il vettore nullo; così i
    punteggi si calcolano a mano)
  - `frammento(id: str, testo: str, titolo: str | None = None, allegato: str | None = None) -> Frammento`
    (gli altri campi `None`, `fonte` = `f"fonte di {id}"`)
  - `FRAMMENTI_FINTI: list[Frammento]`: `art37_c1` (titolo `"I"`, "formazione dei lavoratori"),
    `art73_c4` (titolo `"III"`, "formazione sulle attrezzature"), `art190_c1` (titolo `"VIII"`, "rumore"),
    `allVI_p1` (allegato `"VI"`, "attrezzature di lavoro"), `allXLIII-ter_p1` (allegato `"XLIII-ter"`,
    "valori limite")

- [ ] **Passo 1: test che falliscono** in `retrieval/tests/test_index.py` (client `QdrantClient(":memory:")` in
  una fixture; un embedding "contatore" che avvolge `embedding_finto` e conta le chiamate):

  ```python
  def test_id_punto_stabile_e_uuid():
      assert id_punto("art73_c4") == id_punto("art73_c4") != id_punto("art73_c5")
      assert uuid.UUID(id_punto("art73_c4")).version == 5

  def test_indicizza_crea_collezione(client):
      assert indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto, lotto=2) == 5
      assert client.count("prova", exact=True).count == 5
      assert client.get_collection("prova").config.params.vectors.size == 5   # 4 parole + 1, ricavata
      assert client.get_collection("prova").config.params.vectors.distance == Distance.COSINE

  def test_payload_uguale_ad_asdict(client):
      indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto)
      (punto,) = client.retrieve("prova", [id_punto("art73_c4")], with_payload=True)
      assert punto.payload == asdict(FRAMMENTI_FINTI[1])

  def test_lotti(client):               # 5 frammenti, lotto=2 → embedding chiamato 3 volte
  def test_salta_se_completa(client):   # seconda chiamata → 0 e embedding mai chiamato
  def test_ricrea_se_incompleta(client):
      indicizza(FRAMMENTI_FINTI[:3], client, "prova", embedding_finto)   # "interrotta" a 3 punti
      assert indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto) == 5
      assert client.count("prova", exact=True).count == 5
  def test_ricrea_forzata(client):      # completa + ricrea=True → 5 e embedding chiamato di nuovo
  def test_conteggio_finale_sbagliato(client):  # 2 frammenti scritti a mano con lo stesso id (crea_frammenti
                                        # lo impedirebbe) → 1 solo punto → RuntimeError con "1" e "2"
  def test_main_senza_variabili():      # pytest.raises(SystemExit, match="QDRANT_URL"): main([]); le variabili
                                        # si leggono PRIMA di leggere il decreto (errore subito, non dopo 2 s)
  ```

- [ ] **Passo 2:** `.venv/Scripts/python -m pytest retrieval/tests/test_index.py -q` → FAIL (modulo assente).

- [ ] **Passo 3: codice** in `retrieval/ingest/index.py`, seguendo il flusso del design §5.5. Collezione creata
  **dopo** il primo lotto di embedding (serve la dimensione) con `VectorParams(size=..., distance=Distance.COSINE)`
  e `create_payload_index(..., field_schema=PayloadSchemaType.KEYWORD)` su `titolo` e `allegato`; punti
  `PointStruct(id=id_punto(f.id), vector=..., payload=asdict(f))`; conteggio finale diverso → `RuntimeError`.
  `main`: legge `QDRANT_URL` e `QDRANT_COLLECTION` con `variabile_obbligatoria`, `crea_frammenti(leggi_decreto(
  percorso))` (il `ValueError` sugli id ripetuti passa), stampa il riepilogo (frammenti, punti scritti o "già
  completa", dimensione, tempo); `ErroreConfigurazione` ed `ErroreEmbedding` → `SystemExit(f"Errore: {e}")`.
  Docstring in testa che spiega idempotenza e `--ricrea`.

- [ ] **Passo 4:** stessa suite → PASS; poi tutta la suite → verde.

- [ ] **Passo 5: README.** Sezione "Indicizzazione" in `retrieval/README.md`: cosa fa, comando, variabili,
  regola "salta solo se completa" e `--ricrea`, limiti noti (design §9). I comandi per il sistema vero si
  aggiungono nel Task 5.

- [ ] **Passo 6: commit** dei tre file nuovi + README → `retrieval: index.py, embedding in Qdrant idempotente`.

### Task 3: `cerca_normativa` vera

**File:**
- Modifica: `retrieval/search.py` (tolte le parti FINTE, nuovo `_cerca`, `try/except` di sicurezza)
- Modifica: `retrieval/tests/test_search.py`, `retrieval/tests/conftest.py`
- Modifica: `retrieval/README.md` (sezione del mock → ricerca vera; tabella "Stato")

**Interfacce:**
- Usa: `calcola_embedding`, `TIMEOUT_RICERCA`, `ErroreEmbedding`, `variabile_obbligatoria`,
  `ErroreConfigurazione` (Task 1); `indicizza`, `finti.*` (Task 2, solo nei test).
- Produce (`retrieval/search.py`): `cerca_normativa(query, titolo=None, allegato=None, k=5) -> dict` (firma del
  contratto, invariata); `SOGLIA_PREDEFINITA: float = 0.35`; `class ErroreServizio(Exception)`;
  `_crea_client() -> QdrantClient` (`QdrantClient(url=variabile_obbligatoria("QDRANT_URL"),
  timeout=int(TIMEOUT_RICERCA))`); `_cerca(query: str, titolo: str | None, allegato: str | None, k: int) ->
  list[dict]` (solleva; collezione inesistente → `ErroreServizio` "Collezione ... inesistente: eseguire
  l'ingestion").

- [ ] **Passo 1: test.** In `test_search.py`:
  - una fixture **autouse** `servizi_finti(monkeypatch)`: `QDRANT_COLLECTION=prova`, un `QdrantClient(":memory:")`
    riempito con `indicizza(FRAMMENTI_FINTI, client, "prova", embedding_finto)`,
    `monkeypatch.setattr(search, "_crea_client", lambda: client)` e
    `monkeypatch.setattr(search, "calcola_embedding", lambda testi, timeout: embedding_finto(testi))`;
  - **restano invariati** i test delle righe 11–91 (valori validi, parametri, filtri): devono passare con i
    servizi finti;
  - **si tolgono** i test legati al corpus finto e al guasto simulato (sezioni "Compito 4", "Compito 5", "Compito
    6" e l'import di `_FRAMMENTI`);
  - **nuovi test** (punteggi calcolati a mano con `embedding_finto`):

  ```python
  def test_risultati_ordinati_e_sopra_soglia():
      r = cerca_normativa("formazione")
      assert [x["id"] for x in r["risultati"]] == ["art37_c1", "art73_c4"]
      assert [x["punteggio"] for x in r["risultati"]] == [1.0, 0.71]
      assert set(r["risultati"][0]) == CAMPI

  def test_filtro_titolo(...):          # titolo="III" → solo ["art73_c4"]
  def test_filtro_allegato(...):        # "attrezzature", allegato="VI" → solo ["allVI_p1"], punteggio 1.0
  def test_k_limita(...):               # "formazione", k=1 → ["art37_c1"]
  def test_fuori_tema_nessun_risultato(...):
      # "carbonara" → solo la componente 0.1: punteggio massimo 0.10 < 0.35
      e = cerca_normativa("carbonara")["errore"]
      assert e["codice"] == "NESSUN_RISULTATO" and "0.10 < soglia 0.35" in e["messaggio"]
  def test_allegato_senza_frammenti(...):   # allegato="VII" → NESSUN_RISULTATO, "punteggio massimo 0.00"
  def test_soglia_da_variabile_ambiente(...):  # RETRIEVAL_SOGLIA_PUNTEGGIO=1.01 → NESSUN_RISULTATO, "soglia 1.01"
  @pytest.mark.parametrize("valore", ["abc", "nan", ""])
  def test_soglia_non_numerica_usa_predefinita(...):  # "formazione" → errore None
  def test_punteggio_negativo_diventa_zero(...):  # embedding della query = [-1, 0, 0, 0, -0.1] e soglia "0"
                                                  # → tutti i punteggi >= 0.0
  def test_collezione_inesistente(...):     # QDRANT_COLLECTION=altra → SERVIZIO_NON_DISPONIBILE, "ingestion"
  def test_variabile_mancante(...):         # delenv("QDRANT_COLLECTION") → SERVIZIO_NON_DISPONIBILE, "QDRANT_COLLECTION"
  def test_embedding_non_disponibile(...):  # calcola_embedding solleva ErroreEmbedding("giù")
                                            # → SERVIZIO_NON_DISPONIBILE, risultati []
  def test_qdrant_non_raggiungibile(...):   # _crea_client restituisce un oggetto il cui collection_exists
                                            # solleva ConnectionError → SERVIZIO_NON_DISPONIBILE
  def test_collezione_incompatibile(...):   # embedding della query di dimensione 3 (la collezione ne ha 5)
                                            # → SERVIZIO_NON_DISPONIBILE, nessuna eccezione
  def test_mai_eccezioni(...):              # monkeypatch di search._controlla_parametri che solleva RuntimeError
                                            # → dict con errore SERVIZIO_NON_DISPONIBILE
  def test_parametri_controllati_prima_del_servizio(...):  # delenv("QDRANT_URL"), query "" → PARAMETRI_NON_VALIDI
  ```

- [ ] **Passo 2:** `.venv/Scripts/python -m pytest retrieval/tests/test_search.py -q` → i nuovi FAIL (oggi c'è il
  corpus finto).

- [ ] **Passo 3: codice** in `retrieval/search.py`:
  - togliere `_FRAMMENTI`, `_PAROLE_CHIAVE_FINTE`, `_PAROLE_VUOTE`, `_parole_significative`, `_punteggio`, il
    vecchio `_cerca` e `RETRIEVAL_MOCK_GUASTO`; docstring del modulo: non più "VERSIONE MOCK";
  - `SOGLIA_PREDEFINITA = 0.35` con un commento (da dove viene, design §7, provvisoria);
  - `_cerca`: `client.collection_exists(nome)` → `calcola_embedding([query], timeout=TIMEOUT_RICERCA)` →
    `client.query_points(nome, query=vettore, query_filter=..., limit=k, with_payload=True).points` → payload +
    `punteggio` (vincoli globali); filtro `models.Filter(must=[models.FieldCondition(key=..., match=
    models.MatchValue(value=...))])` o `None`;
  - in `cerca_normativa`, al posto dei passi 3 e 4 attuali: `_cerca` dentro `try`; `ErroreConfigurazione`,
    `ErroreEmbedding`, `ErroreServizio` → `SERVIZIO_NON_DISPONIBILE` con il loro messaggio; qualsiasi altra
    `Exception` → `SERVIZIO_NON_DISPONIBILE` con `"Servizio di ricerca non disponibile (Qdrant o embedding):
    {type(e).__name__}."`;
  - **`try/except` di sicurezza**: il corpo attuale diventa `_cerca_normativa(...)`; `cerca_normativa` lo chiama e
    trasforma qualsiasi eccezione in `SERVIZIO_NON_DISPONIBILE` (con `_risposta(query, titolo, allegato, [], ...)`).
  - Import di `qdrant_client` in cima al file (design §7-bis).

- [ ] **Passo 4:** `test_search.py` → PASS; tutta la suite → verde. `conftest.py`: togliere
  `RETRIEVAL_MOCK_GUASTO` da `_VARIABILI_RETRIEVAL`.

- [ ] **Passo 5: rompere apposta** (test di regressione): (a) togliere `max(..., 0.0)` →
  `test_punteggio_negativo_diventa_zero` fallisce; (b) togliere il `try/except` esterno →
  `test_mai_eccezioni` fallisce. Ripristinare e controllare con `git diff` che il codice sia tornato com'era.

- [ ] **Passo 6: README.** Sezione del mock riscritta come "Ricerca (`cerca_normativa`)": cosa resta, come
  funziona, codici di errore, soglia provvisoria 0,35; tabella "Stato" aggiornata.

- [ ] **Passo 7: commit** `retrieval/search.py`, test, `conftest.py`, README →
  `retrieval: cerca_normativa vera con bge-m3 e Qdrant`.

### Task 4: test sul sistema vero

**File:**
- Crea: `retrieval/tests/test_sistema_vero.py`
- Modifica: `retrieval/tests/conftest.py` (fixture `ambiente_vero`)

**Interfacce:**
- Usa: `cerca_normativa` (Task 3), `collezione_completa` (Task 2), `crea_frammenti`, `leggi_decreto`.
- Produce (`conftest.py`): `_AMBIENTE_ORIGINALE: dict[str, str | None]` (valori letti **all'import** di
  `conftest.py`, prima che `ambiente_pulito` li cancelli); fixture `ambiente_vero(monkeypatch) -> None` che li
  rimette e fa `pytest.skip(...)` se manca una delle quattro variabili, se `GET {EMBEDDING_BASE_URL}/models` o
  Qdrant non rispondono, o se la collezione non è completa (`collezione_completa(client, nome,
  len(crea_frammenti(leggi_decreto(PERCORSO_PREDEFINITO))))`).

- [ ] **Passo 1: test** in `test_sistema_vero.py` (tutti con `ambiente_vero` e
  `monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", "0")`; leggono soltanto):

  ```python
  def test_carrello_elevatore_trova_art73(ambiente_vero, monkeypatch):
      r = cerca_normativa("formazione carrello elevatore")
      assert r["errore"] is None
      assert {"art73_c4", "art73_c5"} & {x["id"] for x in r["risultati"]}   # tra i primi 5 (k=5)

  def test_filtro_allegato_vero(ambiente_vero, monkeypatch):
      r = cerca_normativa("requisiti delle attrezzature di lavoro", allegato="VI", k=10)
      assert r["risultati"] and all(x["allegato"] == "VI" for x in r["risultati"])

  def test_filtro_titolo_vero(ambiente_vero, monkeypatch):
      r = cerca_normativa("rumore", titolo="VIII", k=10)
      assert r["risultati"] and all(x["titolo"] == "VIII" for x in r["risultati"])
  ```

- [ ] **Passo 2:** senza variabili impostate: `.venv/Scripts/python -m pytest retrieval/tests -q` → tutto verde,
  i 3 test nuovi **saltati** (`3 skipped`). (Il PASS vero si vede nel Task 5.)

- [ ] **Passo 3: commit** `retrieval: test sul sistema vero, saltati se i servizi sono spenti`.

### Task 5: prova sul sistema vero, soglia e README

**File:**
- Modifica: `retrieval/README.md` (comandi per lanciare ingestion e test da Windows; numeri misurati)
- Modifica: `retrieval/docs/2026-12-08-indicizzazione-ricerca-design.md` (§7: punteggi su tutto il decreto)

- [ ] **Passo 1: servizi.** Docker Desktop acceso; `docker compose up -d qdrant` (solo Qdrant, porta 6333;
  nessuna modifica a `docker-compose.yml`). LM Studio acceso con `text-embedding-bge-m3` (contesto ≥ 2.048).
  Atteso: `curl -s http://localhost:6333/collections` risponde.

- [ ] **Passo 2: ingestion completa** (Git Bash):
  `QDRANT_URL=http://localhost:6333 QDRANT_COLLECTION=dlgs81_2008 EMBEDDING_BASE_URL=http://localhost:1234/v1
  EMBEDDING_MODEL=text-embedding-bge-m3 .venv/Scripts/python -m retrieval.ingest.index`.
  Atteso: 2.322 punti scritti, dimensione 1.024, circa 7 minuti.

- [ ] **Passo 3: idempotenza.** Stesso comando → "già completa", 0 punti scritti, pochi secondi.

- [ ] **Passo 4: test sul sistema vero** con le stesse variabili:
  `.venv/Scripts/python -m pytest retrieval/tests/test_sistema_vero.py -v` → **3 passed** (non skipped).

  > **Modifica del 2026-12-09 (decisa con Diego, design §7.1).** Al primo lancio `test_carrello_elevatore_trova_art73`
  > è fallito: su tutto il decreto l'art. 73 è 122° per "formazione carrello elevatore" (non è un errore del
  > codice). Strada A: il test diventa due test, (1) `test_attrezzature_conoscenze_particolari_trova_art73`:
  > "formazione per attrezzature di lavoro che richiedono conoscenze particolari" → `art73_c4` o `art73_c5` tra i
  > primi 5; (2) `test_carrello_elevatore_trova_i_carrelli`: "formazione carrello elevatore" → il primo risultato
  > contiene "carrell". Rotti apposta (embedding di una domanda fuori tema al posto di quella vera): devono fallire.
  > Atteso dopo la modifica: **4 passed**; senza servizi **4 skipped**. Soglia: resta 0,35 (nessuna modifica).

- [ ] **Passo 5: ricontrollo della soglia** con uno script da buttare (scratchpad) che chiama
  `cerca_normativa(..., k=5)` con soglia `0`, sulle query del design §7 più 3–4 fuori tema (es. "ricetta della
  carbonara", "orari dei treni", "quanti giorni di ferie spettano?"). Annotare il punteggio massimo di ciascuna
  nel design §7. Se 0,35 non separa le pertinenti dalle fuori tema, **fermarsi e decidere con Diego** il nuovo
  valore provvisorio (cambia `SOGLIA_PREDEFINITA` e i test che la citano).

- [ ] **Passo 6: README.** Comandi del Passo 2 e 4 per Git Bash **e** PowerShell (`$env:QDRANT_URL=...`); tempi
  e numeri misurati; contesto ≥ 2.048 in LM Studio.

- [ ] **Passo 7:** tutta la suite → verde (senza variabili: i 3 test del sistema vero saltati). Commit
  `retrieval: prova sul sistema vero, soglia ricontrollata, README`.

### Task 6: accordi con gli altri (nessun push senza ok)

- [ ] **Passo 1: `.env.example`.** Branch `config/embedding` da `origin/main`; in `.env.example`, sezione Diego:
  `EMBEDDING_BASE_URL=http://host.docker.internal:1234/v1`, `EMBEDDING_MODEL=text-embedding-bge-m3`,
  `RETRIEVAL_SOGLIA_PUNTEGGIO=` il valore del Task 5. Commit `config: variabili dell'embedding (bge-m3 via LM
  Studio)`. **Push e PR solo con l'ok esplicito di Diego.**
- [ ] **Passo 2: testo per Federica e Gabriele** (bozza da far leggere a Diego, da pubblicare solo con il suo ok):
  `mcp_server` dovrà installare `retrieval/requirements.txt` e raggiungere Qdrant e LM Studio; su Linux
  `extra_hosts` anche per `ingest` e `mcp_server`; il formato di `cerca_normativa` non cambia; la ricerca vera
  arriva in `main` insieme al Dockerfile di `ingest` (compito 7).
- [ ] **Passo 3:** tornare su `retrieval/indicizzazione`; aggiornare `retrieval/docs/HANDOFF.md` e
  `CLAUDE.local.md` (compiti 5 e 6 fatti, prossimo: compito 7).

# Riscrittura della query (esperimento) — piano

> **Per chi esegue:** executing-plans in sessione (CLAUDE.local.md), **pausa alla fine di ogni Task** con il
> riepilogo. Passi con le caselle (`- [ ]`).

**Obiettivo:** dentro `cerca_normativa`, se acceso da variabili d'ambiente, un LLM scrive da 1 a 3 query con il lessico
del D.Lgs. 81/2008; si cerca con la domanda originale più quelle query e si fondono i risultati con la RRF; poi si
misura contro la ricerca di oggi.

**Architettura:** modulo nuovo `retrieval/riscrittura.py` (chiamata a LM Studio, come `rerank.py` chiama
llama-server); in `retrieval/search.py` la ricerca diventa "più query in un colpo" (`_cerca_piu`) più la fusione
(`_fondi_rrf`); in `valuta.py` l'etichetta `riscrittura`. Spenta, il comportamento è identico a oggi.

**Tecnologie:** Python 3.12, httpx, qdrant-client, pytest; LM Studio (API compatibile OpenAI, `response_format`
con schema JSON).

**Design:** `retrieval/docs/2026-12-15-riscrittura-query-design.md` (da leggere insieme a questo piano).

## Vincoli globali

- Accesa solo se `RISCRITTURA_BASE_URL` **e** `RISCRITTURA_MODEL` sono impostate e non vuote; lette a ogni chiamata;
  **non** in `.env.example` né nel Compose.
- Al massimo **3** query riscritte, ognuna troncata a **200** caratteri; timeout **60 s**; `temperature` 0.
- **50** candidati per query (`CANDIDATI_RERANK`); soglia sul coseno **per lista, prima della fusione**.
- RRF con costante **60**; `punteggio` = RRF / (numero di liste / 61), 2 decimali; ordine RRF, poi coseno migliore,
  poi prima comparsa.
- Ripiego in `cerca_normativa`: sola domanda originale e avviso nel log; **nella misura un ripiego ferma tutto**.
- Contratto (`docs/contratti.md` §1) invariato: stesse chiavi, stessi codici d'errore.
- Nessuna modifica fuori da `retrieval/`. Italiano in commenti e messaggi; type hint.
- Il prompt non contiene esempi presi dai casi di prova.

## Punti da guardare in revisione

1. Il modello risponde con il JSON dentro un blocco ```` ```json ```` (alcuni ignorano `response_format`): ripiego,
   niente crash. Test nel Task 1.
2. Il modello restituisce la domanda stessa, doppioni o stringhe vuote: si tolgono; se non resta nulla la ricerca è
   quella di oggi, **senza** fusione (i punteggi restano coseni). Test nei Task 1 e 2.
3. Riscrittura accesa con un filtro (`titolo`/`allegato`): il filtro vale per **tutte** le query. Test nel Task 2.
4. Riscrittura accesa ma embedding o Qdrant guasti: `SERVIZIO_NON_DISPONIBILE` come oggi, non un ripiego. Test nel
   Task 2.
5. Lo stesso frammento trovato da più query: una sola volta nei risultati, al massimo `k` risultati. Test nel Task 2.

---

### Task 1: `retrieval/riscrittura.py`

**File:**
- Crea: `retrieval/riscrittura.py`
- Crea: `retrieval/tests/test_riscrittura.py`
- Modifica: `retrieval/tests/conftest.py` (aggiungere `RISCRITTURA_BASE_URL`, `RISCRITTURA_MODEL` a
  `_VARIABILI_RETRIEVAL`, con un commento come per `RERANK_BASE_URL`)

**Interfacce prodotte:**
- `riscrittura_attiva() -> bool`
- `class ErroreRiscrittura(Exception)`
- `riscrivi(domanda: str, timeout: float = TIMEOUT_RISCRITTURA) -> list[str]`: 0..3 query nuove (mai la domanda
  stessa); solleva `ErroreConfigurazione` (variabile mancante) o `ErroreRiscrittura` (rete, HTTP, JSON non valido,
  forma sbagliata).
- `TIMEOUT_RISCRITTURA: float = 60.0`, `MAX_QUERY: int = 3`, `MAX_CARATTERI: int = 200`

- [ ] **Passo 1: test che falliscono** (`test_riscrittura.py`, fixture `riscrittura_finta` come `reranker_finto` di
  `test_rerank.py`: imposta `RISCRITTURA_BASE_URL=http://lm:1234/v1/` e `RISCRITTURA_MODEL=modello-finto`, sostituisce
  `riscrittura.httpx.post`, risposta predefinita `{"choices":[{"message":{"content":"{\"query\":[\"a\",\"b\"]}"}}]}`)

```python
def test_attiva_solo_con_le_due_variabili(monkeypatch): ...
    # nessuna → False; solo BASE_URL → False; solo MODEL → False; tutte e due → True; "  " conta come vuota

def test_richiesta_inviata(riscrittura_finta):
    riscrivi("domanda")
    (c,) = riscrittura_finta["chiamate"]
    assert c["url"] == "http://lm:1234/v1/chat/completions"
    assert c["json"]["model"] == "modello-finto" and c["json"]["temperature"] == 0
    assert c["json"]["messages"][-1] == {"role": "user", "content": "domanda"}
    assert c["json"]["response_format"]["type"] == "json_schema"
    assert c["timeout"] == 60.0

def test_query_restituite(riscrittura_finta):            # ["a", "b"]
def test_pulizia(riscrittura_finta):
    # content {"query": [" a ", "", "A", "Domanda", 3, "b", "c", "d"]} con domanda "domanda"
    assert riscrivi("domanda") == ["a", "b", "c"]          # spazi, vuote, doppioni, la domanda, non stringhe, max 3
def test_troncate_a_200_caratteri(riscrittura_finta):
def test_nessuna_query_nuova_lista_vuota(riscrittura_finta):   # {"query": ["domanda"]} → []
@pytest.mark.parametrize("content", ["non json", "```json\n{\"query\": [\"a\"]}\n```", "[]", "{\"query\": \"a\"}", "{}"])
def test_risposta_non_valida(riscrittura_finta, content):      # ErroreRiscrittura
def test_corpo_senza_choices(riscrittura_finta):               # json={} → ErroreRiscrittura
def test_errore_http(riscrittura_finta):                       # Response(500, text="guasto") → ErroreRiscrittura con "500"
def test_non_raggiungibile(riscrittura_finta):                 # httpx.ConnectError → ErroreRiscrittura
def test_variabile_mancante(monkeypatch):                      # ErroreConfigurazione
```

- [ ] **Passo 2:** `.venv/Scripts/python -m pytest retrieval/tests/test_riscrittura.py -q` → FAIL (modulo assente).
- [ ] **Passo 3: implementare** `retrieval/riscrittura.py`. Docstring del modulo come `rerank.py` (perché, cosa,
  API). Prompt di sistema, testo fisso:

```text
Trasformi domande sulla salute e sicurezza sul lavoro in query di ricerca per il testo del D.Lgs. 81/2008.
Scrivi da 1 a 3 query brevi (al massimo 15 parole ciascuna) con le parole che userebbe il decreto: lessico
tecnico e giuridico invece delle parole di tutti i giorni. Se la domanda ha più parti, scrivi una query per
parte. Non scrivere nomi di persone, di aziende o di luoghi. Rispondi solo con il JSON richiesto.
```

  Schema: `{"type":"object","properties":{"query":{"type":"array","items":{"type":"string"}}},"required":["query"]}`,
  `json_schema.name = "query_di_ricerca"`. Confronto con la domanda e tra doppioni: `" ".join(s.split()).casefold()`.
  Gestione errori httpx come `rerank.riordina` (`HTTPStatusError` prima di `HTTPError`; `InvalidURL`).
- [ ] **Passo 4:** test del Passo 2 → PASS; suite intera `-q` → nessun test rotto.
- [ ] **Passo 5: commit** `retrieval: modulo di riscrittura della query (esperimento, spento per predefinito)`.

### Task 2: riscrittura e fusione RRF in `cerca_normativa`

**File:**
- Modifica: `retrieval/search.py`
- Modifica: `retrieval/tests/test_search.py`

**Interfacce:**
- Usa: `riscrittura.riscrittura_attiva`, `riscrittura.riscrivi`, `riscrittura.ErroreRiscrittura` (Task 1);
  importare il modulo (`from retrieval import riscrittura`), così i test sostituiscono `riscrittura.riscrivi`.
- Produce:
  - `_cerca_piu(query: list[str], titolo: str | None, allegato: str | None, k: int) -> list[list[dict]]`: un client,
    un controllo del modello, **un solo** `calcola_embedding(query, ...)`, una `query_points` per vettore; ogni lista
    come oggi `_cerca` (payload + `punteggio` coseno ≥ 0, 2 decimali).
  - `_cerca(query, titolo, allegato, k) -> list[dict]` resta, come `_cerca_piu([query], ...)[0]` (la usano `valuta.py`
    e le spie dei test).
  - `_fondi_rrf(liste: list[list[dict]]) -> list[dict]`: tutti i frammenti distinti (per `id`), ordinati e con
    `punteggio` RRF normalizzato (vincoli globali). Funzione pura, nessun taglio a `k`.
  - `_query_riscritte(query: str) -> list[str]`: `[]` se spenta; altrimenti `riscrittura.riscrivi(query)`; su
    `ErroreConfigurazione`/`ErroreRiscrittura`/qualunque `Exception` → `log.warning("riscrittura non riuscita, si
    cerca con la sola domanda: %s", e)` e `[]`. Con query nuove → `log.info("query usate: %r", [query, *nuove])`.
  - `log = logging.getLogger(__name__)` in cima al modulo.

- [ ] **Passo 1: test che falliscono** (in fondo a `test_search.py`, sezione "Riscrittura"; helper
  `_riscrittura_finta(monkeypatch, nuove: list[str] | Exception)` che imposta le due variabili e sostituisce
  `riscrittura.riscrivi`, registrando le domande ricevute)

```python
def test_fondi_rrf():
    a, b, c = ({"id": x, "punteggio": p} for x, p in (("a", .9), ("b", .8), ("c", .6)))
    fusi = search._fondi_rrf([[a, b], [{**b, "punteggio": .7}, c]])
    assert [(r["id"], r["punteggio"]) for r in fusi] == [("b", .99), ("a", .5), ("c", .49)]
def test_fondi_rrf_parita_vince_il_coseno():          # [[a .5], [b .9]] → ["b", "a"]
def test_fondi_rrf_parita_completa_prima_comparsa():  # [[a .9], [b .9]] → ["a", "b"]

def test_riscrittura_spenta_non_chiama_il_modello(monkeypatch):
    # riscrivi sostituita con una funzione che fallisce il test se chiamata; variabili NON impostate
    assert [x["id"] for x in cerca_normativa("formazione")["risultati"]] == ["art37_c1", "art73_c4"]

def test_riscrittura_fonde_i_risultati(monkeypatch):
    _riscrittura_finta(monkeypatch, ["attrezzature"])
    r = cerca_normativa("formazione")
    assert [(x["id"], x["punteggio"]) for x in r["risultati"]] == [("art73_c4", .98), ("art37_c1", .5), ("allVI_p1", .5)]
    assert r["query"] == "formazione"            # il risultato riporta la domanda ricevuta, non le riscritte

def test_riscrittura_rispetta_k(monkeypatch):           # k=2 → 2 risultati, ids distinti
def test_riscrittura_con_filtro(monkeypatch):           # titolo="I" → solo art37_c1
def test_riscrittura_soglia_per_lista(monkeypatch):     # nuove ["rumore"]: art190_c1 entra (1.0 sulla sua lista)
def test_riscrittura_vuota_ricerca_di_oggi(monkeypatch):    # nuove [] → stessi id e punteggi coseno del test di oggi
@pytest.mark.parametrize("guasto", [riscrittura.ErroreRiscrittura("x"), ErroreConfigurazione("y"), RuntimeError("z")])
def test_riscrittura_guasta_ripiego(monkeypatch, caplog, guasto):
    # stessi risultati della ricerca di oggi, errore None, un WARNING in caplog con "riscrittura non riuscita"
def test_riscrittura_embedding_guasto(monkeypatch):     # embedding che solleva ErroreEmbedding → SERVIZIO_NON_DISPONIBILE
def test_riscrittura_un_solo_embedding(monkeypatch):    # spia su calcola_embedding: 1 chiamata con 2 testi
def test_riscrittura_nessun_risultato(monkeypatch):     # "parola estranea" + nuove ["altra estranea"] → NESSUN_RISULTATO
def test_riscrittura_candidati(monkeypatch):            # accesa con query nuove: n = CANDIDATI_RERANK per lista; spenta: n = k
```

- [ ] **Passo 2:** `pytest retrieval/tests/test_search.py -q` → i nuovi FAIL, i vecchi PASS.
- [ ] **Passo 3: implementare.** In `_cerca_normativa`, dopo i controlli dei parametri:

```text
attivo = rerank.reranker_attivo()
query_usate = [query, *_query_riscritte(query)]
fusione = len(query_usate) > 1
n = CANDIDATI_RERANK if (attivo or fusione) else k
liste = _cerca_piu(query_usate, titolo, allegato, n)          # errori → SERVIZIO_NON_DISPONIBILE come oggi
sopra = [[r for r in lista if r["punteggio"] >= soglia] for lista in liste]
nessuno sopra → NESSUN_RISULTATO, "punteggio massimo" = massimo tra i primi di tutte le liste
candidati = _fondi_rrf(sopra) if fusione else sopra[0]
reranker spento → candidati[:k]; acceso → _riordina(query, candidati)[:k] come oggi
```

  Aggiornare la docstring del modulo (punto 6 di "Come funziona" e la variabile nell'elenco).
- [ ] **Passo 4:** `test_search.py` → PASS; suite intera → PASS (stesso numero di prima + i nuovi).
- [ ] **Passo 5: commit** `retrieval: riscrittura della query con fusione RRF in cerca_normativa (spenta per predefinito)`.

### Task 3: etichetta `riscrittura` nella valutazione

**File:**
- Modifica: `retrieval/valutazione/valuta.py`, `retrieval/valutazione/query_reali.py` (solo la docstring: `--etichetta
  base|reranker|riscrittura`)
- Modifica: `retrieval/tests/test_valutazione.py`

**Interfacce:**
- Usa: `search._cerca_piu`, `search._fondi_rrf` (Task 2), `riscrittura.riscrivi` (Task 1).
- Produce: `ricerca_riscrittura(query, titolo, allegato, n) -> list[tuple[str, float]]` =
  `[query, *riscrivi(query)]` → `_cerca_piu(..., n)` → `_fondi_rrf` se più di una lista, altrimenti la lista sola →
  primi `n`; **nessun ripiego** (un errore di `riscrivi` arriva a `_cerca_o_fermati`, che ferma la misura).
  `RICERCHE["riscrittura"]`, `PUNTEGGI["riscrittura"] = "RRF normalizzato (domanda + query riscritte)"`.

- [ ] **Passo 1: test che falliscono**

```python
def test_ricerche_disponibili():   # aggiornare: {"base", "reranker", "riscrittura"}
def test_ricerca_riscrittura_fonde(monkeypatch):
    # riscrivi finta → ["q2"]; _cerca_piu finta che registra (query, n) e restituisce due liste fatte a mano
    # assert chiamata con (["q", "q2"], 50) e id nell'ordine di _fondi_rrf
def test_ricerca_riscrittura_errore_non_ripiega(monkeypatch):     # riscrivi solleva ErroreRiscrittura → si propaga
def test_controlla_servizi_riscrittura_senza_variabili(monkeypatch):    # SystemExit con "RISCRITTURA_"
def test_controlla_servizi_riscrittura_registra(monkeypatch):     # righe con "riscrittura_base_url" e "riscrittura_model"
def test_tabella_markdown_soglia_non_coseno():  # tabella_markdown(..., voti_reranker=True) per etichette != "base"
```

- [ ] **Passo 2:** `pytest retrieval/tests/test_valutazione.py -q` → i nuovi FAIL.
- [ ] **Passo 3: implementare.** `controlla_servizi`: con `etichetta == "riscrittura"` leggere le due variabili
  (obbligatorie) e metterle nell'intestazione. In `main` passare `voti_reranker=etichetta != "base"` e rendere neutro
  il testo di `_righe_soglia` per quel caso ("i punteggi di questa misura non sono coseni (vedi «punteggio»
  nell'intestazione); la soglia agisce sul coseno, prima del riordino o della fusione"); adeguare il test esistente
  `test_tabella_markdown_soglia_con_il_reranker` al testo nuovo. Controllare che `query_reali` passi lo stesso
  argomento (se usa `tabella_markdown`/`_righe_soglia`, stessa regola).
- [ ] **Passo 4:** suite intera → PASS; `uvx ruff check --isolated --no-cache --select F,E9,E7,E4 retrieval/` pulito.
- [ ] **Passo 5: commit** `retrieval: etichetta riscrittura nella valutazione`.

### Task 4: misura (servizi veri)

**Nessun codice.** Comandi su `127.0.0.1` (HANDOFF, "Scoperte utili"), `PYTHONIOENCODING=utf-8`.

- [ ] **Passo 1: accendere** `docker compose up -d qdrant`; `lms load text-embedding-bge-m3 --context-length 2048`;
  `lms load qwen2.5-7b-instruct-1m --context-length 8192 --identifier qwen2.5-7b-instruct-1m -y`. L'agente e il
  reranker non servono.
- [ ] **Passo 2: prova a mano** di `riscrivi` su 3 domande (D09-u, E05-u, D03-u): mostrare a Diego le query
  prodotte e il tempo, **prima** delle misure.
- [ ] **Passo 3:** `valuta --etichetta base` (oggi, stessa collezione) e `valuta --etichetta riscrittura` con
  `RISCRITTURA_BASE_URL=http://127.0.0.1:1234/v1` e `RISCRITTURA_MODEL=qwen2.5-7b-instruct-1m`.
- [ ] **Passo 4:** `query_reali --nome estesi --casi estesi --etichetta riscrittura --da-file
  retrieval/valutazione/risultati/2026-12-15-query-reali-estesi.json` (come la misura `reranker` del 15/12; se il
  nome del file d'uscita collide o la data è cambiata, leggere il messaggio del comando e adeguare).
- [ ] **Passo 5:** ricontrollare a mano 3 casi con `cerca_normativa` (fuori dai comandi di misura); contare i totali.
- [ ] **Passo 6: spegnere** (`lms unload --all`, `docker compose stop qdrant`) e **commit** dei file dei risultati:
  `retrieval: misure della riscrittura della query (casi fissi ed estesi)`.

### Task 5: lettura, decisione, documentazione

**File:** `retrieval/docs/valutazione-ricerca.md` (nuovo §8.3), `retrieval/README.md` (sezione "Riscrittura
(esperimento)": cosa fa, variabili, come accenderla, rimando al §8.3; struttura dei file con `riscrittura.py`).

- [ ] **Passo 1:** §8.3 con: tabella base → riscrittura (al 1°, nei primi 5, MRR; casi fissi forma utente e forma
  agente, estesi con la ricerca forzata), casi migliorati e peggiorati uno per uno, non coperte e fuori tema, tempo
  in più per ricerca, avvertenze (una sola esecuzione; `temperature` 0 ma modello locale). **Mostrare a Diego.**
- [ ] **Passo 2: decisione di Diego** con il criterio del design (≥ 2 casi in più nei primi 5 e MRR oltre il valore
  di un caso, su tutte e due le misure, tempo accettabile). Scriverla nel §8.3.
- [ ] **Passo 3:** README; suite intera → PASS.
- [ ] **Passo 4: commit** `retrieval: lettura delle misure della riscrittura e README`.
- [ ] **Passo 5:** requesting-code-review, poi finishing-a-development-branch; **push e PR verso `main` solo con il
  sì esplicito di Diego**. Se la decisione è "accesa", il messaggio a Federica (variabili nel servizio
  `mcp_server`) si scrive e si mostra a Diego prima di mandarlo.

# Piano: riordino dei risultati con un reranker (compito 8, fase 3)

> **Per chi esegue:** skill superpowers:executing-plans, **in sessione** (niente subagenti per il lavoro), **pausa
> alla fine di ogni Task** con riepilogo per Diego. TDD: ogni test visto fallire prima. I passi usano le caselle
> (`- [ ]`).

**Obiettivo:** `cerca_normativa` riordina i candidati con il reranker (`bge-reranker-v2-m3` su `llama-server`)
quando `RERANK_BASE_URL` è impostata; la valutazione misura la stessa cosa con l'etichetta `reranker`.

**Architettura:** modulo nuovo `retrieval/rerank.py` (chiamata HTTP a `POST {RERANK_BASE_URL}/rerank`, sigmoide,
controlli sulla risposta), gemello di `embedding.py`. In `search.py` una funzione `_riordina` (usata anche da
`valuta.py`) e un passo 6 in `_cerca_normativa`, dopo la soglia. Spento (variabile assente) tutto resta com'è oggi.

**Tecnologie:** Python 3.12, `httpx` (già nelle dipendenze), pytest con `monkeypatch`; `llama-server` (llama.cpp
`b12977`, Vulkan) solo per la prova sul sistema vero.

**Design:** `retrieval/docs/2026-12-11-reranker-design.md` (approvato da Diego il 2026-12-11, `a94ed81`). Chi esegue
legge design e piano insieme.

## Vincoli globali

- `CANDIDATI_RERANK = 50` in `search.py`, fisso (non dipende da `k`).
- La soglia (`RETRIEVAL_SOGLIA_PUNTEGGIO`, 0,35) si applica al **coseno**, **prima** del riordino; nessun candidato
  sopra soglia → `NESSUN_RISULTATO` con il messaggio di oggi, **senza chiamare il reranker**.
- `punteggio` restituito = voto del reranker passato per la sigmoide, `round(voto, 2)`; l'ordinamento usa il voto
  **non arrotondato**; a parità di voto resta l'ordine del coseno (ordinamento stabile).
- Reranker che non risponde (rete, HTTP 4xx/5xx, timeout, risposta malformata) → `SERVIZIO_NON_DISPONIBILE`, messaggio
  con "reranker" e l'indirizzo. **Nessun ripiego** sull'ordine del coseno.
- Spento (variabile assente, vuota o di soli spazi): `_cerca` riceve `k`, il reranker non viene chiamato.
- Richiesta: `{"query": domanda, "documents": testi, "top_n": len(testi)}`, niente campo `model`.
  `TIMEOUT_RERANK = 60.0`.
- Sigmoide senza overflow: per x ≥ 0 `1/(1+e^−x)`, per x < 0 `e^x/(1+e^x)`.
- **Non** si toccano: `.env.example`, `docker-compose.yml`, `docs/contratti.md`, cartelle di Federica e Gabriele.
- Italiano in commenti, messaggi e nomi; type hint; regola 5 (`cerca_normativa` non solleva mai eccezioni).
- Test: `.venv/Scripts/python -m pytest retrieval/tests -q` (oggi **266 passed, 4 skipped**). Dall'host
  `127.0.0.1`, mai `localhost`.
- File di testo: Edit/Write; nessun heredoc per scrivere file.

## Cosa controllare in revisione

Gli input più probabili che i casi del design non nominano, ciascuno con il suo test nel Task indicato:

1. **`llama-server` restituisce meno voti dei documenti** (es. se ignorasse `top_n`): deve essere `ErroreRerank`,
   non 3 candidati su 5 riordinati in silenzio → Task 1, `test_risposta_non_valida[indice_mancante]`.
2. **Indice JSON `true` invece di `1`** (in Python `True == 1`): va rifiutato come gli altri indici non validi →
   Task 1, `test_risposta_non_valida[indice_booleano]`.
3. **Timeout del reranker** (frammento lungo, portatile occupato): `SERVIZIO_NON_DISPONIBILE`, non un crash →
   Task 1, `test_reranker_irraggiungibile[timeout]`.
4. **Voti arrotondati uguali ma veri diversi** (0,701 e 0,704): l'ordine segue il voto vero, non l'ordine del coseno →
   Task 2, `test_reranker_ordina_con_il_voto_non_arrotondato`.
5. **`k` più grande dei candidati rimasti sopra soglia** (es. `k=20`, ne restano 2): restituiti i 2, nessun errore →
   Task 2, `test_reranker_k_maggiore_dei_candidati`.

## File

| File | Cosa cambia | Task |
|---|---|---|
| `retrieval/rerank.py` | **nuovo**: `reranker_attivo`, `riordina`, `ErroreRerank`, `TIMEOUT_RERANK`, sigmoide | 1 |
| `retrieval/tests/test_rerank.py` | **nuovo**: test di `rerank.py` con `httpx.post` finto | 1 |
| `retrieval/tests/conftest.py` | `RERANK_BASE_URL` in `_VARIABILI_RETRIEVAL` (Task 1); `_RERANK_ORIGINALE` e fixture `reranker_vero` (Task 4) | 1, 4 |
| `retrieval/search.py` | `CANDIDATI_RERANK`, `_riordina`, passo 6 di `_cerca_normativa`, docstring | 2 |
| `retrieval/tests/test_search.py` | test con reranker acceso e spento | 2 |
| `retrieval/valutazione/valuta.py` | `ricerca_reranker`, `RICERCHE`, `controlla_servizi(etichetta)`, riga `punteggio`, sezione della soglia | 3 |
| `retrieval/tests/test_valutazione.py` | test nuovi; i finti di `controlla_servizi` ricevono `etichetta` | 3 |
| `retrieval/tests/test_sistema_vero.py` | un test di `riordina` sul `llama-server` vero | 4 |
| `retrieval/README.md` | sezione "Reranker (esperimento)" | 4 |

**Scelta di Claude rispetto al design §7** (da dire a Diego al Task 4): il valore originale di `RERANK_BASE_URL` si
salva in una variabile a parte, `_RERANK_ORIGINALE`, e non dentro `_AMBIENTE_ORIGINALE`. Motivo: `ambiente_vero`
salta il test se **una qualsiasi** variabile di `_AMBIENTE_ORIGINALE` manca e le rimette **tutte**; con
`RERANK_BASE_URL` lì dentro, i 4 test di oggi sul sistema vero verrebbero saltati a reranker spento e userebbero il
reranker a reranker acceso. Il test del reranker usa una fixture sua, `reranker_vero`.

---

### Task 1: `rerank.py` (chiamata al reranker) e reranker spento nei test

**File:**
- Crea: `retrieval/rerank.py`
- Crea: `retrieval/tests/test_rerank.py`
- Modifica: `retrieval/tests/conftest.py` (tupla `_VARIABILI_RETRIEVAL`)

**Interfacce:**
- Usa: `retrieval.configurazione.variabile_obbligatoria`, `ErroreConfigurazione`.
- Produce (per i Task 2–4):
  - `class ErroreRerank(Exception)`
  - `TIMEOUT_RERANK: float = 60.0`
  - `reranker_attivo() -> bool`
  - `riordina(domanda: str, testi: list[str], timeout: float = TIMEOUT_RERANK) -> list[float]`: voti 0..1 nello
    **stesso ordine** di `testi`.

- [ ] **Passo 1: scrivere i test (rossi) in `retrieval/tests/test_rerank.py`**

Fixture `reranker_finto(monkeypatch)` come `lm_studio_finto` di `test_embedding.py`: `RERANK_BASE_URL=
"http://rr:8081/v1/"` (barra finale apposta), `httpx.post` sostituito in `rerank.httpx`, stato con `"chiamate"` e
`"risposta"` (una `httpx.Response` o un'eccezione). Risposta predefinita per 2 testi, **in ordine inverso**:
`{"results": [{"index": 1, "relevance_score": 0.0}, {"index": 0, "relevance_score": 1000.0}]}`.

```python
def test_richiesta_inviata(reranker_finto):
    riordina("domanda", ["a", "b"])
    (chiamata,) = reranker_finto["chiamate"]
    assert chiamata["url"] == "http://rr:8081/v1/rerank"
    assert chiamata["json"] == {"query": "domanda", "documents": ["a", "b"], "top_n": 2}
    assert chiamata["timeout"] == 60.0

def test_voti_nell_ordine_dei_testi(reranker_finto):
    # La risposta arriva con l'indice 1 per primo: fa fede "index", non la posizione.
    assert riordina("domanda", ["a", "b"]) == [pytest.approx(1.0), 0.5]

def test_sigmoide_voto_molto_negativo(reranker_finto):
    # e^1000 andrebbe in overflow (OverflowError): serve la seconda forma della sigmoide.
    reranker_finto["risposta"] = httpx.Response(200, json={"results": [{"index": 0, "relevance_score": -1000.0}]})
    assert riordina("domanda", ["a"]) == [pytest.approx(0.0)]

def test_voto_intero_accettato(reranker_finto):
    reranker_finto["risposta"] = httpx.Response(200, json={"results": [{"index": 0, "relevance_score": 0}]})
    assert riordina("domanda", ["a"]) == [0.5]

def test_lista_vuota_nessuna_chiamata(reranker_finto):
    assert riordina("domanda", []) == [] and reranker_finto["chiamate"] == []

def test_variabile_mancante(reranker_finto, monkeypatch):
    monkeypatch.delenv("RERANK_BASE_URL")
    with pytest.raises(ErroreConfigurazione, match="RERANK_BASE_URL"):
        riordina("domanda", ["a"])
```

`test_risposta_non_valida` parametrizzato (2 testi, ognuno → `ErroreRerank`), con questi `ids`:
`http_500` (`Response(500, text="errore")`), `json_non_valido` (`text="non json"`), `senza_results`
(`{"niente": []}`), `indice_mancante` (solo `index` 0), `indice_ripetuto` (0 e 0), `indice_fuori_intervallo`
(0 e 2), `indice_booleano` (`index` 0 e `True`), `voto_non_numerico` (`"relevance_score": "alto"`),
`voto_booleano` (`True`), `voto_infinito` (corpo grezzo `content=b'{"results": [{"index": 0, "relevance_score":
Infinity}, {"index": 1, "relevance_score": 0}]}'`: `httpx` 0.29 rifiuta `float("inf")` in `json=`, ma `json.loads`
rilegge `Infinity` come infinito, verificato).

```python
def test_errore_http_riporta_codice_e_motivo(reranker_finto):
    reranker_finto["risposta"] = httpx.Response(500, json={"error": "input is too large"})
    with pytest.raises(ErroreRerank) as info:
        riordina("domanda", ["a", "b"])
    assert "500" in str(info.value) and "input is too large" in str(info.value)
    assert "reranker" in str(info.value).lower()

@pytest.mark.parametrize("eccezione", [httpx.ConnectError("rifiutata"), httpx.ReadTimeout("lento")],
                         ids=["rete", "timeout"])
def test_reranker_irraggiungibile(reranker_finto, eccezione):
    reranker_finto["risposta"] = eccezione
    with pytest.raises(ErroreRerank, match="non raggiungibile.*http://rr:8081/v1/rerank"):
        riordina("domanda", ["a", "b"])

def test_url_malformato(monkeypatch):
    # Niente finto: è il vero httpx a rifiutare la porta "abc" (InvalidURL non è un HTTPError).
    monkeypatch.setenv("RERANK_BASE_URL", "http://rr:abc/v1")
    with pytest.raises(ErroreRerank, match="abc"):
        riordina("domanda", ["a"])

@pytest.mark.parametrize("valore, atteso", [(None, False), ("", False), ("   ", False),
                                            ("http://rr:8081/v1", True)])
def test_reranker_attivo(monkeypatch, valore, atteso):
    if valore is not None:
        monkeypatch.setenv("RERANK_BASE_URL", valore)
    assert reranker_attivo() is atteso

def test_reranker_spento_in_ogni_test():
    # Diego, nella fase 4, lancia la suite con RERANK_BASE_URL impostata: ambiente_pulito (conftest.py)
    # deve toglierla, altrimenti i test di oggi di test_search.py accenderebbero il reranker.
    # Ha senso solo lanciato con la variabile impostata (Passo 2).
    assert reranker_attivo() is False
```

- [ ] **Passo 2: vederli fallire**

`.venv/Scripts/python -m pytest retrieval/tests/test_rerank.py -q` → errore di import (`retrieval.rerank` non
esiste).

- [ ] **Passo 3: scrivere `retrieval/rerank.py`**

Docstring del modulo come `embedding.py`: perché un reranker (cross-encoder: domanda e frammento letti insieme),
perché `llama-server` e non LM Studio, formato di richiesta e risposta, perché la sigmoide. Corpo come
`calcola_embedding`, con queste differenze:
- URL `variabile_obbligatoria("RERANK_BASE_URL").rstrip("/") + "/rerank"`; corpo e timeout come nei Vincoli.
- Messaggi: `"Il reranker ha risposto con un errore (HTTP {codice}, {url}): {corpo[:200]}"`,
  `"Reranker non raggiungibile ({url}): {e}"`, `"Risposta non valida dal reranker ({url}): ..."`.
- Controlli sulla risposta: `index` di tipo esattamente `int` (non `bool`), indici **uguali a**
  `set(range(len(testi)))` con `len(results) == len(testi)` (così mancanti, ripetuti e fuori intervallo cadono
  tutti); `relevance_score` di tipo `int` o `float` (non `bool`) e `math.isfinite`.
- Sigmoide in una funzione privata `_sigmoide(x: float) -> float` (forme dei Vincoli).

- [ ] **Passo 4: test verdi**

`.venv/Scripts/python -m pytest retrieval/tests/test_rerank.py -q` → tutti passed.

- [ ] **Passo 5: vedere fallire `test_reranker_spento_in_ogni_test` con la variabile impostata**

PowerShell: `$env:RERANK_BASE_URL="http://127.0.0.1:9/v1"; .venv/Scripts/python -m pytest
retrieval/tests/test_rerank.py -q -k spento; Remove-Item Env:RERANK_BASE_URL` → **1 failed** (conftest non la toglie
ancora).

- [ ] **Passo 6: aggiungere `"RERANK_BASE_URL"` a `_VARIABILI_RETRIEVAL` in `conftest.py`** (con un commento: spento
  è il predefinito, anti-obiettivo del design §3).

- [ ] **Passo 7: rilanciare il comando del Passo 5** → 1 passed. Poi suite intera senza variabile → 266 + nuovi
  passed, 4 skipped.

- [ ] **Passo 8: commit**

`git add retrieval/rerank.py retrieval/tests/test_rerank.py retrieval/tests/conftest.py` e
`git commit -m "retrieval: chiamata al reranker (rerank.py) e reranker spento nei test"` (con la riga
`Co-Authored-By`). **Pausa: riepilogo a Diego.**

---

### Task 2: riordino in `cerca_normativa`

**File:**
- Modifica: `retrieval/search.py` (docstring del modulo, costanti, nuova `_riordina`, `_cerca_normativa`)
- Modifica: `retrieval/tests/test_search.py` (sezione nuova in fondo)

**Interfacce:**
- Usa (Task 1): `rerank.reranker_attivo()`, `rerank.riordina(domanda, testi)`, `rerank.ErroreRerank`. In `search.py`
  l'import è **`from retrieval import rerank`** e le chiamate sono `rerank.riordina(...)`: così il nome non si
  confonde con `_riordina` e i test sostituiscono `rerank.riordina` con `monkeypatch.setattr(rerank, "riordina", ...)`.
- Produce (per il Task 3): `CANDIDATI_RERANK: int = 50`; `_riordina(query: str, risultati: list[dict]) -> list[dict]`
  (nuova lista dal voto più alto, `punteggio` = voto arrotondato a 2 decimali, gli altri campi invariati; non taglia a
  `k`).

- [ ] **Passo 1: scrivere i test (rossi) in fondo a `test_search.py`**

Con la fixture di oggi (5 frammenti finti): "formazione" → art37_c1 coseno 1,0, art73_c4 0,71, gli altri 0,01.
Helper nel file:

```python
def _reranker_finto(monkeypatch, voti: dict[str, float]) -> list[tuple[str, list[str]]]:
    """Accende il reranker con voti scelti per testo; restituisce le chiamate ricevute (domanda, testi)."""
    monkeypatch.setenv("RERANK_BASE_URL", "http://rr-finto:8081/v1")
    chiamate = []
    def riordina_finta(domanda, testi):
        chiamate.append((domanda, list(testi)))
        return [voti[t] for t in testi]
    monkeypatch.setattr(rerank, "riordina", riordina_finta)
    return chiamate
```

e una spia su `_cerca` (`monkeypatch.setattr(search, "_cerca", spia)` che registra `k` e chiama la vera, presa
all'import come `_CERCA_VERA = search._cerca`).

| Test | Assert |
|---|---|
| `test_reranker_spento_non_chiamato` | senza variabile, con `rerank.riordina` che solleva: `errore is None`, ids `["art37_c1", "art73_c4"]`, punteggi `[1.0, 0.71]`, la spia ha ricevuto `k == 5` |
| `test_reranker_riordina_e_taglia_a_k` | voti `{"formazione dei lavoratori": 0.2, "formazione sulle attrezzature": 0.876}`, `k=1`: ids `["art73_c4"]`, punteggio `[0.88]`, spia `k == 50` |
| `test_reranker_riceve_solo_i_candidati_sopra_soglia` | stessi voti: una chiamata, `("formazione", ["formazione dei lavoratori", "formazione sulle attrezzature"])` (i tre a 0,01 non arrivano) |
| `test_reranker_ordina_con_il_voto_non_arrotondato` | voti 0.701 (art37) e 0.704 (art73): ids `["art73_c4", "art37_c1"]`, punteggi `[0.70, 0.70]` |
| `test_reranker_parita_resta_l_ordine_del_coseno` | voti 0.5 e 0.5: ids `["art37_c1", "art73_c4"]`, punteggi `[0.5, 0.5]` |
| `test_reranker_k_maggiore_dei_candidati` | `k=20`: `errore is None` e 2 risultati |
| `test_reranker_nessun_candidato_sopra_soglia` | "carbonara": `NESSUN_RISULTATO`, `"0.10 < soglia 0.35"` nel messaggio, zero chiamate |
| `test_reranker_non_disponibile` | `rerank.riordina` solleva `ErroreRerank("reranker giù (http://rr-finto:8081/v1/rerank)")`: `_servizio_non_disponibile(r)` contiene `"reranker giù"` |
| `test_reranker_risultato_con_i_campi_del_contratto` | acceso: `set(r["risultati"][0]) == CAMPI` |

- [ ] **Passo 2: vederli fallire**

`.venv/Scripts/python -m pytest retrieval/tests/test_search.py -q -k reranker` → **5 failed**
(`riordina_e_taglia_a_k`, `riceve_solo_i_candidati_sopra_soglia`, `ordina_con_il_voto_non_arrotondato`,
`parita_resta_l_ordine_del_coseno`, `non_disponibile`), **4 passed**: `spento_non_chiamato`, `k_maggiore_dei_candidati`,
`nessun_candidato_sopra_soglia` e `risultato_con_i_campi_del_contratto` descrivono cose che oggi sono già vere
(search.py ignora il reranker). Diventano utili dopo il Passo 3 e vanno visti fallire con le rotture del Passo 4b.

- [ ] **Passo 3: scrivere `_riordina` e il passo 6 in `search.py`**

- `_riordina`: `voti = rerank.riordina(query, [r["testo"] for r in risultati])`; ordinare le coppie con `sorted(...,
  key=..., reverse=True)` sul voto **non arrotondato** (`sorted` è stabile anche con `reverse=True`: a parità resta
  l'ordine del coseno); restituire `{**r, "punteggio": round(voto, 2)}`.
- `_cerca_normativa`: `attivo = rerank.reranker_attivo()` letto una volta, prima della ricerca;
  `_cerca(query, titolo, allegato, CANDIDATI_RERANK if attivo else k)`. Senza reranker il risultato è
  `sopra_soglia` come oggi; con il reranker, dopo il passo 5, un passo 6 in un suo `try`:
  `_riordina(query, sopra_soglia)[:k]`, con `except (ErroreConfigurazione, rerank.ErroreRerank)` →
  `SERVIZIO_NON_DISPONIBILE` con `str(e)`. Gli errori imprevisti li prende la rete di sicurezza di `cerca_normativa`.
- Docstring del modulo: passo 5 "se `RERANK_BASE_URL` è impostata, 50 candidati e riordino" e `RERANK_BASE_URL`
  (facoltativa) tra le variabili; docstring di `_cerca_normativa`: "... → soglia → riordino".
- Commento su `CANDIDATI_RERANK`: perché 50 e perché fisso (design §4 D–E).

- [ ] **Passo 4: test verdi**

`.venv/Scripts/python -m pytest retrieval/tests/test_search.py -q` → tutti passed. Suite intera → passed, 4 skipped.

- [ ] **Passo 4b: rompere apposta i 4 test già verdi al Passo 2** (una rottura alla volta, poi ripristino):
  (a) `_cerca` riceve sempre `CANDIDATI_RERANK` → fallisce `spento_non_chiamato`; (b) `_riordina` su `trovati`
  invece di `sopra_soglia`, e il controllo "vuoto" dopo il riordino → falliscono `nessun_candidato_sopra_soglia` e
  `riceve_solo_i_candidati_sopra_soglia`; (c) `_riordina` restituisce solo `{"id", "punteggio"}` → fallisce
  `risultato_con_i_campi_del_contratto`. `k_maggiore_dei_candidati` protegge da un `[:k]` sostituito da un indice fisso:
  basta dirlo, non serve romperlo. Dopo ogni ripristino: `git diff` su `search.py` uguale a prima della rottura.

- [ ] **Passo 5: commit**

`git commit -m "retrieval: riordino con il reranker in cerca_normativa (RERANK_BASE_URL)"` (solo `search.py` e
`test_search.py`). **Pausa: riepilogo a Diego.**

---

### Task 3: etichetta `reranker` nella valutazione

**File:**
- Modifica: `retrieval/valutazione/valuta.py`
- Modifica: `retrieval/tests/test_valutazione.py`

**Interfacce:**
- Usa (Task 2): `search._cerca(query, titolo, allegato, n)`, `search._riordina(query, risultati)`.
- Produce:
  - `ricerca_reranker(query: str, titolo: str | None, allegato: str | None, n: int) -> list[tuple[str, float]]`
  - `RICERCHE = {"base": ricerca_base, "reranker": ricerca_reranker}`
  - `PUNTEGGI: dict[str, str] = {"base": "coseno", "reranker": "voto del reranker (sigmoide)"}`
  - `controlla_servizi(etichetta: str) -> dict[str, str]` (era senza parametri; con `"reranker"` aggiunge
    `"rerank_base_url"`)
  - `tabella_markdown(intestazione, misure, soglia, voti_reranker: bool = False) -> str`

- [ ] **Passo 1: scrivere i test (rossi) e adattare i finti**

Le quattro `lambda: dict(INTESTAZIONE_FINTA)` diventano `lambda etichetta: dict(INTESTAZIONE_FINTA)`; in
`test_controlla_servizi_registra_gli_indirizzi` la chiamata diventa `controlla_servizi("base")`. Test nuovi:

| Test | Assert |
|---|---|
| `test_ricerca_reranker_riordina_tutti_i_candidati` | `_cerca` finta (registra `k`) restituisce 3 dict con `testo`; `rerank.riordina` finta registra i testi e dà voti `[0.1, 0.9, 0.5]`; risultato `[("b", 0.9), ("c", 0.5), ("a", 0.1)]`, `_cerca` ricevuta con `n=50`, il reranker ha ricevuto **tutti e 3** i testi (anche se il coseno di "a" è 0,10, sotto soglia) |
| `test_ricerche_disponibili` | `set(valuta.RICERCHE) == {"base", "reranker"}` |
| `test_controlla_servizi_reranker_senza_variabile` | `_imposta_variabili`, Qdrant finto completo, `controlla_servizi("reranker")` → `SystemExit` con `match=r"^Errore: .*RERANK_BASE_URL"` |
| `test_controlla_servizi_reranker_registra_l_indirizzo` | con `RERANK_BASE_URL="http://127.0.0.1:8081/v1"`: `righe["rerank_base_url"] == "http://127.0.0.1:8081/v1"` |
| `test_controlla_servizi_base_non_legge_il_reranker` | senza `RERANK_BASE_URL`: `controlla_servizi("base")` funziona e `"rerank_base_url" not in righe` |
| `test_main_scrive_il_tipo_di_punteggio` | `main` con `base` → `"- **punteggio**: coseno"`; `main` con `reranker` (stessa ricerca finta messa anche in `RICERCHE["reranker"]`) → `"- **punteggio**: voto del reranker (sigmoide)"` |
| `test_tabella_markdown_soglia_con_il_reranker` | `tabella_markdown(..., soglia=0.35, voti_reranker=True)`: niente `"casi scartati"`, c'è `"sul coseno"` e `"base"` |

- [ ] **Passo 2: vederli fallire** — `.venv/Scripts/python -m pytest retrieval/tests/test_valutazione.py -q`.

- [ ] **Passo 3: scrivere le modifiche in `valuta.py`**

- `ricerca_reranker`: `search._riordina(query, search._cerca(query, titolo, allegato, n))` → coppie `(id,
  punteggio)`. Docstring: niente soglia, come `base` (stesse posizioni 1–50), e il limite del design §6.4 (un atteso
  sotto soglia che il reranker porta in alto qui non arriverebbe all'agente).
- `controlla_servizi(etichetta)`: dentro lo stesso `try`, se `etichetta == "reranker"`
  `variabile_obbligatoria("RERANK_BASE_URL")` e la riga `rerank_base_url` nel dict restituito; con `base` non si
  legge.
- `main`: `controlla_servizi(etichetta)`; nell'intestazione `"punteggio": PUNTEGGI[etichetta]` dopo `etichetta`;
  `tabella_markdown(..., voti_reranker=etichetta == "reranker")`.
- `tabella_markdown`: con `voti_reranker=True` la sezione diventa `### Soglia attuale (0.35, sul coseno)` con una
  riga: i punteggi di questa misura sono voti del reranker, la soglia agisce sul coseno **prima** del riordino, i casi
  scartati sono quelli della misura `base` dello stesso giorno (stessi 50 candidati). Con `False` la sezione resta
  identica a oggi.
- Docstring del modulo e commento su `RICERCHE`: "La fase 3 aggiungerà" → c'è.

- [ ] **Passo 4: test verdi** — file e poi suite intera.

- [ ] **Passo 5: commit** — `git commit -m "retrieval: etichetta reranker nella valutazione"`. **Pausa: riepilogo a
  Diego.**

---

### Task 4: prova sul sistema vero e README

**File:**
- Modifica: `retrieval/tests/conftest.py` (`_RERANK_ORIGINALE`, fixture `reranker_vero`)
- Modifica: `retrieval/tests/test_sistema_vero.py`
- Modifica: `retrieval/README.md` (sezione nuova "Reranker (esperimento)", dopo "Ricerca (`cerca_normativa`)";
  riga `RERANK_BASE_URL` in "Variabili d'ambiente")

**Interfacce:**
- Usa (Task 1): `rerank.riordina`.

- [ ] **Passo 1: fixture `reranker_vero` in `conftest.py`**

`_RERANK_ORIGINALE: str | None = os.environ.get("RERANK_BASE_URL")`, letto all'import come `_AMBIENTE_ORIGINALE`
(motivo nella "Scelta di Claude" sopra). La fixture salta se la variabile manca o se `GET {base}/models` (timeout
`_TIMEOUT_CONTROLLO`) dà `httpx.HTTPError`; altrimenti `monkeypatch.setenv("RERANK_BASE_URL", ...)`. Non dipende da
`ambiente_vero` (al reranker non servono Qdrant e LM Studio).

- [ ] **Passo 2: test in `test_sistema_vero.py`**

```python
def test_reranker_vero_preferisce_il_testo_pertinente(reranker_vero: None) -> None:
    pertinente = "Il datore di lavoro assicura che ciascun lavoratore riceva una formazione sufficiente ed adeguata in materia di salute e sicurezza."
    estraneo = "La carbonara si prepara con guanciale, uova, pecorino e pepe."
    pertinente_voto, estraneo_voto = riordina("formazione dei lavoratori sulla sicurezza", [pertinente, estraneo])
    assert pertinente_voto > estraneo_voto
```

Aggiornare il docstring del modulo (comando PowerShell con `RERANK_BASE_URL`; "4 skipped" → "5 skipped").

- [ ] **Passo 3: vederlo saltare** senza variabile: suite intera → passed, **5 skipped**.

- [ ] **Passo 4: vederlo girare davvero** (serve **`llama-server` acceso**: chiederlo a Diego, comando nel design §2)

`$env:RERANK_BASE_URL="http://127.0.0.1:8081/v1"; .venv/Scripts/python -m pytest
retrieval/tests/test_sistema_vero.py -v -rs -k reranker` → 1 passed. Poi **rottura apposta**: invertire
temporaneamente l'assert (`<`) → 1 failed, rimettere com'era. Poi suite intera con la variabile impostata → nessun
test di oggi cambia esito (prova del Task 1 sul sistema vero).

- [ ] **Passo 5: prova a mano di `cerca_normativa` con il reranker** (servizi veri: Qdrant, LM Studio,
  `llama-server`), dall'host con `127.0.0.1`: una domanda di prova con `k=5`, mostrare a Diego ids, punteggi e tempo,
  e la stessa domanda a reranker spento. Poi spegnere `llama-server` e mostrare il `SERVIZIO_NON_DISPONIBILE`.

- [ ] **Passo 6: sezione del README** (design §6.5): cosa fa; comando di avvio di `llama-server` (design §2);
  `RERANK_BASE_URL=http://127.0.0.1:8081/v1` (perché `127.0.0.1`); cosa cambia in `cerca_normativa` (50 candidati,
  soglia sul coseno prima del riordino, `punteggio` = voto, quindi può stare sotto la soglia); spento nei container;
  `SERVIZIO_NON_DISPONIBILE` senza ripiego; tempi (~7 s per 50 candidati con Vulkan, ~20 s sul processore); limiti
  (un frammento oltre il 50° resta perso); come lanciare la misura `reranker`.

- [ ] **Passo 7: suite intera** senza variabile → passed, 5 skipped.

- [ ] **Passo 8: commit** — `git commit -m "retrieval: prova del reranker sul sistema vero e README"`. **Pausa:
  riepilogo a Diego**, poi revisione finale (superpowers:requesting-code-review, revisore separato in sola lettura)
  prima della fase 4.

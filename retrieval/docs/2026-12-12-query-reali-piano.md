# Misura delle query reali dell'agente: piano di implementazione

> **Per chi esegue:** skill superpowers:executing-plans, in sessione, con pausa e riepilogo a Diego alla fine
> di ogni compito. Passi con le caselle (`- [ ]`).

**Obiettivo:** uno script che chiede all'agente vero le domande coperte in forma utente, raccoglie le query che
passa a `cerca_normativa` e ne misura la posizione dell'atteso.

**Architettura:** un file nuovo `retrieval/valutazione/query_reali.py` che riusa `valuta.py` (ricerche,
`misura_caso`, `controlla_servizi`, `_commit`, `CANDIDATI`). L'agente è un parametro (`Agente`), così i test
usano un agente finto; la raccolta si salva in JSON e la misura si può rifare da lì (`--da-file`).

**Tecnologie:** Python 3.12, httpx (già in `retrieval/requirements.txt`), pytest.

**Design:** `retrieval/docs/2026-12-12-query-reali-design.md`.

## Vincoli globali

- Codice, commenti, messaggi in italiano; type hint.
- Non si toccano `casi.py`, `search.py`, `valuta.py` (salvo importarne le funzioni).
- File di uscita in `retrieval/valutazione/risultati/`: `AAAA-MM-GG-query-reali-<nome>.json` e
  `AAAA-MM-GG-query-reali-<nome>-<etichetta>.md`; mai sovrascritti (controllo prima di qualunque chiamata,
  apertura con `"x"`, `encoding="utf-8"`, `newline="\n"`).
- Agente predefinito `http://127.0.0.1:8002`, attesa 180 s per domanda.
- Test: `.venv/Scripts/python -m pytest retrieval/tests -q`; la suite oggi è 311 passed, 5 skipped.

## Punti da controllare in revisione

1. L'agente risponde con HTTP 200 ma `errore` non nullo (es. `TEMPO_ESAURITO`): il caso resta nella raccolta
   con l'errore e con le chiamate già fatte (se ci sono); la raccolta continua.
2. L'agente non risponde (connessione rifiutata, timeout, HTTP 500, JSON non valido): stesso trattamento,
   l'errore è il tipo dell'eccezione e il messaggio.
3. Argomenti incompleti o strani da parte del modello (manca `k`, `titolo` assente, `query` non stringa):
   niente eccezione; `query` non stringa si converte con `str`.
4. `--da-file` con un file inesistente o non valido: `SystemExit` con un messaggio chiaro, prima delle ricerche.
5. Un caso senza ricerche (l'agente non ha chiamato `cerca_normativa`): compare nella tabella con "nessuna
   ricerca" e conta come assente nel riepilogo.

---

### Compito 1: raccolta delle query dall'agente

**File:**
- Crea: `retrieval/valutazione/query_reali.py`
- Test: `retrieval/tests/test_query_reali.py`

**Interfacce prodotte:**
```python
Agente = Callable[[str], dict]  # domanda -> corpo JSON della risposta di /chat

@dataclass(frozen=True)
class Chiamata:
    query: str
    titolo: str | None
    allegato: str | None
    k: int | None

@dataclass(frozen=True)
class Raccolta:
    codice: str            # codice del caso, es. "D04-u"
    domanda: str
    chiamate: tuple[Chiamata, ...]
    errore: str | None     # None se l'agente ha risposto senza errore
    secondi: float

def casi_utente() -> list[Caso]                       # CASI con tipo "coperta" e forma "utente", in ordine
def estrai_chiamate(risposta: dict) -> tuple[Chiamata, ...]
def raccogli(casi: list[Caso], agente: Agente,
             orologio: Callable[[], float] = time.perf_counter) -> list[Raccolta]
def agente_http(url: str, attesa: float = 180.0) -> Agente
def raccolte_in_json(raccolte: list[Raccolta], intestazione: dict[str, str]) -> str
def raccolte_da_json(testo: str) -> list[Raccolta]   # ValueError se il testo non è una raccolta valida
```

- [ ] **Passo 1: test che falliscono** in `test_query_reali.py`:
  - `test_casi_utente`: 12 casi, tutti `coperta`/`utente`, il primo `D01-u`.
  - `test_estrai_chiamate_solo_cerca_normativa`: con `strumenti` = registro_formazione + due cerca_normativa
    (`{"query": "a", "k": 5}` e `{"query": "b", "titolo": "III"}`) → `(Chiamata("a", None, None, 5),
    Chiamata("b", "III", None, None))`.
  - `test_estrai_chiamate_risposta_di_errore`: `{"risposta": None, "strumenti": [], "errore": {...}}` → `()`;
    anche senza la chiave `strumenti` → `()`.
  - `test_estrai_chiamate_query_non_stringa`: `{"query": 7}` → `Chiamata("7", None, None, None)`.
  - `test_raccogli_registra_le_chiamate`: agente finto che risponde con una cerca_normativa; orologio finto
    `[0.0, 2.5]` → `Raccolta(codice, domanda, (Chiamata(...),), None, 2.5)`.
  - `test_raccogli_errore_gestito_non_ferma`: agente finto che per il primo caso risponde `errore`
    `{"codice": "TEMPO_ESAURITO", "messaggio": "oltre 150 s"}` e per il secondo normalmente → due raccolte,
    la prima con `errore == "TEMPO_ESAURITO: oltre 150 s"`.
  - `test_raccogli_eccezione_non_ferma`: agente finto che solleva `httpx.ConnectError("rifiutata")` → raccolta
    con `errore == "ConnectError: rifiutata"`, `chiamate == ()`, e il caso dopo viene raccolto.
  - `test_agente_http`: con `httpx.MockTransport` (parametro nascosto `trasporto` di `agente_http`, solo per i
    test) controlla `POST {url}/chat`, corpo con `messaggi == [{"ruolo": "utente", "contenuto": domanda}]` e un
    `conversazione_id` stringa; risposta 500 → `httpx.HTTPStatusError`.
  - `test_json_andata_e_ritorno`: `raccolte_da_json(raccolte_in_json(r, {...})) == r`; testo `"{}"` o
    `"non json"` → `ValueError`.
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest retrieval/tests/test_query_reali.py -q` → falliscono
  (modulo assente).
- [ ] **Passo 3:** scrivere le funzioni. `agente_http(url, attesa=180.0, trasporto=None)` usa
  `httpx.Client(timeout=attesa, transport=trasporto)`, `raise_for_status()`, `uuid4()` per l'id. L'errore
  gestito diventa `f"{codice}: {messaggio}"`; un'eccezione `f"{type(e).__name__}: {e}"`. JSON con
  `ensure_ascii=False`, `indent=2`, chiavi `intestazione` e `casi`.
- [ ] **Passo 4:** stessi test → passano; poi la suite intera.
- [ ] **Passo 5:** rompere apposta un punto (es. non catturare l'eccezione in `raccogli`) e vedere fallire il
  test giusto; ripristinare.
- [ ] **Passo 6:** commit `retrieval: raccolta delle query reali dall'agente (query_reali.py)`. Pausa con
  riepilogo a Diego.

### Compito 2: misura e tabella

**File:** modifica `retrieval/valutazione/query_reali.py`, test in `retrieval/tests/test_query_reali.py`.

**Interfacce:**
- Usa da `valuta.py`: `Ricerca`, `misura_caso(caso, ricerca, orologio)`, `Misura`, `CANDIDATI`; da `casi.py`
  `Caso`, `CASI`.
- Produce:
```python
def copiata(query: str, domanda: str) -> bool

@dataclass(frozen=True)
class RigaQuery:
    raccolta: Raccolta
    chiamata: Chiamata | None   # None: l'agente non ha cercato (o errore senza ricerche)
    misura: Misura | None       # None quando chiamata è None
    utente: Misura              # forma utente del caso, stessa ricerca
    agente: Misura | None       # forma agente del caso (None se manca in CASI)

def misura_raccolte(raccolte: list[Raccolta], ricerca: Ricerca) -> list[RigaQuery]
def tabella_query_reali(intestazione: dict[str, str], righe: list[RigaQuery]) -> str
```

- [ ] **Passo 1: test che falliscono:**
  - `test_copiata`: `copiata("Chi deve nominare il medico competente?", "chi deve nominare il medico
    competente")` è vero; con parole diverse falso; spazi agli estremi ignorati.
  - `test_misura_raccolte_una_riga_per_ricerca`: raccolta di `D07-u` con due chiamate e ricerca finta → due
    righe; la `misura` della prima usa la query e i filtri della chiamata (la ricerca finta registra gli
    argomenti ricevuti: `(query, titolo, allegato, CANDIDATI)`); `utente.caso.codice == "D07-u"`,
    `agente.caso.codice == "D07-a"`.
  - `test_misura_raccolte_senza_ricerche`: raccolta senza chiamate → una riga con `chiamata is None` e
    `misura is None`.
  - `test_misura_raccolte_codice_sconosciuto`: raccolta con codice `"X99-u"` → `ValueError` (JSON non nostro).
  - `test_tabella_query_reali`: con righe scritte a mano controlla: una riga per ricerca con query, "sì"/"no"
    di copiata, posizione; "nessuna ricerca" e "errore agente: TEMPO_ESAURITO: ..." dove serve; nel riepilogo
    "al 1° posto", "nei primi 5", MRR calcolati sulla **migliore** posizione per caso (caso con due ricerche
    in posizione 7 e 2 conta come 2), e le stesse cifre per forma utente e agente; numero di casi senza
    ricerca e di query copiate. Le `|` dentro una query diventano `/` (non rompono la tabella).
- [ ] **Passo 2:** test → falliscono.
- [ ] **Passo 3:** scrivere. La misura della query riusa `misura_caso(dataclasses.replace(caso, domanda=query,
  titolo=..., allegato=...), ricerca)`; forma utente e agente con `misura_caso` sui casi di `CASI`. Il riepilogo
  riusa la formula di `riepilogo_forma` (1/posizione, 0 se assente), su liste di posizioni.
- [ ] **Passo 4:** test → passano; suite intera.
- [ ] **Passo 5:** rompere apposta (es. riepilogo sulla prima posizione invece della migliore) e vedere fallire
  `test_tabella_query_reali`; ripristinare.
- [ ] **Passo 6:** commit `retrieval: misura e tabella delle query reali`. Pausa con riepilogo.

### Compito 3: comando, file e README

**File:** modifica `retrieval/valutazione/query_reali.py`, `retrieval/README.md` (sezione della
valutazione); test in `retrieval/tests/test_query_reali.py`.

**Interfaccia prodotta:**
```python
def main(argv: list[str] | None = None, cartella: Path = CARTELLA_RISULTATI, oggi: date | None = None,
         agente: Agente | None = None) -> Path   # restituisce il percorso del .md scritto
```
Opzioni: `--nome` (obbligatoria, solo lettere minuscole, cifre e `-`), `--etichetta` (`base` predefinita,
scelte da `RICERCHE`), `--agente` (predefinito `http://127.0.0.1:8002`), `--da-file` (percorso di un JSON).
`agente` è per i test (se `None` si usa `agente_http(--agente)`).

- [ ] **Passo 1: test che falliscono** (con `controlla_servizi` e `_commit` sostituiti da `monkeypatch`,
  ricerca finta in `RICERCHE`, agente finto, `tmp_path`):
  - `test_main_scrive_json_e_tabella`: crea `2026-12-13-query-reali-prova.json` e
    `2026-12-13-query-reali-prova-base.md`; l'intestazione del .md contiene `nome`, `etichetta`, `agente`,
    `commit`, `candidati`.
  - `test_main_non_sovrascrive`: con il .json già presente → `SystemExit` e l'agente finto **non** è stato
    chiamato; idem con il .md già presente.
  - `test_main_da_file`: con `--da-file` scrive solo il .md (nome dal `--nome`), non chiama l'agente; con un
    file inesistente o non valido → `SystemExit` con "da-file" nel messaggio.
  - `test_main_nome_non_valido`: `--nome "../x"` → `SystemExit`.
  - `test_main_errore_ricerca_ferma`: ricerca finta che solleva → `SystemExit` che nomina il caso; il .json
    della raccolta resta scritto (la raccolta, che costa minuti, non si perde).
- [ ] **Passo 2:** test → falliscono.
- [ ] **Passo 3:** scrivere `main` e `if __name__ == "__main__": main()`. Ordine: argomenti → servizi
  (`controlla_servizi(etichetta)`) → controllo file di uscita → raccolta (o lettura) → scrittura JSON → ricerca
  di riscaldamento → misure → scrittura .md → stampa. Gli errori della ricerca fermano tutto come
  `_cerca_o_fermati` di `valuta.py`.
- [ ] **Passo 4:** test → passano; suite intera (attesi 311 + nuovi passed, 5 skipped).
- [ ] **Passo 5:** README: comando, cosa misura, i due file, `--da-file` e il limite "una passata è un
  campione".
- [ ] **Passo 6:** prova a mano senza agente: `--da-file` su un JSON scritto a mano con due casi, Qdrant e
  LM Studio accesi (solo se Diego vuole accenderli oggi; altrimenti domani con l'agente).
- [ ] **Passo 7:** commit `retrieval: comando query_reali e README`. Pausa con riepilogo.

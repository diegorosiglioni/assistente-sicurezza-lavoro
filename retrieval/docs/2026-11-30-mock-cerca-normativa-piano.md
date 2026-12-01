# Mock di `cerca_normativa`: piano di implementazione

> **Esecuzione:** superpowers:executing-plans, **in sessione, passo per passo**, davanti a Diego.
> Prima di ogni compito: spiegare cosa e perché (con alternative scartate). Dopo ogni compito:
> 2-3 domande di verifica. I passi usano le caselle (`- [ ]`).

**Obiettivo:** `retrieval/search.py` con una `cerca_normativa` finta che rispetta alla lettera il contratto,
errori compresi, così Federica può integrarla nel server MCP.

**Architettura:** un modulo con due tipi di parti. Quelle che **restano** nella versione vera sono la
validazione, i filtri, la soglia e la risposta. Quelle **usa e getta** sono il corpus di 10 commi veri, il
punteggio per parole in comune, le parole chiave nascoste e il guasto simulato. Si testa solo la
funzione pubblica.

**Tecnologie:** Python 3.12 (solo libreria standard), pytest in un `.venv` locale.

**Design:** `retrieval/docs/2026-11-30-mock-cerca-normativa-design.md` (revisione 2).
**Contratto di riferimento:** `docs/contratti.md`, sezione 1, nella versione del branch `docs/contratto-cerca-normativa`.

## Vincoli globali

- Firma: `cerca_normativa(query: str, titolo: str | None = None, allegato: str | None = None, k: int = 5) -> dict`.
- Risposta: sempre e solo le chiavi `query`, `filtri` (`{"titolo", "allegato"}`), `risultati`, `errore`.
- Ogni risultato ha esattamente: `id, testo, titolo, titolo_nome, capo, capo_nome, sezione, sezione_nome,
  articolo, articolo_rubrica, comma, allegato, fonte, url, punteggio`.
- `errore` è `null` oppure `{"codice", "messaggio"}`, più `valori_validi` solo per `FILTRO_NON_VALIDO`.
- **Mai eccezioni** verso il chiamante.
- Testo dei frammenti copiato **verbatim** da `data/raw/dlgs81_2008_akn.xml`, togliendo solo i marcatori `((`/`))`.
- Variabili d'ambiente lette **a ogni chiamata**: `RETRIEVAL_SOGLIA_PUNTEGGIO` (predefinita 0.45) e
  `RETRIEVAL_MOCK_GUASTO` (`"1"` = guasto).
- Italiano per nomi, commenti e messaggi. Type hint ovunque. Commit `retrieval: <cosa fa>`.
- Si tocca solo `retrieval/` (più `.venv/`, che è già in `.gitignore`).

## Punti critici da verificare in revisione

1. Una domanda fatta solo di parole vuote (`"il di la"`) deve dare `NESSUN_RISULTATO` senza dividere per zero → Compito 5.
2. Un filtro passato come stringa vuota o di soli spazi va trattato come "nessun filtro" → Compito 3.
3. Un allegato valido ma senza frammenti (`"VII"`, che è solo un'immagine) deve dare `NESSUN_RISULTATO`
   con "punteggio massimo 0.00", senza crash su un `max()` di lista vuota → Compito 5.
4. Se `RETRIEVAL_SOGLIA_PUNTEGGIO` non è un numero si usa 0.45 → Compito 5.
5. Input del tipo sbagliato (`query=None`, `k="5"`, `k=True`, `titolo=3`) devono dare errori nel dict,
   non eccezioni → Compiti 2 e 3.

---

### Task 1 (compito 1): ambiente, scheletro e costanti

**File:**
- Crea: `retrieval/requirements-dev.txt` (`pytest>=8`), `retrieval/__init__.py` (vuoto),
  `retrieval/tests/__init__.py` (vuoto), `retrieval/tests/conftest.py`, `retrieval/search.py`
- Test: `retrieval/tests/test_search.py`

**Interfacce prodotte:** `TITOLI_VALIDI: list[str]` e `ALLEGATI_VALIDI: list[str]`, copiati dal contratto
nello stesso ordine e scritti per esteso: con `X-bis`, `I-bis`, `3A` e `3B` un generatore di numeri
romani non serve.

- [x] **Passo 1: ambiente.** `python -m venv .venv && .venv/Scripts/python -m pip install -r retrieval/requirements-dev.txt`.
  Atteso: `.venv/Scripts/python -m pytest --version` stampa `pytest 8.x`.
- [x] **Passo 2: `conftest.py`** con una fixture `autouse` che toglie `RETRIEVAL_MOCK_GUASTO` e
  `RETRIEVAL_SOGLIA_PUNTEGGIO` tramite `monkeypatch.delenv(..., raising=False)`.
- [x] **Passo 3: test che falliscono**

```python
from retrieval.search import ALLEGATI_VALIDI, TITOLI_VALIDI

def test_titoli_validi():
    assert len(TITOLI_VALIDI) == 14
    assert TITOLI_VALIDI[0] == "I" and TITOLI_VALIDI[-1] == "XIII"
    assert TITOLI_VALIDI.index("X-bis") == TITOLI_VALIDI.index("X") + 1

def test_allegati_validi():
    assert len(ALLEGATI_VALIDI) == len(set(ALLEGATI_VALIDI)) == 55
    assert ALLEGATI_VALIDI[:5] == ["I", "I-bis", "II", "3A", "3B"]
    assert ALLEGATI_VALIDI[-1] == "LI"
    assert {"XLIII-bis", "XLIII-ter"} <= set(ALLEGATI_VALIDI) and "III" not in ALLEGATI_VALIDI
```

- [x] **Passo 4: verificare che falliscano.** Comando: `.venv/Scripts/python -m pytest retrieval/tests -v`. Atteso: errore di import.
- [x] **Passo 5: `retrieval/search.py`** con una docstring di modulo che spiega quali parti sono vere e quali finte, più le due costanti.
- [x] **Passo 6: verificare che passino.** Atteso `2 passed`.
- [x] **Passo 7: commit** `retrieval: scheletro di search.py con titoli e allegati validi`.

### Task 2 (compito 2): `cerca_normativa` e `PARAMETRI_NON_VALIDI`

**File:** modifica `retrieval/search.py` e `retrieval/tests/test_search.py`

**Interfacce prodotte:**
- `cerca_normativa(...)` (firma del contratto). Per ora, se i parametri sono validi, restituisce
  `risultati=[]` e `errore=None`.
- `_errore(codice: str, messaggio: str, **altri_campi) -> dict`
- `_risposta(query: object, titolo: str | None, allegato: str | None, risultati: list[dict], errore: dict | None) -> dict`

- [x] **Passo 1: test che falliscono**

```python
import pytest
from retrieval.search import cerca_normativa

def test_risposta_ha_le_chiavi_del_contratto():
    r = cerca_normativa("formazione")
    assert set(r) == {"query", "filtri", "risultati", "errore"}
    assert r["filtri"] == {"titolo": None, "allegato": None}

@pytest.mark.parametrize("query", ["", "   ", None, 42])
def test_query_vuota_o_non_stringa(query):
    r = cerca_normativa(query)
    assert r["errore"]["codice"] == "PARAMETRI_NON_VALIDI" and r["risultati"] == []

@pytest.mark.parametrize("k", [0, 21, -1, "5", 2.5, True])
def test_k_fuori_intervallo_o_non_intero(k):
    assert cerca_normativa("formazione", k=k)["errore"]["codice"] == "PARAMETRI_NON_VALIDI"

@pytest.mark.parametrize("k", [1, 20])
def test_k_agli_estremi_accettato(k):
    assert cerca_normativa("formazione", k=k)["errore"] is None

def test_titolo_e_allegato_insieme():
    r = cerca_normativa("formazione", titolo="III", allegato="VI")
    assert r["errore"]["codice"] == "PARAMETRI_NON_VALIDI"
    assert set(r["errore"]) == {"codice", "messaggio"}
```

- [x] **Passo 2: verificare che falliscano.**
- [x] **Passo 3: implementare.** `k` è valido solo se `type(k) is int` e `1 <= k <= 20` (`type(...) is int`
  esclude i `bool`). I messaggi devono dire cosa correggere. `query` viene restituita così come è arrivata.
- [x] **Passo 4: verificare che passino** (tutta la suite).
- [x] **Passo 5: commit** `retrieval: validazione dei parametri di cerca_normativa`.

### Task 3 (compito 3): filtri e `FILTRO_NON_VALIDO`

**File:** modifica `retrieval/search.py` e `retrieval/tests/test_search.py`

**Interfacce prodotte:** `_normalizza_filtro(valore: object, validi: list[str]) -> tuple[str | None, bool]`,
che restituisce la forma canonica e un flag "valido". `None`, `""` e stringhe di soli spazi danno
`(None, True)`. Ogni altro valore si confronta con `str(valore).strip().upper()` sulla versione maiuscola
dei valori validi (`"X-BIS"` → `"X-bis"`). La normalizzazione avviene **prima** di tutti i controlli, e in
`filtri` va la forma canonica oppure, se il filtro non è valido, il valore ricevuto.

- [x] **Passo 1: test che falliscono**

```python
@pytest.mark.parametrize("ricevuto,canonico", [(" iii ", "III"), ("x-BIS", "X-bis")])
def test_titolo_normalizzato(ricevuto, canonico):
    r = cerca_normativa("formazione", titolo=ricevuto)
    assert r["errore"] is None or r["errore"]["codice"] == "NESSUN_RISULTATO"
    assert r["filtri"] == {"titolo": canonico, "allegato": None}

def test_allegato_normalizzato():
    assert cerca_normativa("valori", allegato="xliii-TER")["filtri"]["allegato"] == "XLIII-ter"

@pytest.mark.parametrize("vuoto", ["", "  "])
def test_filtro_vuoto_equivale_a_nessun_filtro(vuoto):
    r = cerca_normativa("attrezzature", titolo=vuoto, allegato="VI")
    assert r["errore"] is None
    assert r["filtri"] == {"titolo": None, "allegato": "VI"}

@pytest.mark.parametrize("titolo", ["XIV", "3", 3, "ABC"])
def test_titolo_inesistente(titolo):
    e = cerca_normativa("formazione", titolo=titolo)["errore"]
    assert e["codice"] == "FILTRO_NON_VALIDO" and e["valori_validi"] == TITOLI_VALIDI

@pytest.mark.parametrize("allegato", ["LII", "III"])
def test_allegato_inesistente(allegato):
    e = cerca_normativa("formazione", allegato=allegato)["errore"]
    assert e["codice"] == "FILTRO_NON_VALIDO" and e["valori_validi"] == ALLEGATI_VALIDI
```

- [x] **Passo 2: verificare che falliscano.**
- [x] **Passo 3: implementare** il controllo dopo quello dei parametri. Per `"III"` come allegato, il
  messaggio deve suggerire `3A`/`3B`.
- [x] **Passo 4: verificare che passino** (tutta la suite).
- [x] **Passo 5: commit** `retrieval: filtri titolo e allegato con FILTRO_NON_VALIDO`.

### Task 4 (compito 4): corpus vero, punteggio e ricerca

**File:** modifica `retrieval/search.py` e `retrieval/tests/test_search.py`

**Interfacce prodotte:**
- `_FRAMMENTI: list[dict]`: i 10 frammenti della tabella del design, con tutti i campi del risultato **tranne** `punteggio`.
- `_PAROLE_CHIAVE_FINTE: dict[str, str]` (`id` → parole in più usate solo nel punteggio). Contenuto minimo:
  `art71_c7`, `art73_c4` e `art73_c5` → `"carrello elevatore muletto"`; `art37_c1` → `"corso"`.
- `_parole_significative(testo: str) -> set[str]`: `re.findall(r"\w+", testo.lower())`, poi tolte le parole
  di 2 caratteri o meno e quelle di `_PAROLE_VUOTE` (articoli, preposizioni articolate, `quali`, `quale`,
  `cosa`, `deve`, `devono`, `sono`, `come`, `chi`, `per`, `con`, `che`, `una`, `del`, `può`, `puo`...).
- `_punteggio(query: str, frammento: dict) -> float`: quota delle parole significative della query presenti
  in `testo` + `_PAROLE_CHIAVE_FINTE.get(id, "")`, arrotondata a 2 decimali; `0.0` se la query non ha
  parole significative.

**Come si costruisce il corpus:** uno script usa e getta nello scratchpad, **non** versionato, estrae dall'XML
il testo dei 10 frammenti (con `" ".join(...split())` e senza `((`/`))`). Lo si guarda insieme e lo si incolla in
`_FRAMMENTI`. `testo` = `"Art. {N} - {rubrica}\n{testo del comma}"`, oppure `"Allegato {N} - {nome}\n{testo}"`.
Campi:
- `fonte` per gli articoli: `"D.Lgs. 81/2008, art. {articolo}, comma {comma}"`;
- `url` per gli articoli: URN Normattiva `...;81~art{articolo}`;
- per gli allegati: `titolo`, `titolo_nome`, `capo`, `capo_nome`, `sezione`, `sezione_nome`, `articolo`,
  `articolo_rubrica`, `comma` e `url` valgono `None`, e `fonte` = `"D.Lgs. 81/2008, Allegato VI, punto 1.1"` /
  `"D.Lgs. 81/2008, Allegato XXXIII, punto 1"`.

Nomi: titolo I = "Principi comuni"; titolo III = "Uso delle attrezzature di lavoro e dei dispositivi di
protezione individuale"; capo I/III = "Gestione della prevenzione nei luoghi di lavoro"; III/I = "Uso delle
attrezzature di lavoro"; III/II = "Uso dei dispositivi di protezione individuale"; sezione I/III/I = "Misure di
tutela e obblighi"; sezione I/III/IV = "Formazione, informazione e addestramento".

**Ricerca:** si applica il filtro, si calcola il punteggio, si tengono i frammenti con `punteggio >= 0.45`
(soglia fissa in questo compito), si ordinano in modo decrescente con ordinamento stabile e si prendono i
primi `k`. Ogni risultato è una **copia** con `punteggio` aggiunto.

- [x] **Passo 1: estrarre i 10 testi** con lo script e mostrarli a Diego. (Generati dall'XML con lo script; **da rileggere insieme** alla prossima sessione.)
- [x] **Passo 2: test che falliscono**

```python
from retrieval.search import _FRAMMENTI

CAMPI = {"id", "testo", "titolo", "titolo_nome", "capo", "capo_nome", "sezione", "sezione_nome",
         "articolo", "articolo_rubrica", "comma", "allegato", "fonte", "url", "punteggio"}

def test_corpus_rispetta_il_contratto():
    assert len(_FRAMMENTI) == 10
    for f in _FRAMMENTI:
        assert set(f) == CAMPI - {"punteggio"}
        assert "((" not in f["testo"] and "))" not in f["testo"]
        if f["allegato"] is None:
            assert f["id"] == f"art{f['articolo']}_c{f['comma']}"
            assert f["fonte"] == f"D.Lgs. 81/2008, art. {f['articolo']}, comma {f['comma']}"
            assert f["testo"].startswith(f"Art. {f['articolo']} - {f['articolo_rubrica']}\n{f['comma']}.")
        else:
            assert f["id"].startswith(f"all{f['allegato']}_p") and f["titolo"] is None

def test_testo_verbatim_art73_c4():
    f = next(x for x in _FRAMMENTI if x["id"] == "art73_c4")
    assert "conoscenze e responsabilita' particolari di cui all'articolo 71, comma 7" in f["testo"]

def test_carrello_elevatore_trova_art73():
    r = cerca_normativa("formazione carrello elevatore")
    ids = [x["id"] for x in r["risultati"]]
    assert r["errore"] is None and "art73_c4" in ids and "art71_c7" in ids
    assert all(set(x) == CAMPI for x in r["risultati"])
    assert all("carrello" not in x["testo"].lower() for x in r["risultati"])  # parole chiave mai restituite

def test_risultati_ordinati_e_sopra_soglia():
    p = [x["punteggio"] for x in cerca_normativa("formazione dei lavoratori")["risultati"]]
    assert len(p) >= 2 and p == sorted(p, reverse=True) and min(p) >= 0.45

def test_filtro_titolo_applicato():
    r = cerca_normativa("formazione lavoratori", titolo="III")
    assert r["risultati"] and all(x["titolo"] == "III" for x in r["risultati"])

def test_filtro_allegato_applicato():
    r = cerca_normativa("attrezzature di lavoro", allegato="VI")
    assert [x["id"] for x in r["risultati"]] == ["allVI_p1"]

def test_sezione_valorizzata():
    r = cerca_normativa("formazione lavoratori", titolo="I")
    art37 = next(x for x in r["risultati"] if x["id"] == "art37_c1")
    assert art37["sezione"] == "IV"

def test_k_limita_i_risultati():
    assert len(cerca_normativa("formazione lavoratori", k=1)["risultati"]) == 1

def test_corpus_non_modificato():
    cerca_normativa("formazione carrello elevatore")
    assert all("punteggio" not in f for f in _FRAMMENTI)
```

- [x] **Passo 3: verificare che falliscano.**
- [x] **Passo 4: implementare** il corpus, le parole chiave, `_parole_significative`, `_punteggio` e la ricerca.
- [x] **Passo 5: verificare che passino** (tutta la suite). Se un test di ricerca fallisce per come è scritto
  il testo vero (per esempio una parola che manca), si usa superpowers:systematic-debugging e si decide
  insieme se cambiare la query del test o le parole chiave, **mai** il testo di legge.
- [x] **Passo 6: commit** `retrieval: corpus di commi veri e ricerca per parole in comune`.

### Task 5 (compito 5): soglia configurabile e `NESSUN_RISULTATO`

**File:** modifica `retrieval/search.py` e `retrieval/tests/test_search.py`

**Interfacce prodotte:** `_soglia() -> float`, che legge `RETRIEVAL_SOGLIA_PUNTEGGIO` e restituisce 0.45
se la variabile manca o non è un numero.

- [x] **Passo 1: test che falliscono**

```python
def test_domanda_fuori_tema_bloccata_dalla_soglia():
    # Verifica lo STRUMENTO: anche se l'agente cerca quando non dovrebbe, la soglia non restituisce nulla.
    r = cerca_normativa("come si prepara la carbonara")
    assert r["risultati"] == [] and r["errore"]["codice"] == "NESSUN_RISULTATO"
    assert "soglia 0.45" in r["errore"]["messaggio"]

def test_domanda_pertinente_ma_non_coperta():
    # Caso realistico: l'agente fa bene a cercare, ma il D.Lgs. 81/2008 non contiene la risposta.
    assert cerca_normativa("Quanti giorni di ferie spettano?")["errore"]["codice"] == "NESSUN_RISULTATO"

def test_solo_parole_vuote():
    assert cerca_normativa("il di la")["errore"]["codice"] == "NESSUN_RISULTATO"

def test_allegato_valido_senza_frammenti():
    e = cerca_normativa("attrezzature", allegato="VII")["errore"]
    assert e["codice"] == "NESSUN_RISULTATO" and "punteggio massimo 0.00" in e["messaggio"]

def test_soglia_da_variabile_ambiente(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", "1.01")
    r = cerca_normativa("formazione carrello elevatore")
    assert r["errore"]["codice"] == "NESSUN_RISULTATO" and "< soglia 1.01" in r["errore"]["messaggio"]

def test_soglia_non_numerica_usa_predefinita(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", "abc")
    assert cerca_normativa("formazione carrello elevatore")["errore"] is None
```

- [x] **Passo 2: verificare che falliscano** (quelli sulla variabile d'ambiente e sul messaggio).
- [x] **Passo 3: implementare.** Messaggio esatto:
  `f"Nessun passaggio pertinente trovato (punteggio massimo {massimo:.2f} < soglia {soglia:.2f})."`,
  dove `massimo` vale 0.0 se dopo il filtro non resta nessun frammento.
- [x] **Passo 4: verificare che passino** (tutta la suite).
- [x] **Passo 5: commit** `retrieval: soglia di punteggio e NESSUN_RISULTATO`.

### Task 6 (compito 6): guasto simulato, README e verifica finale

**File:** modifica `retrieval/search.py`, `retrieval/tests/test_search.py` e `retrieval/README.md`

- [x] **Passo 1: test che falliscono**

```python
def test_guasto_simulato(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_MOCK_GUASTO", "1")
    r = cerca_normativa("formazione carrello elevatore")
    assert r["errore"]["codice"] == "SERVIZIO_NON_DISPONIBILE" and r["risultati"] == []

def test_parametri_controllati_prima_del_guasto(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_MOCK_GUASTO", "1")
    assert cerca_normativa("")["errore"]["codice"] == "PARAMETRI_NON_VALIDI"

def test_guasto_disattivato_con_valore_diverso_da_1(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_MOCK_GUASTO", "0")
    assert cerca_normativa("formazione carrello elevatore")["errore"] is None
```

- [x] **Passo 2: verificare che falliscano.**
- [x] **Passo 3: implementare** il controllo dopo i filtri e prima della ricerca. Messaggio:
  `"Servizio di ricerca non disponibile (simulato con RETRIEVAL_MOCK_GUASTO=1)."`.
- [x] **Passo 4: verificare che passino** (tutta la suite).
- [x] **Passo 5: aggiornare `retrieval/README.md`.** Aggiungere una sezione "Mock di cerca_normativa" con:
  come importarla, come avviare i test, cosa è finto (compreso il trucco delle parole chiave), l'uso di
  `RETRIEVAL_MOCK_GUASTO` e una query di esempio per ogni codice di errore. Per `NESSUN_RISULTATO` l'esempio è
  "Quanti giorni di ferie spettano?" (pertinente ma non coperta dal decreto), non una domanda fuori tema.
  Annotare in una sezione "Query per la valutazione" le domande pertinenti ma non coperte (ferie, fumo in
  ufficio, durata del corso per il carrello elevatore → Accordo Stato-Regioni), che serviranno al compito 8.
  Spuntare il mock nella sezione Stato.
- [x] **Passo 6: verifica finale.**
  - `.venv/Scripts/python -m pytest retrieval/tests -v`: tutti verdi.
  - Prova manuale: `.venv/Scripts/python -c "import json; from retrieval.search import cerca_normativa; print(json.dumps(cerca_normativa('formazione carrello elevatore', titolo='III', k=2), ensure_ascii=False, indent=2))"`,
    da confrontare con l'esempio del contratto.
- [x] **Passo 7: commit** `retrieval: guasto simulato e documentazione del mock`
  (insieme a design e piano in `retrieval/docs/` e alla nota sui commi lunghi in `data/raw/README.md`).

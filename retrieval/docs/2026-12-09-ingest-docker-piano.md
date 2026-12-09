# Piano: servizio `ingest` in Docker (compito 7)

> **Per chi esegue:** SKILL OBBLIGATORIA: superpowers:executing-plans (scelta di Diego: in questa sessione,
> passo per passo, pausa alla fine di ogni Task). I passi usano le caselle (`- [ ]`).

**Obiettivo:** con `docker compose up` il servizio `ingest` fa l'ingestion vera, aspettando Qdrant se non è
ancora pronto.

**Architettura:** `index.py` guadagna `qdrant_pronto` (GET `/readyz`) e `attendi_qdrant` (tentativi ripetuti),
chiamati da `main` dopo il controllo delle variabili e prima di leggere il decreto. `retrieval/Dockerfile`
installa `retrieval/requirements.txt`, copia `retrieval/` e l'XML in `/srv` e lancia `python -m
retrieval.ingest.index` come `ENTRYPOINT`. Il README spiega come si usa.

**Tecnologie:** Python 3.12, httpx, qdrant-client, Docker Compose, pytest.

**Design:** [`2026-12-09-ingest-docker-design.md`](2026-12-09-ingest-docker-design.md).

## Vincoli globali

- Si tocca solo `retrieval/` (e il `.env` locale di Diego, non versionato). Niente `docker-compose.yml`,
  `.dockerignore`, `.env.example`, Dockerfile altrui.
- Attesa: `GET {QDRANT_URL senza "/" finale}/readyz`, pronto solo con codice 200; un tentativo ogni **2 s**,
  **15** tentativi (circa **30 s**); costanti nel codice.
- Messaggio di attesa stampato **una volta sola**; scaduto il tempo `SystemExit("Errore: Qdrant non pronto dopo
  circa 30 s (<url>).")`, niente traceback.
- Dockerfile: `python:3.12-slim`, `WORKDIR /srv`, `PYTHONUNBUFFERED=1`, `ENTRYPOINT ["python", "-m",
  "retrieval.ingest.index"]`, XML dentro l'immagine.
- Codice commentato in italiano, type hint; ogni test nuovo visto fallire prima.
- Test: `.venv/Scripts/python -m pytest retrieval/tests -q` (oggi **209 passed, 4 skipped**).

## Attenzione in revisione

1. **`.env` vecchio** (senza `EMBEDDING_BASE_URL`, come quello di Diego oggi): `ingest` deve dire quale variabile
   manca, non dare un traceback. Verificato nel Task 2, Passo 3.
2. **`QDRANT_URL` con la barra finale** (`http://qdrant:6333/`): la richiesta deve andare a `.../readyz` senza
   doppia barra. Test `test_qdrant_pronto` del Task 1 (usa l'URL con la barra).
3. **Qdrant che non arriva mai** (`--no-deps` con Qdrant fermo): errore dopo circa 30 s, mai un'attesa infinita.
   Test `test_attendi_qdrant_mai_pronto` (Task 1) e Task 2, Passo 7.
4. **Ingestion interrotta** (Ctrl+C durante la prima `docker compose up`): il rilancio deve rifare tutto, non
   servire la collezione parziale come completa. Già coperto da `test_ricrea_se_incompleta`; il README dice di
   rilanciare (Task 2).
5. **LM Studio spento o senza `bge-m3`** durante l'ingestion nel container: "Errore: ..." chiaro (già coperto da
   `test_embedding.py`); il README dice cosa controllare (Task 2).

---

### Task 1: attesa di Qdrant in `index.py`

**File:**
- Modifica: `retrieval/ingest/index.py` (import, docstring del modulo, costanti, due funzioni, `main`)
- Test: `retrieval/tests/test_index.py`

**Interfacce:**
- Produce (in `retrieval/ingest/index.py`):
  - `TENTATIVI_QDRANT: int = 15`, `INTERVALLO_QDRANT: float = 2` (secondi), `TIMEOUT_CONTROLLO_QDRANT: float = 2`
    (secondi, timeout di una singola richiesta);
  - `qdrant_pronto(url: str) -> bool`: `httpx.get(f"{url.rstrip('/')}/readyz", timeout=TIMEOUT_CONTROLLO_QDRANT)`;
    `True` solo con `status_code == 200`; `httpx.HTTPError` e `httpx.InvalidURL` → `False` (non solleva mai);
  - `attendi_qdrant(url: str, pronto: Callable[[str], bool] = qdrant_pronto, dormi: Callable[[float], None] =
    time.sleep) -> bool`: fino a `TENTATIVI_QDRANT` tentativi, `dormi(INTERVALLO_QDRANT)` **tra** un tentativo e
    l'altro (non dopo l'ultimo); al primo tentativo fallito stampa una volta `"In attesa di Qdrant (<url>)..."`
    con `flush=True`; restituisce `True` appena pronto, `False` alla fine.
- `main`: subito dopo le 4 `variabile_obbligatoria`, `if not attendi_qdrant(url_qdrant): raise
  SystemExit(f"Errore: Qdrant non pronto dopo circa {TENTATIVI_QDRANT * INTERVALLO_QDRANT:.0f} s ({url_qdrant}).")`.

> **Nota di modifica (Task 2, Passo 7, approvata da Diego, strada A).** Con Qdrant spento e `--no-deps`
> l'errore arrivava dopo 1 min 49 s: il nome `qdrant` non esiste nel DNS di Docker e la risposta impiega ~4 s
> (`httpx.get` ~8 s), un tempo che `timeout=2` non copre. 15 tentativi fissi presupponevano tentativi istantanei.
> Ora il limite è sul **tempo**: `ATTESA_MASSIMA_QDRANT: float = 30` al posto di `TENTATIVI_QDRANT`,
> `attendi_qdrant(..., orologio=time.monotonic)`, stop quando dopo la pausa si sarebbe oltre i 30 s; test
> `test_attendi_qdrant_mai_pronto` con un orologio finto (15 tentativi a 0, 2, ..., 28 s) e nuovo
> `test_attendi_qdrant_tentativi_lenti` (tentativi da 8 s → 3 tentativi). Il messaggio d'errore non cambia.

- [ ] **Passo 1: helper per le variabili nei test di `main`**

In `test_index.py` estrarre il ciclo `monkeypatch.setenv` di `test_main_qdrant_non_disponibile` in
`_imposta_variabili(monkeypatch) -> None` (stessi 4 valori, `QDRANT_URL=http://qdrant:6333`) e usarlo lì.
Suite del file verde (nessun comportamento cambiato).

- [ ] **Passo 2: scrivere i test che falliscono**

```python
class _Risposta:
    """Basta lo status_code: qdrant_pronto non guarda altro."""
    def __init__(self, codice: int) -> None:
        self.status_code = codice


@pytest.mark.parametrize("esito, atteso", [
    (200, True),
    (503, False),                                   # Qdrant risponde ma sta ancora caricando
    (httpx.ConnectError("rifiutata"), False),       # Qdrant spento o non ancora in ascolto
], ids=["pronto", "non_pronto", "spento"])
def test_qdrant_pronto(esito, atteso, monkeypatch):
    chiamate = []
    def get_finto(url, timeout):
        chiamate.append(url)
        if isinstance(esito, Exception):
            raise esito
        return _Risposta(esito)
    monkeypatch.setattr(index.httpx, "get", get_finto)
    assert index.qdrant_pronto("http://qdrant:6333/") is atteso   # barra finale apposta
    assert chiamate == ["http://qdrant:6333/readyz"]


def test_attendi_qdrant_pronto_subito(capsys):
    pause = []
    assert index.attendi_qdrant("http://q", pronto=lambda url: True, dormi=pause.append) is True
    assert pause == []
    assert capsys.readouterr().out == ""                         # niente messaggio di attesa


def test_attendi_qdrant_pronto_al_terzo_tentativo(capsys):
    esiti = iter([False, False, True])
    pause = []
    assert index.attendi_qdrant("http://q", pronto=lambda url: next(esiti), dormi=pause.append) is True
    assert pause == [index.INTERVALLO_QDRANT] * 2
    assert capsys.readouterr().out.count("In attesa di Qdrant") == 1


def test_attendi_qdrant_mai_pronto():
    tentativi, pause = [], []
    pronto = lambda url: tentativi.append(url) or False
    assert index.attendi_qdrant("http://q", pronto=pronto, dormi=pause.append) is False
    assert len(tentativi) == index.TENTATIVI_QDRANT == 15
    assert len(pause) == 14                                      # nessuna pausa dopo l'ultimo


def test_main_qdrant_non_pronto(monkeypatch):
    _imposta_variabili(monkeypatch)
    monkeypatch.setattr(index, "attendi_qdrant", lambda url: False)
    def decreto_vietato(percorso):
        raise AssertionError("il decreto non va letto se Qdrant non è pronto")
    monkeypatch.setattr(index, "leggi_decreto", decreto_vietato)
    with pytest.raises(SystemExit, match=r"^Errore: Qdrant non pronto dopo circa 30 s \(http://qdrant:6333\)\.$"):
        main([])
```

E in `test_main_qdrant_non_disponibile`: `monkeypatch.setattr(index, "attendi_qdrant", lambda url: True)` (il
test riguarda il primo contatto **dopo** l'attesa; senza, aspetterebbe 30 s veri su `qdrant:6333`).

- [ ] **Passo 3: vederli fallire**

`.venv/Scripts/python -m pytest retrieval/tests/test_index.py -q` → i 7 test nuovi falliscono
(`AttributeError: ... has no attribute 'qdrant_pronto'` / `'attendi_qdrant'`, `INTERVALLO_QDRANT`); per
`test_main_qdrant_non_pronto` `AttributeError` di `monkeypatch.setattr` (attributo inesistente). Gli altri verdi.

- [ ] **Passo 4: scrivere costanti, `qdrant_pronto`, `attendi_qdrant` e la chiamata in `main`**

Come nelle Interfacce. Commenti: perché `/readyz` (risponde 200 solo con le collezioni caricate) e perché
l'attesa (`depends_on` aspetta l'avvio del container, non che Qdrant risponda). Aggiungere `import httpx` e una
riga sull'attesa nella docstring del modulo.

- [ ] **Passo 5: vederli passare, poi suite intera**

`.venv/Scripts/python -m pytest retrieval/tests -q` → **216 passed, 4 skipped** (209 + 7).

- [ ] **Passo 6: commit**

```bash
git add retrieval/ingest/index.py retrieval/tests/test_index.py
git commit -m "retrieval: ingest aspetta che Qdrant sia pronto (readyz, circa 30 s)"
```

### Task 2: Dockerfile reale, prova sul sistema vero, README

**File:**
- Modifica: `retrieval/Dockerfile` (sostituisce il segnaposto), `retrieval/README.md`
- Locale, non versionato: `.env` di Diego

**Interfacce:**
- Consuma: `attendi_qdrant` e il messaggio "Errore: Qdrant non pronto dopo circa 30 s (...)" del Task 1.

Serve: Docker Desktop acceso, container Qdrant acceso con la collezione completa, LM Studio con
`text-embedding-bge-m3` caricato. Comandi dalla radice della repo.

- [ ] **Passo 1: scrivere `retrieval/Dockerfile`**

```dockerfile
# Servizio "ingest": legge il D.Lgs. 81/2008, crea i frammenti, calcola gli embedding con LM Studio
# (sull'host) e li scrive in Qdrant. Esecuzione singola: finisce quando la collezione è completa.
# Contesto di build: radice della repo (vedi docker-compose.yml), quindi i percorsi partono da lì.
FROM python:3.12-slim

WORKDIR /srv

# Prima le dipendenze: questo strato resta in cache finché requirements.txt non cambia.
COPY retrieval/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Poi il codice e il testo del decreto. L'XML sta dentro l'immagine: parse.PERCORSO_PREDEFINITO
# (due cartelle sopra parse.py, cioè /srv) lo trova in /srv/data/raw senza variabili in più.
COPY retrieval ./retrieval
COPY data/raw/dlgs81_2008_akn.xml ./data/raw/

# Messaggi di avanzamento subito visibili in "docker compose logs".
ENV PYTHONUNBUFFERED=1

# ENTRYPOINT e non CMD: gli argomenti si aggiungono in coda (docker compose run --rm ingest --ricrea).
ENTRYPOINT ["python", "-m", "retrieval.ingest.index"]
```

- [ ] **Passo 2: build**

`docker compose build ingest` → riesce. `docker image ls` → annotare la dimensione dell'immagine (niente
PyTorch: atteso qualche centinaio di MB al massimo).

- [ ] **Passo 3: prova con il `.env` vecchio (Attenzione 1)**

`docker compose run --rm ingest` → esce con `Errore: Variabile d'ambiente EMBEDDING_BASE_URL mancante o vuota:
...` (niente traceback, codice di uscita 1).

- [ ] **Passo 4: aggiornare il `.env` di Diego** (con il suo ok, è un file suo)

Le tre righe della PR #5: aggiungere `EMBEDDING_BASE_URL=http://host.docker.internal:1234/v1`,
`EMBEDDING_MODEL=text-embedding-bge-m3`, `RETRIEVAL_SOGLIA_PUNTEGGIO=0.35`. Ricontrollare con `grep`.

- [ ] **Passo 5: collezione già completa**

`docker compose run --rm ingest` → `Collezione dlgs81_2008 già completa (2322 punti): niente da fare.`, in pochi
secondi.

- [ ] **Passo 6: Qdrant e `ingest` partono insieme**

`docker compose stop qdrant`, poi `docker compose up ingest` → `ingest` finisce con "già completa" (codice 0);
annotare se compare "In attesa di Qdrant". Qdrant resta acceso.

- [ ] **Passo 7: Qdrant che non arriva (Attenzione 3)**

`docker compose stop qdrant`, poi `docker compose run --rm --no-deps ingest` → dopo circa 30 s
`Errore: Qdrant non pronto dopo circa 30 s (http://qdrant:6333).` (codice 1). Poi `docker compose up -d qdrant`.

- [ ] **Passo 8: ingestion completa nel container**

`docker compose run --rm ingest --ricrea` → `Collezione dlgs81_2008: 2322 punti scritti.`, `Dimensione dei
vettori: 1024`; annotare il tempo (atteso ~10 min). Poi i 4 test sul sistema vero (comandi della sezione "Prova
sul sistema vero" del README) → **4 passed**; suite intera → **216 passed, 4 skipped**.

- [ ] **Passo 9: README**

- "Struttura": riga del `Dockerfile` → `immagine del servizio "ingest" (python -m retrieval.ingest.index)`.
- Nuova sottosezione `### Con Docker (servizio ingest)` alla fine di "Ingestion", dopo "Prova sul sistema vero":
  prerequisiti (Docker Desktop; LM Studio con `bge-m3` caricato a mano, contesto ≥ 2.048; `.env` con le variabili
  della PR #5, altrimenti l'errore del Passo 3); comandi (`docker compose up`, `docker compose run --rm ingest`,
  `docker compose run --rm ingest --ricrea`, `docker compose logs ingest`); numeri misurati ai Passi 2, 5, 8;
  attesa di Qdrant (circa 30 s, poi l'errore del Passo 7); errori tipici e cosa fare (variabile mancante →
  `.env`; LM Studio → accenderlo e caricare `bge-m3`; Qdrant non pronto → `docker compose up -d qdrant`);
  limite: un'ingestion interrotta lascia una collezione parziale che `cerca_normativa` usa **in silenzio** finché
  non si rilancia `ingest` (che la rifà da zero, Attenzione 4); Linux: serve `extra_hosts` per `ingest` nel
  `docker-compose.yml` (file di Gabriele, segnalato).
- "Stato": `[x] Dockerfile reale` con data e numeri.

- [ ] **Passo 10: commit**

```bash
git add retrieval/Dockerfile retrieval/README.md
git commit -m "retrieval: Dockerfile reale del servizio ingest e istruzioni nel README"
```

### Task 3: messaggio per Gabriele

**File:**
- Crea: `.superpowers/sdd/2026-12-09-ingest-docker-piano/messaggio-gabriele.md` (git-ignored, bozza)

- [ ] **Passo 1: scrivere la bozza**

Breve, in italiano, solo cose del suo file: (1) `extra_hosts: ["host.docker.internal:host-gateway"]` anche per
`ingest` e `mcp_server` (su Linux senza non raggiungono LM Studio); (2) un `.dockerignore` nella radice
(`.venv/`, `.git/`, `.env`, `**/__pycache__/`, `.superpowers/`, `.pytest_cache/`): oggi ogni build manda a Docker
anche `.venv` (124 MB); (3) per `ingest` **non serve** un healthcheck di Qdrant (l'attesa è in `index.py`, e
l'immagine di Qdrant non ha `curl`/`wget`/`bash`); (4) facoltativo: `qdrant/qdrant:v1.20.3` (la versione provata)
invece di `latest`. Numeri dal Task 2.

- [ ] **Passo 2: farla leggere a Diego**

Mandarla **solo con il suo ok**, nel modo che sceglie lui (commento su GitHub o lo manda lui).

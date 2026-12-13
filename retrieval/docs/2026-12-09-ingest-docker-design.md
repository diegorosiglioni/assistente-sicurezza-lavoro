# Design: servizio `ingest` in Docker (compito 7)

Data: 2026-12-09. Stato: **approvato da Diego** (2026-12-09). Branch: `retrieval/indicizzazione` (locale).

## Perché

Con `docker compose up` il servizio `ingest` deve fare l'ingestion vera (decreto → 2.322 frammenti → embedding
`bge-m3` da LM Studio → Qdrant). È l'ultimo pezzo che manca perché la ricerca vera (compiti 5 e 6) possa andare in
`main` al posto del mock (decisione dell'undicesima sessione: PR solo quando `docker compose up` + ingestion
funzionano davvero).

## Obiettivi, non obiettivi, anti-obiettivi

- **Obiettivi**: `retrieval/Dockerfile` reale; `ingest` che aspetta Qdrant invece di fallire se parte prima che
  sia pronto; sezione del README su come si lancia l'ingestion con Docker; un messaggio per Gabriele con le
  modifiche che servono nei suoi file.
- **Non obiettivi** (decisione di Diego: "le cose che non sono di mia pertinenza le faranno gli altri"): niente
  modifiche a `docker-compose.yml`, a un `.dockerignore` nella radice, al Dockerfile di `mcp_server`, a
  `.env.example` (già nella PR #5).
- **Anti-obiettivi**: un'ingestion che alla demo fallisce per pochi secondi di ritardo di Qdrant; un'immagine con
  PyTorch o modelli dentro (gli embedding li calcola LM Studio sull'host).

## Vincoli

- Contesto di build = radice della repo (lo fissa `docker-compose.yml`): i percorsi nel Dockerfile partono dalla
  radice (`retrieval/...`, `data/raw/...`).
- Regola 7: configurazione solo da variabili d'ambiente; nessun percorso assoluto nel codice (il percorso
  predefinito dell'XML è già relativo al pacchetto: `parse.PERCORSO_PREDEFINITO`).
- Il `.env` letto da Compose deve avere le variabili della PR #5 (`EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`): quello
  di Diego oggi ha ancora `EMBEDDING_MODEL=da-decidere` e niente `EMBEDDING_BASE_URL` → `index.py` si fermerebbe
  con "Errore: variabile ... mancante". Va aggiornato (file locale, non versionato).
- L'immagine di Qdrant non ha `curl`, `wget` né `bash` (verificato nel container): un controllo di salute nel
  Compose è scomodo, un motivo in più per aspettare nel nostro codice.

## Approcci per "Qdrant non ancora pronto" (scelto: A)

`depends_on` aspetta che il container di Qdrant **parta**, non che **risponda**; leggere e dividere il decreto
richiede 0,85 s, poi `index.py` contatta Qdrant: se non è pronto, oggi esce con "Errore: Qdrant non raggiungibile".

- **A. Attesa in `index.py` (scelto da Diego)**: prima di tutto, controllo ripetuto finché Qdrant è pronto o finisce
  il tempo. Poche righe nel nostro perimetro, testabili; vale anche per l'ingestion lanciata a mano.
- B. Nessuna attesa: README "se fallisce, rilancia" + richiesta a Gabriele di un healthcheck. Zero codice, ma la
  prima `docker compose up` può fallire alla demo e dipendiamo da un file non nostro.
- C. Ciclo di attesa nel `CMD` del Dockerfile: scartato, codice nascosto in una riga, senza test, non vale a mano.

## Come è fatto

### Attesa di Qdrant (`retrieval/ingest/index.py`)

- Nuova funzione `attendi_qdrant(url, ...)`, chiamata da `main` **dopo** il controllo delle variabili e **prima**
  di leggere il decreto e di creare il client.
- Controllo: `GET {QDRANT_URL}/readyz` con `httpx` (già dipendenza). *Scelta di Claude*: `/readyz` è l'endpoint di
  Qdrant che risponde 200 solo quando le collezioni sono caricate (verificato: "all shards are ready"); un
  `get_collections` potrebbe rispondere prima. Pronto = risposta 200; qualunque errore di rete o altro codice =
  non ancora pronto.
- Tempi (*scelta di Claude*): un tentativo ogni **2 s**, al massimo **30 s** in tutto (Qdrant parte in un paio di
  secondi; 30 s bastano anche con un PC lento). Costanti nel codice, non variabili d'ambiente (non c'è motivo di
  cambiarle per ambiente).
- Messaggi: "In attesa di Qdrant (url)..." stampato una volta sola se il primo tentativo fallisce; scaduto il tempo,
  `SystemExit("Errore: Qdrant non pronto dopo 30 s (url).")`, come gli altri errori di `main` (niente traceback).
- Test (*scelta di Claude*): `attendi_qdrant` riceve la funzione di controllo e quella di attesa come parametri
  (predefinite: `httpx.get` e `time.sleep`), così i test non usano la rete né aspettano davvero: pronto subito,
  pronto al terzo tentativo, mai pronto (errore dopo il numero giusto di tentativi), codice diverso da 200. Ogni
  test visto fallire prima.

### Dockerfile (`retrieval/Dockerfile`)

Stesso schema di quello di Gabriele (`app/Dockerfile`):

1. `FROM python:3.12-slim`, `WORKDIR /srv`.
2. `COPY retrieval/requirements.txt` + `pip install --no-cache-dir`: strato in cache finché le dipendenze non
   cambiano.
3. `COPY retrieval ./retrieval` e `COPY data/raw/dlgs81_2008_akn.xml ./data/raw/`: così
   `PERCORSO_PREDEFINITO` (`/srv/retrieval/ingest/parse.py` → `parents[2]` = `/srv`) trova l'XML senza variabili
   nuove. *Scelta di Claude*: l'XML **dentro l'immagine** (3 MB, versionato, è il testo vigente fissato al
   2026-11-30) invece di un volume: l'ingestion è riproducibile e non dipende da cartelle dell'host. Si copia tutta
   la cartella `retrieval/` (anche test e documenti, pochi KB): una riga sola, più facile da spiegare.
4. `ENV PYTHONUNBUFFERED=1`: i messaggi di avanzamento escono subito in `docker compose logs`.
5. *Scelta di Claude*: `ENTRYPOINT ["python", "-m", "retrieval.ingest.index"]` (invece di `CMD`), così gli
   argomenti si aggiungono in coda: `docker compose run --rm ingest --ricrea`.

### README (`retrieval/README.md`)

Nella sezione "Ingestion", una sottosezione nuova "Con Docker (servizio `ingest`)": prerequisiti (Docker Desktop,
LM Studio acceso con `bge-m3` caricato, `.env` con le variabili della PR #5), comandi (`docker compose up`,
`docker compose run --rm ingest`, `... --ricrea`, `docker compose logs ingest`), cosa si vede e quanto dura (prima
volta ~10 min, poi ~2 s "già completa"), attesa di Qdrant, errori tipici e cosa fare, limite noto: un'ingestion
interrotta a metà lascia una collezione parziale che `cerca_normativa` usa in silenzio finché non si rilancia
`ingest` (minore 6 della revisione), nota su Linux (`extra_hosts`, file di Gabriele). Aggiornare anche "Struttura"
(Dockerfile non più segnaposto) e "Stato".

### Messaggio per Gabriele

Testo pronto da mandare (**solo con l'ok di Diego**, nel modo che sceglie lui): `extra_hosts` per `ingest` (e
`mcp_server`) su Linux; un `.dockerignore` nella radice (oggi ogni build si porta dietro `.venv`, 124 MB, e
`.git`); l'attesa di Qdrant è già in `index.py`, quindi nel Compose non serve un healthcheck per `ingest`;
facoltativo: fissare la versione di Qdrant (`qdrant/qdrant:v1.20.3`, quella provata) invece di `latest`.

## Verifica (sul sistema vero)

- `docker compose build ingest` riesce; immagine piccola (niente PyTorch).
- Con il `.env` aggiornato e la collezione già completa: `docker compose run --rm ingest` → "già completa" in pochi
  secondi.
- Qdrant fermo, poi `docker compose up ingest` (fa partire Qdrant e `ingest` insieme): l'ingestion aspetta e va a
  buon fine. Qdrant fermo e `docker compose run --rm --no-deps ingest`: errore pulito dopo 30 s.
- Una ingestion completa dentro il container (`--ricrea`, ~10 min) e i 4 test sul sistema vero verdi dopo.
- Suite intera verde.

## Lasciato a chi scrive il piano

Ordine dei passi, nomi dei test, testo esatto dei messaggi e del README, dove mettere le costanti.

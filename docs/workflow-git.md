# Come lavoriamo con Git e GitHub

Repository: <https://github.com/diegorosiglioni/assistente-sicurezza-lavoro>

## 1. Regole

1. **Nessun push diretto su `main`.** Su `main` si entra solo tramite Pull Request (PR).
2. **Ognuno lavora nelle proprie cartelle** (vedi tabella). Per modificare una cartella altrui si apre
   una PR e si chiede la revisione al proprietario.
3. **Ogni PR è rivista da almeno un altro componente** prima del merge. Il file `.github/CODEOWNERS`
   assegna automaticamente come revisore il proprietario dei file modificati.
4. **I contratti (`docs/contratti.md`) si cambiano prima nel documento e poi nel codice**, con
   l'approvazione di chi usa quel contratto.
5. **Mai committare segreti o file generati**: `.env`, database, indici vettoriali, modelli (già in `.gitignore`).
6. `main` deve restare sempre **avviabile**: prima di fare merge, verificare che il proprio servizio si
   costruisca (`docker compose build <servizio>`).

## 2. Proprietà delle cartelle

| Percorso | Proprietario | Prefisso dei branch |
|---|---|---|
| `retrieval/`, `data/raw/` | Diego (`diegorosiglioni`) | `retrieval/` |
| `agent/`, `mcp_server/`, `data/registro/` | Federica (`federicacanton25`) | `agent/` |
| `app/`, `docker-compose.yml` | Gabriele (`gabrielefranz25-create`) | `app/` |
| `README.md`, `CLAUDE.md`, `.env.example`, `docs/`, `.github/` | tutti | `docs/` |

## 3. Branch

Ogni componente ha un **branch di partenza** già creato, con il primo compito (i mock):

| Branch | Proprietario | Primo compito |
|---|---|---|
| `retrieval/mock-cerca-normativa` | Diego | `retrieval/search.py` con `cerca_normativa` finta che restituisce dati nel formato del contratto |
| `agent/mock-chat` | Federica | servizio `agent` con `POST /chat` finto (risposta fissa con fonti e strumenti) e `GET /health` |
| `app/mock-interfaccia` | Gabriele | interfaccia a due colonne che parla con il `/chat` finto e salva le conversazioni |

I mock servono a **non bloccarsi a vicenda**: ognuno può sviluppare contro il mock degli altri, poi
lo sostituisce con l'implementazione vera.

Dopo il merge del primo branch, **per ogni nuovo compito si crea un nuovo branch** da `main` aggiornato,
con nome `<prefisso>/<descrizione-breve>`. Esempi:

- `retrieval/parsing-normattiva`, `retrieval/indicizzazione-qdrant`, `retrieval/ricerca-con-filtri`
- `agent/registro-sqlite`, `agent/server-mcp`, `agent/ciclo-langgraph`
- `app/persistenza-conversazioni`, `app/rendering-markdown`, `app/docker-compose`

Branch brevi (1–3 giorni) = meno conflitti.

## 4. Comandi del giorno per giorno

### La prima volta

```bash
git clone https://github.com/diegorosiglioni/assistente-sicurezza-lavoro.git
cd assistente-sicurezza-lavoro
git checkout retrieval/mock-cerca-normativa     # oppure agent/mock-chat, app/mock-interfaccia
```

### Lavorare su un compito

```bash
git add <file>                                  # solo i file voluti, evitare "git add ." alla cieca
git commit -m "retrieval: aggiunge mock di cerca_normativa"
git push                                        # la prima volta: git push -u origin <nome-branch>
```

### Aprire la Pull Request

```bash
gh pr create --base main --fill                 # oppure dal sito GitHub, "Compare & pull request"
```

Compilare il modello della PR (cosa cambia, come si prova, se tocca un contratto).

### Iniziare un nuovo compito dopo il merge

```bash
git checkout main
git pull
git checkout -b retrieval/parsing-normattiva
```

### Portare nel proprio branch le novità di main

```bash
git checkout main && git pull
git checkout <mio-branch>
git merge main                                  # risolvere eventuali conflitti, poi commit
```

## 5. Messaggi di commit

Formato: `<componente>: <cosa fa, all'indicativo presente>`, in italiano.

- `retrieval: estrae articoli e commi dall'HTML di Normattiva`
- `agent: aggiunge limite massimo di iterazioni al ciclo`
- `app: mostra le fonti sotto la risposta`
- `docs: aggiorna contratto di cerca_normativa con campo url`

## 6. Calendario

| Periodo | Obiettivo |
|---|---|
| 30/11 – 2/12 | scheletro, contratti confermati, mock di tutti su `main` |
| 3/12 – 9/12 | implementazioni vere, ognuno nella propria parte |
| **10/12** | **integrazione: `docker compose up` funziona dall'inizio alla fine** |
| 11/12 – 14/12 | casi di prova (§6.2), correzioni, rapporto di valutazione |
| 15/12 | prova su PC "pulito" seguendo il README; consegna |
| 16/12 | **scadenza consegna** |

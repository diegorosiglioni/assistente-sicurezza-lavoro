# app/: Applicazione

**Proprietario:** Gabriele (`gabrielefranz25-create`). Servizio Docker: `app` (porta 8000).
Gabriele è anche responsabile di `docker-compose.yml`.

## Responsabilità

- Interfaccia web (traccia §5): a sinistra l'elenco delle conversazioni, a destra la conversazione selezionata.
- Database delle conversazioni su volume Docker (`CONVERSAZIONI_DB_PATH`), persistente tra i riavvii.
- Integrazione con l'agente: `POST /chat` di `AGENT_URL`, inviando **solo** la cronologia della
  conversazione selezionata ([`docs/contratti.md`](../docs/contratti.md), sezione 3).
- Gestione errori: se l'agente o il modello non rispondono, messaggio di errore nella conversazione e
  interfaccia ancora utilizzabile.

## Scelte tecniche

| Ambito | Scelta | Perché |
|---|---|---|
| Back-end | FastAPI + SQLAlchemy, Python sincrono | poco codice, documentazione automatica su `/docs` |
| DB conversazioni | SQLite (file sul volume `app_data`) | nessun servizio in più: basta un file |
| Front-end | HTML/CSS/JS puri, serviti dallo stesso FastAPI | un solo container, niente build |
| Markdown | `marked` + `DOMPurify` (in `frontend/static/vendor/`) | le risposte sono Markdown; DOMPurify blocca l'HTML pericoloso |

## Struttura

```
app/
├── Dockerfile            immagine del servizio "app" (contesto: radice della repo)
├── backend/
│   ├── app/
│   │   ├── main.py           API /api/... + pagine statiche su /
│   │   ├── client_agente.py  chiamate a POST /chat e GET /health dell'agente
│   │   ├── modelli.py        tabelle: conversazioni, messaggi (con fonti e strumenti)
│   │   ├── schemi.py         formati JSON delle API
│   │   └── db.py, config.py  collegamento al DB e variabili d'ambiente
│   ├── tests/            test con agente simulato (nessun servizio esterno)
│   └── requirements.txt
└── frontend/static/      index.html, style.css, app.js, vendor/
```

## API (sotto `/api`)

| Metodo e percorso | Cosa fa |
|---|---|
| `GET /api/conversazioni` | elenco, dalla più recente |
| `POST /api/conversazioni` | nuova conversazione vuota |
| `GET /api/conversazioni/{id}` | conversazione con tutti i messaggi |
| `DELETE /api/conversazioni/{id}` | elimina la conversazione |
| `POST /api/conversazioni/{id}/messaggi` | salva la domanda, chiama l'agente, salva la risposta (o l'errore) |
| `GET /api/health` | stato di app, database e agente |

## Variabili d'ambiente (da `.env`)

`AGENT_URL`, `AGENT_TIMEOUT_SECONDI`, `CONVERSAZIONI_DB_PATH`. `FRONTEND_DIR` è impostata dal Dockerfile.

## Comandi

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r app/backend/requirements.txt
.\.venv\Scripts\python.exe -m pytest app/backend/tests   # test con agente simulato
docker compose up --build app                          # interfaccia su http://localhost:8000
```

## Stato

- [x] interfaccia a due colonne
- [x] persistenza conversazioni
- [x] rendering Markdown, fonti, indicatore di attesa, invio con tasto Invio, pannello strumenti
- [x] gestione errori (agente spento, timeout, errore gestito dall'agente)
- [ ] prova completa con il mock di `agent` (Federica) e poi con l'agente reale
- [ ] docker-compose completo (dipende dai Dockerfile reali degli altri servizi)

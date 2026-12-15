# app/: Applicazione

**Proprietario:** Gabriele (`gabrielefranz25-create`). Servizio Docker: `app` (porta 8000).
Gabriele è anche responsabile di `docker-compose.yml`.

## Responsabilità

- Interfaccia web (traccia §5): a sinistra l'elenco delle conversazioni (con rinomina ✎ ed eliminazione),
  a destra la conversazione selezionata.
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
│   ├── requirements.txt      dipendenze dell'immagine
│   └── requirements-dev.txt  + pytest, solo per lo sviluppo
├── frontend/static/      index.html, style.css, app.js, vendor/
└── strumenti_dev/
    └── agente_finto.py   finto POST /chat per provare l'interfaccia (non entra nell'immagine)
```

## API (sotto `/api`)

| Metodo e percorso | Cosa fa |
|---|---|
| `GET /api/conversazioni` | elenco, dalla più recente |
| `POST /api/conversazioni` | nuova conversazione vuota |
| `GET /api/conversazioni/{id}` | conversazione con tutti i messaggi |
| `PATCH /api/conversazioni/{id}` | rinomina: corpo `{"titolo": "..."}` (1–100 caratteri); non cambia l'ordine dell'elenco |
| `DELETE /api/conversazioni/{id}` | elimina la conversazione |
| `POST /api/conversazioni/{id}/messaggi` | salva la domanda, chiama l'agente, salva la risposta (o l'errore) |
| `GET /api/health` | stato di app, database e agente |

## Variabili d'ambiente (da `.env`)

`AGENT_URL`, `AGENT_TIMEOUT_SECONDI`, `CONVERSAZIONI_DB_PATH`. `FRONTEND_DIR` è impostata dal Dockerfile.

## Comandi

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r app/backend/requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest app/backend/tests   # test con agente simulato
docker compose up -d --build                           # intero sistema; interfaccia su http://localhost:8000
```

Dopo un aggiornamento di `frontend/static/`, se il browser mostra ancora la pagina vecchia è la cache:
ricaricare con **Ctrl+F5**.

## Prova con l'agente finto (in locale, senza Docker)

Serve per vedere nel browser risposta, fonti, strumenti ed errori finché l'agente vero non è pronto.
Due terminali, dalla radice della repo:

```powershell
# 1) agente finto sulla porta 8002 (il valore predefinito di AGENT_URL)
.\.venv\Scripts\python.exe -m uvicorn agente_finto:app --app-dir app/strumenti_dev --port 8002
# 2) app sulla porta 8000
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir app/backend --port 8000
```

La risposta dipende da parole chiave nella domanda. Ci sono gli scenari delle 7 tipologie del rapporto
di valutazione (Bianchi/carrello, Verdi, Rossi, Neri, ...) e quelli tecnici (`errore modello`, `lento`,
`html`, `json rotto`, `http 500`, `risposta lunga`...). Per `lento` conviene avviare entrambi con
`$env:AGENT_TIMEOUT_SECONDI="5"`.
Domande pronte e lista di controllo dell'interfaccia: [`strumenti_dev/domande_di_prova.md`](strumenti_dev/domande_di_prova.md).
`tests/test_agente_finto.py` verifica che l'agente finto rispetti il contratto e prova l'app collegata a
lui, senza rete.

## Stato

- [x] interfaccia a due colonne
- [x] persistenza conversazioni
- [x] rendering Markdown, fonti, indicatore di attesa, invio con tasto Invio, pannello strumenti
- [x] gestione errori (agente spento, timeout, errore gestito dall'agente)
- [x] prova completa con l'agente reale (11/12, branch `agent/docker-casi-prova`): risposte, strumenti,
      errori gestiti (`TEMPO_ESAURITO`, modello spento) e conversazioni conservate dopo `down`/`up`
- [x] `docker-compose.yml` con healthcheck: `app` parte solo quando `agent` risponde a `/health`
- [x] docker-compose completo: `ingest` usa `retrieval/Dockerfile`
- [x] rinomina delle conversazioni (✎, `PATCH /api/conversazioni/{id}`) e restyling dell'interfaccia (PR #21, #22)
- [ ] prove dei casi d'errore dall'interfaccia sul sistema finale (LM Studio spento, `mcp_server` fermo,
      `down`/`up`): da ripetere dopo le integrazioni del 15/12

## Limiti noti

Non corretti per la consegna, da citare nel rapporto di valutazione:

- gli orari dei messaggi possono risultare indietro di un'ora (fuso orario non gestito);
- se si cambia conversazione mentre si attende una risposta, la risposta viene disegnata in quella aperta
  (nel DB finisce comunque nella conversazione giusta: basta riaprirla);
- se il backend fallisce e si riprova, la domanda può comparire due volte;
- i link nelle risposte non hanno un controllo esplicito dello schema (`a.href`), oltre a DOMPurify;
- la resa su schermi stretti non è stata verificata a fondo.

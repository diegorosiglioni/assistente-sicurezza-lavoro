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

## Struttura prevista

```
app/
├── Dockerfile
├── backend/     API conversazioni (CRUD) + inoltro all'agente
└── frontend/    pagina web (Markdown, fonti, indicatore di attesa, pannello strumenti)
```

## Stato

- [ ] interfaccia a due colonne contro il mock dell'agente
- [ ] persistenza conversazioni
- [ ] rendering Markdown, fonti, indicatore di attesa, invio con tasto Invio
- [ ] gestione errori
- [ ] docker-compose completo

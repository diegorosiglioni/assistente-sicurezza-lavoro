# CLAUDE.md

Istruzioni per Claude Code, condivise da tutto il gruppo. Le preferenze personali di ciascuno vanno in
`CLAUDE.local.md` (non versionato, vedi in fondo).

## Il progetto

Prototipo di assistente agentico per la **sicurezza sul lavoro** (Traccia A del progetto finale):
risponde su D.Lgs. 81/2008 citando articolo e comma e verifica la formazione dei dipendenti su un
registro fittizio. Consegna **16 dicembre 2026**.

Documenti da leggere prima di lavorare:

- `docs/requisiti.md`: requisiti della traccia con responsabile, da usare come checklist
- `docs/contratti.md`: **formati scambiati tra i componenti (fonte di verità)**
- `docs/workflow-git.md`: regole su branch, PR e commit
- `docs/traccia/`: PDF originale della traccia

## Architettura

```
app (FastAPI + frontend, DB conversazioni)  ──POST /chat──►  agent (ciclo LLM ↔ strumenti)  ──►  LM Studio (host)
                                                                  │ MCP
                                                             mcp_server: registro_formazione, calcola_scadenza, cerca_normativa
                                                                  │                                        │
                                                          SQLite registro                       retrieval/search.py ──► Qdrant
```

Servizi Docker: `qdrant`, `ingest`, `mcp_server`, `agent`, `app`. Tutto si avvia con `docker compose up`.
LM Studio gira sull'host ed è raggiunto da `http://host.docker.internal:1234/v1`.

## Proprietà delle cartelle

| Percorso | Proprietario | Ruolo |
|---|---|---|
| `retrieval/`, `data/raw/` | Diego | Documenti e retrieval: acquisizione, pulizia, chunking, metadati, embedding, indicizzazione, `cerca_normativa` |
| `agent/`, `mcp_server/`, `data/registro/` | Federica | Agente e strumenti: grafo dell'agente, prompt, server MCP, registro formazione, `calcola_scadenza` |
| `app/`, `docker-compose.yml` | Gabriele | Applicazione: interfaccia web, DB conversazioni, integrazione con l'agente, Docker Compose |
| `docs/`, `README.md`, `CLAUDE.md`, `.env.example`, `.github/` | tutti | condivisi |

## Regole per Claude

1. **Lavora solo nelle cartelle del componente di chi ti sta usando** (indicato in `CLAUDE.local.md`).
   Se serve modificare una cartella altrui o un file condiviso, fermati e chiedi: va concordato con il
   proprietario e fatto con una PR separata.
2. **I contratti in `docs/contratti.md` sono vincolanti.** Non cambiare nomi di campi, tipi o codici
   di errore nel codice senza aver prima aggiornato il contratto, con l'accordo dei componenti coinvolti.
3. **Mai push diretto su `main`.** Lavora sul branch del compito (`retrieval/...`, `agent/...`,
   `app/...`), poi apri una PR. Commit in italiano: `<componente>: <cosa fa>`.
4. **Calcoli e confronti deterministici sono nel codice, mai demandati al modello** (es. `calcola_scadenza`).
5. **Gli strumenti non sollevano eccezioni verso l'agente**: restituiscono sempre un oggetto con campo
   `errore` (`null` oppure `{codice, messaggio}`), come da contratto.
6. **Le fonti citate devono provenire dai risultati di `cerca_normativa`**: mai inventare articoli o commi.
7. Configurazione solo tramite variabili d'ambiente (vedi `.env.example`); nessun segreto, percorso
   assoluto o URL "localhost" fisso nel codice dei container.
8. Lingua: documentazione, commenti, messaggi all'utente e nomi di dominio in **italiano**
   (`cerca_normativa`, `registro_formazione`...). Codice Python con type hint.
9. Mantieni il prototipo **semplice**: niente autenticazione, utenti, profili (fuori perimetro).
10. Ogni componente deve essere spiegabile da tutti alla presentazione: preferisci codice leggibile e
    commentato nei punti non ovvi, e aggiorna il README della cartella quando cambi qualcosa di rilevante.

## Comandi

> Da completare man mano che i componenti vengono implementati.

```bash
cp .env.example .env            # configurazione
docker compose up --build       # avvio dell'intero sistema
docker compose run --rm ingest  # (ri)esegue l'ingestion dei documenti
```

## CLAUDE.local.md (personale, non versionato)

Ognuno crea nella radice della repo il proprio `CLAUDE.local.md` (è già in `.gitignore`), per esempio:

```markdown
# CLAUDE.local.md

Sono <Nome>, responsabile di <ruolo>.
Lavoro in: <cartelle>.
Branch su cui sto lavorando ora: <branch>.
Note personali: <ambiente, preferenze, cose da ricordare>.
```

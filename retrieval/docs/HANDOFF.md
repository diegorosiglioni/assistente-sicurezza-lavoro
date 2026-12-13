# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-13** (pomeriggio), trentacinquesima sessione. Consegna ufficiale **16 dicembre 2026**
(3 giorni), ma con Federica: **integrazione domenica 13/12, progetto finito lunedì 14/12**. Pesare la semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni (dalla più recente) e la fotografia dello stato
  prima della divisione. Non si legge per ripartire: serve a ritrovare il perché di una decisione.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.

## Stato in breve

- **Su `main` (`c88dde4`) c'è tutto il retrieval**: parser, chunking, ricerca vera su Qdrant, ingestion,
  valutazione, `query_reali`, contratto con i formati di `id`/`fonte` (#4) e `versione` (#11). Le PR #4 e #12 sono
  unite (da Diego, senza revisione); i branch uniti sono cancellati in locale e su GitHub.
- Branch di lavoro: **`retrieval/chiusura-valutazione`**, creato da `main`, **solo locale** (contiene solo il commit
  di questo handoff). Serve per la chiusura del compito 8; PR verso `main` quando è finito.
- **Soglia 0,35 definitiva** (decisione di Diego, 13/12; motivi in `valutazione-ricerca.md` §5). **Versioni
  fissate** in `retrieval/requirements.txt`: `qdrant-client==1.20.1`, `httpx==0.29.0` (anche nel venv).
- **Manca la misura vera** delle query reali: serve l'agente di Federica acceso su `127.0.0.1:8002` (spento per
  tutta la 35ª sessione). Poi la **decisione sul reranker** (nella demo è spento, come chiede Federica).
- **Issue #8**: risposte di Diego ai 5 punti di Federica (commento del 13/12, 15:11 UTC): soglia, versioni, caso 4
  (punteggi 0,58/0,66 e 0,44/0,47: il retrieval non dà `vuoto`, serve la sua regola sugli atti esterni), PR, cosa
  serve per l'integrazione. Chiesto di avvisare quando l'agente è acceso. Nessuna risposta ancora.
- Suite: **377 passed, 5 skipped** (`.venv/Scripts/python -m pytest retrieval/tests -q`); i 4 test sul sistema
  vero verdi con `qdrant-client 1.20.1` (il quinto è il reranker).
- Accesi da Claude e lasciati accesi: Qdrant (`progetto_finale-qdrant-1`, 2.322 punti) e il server di LM Studio con
  `text-embedding-bge-m3` (contesto 2048).

### Perché misurare le query reali (riassunto)

La query di `cerca_normativa` la scrive il modello liberamente; la "forma agente" dei casi è un'ipotesi. Forma
utente, atteso nei primi 5: base **8/12**, reranker **10/12**. D07-u copiata dalla domanda → 37°, riformulata → 1°.
Rimedi: istruire il modello (issue #8), reranker come piano B (~10 s a ricerca, `llama-server` sull'host).

## Branch

| Branch | Cosa contiene | Stato |
|---|---|---|
| **`retrieval/chiusura-valutazione`** | da `main` `c88dde4` + commit dell'handoff | solo locale |
| `main` | tutto il retrieval | locale = `origin` (`c88dde4`) |

Branch degli altri su GitHub: Federica `agent/seed-registro` → `agent/server-mcp` → `agent/docker-casi-prova` →
**`agent/tempi-e-scadenze`** (a pila, ultimo `76b413e`) e `docs/contratto-agente-strumenti` (`99a9a1e`, §2 e §3;
§1 invariata); Gabriele `app/mock-interfaccia` (PR **#7**, aperta, MERGEABLE) e `app/compose-ingest` (unito con la
#6, lasciato a lui). In locale ci sono ancora `agent/mock-chat`, `app/compose-ingest`, `app/mock-interfaccia`: non
toccati.

## Cose da fare, in ordine

1. `git fetch`: risposta di Federica sulla issue #8? PR di Federica (o branch `agent/integrazione`)? Novità #7?
   Agente acceso?
2. **Misura vera**, quando l'agente risponde su `127.0.0.1:8002` (MCP, Qdrant, LM Studio accesi). **Da chiarire**:
   su quale PC gira l'agente all'integrazione; `query_reali` va lanciato dal PC dove l'agente è raggiungibile.
   `.venv/Scripts/python -m retrieval.valutazione.query_reali --nome prompt-attuale` (10–30 min); poi
   `--da-file <json> --etichetta reranker` con `llama-server` acceso; se Federica adotta la proposta della #8,
   `--nome prompt-nuovo`. Provare anche la frase art. 37 di Federica. Poi **la scelta di Diego** sul reranker.
3. **Chiusura del compito 8** (su `retrieval/chiusura-valutazione`): in `retrieval/docs/valutazione-ricerca.md` il
   confronto della fase 4 (la tabella `reranker` del 2026-12-11 non è ancora commentata lì: la riga "reranker
   (fase 4) — da fare" in cima), la misura delle query reali, i limiti (§7, anche i frammenti-lettera che ripetono
   l'inizio del comma) e la decisione; README (casella fase 4, stato, tempi 672 ms). Le misure del 2026-12-11
   **non** si rifanno. Poi PR verso `main` (con l'ok di Diego).
4. Con l'ok di Diego: cancellare `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/`,
   `.superpowers/sdd/2026-12-01-parse-piano/`, `.superpowers/sdd/2026-12-08-commi-incollati-piano/` (piani uniti).
5. **Decisione aperta**: spuntare le righe 13, 23–25, 31, 60 di `docs/requisiti.md` (file condiviso, PR a parte),
   ora che la #12 è unita.
6. Branch piccolo per i rinvii a nota tra parentesi **singole** (`"... salute. (14)"`: 18 nei commi, 4 negli
   allegati), con prima l'analisi dei dati. Probabilmente fuori tempo.
7. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Confronto della fase 4 (2026-12-11, riassunto)

| Forma | | al 1° | primi 5 | primi 20 | primi 50 | MRR |
|---|---|---|---|---|---|---|
| utente | base / reranker | 4 / 5 | 8 / **10** | 9 / 10 | 10 / 10 | 0,448 / **0,600** |
| agente | base / reranker | 7 / 8 | 10 / 11 | 11 / 11 | 11 / 11 | 0,688 / 0,753 |

Voti del reranker: nessuna soglia sui voti separa (coperti utente min 0,02). Tempi: base 0,67 s, reranker 9,8 s
(max 15,3). Limiti: soglia sul coseno prima del riordino; frammenti oltre il 50° persi; un solo modello; pochi
casi. Dettagli caso per caso: `sessioni.md`, trentesima sessione.

## Minori rimandati (aperti)

Erano copiati anche nella descrizione della PR #12 (ora unita: lì non si aggiornano più).

- **Query reali** (`query_reali.py`): Ctrl+C durante la raccolta perde le domande già fatte (JSON scritto alla
  fine); `--da-file` accetta casi duplicati e lista vuota; con `--da-file` l'intestazione della raccolta non passa
  nel `.md` e `--agente` è ignorato in silenzio; le chiamate con esito "errore" contano nel riepilogo; percorsi
  non testati (`_con_avanzamento`, 200 con corpo non JSON, intestazione del JSON) e `NaN` accettato in `secondi`;
  errore senza chiavi → "None: None"; colonna Filtri con gli spazi grezzi (`titolo  iii`).
- **Mock / ricerca**: la query viene restituita anche se non è serializzabile in JSON (minore 7).
- **Indicizzazione e ricerca**: 3, `index.py` cancella la collezione prima di sapere se l'embedding funziona; 4,
  `embedding.py` non rileva indici ripetuti (`[0, 0]`); un `EMBEDDING_MODEL` sbagliato non viene segnalato.
- **Compito 7**: 2, `QDRANT_URL` senza `http://` → 30 s di attesa; 6, nel piano del compito 7 restano blocchi con
  `TENTATIVI_QDRANT`; fermando `ingest` nei log resta il traceback di `KeyboardInterrupt` (codice 130, lasciato).
- **Metadati**: 3, `conftest.py:105` senza `strip()`; 5, `collection_exists` + `get_collection` unibili.
- **Valutazione**: 9, il client Qdrant di `controlla_servizi` non viene chiuso; frase dei "Limiti noti" del README
  sul client in cache da aggiornare.
- **Reranker**: 2, voto intero enorme (`10**400`) → `OverflowError` (Diego: non si corregge).
- **Parser**: 40 spazi prima della punteggiatura e 9 `...` da `((...))`: lasciati.

## Scoperte utili

- **Con Federica (e il gruppo) si comunica via GitHub**: issue o commenti con menzione (`@federicacanton25`; nei
  suoi commit compare `Federica06`), con `gh` da Bash (da PowerShell `gh` con testo lungo fallisce), solo dopo l'ok
  di Diego su testo e destinazione. Testi lunghi: `--body-file` con un file nello scratchpad. Federica scrive i
  messaggi per il gruppo anche in `agent/docs/messaggi-per-il-gruppo.md` sul suo branch: guardarlo dopo il fetch.
- **Punteggi grezzi di una domanda**: `cerca_normativa` con `RETRIEVAL_SOGLIA_PUNTEGGIO=0` e `RERANK_BASE_URL=""`,
  variabili su `127.0.0.1`, script nello scratchpad con `PYTHONPATH="$PWD"`. Confrontare i punteggi **a parità di
  forma** (per caso in `valutazione/risultati/2026-12-10-base.md`, colonna "Punteggio max").
- **Git Bash**: `origin/main:percorso` viene convertito come un percorso Windows → `MSYS_NO_PATHCONV=1`; manca
  `bc` (usare `$(( ))`). `gh issue view` non accetta insieme `--comments` e `--json`.
- **Prova di merge senza toccare niente**: `git merge-tree --write-tree origin/main <branch>` (uscita 0 = nessun
  conflitto); il file unito si legge con `git show <albero>:<percorso>`. Lavoro di un branch fuori da `main`:
  `git log --oneline --no-merges origin/main..<branch>`.
- **PR a pila**: GitHub sposta la base su `main` solo se il branch della PR sotto viene **cancellato** dopo il
  merge (con #9 e #10 non era successo).
- `docker stop` di Docker 29.9 senza `-t` aspetta ~3 s; Compose 10 s. Per le misure usare `-t 10`.
- L'agente registra `{"_testo": ...}` come argomenti quando il modello scrive JSON non valido
  (`agent/grafo.py`); `GET /health` risponde `{"stato":"ok"}`. Porta dall'host: **8002** (`POST /chat`, contratto
  §3; risposta con `strumenti[].argomenti`).
- Gli script `task-start`/`task-done` di executing-plans cercano "### Task N": con i nostri piani ("### Compito N")
  il ledger si tiene a mano.
- Dall'host usare **`127.0.0.1`** e non `localhost` (IPv6 su Windows: ~2 s a ricerca).
- Accendere da capo: `docker compose up -d qdrant`; `lms server start`;
  `lms load text-embedding-bge-m3 --context-length 2048`. Se `docker compose` fallisce con
  `dockerDesktopLinuxEngine`: aprire **Docker Desktop**. Qdrant ritrova la collezione (2.322 punti) dal volume.
  Il modello è `gpustack/bge-m3-GGUF`, file `bge-m3-Q8_0.gguf` (~635 MB).
- LM Studio non fa reranking; `llama-server` sì (comando nel README, pronto in ~1 s).
- Frammenti sul file vero: **2.322**; 1.114 commi; lettere dentro il testo negli artt. 19 c.1, 37 c.11, 237 c.1,
  250 c.2. `from retrieval.ingest.parse import leggi_decreto, PERCORSO_PREDEFINITO`: niente file intermedi.
- Normattiva: `curl -sL -A "Mozilla/5.0" "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~artN"`
  (≈500 KB, accenti in Latin-1). Molte richieste solo con l'ok di Diego.

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- Skill superpowers **in sessione** (niente subagenti per il lavoro; revisori in sola lettura sì). Con
  executing-plans: **pausa alla fine di ogni compito** salvo richiesta esplicita; domande di verifica **tutte
  alla fine**.
- Prima di scrivere codice che legge il file vero, **guardare i dati**. Test di regressione: **rompere apposta**.
  Prima di dare un numero a Diego ("sopra metà", "quasi tutti"), **contarlo** sui risultati.
- **Mai commit su `main`**: il lavoro nuovo (anche l'handoff) va su un branch creato da `main`. Push, PR, commenti,
  issue e messaggi **solo con l'ok di Diego** ("sì, fai il push"; "si continua" non basta). Mostrare sempre il
  testo prima di pubblicarlo.
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -q`; script fuori dalla repo con `PYTHONPATH="$PWD"`;
  per gli accenti `sys.stdout.reconfigure(encoding="utf-8")`. File con Write/Edit; script Python in un file `.py`
  con `newline="\n"`, **mai** in un heredoc (lì diventa `"\\n"` e `open("w")` svuota il file: successo due volte).

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md
(tutto: è corto). Le PR #4 e #12 sono unite: tutto il retrieval è su main. Siamo sul branch
retrieval/chiusura-valutazione (creato da main, solo locale, contiene solo l'handoff).
Progetto finito con il gruppo lunedì 14/12, consegna 16/12.
Fai git fetch e dimmi in breve le novità: risposta di Federica al mio commento sulla issue #8, sue PR o branch
nuovi (agent/integrazione?), novità della #7 di Gabriele, e se l'agente risponde su 127.0.0.1:8002.

Se l'agente è acceso: controlla che siano accesi anche Qdrant e LM Studio con bge-m3 (comandi nell'HANDOFF) e
lancia la misura vera, query_reali --nome prompt-attuale; poi spiegami i risultati caso per caso e proponimi la
decisione sul reranker (la prendo io). Se l'agente gira sul PC di Federica e non è raggiungibile da qui, dimmelo e
proponimi come fare.
Se l'agente non è acceso: proponimi di cominciare la chiusura del compito 8 su retrieval/chiusura-valutazione
(commento della fase 4 in valutazione-ricerca.md, limiti, README, lasciando lo spazio per la misura vera), oppure
la pulizia delle cartelle .superpowers/sdd/; scelgo io.
Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

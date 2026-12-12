# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-12**, trentaduesima sessione. Consegna ufficiale **16 dicembre 2026** (4 giorni),
ma con Federica: **integrazione domenica 13/12, progetto finito lunedì 14/12**. Pesare la semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni (dalla più recente) e la fotografia dello stato
  prima della divisione. Non si legge per ripartire: serve a ritrovare il perché di una decisione.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.

## Stato in breve

- Branch di lavoro: **`retrieval/indicizzazione`** (locale, **mai pushato**). Per l'integrazione di domenica
  Federica ha bisogno della ricerca vera: **il push è proposto e in attesa** del "sì, fai il push" di Diego.
- Fatti: compiti 1–7, metadati, compito 8 fasi 1–4 (misure `base` e `reranker` del 2026-12-11 in
  `retrieval/valutazione/risultati/`), **comando delle query reali** (`retrieval/valutazione/query_reali.py`,
  piano eseguito e rivisto, uso nel README della cartella).
- **Manca la misura vera** delle query reali: serve l'agente di Federica acceso (domenica). Poi la **decisione sul
  reranker**; la soglia 0,35 (provvisoria) non dipende da questo: Diego può fissarla subito.
- Proposta a Federica sulla query di `cerca_normativa` (descrizione del parametro, regola 1 del prompt, avviso
  D06) e risposte alle sue domande: inviate nella **issue #8** (nessuna risposta ancora).
- Suite: **374 passed, 5 skipped** (`.venv/Scripts/python -m pytest retrieval/tests -q`).
- Accesi da Claude e lasciati accesi per domenica: Qdrant (`progetto_finale-qdrant-1`) e il server di LM Studio
  con `text-embedding-bge-m3` (contesto 2048).

### Perché misurare le query reali (riassunto)

La query di `cerca_normativa` la scrive il modello liberamente; la "forma agente" dei casi è un'ipotesi. Forma
utente, atteso nei primi 5: base **8/12**, reranker **10/12**. La prova a mano di oggi lo conferma: D07-u copiata
dalla domanda → 37°, riformulata → 1°. Rimedi: istruire il modello (issue #8), reranker come piano B (~10 s a
ricerca, `llama-server` sull'host). Scartati: riformulazione dentro il retrieval (+14–32 s), ricerca ibrida.

## Branch

| Branch | Cosa contiene | Stato |
|---|---|---|
| `retrieval/parsing-normattiva` | parser `parse.py` (compito 3) e commi incollati | = `origin` (`97e7046`), **PR #3** |
| `retrieval/chunking` | `chunk.py` (compito 4), da `97e7046` | locale (`e1df286`), pronto per la PR |
| **`retrieval/indicizzazione`** | da `retrieval/chunking`: compiti 5–8, metadati, `query_reali` | locale (`c77433a` + handoff), **branch di lavoro** |
| `docs/contratto-frammenti` | contratto: formati di lettere e parti | = `origin` (`9b8f527`), **PR #4** |
| `docs/variabili-embedding` | `.env.example`: variabili dell'embedding | = `origin` (`f665ff9`), **PR #5** |
| `app/compose-ingest` | Compose: `extra_hosts`, Qdrant v1.20.3, `.dockerignore` | = `origin` (`55a4e5a`), **PR #6** |
| `docs/contratto-versione` | contratto: campo `versione` | **locale** (`d5ea125`), PR da aprire |

Attenzione:

- **Il contratto e i file condivisi si leggono da `origin/main`** (`git show origin/main:docs/contratti.md`): i
  nostri branch partono da `feb2918`, prima del merge della PR #1, e ne hanno una copia vecchia.
- Il punto di partenza di `retrieval/chunking` è **`97e7046`**, non `git merge-base main HEAD` (`feb2918`): una PR
  verso `main` aperta oggi mostrerebbe anche tutto il parser.
- Su `retrieval/indicizzazione` `.env.example` è ancora quello vecchio (le variabili nuove arrivano con la PR #5;
  anche `docs/contratto-agente-strumenti` di Federica cambia `.env.example`: possibile conflitto).
- `docs/contratto-versione`: dopo il merge della #4 va in conflitto di una riga (tenere entrambe le righe); va
  unita **con o dopo** la PR del retrieval (su `main` c'è il mock senza `versione`): scriverlo nella descrizione.

## PR, issue e branch degli altri

- **#3** (parser), **#4** (contratto), **#5** (variabili), **#6** (Compose), **#7** (Gabriele): aperte, **nessuna
  revisione** (controllo del 2026-12-12). `main` a `930b065`. Federica aveva scritto che rivede la #3 "entro
  sabato 12/12".
- **#7** di Gabriele (`app/mock-interfaccia`, ultimo `c7ba1df`): contiene anche il contenuto della nostra **#6** →
  se la #7 viene unita, chiudere la #6 (o allinearla).
- **Issue #8** (nostra, per Federica): proposta sulla query e risposte alle sue domande. Controllare i commenti.
- Federica (nessuna PR ancora): `agent/seed-registro` → `agent/server-mcp` → `agent/docker-casi-prova` (a pila,
  ultimo `15d95ed`) e `docs/contratto-agente-strumenti` (`be8c2a2`, contratto §2 e §3; §1 invariata).
  `mcp_server` importa `retrieval.search.cerca_normativa` e installa `retrieval/requirements.txt` se c'è.
- GitHub non blocca il merge: la revisione la chiedono le regole 3 e 4 di `docs/workflow-git.md`.
- Da aprire, **solo con l'ok esplicito di Diego**: PR di `chunk.py`, PR della ricerca vera, PR di
  `docs/contratto-versione`. Nella descrizione della PR della ricerca vera copiare i minori rimandati di
  `query_reali` (sezione qui sotto).

## Cose da fare, in ordine

1. `git fetch`: revisioni delle PR? Commenti di Federica sulla issue #8? PR di Federica (contratto)? Novità #7?
2. **Push di `retrieval/indicizzazione`** per l'integrazione: solo con il "sì, fai il push" di Diego. Poi le PR
   (chunk, ricerca vera) nell'ordine che Diego decide (PR a pila con base `retrieval/parsing-normattiva` se la #3
   non è unita). Prima della PR della ricerca vera, decidere con Diego se correggere i minori 1 e 5 del compito 7
   (poco costosi). Se Federica chiede modifiche alla #4, cambiano `_id`/`_fonte` in `chunk.py` e i test.
3. **Domenica, all'integrazione** (agente su `127.0.0.1:8002`, MCP, Qdrant, LM Studio accesi):
   `.venv/Scripts/python -m retrieval.valutazione.query_reali --nome prompt-attuale` (10–30 min); poi
   `--da-file <json> --etichetta reranker` con `llama-server` acceso; se Federica adotta la proposta,
   `--nome prompt-nuovo`. Provare anche la frase art. 37 di Federica. Poi **la scelta di Diego** sul reranker
   (con i dati) e sulla soglia.
4. **Chiusura del compito 8**: scrivere nel commento `retrieval/docs/valutazione-ricerca.md` il confronto della
   fase 4, la misura delle query reali, i limiti e la decisione; README (soglia non più "provvisoria", stato,
   tempi 672 ms); se la soglia cambia, `SOGLIA_PREDEFINITA` in `search.py` con i test. Le misure del 2026-12-11
   **non** si rifanno.
5. Dopo il merge della PR #3: cancellare `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/`,
   `.superpowers/sdd/2026-12-01-parse-piano/`, `.superpowers/sdd/2026-12-08-commi-incollati-piano/`; poi
   `git merge origin/main` in `retrieval/chunking`.
6. PR #6 contro #7 di Gabriele (vedi sopra). Solleciti di revisione: solo con l'ok di Diego.
7. `docs/Lezioni_7-8_RAG_teoria.md` (appunti di Diego, non versionato): chiedere se escluderlo da Git
   (`.git/info/exclude`) o lasciarlo così.
8. Branch piccolo per i rinvii a nota tra parentesi **singole** (`"... salute. (14)"`: 18 nei commi, 4 negli
   allegati), con prima l'analisi dei dati. Probabilmente fuori tempo.
9. **Decisione aperta**: spuntare la riga 23 di `docs/requisiti.md` (file condiviso, PR a parte).
10. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Confronto della fase 4 (2026-12-11, riassunto)

| Forma | | al 1° | primi 5 | primi 20 | primi 50 | MRR |
|---|---|---|---|---|---|---|
| utente | base / reranker | 4 / 5 | 8 / **10** | 9 / 10 | 10 / 10 | 0,448 / **0,600** |
| agente | base / reranker | 7 / 8 | 10 / 11 | 11 / 11 | 11 / 11 | 0,688 / 0,753 |

Voti del reranker: nessuna soglia sui voti separa (coperti utente min 0,02). Tempi: base 0,67 s, reranker 9,8 s
(max 15,3). Limiti: soglia sul coseno prima del riordino; frammenti oltre il 50° persi; un solo modello; pochi
casi. Dettagli caso per caso: `sessioni.md`, trentesima sessione.

## Minori rimandati (aperti)

- **Query reali** (`query_reali.py`): Ctrl+C durante la raccolta perde le domande già fatte (JSON scritto alla
  fine); `--da-file` accetta casi duplicati e lista vuota; con `--da-file` l'intestazione della raccolta non passa
  nel `.md` e `--agente` è ignorato in silenzio; le chiamate con esito "errore" contano nel riepilogo; percorsi
  non testati (`_con_avanzamento`, 200 con corpo non JSON, intestazione del JSON) e `NaN` accettato in `secondi`;
  errore senza chiavi → "None: None"; colonna Filtri con gli spazi grezzi (`titolo  iii`).
- **Mock / ricerca**: la query viene restituita anche se non è serializzabile in JSON (minore 7).
- **Indicizzazione e ricerca**: 3, `index.py` cancella la collezione prima di sapere se l'embedding funziona; 4,
  `embedding.py` non rileva indici ripetuti (`[0, 0]`); un `EMBEDDING_MODEL` sbagliato non viene segnalato.
- **Compito 7**: 1, Python PID 1 ignora SIGTERM (`STOPSIGNAL SIGINT`); 2, `QDRANT_URL` senza `http://` → 30 s di
  attesa; 5, nessun test che `main` legga le variabili prima di `attendi_qdrant`; 6, nel piano del compito 7
  restano blocchi con `TENTATIVI_QDRANT`; 7, `retrieval/requirements.txt` non fissa le versioni.
- **Metadati**: 3, `conftest.py:105` senza `strip()`; 5, `collection_exists` + `get_collection` unibili.
- **Valutazione**: 9, il client Qdrant di `controlla_servizi` non viene chiuso; frase dei "Limiti noti" del README
  sul client in cache da aggiornare.
- **Reranker**: 2, voto intero enorme (`10**400`) → `OverflowError` (Diego: non si corregge).
- **Parser**: 40 spazi prima della punteggiatura e 9 `...` da `((...))`: lasciati.

## Scoperte utili

- **Con Federica (e il gruppo) si comunica via GitHub**: issue o commenti con menzione, con `gh` da Bash (da
  PowerShell `gh` con testo lungo fallisce: "accepts 1 arg(s)"), solo dopo l'ok di Diego su testo e destinazione.
  Gmail non è collegabile; Claude in Chrome: elenco dei browser vuoto anche dopo `/chrome`.
- L'agente registra `{"_testo": ...}` come argomenti quando il modello scrive JSON non valido
  (`agent/grafo.py`); `GET /health` risponde `{"stato":"ok"}`.
- Gli script `task-start`/`task-done` di executing-plans cercano "### Task N": con i nostri piani ("### Compito N")
  il ledger si tiene a mano.
- Dall'host usare **`127.0.0.1`** e non `localhost` (IPv6 su Windows: ~2 s a ricerca).
- Accendere da capo: `docker compose up -d qdrant`; `lms server start`;
  `lms load text-embedding-bge-m3 --context-length 2048`. Se `docker compose` fallisce con
  `dockerDesktopLinuxEngine`: aprire **Docker Desktop**. Qdrant ritrova la collezione (2.322 punti) dal volume.
- LM Studio non fa reranking; `llama-server` sì (comando nel README, pronto in ~1 s).
- Porta dell'agente dall'host: **8002** (`POST /chat`, contratto §3; risposta con `strumenti[].argomenti`).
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
- **Contratto e file condivisi: leggerli da `origin/main`**. Push, PR, commenti, issue e messaggi **solo con l'ok
  di Diego** ("sì, fai il push"; "si continua" non basta).
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -q`; script fuori dalla repo con `PYTHONPATH="$PWD"`;
  per gli accenti `sys.stdout.reconfigure(encoding="utf-8")`. File con Write/Edit; script Python in un file `.py`
  con `newline="\n"`, **mai** in un heredoc (lì diventa `"\\n"` e `open("w")` svuota il file: successo due volte).

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md
(tutto: è corto). Siamo sul branch retrieval/indicizzazione (locale, mai pushato).
Oggi o domani c'è l'integrazione con Federica e Gabriele (progetto finito lunedì 14/12).
Fai git fetch e dimmi in breve le novità: revisioni delle PR #3-#7, commenti di Federica sulla issue #8,
PR di Federica sul contratto.

Il comando delle query reali è pronto (retrieval/valutazione/query_reali.py, uso nel README). Chiedimi il
"sì, fai il push" di retrieval/indicizzazione, che serve a Federica per l'integrazione; poi decidiamo insieme
l'ordine delle PR (chunk, ricerca vera) e se correggere prima i minori 1 e 5 del compito 7.
Quando l'agente di Federica è acceso (127.0.0.1:8002), controlla che siano accesi anche Qdrant e LM Studio con
bge-m3 (comandi nell'HANDOFF) e lancia la misura vera: query_reali --nome prompt-attuale; poi spiegami i
risultati caso per caso e proponimi la decisione su reranker e soglia (la prendo io).
Chiedimi anche cosa fare di docs/Lezioni_7-8_RAG_teoria.md.
Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-12** (sera), trentaquattresima sessione. Consegna ufficiale **16 dicembre 2026** (4 giorni),
ma con Federica: **integrazione domenica 13/12, progetto finito lunedì 14/12**. Pesare la semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni (dalla più recente) e la fotografia dello stato
  prima della divisione. Non si legge per ripartire: serve a ritrovare il perché di una decisione.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.

## Stato in breve

- Branch di lavoro: **`retrieval/indicizzazione`**, su GitHub, testa della **PR #12** verso `main`. I commit degli
  handoff (33ª e 34ª sessione) sono **solo locali**: se li si pusha entrano nella #12 (solo `retrieval/docs/`).
- **Su `main` (`44e789f`)**: parser (#3), contratto con `versione` (#11), variabili dell'embedding (#5),
  `extra_hosts` nel Compose (#6). **Non ancora**: chunking e ricerca vera (`search.py` su `main` è il mock).
- **Da unire, dopo la revisione di Federica**: prima la **#4** (contratto: formati di `id`/`fonte`; conflitto con la
  #11 risolto in `0001afa`), poi la **#12** (chunking + ricerca vera; sostituisce #9 e #10, che sono finite nei
  branch di base e non in `main`). Entrambe MERGEABLE CLEAN. Il merge lo fa Diego a mano. **Richiesta di
  revisione pubblicata** (commento sulla #12 del 12/12 sera, menziona Federica e Gabriele): se domenica mattina
  non c'è, Diego unisce comunque con la nota "unite senza revisione per l'integrazione".
- **Manca la misura vera** delle query reali: serve l'agente di Federica acceso (domenica). Poi la **decisione sul
  reranker**; la soglia 0,35 (provvisoria) non dipende da questo: Diego può fissarla subito.
- Proposta a Federica sulla query di `cerca_normativa` (descrizione del parametro, regola 1 del prompt, avviso
  D06): nella **issue #8**, con un commento del 12/12 sul push. Nessuna risposta ancora (12/12 sera).
- Suite: **377 passed, 5 skipped** (`.venv/Scripts/python -m pytest retrieval/tests -q`).
- Accesi da Claude e lasciati accesi per domenica: Qdrant (`progetto_finale-qdrant-1`) e il server di LM Studio
  con `text-embedding-bge-m3` (contesto 2048).

### Perché misurare le query reali (riassunto)

La query di `cerca_normativa` la scrive il modello liberamente; la "forma agente" dei casi è un'ipotesi. Forma
utente, atteso nei primi 5: base **8/12**, reranker **10/12**. La prova a mano del 12/12 lo conferma: D07-u copiata
dalla domanda → 37°, riformulata → 1°. Rimedi: istruire il modello (issue #8), reranker come piano B (~10 s a
ricerca, `llama-server` sull'host). Scartati: riformulazione dentro il retrieval (+14–32 s), ricerca ibrida.

## Branch

| Branch | Cosa contiene | Stato |
|---|---|---|
| **`retrieval/indicizzazione`** | chunking, compiti 5–8, metadati, `query_reali`, minori 1 e 5 del compito 7 | = `origin` (`343a807`) + 2 commit di handoff locali, **PR #12** |
| `docs/contratto-frammenti` | contratto: formati di lettere e parti, + merge di `main` | = `origin` (`0001afa`), **PR #4** |
| `retrieval/chunking` | locale `e1df286`; su `origin` `3cac1dd` (merge della #10) | da cancellare dopo la #12 |
| `retrieval/parsing-normattiva` | locale `97e7046`; su `origin` `d00aca0` (merge della #9) | da cancellare dopo la #12 |
| `docs/contratto-versione`, `docs/variabili-embedding`, `app/compose-ingest` | unite (#11, #5, #6) | da cancellare quando si vuole |

Attenzione:

- **Il contratto e i file condivisi si leggono da `origin/main`** (in Git Bash:
  `MSYS_NO_PATHCONV=1 git show origin/main:docs/contratti.md`): `retrieval/indicizzazione` parte da `feb2918` e ne ha
  una copia vecchia (il merge con `main` è pulito, verificato).
- **PR a pila**: GitHub sposta la base su `main` solo se il branch della PR sotto viene **cancellato** dopo il
  merge. Altrimenti la PR sopra viene unita nel branch di base (è successo con #9 e #10).

## PR, issue e branch degli altri

- **#4** (revisori Federica e Gabriele) e **#12** (revisore Federica): aperte, **nessuna revisione** al 12/12
  sera. GitHub non blocca il merge, ma le regole 3 e 4 di `docs/workflow-git.md` chiedono la revisione (la #4
  tocca il contratto). Commento con la richiesta **pubblicato sulla #12**; piano di riserva scritto lì: domenica
  mattina unire comunque (#4 poi #12) con la nota "unita senza revisione per l'integrazione".
- **#7** di Gabriele (`app/mock-interfaccia`, `c7ba1df`): **nessun conflitto con `main`** (verificato con
  `git merge-tree`, 12/12 sera); GitHub segnava "UNKNOWN".
- **Issue #8** (nostra, per Federica): controllare i commenti.
- Federica (nessuna PR ancora): `agent/seed-registro` → `agent/server-mcp` → `agent/docker-casi-prova` (a pila,
  ultimo `15d95ed`) e `docs/contratto-agente-strumenti` (`be8c2a2`, contratto §2 e §3; §1 invariata).
  `mcp_server` importa `retrieval.search.cerca_normativa` e installa `retrieval/requirements.txt` se c'è.

## Cose da fare, in ordine

1. `git fetch`: revisioni di #4 e #12 (o risposte al commento sulla #12)? Commenti sulla issue #8? PR di
   Federica? Novità #7?
2. Se oggi non c'è ancora l'agente: lavoro che non dipende dagli altri, a scelta di Diego (proposto il 12/12, non
   ancora scelto): **soglia** (rispiegare i dati, decide Diego), **pulizia** del punto 6, **commento del
   compito 8** (parte sulla fase 4, spazio per la misura vera).
3. **Merge**: #4, poi #12 (Diego, a mano, dalla pagina della PR). Dopo la #12: con l'ok di Diego cancellare su
   GitHub `retrieval/parsing-normattiva` e `retrieval/chunking`; in locale `git switch main && git pull`, cancellare
   i branch locali uniti e ripartire da `main` per i compiti nuovi. Se si pusha l'handoff prima del merge, entra
   nella #12.
4. **Domenica, all'integrazione** (agente su `127.0.0.1:8002`, MCP, Qdrant, LM Studio accesi):
   `.venv/Scripts/python -m retrieval.valutazione.query_reali --nome prompt-attuale` (10–30 min); poi
   `--da-file <json> --etichetta reranker` con `llama-server` acceso; se Federica adotta la proposta,
   `--nome prompt-nuovo`. Provare anche la frase art. 37 di Federica. Poi **la scelta di Diego** sul reranker
   (con i dati) e sulla soglia.
5. **Chiusura del compito 8**: scrivere nel commento `retrieval/docs/valutazione-ricerca.md` il confronto della
   fase 4, la misura delle query reali, i limiti e la decisione; README (soglia non più "provvisoria", stato,
   tempi 672 ms); se la soglia cambia, `SOGLIA_PREDEFINITA` in `search.py` con i test. Le misure del 2026-12-11
   **non** si rifanno.
6. La #3 è unita: cancellare (con l'ok di Diego) `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/`,
   `.superpowers/sdd/2026-12-01-parse-piano/`, `.superpowers/sdd/2026-12-08-commi-incollati-piano/`.
7. Branch piccolo per i rinvii a nota tra parentesi **singole** (`"... salute. (14)"`: 18 nei commi, 4 negli
   allegati), con prima l'analisi dei dati. Probabilmente fuori tempo.
8. **Decisione aperta**: spuntare le righe 13, 23–25, 31, 60 di `docs/requisiti.md` (file condiviso, PR a parte)
   dopo il merge della #12.
9. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Confronto della fase 4 (2026-12-11, riassunto)

| Forma | | al 1° | primi 5 | primi 20 | primi 50 | MRR |
|---|---|---|---|---|---|---|
| utente | base / reranker | 4 / 5 | 8 / **10** | 9 / 10 | 10 / 10 | 0,448 / **0,600** |
| agente | base / reranker | 7 / 8 | 10 / 11 | 11 / 11 | 11 / 11 | 0,688 / 0,753 |

Voti del reranker: nessuna soglia sui voti separa (coperti utente min 0,02). Tempi: base 0,67 s, reranker 9,8 s
(max 15,3). Limiti: soglia sul coseno prima del riordino; frammenti oltre il 50° persi; un solo modello; pochi
casi. Dettagli caso per caso: `sessioni.md`, trentesima sessione.

## Minori rimandati (aperti)

Copiati anche nella descrizione della PR #12.

- **Query reali** (`query_reali.py`): Ctrl+C durante la raccolta perde le domande già fatte (JSON scritto alla
  fine); `--da-file` accetta casi duplicati e lista vuota; con `--da-file` l'intestazione della raccolta non passa
  nel `.md` e `--agente` è ignorato in silenzio; le chiamate con esito "errore" contano nel riepilogo; percorsi
  non testati (`_con_avanzamento`, 200 con corpo non JSON, intestazione del JSON) e `NaN` accettato in `secondi`;
  errore senza chiavi → "None: None"; colonna Filtri con gli spazi grezzi (`titolo  iii`).
- **Mock / ricerca**: la query viene restituita anche se non è serializzabile in JSON (minore 7).
- **Indicizzazione e ricerca**: 3, `index.py` cancella la collezione prima di sapere se l'embedding funziona; 4,
  `embedding.py` non rileva indici ripetuti (`[0, 0]`); un `EMBEDDING_MODEL` sbagliato non viene segnalato.
- **Compito 7**: 2, `QDRANT_URL` senza `http://` → 30 s di attesa; 6, nel piano del compito 7 restano blocchi con
  `TENTATIVI_QDRANT`; 7, `retrieval/requirements.txt` non fissa le versioni; nuovo: fermando `ingest` nei log
  resta il traceback di `KeyboardInterrupt` (codice 130, lasciato).
- **Metadati**: 3, `conftest.py:105` senza `strip()`; 5, `collection_exists` + `get_collection` unibili.
- **Valutazione**: 9, il client Qdrant di `controlla_servizi` non viene chiuso; frase dei "Limiti noti" del README
  sul client in cache da aggiornare.
- **Reranker**: 2, voto intero enorme (`10**400`) → `OverflowError` (Diego: non si corregge).
- **Parser**: 40 spazi prima della punteggiatura e 9 `...` da `((...))`: lasciati.

## Scoperte utili

- **Con Federica (e il gruppo) si comunica via GitHub**: issue o commenti con menzione (`@federicacanton25`; nei
  suoi commit compare `Federica06`), con `gh` da Bash (da PowerShell `gh` con testo lungo fallisce), solo dopo l'ok
  di Diego su testo e destinazione. Testi lunghi: `--body-file` con un file nello scratchpad.
- **Git Bash**: `origin/main:percorso` viene convertito come un percorso Windows → `MSYS_NO_PATHCONV=1`; manca
  `bc` (usare `$(( ))`). `gh issue view` non accetta insieme `--comments` e `--json`.
- **Prova di merge senza toccare niente**: `git merge-tree --write-tree origin/main <branch>` (uscita 0 = nessun
  conflitto); per i test, `git worktree add --detach <scratchpad> origin/main` + merge, poi `git worktree remove`.
- `docker stop` di Docker 29.9 senza `-t` aspetta ~3 s; Compose 10 s. Per le misure usare `-t 10`.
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
  di Diego** ("sì, fai il push"; "si continua" non basta). Mostrare sempre il testo prima di pubblicarlo.
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -q`; script fuori dalla repo con `PYTHONPATH="$PWD"`;
  per gli accenti `sys.stdout.reconfigure(encoding="utf-8")`. File con Write/Edit; script Python in un file `.py`
  con `newline="\n"`, **mai** in un heredoc (lì diventa `"\\n"` e `open("w")` svuota il file: successo due volte).

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md
(tutto: è corto). Siamo sul branch retrieval/indicizzazione (testa della PR #12 verso main).
Domenica 13/12 c'è l'integrazione con Federica e Gabriele (progetto finito lunedì 14/12).
Fai git fetch e dimmi in breve le novità: revisioni delle PR #4 e #12 (o risposte al mio commento sulla #12 che
chiede la revisione), commenti sulla issue #8, PR di Federica, novità della #7 di Gabriele.

Ricordami l'ordine del merge (prima la #4, poi la #12, lo faccio io a mano; se la revisione non c'è, unisco
comunque con la nota "unita senza revisione per l'integrazione") e, dopo il merge della #12, aiutami a
riallineare i branch (main locale, cancellazione dei branch uniti con il mio ok).
Se l'agente non è ancora acceso, proponimi di nuovo il lavoro che non dipende dagli altri (soglia, pulizia delle
cartelle .superpowers/sdd/, commento del compito 8) e lascia scegliere a me.
Quando l'agente di Federica è acceso (127.0.0.1:8002), controlla che siano accesi anche Qdrant e LM Studio con
bge-m3 (comandi nell'HANDOFF) e lancia la misura vera: query_reali --nome prompt-attuale; poi spiegami i
risultati caso per caso e proponimi la decisione su reranker e soglia (la prendo io).
Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

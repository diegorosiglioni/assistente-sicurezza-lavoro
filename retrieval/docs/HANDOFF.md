# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-13** (sera), trentaseiesima sessione. Consegna ufficiale **16 dicembre 2026**
(3 giorni), ma con Federica: **progetto finito lunedì 14/12**. Pesare la semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni (dalla più recente) e la fotografia dello stato
  prima della divisione. Non si legge per ripartire: serve a ritrovare il perché di una decisione.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.

## Stato in breve

- **Su `main` (`c88dde4`) c'è tutto il retrieval** (PR #4, #11, #12 unite). Soglia **0,35 definitiva**, versioni
  fissate (`qdrant-client==1.20.1`, `httpx==0.29.0`).
- Branch di lavoro: **`retrieval/chiusura-valutazione`** (da `main`, **solo locale**): handoff + `57fe382`, il
  **commento della fase 4** in `retrieval/docs/valutazione-ricerca.md` (§7 confronto con il reranker, §8
  segnaposto per query reali e decisione, §9 limiti) e il README aggiornato (casella fase 4 aperta con cosa manca).
- **Manca la misura vera** delle query reali: serve l'agente di Federica acceso su `127.0.0.1:8002` (spento nella
  35ª e 36ª sessione). Poi **la decisione di Diego sul reranker** (nella demo è spento, come chiede Federica). Il
  criterio di decisione **non** è stato fissato prima: Diego ha scelto di deciderlo dopo la misura.
- **Issue #8**: risposte di Diego ai 5 punti di Federica (13/12, 15:11 UTC), chiesto di avvisare quando l'agente è
  acceso. Nessuna risposta ancora.
- Suite: **377 passed, 5 skipped** (`.venv/Scripts/python -m pytest retrieval/tests -q`).
- Accesi da Claude nelle sessioni precedenti: Qdrant (`progetto_finale-qdrant-1`, 2.322 punti) e LM Studio con
  `text-embedding-bge-m3` (contesto 2048): controllare prima della misura.

### Perché misurare le query reali (riassunto)

La query di `cerca_normativa` la scrive il modello liberamente; la "forma agente" dei casi è un'ipotesi. Con il
reranker la forma utente guadagna davvero (primi 5: 8→10, MRR 0,448→0,600), la forma agente no (MRR +0,065, sotto
il rumore di 0,08); costa ~10 s a ricerca. Quale forma somiglia alle query vere lo dice solo la misura
(`valutazione-ricerca.md` §7–§8).

## Branch

| Branch | Cosa contiene | Stato |
|---|---|---|
| **`retrieval/chiusura-valutazione`** | da `main` `c88dde4` + handoff + `57fe382` (fase 4, README) + handoff | solo locale |
| `main` | tutto il retrieval | locale = `origin` (`c88dde4`) |

Branch degli altri su GitHub (fermi al 13/12): Federica `agent/seed-registro` → `agent/server-mcp` →
`agent/docker-casi-prova` → **`agent/tempi-e-scadenze`** (a pila, ultimo `76b413e`) e
`docs/contratto-agente-strumenti` (`99a9a1e`, §1 invariata); Gabriele `app/mock-interfaccia` (PR **#7**, aperta,
ferma dal 12/12). In locale ci sono ancora `agent/mock-chat`, `app/compose-ingest`, `app/mock-interfaccia`: non
toccati.

## Cose da fare, in ordine

1. `git fetch`: risposta di Federica sulla #8? Branch `agent/integrazione` o PR nuove? Novità #7? Agente acceso
   (`curl -s -m 3 http://127.0.0.1:8002/health` → `{"stato":"ok"}`)? Guardare anche
   `agent/docs/messaggi-per-il-gruppo.md` sul branch di Federica.
2. Se l'agente non si accende: **proporre a Diego** un commento breve sulla #8 (quando lo accende, su quale PC)
   e mostrarne il testo prima; pubblicarlo solo con il suo sì.
3. **Misura vera**, con agente, Qdrant e LM Studio accesi. **Da chiarire**: su quale PC gira l'agente
   all'integrazione (`query_reali` va lanciato da dove l'agente è raggiungibile).
   `.venv/Scripts/python -m retrieval.valutazione.query_reali --nome prompt-attuale` (10–30 min); poi
   `--da-file <json> --etichetta reranker` con `llama-server` acceso (comando nel README); provare anche la frase
   art. 37 di Federica. Spiegare i risultati caso per caso, poi **la scelta di Diego** sul reranker (criterio da
   decidere con lui, vedi Stato).
4. **Fine del compito 8**: riempire `valutazione-ricerca.md` §8.1 (risultati) e §8.2 (decisione); README: casella
   della fase 4 e del compito 8. Poi requesting-code-review, finishing-a-development-branch e **PR verso `main`**
   (con l'ok di Diego). Le misure del 2026-12-11 **non** si rifanno.
5. **Decisione aperta**: spuntare le righe 13, 23–25, 31, 60 di `docs/requisiti.md` (file condiviso, PR a parte).
6. Branch piccolo per i rinvii a nota tra parentesi **singole** (`"... salute. (14)"`: 18 nei commi, 4 negli
   allegati), con prima l'analisi dei dati. Probabilmente fuori tempo.
7. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Minori rimandati (aperti)

- **Query reali** (`query_reali.py`): Ctrl+C durante la raccolta perde le domande già fatte (JSON scritto alla
  fine); `--da-file` accetta casi duplicati e lista vuota; con `--da-file` l'intestazione della raccolta non passa
  nel `.md` e `--agente` è ignorato in silenzio; le chiamate con esito "errore" contano nel riepilogo; percorsi
  non testati (`_con_avanzamento`, 200 con corpo non JSON, intestazione del JSON) e `NaN` accettato in `secondi`;
  errore senza chiavi → "None: None"; colonna Filtri con gli spazi grezzi (`titolo  iii`).
- **Mock / ricerca**: la query viene restituita anche se non è serializzabile in JSON (minore 7); `_soglia()` in
  `search.py` sta tra le costanti `SOGLIA_PREDEFINITA` e `K_MINIMO` (solo ordine).
- **Indicizzazione e ricerca**: 3, `index.py` cancella la collezione prima di sapere se l'embedding funziona; 4,
  `embedding.py` non rileva indici ripetuti (`[0, 0]`); un `EMBEDDING_MODEL` sbagliato non viene segnalato.
- **Compito 7**: 2, `QDRANT_URL` senza `http://` → 30 s di attesa; 6, nel piano del compito 7 restano blocchi con
  `TENTATIVI_QDRANT`; fermando `ingest` nei log resta il traceback di `KeyboardInterrupt` (codice 130, lasciato).
- **Metadati**: 3, `conftest.py:105` senza `strip()`; 5, `collection_exists` + `get_collection` unibili.
- **Valutazione**: 9, il client Qdrant di `controlla_servizi` non viene chiuso.
- **Reranker**: 2, voto intero enorme (`10**400`) → `OverflowError` (Diego: non si corregge).
- **Parser**: 40 spazi prima della punteggiatura e 9 `...` da `((...))`: lasciati; `COMMI_INCOLLATI` dict
  modificabile come valore predefinito in `parse.py` (mai modificato, lasciato); "punto critico 1" testato solo
  sui titoli, non sui gruppi titolo/capo/sezione (da ricontrollare).

## Scoperte utili

- **Con Federica (e il gruppo) si comunica via GitHub**: issue o commenti con menzione (`@federicacanton25`; nei
  suoi commit compare `Federica06`), con `gh` da Bash (da PowerShell `gh` con testo lungo fallisce), solo dopo l'ok
  di Diego su testo e destinazione. Testi lunghi: `--body-file` con un file nello scratchpad.
- **Punteggi grezzi di una domanda**: `cerca_normativa` con `RETRIEVAL_SOGLIA_PUNTEGGIO=0` e `RERANK_BASE_URL=""`,
  variabili su `127.0.0.1`, script nello scratchpad con `PYTHONPATH="$PWD"`. Confrontare i punteggi **a parità di
  forma**.
- **Testo di un frammento** senza servizi: `from retrieval.ingest.chunk import crea_frammenti, leggi_decreto,
  PERCORSO_PREDEFINITO`, poi cercare per `id` (prima di scrivere "pertinente" in un commento, rileggere il testo).
- **Git Bash**: `origin/main:percorso` viene convertito come un percorso Windows → `MSYS_NO_PATHCONV=1`; manca
  `bc` (usare `$(( ))`). `gh issue view` non accetta insieme `--comments` e `--json`.
- **Prova di merge senza toccare niente**: `git merge-tree --write-tree origin/main <branch>` (uscita 0 = nessun
  conflitto). Lavoro di un branch fuori da `main`: `git log --oneline --no-merges origin/main..<branch>`.
- **PR a pila**: GitHub sposta la base su `main` solo se il branch della PR sotto viene **cancellato** dopo il merge.
- `.superpowers/` è ignorata da Git: cancellare un registro non si annulla; prima copiare i minori ancora aperti.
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
  250 c.2.
- Normattiva: `curl -sL -A "Mozilla/5.0" "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~artN"`
  (≈500 KB, accenti in Latin-1). Molte richieste solo con l'ok di Diego.

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- Skill superpowers **in sessione** (niente subagenti per il lavoro; revisori in sola lettura sì). Con
  executing-plans: **pausa alla fine di ogni compito** salvo richiesta esplicita; domande di verifica **tutte
  alla fine**.
- Prima di scrivere codice che legge il file vero, **guardare i dati**. Test di regressione: **rompere apposta**.
  Prima di dare un numero a Diego ("sopra metà", "molti"), **contarlo** sui risultati.
- **Mai commit su `main`**: il lavoro nuovo (anche l'handoff) va su un branch creato da `main`. Push, PR, commenti,
  issue e messaggi **solo con l'ok di Diego** ("sì, fai il push"; "si continua" non basta). Mostrare sempre il
  testo prima di pubblicarlo.
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -q`; script fuori dalla repo con `PYTHONPATH="$PWD"`;
  per gli accenti `sys.stdout.reconfigure(encoding="utf-8")`. File con Write/Edit; script Python in un file `.py`
  con `newline="\n"`, **mai** in un heredoc (lì diventa `"\\n"` e `open("w")` svuota il file: successo due volte).

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md
(tutto: è corto). Siamo sul branch retrieval/chiusura-valutazione (solo locale): il commento della fase 4 e il
README sono fatti (commit 57fe382); del compito 8 mancano la misura delle query reali, la mia decisione sul
reranker e la PR verso main. Progetto finito con il gruppo lunedì 14/12, consegna 16/12.
Fai git fetch e dimmi in breve le novità: risposta di Federica sulla issue #8, suoi branch o PR nuovi
(agent/integrazione?), novità della #7 di Gabriele, e se l'agente risponde su 127.0.0.1:8002.

Se l'agente è acceso: controlla Qdrant e LM Studio con bge-m3 (comandi nell'HANDOFF), lancia
query_reali --nome prompt-attuale, poi la stessa raccolta con --etichetta reranker (llama-server acceso);
spiegami i risultati caso per caso e aiutami a fissare il criterio e a prendere la decisione sul reranker (la
prendo io). Poi riempiamo §8 di valutazione-ricerca.md e le caselle del README, e prepariamo la PR (con il mio ok).
Se l'agente gira sul PC di Federica e non è raggiungibile da qui, dimmelo e proponimi come fare.
Se l'agente non è acceso: proponimi un commento breve sulla #8 per Federica (mostrami il testo prima) e dimmi
cosa si può fare intanto; scelgo io.
Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

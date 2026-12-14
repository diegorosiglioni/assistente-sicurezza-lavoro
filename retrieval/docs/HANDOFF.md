# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-13** (sera tardi), trentasettesima sessione. Consegna ufficiale **16 dicembre
2026** (2 giorni dal 14/12), ma con Federica: **progetto finito lunedì 14/12**. Pesare la semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni (dalla più recente) e la fotografia dello stato
  prima della divisione. Non si legge per ripartire: serve a ritrovare il perché di una decisione.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.

## Stato in breve

- **Su `main` (`c88dde4`) c'è tutto il retrieval** (PR #4, #11, #12 unite). Soglia **0,35 definitiva**, versioni
  fissate.
- Branch di lavoro: **`retrieval/chiusura-valutazione`** (da `main`, **solo locale**): commento della fase 4 e
  README (`57fe382`), **risultati delle query reali** (`9259c2b`), handoff.
- **Misura delle query reali fatta** (13/12) con l'agente di Federica lanciato da noi sul PC di Diego (vedi
  "Agente di prova"). File: `retrieval/valutazione/risultati/2026-12-13-query-reali-prompt-attuale{.json,-base.md,
  -reranker.md}`. In sintesi (12 casi coperti, forma utente):
  - il modello scrive query di 1–3 parole ("carrello", "fumi", "rumori"), copia la domanda 2 volte su 10, usa
    quasi sempre **k=3**; **D07 e D11 senza nessuna ricerca**;
  - il modello vede l'atteso (entro il suo k) in **3 casi su 12** senza reranker, **4 su 12** con il reranker
    (+D05); MRR **0,234 → 0,304** (rumore 0,08); D03, D04, D06, D09: atteso fuori dai 50 candidati;
  - con le stesse ricerche la domanda dell'utente così com'è dà MRR 0,448: la leva è il **prompt** (di Federica).
- **Decisione sul reranker: ancora da prendere (Diego).** Criterio proposto da Claude, **non confermato**: acceso
  solo con ≥ 2 casi in più visti su 12 e MRR oltre 0,08; con questi dati → spento (come chiede Federica).
- **Issue #8**: commento del 13/12 (16:58 UTC) a Federica: quando e su quale PC accende l'agente, e che intanto
  misuravamo noi dal suo branch. Nessuna risposta alla chiusura.
- Suite: **377 passed, 5 skipped** (`.venv/Scripts/python -m pytest retrieval/tests -q`).

### Agente di prova (lanciato da Claude, da spegnere quando non serve più)

- Worktree **`../prova-agente`**, branch **locale** `prova/agente-locale` (`5f884ea` = `origin/main` + unione di
  `docs/contratto-agente-strumenti` e `agent/tempi-e-scadenze`). `.env` del worktree con
  `QDRANT_URL=http://host.docker.internal:6333` e `LLM_MODEL=qwen2.5-7b-instruct-1m`.
- Container `prova-agente-mcp_server-1` e `prova-agente-agent-1` (progetto Compose `prova-agente`, avviati con
  `--no-deps`: usano `progetto_finale-qdrant-1`). LM Studio: `qwen2.5-7b-instruct-1m` (contesto 8192) e
  `text-embedding-bge-m3`. `llama-server` del reranker su `127.0.0.1:8081`. Tutto acceso alla chiusura.
- Spegnere: `cd ../prova-agente && docker compose -p prova-agente down` (toglie anche il volume del registro solo
  con `-v`); `lms unload qwen2.5-7b-instruct-1m`; chiudere `llama-server`; poi
  `git worktree remove ../prova-agente` e `git branch -D prova/agente-locale` (solo locale, mai pubblicato).

## Branch

| Branch | Cosa contiene | Stato |
|---|---|---|
| **`retrieval/chiusura-valutazione`** | da `main` `c88dde4`: fase 4 e README (`57fe382`), risultati query reali (`9259c2b`), handoff | solo locale |
| `prova/agente-locale` | worktree `../prova-agente`, solo per far girare l'agente | solo locale, da cancellare |
| `main` | tutto il retrieval | locale = `origin` (`c88dde4`) |

Branch degli altri su GitHub (fermi al 13/12): Federica `agent/tempi-e-scadenze` (`76b413e`, in pila sopra
`agent/docker-casi-prova`, `agent/server-mcp`, `agent/seed-registro`) e `docs/contratto-agente-strumenti`
(`99a9a1e`); Gabriele `app/mock-interfaccia` (PR **#7**, aperta, ferma dal 12/12).

## Cose da fare, in ordine

1. `git fetch`: risposta di Federica sulla #8? Branch `agent/integrazione` o PR nuove? Novità della #7?
2. **Decisione di Diego sul reranker**: confermare o cambiare il criterio (Stato in breve), poi decidere. Se
   serve, prima rileggere caso per caso i due file `-base.md` e `-reranker.md`.
3. **Fine del compito 8**: riempire `retrieval/docs/valutazione-ricerca.md` §8.1 (risultati delle query reali,
   con i limiti: una raccolta, 12 casi, PC di Diego) e §8.2 (decisione e criterio); README: casella della fase 4
   e del compito 8, comando di `query_reali` con le variabili del retrieval su `127.0.0.1` (senza esce con
   "QDRANT_URL mancante"). Poi requesting-code-review, finishing-a-development-branch e **PR verso `main`** (con
   l'ok di Diego).
4. **Messaggio a Federica** (testo da mostrare a Diego prima, pubblicare solo con il suo sì): query di 1–3
   parole e k=3 peggiorano la ricerca (MRR 0,234 contro 0,448 passando la domanda dell'utente); proposta di far
   passare la domanda o una frase completa; D07 e D11 risposte senza `cerca_normativa` (regola 6).
5. Spegnere l'agente di prova e togliere il worktree (comandi sopra), quando non serve più.
6. **Decisione aperta**: spuntare le righe 13, 23–25, 31, 60 di `docs/requisiti.md` (file condiviso, PR a parte).
7. Branch piccolo per i rinvii a nota tra parentesi **singole** (`"... salute. (14)"`: 18 nei commi, 4 negli
   allegati), con prima l'analisi dei dati. Probabilmente fuori tempo.
8. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Minori rimandati (aperti)

- **Query reali** (`query_reali.py`): Ctrl+C durante la raccolta perde le domande già fatte (JSON scritto alla
  fine); `--da-file` accetta casi duplicati e lista vuota; con `--da-file` l'intestazione della raccolta non passa
  nel `.md` e `--agente` è ignorato in silenzio; le chiamate con esito "errore" contano nel riepilogo; percorsi
  non testati (`_con_avanzamento`, 200 con corpo non JSON, intestazione del JSON) e `NaN` accettato in `secondi`;
  errore senza chiavi → "None: None"; colonna Filtri con gli spazi grezzi (`titolo  iii`); senza variabili del
  retrieval esce con codice 0 (nuovo, 37ª).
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
- **`query_reali`**: lanciarlo con le variabili del retrieval su `127.0.0.1` (`QDRANT_URL`, `QDRANT_COLLECTION`,
  `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`, `RETRIEVAL_K_PREDEFINITO=5`, `RETRIEVAL_SOGLIA_PUNTEGGIO=0.35`,
  `RERANK_BASE_URL=""` oppure `http://127.0.0.1:8081/v1`) e `PYTHONIOENCODING=utf-8`. Usa solo i 12 casi `-u`
  coperti; ~10 minuti con il 7B sul PC di Diego.
- **`POST /chat`**: `{"messaggi":[{"ruolo":"utente","contenuto":"..."}]}` (contratto §3); la risposta ha `fonti`,
  `strumenti[].argomenti`, `errore`. `GET /health` → `{"stato":"ok"}`. Porta dall'host **8002**.
- **Scaricare il modello di Federica**: `lms get "https://huggingface.co/lmstudio-community/Qwen2.5-7B-Instruct-1M-GGUF@Q4_K_M" --gguf -y`
  (il nome breve non viene trovato); `lms load qwen2.5-7b-instruct-1m --context-length 8192 --identifier
  qwen2.5-7b-instruct-1m -y`.
- **Far girare l'agente senza toccare il lavoro altrui**: worktree su branch locale + `docker compose -p <nome> up
  -d --no-deps mcp_server agent`, con `QDRANT_URL=http://host.docker.internal:6333` nel `.env` del worktree.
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
- L'agente registra `{"_testo": ...}` come argomenti quando il modello scrive JSON non valido (`agent/grafo.py`).
- Gli script `task-start`/`task-done` di executing-plans cercano "### Task N": con i nostri piani ("### Compito N")
  il ledger si tiene a mano.
- Dall'host usare **`127.0.0.1`** e non `localhost` (IPv6 su Windows: ~2 s a ricerca).
- Accendere da capo: `docker compose up -d qdrant`; `lms server start`;
  `lms load text-embedding-bge-m3 --context-length 2048`. Se `docker compose` fallisce con
  `dockerDesktopLinuxEngine`: aprire **Docker Desktop**. Qdrant ritrova la collezione (2.322 punti) dal volume.
  Il modello è `gpustack/bge-m3-GGUF`, file `bge-m3-Q8_0.gguf` (~635 MB).
- LM Studio non fa reranking; `llama-server` sì (comando nel README, pronto in pochi secondi).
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
(tutto: è corto). Siamo sul branch retrieval/chiusura-valutazione (solo locale): la misura delle query reali è
fatta (commit 9259c2b, agente di Federica lanciato da noi nel worktree ../prova-agente); manca la mia decisione
sul reranker, poi §8 di valutazione-ricerca.md, README e PR del compito 8. Progetto finito con il gruppo oggi
14/12, consegna 16/12.
Fai git fetch e dimmi in breve le novità: risposta di Federica sulla issue #8, suoi branch o PR nuovi, novità
della #7 di Gabriele. Controlla anche cosa è ancora acceso dell'agente di prova (container prova-agente-*,
qwen in LM Studio, llama-server su 8081).
Poi riassumimi in poche righe i risultati delle query reali e il criterio che mi hai proposto per il reranker:
lo confermo o lo cambio e prendo la decisione (la prendo io). Poi riempiamo §8.1 e §8.2 di
valutazione-ricerca.md e le caselle del README, requesting-code-review, finishing-a-development-branch e
prepariamo la PR verso main (con il mio ok). Dopo, proponimi il messaggio per Federica (query cortissime, k=3,
D07 e D11 senza ricerca): mostrami il testo prima. Infine spegniamo l'agente di prova e togliamo il worktree.
Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

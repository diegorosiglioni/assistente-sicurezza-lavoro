# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-15**, quarantaduesima sessione. Consegna ufficiale **16 dicembre 2026**, cioè
**domani**. Pesare la semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni, dalla più recente.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.
- `retrieval/docs/documento-retrieval.md`: documento completo sulla mia parte (numeri con le fonti, reranker,
  problemi, scheda per la presentazione).
- `retrieval/docs/valutazione-ricerca.md`: tutte le misure; §8.1.1 valutazione estesa, §8.2 decisione sul reranker,
  **§8.3 riscrittura della query** (numeri, diagnosi, decisione).

## Stato in breve

- **Su `main` (`49cf6b4`) c'è tutto**: retrieval e compito 8 chiuso (PR #14, reranker **spento**), README radice
  "Ingestion" (PR #15), agente di Federica (PR #13), avvertenza fissa nell'interfaccia (PR #16, #17).
- **Riscrittura della query: piano eseguito (Task 1–5 `complete` nel ledger), misurata e SPENTA** (decisione di
  Diego, 15/12): peggiora la ricerca (estesi, domanda dell'utente, nei primi 5 25 → 20) e costa ~5 s a ricerca.
  Diagnosi e numeri nel §8.3; README "Riscrittura della query (esperimento)". Il prompt 2 è stato provato e
  annullato con `git revert`: il codice è quello misurato (`412092c`).
  - Piano: `retrieval/docs/2026-12-15-riscrittura-query-piano.md`; design: `...-riscrittura-query-design.md`
  - Ledger: `.superpowers/sdd/2026-12-15-riscrittura-query-piano/progress.md` (Ruling e minori)
- Suite **484 passed, 5 skipped**; sul sistema vero 488 passed, 1 skipped (reranker senza `llama-server`).
- **Prossimo**: **revisione finale del branch** (manca solo questa del piano), poi finishing e PR con il sì di Diego.
- **Accesi a fine sessione**: Qdrant (`docker compose`) e in LM Studio `text-embedding-bge-m3` e
  `qwen2.5-7b-instruct-1m` (erano già accesi a inizio sessione; Diego non ha detto se spegnerli). Non servono più:
  `lms unload --all` e `docker compose stop qdrant`, se Diego è d'accordo.

## Branch e PR

| Branch | Cosa contiene | Stato |
|---|---|---|
| **`retrieval/riscrittura-query`** | design, piano, Task 1–5, misure, prompt 2 e il suo revert, §8.3, README, handoff | solo locale, da revisionare e proporre in PR |
| `retrieval/chiusura-valutazione` | unito con la PR #14 | locale, cancellabile |
| `prova/agente-locale` | worktree `../prova-agente` in detached HEAD su `788f1c0` | solo locale, da cancellare (Diego) |
| `main` | tutto, PR #13–#17 unite | `49cf6b4` (il `main` locale è indietro: `git pull` se serve) |

Issue aperta: **#8** ("Retrieval: proposta sulla query di cerca_normativa", 13/12).

## Cose da fare, in ordine

1. **Revisione finale del branch** `retrieval/riscrittura-query` (executing-plans, "Final Review"): pacchetto con
   `review-package` (MERGE_BASE = `git merge-base origin/main HEAD`), `requesting-code-review/code-reviewer.md`,
   "Punti da guardare in revisione" del piano e Ruling del ledger. **Chiedere a Diego**: auto-revisione (da dire che
   è più debole) o subagente revisore. Critical/Important → una passata di correzioni con TDD; Minor → ledger.
   Poi finishing-a-development-branch; **push e PR verso `main` solo con il sì di Diego**; cancellare il workspace
   `.superpowers/sdd/2026-12-15-riscrittura-query-piano/` solo a revisione chiusa.
2. **Rapporto di valutazione** `docs/rapporto_valutazione.md`: è ancora lo scheletro (una sola riga del retrieval,
   il carrello). Mettere i limiti del retrieval da `valutazione-ricerca.md` §9 (file condiviso, PR). Requisito 62.
3. **Messaggio a Federica** (testo da mostrare prima a Diego; **non risulta mandato**): 16 domande su 30 senza
   ricerca, `k=3` in 12 chiamate su 14 (E25-u perso), "non cita" (E02-u, E16-u), D07 senza ricerca. La riscrittura
   è spenta: nessuna variabile da aggiungere a `mcp_server` (al più una riga: provata e spenta, §8.3).
4. **Decisione aperta**: spuntare le righe 13, 24, 25, 31 e 60 di `docs/requisiti.md` (file condiviso).
5. Worktree di prova e branch locali uniti: tenerli o toglierli (Diego).
6. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Minori rimandati (aperti)

- **Riscrittura**: mypy su `search.py` 9 errori (erano 7), tutti dai parametri `object` di
  `_cerca_normativa` controllati a runtime; si toglierebbero con un restringimento del tipo dopo i controlli.
  `riscrivi` senza `max_tokens`: un modello che deraglia blocca la ricerca 60 s prima del ripiego (spenta: non
  tocca la demo).
- **Valutazione (nuovo)**: `_commit()` scrive `-modificato` per la cartella non versionata `retrieval/lezioni/`
  (conta come codice della ricerca); si toglierebbe con `retrieval/lezioni/` in `.git/info/exclude` o
  nell'esclusione di `_CODICE_DELLA_RICERCA`. `valuta.py` non ha `--nome`: una seconda misura della stessa
  etichetta nello stesso giorno si fa con `main(cartella=...)` e spostando il file.
- **Query reali** (`query_reali.py`): percorso assoluto nell'intestazione (`raccolta`); `type: ignore` non valido
  (`_filtri_validi`); Ctrl+C perde le domande; `--da-file` accetta duplicati e lista vuota, non passa l'intestazione
  e ignora `--agente`; le chiamate in "errore" contano; percorsi non testati, `NaN` in `secondi`, "None: None", spazi
  grezzi nei filtri; "entro il k" e la tabella per passo ignorano la soglia 0,35 (scritto nel file).
- **Ricerca**: soglia confrontata sul punteggio arrotondato (`_cerca_piu`); client Qdrant mai chiuso
  (`_crea_client`); la query restituita anche se non è serializzabile; posizione di `_soglia()`.
- **Indicizzazione**: `index.py` cancella la collezione prima di provare l'embedding; `ValueError`/`RuntimeError`
  escono come traceback; `embedding.py` non vede gli indici ripetuti; un `EMBEDDING_MODEL` sbagliato non viene
  segnalato.
- **Compito 7**: `QDRANT_URL` senza `http://` → 30 s; traceback di `KeyboardInterrupt` (lasciato).
- **Metadati**: `conftest.py:105` senza `strip()`; `collection_exists` + `get_collection` unibili.
- **Valutazione**: il client di `controlla_servizi` non viene chiuso.
- **Reranker**: `10**400` → `OverflowError` (Diego: non si corregge).
- **Stile**: 3 E741 in `test_parse_decreto.py:90, 94, 99`; funzioni di test senza type hint.
- **Parser**: 40 spazi prima della punteggiatura e 9 `...`; `COMMI_INCOLLATI` modificabile; "punto critico 1"
  testato solo sui titoli; rinvii a nota tra parentesi singole.

## Scoperte utili

- **Lezioni del corso** in `retrieval/lezioni/` (non versionate: `LLM_Lez_7.md`, `LLM_Lez_8.md` e i PDF). Lezione 8:
  riscrittura (slide 10), score massimo contro RRF (11), reranking (12–13), schema JSON e ripieghi (14), esercizio
  con le 4 configurazioni (25), soglie a due fasce (26).
- **Contratto §1**: `punteggio` "similarità 0..1, risultati ordinati dal più alto" (`docs/contratti.md:105`).
  L'agente non usa il valore del punteggio (solo il modello lo legge).
- **Script di executing-plans**: `bash <skills>/executing-plans/scripts/task-start <piano assoluto> N` (brief e
  BASE) e `task-done <piano> N BASE -- <comando test>` (scrive la riga `complete` nel ledger); `<skills>` =
  `~/.claude/plugins/cache/anthropic-plugin-directory/superpowers/7.1.0-522986dabe61/skills`. Revisione finale:
  `bash <skills>/subagent-driven-development/scripts/review-package <piano assoluto> <MERGE_BASE> HEAD`.
- **`qwen2.5-7b-instruct-1m` con schema JSON** può **deragliare** (cinese e simboli ripetuti fino al tetto dei
  token) con un prompt più lungo: a `temperature` 0 succede sempre sulla stessa domanda. Diagnosi con
  `max_tokens` e `finish_reason` in una chiamata fatta a mano a `/chat/completions` (§8.3.2).
- **Diagnosi per lista** (§8.3.2): per capire una fusione guardare la posizione dell'atteso in **ogni** lista,
  non solo nel risultato fuso.
- **Con Federica (e il gruppo) si comunica via GitHub**: issue o commenti con menzione (`@federicacanton25`), con
  `gh` da Bash, solo dopo l'ok di Diego su testo e destinazione; testi lunghi con `--body-file` nello scratchpad.
- **`query_reali`**: variabili del retrieval su `127.0.0.1` (`QDRANT_URL`, `QDRANT_COLLECTION`,
  `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`, `RETRIEVAL_K_PREDEFINITO=5`, `RETRIEVAL_SOGLIA_PUNTEGGIO=0.35`,
  `RERANK_BASE_URL` vuota) e `PYTHONIOENCODING=utf-8`; `--casi estesi` per le 30 domande; `--da-file` rilegge una
  raccolta senza agente; il nome della misura (`--nome`) si può usare una volta al giorno.
- **`POST /chat`**: `{"messaggi":[{"ruolo":"utente","contenuto":"..."}]}`; `GET /health` → `{"stato":"ok"}`, porta
  **8002**. Fonti: il campo `sezione` è "art. 17, comma 1, lettera a)" o "Allegato IV".
- **Testo dei frammenti senza servizi**: `from retrieval.ingest.chunk import crea_frammenti, leggi_decreto,
  PERCORSO_PREDEFINITO` con `PYTHONPATH="$PWD"`.
- **Modello di Federica**: `qwen2.5-7b-instruct-1m`, già scaricato; `lms load text-embedding-bge-m3` dice "2 models
  match" ma carica bge-m3.
- **Ingestion da capo**: `docker compose run --rm ingest --ricrea` (5–7 min); senza `--ricrea` salta (~2 s).
- **mypy e ruff senza toccare la `.venv`**: `uvx ruff check --isolated --no-cache --select F,E9,E7,E4 retrieval/`;
  `uvx mypy --python-executable <percorso ASSOLUTO>/.venv/Scripts/python.exe retrieval/`.
- **Prove di mutazione**: copia del file nello scratchpad, `sed -i`, test, ricopia.
- **`llama-server`**: con `Start-Process` (PowerShell) resta acceso dopo la sessione; dal background di Bash no.
- Una porta chiusa su `127.0.0.1` costa ~2,2–2,5 s (Windows ritenta). Compose usa `qdrant/qdrant:v1.20.3`.
- **Punteggi grezzi**: `cerca_normativa` con `RETRIEVAL_SOGLIA_PUNTEGGIO=0` e `RERANK_BASE_URL=""`.
- **Git Bash**: `MSYS_NO_PATHCONV=1` per `origin/main:percorso`; manca `bc`; prova di merge con
  `git merge-tree --write-tree origin/main <branch>`.
- **Normattiva**: `curl -sL -A "Mozilla/5.0" "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~artN"`.
  Molte richieste solo con l'ok di Diego.

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- **Skill superpowers in sessione**: subagenti solo se li chiede Diego (la revisione finale del piano, senza
  subagente, è un'auto-revisione: dirlo); executing-plans con **pausa alla fine di ogni Task**; domande di verifica
  **tutte alla fine**.
- **Guardare i dati prima di scrivere codice**; test di regressione rompendo apposta; **contare** prima di dare un
  numero.
- **Mai commit su `main`**. **Push, PR, commenti, issue e messaggi solo con l'ok di Diego** ("sì, fai il push";
  "si continua" non basta).
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -q`. Script Python in un file `.py` con `newline="\n"`,
  **mai** in un heredoc.

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md.
Branch retrieval/riscrittura-query (solo locale, da main 49cf6b4). Consegna 16/12.
Fai git fetch e dimmi in breve se ci sono novità su main.
Il piano della riscrittura della query (retrieval/docs/2026-12-15-riscrittura-query-piano.md) è eseguito: Task 1-5
complete nel ledger .superpowers/sdd/2026-12-15-riscrittura-query-piano/progress.md, riscrittura misurata e SPENTA
(mia decisione, §8.3 di valutazione-ricerca.md). Non rifare niente.
Manca la revisione finale del branch (executing-plans, "Final Review"): prima chiedimi se la fai tu (auto-revisione)
o un subagente revisore. Poi finishing-a-development-branch; push e PR solo con il mio sì.
Chiedimi anche se spegnere Qdrant e i modelli di LM Studio, se sono ancora accesi.
Dopo: rapporto di valutazione (limiti del retrieval), messaggio a Federica (mostrami il testo prima).
Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

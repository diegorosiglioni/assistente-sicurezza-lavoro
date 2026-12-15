# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-15**, quarantunesima sessione. Consegna ufficiale **16 dicembre 2026**, cioè
**domani**. Pesare la semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni, dalla più recente.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.
- `retrieval/docs/documento-retrieval.md`: documento completo sulla mia parte (numeri con le fonti, reranker,
  problemi, scheda per la presentazione).
- `retrieval/docs/valutazione-ricerca.md`: tutte le misure; §8.1.1 valutazione estesa, §8.2 decisione sul reranker.

## Stato in breve

- **Su `main` (`49cf6b4`) c'è tutto**: retrieval e compito 8 chiuso (PR #14, reranker **spento**), README radice
  "Ingestion" (PR #15), agente di Federica (PR #13), avvertenza fissa nell'interfaccia (PR #16, #17).
- **Lavoro in corso: riscrittura della query** (lezione 8, slide 10–14 e 25), **esperimento spento per
  predefinito**. Perché: molte domande non trovano il frammento per le **parole diverse** (D09, E05-u, E17-u fuori
  dai 50 candidati, che il reranker non può recuperare).
- **Piano approvato da Diego**, executing-plans in sessione con pausa a fine Task:
  - Design: `retrieval/docs/2026-12-15-riscrittura-query-design.md`
  - Piano: `retrieval/docs/2026-12-15-riscrittura-query-piano.md` (5 Task)
  - Ledger: `.superpowers/sdd/2026-12-15-riscrittura-query-piano/progress.md` (Task 1 e 2 `complete`, Ruling)
- **Fatti**: Task 1 (`retrieval/riscrittura.py`, `12a7814`) e Task 2 (riscrittura + RRF in `cerca_normativa`,
  `b497910`). Suite **476 passed, 5 skipped**.
- **Prossimo**: **Task 3** (etichetta `riscrittura` in `valuta.py`).
- **Tutto spento**. Restano accesi il server di LM Studio e Docker Desktop.

### Com'è fatta (per il Task 3 e seguenti)

- `riscrittura.riscrivi(domanda) -> list[str]` (0..3 query nuove, mai la domanda); solleva `ErroreConfigurazione` o
  `ErroreRiscrittura`. Accesa solo con `RISCRITTURA_BASE_URL` **e** `RISCRITTURA_MODEL`.
- `search._cerca_piu(query: list[str], titolo, allegato, k) -> list[list[dict]]`; `search._cerca` = una query sola
  (la usa `valuta.py`); `search._fondi_rrf(liste)` (pura, nessun taglio a k, `punteggio` = RRF / (liste/61));
  `search._query_riscritte` (ripiego con `log.warning`). La spia dei test `_spia_su_cerca` avvolge `_cerca_piu`.
- Misura: `ricerca_riscrittura` in `valuta.py` **senza ripiego** (un errore ferma la misura).

## Branch e PR

| Branch | Cosa contiene | Stato |
|---|---|---|
| **`retrieval/riscrittura-query`** | design + piano + Task 1 (`12a7814`) e 2 (`b497910`) + handoff | solo locale |
| `retrieval/chiusura-valutazione` | unito con la PR #14 | locale, cancellabile |
| `prova/agente-locale` | worktree `../prova-agente` in detached HEAD su `788f1c0` | solo locale, da cancellare (Diego) |
| `main` | tutto, PR #13–#17 unite | `49cf6b4` (il `main` locale è indietro: `git pull` se serve) |

Issue aperta: **#8** ("Retrieval: proposta sulla query di cerca_normativa", 13/12).

## Cose da fare, in ordine

1. **Task 3** (etichetta `riscrittura` in `valuta.py`, docstring di `query_reali.py`, test in
   `test_valutazione.py`), pausa a fine Task.
2. **Task 4** (misura: accendere `docker compose up -d qdrant`, `lms load text-embedding-bge-m3 --context-length
   2048`, `lms load qwen2.5-7b-instruct-1m --context-length 8192 --identifier qwen2.5-7b-instruct-1m -y`; **prima**
   mostrare a Diego le query riscritte di D09-u, E05-u, D03-u), **Task 5** (§8.3 di `valutazione-ricerca.md`,
   decisione di Diego, README, revisione finale, PR con il suo sì).
3. **Rapporto di valutazione** `docs/rapporto_valutazione.md`: è ancora lo scheletro (una sola riga del retrieval,
   il carrello). Mettere i limiti del retrieval da `valutazione-ricerca.md` §9 (file condiviso, PR). Requisito 62.
4. **Messaggio a Federica** (testo da mostrare prima a Diego; **non risulta mandato**): 16 domande su 30 senza
   ricerca, `k=3` in 12 chiamate su 14 (E25-u perso), "non cita" (E02-u, E16-u), D07 senza ricerca. Se la
   riscrittura viene accesa: le due variabili nel servizio `mcp_server`.
5. **Decisione aperta**: spuntare le righe 13, 24, 25, 31 e 60 di `docs/requisiti.md` (file condiviso).
6. Worktree di prova e branch locali uniti: tenerli o toglierli (Diego).
7. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Minori rimandati (aperti)

- **Riscrittura (nuovo)**: mypy su `search.py` 9 errori (erano 7), tutti dai parametri `object` di
  `_cerca_normativa` controllati a runtime; si toglierebbero con un restringimento del tipo dopo i controlli.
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
  `~/.claude/plugins/cache/anthropic-plugin-directory/superpowers/7.1.0-522986dabe61/skills`. BASE del Task 3 =
  `b497910`.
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
Stiamo eseguendo il piano della riscrittura della query (già approvato): retrieval/docs/2026-12-15-riscrittura-query-piano.md
con il design retrieval/docs/2026-12-15-riscrittura-query-design.md. Task 1 e 2 sono complete nel ledger
.superpowers/sdd/2026-12-15-riscrittura-query-piano/progress.md (controlla anche git log): non rifarli.
Riparti con executing-plans in sessione dal Task 3 (etichetta riscrittura in valuta.py), con test prima del codice
e pausa alla fine di ogni Task. Nel Task 4, prima delle misure, mostrami le query riscritte per D09-u, E05-u e D03-u.
La decisione se accenderla la prendo io, con il criterio del reranker.
Dopo: rapporto di valutazione (limiti del retrieval), messaggio a Federica (mostrami il testo prima).
Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

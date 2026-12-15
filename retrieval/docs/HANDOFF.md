# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-15**, quarantanovesima sessione. Consegna ufficiale **16 dicembre 2026**, cioè
**domani** (1 giorno). Pesare la semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni, dalla più recente.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.
- `retrieval/docs/documento-retrieval.md`: documento completo sulla mia parte (numeri con le fonti, reranker,
  problemi, scheda per la presentazione).
- `retrieval/docs/valutazione-ricerca.md`: tutte le misure; §8.2 reranker, §8.3 riscrittura, **§8.4 prova sulle
  domande doppie** (1 su 3 coperta con una sola ricerca).

## Stato in breve

- **Su `origin/main` (`7a15a64`) c'è tutto il retrieval** (PR #18, #19) più le PR #20–#23 (rapporto di Federica,
  UI, rinomina conversazioni, README di `app/`), che **non toccano** `retrieval/`, contratti, `mcp_server/`, Compose
  o `.env.example`. Il `main` **locale** è ancora a `b36fdc7` (fast-forward quando serve).
- **Lavoro in corso: domande doppie** sul branch `retrieval/domande-doppie` (solo locale, da `main` `b36fdc7`):
  - design approvato: `retrieval/docs/2026-12-15-domande-doppie-design.md`;
  - piano **approvato**: `retrieval/docs/2026-12-15-domande-doppie-piano.md` (5 Task), executing-plans in sessione
    con pausa alla fine di ogni Task; ledger `.superpowers/sdd/2026-12-15-domande-doppie-piano/progress.md`.
  - **Task 1–4 completi**: `CASI_DOPPI` (M01–M12) in `casi.py`; `retrieval/divisione.py` (prompt D scelto da Diego);
    in `search.py` `_parti` e `_scegli_a_turno` (una ricerca per parte, k posti a turno, poi ordine per punteggio;
    ripiego sulla ricerca di oggi; solo con reranker e riscrittura spenti); etichetta `doppie` in `valuta.py`
    (`ricerca_doppie`, ordine dei turni, senza ripiego né soglia) e `valutazione/doppie.py` (`--etichetta
    base|doppie` per la copertura delle 12, `--giudizi` sulle 42 singole in forma utente).
  - **Task 5, passo 1 (senza regola): il criterio NON passava** (casi fissi forma agente MRR −0,104, 30 estese
    −0,045); misure in `390460b`. Numeri in `sessioni.md` (48ª).
  - **Regola sulle parti incomplete** (design `d3b1fe6`, criterio **doppio** approvato da Diego; piano
    `retrieval/docs/2026-12-15-domande-doppie-regola-piano.md`, ledger
    `.superpowers/sdd/2026-12-15-domande-doppie-regola-piano/progress.md`): **Task 1 e 2 completi**
    (`d72ff7a` regola in `dividi`; `6dd8f40` 23 domande nuove, `--gruppo nuove`, `--suffisso`; `ce3ba76` misure).
  - **Con la regola il criterio PASSA tutto** (tabella in `sessioni.md`, 49ª): nuove doppie 1 → 4 (+3), singole
    nuove 13 → 14 nei primi 5, MRR −0,017 (soglia 0,067), tempo +8,3 s; vecchie: copertura 1 → 6, casi fissi utente
    −0,044 (0,083), agente invariato (0,688), 30 estese −0,031 (soglia 0,033: **margine stretto**), tempo +5,7 s.
  - **In attesa della decisione di Diego: accesa o spenta.** Proposta di Claude: **accesa** (passa sulle domande
    mai viste; il margine stretto si scrive nel §8.5).
  - Poi il Task 5 del piano vecchio (documenti): §8.5 con le due misure (senza e con regola), citare la
    sovrapposizione della prova a mano con **M04** parte 2, **E15-u** e **D05**; il comando delle estese nel README è
    **già corretto** (Task 2 del piano della regola).
  - **Demo**: il codice di `mcp_server` è nell'immagine; dopo un merge e `docker compose up --build` la divisione è
    **accesa** (le `LLM_*` sono in `.env`); si spegne con `RETRIEVAL_DIVIDI_DOMANDE=0` in `.env`.
- Suite **588 passed, 5 skipped**.
- **Federica**: il suo rapporto è unito con la PR #20 (`docs/rapporto_valutazione.md` su `main`). Il codice
  dell'agente è congelato; **non scriverle** (decisione di Diego).
- **Accesi**: sistema Docker (`app`, `agent`, `mcp_server`, `qdrant`) e in LM Studio `qwen2.5-7b-instruct-1m` e
  `text-embedding-bge-m3`. Il container `prenotazioni_campi-db-1` non è di questo progetto: non toccarlo.

## Branch e PR

| Branch | Cosa contiene | Stato |
|---|---|---|
| **`retrieval/domande-doppie`** | Task 1–4 e misure del piano vecchio, regola con misure (fino a `ce3ba76`) | solo locale, **in corso** |
| `retrieval/riscrittura-query` | unito con la PR #18 | locale e remoto, cancellabile |
| `retrieval/chiusura-valutazione`, `docs/readme-ingestion`, `app/mock-interfaccia` | uniti | locali, cancellabili |
| `prova/agente-locale` | worktree `../prova-agente` in detached HEAD su `788f1c0` | solo locale, da decidere (Diego) |
| `main` | tutto, PR #13–#23 unite | remoto `7a15a64`, locale `b36fdc7` |

Issue aperta: **#8** ("Retrieval: proposta sulla query di cerca_normativa", 13/12). Nessuna PR aperta.

## Cose da fare, in ordine

1. **Decisione di Diego: accesa o spenta** (la tabella del criterio è in `sessioni.md`, 49ª). Scriverla nei due
   ledger (piano della regola: Task 2 "in pausa per la decisione"; piano vecchio: Task 5 "in pausa").
2. **Task 5 del piano vecchio** (ledger `.superpowers/sdd/2026-12-15-domande-doppie-piano/progress.md`): documenti
   (§8.5 e §9 di `valutazione-ricerca.md` con le due misure, senza e con regola, il margine stretto delle estese,
   M04/E15-u/D05; README: stato accesa/spenta); se spenta, il predefinito dell'interruttore si decide con Diego
   (oggi assente = accesa); **prova sul sistema vero solo se accesa** (`docker compose up --build mcp_server` e
   qualche domanda doppia a `POST /chat`). Il prompt di `divisione.py` **non** si ritocca; i criteri non si cambiano.
3. Revisione finale del branch (review-package con i **due** piani, Review Focus, Ruling dei due ledger) e
   finishing: push e PR **solo con il sì di Diego**.
4. Pulizia locale (Diego decide): worktree `../prova-agente` e branch uniti; ledger
   `.superpowers/sdd/2026-12-15-valutazione-estesa-piano/` (di un piano chiuso).
5. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Minori rimandati (aperti)

- **Riscrittura e divisione**: mypy su `search.py` 14 errori (erano 9 prima del Task 3), tutti (tranne la riga 274)
  dai parametri `object` di `_cerca_normativa` controllati a runtime; si toglierebbero con un restringimento del
  tipo dopo i controlli. `riscrivi` senza `max_tokens`: un modello che deraglia blocca la ricerca 60 s prima del
  ripiego, più del `tempo_residuo()` dell'agente (`agent/grafo.py:395`) (spenta: non tocca la demo).
- **Valutazione**: `_commit()` scrive `-modificato` per la cartella non versionata `retrieval/lezioni/`
  (conta come codice della ricerca); si toglierebbe con `retrieval/lezioni/` in `.git/info/exclude` o
  nell'esclusione di `_CODICE_DELLA_RICERCA`. Una seconda misura della stessa etichetta nello stesso giorno:
  `--suffisso` (in `valuta.py` e `doppie.py`).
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

- **Prompt del 7B**: copia alla lettera un esempio-schema ("Chi fa <argomento>?" → parte "E chi lo fa?"); un esempio
  completo di un altro campo funziona. Senza "non inventare domande" divide in aspetti anche le domande singole.
  Prova di un prompt senza toccare il file: nello script `divisione.PROMPT_SISTEMA = (...)` (`dividi` legge la
  costante a ogni chiamata). Script della 46ª sessione nello scratchpad (non versionati).
- **Prima di usare una domanda "fuori dai casi"**: cercare in `casi.py` l'**argomento** (radici al plurale e al
  singolare, es. `scal[ae]`), non solo il testo.
- **Domande doppie nei nostri casi** (`retrieval/valutazione/casi.py`): 4 su 61 testi, e in **tutte** la seconda
  parte dipende dalla prima ("Ogni quanto?", "Che requisiti servono?"): tagliare sui "?" non basta.
- **Log dell'agente**: `docker compose logs agent --since 5m --no-color | grep "INFO agent:"` mostra per ogni
  richiesta le chiamate al modello, le tool call, le query sostituite e i ripieghi.
- **`cerca_normativa` dall'host**: `PYTHONPATH="$PWD"` e le variabili del retrieval su `127.0.0.1` (vedi
  `query_reali` sotto); i campi del risultato sono quelli del contratto (`fonte`, `articolo_rubrica`, non `sezione`,
  che invece è il campo delle fonti di `/chat`).
- **Lezioni del corso** in `retrieval/lezioni/` (non versionate: `LLM_Lez_7.md`, `LLM_Lez_8.md` e i PDF). Lezione 8:
  riscrittura (slide 10), score massimo contro RRF (11), reranking (12–13), schema JSON e ripieghi (14), esercizio
  con le 4 configurazioni (25), soglie a due fasce (26).
- **Contratto §1**: `punteggio` "similarità 0..1, risultati ordinati dal più alto" (`docs/contratti.md:105`).
  L'agente non usa il valore del punteggio (solo il modello lo legge).
- **Script di superpowers**: `<skills>` =
  `~/.claude/plugins/cache/anthropic-plugin-directory/superpowers/7.1.0-522986dabe61/skills`;
  `executing-plans/scripts/task-start` e `task-done`; revisione finale con
  `subagent-driven-development/scripts/review-package <piano assoluto> <MERGE_BASE> HEAD`.
- **`qwen2.5-7b-instruct-1m` con schema JSON** può **deragliare** (cinese e simboli ripetuti fino al tetto dei
  token) con un prompt più lungo; diagnosi con `max_tokens` e `finish_reason` (§8.3.2).
- **Diagnosi per lista** (§8.3.2): per capire una fusione guardare la posizione dell'atteso in **ogni** lista.
- **Con Federica (e il gruppo) si comunica via GitHub**: issue o commenti con menzione (`@federicacanton25`), con
  `gh` da Bash, solo dopo l'ok di Diego su testo e destinazione; testi lunghi con `--body-file` nello scratchpad.
- **`query_reali`**: variabili del retrieval su `127.0.0.1` (`QDRANT_URL`, `QDRANT_COLLECTION=dlgs81_2008`,
  `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`, `RETRIEVAL_K_PREDEFINITO=5`, `RETRIEVAL_SOGLIA_PUNTEGGIO=0.35`,
  `RERANK_BASE_URL` vuota) e `PYTHONIOENCODING=utf-8`; `--casi estesi` per le 30 domande; `--da-file` rilegge una
  raccolta senza agente; il nome della misura (`--nome`) si può usare una volta al giorno.
- **`POST /chat`**: `{"messaggi":[{"ruolo":"utente","contenuto":"..."}]}`, porta **8002**; la risposta ha
  `strumenti` con gli argomenti di ogni chiamata (si vedono query e filtri). ~35–60 s a domanda.
- **Testo dei frammenti senza servizi**: `from retrieval.ingest.chunk import crea_frammenti, leggi_decreto,
  PERCORSO_PREDEFINITO` con `PYTHONPATH="$PWD"`.
- **Ingestion da capo**: `docker compose run --rm ingest --ricrea` (5–7 min); senza `--ricrea` salta (~2 s).
- **mypy e ruff senza toccare la `.venv`**: `uvx ruff check --isolated --no-cache --select F,E9,E7,E4 retrieval/`;
  `uvx mypy --python-executable <percorso ASSOLUTO>/.venv/Scripts/python.exe retrieval/`.
- **Prove di mutazione**: copia del file nello scratchpad, sostituzione esatta, test, ricopia (`cmp` per
  controllare). Con uno script Python e `subprocess`: `sys.executable` (non `.venv/Scripts/python`, che su Windows
  non si avvia) e `encoding="utf-8", errors="replace"` con `PYTHONIOENCODING=utf-8`; oltre 120 s va in background.
- **Misure delle domande doppie** (Task 5): oltre alle variabili di `query_reali`, `LLM_BASE_URL=http://127.0.0.1:1234/v1`
  e `LLM_MODEL=qwen2.5-7b-instruct-1m`; base già misurata: `2026-12-15-base.md` e
  `2026-12-15-query-reali-estesi-base.md`.
- **`llama-server`**: con `Start-Process` (PowerShell) resta acceso dopo la sessione; dal background di Bash no.
- Una porta chiusa su `127.0.0.1` costa ~2,2–2,5 s (Windows ritenta). Compose usa `qdrant/qdrant:v1.20.3`.
- **Punteggi grezzi**: `cerca_normativa` con `RETRIEVAL_SOGLIA_PUNTEGGIO=0` e `RERANK_BASE_URL=""`.
- **Git Bash**: `MSYS_NO_PATHCONV=1` per `origin/main:percorso`; manca `bc`; prova di merge con
  `git merge-tree --write-tree origin/main <branch>`.
- **Normattiva**: `curl -sL -A "Mozilla/5.0" "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~artN"`.
  Molte richieste solo con l'ok di Diego.
- **`env_file: .env`**: `mcp_server` e `agent` leggono tutto `.env`; una variabile già nel file (es. `LLM_BASE_URL`)
  arriva anche a `cerca_normativa` senza toccare il Compose.
- **Prova dentro il container**: `docker compose exec -T mcp_server python - < script.py` (script nello scratchpad)
  esegue `cerca_normativa` con le variabili vere del container.
- **Rapporto di valutazione**: la versione vera è `docs/rapporto_valutazione.md` su `main` (PR #20 di Federica).
- **Casi doppi** (`CASI_DOPPI` in `casi.py`): M12 parte 2 ha come unico atteso una **tabella** (`allIX_p2`): severo ma
  uguale per base e divisione. Per leggere frammenti per prefisso o cercare parole nel decreto bastano poche righe
  sopra `crea_frammenti` (gli script della 45ª sessione erano nello scratchpad, non versionati).

- **Misure delle doppie in un colpo**: `.superpowers/sdd/2026-12-15-domande-doppie-piano/misure.sh` (variabili su
  `127.0.0.1`, le 5 misure in fila, log `m*.log` nella stessa cartella; ~15 min, in background). Le misure non vanno
  lanciate in parallelo ad altre chiamate al 7B: falsano i tempi del criterio 3. Le 7 misure della regola:
  `.superpowers/sdd/2026-12-15-domande-doppie-regola-piano/misure.sh` (~25 min).

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- **Skill superpowers in sessione**: subagenti solo se li chiede Diego; executing-plans con **pausa alla fine di
  ogni Task**; domande di verifica **tutte alla fine**.
- **Guardare i dati prima di scrivere codice**; test di regressione rompendo apposta; **contare** prima di dare un
  numero; con un modello locale, un confronto (metà contro domanda intera, ripetizioni) prima di concludere.
- **Mai commit su `main`**. **Push, PR, commenti, issue e messaggi solo con l'ok di Diego** ("sì, fai il push";
  "si continua" non basta).
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -q`. Script Python in un file `.py` con `newline="\n"`,
  **mai** in un heredoc.

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md.
Branch retrieval/domande-doppie (solo locale, da main b36fdc7), HEAD dopo ce3ba76 (+ commit dell'handoff).
Consegna 16/12. Fai git fetch e dimmi in breve se ci sono novità su main (remoto era 7a15a64) o PR nuove.
Lavoro: domande doppie in cerca_normativa. Il piano della regola sulle parti incomplete
(retrieval/docs/2026-12-15-domande-doppie-regola-piano.md, ledger .superpowers/sdd/2026-12-15-domande-doppie-regola-piano/
progress.md) ha i Task 1 e 2 completi e con la regola il criterio PASSA tutto (tabella in sessioni.md, 49ª sessione;
margine stretto sulle 30 estese: -0,031 contro 0,033). Ripresentami in breve la tabella del criterio e la tua
proposta (accesa) e chiedimi la decisione: accesa o spenta. Scrivi la decisione nei due ledger. Poi riprendi il Task 5
del piano vecchio (2026-12-15-domande-doppie-piano.md, ledger .superpowers/sdd/2026-12-15-domande-doppie-piano/
progress.md: "in pausa") con executing-plans in sessione, niente subagenti, pausa alla fine del Task: documenti (§8.5
e §9 di valutazione-ricerca.md con le due misure senza e con regola, citazione di M04, E15-u e D05; README: stato
accesa/spenta; il comando delle estese è già corretto); se accesa, prova sul sistema vero (docker compose up --build
mcp_server e qualche domanda doppia a POST /chat); se spenta, decidiamo insieme il predefinito dell'interruttore.
Il prompt di divisione.py non si ritocca; i criteri non si cambiano. Servono accesi LM Studio (qwen2.5-7b-instruct-1m
e text-embedding-bge-m3), Qdrant e Docker: controlla. Alla fine: revisione finale del branch (tutti e due i piani)
e finishing.
Push e PR solo con il mio sì. Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

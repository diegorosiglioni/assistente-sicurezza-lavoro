# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-16**, cinquantesima sessione. Consegna ufficiale **16 dicembre 2026**, cioè
**oggi**. Pesare la semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni, dalla più recente.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.
- `retrieval/docs/documento-retrieval.md`: documento completo sulla mia parte (numeri con le fonti, reranker,
  problemi, scheda per la presentazione). **Non parla ancora delle domande doppie.**
- `retrieval/docs/valutazione-ricerca.md`: tutte le misure; §8.2 reranker, §8.3 riscrittura, §8.4 prova sulle
  domande doppie, **§8.5 divisione delle domande doppie (misura, prova sul sistema vero, decisione)**.

## Stato in breve

- **Su `origin/main` (`7a15a64`) c'è tutto il retrieval di prima** (PR #18, #19) più le PR #20–#23 del gruppo, che
  **non toccano** `retrieval/`, contratti, `mcp_server/`, Compose o `.env.example` (dopo `b36fdc7` su `main` solo
  documenti di `agent/`). Il `main` **locale** è ancora a `b36fdc7`.
- **Domande doppie: lavoro FINITO, da rivedere e unire.** Branch `retrieval/domande-doppie` (solo locale, da `main`
  `b36fdc7`, HEAD `804d32a` + commit dell'handoff). Due piani, **tutti i Task `complete`**:
  - piano vecchio `retrieval/docs/2026-12-15-domande-doppie-piano.md` (design
    `2026-12-15-domande-doppie-design.md`), ledger `.superpowers/sdd/2026-12-15-domande-doppie-piano/progress.md`;
  - piano della regola `retrieval/docs/2026-12-15-domande-doppie-regola-piano.md` (design
    `2026-12-15-domande-doppie-regola-design.md`), ledger `.superpowers/sdd/2026-12-15-domande-doppie-regola-piano/progress.md`.
- **Decisione di Diego (16/12): accesa**, confermata dopo la prova sul sistema vero; predefinito invariato
  (`RETRIEVAL_DIVIDI_DOMANDE` assente = accesa, `0` la spegne). Criterio passato (margine stretto sulle 30 estese:
  −0,031 contro 0,033). Sul sistema vero: 9 doppie, accesa due parti nei primi 3 in 9/9 (spenta 0/9); l'agente
  cerca in 6/9 e cita le due parti in 6/6. **Limite noto**: parte con un pronome (preposto: "se non li rispetta"
  → l'art. 56 sparisce, l'agente cita l'art. 14 c.15). Tutto nel §8.5 e nel README.
- **`mcp_server` sul PC di Diego gira già con il codice del branch** (ricostruito il 16/12 00:34): la divisione è
  accesa anche prima del merge. Dopo il merge, sulle altre macchine serve `docker compose up --build`.
- **Demo**: domande buone M08 ("Quali obblighi ha il datore di lavoro sulla segnaletica di sicurezza e come devono
  essere fatti i segnali con le mani per guidare le manovre?": accesa art. 163, 164, Allegato XXXII), M05
  (progettisti + macchine vendute), M03 (lavori sotto tensione + lavoro a distanza). Da evitare il preposto e M01
  (illuminazione: l'agente aggiunge un "art. 46" inventato). Parti usate: `docker compose logs mcp_server | grep "parti usate"`.
- Suite **588 passed, 5 skipped**.
- **Federica**: rapporto unito con la PR #20. Codice dell'agente congelato; **non scriverle** (decisione di Diego).
- **Accesi**: Docker (`app`, `agent`, `mcp_server`, `qdrant`), LM Studio con `qwen2.5-7b-instruct-1m` e
  `text-embedding-bge-m3`. Il container `prenotazioni_campi-db-1` non è di questo progetto: non toccarlo.

## Branch e PR

| Branch | Cosa contiene | Stato |
|---|---|---|
| **`retrieval/domande-doppie`** | divisione delle domande doppie con la regola, misure, §8.5 (fino a `804d32a`) | solo locale, **da rivedere e unire** |
| `retrieval/riscrittura-query` | unito con la PR #18 | locale e remoto, cancellabile |
| `retrieval/chiusura-valutazione`, `docs/readme-ingestion`, `app/mock-interfaccia` | uniti | locali, cancellabili |
| `prova/agente-locale` | worktree `../prova-agente` in detached HEAD su `788f1c0` | solo locale, da decidere (Diego) |
| `main` | tutto, PR #13–#23 unite | remoto `7a15a64`, locale `b36fdc7` |

Issue aperta: **#8** ("Retrieval: proposta sulla query di cerca_normativa", 13/12). Nessuna PR aperta.

## Cose da fare, in ordine

1. **Revisione finale del branch** (executing-plans, "Final Review"): **chiedere a Diego** se in sessione
   (self-review, più debole: Claude è l'autore) o con un subagente revisore a contesto nuovo. Pacchetto con
   `subagent-driven-development/scripts/review-package` sui **due** piani (`MERGE_BASE` = `git merge-base main HEAD`
   = `b36fdc7`), la sezione Review Focus del piano vecchio e le righe `Ruling:` dei **due** ledger. Critical e
   Important: una sola passata di correzioni con test RED→GREEN; Minor nel ledger come `Final: minor (deferred)`.
   Alla fine il messaggio con "Rulings I made" e "Deferred minors" (tutti e due i ledger).
2. **Proposta**: un paragrafo breve sulle domande doppie in `documento-retrieval.md` (numeri del §8.5, limite del
   pronome, domande per la demo). **Chiedere a Diego** prima di scriverlo.
3. **Finishing** (finishing-a-development-branch): prova di merge con `git merge-tree --write-tree origin/main
   retrieval/domande-doppie`; push e PR **solo con il sì di Diego**. Nella PR: la divisione è accesa dopo il merge
   (le `LLM_*` sono in `.env`), si spegne con `RETRIEVAL_DIVIDI_DOMANDE=0`.
4. Pulizia locale (Diego decide): worktree `../prova-agente`, branch uniti, cartelle `.superpowers/sdd/` dei piani
   chiusi (dopo la revisione finale anche le due delle domande doppie).
5. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Minori rimandati (aperti)

- **Domande doppie**: parte con un pronome non presa dalla regola (scritto nel §8.5, non corretto); mypy su
  `search.py` 14 errori (parametri `object` di `_cerca_normativa` controllati a runtime, tranne la riga 274).
- **Riscrittura** (spenta): `riscrivi` senza `max_tokens`: un modello che deraglia blocca la ricerca 60 s.
- **Valutazione**: `_commit()` scrive `-modificato` per la cartella non versionata `retrieval/lezioni/`; il client
  di `controlla_servizi` non viene chiuso.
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
- **Reranker**: `10**400` → `OverflowError` (Diego: non si corregge).
- **Stile**: 3 E741 in `test_parse_decreto.py:90, 94, 99`; funzioni di test senza type hint.
- **Parser**: 40 spazi prima della punteggiatura e 9 `...`; `COMMI_INCOLLATI` modificabile; "punto critico 1"
  testato solo sui titoli; rinvii a nota tra parentesi singole.

## Scoperte utili

- **Script di superpowers**: `<skills>` =
  `~/.claude/plugins/cache/anthropic-plugin-directory/superpowers/7.1.0-522986dabe61/skills`;
  `executing-plans/scripts/task-start` e `task-done`; revisione finale con
  `subagent-driven-development/scripts/review-package <piano assoluto> <MERGE_BASE> HEAD`; il revisore usa
  `requesting-code-review/code-reviewer.md`.
- **Prova dentro il container**: `docker compose exec -T mcp_server python - < script.py` (script nello scratchpad)
  esegue `cerca_normativa` con le variabili vere del container; per confrontare accesa e spenta basta
  `os.environ["RETRIEVAL_DIVIDI_DOMANDE"] = "0"` nello script (`divisione_attiva` la legge a ogni chiamata). Il log
  "parti usate" esce sull'output dell'exec, non in `docker compose logs`.
- **Agente da script**: `retrieval/valutazione/domande_doppie_agente.py <file.json> [domande...]` (porta 8002, ~50–65 s
  a domanda); con l'output rediretto su file non si vede niente fino alla fine (buffer di Python: `-u`).
- **Log dell'agente**: `docker compose logs agent --since 5m --no-color | grep "INFO agent:"` mostra per ogni
  richiesta le chiamate al modello, le tool call, le query sostituite e i ripieghi.
- **`POST /chat`**: `{"messaggi":[{"ruolo":"utente","contenuto":"..."}]}`, porta **8002**; la risposta ha
  `strumenti` con gli argomenti di ogni chiamata (`sezione` è il campo delle fonti di `/chat`; il risultato di
  `cerca_normativa` ha `fonte`, `articolo_rubrica`).
- **`query_reali` e misure dall'host**: variabili del retrieval su `127.0.0.1` (`QDRANT_URL`,
  `QDRANT_COLLECTION=dlgs81_2008`, `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`, `RETRIEVAL_K_PREDEFINITO=5`,
  `RETRIEVAL_SOGLIA_PUNTEGGIO=0.35`, `RERANK_BASE_URL` vuota), `PYTHONIOENCODING=utf-8`, per le doppie anche
  `LLM_BASE_URL=http://127.0.0.1:1234/v1` e `LLM_MODEL=qwen2.5-7b-instruct-1m`. Script delle misure:
  `.superpowers/sdd/2026-12-15-domande-doppie-*/misure.sh` (da salvare prima di cancellare le cartelle, se servono).
  Le misure non vanno lanciate in parallelo ad altre chiamate al 7B.
- **Prompt del 7B**: copia alla lettera un esempio-schema; senza "non inventare domande" divide anche le singole.
  `qwen2.5-7b-instruct-1m` con schema JSON può **deragliare** con un prompt lungo (§8.3.2).
- **Prima di usare una domanda "fuori dai casi"**: cercare in `casi.py` l'**argomento**, non solo il testo.
- **Con Federica (e il gruppo) si comunica via GitHub**: issue o commenti con menzione (`@federicacanton25`), con
  `gh` da Bash, solo dopo l'ok di Diego su testo e destinazione; testi lunghi con `--body-file` nello scratchpad.
- **Contratto §1**: `punteggio` "similarità 0..1, risultati ordinati dal più alto" (`docs/contratti.md:105`).
- **Lezioni del corso** in `retrieval/lezioni/` (non versionate). Lezione 8: riscrittura (slide 10), RRF (11),
  reranking (12–13), schema JSON e ripieghi (14), 4 configurazioni (25), soglie a due fasce (26).
- **Testo dei frammenti senza servizi**: `from retrieval.ingest.chunk import crea_frammenti, leggi_decreto,
  PERCORSO_PREDEFINITO` con `PYTHONPATH="$PWD"`.
- **Ingestion da capo**: `docker compose run --rm ingest --ricrea` (5–7 min); senza `--ricrea` salta (~2 s).
- **mypy e ruff senza toccare la `.venv`**: `uvx ruff check --isolated --no-cache --select F,E9,E7,E4 retrieval/`;
  `uvx mypy --python-executable <percorso ASSOLUTO>/.venv/Scripts/python.exe retrieval/`.
- **Prove di mutazione**: copia del file nello scratchpad, sostituzione esatta, test, ricopia (`cmp`). Con
  `subprocess`: `sys.executable` e `encoding="utf-8", errors="replace"`.
- **`env_file: .env`**: `mcp_server` e `agent` leggono tutto `.env` (le `LLM_*` arrivano a `cerca_normativa`).
- **Git Bash**: `MSYS_NO_PATHCONV=1` per `origin/main:percorso`; manca `bc`; prova di merge con
  `git merge-tree --write-tree origin/main <branch>`.
- **Normattiva**: `curl -sL -A "Mozilla/5.0" "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~artN"`.
  Molte richieste solo con l'ok di Diego.
- Una porta chiusa su `127.0.0.1` costa ~2,2–2,5 s. Compose usa `qdrant/qdrant:v1.20.3`. `llama-server` con
  `Start-Process` (PowerShell) resta acceso dopo la sessione.

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- **Skill superpowers in sessione**: subagenti solo se li chiede Diego; executing-plans con **pausa alla fine di
  ogni Task**; domande di verifica **tutte alla fine**.
- **Guardare i dati prima di scrivere codice**; test di regressione rompendo apposta; **contare** prima di dare un
  numero; con un modello locale, un confronto prima di concludere.
- **Mai commit su `main`**. **Push, PR, commenti, issue e messaggi solo con l'ok di Diego** ("sì, fai il push";
  "si continua" non basta).
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -q`. Script Python in un file `.py` con `newline="\n"`,
  **mai** in un heredoc.

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md.
Branch retrieval/domande-doppie (solo locale, da main b36fdc7), HEAD dopo 804d32a (+ commit dell'handoff).
Consegna oggi 16/12. Fai git fetch e dimmi in breve se ci sono novità su main (remoto era 7a15a64) o PR nuove.
Lavoro: le domande doppie sono FINITE (tutti i Task dei due piani complete, decisione: accesa, §8.5 di
valutazione-ricerca.md). Restano, in ordine:
1. revisione finale del branch sui due piani (retrieval/docs/2026-12-15-domande-doppie-piano.md e
   2026-12-15-domande-doppie-regola-piano.md, ledger in .superpowers/sdd/): chiedimi prima se la fai tu in sessione
   (self-review) o con un subagente revisore a contesto nuovo; Review Focus del piano vecchio e Ruling dei due
   ledger; Critical/Important con test RED->GREEN, Minor nel ledger.
2. chiedimi se aggiungere un paragrafo breve sulle domande doppie a retrieval/docs/documento-retrieval.md.
3. finishing-a-development-branch: prova di merge con origin/main, poi push e PR solo con il mio sì.
Controlla che siano accesi LM Studio (qwen2.5-7b-instruct-1m e text-embedding-bge-m3), Qdrant e Docker.
Push e PR solo con il mio sì. Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-15**, quarantesima sessione. Consegna ufficiale **16 dicembre 2026**, cioè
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
- **Lavoro nuovo: riscrittura della query** (lezione 8, slide 10–14 e 25), **esperimento spento per predefinito**
  (decisione di Diego). Perché: molte domande non trovano il frammento per le **parole diverse** (D09, E05-u,
  E17-u fuori dai 50 candidati, che il reranker non può recuperare); la "forma agente" scritta a mano (§3.1) aveva
  portato i primi 5 da 8 a 10 su 12 e l'MRR da 0,448 a 0,688, ma D03 dal 1° al 17°.
- **Branch `retrieval/riscrittura-query`**, solo locale, da `main` `49cf6b4`: design e piano committati, **nessun
  codice ancora**. Suite **429 passed, 5 skipped**.
  - Design: `retrieval/docs/2026-12-15-riscrittura-query-design.md`
  - Piano: `retrieval/docs/2026-12-15-riscrittura-query-piano.md` (5 Task)
- **In attesa**: che Diego approvi il piano; poi executing-plans dal **Task 1**.
- **Tutto spento**. Restano accesi il server di LM Studio e Docker Desktop.

### Le scelte del design in una riga ciascuna

- dentro `cerca_normativa` (l'agente sostituisce la query del modello con la domanda dell'utente, `agent/grafo.py:262`);
- domanda originale + 1–3 query riscritte dal modello di LM Studio (schema JSON), fusione **RRF** (costante 60);
- accesa solo con `RISCRITTURA_BASE_URL` **e** `RISCRITTURA_MODEL` (non in `.env.example` né nel Compose);
- soglia 0,35 sul coseno di ogni lista prima della fusione; `punteggio` = RRF normalizzato (n. liste / 61), perché
  il contratto vuole i risultati ordinati dal punteggio più alto (come il voto del reranker);
- ripiego sulla sola domanda (avviso nel log) in `cerca_normativa`; nella misura un ripiego **ferma tutto**;
- prompt **senza esempi presi dai casi di prova**;
- misura: `valuta --etichetta base/riscrittura` sui 31 casi fissi e `query_reali --da-file ... --casi estesi
  --etichetta riscrittura` sulle 30 estese (l'agente non serve); criterio del reranker (≥ 2 casi in più nei primi 5
  e MRR oltre il valore di un caso, su tutte e due le misure, tempo accettabile). **Decide Diego.**

## Branch e PR

| Branch | Cosa contiene | Stato |
|---|---|---|
| **`retrieval/riscrittura-query`** | design + piano della riscrittura (`3bd0836`, `ffff0c1`) + handoff | solo locale |
| `retrieval/chiusura-valutazione` | unito con la PR #14 | locale, cancellabile |
| `prova/agente-locale` | worktree `../prova-agente` in detached HEAD su `788f1c0` | solo locale, da cancellare (Diego) |
| `main` | tutto, PR #13–#17 unite | `49cf6b4` |

Issue aperta: **#8** ("Retrieval: proposta sulla query di cerca_normativa", 13/12).

## Cose da fare, in ordine

1. **Approvazione del piano** della riscrittura (Diego), poi **Task 1** (`retrieval/riscrittura.py` + test), con
   pausa a fine di ogni Task.
2. Task 2 (`cerca_normativa`: `_cerca_piu`, `_fondi_rrf`, `_query_riscritte`), Task 3 (etichetta `riscrittura` in
   `valuta.py`), Task 4 (misura: accendere `docker compose up -d qdrant`, `lms load text-embedding-bge-m3
   --context-length 2048`, `lms load qwen2.5-7b-instruct-1m --context-length 8192 --identifier
   qwen2.5-7b-instruct-1m -y`; **prima** mostrare a Diego le query riscritte di D09-u, E05-u, D03-u), Task 5
   (§8.3 di `valutazione-ricerca.md`, decisione di Diego, README, revisione, PR con il suo sì).
3. **Rapporto di valutazione** `docs/rapporto_valutazione.md`: è ancora lo scheletro (una sola riga del retrieval,
   il carrello). Mettere i limiti del retrieval da `valutazione-ricerca.md` §9 (file condiviso, PR). Requisito 62.
4. **Messaggio a Federica** (testo da mostrare prima a Diego; **non risulta mandato**): 16 domande su 30 senza
   ricerca, `k=3` in 12 chiamate su 14 (E25-u perso), "non cita" (E02-u, E16-u), D07 senza ricerca. Se la
   riscrittura viene accesa: le due variabili nel servizio `mcp_server`.
5. **Decisione aperta**: spuntare le righe 13, 24, 25, 31 e 60 di `docs/requisiti.md` (file condiviso).
6. Worktree di prova e branch locali uniti: tenerli o toglierli (Diego).
7. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Minori rimandati (aperti)

- **Query reali** (`query_reali.py`): percorso assoluto nell'intestazione (`raccolta`); `type: ignore` non valido
  (`_filtri_validi`); Ctrl+C perde le domande; `--da-file` accetta duplicati e lista vuota, non passa l'intestazione
  e ignora `--agente`; le chiamate in "errore" contano; percorsi non testati, `NaN` in `secondi`, "None: None", spazi
  grezzi nei filtri; "entro il k" e la tabella per passo ignorano la soglia 0,35 (scritto nel file).
- **Ricerca**: soglia confrontata sul punteggio arrotondato (`_cerca`); client Qdrant mai chiuso (`_crea_client`);
  la query restituita anche se non è serializzabile; posizione di `_soglia()`.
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
- **Skill superpowers in sessione**: subagenti solo se li chiede Diego; executing-plans con **pausa alla fine di
  ogni Task**; domande di verifica **tutte alla fine**.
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
Stiamo facendo la riscrittura della query (lezione 8) come esperimento spento per predefinito: leggi il design
retrieval/docs/2026-12-15-riscrittura-query-design.md e il piano retrieval/docs/2026-12-15-riscrittura-query-piano.md.
Il piano non è ancora stato approvato: riassumimelo in breve (5 Task, scelte di Claude, punteggio RRF normalizzato
per rispettare l'ordine del contratto) e aspetta il mio ok. Poi executing-plans in sessione dal Task 1, con test
prima del codice e pausa alla fine di ogni Task. Nel Task 4, prima delle misure, mostrami le query riscritte per
D09-u, E05-u e D03-u. La decisione se accenderla la prendo io, con il criterio del reranker.
Dopo: rapporto di valutazione (limiti del retrieval), messaggio a Federica (mostrami il testo prima).
Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

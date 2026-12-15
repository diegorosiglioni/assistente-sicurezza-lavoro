# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-15**, quarantatreesima sessione. Consegna ufficiale **16 dicembre 2026**, cioè
**domani**. Pesare la semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni, dalla più recente.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.
- `retrieval/docs/documento-retrieval.md`: documento completo sulla mia parte (numeri con le fonti, reranker,
  problemi, scheda per la presentazione).
- `retrieval/docs/valutazione-ricerca.md`: tutte le misure; §8.1.1 valutazione estesa, §8.2 decisione sul reranker,
  **§8.3 riscrittura della query** (numeri, diagnosi, decisione, cosa servirebbe per riprovarla).

## Stato in breve

- **Su `main` (`49cf6b4`) c'è tutto**: retrieval e compito 8 chiuso (PR #14, reranker **spento**), README radice
  "Ingestion" (PR #15), agente di Federica (PR #13), avvertenza fissa nell'interfaccia (PR #16, #17).
- **Riscrittura della query**: piano eseguito, misurata e **SPENTA** (decisione di Diego), **revisione finale fatta**
  da un subagente: Ready to merge = Yes, 0 Critical, 0 Important, percorso spento equivalente a `main`. Minor 1–3
  corretti (`6c37a5c`), Minor 4–5 e "Declined to judge" decisi nel ledger. **Manca solo finishing + PR.**
  - Piano: `retrieval/docs/2026-12-15-riscrittura-query-piano.md`; design: `...-riscrittura-query-design.md`
  - Ledger: `.superpowers/sdd/2026-12-15-riscrittura-query-piano/progress.md` (da cancellare a PR aperta)
- Suite **486 passed, 5 skipped**.
- **Domande doppie** (prova del 15/12, numeri in `sessioni.md`, 43ª sessione): con una domanda doppia l'agente
  spesso **non cerca** (2 su 3) e mette filtri `titolo` sbagliati; `cerca_normativa` con la domanda intera copre
  tutte e due le parti in 1 caso su 3. Il lavoro "due ricerche" si fa **in un'altra chat** (prompt in fondo).
- **Accesi**: tutto il sistema in Docker (`app`, `agent`, `mcp_server`, `qdrant`) e in LM Studio
  `qwen2.5-7b-instruct-1m` e `text-embedding-bge-m3` (Diego: lasciarli accesi). Il container
  `prenotazioni_campi-db-1` non è di questo progetto: non toccarlo.

## Branch e PR

| Branch | Cosa contiene | Stato |
|---|---|---|
| **`retrieval/riscrittura-query`** | riscrittura (spenta), misure, §8.3, revisione e correzioni (`6c37a5c`), handoff | solo locale, **pronto per la PR** |
| `retrieval/chiusura-valutazione` | unito con la PR #14 | locale, cancellabile |
| `prova/agente-locale` | worktree `../prova-agente` in detached HEAD su `788f1c0` | solo locale, da cancellare (Diego) |
| `main` | tutto, PR #13–#17 unite | `49cf6b4` (il `main` locale `b7352f8` è indietro: `git pull` se serve) |

Issue aperta: **#8** ("Retrieval: proposta sulla query di cerca_normativa", 13/12).

## Cose da fare, in ordine

1. **Finishing di `retrieval/riscrittura-query`** (finishing-a-development-branch): **push e PR verso `main` solo
   con il sì di Diego**. Nella PR scrivere chiaramente che con le variabili `RISCRITTURA_*` assenti
   `cerca_normativa` è identica a `main` (nessuna variabile nuova nel Compose, contratto invariato). Poi cancellare
   `.superpowers/sdd/2026-12-15-riscrittura-query-piano/`.
2. **Prova delle domande doppie**: chiedere a Diego se salvarla nel repository (`retrieval/valutazione/risultati/`
   e un paragrafo in `valutazione-ricerca.md`) o lasciarla nello scratchpad. Gli script stanno in
   `C:\Users\diegorosiglioni\AppData\Local\Temp\claude\s\598737650478\scratchpad\` (`domande_doppie.py`,
   `ricerca_doppie.py`, `domande_doppie.json`, `confronto.json`) e possono sparire: i numeri sono in `sessioni.md`.
3. **Rapporto di valutazione** `docs/rapporto_valutazione.md`: è ancora lo scheletro (una sola riga del retrieval,
   il carrello). Mettere i limiti del retrieval da `valutazione-ricerca.md` §9, più il **limite delle domande
   doppie** (1 su 3 coperta con una query) come sviluppo futuro (file condiviso, PR). Requisito 62.
4. **Messaggio a Federica** (testo da mostrare prima a Diego; **non mandato**): 16 domande su 30 senza ricerca,
   `k=3` in 12 chiamate su 14 (E25-u perso), "non cita" (E02-u, E16-u), D07 senza ricerca; **nuovo**: con le
   domande doppie il modello non cerca e cita a memoria (il ripiego non scatta se ci sono citazioni), alla
   correzione scrive "cerca_normativa" nel testo, filtri `titolo` sbagliati ("III", "X"), `registro_formazione`
   con un dipendente inventato ("D007"). Proposte (decide lei): cercare sempre prima di rispondere, togliere i filtri
   non nominati dall'utente. Riscrittura spenta: nessuna variabile da aggiungere a `mcp_server`.
5. **Decisione aperta**: spuntare le righe 13, 24, 25, 31 e 60 di `docs/requisiti.md` (file condiviso).
6. Worktree di prova e branch locali uniti: tenerli o toglierli (Diego).
7. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Minori rimandati (aperti)

- **Riscrittura**: mypy su `search.py` 9 errori (erano 7), tutti dai parametri `object` di
  `_cerca_normativa` controllati a runtime; si toglierebbero con un restringimento del tipo dopo i controlli.
  `riscrivi` senza `max_tokens`: un modello che deraglia blocca la ricerca 60 s prima del ripiego, più del
  `tempo_residuo()` dell'agente (`agent/grafo.py:395`) (spenta: non tocca la demo).
- **Valutazione**: `_commit()` scrive `-modificato` per la cartella non versionata `retrieval/lezioni/`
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
  numero; con un modello locale, un confronto (metà contro domanda intera, ripetizioni) prima di concludere.
- **Mai commit su `main`**. **Push, PR, commenti, issue e messaggi solo con l'ok di Diego** ("sì, fai il push";
  "si continua" non basta).
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -q`. Script Python in un file `.py` con `newline="\n"`,
  **mai** in un heredoc.
- **Due chat in parallelo** (questa e quella delle domande doppie): l'HANDOFF è uno solo, chiuderle una alla volta
  con `/chiudi-sessione` e rileggere l'HANDOFF prima di riscriverlo.

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md.
Branch retrieval/riscrittura-query (solo locale, da main 49cf6b4), HEAD con le correzioni della revisione 6c37a5c.
Consegna 16/12. Fai git fetch e dimmi in breve se ci sono novità su main.
La riscrittura della query è eseguita, misurata, SPENTA e revisionata (subagente: Ready to merge = Yes, Minor 1-3
corretti, ledger .superpowers/sdd/2026-12-15-riscrittura-query-piano/progress.md). Non rifare niente.
1. finishing-a-development-branch: mostrami il testo della PR (deve dire che con le variabili RISCRITTURA_* assenti
   cerca_normativa è identica a main); push e PR solo con il mio sì.
2. Chiedimi se salvare nel repository la prova delle domande doppie del 15/12 (numeri in sessioni.md, 43ª sessione).
3. Rapporto di valutazione (limiti del retrieval, anche le domande doppie come sviluppo futuro).
4. Messaggio a Federica (mostrami il testo prima), con le osservazioni nuove sull'agente.
Il lavoro "due ricerche per una domanda doppia" si fa in un'altra chat (prompt nell'HANDOFF): qui non toccarlo.
I servizi sono accesi: chiedimi se spegnerli. Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

## Prompt per la chat delle domande doppie (lavoro separato, da incollare in una chat nuova, non `/riprendi`)

```text
Lavoro nuovo sulla mia parte (Documenti e retrieval): due ricerche quando una domanda ne contiene due.
Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md (solo per il contesto: il suo "Prompt per ripartire" NON
va eseguito in questa chat). Consegna 16/12: è uno sviluppo che faccio solo se la misura dice che migliora.

Da dove parto: il branch retrieval/riscrittura-query (commit 6c37a5c, 486 passed, 5 skipped) contiene
retrieval/riscrittura.py e _cerca_piu in search.py, che questo lavoro riusa; non è ancora su main. Chiedimi se
partire da lì con un branch nuovo (retrieval/domande-doppie) o aspettare che la sua PR sia unita.

Cosa ho visto il 15/12: retrieval/docs/sessioni.md, 43ª sessione, "Prova sulle domande doppie" (script nello
scratchpad della chat precedente, C:\Users\diegorosiglioni\AppData\Local\Temp\claude\s\598737650478\scratchpad\,
domande_doppie.py e ricerca_doppie.py: rifalli se non ci sono più). In breve: la domanda doppia intera copre le
due parti in 1 caso su 3, le metà da sole vanno bene; nei nostri casi (casi.py) le domande doppie sono 4 e in tutte
la seconda parte dipende dalla prima, quindi il taglio sui "?" non basta; l'agente (non è mio, resta questo)
spesso non chiama cerca_normativa, e quando lo fa la query è la domanda intera dell'utente.

Idee di partenza (da discutere nel brainstorming, NON decise): la domanda intera si cerca sempre e le parti si
aggiungono; parti scritte dal modello solo se la domanda è davvero doppia (tetto ai token, ripiego sulla domanda
intera); fusione a turno invece della RRF, così punteggio resta un coseno e il contratto §1 non cambia; spenta o
accesa per predefinito da decidere. Perché la riscrittura è stata spenta: §8.3 di valutazione-ricerca.md.

Come lavoriamo: superpowers in sessione (niente subagenti se non li chiedo): brainstorming prima di ogni scelta,
writing-plans, executing-plans con pausa alla fine di ogni Task, TDD, misura con il criterio fissato PRIMA
(casi fissi, 30 estesi e un insieme di domande doppie con l'articolo atteso per ogni parte, misura "copertura").
Spiegami prima cosa e perché, con le alternative scartate. Push e PR solo con il mio sì esplicito.
Le domande di verifica tutte alla fine del progetto.
```

# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-15**, trentanovesima sessione. Consegna ufficiale **16 dicembre 2026**, cioè
**domani**. Pesare la semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni, dalla più recente.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.
- `retrieval/docs/documento-retrieval.md` (`11919be`): documento completo sulla mia parte e sulla validazione del
  14–15/12 (numeri con le fonti, reranker §6, problemi §8, cose da fare §10, scheda per la presentazione §12).

## Stato in breve

- **Su `main` (`09e0251`) c'è tutto il retrieval**, più la PR #7 di Gabriele (unita il 14/12). Soglia **0,35
  definitiva**.
- **Branch di lavoro**: **`retrieval/chiusura-valutazione`**, solo locale, merge con `origin/main` pulito.
- **Piano in esecuzione**: `retrieval/docs/2026-12-15-valutazione-estesa-piano.md` (design accanto), executing-plans
  in sessione. **Task 1–3 completi**, ledger in `.superpowers/sdd/2026-12-15-valutazione-estesa-piano/progress.md`:
  - 30 domande nuove `E01-u`…`E30-u` in `casi.py` (`CASI_ESTESI`), attesi approvati da Diego;
  - `query_reali --casi estesi`, attesa 300 s, fonti salvate, tabella "Dove si ferma ogni domanda".
  - Suite **429 passed, 5 skipped**.
- **Da fare: Task 4** (misura vera con l'agente, base e reranker) e **Task 5** (lettura dei risultati).
- **Perché**: con 12 casi un caso vale ~0,08 di MRR. Sui 12 casi la ricerca (domanda dell'utente, k=5) trova
  l'atteso in 8/12 base e 10/12 con il reranker; con l'agente vero 7/12 entro il k. Delle perdite, la maggior parte è
  dell'agente (D06, D07, D11 senza ricerca, D10 con k=3, D05 cita altro), D09 è della ricerca (parole diverse), D06
  è un limite del decreto (le ore del carrello non ci sono).
- **Decisione sul reranker: aspetta i numeri del Task 4** (Diego). Proposta di Claude, non confermata: applicare il
  criterio (≥ 2 casi in più e MRR oltre il valore di un caso) **sulla ricerca**, non sull'agente.
- **Tutto spento**. Restano accesi il server di LM Studio e Docker Desktop.

### Worktree di prova (serve al Task 4)

- `../prova-agente` è in **detached HEAD su `788f1c0`** (`origin/agent/integrazione`, PR #13). Il branch locale
  `prova/agente-locale` (`5f884ea`) è invariato.
- `.env` del worktree: `QDRANT_URL=http://host.docker.internal:6333`, `LLM_MODEL=qwen2.5-7b-instruct-1m`,
  `AGENT_SCADENZA_SECONDI=240`.
- Per riaccendere (Task 4, Passo 1):
  1. `docker compose up -d qdrant`; `lms load text-embedding-bge-m3 --context-length 2048`;
     `lms load qwen2.5-7b-instruct-1m --context-length 8192 --identifier qwen2.5-7b-instruct-1m -y`;
  2. `llama-server` del reranker con `Start-Process` (PowerShell), porta 8081;
  3. `cd ../prova-agente && docker compose -p prova-agente up -d --build --no-deps mcp_server agent`;
  4. `GET http://127.0.0.1:8002/health` → `{"stato":"ok"}`.
- Per spegnere: `docker compose -p prova-agente down` (**senza `-v`**), `lms unload --all`, chiudere `llama-server`,
  `docker compose stop qdrant`.
- Per toglierlo, **solo se Diego lo decide**: `git worktree remove ../prova-agente` e
  `git branch -D prova/agente-locale`.

## Branch e PR

| Branch | Cosa contiene | Stato |
|---|---|---|
| **`retrieval/chiusura-valutazione`** | da `main` `c88dde4`: fase 4 e README, query reali del 13/12, documento, valutazione estesa (Task 1–3) + handoff | solo locale |
| `prova/agente-locale` | worktree `../prova-agente`, ora in detached HEAD | solo locale, da cancellare (Diego) |
| `main` | tutto il retrieval + PR #7 | `09e0251` |

Altri: Federica `agent/integrazione` (PR **#13** aperta, `788f1c0`, commento di Diego del 14/12 senza risposta).

## Cose da fare, in ordine

1. `git fetch`: novità della PR #13, eventuali merge su `main`.
2. **Task 4 del piano**: accendere (sopra), poi
   - `query_reali --nome estesi --casi estesi --etichetta base` con `RERANK_BASE_URL=""` (~30 × 45 s);
   - `... --etichetta reranker --da-file retrieval/valutazione/risultati/2026-12-15-query-reali-estesi.json` con
     `RERANK_BASE_URL=http://127.0.0.1:8081/v1` (se la data è cambiata, il nome del JSON ha la data del giorno);
   - controllare a mano 3 casi, contare i totali, spegnere, commit dei risultati.
3. **Task 5**: sezione nuova in `valutazione-ricerca.md` (tabella per passo, base contro reranker, un caso = 1/30 ≈
   0,033), da mostrare a Diego; poi **decisione sul reranker** (Diego).
4. **Fine del compito 8**:
   - `valutazione-ricerca.md` §8.1 (13/12, 15/12 notte, valutazione estesa, avvertenze del documento §5.4) e §8.2
     (decisione e criterio);
   - README di `retrieval/`: caselle della fase 4 e del compito 8 (righe ~560-573), "fino a 150 s" (`:508`), comando
     di `query_reali` con le variabili su `127.0.0.1` e `--casi`;
   - problemi piccoli ancora aperti del documento §8: 5 (soglia sul coseno grezzo) e 7 (chiusura del client Qdrant)
     — decidere se nella stessa PR (3 e 6 sono stati risolti nel Task 2 e 3);
   - requesting-code-review (revisione finale del piano), finishing-a-development-branch, **PR verso `main`** (ok di
     Diego).
5. **README radice, "Ingestion dei documenti"** (righe 92-98): fonte, vigenza 2026-11-30, ultima modifica 2026-04-07,
   `docker compose run --rm ingest [--ricrea]`. File condiviso: PR a parte, ok di Diego. Requisiti 23 e 61.
6. **Rapporto di valutazione** `docs/rapporto_valutazione.md`: limiti del retrieval da `valutazione-ricerca.md` §9
   (file condiviso, PR). Requisito 62.
7. **Messaggio a Federica** (testo da mostrare prima a Diego): D07 cita "articolo IV, comma 1" senza ricerca e con
   `fonti` vuote; D06 e D11 con dipendenti inventati e nessuna ricerca; D09 con gli articoli sull'amianto; `k=3`
   (D10). Aggiungere quello che emerge dal Task 4 (passi "agente non cerca", "k troppo piccolo", "non cita").
8. **Decisione aperta**: spuntare le righe 13, 24, 25, 31 e 60 di `docs/requisiti.md` (file condiviso).
9. Worktree di prova: tenerlo o toglierlo (Diego).
10. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Minori rimandati (aperti)

- **Query reali** (`query_reali.py`):
  - percorso assoluto nell'intestazione del `.md` (`raccolta`);
  - `type: ignore` non valido (`_filtri_validi`);
  - Ctrl+C perde le domande;
  - `--da-file` accetta duplicati e lista vuota, non passa l'intestazione e ignora `--agente`;
  - le chiamate in "errore" contano;
  - percorsi non testati, `NaN` in `secondi`, "None: None", spazi grezzi nei filtri;
  - "entro il k" e la tabella per passo ignorano la soglia 0,35 (scritto nel file).
- **Ricerca**: soglia confrontata sul punteggio arrotondato (`search.py:245, 338`); client Qdrant mai chiuso
  (`search.py:224`); la query restituita anche se non è serializzabile; posizione di `_soglia()`.
- **Indicizzazione**: `index.py` cancella la collezione prima di provare l'embedding; in `index.py:234-241`
  `ValueError`/`RuntimeError` escono come traceback; `embedding.py` non vede gli indici ripetuti; un
  `EMBEDDING_MODEL` sbagliato non viene segnalato.
- **Compito 7**: `QDRANT_URL` senza `http://` → 30 s; traceback di `KeyboardInterrupt` (lasciato).
- **Metadati**: `conftest.py:105` senza `strip()`; `collection_exists` + `get_collection` unibili.
- **Valutazione**: il client di `controlla_servizi` non viene chiuso.
- **Reranker**: `10**400` → `OverflowError` (Diego: non si corregge).
- **Stile**: 3 E741 in `test_parse_decreto.py:90, 94, 99`; funzioni di test senza type hint.
- **Parser**: 40 spazi prima della punteggiatura e 9 `...`; `COMMI_INCOLLATI` modificabile; "punto critico 1"
  testato solo sui titoli; rinvii a nota tra parentesi singole.

## Scoperte utili

- **Con Federica (e il gruppo) si comunica via GitHub**: issue o commenti con menzione (`@federicacanton25`), con
  `gh` da Bash, solo dopo l'ok di Diego su testo e destinazione; testi lunghi con `--body-file` nello scratchpad.
- **`query_reali`**:
  - variabili del retrieval su `127.0.0.1` (`QDRANT_URL`, `QDRANT_COLLECTION`, `EMBEDDING_BASE_URL`,
    `EMBEDDING_MODEL`, `RETRIEVAL_K_PREDEFINITO=5`, `RETRIEVAL_SOGLIA_PUNTEGGIO=0.35`, `RERANK_BASE_URL` vuota o
    `http://127.0.0.1:8081/v1`) e `PYTHONIOENCODING=utf-8`; senza variabili esce con codice 1;
  - `--casi estesi` per le 30 domande nuove; il nome della misura (`--nome`) si può usare una volta al giorno.
- **Fonti di `/chat`**: il campo `sezione` è "art. 17, comma 1, lettera a)" o "Allegato IV" (`id_da_fonte`).
- **`POST /chat`**: `{"messaggi":[{"ruolo":"utente","contenuto":"..."}]}`; `GET /health` → `{"stato":"ok"}`, porta
  **8002**.
- **Testo dei frammenti senza servizi**: `from retrieval.ingest.chunk import crea_frammenti, leggi_decreto,
  PERCORSO_PREDEFINITO` con `PYTHONPATH="$PWD"`; utile per fissare gli attesi.
- **Agente nuovo**: nei log "query del modello ... sostituita con ..."; la ricerca forzata scatta solo con parole di
  normativa nella domanda.
- **Modello di Federica**: già scaricato (`lms get "https://huggingface.co/lmstudio-community/Qwen2.5-7B-Instruct-1M-GGUF@Q4_K_M" --gguf -y`);
  `lms load text-embedding-bge-m3` dice "2 models match" ma carica bge-m3.
- **Ingestion da capo**: `docker compose run --rm ingest --ricrea` (5–7 min); senza `--ricrea` salta (~2 s).
- **mypy e ruff senza toccare la `.venv`**: `uvx ruff check --isolated --no-cache --select F,E9,E7,E4 retrieval/`;
  `uvx mypy --python-executable <percorso ASSOLUTO>/.venv/Scripts/python.exe retrieval/`.
- **Prove di mutazione** (rompere apposta e ripristinare): copia del file nello scratchpad, `sed -i`, test, ricopia.
- **`llama-server`**: con `Start-Process` (PowerShell) resta acceso dopo la sessione; dal background di Bash no.
- Una porta chiusa su `127.0.0.1` costa ~2,2–2,5 s (Windows ritenta). Compose usa `qdrant/qdrant:v1.20.3`.
- **Punteggi grezzi**: `cerca_normativa` con `RETRIEVAL_SOGLIA_PUNTEGGIO=0` e `RERANK_BASE_URL=""`.
- **Git Bash**: `MSYS_NO_PATHCONV=1` per `origin/main:percorso`; manca `bc`; prova di merge con
  `git merge-tree --write-tree origin/main <branch>`.
- **PR a pila**: GitHub sposta la base solo se il branch sotto viene cancellato.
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
Branch retrieval/chiusura-valutazione (solo locale). Consegna 16/12.
Fai git fetch e dimmi in breve le novità della PR #13 di Federica e di main.
Stiamo eseguendo il piano retrieval/docs/2026-12-15-valutazione-estesa-piano.md (design accanto) con
executing-plans in sessione: Task 1-3 completi (30 domande nuove E01-u...E30-u con gli attesi approvati,
query_reali --casi estesi, fonti salvate e tabella "Dove si ferma ogni domanda"; suite 429 passed, 5 skipped).
Leggi il ledger .superpowers/sdd/2026-12-15-valutazione-estesa-piano/progress.md e riparti dal Task 4: accendi
Qdrant, bge-m3, qwen2.5-7b-instruct-1m, llama-server del reranker e l'agente nel worktree ../prova-agente
(comandi nell'HANDOFF), fai la raccolta e la misura base, poi la misura reranker con --da-file, controlla a mano
3 casi, spegni tutto e fai il commit dei risultati. Pausa a fine Task con il riepilogo.
Poi Task 5 (lettura in valutazione-ricerca.md, da mostrarmi) e la decisione sul reranker (decido io).
Dopo: chiusura del compito 8 (§8.1, §8.2, README di retrieval/, revisione, PR verso main con il mio ok),
README radice "Ingestion", limiti nel rapporto di valutazione, messaggio a Federica (mostrami il testo prima).
Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

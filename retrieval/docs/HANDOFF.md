# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-15** (notte), trentottesima sessione (validazione notturna, senza Diego). Consegna
ufficiale **16 dicembre 2026**, cioè domani. Pesare la semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni, dalla più recente.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.
- **`retrieval/docs/documento-retrieval.md`** (commit `11919be`): il documento completo sulla mia parte e sulla
  validazione di stanotte, **da leggere per primo**. Contiene i numeri con le fonti, la decisione sul reranker
  (§6), i problemi trovati (§8), le cose da fare (§10) e la scheda per la presentazione (§12).

## Stato in breve

- **Su `main` (`c88dde4`) c'è tutto il retrieval**. Soglia **0,35 definitiva**, versioni fissate.
- **Branch di lavoro**: **`retrieval/chiusura-valutazione`**, solo locale. Contiene il commento della fase 4 e il
  README (`57fe382`), le query reali del 13/12 (`9259c2b`) e il documento (`11919be`).
- **Validazione di stanotte** (codice invariato):
  - suite **377 passed, 5 skipped** senza servizi, **382 passed** con i servizi;
  - ingestion da capo in **5 min 36 s**, 2.322 punti;
  - contratto §1: 37 punti su 39 rispettati, 2 non verificabili, 0 violati;
  - valutazione rifatta: identica all'11/12.
- **Agente nuovo di Federica**: PR **#13**, `agent/integrazione` a `788f1c0`. Dal commit `5bbe91c` passa la domanda
  dell'utente. Misura di stanotte, 12 casi:
  - atteso entro il k: **7/12 base, 8/12 con il reranker**;
  - MRR **0,433 → 0,486** (rumore ~0,08);
  - D06, D07 e D11 senza ricerca.
  - La misura del 13/12 (MRR 0,234 → 0,304) descrive un comportamento che non esiste più.
- **Decisione sul reranker: da prendere (Diego).** Criterio proposto, non confermato: acceso solo con almeno 2 casi
  in più su 12 e MRR oltre +0,08. Sull'agente vero direbbe "spento"; sulla forma utente "acceso". Dettagli nel
  documento, §6.
- **Le uscite di stanotte non sono nella repo**. Stanno in
  `C:\Users\diegorosiglioni\AppData\Local\Temp\claude\s\860454097346\scratchpad\{A,B,C}\` (rapporti
  `rapporto-A.md`, `rapporto-B.md`, `rapporto-C.md`) e possono sparire con una pulizia di Windows.
  - Se servono come risultati versionati, la raccolta di C (`C\raccolta-query-reali.json`) si può copiare in
    `valutazione/risultati/` e rimisurare con `query_reali --da-file`.
- **Tutto spento**: Qdrant fermato, nessun modello caricato in LM Studio, `llama-server` chiuso, container
  `prova-agente-*` tolti senza `-v`. Restano accesi il server di LM Studio e Docker Desktop, che erano già accesi.

### Worktree di prova

- `../prova-agente` è in **detached HEAD su `788f1c0`** (`origin/agent/integrazione`). Il branch locale
  `prova/agente-locale` (`5f884ea`) è invariato.
- Il `.env` del worktree ha `QDRANT_URL=http://host.docker.internal:6333`, `LLM_MODEL=qwen2.5-7b-instruct-1m` e
  `AGENT_SCADENZA_SECONDI=240`.
- Per riaccendere l'agente:
  1. Qdrant, poi `lms load qwen2.5-7b-instruct-1m --context-length 8192 --identifier qwen2.5-7b-instruct-1m -y`
     e bge-m3;
  2. `cd ../prova-agente && docker compose -p prova-agente up -d --build --no-deps mcp_server agent`;
  3. controllare `GET http://127.0.0.1:8002/health`.
- Per toglierlo, **solo se Diego lo decide**: `git worktree remove ../prova-agente` e
  `git branch -D prova/agente-locale` (branch solo locale, mai pubblicato).

## Branch

| Branch | Cosa contiene | Stato |
|---|---|---|
| **`retrieval/chiusura-valutazione`** | da `main` `c88dde4`: `57fe382`, `9259c2b`, `11919be` + gli handoff | solo locale |
| `prova/agente-locale` | worktree `../prova-agente`, ora in detached HEAD | solo locale, da cancellare (Diego) |
| `main` | tutto il retrieval | `c88dde4` |

Branch degli altri: Federica `agent/integrazione` (PR #13, `788f1c0`); Gabriele `app/mock-interfaccia` (PR #7).

## Cose da fare, in ordine

1. `git fetch`: novità della PR #13 e della PR #7, eventuali merge su `main`.
2. **Diego legge `documento-retrieval.md`**, conferma o cambia il criterio e **decide sul reranker** (§6).
3. **Fine del compito 8** (le proposte sono nel documento, §8 e §10):
   - riempire `valutazione-ricerca.md` §8.1, con il 13/12 e stanotte, più le due avvertenze del documento §5.4, e
     §8.2 con la decisione e il criterio;
   - README di `retrieval/`: casella della fase 4 e del compito 8 (righe 560-573), "fino a 150 s" (`:508`),
     comando di `query_reali` con le variabili su `127.0.0.1`;
   - decidere se correggere nella stessa PR i problemi piccoli 3, 5, 6 e 7 del documento §8: `ATTESA_AGENTE` a
     300 s, soglia sul coseno grezzo, riga "entro il k", chiusura del client Qdrant;
   - poi requesting-code-review, finishing-a-development-branch e **PR verso `main`** (con l'ok di Diego).
4. **README radice, sezione "Ingestion dei documenti"** (righe 92-98, "Da completare (Diego)"):
   - contenuto: fonte, vigenza 2026-11-30, ultima modifica 2026-04-07, `docker compose run --rm ingest
     [--ricrea]`;
   - file condiviso: PR a parte, con l'ok di Diego. Ne dipendono i requisiti 23 e 61.
5. **Rapporto di valutazione** `docs/rapporto_valutazione.md`: righe dei limiti del retrieval da
   `valutazione-ricerca.md` §9 (file condiviso, PR). Requisito 62.
6. **Messaggio a Federica** (testo da mostrare prima a Diego):
   - D07 cita "articolo IV, comma 1" senza ricerca e con `fonti` vuote;
   - D06 e D11 con dipendenti inventati e nessuna ricerca;
   - D09 con gli articoli sull'amianto.
   - Prima controllare il commento di Diego sulla PR #13.
7. **Decisione aperta**: spuntare le righe 13, 24, 25, 31 e 60 di `docs/requisiti.md` (file condiviso).
8. Worktree di prova: tenerlo o toglierlo (Diego).
9. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Minori rimandati (aperti)

- **Query reali** (`query_reali.py`):
  - `ATTESA_AGENTE` 180 s contro i 240 s dell'agente (media, documento §8.3);
  - il riepilogo conta "primi 5" e non "entro il k";
  - percorso assoluto nell'intestazione del `.md` (`:554`);
  - `type: ignore` non valido (`:303`);
  - Ctrl+C perde le domande;
  - `--da-file` accetta duplicati e lista vuota, non passa l'intestazione e ignora `--agente`;
  - le chiamate in "errore" contano;
  - percorsi non testati, `NaN` in `secondi`, "None: None", spazi grezzi nei filtri.
- **Ricerca**:
  - soglia confrontata sul punteggio arrotondato (`search.py:245, 338`);
  - client Qdrant mai chiuso (`search.py:224`);
  - la query restituita anche se non è serializzabile;
  - posizione di `_soglia()`.
- **Indicizzazione**:
  - `index.py` cancella la collezione prima di provare l'embedding;
  - in `index.py:234-241` `ValueError`/`RuntimeError` escono come traceback;
  - `embedding.py` non vede gli indici ripetuti;
  - un `EMBEDDING_MODEL` sbagliato non viene segnalato.
- **Compito 7**: `QDRANT_URL` senza `http://` → 30 s; blocchi con `TENTATIVI_QDRANT` nel piano; traceback di
  `KeyboardInterrupt` (lasciato).
- **Metadati**: `conftest.py:105` senza `strip()`; `collection_exists` + `get_collection` unibili.
- **Valutazione**: il client di `controlla_servizi` non viene chiuso.
- **Reranker**: `10**400` → `OverflowError` (Diego: non si corregge).
- **Stile**: 3 E741 in `test_parse_decreto.py:90, 94, 99`; 224 funzioni di test senza type hint.
- **Parser**:
  - 40 spazi prima della punteggiatura e 9 `...`;
  - `COMMI_INCOLLATI` come valore predefinito modificabile;
  - "punto critico 1" testato solo sui titoli;
  - rinvii a nota tra parentesi singole (18 nei commi, 4 negli allegati), probabilmente fuori tempo.

## Scoperte utili

- **Con Federica (e il gruppo) si comunica via GitHub**:
  - con issue o commenti con menzione (`@federicacanton25`), con `gh` da Bash;
  - solo dopo l'ok di Diego su testo e destinazione;
  - per i testi lunghi: `--body-file` con un file nello scratchpad.
- **`query_reali`**:
  - va lanciato con le variabili del retrieval su `127.0.0.1` (`QDRANT_URL`, `QDRANT_COLLECTION`,
    `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`, `RETRIEVAL_K_PREDEFINITO=5`, `RETRIEVAL_SOGLIA_PUNTEGGIO=0.35`, più
    `RERANK_BASE_URL` vuota o `http://127.0.0.1:8081/v1`) e con `PYTHONIOENCODING=utf-8`;
  - senza le variabili esce con codice **1** ("QDRANT_URL mancante");
  - con l'agente nuovo, per raccolte nuove serve un'attesa di 300 s: uno script con le sue funzioni, come quello di
    C in `scratchpad\C\raccolta.py`.
- **`POST /chat`**: `{"messaggi":[{"ruolo":"utente","contenuto":"..."}]}`; `GET /health` → `{"stato":"ok"}`, porta
  **8002**.
- **Modello di Federica**:
  - si scarica con `lms get "https://huggingface.co/lmstudio-community/Qwen2.5-7B-Instruct-1M-GGUF@Q4_K_M" --gguf -y`
    (già scaricato);
  - `lms load text-embedding-bge-m3` dice "2 models match" (bge-m3 e reranker), ma carica bge-m3.
- **Agente nuovo**: nei log si legge "query del modello ... sostituita con ..."; la ricerca forzata scatta solo se
  la domanda contiene parole di normativa.
- **Ingestion da capo**: `docker compose run --rm ingest --ricrea` (5–7 min). Senza `--ricrea` salta se la
  collezione è completa (~2 s).
- **mypy e ruff senza toccare la `.venv`**:
  - `uvx ruff check --isolated --no-cache --select F,E9,E7,E4 retrieval/`;
  - `uvx mypy --python-executable <percorso ASSOLUTO>/.venv/Scripts/python.exe retrieval/`: con il percorso
    relativo mypy dà "Invalid python executable".
- **Avvio di `llama-server`**: con `Start-Process` (PowerShell) resta acceso anche dopo la fine della sessione; dal
  background di Bash può chiudersi con la sessione.
- Una porta chiusa su `127.0.0.1` costa ~2,2–2,5 s: Windows ritenta la connessione rifiutata.
- Compose ora usa `qdrant/qdrant:v1.20.3` e ricrea il vecchio container `:latest`; il volume resta.
- **Punteggi grezzi**: `cerca_normativa` con `RETRIEVAL_SOGLIA_PUNTEGGIO=0` e `RERANK_BASE_URL=""`, da uno script
  nello scratchpad con `PYTHONPATH="$PWD"`.
- **Testo di un frammento** senza servizi: `from retrieval.ingest.chunk import crea_frammenti, leggi_decreto,
  PERCORSO_PREDEFINITO`.
- **Git Bash**:
  - `MSYS_NO_PATHCONV=1` per `origin/main:percorso`;
  - manca `bc`;
  - per una prova di merge: `git merge-tree --write-tree origin/main <branch>`.
- **PR a pila**: GitHub sposta la base solo se il branch sotto viene cancellato.
- **Accendere da capo**:
  - `docker compose up -d qdrant`, poi `lms server start`, poi
    `lms load text-embedding-bge-m3 --context-length 2048`;
  - se Docker non risponde, aprire Docker Desktop.
- **Normattiva**: `curl -sL -A "Mozilla/5.0" "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~artN"`.
  Molte richieste solo con l'ok di Diego.

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- **Skill superpowers in sessione**:
  - subagenti solo se li chiede Diego;
  - con executing-plans, **pausa alla fine di ogni compito**;
  - domande di verifica **tutte alla fine**.
- **Guardare i dati prima di scrivere codice**; test di regressione rompendo apposta; **contare** prima di dare un
  numero.
- **Mai commit su `main`**.
- **Push, PR, commenti, issue e messaggi solo con l'ok di Diego** ("sì, fai il push"; "si continua" non basta).
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -q`. Script Python in un file `.py` con `newline="\n"`,
  **mai** in un heredoc.

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md, poi
retrieval/docs/documento-retrieval.md (commit 11919be): è il documento scritto stanotte, con la validazione
(377 passed + 5 skipped senza servizi, 382 con i servizi, ingestion da capo 5 min 36 s) e le misure con l'agente
nuovo di Federica (PR #13, 788f1c0): atteso entro il k 7/12 base e 8/12 con il reranker, MRR 0,433 → 0,486.
Branch retrieval/chiusura-valutazione (solo locale). Consegna 16/12.
Fai git fetch e dimmi in breve le novità della PR #13 di Federica e della #7 di Gabriele.
Poi riassumimi in poche righe il §6 del documento (dati a favore e contro il reranker, criterio proposto):
confermo o cambio il criterio e decido (decido io).
Poi chiudiamo il compito 8: §8.1 e §8.2 di valutazione-ricerca.md, README di retrieval/ (caselle, "150 s",
comando di query_reali), e decidiamo se correggere nella stessa PR i problemi piccoli 3, 5, 6, 7 del §8 del
documento; poi requesting-code-review, finishing-a-development-branch e PR verso main (con il mio ok).
Dopo: sezione "Ingestion dei documenti" del README radice e limiti nel rapporto di valutazione (PR a parte, con il
mio ok); messaggio a Federica su D07, D06/D11, D09 (mostrami il testo prima).
Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

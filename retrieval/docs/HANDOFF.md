# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-11**, ventottesima sessione. Consegna del progetto: **16 dicembre 2026** (mancano
5 giorni: pesare la semplicità).

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni (dalla più recente) e la fotografia dello stato
  prima della divisione. Non si legge per ripartire: serve a ritrovare il perché di una decisione.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.

## Stato in breve

- Branch di lavoro: **`retrieval/indicizzazione`** (locale, non pushato, resta così: la PR della ricerca vera si
  apre dopo il merge della PR #3 e la PR di `chunk.py`).
- Fatti: compiti 1–7 (parser, chunking, indicizzazione e ricerca vera, servizio `ingest`), versione e modello di
  embedding nei metadati, fase 1 (valutazione della ricerca) e fase 2 (scelta del reranker) del compito 8.
- **In corso: fase 3 del compito 8** (riordino con un reranker). Design approvato
  `retrieval/docs/2026-12-11-reranker-design.md` (`a94ed81`), piano `retrieval/docs/2026-12-11-reranker-piano.md`
  (`8a2a758`, 4 Task). **Task 1** (`f9342dd`: `retrieval/rerank.py`) e **Task 2** (`cb4e5aa`: riordino in
  `cerca_normativa`) fatti. Ledger: `.superpowers/sdd/2026-12-11-reranker-piano/progress.md`.
- Suite: **300 passed, 4 skipped** (`.venv/Scripts/python -m pytest retrieval/tests -q`).
- Soglia `RETRIEVAL_SOGLIA_PUNTEGGIO` 0,35 **provvisoria** (si decide nella fase 4). Commento della fase 1:
  `retrieval/docs/valutazione-ricerca.md`.

## Branch

| Branch | Cosa contiene | Stato |
|---|---|---|
| `retrieval/parsing-normattiva` | parser `parse.py` (compito 3) e commi incollati | = `origin` (`97e7046`), **PR #3** |
| `retrieval/chunking` | `chunk.py` (compito 4), da `97e7046` | locale (`e1df286`), pronto per la PR |
| **`retrieval/indicizzazione`** | da `retrieval/chunking`: compiti 5–8, metadati | locale, **branch di lavoro** |
| `docs/contratto-frammenti` | contratto: formati di lettere e parti | = `origin` (`9b8f527`), **PR #4** |
| `docs/variabili-embedding` | `.env.example`: variabili dell'embedding | = `origin` (`f665ff9`), **PR #5** |
| `app/compose-ingest` | Compose: `extra_hosts`, Qdrant v1.20.3, `.dockerignore` | = `origin` (`55a4e5a`), **PR #6** |
| `docs/contratto-versione` | contratto: campo `versione` | **locale** (`d5ea125`), PR da aprire |

Attenzione:

- **Il contratto e i file condivisi si leggono da `origin/main`** (`git show origin/main:docs/contratti.md`): i
  nostri branch partono da `feb2918`, prima del merge della PR #1, e ne hanno una copia vecchia.
- Il punto di partenza di `retrieval/chunking` è **`97e7046`**, non `git merge-base main HEAD` (`feb2918`): una PR
  verso `main` aperta oggi mostrerebbe anche tutto il parser.
- Su `retrieval/indicizzazione` `.env.example` è ancora quello vecchio (le variabili nuove arrivano con la PR #5).
- `docs/contratto-versione`: dopo il merge della #4 va in conflitto di una riga (tenere entrambe le righe); va
  unita **con o dopo** la PR del retrieval (su `main` c'è il mock senza `versione`): scriverlo nella descrizione.

## PR

- **#3** (parser), **#4** (contratto, revisori Federica e Gabriele), **#5** (variabili, revisori Federica e
  Gabriele), **#6** (Compose, revisore Gabriele): aperte, nessuna revisione (controllo del 2026-12-11). `main` a
  `930b065`.
- Gabriele il 2026-12-10 ha integrato la nostra #6 in `origin/app/mock-interfaccia` (`671d555`): motivo in più per
  chiedergli di approvarla.
- Da aprire, **solo con l'ok esplicito di Diego**: PR di `chunk.py`, PR della ricerca vera (`retrieval/indicizzazione`),
  PR di `docs/contratto-versione`.

## Cose da fare, in ordine

1. `git fetch`: novità di Federica e Gabriele, stato delle PR #3–#6 (revisioni? commenti?).
2. **Fase 3 del compito 8**: Task 3 (etichetta `reranker` in `valuta.py`) e Task 4 (test sul sistema vero, prova a
   mano, README) del piano, con executing-plans in sessione, TDD, **pausa a fine Task**. Il punto di ripartenza lo
   decidono il ledger e `git log`. `llama-server` serve acceso **solo al Task 4** (Passi 4–5); comando di avvio nel
   design §2 (build Vulkan in `C:\Users\diegorosiglioni\llama.cpp\b12977-vulkan\`, `RERANK_BASE_URL` =
   `http://127.0.0.1:8081/v1`). Poi revisione finale (revisore separato in sola lettura) e cancellazione della
   cartella del piano.
3. **Fase 4**: misura `reranker` e `base` rilanciata lo stesso giorno, stesso indirizzo (`127.0.0.1`); confronto
   nel commento `retrieval/docs/valutazione-ricerca.md`; scelta di Diego (tenere o no il reranker, soglia
   definitiva). Regole fisse del confronto: §3 di `retrieval/docs/2026-12-09-valutazione-ricerca-design.md`.
4. **Messaggio per Federica** (§3.1–3.2 di `valutazione-ricerca.md`): rimandato da Diego a dopo la fase 4.
   Mostrarlo a Diego prima, mandarlo solo con il suo ok.
5. **PR di `chunk.py`**, quando la PR #3 è unita e la #4 approvata: `git merge origin/main` in `retrieval/chunking`
   (vedi punto 9), suite verde, push e PR (solo con l'ok di Diego). Se Federica chiede modifiche alla #4, cambiano
   `_id`/`_fonte` in `chunk.py` e i test. Da decidere con Diego: nel frattempo una PR "a pila" con base
   `retrieval/parsing-normattiva` (mostra solo i commit del chunking)?
6. **PR della ricerca vera** (dopo la #3 e la PR di `chunk.py`): prima decidere con Diego se correggere i minori
   1 e 5 del compito 7 (poco costosi). Poi la PR di `docs/contratto-versione`.
7. Se le PR restano ferme: ricordare a Federica (e Gabriele per #4, #5, #6) le revisioni, solo con l'ok di Diego.
   Se Gabriele chiede modifiche alla #6, si fanno su `app/compose-ingest`.
8. Branch piccolo per i rinvii a nota tra parentesi **singole** (`"... salute. (14)"`: 18 nei commi, 4 negli
   allegati), con prima l'analisi dei dati (un `(1)` può essere testo vero).
9. Dopo il merge della PR #3: cancellare `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/`,
   `.superpowers/sdd/2026-12-01-parse-piano/`, `.superpowers/sdd/2026-12-08-commi-incollati-piano/`; poi
   `git merge origin/main` in `retrieval/chunking`.
10. **Decisione aperta**: spuntare la riga 23 di `docs/requisiti.md` (file condiviso, PR a parte).
11. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Minori rimandati (aperti)

- **Mock / ricerca**: la query viene restituita anche se non è serializzabile in JSON (minore 7 della revisione di
  indicizzazione e ricerca).
- **Indicizzazione e ricerca** (quindicesima sessione): 3, `index.py` cancella la collezione prima di sapere se
  l'embedding funziona (calcolare il primo lotto prima); 4, `embedding.py` non rileva indici ripetuti nella
  risposta (`[0, 0]`); un `EMBEDDING_MODEL` sbagliato non viene segnalato (LM Studio usa il modello caricato;
  confrontare il campo `model` della risposta).
- **Compito 7** (diciottesima sessione): 1, Python è il PID 1 del container e ignora SIGTERM (stop dopo 10 s;
  rimedio `STOPSIGNAL SIGINT` nel `retrieval/Dockerfile`, verifica solo con Docker); 2, `QDRANT_URL` senza
  `http://` → 30 s di attesa invece di un errore di configurazione; 5, nessun test che `main` legga le variabili
  **prima** di `attendi_qdrant`; 6, nel piano del compito 7 restano blocchi con `TENTATIVI_QDRANT`; 7,
  `retrieval/requirements.txt` non fissa le versioni.
- **Metadati** (ventitreesima sessione): 3, `conftest.py:105` usa `_AMBIENTE_ORIGINALE["EMBEDDING_MODEL"]` senza
  `strip()` (test sul sistema vero saltati con un motivo fuorviante); 5, in `search.py` `collection_exists` +
  `get_collection` si possono unire. **Per Federica**: il suo `mcp_server` deve installare
  `retrieval/requirements.txt` (`qdrant-client` ≥ 1.16), altrimenti ogni ricerca dà `SERVIZIO_NON_DISPONIBILE`.
- **Valutazione** (ventiquattresima sessione): 9, il client Qdrant di `controlla_servizi` non viene chiuso; la
  frase dei "Limiti noti" del README sul client Qdrant in cache va aggiornata quando si tocca quella parte.
- **Parser**: 40 spazi prima della punteggiatura e 9 `...` da `((...))`: lasciati (decisione di Diego).

## Scoperte utili

- Dall'host usare **`127.0.0.1`** e non `localhost`: su Windows `localhost` prova prima IPv6 e costava ~2 s a
  ricerca (ventiquattresima sessione). Nei container non succede.
- LM Studio non fa reranking; `llama-server` (llama.cpp) sì: ~3,3 s per 20 candidati, ~7,2 s per 50 con Vulkan.
- `from retrieval.ingest.parse import leggi_decreto, PERCORSO_PREDEFINITO`: niente file intermedi. Nel
  container il percorso andrà letto da una variabile d'ambiente (regola 7), in `index.py`.
- Lettere scritte dentro il testo, non separate nell'XML: artt. 19 c.1, 37 c.11, 237 c.1, 250 c.2.
- Allegati: testo intero con gli a capo; `nome` è `None` per 6 allegati con testo; tabelle disegnate con caratteri.
- Numeri (dopo la correzione, settima sessione): 1.114 commi (896 senza lettere, 218 con 1.074 lettere);
  47 allegati con testo (415.427 caratteri, circa 325 blocchi); nessun articolo vigente senza rubrica; 16
  articoli vigenti senza capo; nessuna riga di allegato oltre il limite. Frammenti sul file vero: **2.322**.
- Script di analisi della sessione (cartella temporanea, possono sparire): `scratchpad/lunghezze.py`,
  `scratchpad/dati_chunk.py`; i numeri che servono sono qui e nel design.

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- Skill superpowers, **in sessione** (niente subagenti per il lavoro; i revisori separati in sola lettura vanno
  bene). Con executing-plans: **pausa alla fine di ogni compito** (riepilogo); le domande di verifica **tutte
  alla fine del progetto**.
- Prima di scrivere codice che legge il file vero, **guardare i dati**.
- Nei test di regressione aggiunti dopo il codice: **rompere apposta** il codice per vederli fallire.
- **Contratto e file condivisi: leggerli da `origin/main`**, non dal branch.
- Push, PR e commenti su GitHub **solo con l'ok di Diego**.
- Cambio di chat: Diego scrive `/chiudi-sessione` a fine sessione e `/riprendi` nella chat nuova; il "Prompt per
  ripartire" va quindi tenuto sempre aggiornato.
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -q`; `.venv/Scripts/python -m retrieval.ingest.parse
  --articolo N`; script fuori dalla repo con `PYTHONPATH="$PWD"`; per gli accenti
  `sys.stdout.reconfigure(encoding="utf-8")`.
- Per scrivere file con regex, `\n` o apostrofi usare Write/Edit (o uno script Python), non heredoc con sed.
- Normattiva: `curl -sL -A "Mozilla/5.0" "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~artN"`
  (≈500 KB, accenti in Latin-1). Molte richieste solo con l'ok di Diego.

## Squadra

- Federica (agente, MCP, registro): ha unito PR #1 e #2 senza revisione registrata; revisore delle PR #3 e #4. Il
  suo branch `agent/mock-chat` è ancora lo scheletro iniziale (`6fa0900`).
- Gabriele (app): `origin/app/mock-interfaccia` a `671d555` (2026-12-10: integra la nostra PR #6).
- Le modifiche a `docs/` (file condivisi) passano da una PR separata.

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md
(tutto: è corto), poi il design della fase 3 retrieval/docs/2026-12-11-reranker-design.md e il piano
retrieval/docs/2026-12-11-reranker-piano.md. L'archivio retrieval/docs/sessioni.md non serve, salvo per
ritrovare una decisione passata.
Siamo sul branch retrieval/indicizzazione (locale, resta così).
Fai git fetch e dimmi in breve se ci sono novità da Federica o Gabriele e sulle PR #3, #4, #5 e #6
(se la #3 è unita: punti 5 e 9 delle "Cose da fare").

Fase 3 del compito 8 (reranker): Task 1 e 2 fatti (f9342dd, cb4e5aa). Continua con superpowers:executing-plans
in sessione dal Task 3 (etichetta reranker in valuta.py): il punto di ripartenza lo decidono il ledger
.superpowers/sdd/2026-12-11-reranker-piano/progress.md e git log (i Task complete non si rifanno). TDD, e pausa
con riepilogo alla fine di ogni Task. llama-server serve acceso solo al Task 4 (Passi 4-5): dimmelo quando ci
arriviamo. Dopo il Task 4: revisione finale con un revisore separato in sola lettura.
Per i comandi dall'host usa 127.0.0.1.
Push e PR solo con il mio ok esplicito. Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

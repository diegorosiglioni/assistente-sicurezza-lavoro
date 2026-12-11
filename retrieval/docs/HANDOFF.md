# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-11**, trentesima sessione. Consegna del progetto: **16 dicembre 2026** (mancano
5 giorni: pesare la semplicità).

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni (dalla più recente) e la fotografia dello stato
  prima della divisione. Non si legge per ripartire: serve a ritrovare il perché di una decisione.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.

## Stato in breve

- Branch di lavoro: **`retrieval/indicizzazione`** (locale, non pushato, resta così: la PR della ricerca vera si
  apre dopo il merge della PR #3 e la PR di `chunk.py`).
- Fatti: compiti 1–7 (parser, chunking, indicizzazione e ricerca vera, servizio `ingest`), versione e modello di
  embedding nei metadati, fasi 1, 2, 3 del compito 8 (reranker acceso da `RERANK_BASE_URL`, spento nei container e
  nei test; README, sezione "Reranker (esperimento)"). **Fase 4: misure fatte** (2026-12-11, trentesima sessione):
  `retrieval/valutazione/risultati/2026-12-11-base.md` e `2026-12-11-reranker.md`.
- **Prossimo: la scelta di Diego** (reranker per l'agente sì/no, soglia definitiva), poi scriverla nel commento.
  È l'ultimo lavoro tecnico della parte retrieval.
- Suite: **311 passed, 5 skipped** (`.venv/Scripts/python -m pytest retrieval/tests -q`; il quinto saltato è il
  test del reranker vero).
- Soglia `RETRIEVAL_SOGLIA_PUNTEGGIO` 0,35 **provvisoria** fino alla scelta. Commento: `retrieval/docs/valutazione-ricerca.md`
  (contiene solo la fase 1: il confronto va aggiunto).

### Confronto della fase 4 (mostrato a Diego, non ancora scritto nel commento)

Stesso commit `c07f7ec`, stessi 31 casi e 50 candidati, tutto su `127.0.0.1`. La `base` di oggi ha posizioni e
punteggi identici a quella del 10/12; tempi 2.699 → **672 ms** (IPv4).

| Forma | | al 1° | primi 5 | primi 20 | primi 50 | MRR |
|---|---|---|---|---|---|---|
| utente | base / reranker | 4 / 5 | 8 / **10** | 9 / 10 | 10 / 10 | 0,448 / **0,600** |
| agente | base / reranker | 7 / 8 | 10 / 11 | 11 / 11 | 11 / 11 | 0,688 / 0,753 |

- Migliorano: D03-a 17→3 (al 1° resta la definizione `art74_c1`), D07-u 37→2, D04-u 15→5, D05-u 5→2, D10-u 4→2,
  D07-a 5→2, D11-u, D12-u, D12-a al 1°; D03-u resta 1° ma ora con `art75_c1`. Peggiorano D04-a 2→5 (1°
  `art73_c1_a`) e D08-u 1→2 (1° `art196_c1`), con un 1° pertinente. D07: 1° `art39_c6` (pertinente). D06, D09-u
  assenti (oltre il 50°). D06-u: 1° `allXXI_p13` (8 ore di aggiornamento, lavori in quota): rischio per l'agente.
- Voti (sigmoide): fuori tema tutti **0,00**; non coperti 0,15, 0,16, 0,54 (N02, `art237_c1_p1`: "vietato fumare"
  nelle aree con cancerogeni, primo risultato migliore del coseno); coperti agente min 0,35; coperti utente min
  **0,02**, bassi anche con l'atteso al 1° (D11-u 0,04, D05-u 0,05, D12-u 0,10): **nessuna soglia sui voti separa**.
- Tempi: base 0,67 s (max 0,85); reranker **9,8 s** (max 15,3); in LM Studio era caricato anche Qwen3.
- Limiti da scrivere: soglia sul coseno prima del riordino (nella misura il reranker riordina tutti i 50; F02,
  coseno 0,33, in `cerca_normativa` dà `NESSUN_RISULTATO`); frammenti oltre il 50° persi; un solo modello
  (`bge-reranker-v2-m3` Q8_0, Vulkan, scheda integrata); pochi casi; tempi sull'host con altri modelli caricati.
- **Raccomandazione di Claude**: reranker **spento per l'agente** (resta esperimento documentato: guadagno vero
  solo nella forma utente, l'agente passa la forma riformulata dove +0,065 è rumore; ~15 volte il tempo, ~20 s nel
  container senza GPU; servirebbero `llama-server` sull'host, Compose, contratto e immagine di Federica a 5 giorni
  con PR #3–#6 ancora da rivedere) e soglia **0,35 definitiva** sul coseno (nessuna soglia separa, alzarla rischia
  risposte giuste, il filtro vero è l'agente). Cambierebbe idea se l'agente passasse le domande dell'utente senza
  riformularle.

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
  Gabriele), **#6** (Compose, revisore Gabriele): aperte, nessuna revisione (controllo del 2026-12-11,
  trentesima sessione). `main` a `930b065`.
- GitHub non blocca il merge (repo privato senza protezione dei branch): la revisione la chiedono le regole 3 e 4
  di `docs/workflow-git.md`. **Decisione di Diego (2026-12-11): niente solleciti per ora, prima finire la nostra
  parte.**
- Gabriele il 2026-12-10 ha integrato la nostra #6 in `origin/app/mock-interfaccia` (`671d555`): motivo in più per
  chiedergli di approvarla.
- Da aprire, **solo con l'ok esplicito di Diego**: PR di `chunk.py`, PR della ricerca vera (`retrieval/indicizzazione`),
  PR di `docs/contratto-versione`.

## Cose da fare, in ordine

1. `git fetch`: novità di Federica e Gabriele, stato delle PR #3–#6 (revisioni? commenti?).
2. **Fase 4 del compito 8, chiusura**: (a) **scelta di Diego** sul confronto qui sopra (reranker per l'agente sì/no,
   soglia definitiva); (b) scrivere nel commento `retrieval/docs/valutazione-ricerca.md` il confronto, i limiti e la
   decisione con i motivi (riga "reranker (fase 4)" della tabella in cima, nuova sezione; la §6 sui tempi si chiude
   con i 672 ms); (c) aggiornare il README (soglia non più "provvisoria", stato del compito 8, tempi) e, se la
   soglia cambia, `SOGLIA_PREDEFINITA` in `search.py` con i test; (d) committare. Le misure **non** vanno rifatte
   (regola 4). Se Diego vuole il reranker acceso per l'agente: design §9 del reranker (contratto, Compose, ~20 s
   senza scheda grafica), lavoro con Federica e Gabriele da pesare con 5 giorni alla consegna.
3. **Messaggio per Federica** (§3.1–3.2 di `valutazione-ricerca.md`): rimandato da Diego a dopo la fase 4.
   Mostrarlo a Diego prima, mandarlo solo con il suo ok.
4. **PR di `chunk.py`**, quando la PR #3 è unita e la #4 approvata: `git merge origin/main` in `retrieval/chunking`
   (vedi punto 8), suite verde, push e PR (solo con l'ok di Diego). Se Federica chiede modifiche alla #4, cambiano
   `_id`/`_fonte` in `chunk.py` e i test. Da decidere con Diego: nel frattempo una PR "a pila" con base
   `retrieval/parsing-normattiva` (mostra solo i commit del chunking)?
5. **PR della ricerca vera** (dopo la #3 e la PR di `chunk.py`): prima decidere con Diego se correggere i minori
   1 e 5 del compito 7 (poco costosi). Poi la PR di `docs/contratto-versione`.
6. Se le PR restano ferme: ricordare a Federica (e Gabriele per #4, #5, #6) le revisioni, solo con l'ok di Diego
   (per ora Diego ha detto di no: prima finire la nostra parte). Se Gabriele chiede modifiche alla #6, si fanno su
   `app/compose-ingest`.
7. Branch piccolo per i rinvii a nota tra parentesi **singole** (`"... salute. (14)"`: 18 nei commi, 4 negli
   allegati), con prima l'analisi dei dati (un `(1)` può essere testo vero).
8. Dopo il merge della PR #3: cancellare `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/`,
   `.superpowers/sdd/2026-12-01-parse-piano/`, `.superpowers/sdd/2026-12-08-commi-incollati-piano/`; poi
   `git merge origin/main` in `retrieval/chunking`.
9. **Decisione aperta**: spuntare la riga 23 di `docs/requisiti.md` (file condiviso, PR a parte).
10. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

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
- **Reranker** (revisione finale della fase 3, ventinovesima sessione): 2, un voto **intero** enorme nel JSON (es.
  `10**400`) fa sollevare a `math.isfinite` un `OverflowError` in `rerank.py`, che arriva all'agente come "Errore
  imprevisto … OverflowError" senza nome del reranker (llama-server emette solo float; Diego ha scelto di non
  correggerlo).
- **Parser**: 40 spazi prima della punteggiatura e 9 `...` da `((...))`: lasciati (decisione di Diego).

## Scoperte utili

- Dall'host usare **`127.0.0.1`** e non `localhost`: su Windows `localhost` prova prima IPv6 e costava ~2 s a
  ricerca (ventiquattresima sessione). Nei container non succede.
- LM Studio non fa reranking (riverificato il 2026-12-11: `bge-reranker-v2-m3` caricato come embedding dà un
  vettore, `Qwen3-Reranker-0.6B` come `llm`; `/v1/rerank` risponde HTTP 200 con "Unexpected endpoint" nel corpo).
  `llama-server` (llama.cpp) sì; si avvia con il comando del README ed è pronto in ~1 s (`/health` →
  `{"status":"ok"}`). Misura del 2026-12-11: ~9,8 s a ricerca con il reranker, 0,67 s senza.
- `docker compose ...` che fallisce con `dockerDesktopLinuxEngine`: l'app **Docker Desktop** non è aperta (aprirla
  e aspettare "Engine running"). Qdrant ritrova la collezione (2.322 punti) dal volume.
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
(tutto: è corto, contiene il confronto della fase 4), poi il commento retrieval/docs/valutazione-ricerca.md.
L'archivio retrieval/docs/sessioni.md non serve, salvo per ritrovare una decisione passata.
Siamo sul branch retrieval/indicizzazione (locale, resta così).
Fai git fetch e dimmi in breve se ci sono novità da Federica o Gabriele e sulle PR #3, #4, #5 e #6
(se la #3 è unita: punti 4 e 8 delle "Cose da fare"). Niente solleciti: prima finiamo la nostra parte.

Le misure base e reranker della fase 4 sono fatte (2026-12-11, non si rifanno). Ripetimi in breve il confronto
e la tua raccomandazione (sezione "Confronto della fase 4" dell'HANDOFF): devo scegliere se tenere il reranker
spento o acceso per l'agente e la soglia definitiva. Dopo la mia scelta, punto 2 delle "Cose da fare": scrivi il
confronto, i limiti e la decisione nel commento, aggiorna README (e search.py con i test se la soglia cambia),
mostrami le modifiche prima del commit. Poi il messaggio per Federica (punto 3), da mostrarmi prima.
Non serve accendere niente, salvo nuove prove che decidiamo insieme.
Push e PR solo con il mio ok esplicito. Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

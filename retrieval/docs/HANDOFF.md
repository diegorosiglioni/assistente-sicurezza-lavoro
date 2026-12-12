# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-12**, trentunesima sessione. Consegna ufficiale **16 dicembre 2026**, ma
**Federica propone: integrazione domenica 13/12, progetto finito lunedì 14/12** (email dell'11/12). Pesare la
semplicità.

Questo file contiene **solo ciò che serve per ripartire** e si riscrive a ogni `/chiudi-sessione`. Altri file:

- `retrieval/docs/sessioni.md`: **archivio** di tutte le sessioni (dalla più recente) e la fotografia dello stato
  prima della divisione. Non si legge per ripartire: serve a ritrovare il perché di una decisione.
- `retrieval/docs/domande-verifica.md`: le domande di verifica, da fare **tutte alla fine del progetto**.

## Stato in breve

- Branch di lavoro: **`retrieval/indicizzazione`** (locale, **mai pushato**). Per l'integrazione di domenica
  Federica ha bisogno della ricerca vera: **va proposto a Diego il push** (solo con il suo "sì, fai il push").
- Fatti: compiti 1–7, metadati, compito 8 fasi 1–4 (misure `base` e `reranker` del 2026-12-11 in
  `retrieval/valutazione/risultati/`).
- **In corso**: misura delle **query reali** dell'agente. Design `retrieval/docs/2026-12-12-query-reali-design.md`
  (approccio approvato da Diego), piano `retrieval/docs/2026-12-12-query-reali-piano.md` (3 compiti), **piano da
  far approvare a Diego**; nessun codice scritto. File nuovo `retrieval/valutazione/query_reali.py`.
- **Decisione sul reranker rimandata** a dopo la misura delle query reali (domenica, con l'agente vero). La
  soglia 0,35 (provvisoria) non dipende da questo: Diego può fissarla subito.
- Suite: **311 passed, 5 skipped** (`.venv/Scripts/python -m pytest retrieval/tests -q`).

### Perché misurare le query reali (domanda di Diego, 2026-12-12)

La query di `cerca_normativa` la scrive il modello liberamente: il prompt di Federica dice solo "usa
cerca_normativa" e il parametro è descritto come "Testo della ricerca.". La nostra "forma agente" è
un'ipotesi. Forma utente, atteso nei primi 5 (l'agente vede k=5): base **8/12**, reranker **10/12** (recupera
D04-u 15→5 e D07-u 37→2; D06-u e D09-u persi da entrambi). Al 1°: base 4, reranker 5; forma agente base 7.
La risposta di `/chat` contiene gli `argomenti` di ogni strumento: la query vera si legge senza toccare codice.
Rimedi: (1) istruire il modello (proposta a Federica qui sotto), (2) reranker come piano B (~10 s a ricerca,
`llama-server` sull'host, variabile nel Compose; solo i primi 20 non salverebbe D07-u). Scartati:
riformulazione dentro il retrieval (+14–32 s), ricerca ibrida (tempo).

### Proposta per Federica (testo dato a Diego, che la manda lui)

- Descrizione del parametro `query` (`mcp_server/server.py`): *"Frase di ricerca autonoma, con i termini del
  D.Lgs. 81/2008 (es. "obblighi del datore di lavoro sulla segnaletica di sicurezza"), senza nomi di dipendenti
  né riferimenti alla conversazione come "questa attrezzatura". Non copiare la domanda dell'utente."* (esempio
  scelto **fuori** dai casi di prova, per non falsare la misura).
- Regola 1 del prompt: *"Prima di cercare, riscrivi la domanda con il lessico del decreto, togliendo la parte che
  riguarda il registro; se i passaggi non rispondono, riprova una volta con parole diverse."*
- Avviso D06: "quante ore per il carrello?" → 1° Allegato XXI (28 ore, lavori in quota).
- Nella stessa email, le risposte alle sue domande: contratto ok per noi; librerie `qdrant-client>=1.16`,
  `httpx>=0.27`; try/except già presente (`search.py:282`); frase art. 37 da provare domenica; in
  `agent/citazioni.py` "comma 3.1" letto come "3" (falso non verificato, artt. 18 e 99).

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
- Su `retrieval/indicizzazione` `.env.example` è ancora quello vecchio (le variabili nuove arrivano con la PR #5;
  anche `docs/contratto-agente-strumenti` di Federica cambia `.env.example`: possibile conflitto).
- `docs/contratto-versione`: dopo il merge della #4 va in conflitto di una riga (tenere entrambe le righe); va
  unita **con o dopo** la PR del retrieval (su `main` c'è il mock senza `versione`): scriverlo nella descrizione.

## PR e branch degli altri

- **#3** (parser), **#4** (contratto), **#5** (variabili), **#6** (Compose): aperte, **nessuna revisione**
  (controllo del 2026-12-12). Federica ha scritto che rivede la #3 "entro sabato 12/12". `main` a `930b065`.
- **#7** di Gabriele (`app/mock-interfaccia` → `main`, 12/12, nessun revisore): contiene anche il contenuto della
  nostra **#6** → se la #7 viene unita, chiudere la #6 (o allinearla).
- Federica (nessuna PR ancora): `agent/seed-registro` → `agent/server-mcp` → `agent/docker-casi-prova` (a pila,
  ultimo `15d95ed`) e `docs/contratto-agente-strumenti` (`be8c2a2`, contratto §2 e §3; §1 invariata).
  `mcp_server` importa `retrieval.search.cerca_normativa` e installa `retrieval/requirements.txt` se c'è.
- GitHub non blocca il merge: la revisione la chiedono le regole 3 e 4 di `docs/workflow-git.md`.
- Da aprire, **solo con l'ok esplicito di Diego**: PR di `chunk.py`, PR della ricerca vera, PR di
  `docs/contratto-versione`.

## Cose da fare, in ordine

1. `git fetch`: revisione della #3? PR di Federica (contratto)? Novità sulla #7?
2. Chiedere a Diego se ha mandato l'email a Federica (testo qui sopra) e cosa ha risposto.
3. **Piano delle query reali**: farlo approvare a Diego, poi executing-plans compito 1 → 2 → 3 (pausa e
   riepilogo alla fine di ognuno; TDD; rompere apposta i test).
4. **Push per l'integrazione di domenica**: proporre a Diego il push di `retrieval/indicizzazione` (Federica
   deve poter provare la ricerca vera); poi le PR (chunk, ricerca vera) nell'ordine che Diego decide (PR a pila
   con base `retrieval/parsing-normattiva` se la #3 non è unita). Prima della PR della ricerca vera, decidere con
   Diego se correggere i minori 1 e 5 del compito 7 (poco costosi). Se Federica chiede modifiche alla #4,
   cambiano `_id`/`_fonte` in `chunk.py` e i test.
5. **Domenica, all'integrazione** (agente, MCP, Qdrant, LM Studio accesi): `query_reali --nome prompt-attuale`;
   se Federica adotta la proposta, `--nome prompt-nuovo`; frase art. 37 di Federica. Poi **la scelta di Diego**
   sul reranker (con i dati) e sulla soglia.
6. **Chiusura del compito 8**: scrivere nel commento `retrieval/docs/valutazione-ricerca.md` il confronto della
   fase 4, la misura delle query reali, i limiti e la decisione; README (soglia non più "provvisoria", stato,
   tempi 672 ms); se la soglia cambia, `SOGLIA_PREDEFINITA` in `search.py` con i test. Le misure del 2026-12-11
   **non** si rifanno.
7. Dopo il merge della PR #3: cancellare `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/`,
   `.superpowers/sdd/2026-12-01-parse-piano/`, `.superpowers/sdd/2026-12-08-commi-incollati-piano/`; poi
   `git merge origin/main` in `retrieval/chunking`.
8. PR #6 contro #7 di Gabriele (vedi sopra). Solleciti di revisione: solo con l'ok di Diego.
9. Branch piccolo per i rinvii a nota tra parentesi **singole** (`"... salute. (14)"`: 18 nei commi, 4 negli
   allegati), con prima l'analisi dei dati. Probabilmente fuori tempo.
10. **Decisione aperta**: spuntare la riga 23 di `docs/requisiti.md` (file condiviso, PR a parte).
11. **Domande di verifica**: alla fine del progetto, da `retrieval/docs/domande-verifica.md`.

## Confronto della fase 4 (2026-12-11, riassunto)

| Forma | | al 1° | primi 5 | primi 20 | primi 50 | MRR |
|---|---|---|---|---|---|---|
| utente | base / reranker | 4 / 5 | 8 / **10** | 9 / 10 | 10 / 10 | 0,448 / **0,600** |
| agente | base / reranker | 7 / 8 | 10 / 11 | 11 / 11 | 11 / 11 | 0,688 / 0,753 |

Voti del reranker: nessuna soglia sui voti separa (coperti utente min 0,02). Tempi: base 0,67 s, reranker 9,8 s
(max 15,3). Limiti: soglia sul coseno prima del riordino; frammenti oltre il 50° persi; un solo modello; pochi
casi. Dettagli caso per caso: `sessioni.md`, trentesima sessione.

## Minori rimandati (aperti)

- **Mock / ricerca**: la query viene restituita anche se non è serializzabile in JSON (minore 7).
- **Indicizzazione e ricerca**: 3, `index.py` cancella la collezione prima di sapere se l'embedding funziona; 4,
  `embedding.py` non rileva indici ripetuti (`[0, 0]`); un `EMBEDDING_MODEL` sbagliato non viene segnalato.
- **Compito 7**: 1, Python PID 1 ignora SIGTERM (`STOPSIGNAL SIGINT`); 2, `QDRANT_URL` senza `http://` → 30 s di
  attesa; 5, nessun test che `main` legga le variabili prima di `attendi_qdrant`; 6, nel piano del compito 7
  restano blocchi con `TENTATIVI_QDRANT`; 7, `retrieval/requirements.txt` non fissa le versioni.
- **Metadati**: 3, `conftest.py:105` senza `strip()`; 5, `collection_exists` + `get_collection` unibili.
- **Valutazione**: 9, il client Qdrant di `controlla_servizi` non viene chiuso; frase dei "Limiti noti" del README
  sul client in cache da aggiornare.
- **Reranker**: 2, voto intero enorme (`10**400`) → `OverflowError` (Diego: non si corregge).
- **Parser**: 40 spazi prima della punteggiatura e 9 `...` da `((...))`: lasciati.

## Scoperte utili

- Claude in Chrome: `list_connected_browsers` vuoto anche dopo `/chrome` (2026-12-12); le email Diego le incolla.
- Dall'host usare **`127.0.0.1`** e non `localhost` (IPv6 su Windows: ~2 s a ricerca).
- LM Studio non fa reranking; `llama-server` sì (comando nel README, pronto in ~1 s).
- `docker compose ...` che fallisce con `dockerDesktopLinuxEngine`: aprire **Docker Desktop**. Qdrant ritrova la
  collezione (2.322 punti) dal volume.
- Porta dell'agente dall'host: **8002** (`POST /chat`, contratto §3; risposta con `strumenti[].argomenti`).
- Frammenti sul file vero: **2.322**; 1.114 commi; lettere dentro il testo negli artt. 19 c.1, 37 c.11, 237 c.1,
  250 c.2. `from retrieval.ingest.parse import leggi_decreto, PERCORSO_PREDEFINITO`: niente file intermedi.
- Normattiva: `curl -sL -A "Mozilla/5.0" "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~artN"`
  (≈500 KB, accenti in Latin-1). Molte richieste solo con l'ok di Diego.

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- Skill superpowers **in sessione** (niente subagenti per il lavoro; revisori in sola lettura sì). Con
  executing-plans: **pausa alla fine di ogni compito**; domande di verifica **tutte alla fine**.
- Prima di scrivere codice che legge il file vero, **guardare i dati**. Test di regressione: **rompere apposta**.
- **Contratto e file condivisi: leggerli da `origin/main`**. Push, PR, commenti e messaggi **solo con l'ok di
  Diego**; Claude non manda email (non ha accesso alla posta).
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -q`; script fuori dalla repo con `PYTHONPATH="$PWD"`;
  per gli accenti `sys.stdout.reconfigure(encoding="utf-8")`. File con Write/Edit, non heredoc con sed.

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md
(tutto: è corto). Siamo sul branch retrieval/indicizzazione (locale, mai pushato).
Attenzione: Federica propone integrazione domenica 13/12 e progetto finito lunedì 14/12.
Fai git fetch e dimmi in breve le novità (revisione della PR #3, PR di Federica sul contratto, PR #7 di Gabriele).
Chiedimi se ho mandato l'email a Federica e cosa ha risposto.

Poi il lavoro in corso: misura delle query reali dell'agente. Leggi il design
retrieval/docs/2026-12-12-query-reali-design.md e il piano retrieval/docs/2026-12-12-query-reali-piano.md:
il piano va ancora approvato da me. Dopo il mio ok, executing-plans in sessione, compito 1 (test prima),
con pausa e riepilogo alla fine di ogni compito. Non serve accendere niente per i compiti 1-3.
Proponimi anche il push di retrieval/indicizzazione per l'integrazione di domenica (lo fai solo con il mio
"sì, fai il push").
La decisione sul reranker si prende dopo la misura delle query reali con l'agente vero; la soglia 0,35 posso
fissarla prima. Le domande di verifica le facciamo tutte alla fine del progetto.

Prima di chiudere aggiorna HANDOFF.md, sessioni.md e CLAUDE.local.md.
```

# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-01**, fine della terza sessione. Consegna del progetto: 16 dicembre 2026.

## Dove siamo

| Cosa | Stato |
|---|---|
| Download del D.Lgs. 81/2008 vigente + ricognizione della struttura | **fatto** (`data/raw/`) |
| Modifica del contratto `cerca_normativa` | **PR #1 aperta** il 2026-12-01 (`docs/contratto-cerca-normativa`), revisori Federica e Gabriele: al 2026-12-01 sera **nessuna revisione né commento** |
| Mock di `cerca_normativa` | **PR #2 aperta** il 2026-12-01 (`retrieval/mock-cerca-normativa`), revisore Federica: **nessuna revisione né commento**. Corpus riletto e confrontato con l'XML (corretto) |
| Parser `retrieval/ingest/parse.py` (compito 3) | **fatto**: 6 compiti del piano, **98 test verdi**, branch `retrieval/parsing-normattiva` **pushato** il 2026-12-01, PR non ancora aperta |

### Branch `retrieval/parsing-normattiva` (creato da `retrieval/mock-cerca-normativa`)

Parte dal mock perché solo quel branch contiene l'XML. Dopo il merge della PR #2 va riallineato su `main`.

- `29f0f21` design del parser (approvato)
- `68c85ad` piano di implementazione
- `fc50705` compito 1: pulizia del testo e accenti (`ingest/testo.py`)
- `55ca4a2` compito 2: dataclass e intestazioni di titoli, capi, sezioni
- `c824822` compito 3: articoli, commi e lettere (`leggi_articolo`)
- `0f6d486` compito 4: allegati (`leggi_allegato`)
- `48758cd` compito 5: `leggi_decreto` sul file vero (11 test sul file vero)
- `6f32040` compito 6: comando di controllo e README
- più il commit di questo handoff

Risultato sul file vero (`.venv/Scripts/python -m retrieval.ingest.parse --articolo 37`): 14 titoli,
321 articoli (6 abrogati), 1.102 commi, 1.074 lettere, 55 allegati (1 abrogato, 7 solo immagini),
**un solo avviso**, corretto: Titolo IX, Capo II apre la Sezione II senza una Sezione I.

### Documenti da leggere per ripartire

1. `retrieval/docs/2026-12-01-parse-design.md` e `retrieval/docs/2026-12-01-parse-piano.md`
2. `retrieval/README.md`, sezione "Ingestion → Parsing": decisioni del parser in breve
3. `data/raw/README.md`: provenienza del testo e struttura dell'XML
4. Registri con tutte le decisioni ("Ruling") prese durante l'esecuzione (locali, ignorati da git):
   `.superpowers/sdd/2026-12-01-parse-piano/progress.md` (parser) e
   `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/progress.md` (mock)

## Cose da fare insieme all'inizio della prossima sessione

1. **Confrontare l'art. 37 con Normattiva** (passo 4 del compito 6, da fare con Diego): lanciare il comando
   di controllo e confrontare posizione, rubrica e i 17 commi (fino al 14-bis) con il sito.
2. **Domande di verifica**, una alla volta, aspettando la risposta:
   - **mock** (rimaste dalla sessione precedente, le 1–3 sono fatte): perché `type(k) is int` e non
     `isinstance`; perché `titolo` + `allegato` insieme è `PARAMETRI_NON_VALIDI` e non `NESSUN_RISULTATO`;
     perché la normalizzazione dei filtri avviene prima di tutti i controlli; come le parole chiave nascoste
     fanno trovare l'art. 73 senza mai comparire nel `testo`; perché "quanto dura il corso per il carrello"
     deve dare `NESSUN_RISULTATO`;
   - **parser** (saltate il 2026-12-01 su richiesta di Diego):
     - compito 1: perché i rinvii `((15))` si tolgono **prima** dei marcatori `((` `))`; perché la regola degli
       accenti esclude l'apostrofo di apertura (`'raccomandato'`) ma non quello di elisione (`c'e'`);
     - compito 2: perché un `<chapter>` può aprire due livelli e come la regex li separa; perché `Posizione` è `frozen`;
     - compito 3: perché l'ordine dei controlli sui paragrafi senza `<num>` conta; perché le lettere isolate
       si riattaccano al comma precedente invece di diventare commi;
     - compito 4: perché `solo_immagini` è un elenco fisso (dal contratto) e non dedotto dal testo;
     - compito 5: perché gli artt. 233–234 hanno `sezione=None`; perché i test sul file vero confrontano con
       `TITOLI_VALIDI`/`ALLEGATI_VALIDI` e conteggi indipendenti, non con l'output del parser.
3. **Controllare le PR #1 e #2** (`gh pr view 1 --comments`, `gh pr view 2 --comments`) e rispondere ai
   commenti di Federica e Gabriele con `superpowers:receiving-code-review`.
4. **Prima della PR del parser**: `superpowers:requesting-code-review` (la revisione finale di oggi è stata
   un'auto-revisione) e `superpowers:finishing-a-development-branch`. La PR va aperta **dopo il merge della
   #2** (o con base `retrieval/mock-cerca-normativa`), da decidere con Diego. Non aprire la PR senza il suo ok.
5. **Decisione aperta**: in `docs/requisiti.md` (file condiviso) la riga 23 "Testo vigente del D.Lgs. 81/2008
   da Normattiva; data di vigenza nel README" è soddisfatta ma non spuntata. Va chiesto a Diego; se dice sì,
   su un branch `docs/...` con una PR a parte.
6. Dopo i merge: cancellare i registri `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/` e
   `.superpowers/sdd/2026-12-01-parse-piano/`.

## Decisioni prese durante l'esecuzione del parser (dal registro)

- **Accenti dopo un'elisione.** La regola del piano saltava le parole precedute da un apostrofo di elisione:
  ~290 casi (`l'attivita'` 107 volte, `l'intensita'`, `l'unita'`, `c'e'`...). Ora si esclude solo l'apostrofo
  **di apertura** (non preceduto da lettera). Verificato sul file: nessuna parola persa rispetto al piano.
- **Articoli abrogati: 6, non 8** (103, 166, 171, 179, 265, 303). Il design diceva 8 per un errore di conteggio;
  gli altri "ABROGATO" sono commi abrogati di articoli vigenti. Il test usa l'elenco esatto.
- **Punto finale tolto dai nomi dei livelli** ("Ponteggi in legname e altre opere provvisionali.").
- **Nomi degli allegati corretti a mano: 4** (il piano ne prevedeva 2): XLIII-ter (`None`), XLIX, più XXVIII
  (refuso "Dl" dell'originale) e XXII ("Contenuti minimi del Pi.M.U.S.", sigla mista).
- **Controllo degli apostrofi rimasti** reso più severo: vede anche le parole di una lettera (`e'`).
- Lo script `task-start` della skill non riconosce le intestazioni "Compito N" (vuole "Task N"): brief letti
  direttamente dal piano. Per i prossimi piani usare intestazioni `### Task N: ...`.

### Minori rimandati (dalla revisione finale del parser)

- `leggi_allegato` toglie sempre la prima riga dando per scontato che sia "ALLEGATO X": vero per tutti i 55
  oggi, ma il codice non lo verifica.
- I commi abrogati con `<num>` restano commi con testo "COMMA ABROGATO DAL ...": decidere in `chunk.py`.

### Minori rimandati dal mock (servono per la `cerca_normativa` vera)

- Manca un `try/except` di sicurezza attorno a tutta `cerca_normativa`: nella versione vera (Qdrant,
  embedding) servirà per garantire "mai eccezioni".
- La query viene restituita anche se non è serializzabile in JSON (es. `bytes`); da MCP arrivano solo valori JSON.

## Scoperte che servono per `chunk.py` (compito 4)

- `from retrieval.ingest.parse import leggi_decreto, PERCORSO_PREDEFINITO`: niente file intermedi.
- **Commi lunghissimi** (29 oltre i 2.000 caratteri; art. 2 c.1 = 10.124): dividerli per lettera, che il
  parser fornisce già separate (`Comma.lettere`); il testo del comma con lettere è l'introduzione.
- Alcune lettere sono **dentro il testo** del comma, senza struttura nell'XML (es. art. 37 c.11:
  "contenuti minimi:a) ... b) ..."): se il comma è lungo andranno divise dal testo.
- Da decidere cosa indicizzare: 6 articoli abrogati (rubrica vuota, nessun comma), commi "COMMA ABROGATO",
  allegato XXXIX abrogato, 7 allegati `solo_immagini` (alcuni hanno comunque un titolo o una didascalia).
- Allegati: testo intero con gli a capo che separano i punti; `nome` è `None` per 9 allegati (iniziano con
  "A.", "Parte", una tabella, o sono solo immagini/abrogati).
- `comma.numero` è `None` solo per l'art. 211 (comma unico senza numero).

## Prossimo passo

Compito 4 di CLAUDE.local.md: `retrieval/ingest/chunk.py`. Prima `superpowers:brainstorming` (dimensione dei
frammenti, divisione per lettera, intestazione del frammento, cosa saltare), poi `superpowers:writing-plans`.

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- Skill superpowers, **in sessione** (niente subagenti). Con executing-plans: **pausa alla fine di ogni
  compito** con 2-3 domande di verifica, una alla volta (la sua richiesta prevale sull'"esecuzione continua"
  della skill), salvo quando chiede esplicitamente di saltarle o di finire tutto.
- Prima di scrivere codice che legge il file vero, **guardare i dati** (conteggi, casi irregolari): oggi ha
  scoperto 3 errori del piano (accenti dopo elisione, abrogati 6 e non 8, 2 nomi di allegati).
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -v` (venv `.venv`, pytest 9.2); comando di
  controllo del parser: `.venv/Scripts/python -m retrieval.ingest.parse --articolo N`.
- Nota tecnica: per scrivere file con regex, `\n` o apostrofi usare gli strumenti Write/Edit, non heredoc in
  Bash (un heredoc con apostrofi ha rotto un comando il 2026-12-01; senza effetti, perché non è partito).

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima, in quest'ordine:
CLAUDE.local.md, retrieval/docs/HANDOFF.md e la sezione "Ingestion" di retrieval/README.md.
Siamo sul branch retrieval/parsing-normattiva (pushato, PR non ancora aperta). Fai git fetch e dimmi se Federica
o Gabriele hanno pushato qualcosa o commentato/approvato le PR #1 e #2
(gh pr view 1 --comments e gh pr view 2 --comments).

Il parser è finito (6 compiti, 98 test), ma senza le domande di verifica.
Oggi, in sessione e passo per passo:
1. Lanciamo il comando di controllo sull'art. 37 e lo confrontiamo insieme con Normattiva.
2. Fammi le domande di verifica elencate nell'HANDOFF (prima quelle del mock, poi quelle
   del parser), UNA ALLA VOLTA: aspetta la mia risposta e correggimi prima di passare oltre.
3. Se ci sono commenti sulle PR: superpowers:receiving-code-review.
4. Poi superpowers:brainstorming per retrieval/ingest/chunk.py, spiegandomi le alternative.

Prima di ogni passo spiegami cosa facciamo e perché, con le alternative scartate.
```

## Squadra

- Federica (agente, MCP, registro): al 2026-12-01 sera **nessun commit** su `origin/agent/mock-chat`; è
  revisore delle PR #1 e #2. Il mock è pronto per lei: `from retrieval.search import cerca_normativa`.
- Gabriele (app): 3 commit su `origin/app/mock-interfaccia` (FastAPI, interfaccia web, Dockerfile), nessuna
  novità il 2026-12-01; è revisore della PR #1.
- Le modifiche a `docs/` (file condivisi) passano da una PR separata.

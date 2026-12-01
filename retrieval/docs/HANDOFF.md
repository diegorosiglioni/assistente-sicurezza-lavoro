# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-01**, fine della terza sessione. Consegna del progetto: 16 dicembre 2026.

## Dove siamo

| Cosa | Stato |
|---|---|
| Download del D.Lgs. 81/2008 vigente + ricognizione della struttura | **fatto** (`data/raw/`) |
| Contratto `cerca_normativa` | **in `main`**: PR #1 unita da Federica il 2026-12-01 (merge commit `930b065`) |
| Mock di `cerca_normativa` | **in `main`**: PR #2 unita da Federica il 2026-12-01 (merge commit `bb878bc`) |
| Parser `retrieval/ingest/parse.py` (compito 3) | **fatto ma con 1 correzione critica da fare** (sotto): 98 test verdi, branch `retrieval/parsing-normattiva` **pushato**, PR **non ancora aperta** |
| `docker compose build ingest` | verificato il 2026-12-01 (Dockerfile ancora segnaposto); `.env` creato da `.env.example` |

Su entrambe le PR GitHub non registra nessuna revisione, solo il merge: probabilmente Federica approva
senza premere "Submit review". Per la PR del parser chiederle di inviare la revisione prima del merge.

### Branch `retrieval/parsing-normattiva`

Creato da `retrieval/mock-cerca-normativa`. Poiché la #2 è stata unita con un **merge commit**, il branch
**non va riallineato**: la PR verso `main` mostra solo i suoi commit (base attuale `feb2918`).

- `29f0f21` design del parser (approvato)
- `68c85ad` piano di implementazione
- `fc50705` compito 1: pulizia del testo e accenti (`ingest/testo.py`)
- `55ca4a2` compito 2: dataclass e intestazioni di titoli, capi, sezioni
- `c824822` compito 3: articoli, commi e lettere (`leggi_articolo`)
- `0f6d486` compito 4: allegati (`leggi_allegato`)
- `48758cd` compito 5: `leggi_decreto` sul file vero (11 test sul file vero)
- `6f32040` compito 6: comando di controllo e README
- `ff865df`, `7b96cfb` e il commit di questo handoff

Risultato sul file vero (`.venv/Scripts/python -m retrieval.ingest.parse --articolo 37`): 14 titoli,
321 articoli (6 abrogati), 1.102 commi, 1.074 lettere, 55 allegati (1 abrogato, 7 solo immagini),
un solo avviso, corretto: Titolo IX, Capo II apre la Sezione II senza una Sezione I.

## Revisione del reviewer separato (2026-12-01): "Con correzioni"

Fatta con `superpowers:requesting-code-review` (subagente in sola lettura) su `feb2918..7b96cfb`.
Il reviewer ha verificato sul file vero: nessuna parola persa nella parte strutturale (confronto parola per
parola), note AGGIORNAMENTO sempre in fondo, 195 forme di accento tutte corrette, 58 gruppi
titolo/capo/sezione corretti, tutte le decisioni ("Ruling") fondate.

### CRITICO, da correggere prima della PR (verificato anche da Claude sul file)

**`testo.py`, `_RINVIO_NOTA`: cancella un numero di legge.** Nell'art. 138, comma 2 l'XML dice
"non superiore a `((20))` centimetri": qui `((20))` è una **modifica** (il valore è stato cambiato in 20),
non un rinvio a nota. La regex `\(\(\d+\)\)` lo toglie e il parser produce "non superiore a centimetri".
Le altre 20 occorrenze di `((N))` sono a fine riga (dopo `.` o `;`); questa è l'unica seguita da testo.

Correzione proposta (da fare **in TDD, insieme a Diego**):
1. test in `test_testo.py`: `pulisci_testo("non superiore a ((20)) centimetri.") == "non superiore a 20 centimetri."`,
   più un test che conferma che `"cura. ((15))"` perde ancora il rinvio;
2. test di regressione in `test_parse_decreto.py`: `"non superiore a 20 centimetri"` nel comma 2 dell'art. 138;
3. vederli fallire, poi cambiare la regex in `\(\(\d+\)\)(?![ \t]*\w)` (si toglie solo se sulla stessa riga
   non segue una parola); suite verde; commit `retrieval: non cancella i numeri modificati tra ((...))`;
4. ricontrollare sul file che le altre 20 occorrenze siano ancora tolte.

### Minori (rimandati o da decidere)

- Rinvii a nota tra parentesi **singole** a fine comma, es. `"... cibernetico. (6) (9)"` (18 nei commi, 4 negli
  allegati): rinviano a note tolte. Toglierli negli articoli o decidere in `chunk.py`.
- `leggi_allegato` toglie sempre la prima riga senza controllarla (oggi tutte e 55 iniziano con "Allegato"):
  aggiungere una guardia con avviso.
- Oltre ai 7 commi "COMMA ABROGATO" c'è una **lettera** abrogata con `<num>` (art. 41 c.2 `e-bis`): per `chunk.py`.
- `test_testo_pulito` non vede apostrofi dopo una vocale già accentata (refuso originale `dell'attivita''` →
  `dell'attività'`): aggiungerlo alle eccezioni o allargare la classe a `[aeiouàèéìòù]`.
- Il punto critico 1 (livelli finti) è testato solo sui titoli: aggiungere un test sui 58 gruppi
  titolo/capo/sezione o su qualche capo/sezione in più.
- 40 spazi prima della punteggiatura (`centimetri .`) e 9 `...` da `((...))`: innocui.
- Il design (§5.1) dice ancora "8 articoli abrogati": aggiungere una riga di errata (sono 6).

## Cose da fare nella prossima sessione, in ordine

1. **Correggere il problema critico** (sopra), in TDD, spiegando prima cosa e perché.
2. Decidere con Diego quali **minori** correggere ora (consigliati: guardia su `leggi_allegato`, test sui gruppi
   titolo/capo/sezione, errata del design) e quali lasciare a `chunk.py`.
3. **Confrontare con Normattiva** l'art. 37 (passo 4 del compito 6) e l'**art. 138** (quello del problema critico),
   con il comando di controllo.
4. `superpowers:finishing-a-development-branch`, poi **aprire la PR** del parser verso `main` (revisore
   Federica, che deve premere "Submit review"). Non aprirla senza l'ok di Diego.
5. **Domande di verifica**, una alla volta, aspettando la risposta:
   - **mock** (le 1–3 sono fatte): perché `type(k) is int` e non `isinstance`; perché `titolo` + `allegato`
     insieme è `PARAMETRI_NON_VALIDI` e non `NESSUN_RISULTATO`; perché la normalizzazione dei filtri avviene
     prima di tutti i controlli; come le parole chiave nascoste fanno trovare l'art. 73 senza mai comparire nel
     `testo`; perché "quanto dura il corso per il carrello" deve dare `NESSUN_RISULTATO`;
   - **parser** (saltate il 2026-12-01 su richiesta di Diego): compito 1, perché i rinvii `((15))` si tolgono
     prima dei marcatori e perché la regola degli accenti esclude l'apostrofo di apertura ma non quello di
     elisione; compito 2, perché un `<chapter>` può aprire due livelli e perché `Posizione` è `frozen`;
     compito 3, perché l'ordine dei controlli sui paragrafi senza `<num>` conta e perché le lettere isolate si
     riattaccano al comma precedente; compito 4, perché `solo_immagini` è un elenco fisso; compito 5, perché gli
     artt. 233–234 hanno `sezione=None` e perché i test sul file vero confrontano con valori indipendenti dal
     parser. In più: perché il problema dell'art. 138 è sfuggito ai test.
6. Poi `superpowers:brainstorming` per `retrieval/ingest/chunk.py` (compito 4).
7. **Decisione aperta**: spuntare la riga 23 di `docs/requisiti.md` (file condiviso, PR a parte), da chiedere a Diego.
8. Dopo il merge del parser: cancellare `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/` e
   `.superpowers/sdd/2026-12-01-parse-piano/`.

## Decisioni prese durante l'esecuzione del parser (dal registro)

- **Accenti dopo un'elisione.** La regola del piano saltava ~290 parole (`l'attivita'` 107 volte, `c'e'`...).
  Ora si esclude solo l'apostrofo **di apertura**. Il reviewer l'ha giudicato un miglioramento vero.
- **Articoli abrogati: 6, non 8** (103, 166, 171, 179, 265, 303): il design aveva un errore di conteggio.
- **Punto finale tolto dai nomi dei livelli** ("Ponteggi in legname e altre opere provvisionali.").
- **Nomi degli allegati corretti a mano: 4** (XXII, XXVIII, XLIII-ter, XLIX) invece di 2.
- **Controllo degli apostrofi rimasti** più severo (vede anche `e'`), anche se non vede quelli dopo una vocale
  già accentata (vedi Minori).
- Lo script `task-start` della skill vuole intestazioni "Task N": nei prossimi piani usare `### Task N: ...`.

Registri completi (locali, ignorati da git): `.superpowers/sdd/2026-12-01-parse-piano/progress.md` e
`.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/progress.md`.

### Minori rimandati dal mock (servono per la `cerca_normativa` vera)

- Manca un `try/except` di sicurezza attorno a tutta `cerca_normativa` (garantire "mai eccezioni").
- La query viene restituita anche se non è serializzabile in JSON (da MCP arrivano solo valori JSON).

## Scoperte che servono per `chunk.py` (compito 4)

- `from retrieval.ingest.parse import leggi_decreto, PERCORSO_PREDEFINITO`: niente file intermedi. Nel
  container il percorso andrà letto da una variabile d'ambiente (regola 7 di CLAUDE.md), non da `__file__`.
- **Commi oltre 2.000 caratteri: 7** (art. 3 c.2, 11 c.4-bis, 14 c.1, 18 c.3, 19 c.1, 29 c.4, 237 c.1); art. 2
  c.1 ha le lettere separate (10.124 caratteri in totale). Dividere per lettera dove ci sono (`Comma.lettere`).
- **Lettere scritte dentro il testo**, non separate nell'XML: art. 19 c.1, art. 37 c.11, art. 237 c.1,
  art. 250 c.2 (19 c.1 = 2.358 e 237 c.1 = 2.903 caratteri): serve un piano B (dividere per `;` o per lunghezza).
- Da decidere cosa indicizzare: 6 articoli abrogati (rubrica vuota, nessun comma), 7 commi "COMMA ABROGATO",
  1 lettera abrogata (art. 41 c.2 `e-bis`), allegato XXXIX abrogato, 7 allegati `solo_immagini`.
- Allegati: testo intero con gli a capo che separano i punti; alcuni hanno più punti sulla stessa riga
  (Allegato II); `nome` è `None` per 9 allegati.
- `comma.numero` è `None` solo per l'art. 211 (comma unico senza numero).

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- Skill superpowers, **in sessione** (niente subagenti per il lavoro; il reviewer separato in sola lettura
  va bene, Diego l'ha chiesto). Con executing-plans: **pausa alla fine di ogni compito** con 2-3 domande di
  verifica, una alla volta, salvo quando chiede di saltarle o di finire tutto.
- Prima di scrivere codice che legge il file vero, **guardare i dati**: il 2026-12-01 ha scoperto 3 errori del
  piano; il reviewer ne ha trovato un quarto (art. 138) che i test non vedevano.
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -v` (venv `.venv`, pytest 9.2); comando di controllo
  `.venv/Scripts/python -m retrieval.ingest.parse --articolo N`; per stampare accenti in Git Bash
  `PYTHONIOENCODING=utf-8`.
- Per scrivere file con regex, `\n` o apostrofi usare gli strumenti Write/Edit, non heredoc in Bash.

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima, in quest'ordine:
CLAUDE.local.md e retrieval/docs/HANDOFF.md (soprattutto "Revisione del reviewer separato"
e "Cose da fare nella prossima sessione"). Siamo sul branch retrieval/parsing-normattiva
(pushato, PR non ancora aperta; le PR #1 e #2 sono già in main). Fai git fetch e dimmi se
Federica o Gabriele hanno pushato qualcosa di nuovo.

Oggi, in sessione e passo per passo:
1. Correggiamo il problema CRITICO trovato dal reviewer (art. 138 c.2: "((20))" cancellato
   da pulisci_testo) con superpowers:test-driven-development: spiegami prima cosa e perché,
   poi test che fallisce, correzione, suite verde
   (.venv/Scripts/python -m pytest retrieval/tests -v), verifica sul file vero.
2. Proponimi quali minori del reviewer correggere ora e quali lasciare a chunk.py; decido io.
3. Confrontiamo insieme con Normattiva gli artt. 37 e 138 (comando di controllo).
4. superpowers:finishing-a-development-branch e PR del parser verso main: non aprirla senza il mio ok.
5. Domande di verifica dell'HANDOFF (mock e parser), UNA ALLA VOLTA, aspettando la mia risposta.
6. Se resta tempo: superpowers:brainstorming per retrieval/ingest/chunk.py.

Prima di chiudere aggiorna HANDOFF.md e CLAUDE.local.md.
```

## Squadra

- Federica (agente, MCP, registro): ha unito le PR #1 e #2 il 2026-12-01 (senza revisione registrata). Il mock
  è su `main`: `from retrieval.search import cerca_normativa`.
- Gabriele (app): branch `origin/app/mock-interfaccia` (FastAPI, interfaccia web, Dockerfile).
- Le modifiche a `docs/` (file condivisi) passano da una PR separata.

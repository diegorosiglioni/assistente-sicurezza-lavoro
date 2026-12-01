# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-01**, fine della quarta sessione. Consegna del progetto: 16 dicembre 2026.

## Dove siamo

| Cosa | Stato |
|---|---|
| Download del D.Lgs. 81/2008 vigente + ricognizione della struttura | **fatto** (`data/raw/`) |
| Contratto `cerca_normativa` | **in `main`**: PR #1 unita da Federica il 2026-12-01 (merge commit `930b065`) |
| Mock di `cerca_normativa` | **in `main`**: PR #2 unita da Federica il 2026-12-01 (merge commit `bb878bc`) |
| Parser `retrieval/ingest/parse.py` (compito 3) | **finito e rivisto due volte**: 123 test verdi, artt. 37 e 138 identici a Normattiva; branch **pushato** (22 commit verso `main`, nessun conflitto). **PR non ancora aperta**: Diego non ha ancora dato l'ok |
| `docker compose build ingest` | verificato il 2026-12-01 (Dockerfile ancora segnaposto); `.env` creato da `.env.example` |

Su entrambe le PR GitHub non registra nessuna revisione, solo il merge: probabilmente Federica approva
senza premere "Submit review". Per la PR del parser chiederle di inviare la revisione prima del merge.

### Branch `retrieval/parsing-normattiva`

Creato da `retrieval/mock-cerca-normativa`. Poiché la #2 è stata unita con un **merge commit**, il branch
**non va riallineato**: la PR verso `main` mostra solo i suoi commit e si unisce senza conflitti.

- `29f0f21` design, `68c85ad` piano, `fc50705`…`6f32040` compiti 1–6 (terza sessione)
- quarta sessione (correzioni dalle due revisioni):
  - `aa96569` `((N))` tolto solo se esiste la nota N (problema critico, art. 138 e Allegato I-bis)
  - `6a88433` + `1a3ffcd` intestazione degli allegati controllata (esattamente "Allegato N"), avviso se manca
  - `0cc3f3d` controllo degli apostrofi anche dopo vocale accentata (refuso dell'Allegato XXXV)
  - `e04f159` test di capi e sezioni su 7 articoli
  - `13c104e` errata del design e README
  - `19d6bd6` rubrica con le note; `831b13f` i `((N))` tenuti come valori vanno negli avvisi; `d630d24` riordino

Risultato sul file vero (`.venv/Scripts/python -m retrieval.ingest.parse --articolo 37`): 14 titoli,
321 articoli (6 abrogati), 1.102 commi, 1.074 lettere, 55 allegati (1 abrogato, 7 solo immagini),
**3 avvisi, tutti corretti**: Titolo IX, Capo II apre la Sezione II senza una Sezione I; `((20))` nell'art. 138
e `((5))` nell'Allegato I-bis tenuti come valori (non hanno nota).

## Revisioni del parser

**Prima revisione** (`feb2918..7b96cfb`, verdetto "Con correzioni"): nessuna parola persa nella parte
strutturale, 195 forme di accento corrette, 58 gruppi titolo/capo/sezione corretti. Un problema critico:
`((20))` dell'art. 138 c.2 cancellato ("non superiore a centimetri").

**Come è stato corretto (e perché non con la regex proposta).** Il reviewer proponeva di togliere `((N))` solo
se sulla stessa riga non segue una parola (`(?![ \t]*\w)`). Guardando tutte le 21 occorrenze nel corpo è
emerso un secondo caso: nella tabella dell'**Allegato I-bis** (patente a crediti, fattispecie 21) `((5))` è un
valore da solo nella sua cella, seguito da un a capo, e quella regex l'avrebbe cancellato. Regola adottata:
**un rinvio rimanda a una nota che esiste**. `((N))` si toglie solo se l'articolo o allegato ha la nota
`AGGIORNAMENTO (N)` (`testo.numeri_note`, parametro `note` di `pulisci_testo`); negli articoli le note stanno
fuori dai commi, quindi si cercano sull'articolo intero. Sul file: 19 rinvii tolti, 2 valori tenuti (e segnalati
negli avvisi con `testo.valori_modificati`). Limite noto: un valore uguale al numero di una nota dello stesso
elemento verrebbe tolto (oggi non succede).

**Seconda revisione mirata** (`125d57e..13c104e`, verdetto "Pronto per il merge: Sì"): nessun critico né
importante; 5 minori, tutti corretti (`1a3ffcd`, `19d6bd6`, `831b13f`, `d630d24` e questo handoff).

**Confronto con Normattiva** (2026-12-01, pagina HTML del sito, normalizzazione neutra su entrambi i lati,
confronto parola per parola con `difflib`): art. 138 identico (168 parole), art. 37 identico (1.456 parole;
3 differenze solo apparenti, spazi dove sul sito c'è un link). Normattiva: ultimo aggiornamento 14/11/2026.

### Minori rimasti (decisi con Diego)

- Rinvii a nota tra parentesi **singole** a fine comma, es. `"... salute. (14)"` (18 nei commi, 4 negli
  allegati): **dopo la PR**, in un branch piccolo prima di `chunk.py`. Si può usare lo stesso criterio delle
  note, ma prima va fatta l'analisi dei dati (un `(1)` può essere testo vero).
- Lettera abrogata con `<num>` (art. 41 c.2 `e-bis`), oltre ai 7 commi "COMMA ABROGATO": **in `chunk.py`**.
- 40 spazi prima della punteggiatura (`centimetri .`) e 9 `...` da `((...))`: **lasciati** (innocui; `...` indica
  testo soppresso, come su Normattiva).

## Cose da fare, in ordine

1. **PR del parser** verso `main`: mostrare a Diego la bozza e aprirla **solo dopo il suo ok**. Bozza pronta
   (locale, ignorata da git): `.superpowers/sdd/2026-12-01-parse-piano/pr-descrizione.md`. Titolo proposto
   `retrieval: parser del D.Lgs. 81/2008 da Normattiva (parse.py)`, revisore `federicacanton25` (che deve
   premere "Submit review"). Comando: `gh pr create --base main --head retrieval/parsing-normattiva
   --reviewer federicacanton25 --title "..." --body-file <bozza>`. Prima ricontrollare test e numeri
   (la bozza dice 123 test e 3 avvisi).
2. **Domande di verifica**, una alla volta, aspettando la risposta:
   - **mock** (le 1–3 sono fatte; la 4 è stata **posta il 2026-12-01 ma Diego non ha ancora risposto**: ripartire
     da lì): perché `type(k) is int` e non `isinstance` (`search.py:100`; con `isinstance`, `k=True` passerebbe
     come `k=1` perché `bool` è sottoclasse di `int`);
     perché `titolo` + `allegato` insieme è `PARAMETRI_NON_VALIDI` e non `NESSUN_RISULTATO`; perché la
     normalizzazione dei filtri avviene prima di tutti i controlli; come le parole chiave nascoste fanno trovare
     l'art. 73 senza mai comparire nel `testo`; perché "quanto dura il corso per il carrello" deve dare
     `NESSUN_RISULTATO`;
   - **parser**: compito 1, perché i `((N))` si trattano prima dei marcatori e perché la regola degli accenti
     esclude l'apostrofo di apertura ma non quello di elisione; compito 2, perché un `<chapter>` può aprire due
     livelli e perché `Posizione` è `frozen`; compito 3, perché l'ordine dei controlli sui paragrafi senza
     `<num>` conta e perché le lettere isolate si riattaccano al comma precedente; compito 4, perché
     `solo_immagini` è un elenco fisso; compito 5, perché gli artt. 233–234 hanno `sezione=None` e perché i test
     sul file vero confrontano con valori indipendenti dal parser;
   - **correzione di oggi**: perché il problema dell'art. 138 è sfuggito ai test; perché la regex del reviewer
     non bastava; perché a metà correzione la suite era verde anche se l'art. 137 finiva con "6".
3. `superpowers:brainstorming` per `retrieval/ingest/chunk.py` (compito 4).
4. Branch piccolo per i rinvii a parentesi singole (vedi Minori rimasti).
5. **Decisione aperta**: spuntare la riga 23 di `docs/requisiti.md` (file condiviso, PR a parte), da chiedere a Diego.
6. Dopo il merge del parser: cancellare `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/` e
   `.superpowers/sdd/2026-12-01-parse-piano/`.

## Decisioni prese durante l'esecuzione del parser (dal registro)

- **Accenti dopo un'elisione.** La regola del piano saltava ~290 parole (`l'attivita'` 107 volte, `c'e'`...).
  Ora si esclude solo l'apostrofo **di apertura**. Il reviewer l'ha giudicato un miglioramento vero.
- **Articoli abrogati: 6, non 8** (103, 166, 171, 179, 265, 303): errata aggiunta nel design.
- **Punto finale tolto dai nomi dei livelli** ("Ponteggi in legname e altre opere provvisionali.").
- **Nomi degli allegati corretti a mano: 4** (XXII, XXVIII, XLIII-ter, XLIX) invece di 2.
- **Controllo degli apostrofi rimasti** più severo: vede anche `e'` e le vocali già accentate; unica eccezione
  nuova il refuso dell'originale `dell'attivita''` (Allegato XXXV).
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
- **Lettere scritte dentro il testo**, non separate nell'XML: art. 19 c.1, art. 37 c.11 (`minimi:a)`, senza
  spazio già nell'XML), art. 237 c.1, art. 250 c.2 (19 c.1 = 2.358 e 237 c.1 = 2.903 caratteri): serve un
  piano B (dividere per `;` o per lunghezza).
- Da decidere cosa indicizzare: 6 articoli abrogati (rubrica vuota, nessun comma), 7 commi "COMMA ABROGATO",
  1 lettera abrogata (art. 41 c.2 `e-bis`), allegato XXXIX abrogato, 7 allegati `solo_immagini`.
- Allegati: testo intero con gli a capo che separano i punti; alcuni hanno più punti sulla stessa riga
  (Allegato II); `nome` è `None` per 9 allegati. Le tabelle (es. Allegato I-bis) arrivano una cella per riga.
- `comma.numero` è `None` solo per l'art. 211 (comma unico senza numero).

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- Skill superpowers, **in sessione** (niente subagenti per il lavoro; il reviewer separato in sola lettura
  va bene, Diego l'ha chiesto). Con executing-plans: **pausa alla fine di ogni compito** con 2-3 domande di
  verifica, una alla volta, salvo quando chiede di saltarle o di finire tutto.
- Prima di scrivere codice che legge il file vero, **guardare i dati**: il 2026-12-01 ha scoperto 3 errori del
  piano; il reviewer ne ha trovato un quarto (art. 138) e guardando i dati ne è emerso un quinto (Allegato I-bis)
  che la correzione proposta non avrebbe coperto.
- Nei test di regressione aggiunti dopo il codice: provare a **rompere apposta** il codice per vederli fallire.
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -v` (venv `.venv`, pytest 9.2); comando di controllo
  `.venv/Scripts/python -m retrieval.ingest.parse --articolo N`; per stampare accenti in Git Bash
  `PYTHONIOENCODING=utf-8`.
- Per scrivere file con regex, `\n` o apostrofi usare gli strumenti Write/Edit, non heredoc in Bash. Python su
  Windows scrive i file con CRLF: dopo uno script che riscrive un file, riportarlo a LF.
- Normattiva: lo strumento di lettura web taglia le pagine e l'estensione Chrome non era collegata; per un
  confronto parola per parola scaricare l'HTML con `curl` in una cartella temporanea e leggere
  `<div class="bodyTesto">` (attenzione: i link spezzano `dell'<a>articolo`). Confronto di tutti i 321 articoli
  possibile, ma sono 321 richieste al sito: non fatto senza l'ok di Diego.

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima, in quest'ordine:
CLAUDE.local.md e retrieval/docs/HANDOFF.md (soprattutto "Dove siamo" e "Cose da fare").
Siamo sul branch retrieval/parsing-normattiva (pushato, PR del parser NON ancora aperta).
Fai git fetch e dimmi se Federica o Gabriele hanno pushato qualcosa di nuovo.

Oggi, in sessione e passo per passo:
1. Ricontrolla test e numeri, mostrami la bozza della PR del parser
   (.superpowers/sdd/2026-12-01-parse-piano/pr-descrizione.md) e aprila solo dopo il mio ok.
2. Domande di verifica dell'HANDOFF, UNA ALLA VOLTA, aspettando la mia risposta:
   si riparte dalla 4 del mock (type(k) is int), poi parser e correzione dell'art. 138.
3. superpowers:brainstorming per retrieval/ingest/chunk.py (compito 4), poi
   superpowers:writing-plans; non scrivere codice prima che io approvi il design.

Prima di chiudere aggiorna HANDOFF.md e CLAUDE.local.md.
```

## Squadra

- Federica (agente, MCP, registro): ha unito le PR #1 e #2 il 2026-12-01 (senza revisione registrata). Il mock
  è su `main`: `from retrieval.search import cerca_normativa`.
- Gabriele (app): branch `origin/app/mock-interfaccia` (FastAPI, interfaccia web, Dockerfile).
- Le modifiche a `docs/` (file condivisi) passano da una PR separata.

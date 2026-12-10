# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-11-30**, fine della seconda sessione. Consegna del progetto: 16 dicembre 2026.

## Dove siamo

| Cosa | Stato |
|---|---|
| Download del D.Lgs. 81/2008 vigente + ricognizione della struttura | **fatto** (`data/raw/`) |
| Bozza di modifica del contratto `cerca_normativa` | **fatta e pushata** sul branch `docs/contratto-cerca-normativa`, **PR non ancora aperta** |
| Mock di `cerca_normativa` | **fatto**: compiti 1–6 del piano, 47 test verdi, pushato su `retrieval/mock-cerca-normativa`, **PR non ancora aperta** |
| Revisione finale del branch del mock | fatta come **auto-revisione** (niente subagenti): nessun problema critico o importante, 3 minori rimandati (sotto) |

### Branch e commit (tutti pushati su `origin`)

- `retrieval/mock-cerca-normativa`:
  - `11e7dfe` testo vigente del D.Lgs. 81/2008 da Normattiva
  - `0fe9d13` design e piano del mock
  - `1402227` compito 1: scheletro di `search.py` con titoli e allegati validi
  - `28155c3`, `ccdd927` handoff della prima sessione
  - `6b03f21` compito 2: validazione dei parametri (`PARAMETRI_NON_VALIDI`)
  - `7577220` compito 3: filtri `titolo`/`allegato` (`FILTRO_NON_VALIDO`)
  - `e827e98` compito 4: corpus di 10 commi veri e ricerca per parole in comune
  - `a2d7428` compito 5: soglia di punteggio (`NESSUN_RISULTATO`)
  - `7817792` compito 6: guasto simulato (`SERVIZIO_NON_DISPONIBILE`) e README
  - più il commit di questo handoff
- `docs/contratto-cerca-normativa` (da `main`): `eb8c9b3`, sezione 1 di `docs/contratti.md` allineata al
  testo vigente.

**Per ripartire:** incollare il prompt della sezione "Prompt per ripartire", verso la fine di questo file.

### Documenti da leggere per ripartire

1. `retrieval/docs/2026-11-30-mock-cerca-normativa-design.md`: design approvato (rev. 2)
2. `retrieval/docs/2026-11-30-mock-cerca-normativa-piano.md`: piano, tutto spuntato
3. `retrieval/README.md`: come si usa il mock, cosa è finto, un esempio per ogni errore, query di valutazione
4. `data/raw/README.md`: provenienza del testo e **tutte le scoperte sulla struttura dell'XML**
5. `docs/contratti.md` **sul branch `docs/contratto-cerca-normativa`** (`git show docs/contratto-cerca-normativa:docs/contratti.md`)
6. Registro di avanzamento con tutte le decisioni ("Ruling") prese durante l'esecuzione (locale, ignorato da git):
   `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/progress.md`

## Cose da fare insieme all'inizio della prossima sessione

La seconda sessione è stata eseguita di fila su richiesta di Diego ("finisci tutto"), quindi mancano le
pause previste:

1. **Rileggere i 10 testi del corpus** in `retrieval/search.py` (`_FRAMMENTI`). Sono stati generati
   dall'XML con uno script usa e getta, non ricopiati a mano: i commi degli articoli sono interi; per gli
   allegati si è preso il punto 1.1 dell'Allegato VI (fino a "in modo sicuro.") e il punto 1 dell'Allegato
   XXXIII ("CARATTERISTICHE DEL CARICO", fino a "in caso di urto.").
2. **Domande di verifica** ancora senza risposta:
   - compito 1: perché la fixture `autouse` in `conftest.py`; perché le costanti sono scritte a mano e
     `"III"` non è un allegato valido; cosa scopre `len(set(...))` che `len(...)` non vede;
   - compiti 2–6: perché `type(k) is int` e non `isinstance`; perché `titolo` + `allegato` insieme è
     `PARAMETRI_NON_VALIDI` e non `NESSUN_RISULTATO`; perché la normalizzazione dei filtri avviene prima di
     tutti i controlli; come le parole chiave nascoste fanno trovare l'art. 73 senza mai comparire nel
     `testo`; perché "quanto dura il corso per il carrello" deve dare `NESSUN_RISULTATO`.
3. **Prima delle PR**: `superpowers:requesting-code-review` e `superpowers:finishing-a-development-branch`
   (come da CLAUDE.local.md). Poi aprire due PR separate: il contratto (`docs/...`, da far approvare a
   Federica) e il mock (`retrieval/...`). Il mock rispetta il contratto **della bozza**: le due PR vanno
   insieme.
4. Dopo la PR, cancellare il registro `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/`.
5. **Decisione aperta**: in `docs/requisiti.md` (file condiviso) la riga 23 "Testo vigente del D.Lgs. 81/2008
   da Normattiva; data di vigenza nel README" è già soddisfatta (`data/raw/README.md`) ma non spuntata.
   Per la regola 1 di CLAUDE.md va chiesto a Diego; se dice sì, va su un branch `docs/...` con una PR a parte
   (o insieme alla PR del contratto, che è già un branch `docs/`).

## Decisioni prese durante l'esecuzione (dal registro)

- Validazione: `type(k) is int` (esclude `True`, che in Python è un `int`); query non stringa o vuota →
  `PARAMETRI_NON_VALIDI`; la query torna nella risposta così come è arrivata.
- I filtri vengono normalizzati **prima** di ogni controllo: `""` vale ovunque "nessun filtro". In `filtri`
  va la forma canonica, oppure il valore ricevuto se non è valido (anche un numero, come `titolo=3`).
  `"III"` come allegato suggerisce `3A`/`3B` nel messaggio.
- `_soglia()` usa 0.45 anche per `"nan"`, `"inf"` e la stringa vuota, non solo per `"abc"`.
- `_PAROLE_VUOTE` un po' più ampia dell'elenco minimo del piano (`essere`, `anche`, `non`, `quando`, `dove`, possessivi).
- Ordine dei controlli: parametri → filtri → servizio (guasto simulato) → ricerca → soglia.

### Minori rimandati (dalla revisione finale)

- `_soglia()` sta in mezzo alle costanti, preceduta da 3 righe vuote: è solo l'ordine del modulo.
- Manca un `try/except` di sicurezza attorno a tutta `cerca_normativa`: nel mock non serve, ma nella versione
  vera (Qdrant, embedding) servirà per garantire "mai eccezioni".
- La query viene restituita anche se non è serializzabile in JSON (es. `bytes`). Da MCP arrivano solo valori
  JSON, quindi in pratica non succede.

## Scoperte sul testo che serviranno dopo (parsing e chunking)

Dettagli in `data/raw/README.md`. In breve:
- titoli, capi e sezioni sono `<chapter>` **piatti**: la gerarchia va ricostruita dal testo;
- da scartare: 136 finti commi `((`/`))`, note "AGGIORNAMENTO", `<section>` "Note all'art.";
- accenti scritti come apostrofi (`e'`);
- allegati = un unico blocco di testo, con alcuni solo immagini;
- **commi lunghissimi** (art. 2 c.1 = 10.124 caratteri): "un frammento per comma" non basta, i commi
  lunghi vanno divisi per lettera (oltre il limite di ~512 token dei modelli di embedding).
- Lo script usa e getta del compito 4 (estrazione con `xml.etree`, namespace Akoma Ntoso 3.0, `<article>` →
  `<num>`/`<heading>`/`<paragraph>`, allegati in `<attachment>`) è un buon punto di partenza per `parse.py`.

## Prossimo passo dopo le PR

Compito 3 di CLAUDE.local.md: `retrieval/ingest/parse.py` (Titolo → Capo → Articolo → Comma e allegati).
Prima `superpowers:brainstorming`, poi `superpowers:writing-plans`.

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- Skill superpowers, **in sessione** (niente subagenti). Con executing-plans: **pausa alla fine di ogni
  compito** con 2-3 domande di verifica (la sua richiesta prevale sull'"esecuzione continua" della skill),
  salvo quando chiede esplicitamente di finire tutto.
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -v` (il venv `.venv` è già creato, pytest 9.2).
- Nota tecnica: nella seconda sessione i heredoc passati allo strumento Bash hanno dimezzato le barre
  rovesciate (`\\` → `\`); per testo con `\n` o regex usare lo strumento di modifica dei file.

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima, in quest'ordine:
retrieval/docs/HANDOFF.md, CLAUDE.local.md, retrieval/README.md, il design e il piano in
retrieval/docs/, data/raw/README.md e la sezione 1 di docs/contratti.md sul branch
docs/contratto-cerca-normativa (git show docs/contratto-cerca-normativa:docs/contratti.md).
Controlla il registro .superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/progress.md
e git log per vedere cosa è già fatto. Fai git fetch e dimmi se Federica o Gabriele hanno
pushato qualcosa di nuovo.

Il mock di cerca_normativa è finito (compiti 1-6, 47 test) e pushato, ma senza le pause.
Oggi, in sessione e passo per passo:
1. Mostrami i 10 testi del corpus (_FRAMMENTI in retrieval/search.py) uno alla volta,
   accanto al punto dell'XML da cui vengono, e li controlliamo insieme.
2. Fammi le domande di verifica dei compiti 1-6 elencate nell'HANDOFF, UNA ALLA VOLTA:
   aspetta la mia risposta, correggimi e spiegami cosa non ho capito prima di passare alla
   successiva.
3. Chiedimi se spuntare la riga 23 di docs/requisiti.md (file condiviso).
4. Poi superpowers:requesting-code-review e superpowers:finishing-a-development-branch
   per le due PR (contratto e mock), spiegandomi ogni passo. Non aprire le PR senza il mio ok.
5. Se resta tempo: superpowers:brainstorming per retrieval/ingest/parse.py.

Prima di ogni passo spiegami cosa facciamo e perché, con le alternative scartate.
```

## Squadra

- Federica (agente, MCP, registro): al 2026-11-30 sera **non ha ancora commit** su `origin/agent/mock-chat`.
  Il mock è pronto per lei: `from retrieval.search import cerca_normativa`.
- Gabriele (app): 3 commit su `origin/app/mock-interfaccia` (back-end FastAPI, interfaccia web, Dockerfile).
  La bozza di contratto su `cerca_normativa` non lo tocca.
- Secondo Diego i contratti si possono ancora cambiare liberamente; le modifiche a `docs/` passano comunque
  da una PR separata.

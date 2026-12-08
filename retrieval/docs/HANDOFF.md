# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-08**, fine dell'ottava sessione (PR #4 sul contratto aperta; piano di `chunk.py`
scritto e approvato; **compito 1 di 4 fatto**). Consegna del progetto: 16 dicembre 2026 (**mancano 8 giorni**:
pesare la semplicità).

## Dove siamo

| Cosa | Stato |
|---|---|
| Download del D.Lgs. 81/2008 vigente + ricognizione della struttura | **fatto** (`data/raw/`) |
| Contratto `cerca_normativa` | **in `main`**: PR #1 unita da Federica il 2026-12-01 (merge commit `930b065`). **Attenzione**: la copia nei branch `retrieval/parsing-normattiva` e `retrieval/chunking` è **vecchia** (vedi sotto) |
| Contratto: formati di lettere e parti | **PR #4** aperta il 2026-12-08: <https://github.com/diegorosiglioni/assistente-sicurezza-lavoro/pull/4> (branch `docs/contratto-frammenti` da `main`, commit `9b8f527`, solo `docs/contratti.md`). Revisori richiesti a mano: Federica e Gabriele (`CODEOWNERS` **non** li ha assegnati da solo). In attesa |
| Mock di `cerca_normativa` | **in `main`**: PR #2 unita da Federica il 2026-12-01 (merge commit `bb878bc`) |
| Parser `parse.py` (compito 3) + correzione dei commi incollati | **PR #3**: <https://github.com/diegorosiglioni/assistente-sicurezza-lavoro/pull/3>, 28 commit, nessun conflitto. Correzione **pushata** il 2026-12-08 (`4430831..97e7046`) con un commento per Federica (issuecomment-7521475187). **140 test verdi**, 3 avvisi. Federica non ha ancora revisionato |
| Chunking `chunk.py` (compito 4) | design approvato (`retrieval/docs/2026-12-08-chunk-design.md`); **piano approvato** (`retrieval/docs/2026-12-08-chunk-piano.md`, commit `8e27622`); **Task 1 di 4 fatto** (`a158a0d`, 151 test verdi). Branch locale **`retrieval/chunking`** (non pushato). Si riparte dal **Task 2** |
| `docker compose build ingest` | verificato il 2026-12-01 (Dockerfile ancora segnaposto); `.env` creato da `.env.example` |

### Branch

- `retrieval/parsing-normattiva` = `origin` (`97e7046`), è la PR #3.
- **`retrieval/chunking`** (locale, da `97e7046`): design (`ba57e21`, `32fc311`), piano (`8e27622`), Task 1
  (`a158a0d`), più il commit di fine ottava sessione con questo HANDOFF. **Si riparte da qui.**
- `docs/contratto-frammenti` = `origin` (`9b8f527`, da `main`), è la PR #4.
- Entrambi partono da `feb2918`, **prima** del merge della PR #1: la loro copia di `docs/contratti.md` non ha
  `sezione`/`sezione_nome` né i formati di `id`/`fonte` di `main`. **Il contratto si legge sempre da `main`**:
  `git show origin/main:docs/contratti.md`. (Il 2026-12-08 il design era stato scritto sulla copia vecchia; se ne
  è accorto il revisore, poi corretto.) Dopo il merge della PR #3, fare `git merge origin/main` in
  `retrieval/chunking`.

### Controllo della repo del 2026-12-08 (inizio ottava sessione)

- Nessuna novità: `main` a `930b065`; Federica (`agent/mock-chat`) ancora allo scheletro iniziale (`6fa0900`);
  Gabriele fermo a `895b34e` (2026-12-01, solo `app/`, non ci riguarda). PR #3: nessuna revisione, nessuna
  risposta al commento del 2026-12-08.
- Su PR #1 e #2 GitHub non registra revisioni, solo il merge: per la PR #3 chiedere a Federica "Submit review".

## Correzione dei commi "incollati" (fatta, nella PR #3)

In 4 articoli l'XML lascia commi dentro il comma precedente (verificato su Normattiva): art. 18 (3.1–3.3 nel
c.3), 29 (5, 6, 6-bis, 6-ter, 6-quater, 7 nel c.4), 99 (1.1 nella lettera c del c.1), 211 (2 e 3 nel comma senza
numero, che diventa "1"). Elenco fisso `COMMI_INCOLLATI` + `separa_commi_incollati` in `parse.py`; falsi
positivi lasciati: artt. 139 e 300. Commi 1.102 → **1.114**, nessuno con `numero=None`.

- Design `retrieval/docs/2026-12-08-commi-incollati-design.md`, piano `...-commi-incollati-piano.md`.
- Commit: `2975d52` (funzioni + 10 test unitari), `e7ec1e8` (chiamata in `leggi_articolo` + 6 test sul file
  vero), `fc974fa` (documenti), `90ce40e` (prompt dell'HANDOFF), `97e7046` (minori della revisione).
- **Revisione finale** (revisore separato, sola lettura): nessun critico; 1 importante (prompt dell'HANDOFF
  vecchio, corretto); 6 minori, **4 corretti** su richiesta di Diego (test `test_commi_incollati_testo_conservato`
  "rotto apposta" in due modi, commenti di `Comma.numero` e `_marcatore`, stato del design), il `dict`
  modificabile lasciato. Il revisore ha verificato carattere per carattere che il testo si conserva.
- Registro: `.superpowers/sdd/2026-12-08-commi-incollati-piano/progress.md` (tutte le `Ruling`, tutte minori).

## Chunking: design approvato (`retrieval/docs/2026-12-08-chunk-design.md`)

Leggere il design: qui solo l'essenziale.

- **Articoli**: un frammento per comma (`art73_c4`); nei commi con lettere **uno per lettera** con
  l'introduzione ripetuta (`art2_c1_aa`, fonte "…, comma 1, lettera aa)"); **13 commi** senza lettere oltre il
  limite divisi in parti per frasi (`art19_c1_p2`, fonte del comma; parti successive con `"1. [...]"`); frasi
  più lunghe del limite divise alle virgole, poi tra parole. La lettera a) dell'art. 2 c.1 (1.780) resta intera.
- **Allegati**: blocchi di righe fino al limite (`allIV_p12`, fonte "D.Lgs. 81/2008, Allegato IV", `url` null),
  intestazione `"Allegato IV - {nome}"` (solo `"Allegato IV"` se `nome` è `None`).
- **Esclusi**: 6 articoli abrogati, 7 "COMMA ABROGATO", **9** lettere "SOPPRESSA"/"ABROGATA", Allegato XXXIX,
  7 allegati solo immagini.
- **Limite** `LIMITE_CARATTERI = 1500`, intestazione compresa, in una costante sola (ricontrollare nel compito 5).
- `Frammento` (dataclass `frozen`) con **tutti** i campi del contratto di `main` tranne `punteggio`, **compresi
  `sezione` e `sezione_nome`**; `index.py` userà `asdict`. Funzioni `frammenti_articolo`, `frammenti_allegato`,
  `crea_frammenti(decreto)`; formati in `_id(...)` e `_fonte(...)`. Comando `python -m retrieval.ingest.chunk`
  (`--id`, `--articolo`).
- `url`: `...;81~art{numero senza trattini}` (**verificato su Normattiva**: `~art3bis` apre il 3-bis,
  `~art3-bis` apre l'art. 3).
- Numeri attesi: circa 1.980 frammenti dagli articoli + 325 dagli allegati = circa 2.300.
- Limiti noti per il README: art. 34 c.1 con "1- bis. COMMA ABROGATO …" dentro; annotazioni "PERIODO SOPPRESSO"
  (artt. 51 c.8, 93 c.1, 235 c.3) e "NUMERO SOPPRESSO" (art. 222 c.1, Allegato I-bis); rinvii `(14)`;
  allegati citati per intero.
- **Decisione di Diego (2026-12-08): in parallelo.** La PR sul contratto si apre subito e intanto si scrive
  `chunk.py`; la PR di `chunk.py` va in `main` **solo dopo** l'approvazione del contratto da parte di Federica.

### PR sul contratto (fatta: PR #4)

Branch `docs/contratto-frammenti` da `main`, solo la tabella "Note sui campi" della sezione 1 (5 righe): `id` di
lettere (`art2_c1_aa`, `art2_c1_b-bis`) e parti (`art19_c1_p2`); `testo` delle lettere preceduto anche
dall'introduzione del comma (aggiunta approvata da Diego, non era nel design); `comma` anche `"3.1"`; `fonte` delle
lettere (`"..., comma 1, lettera aa)"`), le parti con la fonte del comma; `url` `null` per gli allegati. Nessun
campo nuovo, nessun cambio di tipo. Se Federica chiede modifiche: cambiano `_id`/`_fonte` in `chunk.py`.

### Esecuzione del piano (`retrieval/docs/2026-12-08-chunk-piano.md`)

- Con `superpowers:executing-plans`, **in sessione**, pausa a fine di ogni Task. Registro (ledger):
  `.superpowers/sdd/2026-12-08-chunk-piano/progress.md` (git-ignored): dice quali Task sono `complete`; i brief
  si rigenerano con lo script `task-start` della skill. Nel piano i titoli sono "Task N" (gli script lo
  richiedono; prima erano "Compito N").
- **Task 1 fatto** (`a158a0d`): `Frammento` (14 campi del contratto, `frozen`), `LIMITE_CARATTERI = 1500`,
  sezione "Formati del contratto" con `_id`, `_fonte`, `_url`, `_intestazione_articolo`, `frammenti_articolo`
  (commi, lettere, esclusioni; un comma lungo per ora dà un frammento solo). 11 test in
  `retrieval/tests/test_chunk.py`; suite **151 verdi**.
- **Da fare**: Task 2 (divisione in parti: `raggruppa`, `dividi_in_frasi`, `dividi_in_parti`), Task 3 (allegati e
  `crea_frammenti`), Task 4 (test sul file vero, `main`, README); poi revisione finale con un revisore in sola
  lettura, `superpowers:finishing-a-development-branch`, PR di `chunk.py` (in `main` solo dopo la PR #4).
- **Precisazioni del piano** (dai dati, sezione 8 del design), approvate con il piano: regex delle frasi che
  taglia anche prima di un marcatore di lettera (`; b) verificare`), così le frasi oltre il limite sono 2 (artt. 3
  c.2 e 11 c.4-bis); stesso spazio per tutte le parti (calcolato con `"[...] "`); comma indivisibile = frammento
  normale senza `_p1`; allegati **351** blocchi (non ~325), totale circa 2.320.

## Revisioni del parser (2026-12-01)

**Prima revisione**: problema critico `((20))` dell'art. 138 c.2, corretto con la regola "un rinvio rimanda a
una nota che esiste". **Seconda revisione**: "Pronto per il merge: Sì". Artt. 37 e 138 identici a Normattiva.

### Minori rimasti (decisi con Diego)

- Rinvii a nota tra parentesi **singole**, es. `"... salute. (14)"` (18 nei commi, 4 negli allegati): branch
  piccolo a parte, con prima l'analisi dei dati (un `(1)` può essere testo vero). Non blocca `chunk.py`.
- 40 spazi prima della punteggiatura e 9 `...` da `((...))`: **lasciati**.

## Cose da fare, in ordine

1. `git fetch`: novità di Federica e Gabriele, stato delle PR #3 e **#4** (revisioni? commenti?).
2. **Task 2, 3, 4 del piano di `chunk.py`** con `superpowers:executing-plans` (riprendere dal ledger), pausa a
   fine di ogni Task, poi revisione finale con un revisore in sola lettura. Push e PR solo con l'ok di Diego, e la
   PR di `chunk.py` in `main` solo dopo l'approvazione della PR #4.
4. Compito 5: `index.py` (modello di embedding, Qdrant, idempotenza; ricontrollare il limite di 1.500).
5. Branch piccolo per i rinvii a parentesi singole.
6. **Domande di verifica: alla fine** (Diego: "le facciamo alla fine"), una alla volta, aspettando la risposta:
   - **mock**: la 4 (posta tre volte, senza risposta): perché `type(k) is int` e non `isinstance`
     (`search.py:100`; con `isinstance`, `k=True` passerebbe come `k=1` perché `bool` è sottoclasse di `int`);
     poi: perché `titolo` + `allegato` insieme è `PARAMETRI_NON_VALIDI`; perché la normalizzazione dei filtri
     avviene prima dei controlli; come le parole chiave nascoste fanno trovare l'art. 73; perché "quanto dura il
     corso per il carrello" deve dare `NESSUN_RISULTATO`;
   - **parser**: perché i `((N))` si trattano prima dei marcatori; regola degli accenti e apostrofo di apertura;
     perché un `<chapter>` può aprire due livelli; perché `Posizione` è `frozen`; ordine dei controlli sui
     paragrafi senza `<num>`; lettere isolate riattaccate; `solo_immagini` elenco fisso; artt. 233–234
     `sezione=None`; test con valori indipendenti dal parser;
   - **correzione art. 138**: perché è sfuggito ai test; perché la regex del reviewer non bastava;
   - **commi incollati**: perché `"3."` non riconosce `"3.1."` né `"6."` `"6-bis."`; perché un elenco fisso e
     non una regola automatica (artt. 139 e 300); perché se un marcatore compare due volte non si taglia;
     perché la separazione va fatta **prima** del controllo "comma senza numero"; come funziona il test del
     testo conservato (`monkeypatch` per leggere il decreto senza separazione);
   - **design del chunking**: perché un frammento per lettera e non per comma; perché l'introduzione si ripete;
     perché il limite conta anche l'intestazione; perché l'`url` toglie il trattino; perché la copia del
     contratto nel branch era vecchia;
   - **piano e Task 1**: perché `Frammento` è `frozen` e ha gli stessi nomi del contratto (`asdict`); perché i
     formati stanno in `_id`/`_fonte`/`_url`; perché un comma con tutte le lettere soppresse non dà frammenti;
     perché la regex delle frasi riconosce anche `b)` dopo il `;`; perché i test unitari usano valori scritti a
     mano.
7. **Decisione aperta**: spuntare la riga 23 di `docs/requisiti.md` (file condiviso, PR a parte).
8. Dopo il merge della PR #3: cancellare `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/`,
   `.superpowers/sdd/2026-12-01-parse-piano/`, `.superpowers/sdd/2026-12-08-commi-incollati-piano/`; poi
   `git merge origin/main` in `retrieval/chunking`. Il ledger `.superpowers/sdd/2026-12-08-chunk-piano/` si
   cancella solo a piano finito e rivisto.

### Minori rimandati dal mock (servono per la `cerca_normativa` vera)

- Manca un `try/except` di sicurezza attorno a tutta `cerca_normativa` (garantire "mai eccezioni").
- La query viene restituita anche se non è serializzabile in JSON.

## Scoperte utili

- `from retrieval.ingest.parse import leggi_decreto, PERCORSO_PREDEFINITO`: niente file intermedi. Nel
  container il percorso andrà letto da una variabile d'ambiente (regola 7), in `index.py`.
- Lettere scritte dentro il testo, non separate nell'XML: artt. 19 c.1, 37 c.11, 237 c.1, 250 c.2.
- Allegati: testo intero con gli a capo; `nome` è `None` per 6 allegati con testo; tabelle disegnate con caratteri.
- Numeri (dopo la correzione, settima sessione): 1.114 commi (896 senza lettere, 218 con 1.074 lettere);
  47 allegati con testo (415.427 caratteri, circa 325 blocchi); nessun articolo vigente senza rubrica; 16
  articoli vigenti senza capo; nessuna riga di allegato oltre il limite.
- Script di analisi della sessione (cartella temporanea, possono sparire): `scratchpad/lunghezze.py`,
  `scratchpad/dati_chunk.py`; i numeri che servono sono qui e nel design.

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- Skill superpowers, **in sessione** (niente subagenti per il lavoro; i revisori separati in sola lettura vanno
  bene). Con executing-plans: **pausa alla fine di ogni compito**; le domande di verifica alla fine.
- Prima di scrivere codice che legge il file vero, **guardare i dati**.
- Nei test di regressione aggiunti dopo il codice: **rompere apposta** il codice per vederli fallire.
- **Contratto e file condivisi: leggerli da `origin/main`**, non dal branch.
- Push, PR e commenti su GitHub **solo con l'ok di Diego**.
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -q`; `.venv/Scripts/python -m retrieval.ingest.parse
  --articolo N`; script fuori dalla repo con `PYTHONPATH="$PWD"`; per gli accenti
  `sys.stdout.reconfigure(encoding="utf-8")`.
- Per scrivere file con regex, `\n` o apostrofi usare Write/Edit (o uno script Python), non heredoc con sed.
- Normattiva: `curl -sL -A "Mozilla/5.0" "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~artN"`
  (≈500 KB, accenti in Latin-1). Molte richieste solo con l'ok di Diego.

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md
(soprattutto "Dove siamo", "Branch" ed "Esecuzione del piano"), poi il piano
retrieval/docs/2026-12-08-chunk-piano.md (il design è retrieval/docs/2026-12-08-chunk-design.md).
Siamo sul branch retrieval/chunking (locale, non pushato): Task 1 di 4 fatto (a158a0d, 151 test).
Fai git fetch e dimmi se ci sono novità da Federica o Gabriele e com'è la situazione delle PR #3 e #4.

Poi continua il piano con superpowers:executing-plans, in sessione, ripartendo dal ledger
.superpowers/sdd/2026-12-08-chunk-piano/progress.md: Task 2, poi 3 e 4, con una pausa alla fine di ogni
Task; alla fine la revisione con un revisore in sola lettura. Push e PR solo con il mio ok.
Le domande di verifica le facciamo alla fine.

Prima di chiudere aggiorna HANDOFF.md e CLAUDE.local.md.
```

## Squadra

- Federica (agente, MCP, registro): ha unito PR #1 e #2 senza revisione registrata; revisore delle PR #3 e #4. Il suo branch `agent/mock-chat` è ancora lo scheletro iniziale.
- Gabriele (app): `origin/app/mock-interfaccia` a `895b34e` (agente finto, test, domande di prova).
- Le modifiche a `docs/` (file condivisi) passano da una PR separata.

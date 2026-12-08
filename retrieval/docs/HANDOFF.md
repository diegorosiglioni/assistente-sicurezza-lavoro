# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-12-08**, settima sessione (correzione dei "commi incollati": compiti 1–3 fatti,
in attesa di revisione finale e push). Consegna del progetto: 16 dicembre 2026 (**mancano 8 giorni**: pesare
la semplicità).

## Dove siamo

| Cosa | Stato |
|---|---|
| Download del D.Lgs. 81/2008 vigente + ricognizione della struttura | **fatto** (`data/raw/`) |
| Contratto `cerca_normativa` | **in `main`**: PR #1 unita da Federica il 2026-12-01 (merge commit `930b065`) |
| Mock di `cerca_normativa` | **in `main`**: PR #2 unita da Federica il 2026-12-01 (merge commit `bb878bc`) |
| Parser `retrieval/ingest/parse.py` (compito 3) | PR #3 aperta il 2026-12-01: <https://github.com/diegorosiglioni/assistente-sicurezza-lavoro/pull/3>. Al 2026-12-08 (fetch della settima sessione) **nessuna revisione né commento** di Federica, nessun merge, nessun conflitto. Correzione dei commi incollati aggiunta sul branch (sotto) |
| **Correzione "commi incollati"** | design e piano approvati il 2026-12-08; **compiti 1–3 fatti** (`2975d52`, `e7ec1e8`, commit dei documenti; **140 test verdi**, 3 avvisi). **Da fare**: revisione finale del branch, poi push sulla PR #3 **con l'ok di Diego** |
| Chunking `chunk.py` (compito 4) | **brainstorming fatto a metà**: decisioni prese (sezione "Decisioni per chunk.py"), **design non ancora scritto** |
| `docker compose build ingest` | verificato il 2026-12-01 (Dockerfile ancora segnaposto); `.env` creato da `.env.example` |

Su PR #1 e #2 GitHub non registra nessuna revisione, solo il merge: per la PR #3 chiedere a Federica di
premere "Submit review" prima del merge.

### Controllo della repo del 2026-12-08 (rifatto con `git fetch` a inizio settima sessione: nessuna novità)

- `main` invariato (`930b065`); Federica (`agent/mock-chat`) ancora allo scheletro iniziale.
- Gabriele: un commit nuovo su `app/mock-interfaccia` (`895b34e`, 2026-12-01 16:13): agente finto `POST /chat`,
  test, domande di prova. Tocca solo `app/`; usa `cerca_normativa` solo come nome nelle risposte finte, con
  parametri `query`/`titolo`/`k` coerenti col contratto: **non ci riguarda**.

## Correzione dei commi "incollati" nel parser (fatta, da pushare)

Trovati preparando il chunking. In 4 articoli l'XML di Normattiva **non separa alcuni commi**: stanno dentro il
comma precedente. **Verificato sul sito il 2026-12-08** (4 pagine HTML scaricate con `curl`): Normattiva ha la
stessa struttura, ma ogni comma comincia con il suo numero, quindi sono commi veri.

| Articolo | Dove | Commi da separare |
|---|---|---|
| 18 | testo del comma 3 | 3.1, 3.2, 3.3 |
| 29 | testo del comma 4 (le lettere a–c sono del comma 7) | 5, 6, 6-bis, 6-ter, 6-quater, 7 |
| 99 | testo della **lettera c)** del comma 1 | 1.1 |
| 211 | comma unico senza numero | 2, 3 (il primo diventa **"1"**, deciso da Diego) |

Falsi positivi della ricerca larga, **lasciati**: art. 139 ("punto 2.2.2." dell'Allegato XVIII) e art. 300
(cita tra virgolette i commi di un'altra legge). Commi totali: 1.102 → **1.114**.

- Design: `retrieval/docs/2026-12-08-commi-incollati-design.md` (approccio A: elenco fisso `COMMI_INCOLLATI`).
- Piano: `retrieval/docs/2026-12-08-commi-incollati-piano.md` (3 compiti, `### Task N`).
- Registro (locale, ignorato da git): `.superpowers/sdd/2026-12-08-commi-incollati-piano/progress.md`
  (`Task 1/2/3: complete`, revisione finale con 6 minori: 4 corretti, il `dict` modificabile lasciato; le `Ruling` sono tutte minori: filtro `-k`, numeri di riga, una riga in più in `data/raw/README.md`,
  push rinviato all'ok di Diego, range della revisione finale).
- **Compito 1** (`2975d52`): `COMMI_INCOLLATI`, `_marcatore`, `_taglia`, `_separa`,
  `separa_commi_incollati(numero_articolo, commi, avvisi, casi=COMMI_INCOLLATI) -> list[Comma]` in `parse.py`
  + 10 test unitari in `test_parse.py`.
- **Compito 2** (`e7ec1e8`): chiamata in `leggi_articolo` **prima** del controllo "comma senza numero" (l'art.
  211 diventa "1" solo dopo la separazione); 6 test sul file vero in `test_parse_decreto.py` + `Commi: 1114` nel
  comando di controllo. "Rotti apposta": senza `6-quater` 2 test rossi; con `6-quinquies` 3 rossi, tra cui
  quello dei 3 avvisi.
- **Compito 3**: errata nel design del parser, `retrieval/README.md` (commi irregolari, 139 test),
  `data/raw/README.md` (una riga sui commi incollati), questo HANDOFF.
- **Prossimi passi**: revisione finale dell'intero branch (executing-plans: reviewer in sola lettura), poi,
  **solo con l'ok di Diego**, push (entra nella PR #3) e un commento sulla PR per Federica.

## Decisioni per `chunk.py` (compito 4, brainstorming del 2026-12-08)

Prese con Diego; **il design è ancora da scrivere** in `retrieval/docs/2026-12-08-chunk-design.md` (con il
controllo di un revisore in sola lettura), poi approvazione e piano.

- **Commi: approccio A** (scelto da Diego, "per le citazioni precise").
  - Comma senza lettere → 1 frammento. Testo come nel mock: `"Art. 73 - Informazione, formazione e
    addestramento\n4. Il datore di lavoro..."`. Id `art73_c4`, fonte `"D.Lgs. 81/2008, art. 73, comma 4"`.
  - Comma con lettere → **un frammento per lettera**: intestazione + introduzione del comma + lettera. Id
    `art2_c1_aa`, fonte `"D.Lgs. 81/2008, art. 2, comma 1, lettera aa)"`.
  - Comma lungo senza lettere separate → diviso **per frasi** fino al limite, id `art19_c1_p2`.
  - Scartato B (dividere solo oltre il limite, id `art2_c1_p2`): la fonte non direbbe la lettera.
- **Allegati: approccio B** (scelto da Diego, "per semplicità"): blocchi di **righe consecutive fino a ~1.500
  caratteri**, senza spezzare una riga; ogni blocco preceduto da `"Allegato IV - Requisiti dei luoghi di
  lavoro"`. Id `allIV_p12` (numero romano come nel mock: `allVI_p1`), fonte `"D.Lgs. 81/2008, Allegato IV"`,
  `url` null. Scartato A (per sezione numerata: 55 stili diversi, rischioso con questi tempi).
- Proposte di Claude approvate da Diego ("va bene"):
  - **Non indicizzare**: 6 articoli abrogati, 7 "COMMA ABROGATO", lettere "ABROGATA" (art. 41 c.2 `e-bis`) e
    "SOPPRESSA" (art. 29 c.7 `c`), Allegato XXXIX abrogato, 7 allegati solo immagini; limite noto nel README.
  - **Limite 1.500 caratteri**, costante in un punto solo (sotto i 512 token); ricontrollarlo nel compito 5.
  - `url` articoli come nel mock (`...;81~art73`); formato per i "-bis" (`~art73bis`?) **da verificare** sul sito.
  - **Contratto**: nessun campo nuovo; cambiano il formato dell'`id` e il testo di `fonte`. Serve una piccola
    **PR su `docs/contratti.md`** (file condiviso) approvata da Federica **prima** del codice.
  - Branch `retrieval/chunking` da `retrieval/parsing-normattiva` (PR #3 non ancora unita).
- Numeri utili, **ricalcolati dopo la correzione** (settima sessione, solo testo del comma senza intestazione):
  1.114 commi, mediana 255 caratteri; **896 commi senza lettere + 1.074 lettere ≈ 1.970 frammenti** dagli
  articoli; allegati con testo 47, 415.427 caratteri (43% del testo; Allegato V 87.525); nessuna riga di
  allegato oltre il limite. Oltre 1.500 restano **10 commi senza lettere** (art. 3 c.2 4.354, 237 c.1 2.903,
  19 c.1 2.358, 14 c.1 2.326, 11 c.4-bis 2.219, 26 c.3 1.782, 13 c.6-bis 1.718, 3 c.10 1.709, 300 c.1 1.684,
  3 c.12-bis 1.572) e la lettera a) dell'art. 2 c.1 (1.752 con l'introduzione). Introduzioni più lunghe:
  art. 70 c.4 (856), 27 c.1 (822), 28 c.2 (698). L'art. 29 c.4 ora è di 200 caratteri (era 3.016).

## Revisioni del parser (2026-12-01)

**Prima revisione** (verdetto "Con correzioni"): problema critico `((20))` dell'art. 138 c.2 cancellato.
Corretto con la regola **"un rinvio rimanda a una nota che esiste"**: `((N))` si toglie solo se l'articolo o
allegato ha la nota `AGGIORNAMENTO (N)` (la regex del reviewer non avrebbe coperto `((5))` dell'Allegato I-bis).
**Seconda revisione mirata**: "Pronto per il merge: Sì"; 5 minori corretti. **Confronto con Normattiva**: artt.
37 e 138 identici parola per parola.

### Minori rimasti (decisi con Diego)

- Rinvii a nota tra parentesi **singole** a fine comma, es. `"... salute. (14)"` (18 nei commi, 4 negli
  allegati; anche `(15)` e `(19)` nell'art. 29): **dopo la PR**, in un branch piccolo prima di `chunk.py`.
  Prima l'analisi dei dati (un `(1)` può essere testo vero).
- Lettere abrogate/soppresse: **in `chunk.py`** (non indicizzate).
- 40 spazi prima della punteggiatura e 9 `...` da `((...))`: **lasciati**.

## Cose da fare, in ordine

1. **Commi incollati**: compiti 1–3 fatti; restano la revisione finale del branch e, **con l'ok di Diego**,
   push sulla PR #3 + commento per Federica.
2. **Scrivere il design di `chunk.py`** dalle decisioni sopra, revisore in sola lettura, approvazione di Diego,
   poi PR del contratto per Federica e `superpowers:writing-plans`.
3. Branch piccolo per i rinvii a parentesi singole (vedi Minori rimasti).
4. **Domande di verifica: alla fine** (Diego il 2026-12-08: "le facciamo alla fine, ora devo continuare"), una
   alla volta, aspettando la risposta:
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
   - **commi incollati (nuove)**: perché `"3."` non riconosce `"3.1."` né `"6."` `"6-bis."`; perché un elenco
     fisso e non una regola automatica (artt. 139 e 300); perché se un marcatore compare due volte non si taglia.
5. **Decisione aperta**: spuntare la riga 23 di `docs/requisiti.md` (file condiviso, PR a parte).
6. Dopo il merge del parser: cancellare `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/`,
   `.superpowers/sdd/2026-12-01-parse-piano/` e, a correzione finita, `.superpowers/sdd/2026-12-08-commi-incollati-piano/`.

### Minori rimandati dal mock (servono per la `cerca_normativa` vera)

- Manca un `try/except` di sicurezza attorno a tutta `cerca_normativa` (garantire "mai eccezioni").
- La query viene restituita anche se non è serializzabile in JSON.

## Scoperte che servono per `chunk.py`

- `from retrieval.ingest.parse import leggi_decreto, PERCORSO_PREDEFINITO`: niente file intermedi. Nel
  container il percorso andrà letto da una variabile d'ambiente (regola 7 di CLAUDE.md), non da `__file__`.
- **Lettere scritte dentro il testo**, non separate nell'XML: art. 19 c.1, art. 37 c.11, art. 237 c.1, art. 250
  c.2: ripiego "per frasi" (decisione sopra).
- Allegati: testo intero con gli a capo che separano i punti; `nome` è `None` per 9 allegati; tabelle disegnate
  con caratteri (`+---+`), una riga per riga.
- Dopo la correzione `comma.numero` non è **mai** `None` nel decreto vigente (art. 211 → "1"; c'è un test).

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- Skill superpowers, **in sessione** (niente subagenti per il lavoro; il reviewer separato in sola lettura
  va bene). Con executing-plans: **pausa alla fine di ogni compito**; le domande di verifica per ora alla fine.
- Prima di scrivere codice che legge il file vero, **guardare i dati**: il 2026-12-08 il controllo delle
  lunghezze per il chunking ha scoperto i commi incollati (art. 29 c.4 di 3.016 caratteri).
- Nei test di regressione aggiunti dopo il codice: provare a **rompere apposta** il codice per vederli fallire.
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -v`; `.venv/Scripts/python -m retrieval.ingest.parse
  --articolo N`; per stampare accenti in Git Bash `PYTHONIOENCODING=utf-8` (ma `python -I` lo ignora: usare
  `sys.stdout.reconfigure(encoding="utf-8")`).
- Per scrivere file con regex, `\n` o apostrofi usare Write/Edit, non heredoc. Python su Windows scrive CRLF.
- Normattiva: `curl -sL -A "Mozilla/5.0" "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~artN"`
  (≈500 KB, testo in `<div class="bodyTesto">`, accenti in Latin-1). Molte richieste solo con l'ok di Diego.

## Prompt per ripartire (da incollare all'inizio della prossima sessione)

```text
Riprendiamo la mia parte (Documenti e retrieval). Leggi prima CLAUDE.local.md e retrieval/docs/HANDOFF.md
(soprattutto "Dove siamo", "Correzione dei commi incollati" e "Decisioni per chunk.py").
Siamo sul branch retrieval/parsing-normattiva (PR #3 aperta). Fai git fetch e dimmi se ci sono novità
da Federica o Gabriele e com'è la PR #3.

Poi, in sessione e passo per passo:
1. Correzione dei commi incollati: compiti 1-3 e revisione finale fatti. Se i commit non sono ancora sulla
   PR #3, push e commento per Federica solo dopo il mio ok.
2. Poi scrivi il design di chunk.py dalle decisioni già prese (non riaprirle).
Le domande di verifica le facciamo alla fine.

Prima di chiudere aggiorna HANDOFF.md e CLAUDE.local.md.
```

## Squadra

- Federica (agente, MCP, registro): ha unito PR #1 e #2 senza revisione registrata; revisore della PR #3 (al
  2026-12-08 non ancora guardata). Il suo branch `agent/mock-chat` è ancora lo scheletro iniziale.
- Gabriele (app): `origin/app/mock-interfaccia` a `895b34e` (agente finto, test, domande di prova).
- Le modifiche a `docs/` (file condivisi) passano da una PR separata.

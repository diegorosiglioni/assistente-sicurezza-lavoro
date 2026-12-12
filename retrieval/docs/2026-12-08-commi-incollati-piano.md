# Commi incollati nel parser: piano di implementazione

> **Per chi esegue:** skill richiesta `superpowers:executing-plans`, **in sessione, passo per passo** (scelta di
> Diego, niente subagenti per il lavoro). Pausa alla fine di ogni compito. I passi usano le caselle `- [ ]`.

**Obiettivo:** separare i 12 commi che l'XML di Normattiva lascia dentro un altro comma (artt. 18, 29, 99, 211).

**Architettura:** un elenco fisso `COMMI_INCOLLATI` in `parse.py` e una funzione `separa_commi_incollati` che,
dopo la lettura di un articolo, taglia il testo nei punti in cui compaiono i marcatori ("5.", "6-bis.", "3.1.").
Se qualcosa non torna il comma resta com'è e si aggiunge un avviso.

**Tecnologie:** Python 3.12, `re`, `dataclasses`; pytest 9.2 (`.venv/Scripts/python -m pytest retrieval/tests -v`).

**Design:** `retrieval/docs/2026-12-08-commi-incollati-design.md` (approvato da Diego il 2026-12-08).

## Vincoli globali

- Lavorare solo in `retrieval/`; branch `retrieval/parsing-normattiva` (i commit pushati entrano nella PR #3).
- Nomi, commenti e messaggi in italiano; type hint; commit `retrieval: <cosa fa>` con la riga Co-Authored-By.
- Nessuna perdita silenziosa: ogni caso noto che non si riesce a dividere produce un avviso in `Decreto.avvisi`.
- Valori attesi nei test sul file vero presi da Normattiva (pagine scaricate il 2026-12-08), mai dal parser.
- Comma senza numero diviso → il primo pezzo prende numero `"1"` (decisione di Diego).

## Attenzione in revisione

1. Marcatore presente due volte (es. un rinvio "al comma 6. Il ..." oltre al comma 6 vero): niente divisione,
   avviso. Test `test_marcatore_doppio_avviso` (compito 1).
2. Marcatori fuori ordine (il "7." prima del "6."): niente divisione, avviso. Test `test_marcatori_fuori_ordine_avviso`.
3. Testo vigente futuro in cui Normattiva ha già separato i commi (marcatore assente): avviso, niente doppioni.
   Test `test_marcatore_mancante_avviso`.
4. `"3."` non deve riconoscere l'inizio di `"3.1."` né `"6."` quello di `"6-bis."`.
   Test `test_numeri_con_punto_e_bis` (compito 1).
5. Rinvio tra parentesi singole prima del marcatore (`"... g). (15) 6. Fermo"`): resta in fondo al comma
   precedente, senza perdere testo. Controllato in `test_art29_commi_separati` (compito 2).

---

### Task 1: funzione `separa_commi_incollati`

**File:**
- Modifica: `retrieval/ingest/parse.py` (nuova sezione dopo `_comma_numerato`, prima di `leggi_articolo`)
- Test: `retrieval/tests/test_parse.py` (in fondo)

**Interfacce:**
- Produce: `COMMI_INCOLLATI: dict[tuple[str, str | None], list[str]]` e
  `separa_commi_incollati(numero_articolo: str, commi: list[Comma], avvisi: list[str],
  casi: dict[tuple[str, str | None], list[str]] = COMMI_INCOLLATI) -> list[Comma]`
  (restituisce un nuovo elenco; `casi` serve ai test per passare tabelle finte).

- [ ] **Passo 1: scrivere i test che falliscono** (commi finti, tabella `casi` passata a mano):
  - `test_divisione_nel_testo`: `Comma("4", "Testo quattro. 5. Testo cinque. 6-bis. Testo sei bis.", [])`, casi
    `{("29","4"): ["5","6-bis"]}` → numeri `["4","5","6-bis"]`, testi `["Testo quattro.", "Testo cinque.",
    "Testo sei bis."]`, `avvisi == []`.
  - `test_lettere_passano_all_ultimo`: comma "4" con testo `"Quattro. 7. Le aziende:"` e lettere a, b → il comma
    "4" ha `lettere == []`, il "7" ha testo `"Le aziende:"` e le lettere a, b.
  - `test_divisione_nell_ultima_lettera`: comma "1" con lettere a, `c` = `"Ultima lettera. 1.1. Nuovo comma."`,
    casi `{("99","1"): ["1.1"]}` → lettera c `"Ultima lettera."`, nuovo comma `"1.1"` con testo `"Nuovo comma."`
    e nessuna lettera, subito dopo il comma "1".
  - `test_comma_senza_numero_diventa_1`: `Comma(None, "Primo. 2. Secondo. 3. Terzo.", [])`, casi
    `{("211", None): ["2","3"]}` → numeri `["1","2","3"]`.
  - `test_ordine_degli_altri_commi`: commi "1", "3", "3-bis" con marcatori "3.1.", "3.2." nel "3" → numeri
    `["1","3","3.1","3.2","3-bis"]`.
  - `test_numeri_con_punto_e_bis`: testo `"Tre. 3.1. Uno. 6-bis. Bis."` con casi `["3.1", "6-bis"]` su comma
    "3" → divisione corretta; con casi `["6"]` → marcatore mancante (avviso), perché `"6-bis."` non è `"6."`.
  - `test_marcatore_doppio_avviso`: testo `"Quattro, vedi 5. Altro. 5. Cinque."` con casi `["5"]` → commi
    invariati, un avviso che contiene `"art. 29"` e `"5"`.
  - `test_marcatori_fuori_ordine_avviso`: testo `"Quattro. 6. Sei. 5. Cinque."` con casi `["5","6"]` → invariati, un avviso.
  - `test_marcatore_mancante_avviso`: casi `["5"]` su un testo senza `"5."` → invariati, un avviso.
  - `test_articolo_non_in_elenco`: articolo `"20"` → stesso elenco di commi, nessun avviso.

- [ ] **Passo 2: eseguirli e vederli fallire**
  `.venv/Scripts/python -m pytest retrieval/tests/test_parse.py -v -k "divisione or lettere_passano or senza_numero_diventa or ordine_degli or numeri_con_punto or marcatore or non_in_elenco"`
  Atteso: errore di import (`separa_commi_incollati` non esiste).

- [ ] **Passo 3: scrivere `COMMI_INCOLLATI` e `separa_commi_incollati` in `parse.py`**
  - Tabella, con un commento sulla verifica su Normattiva del 2026-12-08:
    `("18","3"): ["3.1","3.2","3.3"]`, `("29","4"): ["5","6","6-bis","6-ter","6-quater","7"]`,
    `("99","1"): ["1.1"]`, `("211", None): ["2","3"]`.
  - Marcatore di un numero `n`: `rf"(?<=\s){re.escape(n)}\.(?=\s?[A-Z])"` (preceduto da spazio, seguito da spazio
    facoltativo e maiuscola: copre `"5.Fermo"`, esclude `"3.1."` per `"3"` e `"6-bis."` per `"6"`).
  - Si cerca nel testo del comma; se lì non c'è il **primo** marcatore, nel testo dell'ultima lettera.
    Ogni marcatore deve comparire esattamente una volta e le posizioni devono crescere; altrimenti
    avviso `f"art. {numero_articolo}: commi incollati non separati nel comma {comma}, marcatore {n!r} ..."`
    e comma invariato.
  - Pezzi tagliati con `.strip()`. Se i marcatori erano nel testo del comma, le lettere vanno all'ultimo nuovo
    comma; se erano nell'ultima lettera, quella lettera tiene il pezzo iniziale. Comma originale `None` → `"1"`
    (commento: decisione di Diego, un comma senza numero seguito da "2." è il comma 1).

- [ ] **Passo 4: eseguire i test e vederli passare**: stesso comando, atteso tutti PASS; poi la suite intera
  (`.venv/Scripts/python -m pytest retrieval/tests -v`), atteso 133 passati.

- [ ] **Passo 5: commit**
  `git add retrieval/ingest/parse.py retrieval/tests/test_parse.py`
  `git commit -m "retrieval: separa_commi_incollati per i commi che l'XML lascia dentro un altro"`

### Task 2: correzione applicata al decreto vero

**File:**
- Modifica: `retrieval/ingest/parse.py` (`leggi_articolo`, commento del campo `Comma.numero`, commento a riga 203)
- Test: `retrieval/tests/test_parse_decreto.py`

**Interfacce:**
- Consuma: `separa_commi_incollati(numero, commi, avvisi)` dal compito 1.

- [ ] **Passo 1: scrivere i test sul file vero che falliscono** (valori da Normattiva):
  - `test_art29_commi_separati`: numeri `["1","2","3","4","5","6","6-bis","6-ter","6-quater","7"]`; comma 4 finisce
    con `"valutazione dei rischi."` e non ha lettere; comma 5 inizia con `"Fermo restando quanto previsto al comma
    6-ter, I datori di lavoro che occupano fino a 10 lavoratori"`; comma 6-quater inizia con `"Con decreto del
    Ministro del lavoro e delle politiche sociali, da adottarsi"`; comma 7 inizia con `"Le disposizioni di cui al
    comma 6 non si applicano"` e ha lettere `["a","b","c"]`; il comma 5 finisce con `"(15)"` (rinvio tra parentesi singole rimasto, minore già noto).
  - `test_art18_commi_separati`: numeri `["1","1-bis","2","3","3.1","3.2","3.3","3-bis"]`; 3.1 inizia con
    `"I dirigenti delle istituzioni scolastiche sono esentati"`; 3.2 con `"Per le sedi delle istituzioni
    scolastiche"`; 3.3 con `"Gli obblighi previsti dal presente decreto legislativo"`.
  - `test_art99_comma_1_1`: numeri `["1","1.1","1-bis","2","3"]`; la lettera c del comma 1 finisce con
    `"uomini-giorno."`; 1.1 inizia con `"I soggetti destinatari della notifica preliminare"`.
  - `test_art211_tre_commi`: numeri `["1","2","3"]`; 1 inizia con `"La sorveglianza sanitaria viene effettuata
    periodicamente"`, 2 con `"Nel caso in cui un lavoratore segnali"`, 3 con `"I controlli e la sorveglianza"`.
  - `test_falsi_positivi_invariati`: art. 139 ha un solo comma `"1"` che contiene `"punto 2.2.2."`; art. 300 ha un
    solo comma `"1"` che contiene `"2. Salvo quanto previsto"`.
  - `test_nessun_comma_senza_numero`: nessun comma del decreto ha `numero is None`.
  - In `test_comando_di_controllo` aggiungere `assert "Commi: 1114" in uscita`.

- [ ] **Passo 2: eseguirli e vederli fallire**:
  `.venv/Scripts/python -m pytest retrieval/tests/test_parse_decreto.py -v`; atteso FAIL sui nuovi (commi ancora incollati).

- [ ] **Passo 3: chiamare `separa_commi_incollati`** in `leggi_articolo` subito prima del controllo "comma senza
  numero" (riga 203); aggiornare il commento di `Comma.numero` (`None` ammesso solo se l'XML non dà il numero e
  l'articolo non è nell'elenco) e quello del controllo.

- [ ] **Passo 4: eseguire la suite intera**: atteso tutto PASS, **3 avvisi** (nessun avviso nuovo, quindi tutte le
  divisioni sono riuscite); `.venv/Scripts/python -m retrieval.ingest.parse --articolo 29` mostra i 10 commi.

- [ ] **Passo 5: rompere apposta** (i test devono accorgersene):
  - togliere `"6-quater"` dalla tabella → fallisce `test_art29_commi_separati` (il 6-ter contiene di nuovo il 6-quater);
  - scrivere `"6-quinquies"` al posto di `"6-quater"` → marcatore mancante, fallisce anche `test_avvisi_del_file_vero`
    (4 avvisi invece di 3).
  Rimettere la tabella giusta e rieseguire: tutto verde.

- [ ] **Passo 6: commit**
  `git add retrieval/ingest/parse.py retrieval/tests/test_parse_decreto.py`
  `git commit -m "retrieval: separati i commi incollati degli artt. 18, 29, 99 e 211"`

### Task 3: documenti e PR

**File:**
- Modifica: `retrieval/docs/2026-12-01-parse-design.md` (errata), `retrieval/README.md` (riga 115 e numeri),
  `retrieval/docs/HANDOFF.md`, `CLAUDE.local.md` (non versionato).

- [ ] **Passo 1:** errata nel design del parser (commi incollati, rimando al nuovo design); README: art. 211 non è
  più "comma unico senza numero", commi 1.114; HANDOFF: numeri, stato, "Scoperte per chunk.py"
  (`comma.numero` mai `None`; art. 29 c.4 non è più lungo 3.016 caratteri).
- [ ] **Passo 2:** suite intera verde (`superpowers:verification-before-completion`).
- [ ] **Passo 3:** commit `retrieval: documenti aggiornati dopo la separazione dei commi incollati`
  (insieme ai due design/piano nuovi e all'HANDOFF).
- [ ] **Passo 4:** **solo dopo l'ok di Diego**: `git push` (i commit entrano nella PR #3) e un commento sulla PR per
  Federica che spiega la correzione.

# Chunking del D.Lgs. 81/2008 (`chunk.py`): piano di implementazione

> **Per chi esegue:** skill richiesta `superpowers:executing-plans`, **in sessione, passo per passo** (scelta di
> Diego, niente subagenti per il lavoro; un revisore separato in sola lettura alla fine va bene). **Pausa alla
> fine di ogni compito.** I passi usano le caselle `- [ ]`.

**Obiettivo:** trasformare il `Decreto` letto da `parse.py` nei frammenti con i metadati del contratto, pronti per
`index.py` (compito 5).

**Architettura:** un modulo nuovo `retrieval/ingest/chunk.py` con la dataclass `Frammento`, i formati del
contratto (`_id`, `_fonte`, `_url`) raccolti in un punto solo, una funzione di raggruppamento "goloso" usata sia
per le parti dei commi lunghi sia per i blocchi di righe degli allegati, e un comando di controllo `main(argv)`.

**Tecnologie:** Python 3.12, `re`, `dataclasses`, `argparse`; pytest 9.2
(`.venv/Scripts/python -m pytest retrieval/tests -q`).

**Design:** `retrieval/docs/2026-12-08-chunk-design.md` (approvato da Diego il 2026-12-08). Il piano non riapre
le decisioni: dove il design lascia una scelta (sezione 8) è indicata qui sotto come **[precisazione del piano]**.

## Vincoli globali

- Branch `retrieval/chunking` (locale). Lavorare solo in `retrieval/`. Nessun push senza l'ok di Diego; la PR di
  `chunk.py` va in `main` **solo dopo** l'approvazione della PR sul contratto (`docs/contratto-frammenti`).
- Il contratto si legge da `origin/main` (`git show origin/main:docs/contratti.md`), mai dalla copia del branch.
- Campi di `Frammento`, nell'ordine: `id`, `testo`, `titolo`, `titolo_nome`, `capo`, `capo_nome`, `sezione`,
  `sezione_nome`, `articolo`, `articolo_rubrica`, `comma`, `allegato`, `fonte`, `url` (contratto senza `punteggio`).
- `LIMITE_CARATTERI = 1500`, conta **tutto** il `testo` (intestazione compresa), in una costante sola.
- Formati: `id` `art{a}_c{c}`, `art{a}_c{c}_{lettera}`, `art{a}_c{c}_p{k}`, `all{n}_p{k}` (k da 1); `fonte`
  `"D.Lgs. 81/2008, art. {a}, comma {c}"`, `"..., comma {c}, lettera {l})"`, `"D.Lgs. 81/2008, Allegato {n}"`;
  `url` `https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art{a senza
  trattini}`, `None` per gli allegati.
- `chunk.py` non legge file (riceve il `Decreto`), tranne `main`, che usa `PERCORSO_PREDEFINITO` come `parse.py`.
- Nomi, commenti, messaggi in italiano; type hint; commit `retrieval: <cosa fa>` con la riga
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Test unitari con valori scritti a mano; test sul file vero con valori del design (conteggi fatti sul file,
  mock), mai copiati dall'uscita di `chunk.py`. I test aggiunti dopo il codice si **rompono apposta** una volta.

## Precisazioni del piano (dai dati del 2026-12-08, sezione 8 del design)

1. **Regex delle frasi.** Fine frase = `.` `;` `:` seguiti da spazi e poi da una maiuscola (anche accentata), una
   virgoletta, una parentesi aperta **oppure un marcatore di lettera** (`b) `, `aa) `, `b-bis) `):
   `_FINE_FRASE = re.compile(r"(?<=[.;:])\s+(?=[A-ZÀ-Ý\"“«(]|[a-z]{1,2}(?:-[a-z]+)?\)\s)")`.
   Il marcatore di lettera realizza l'intento del design ("il punto e virgola separa le voci di un elenco"): nelle
   lettere scritte nel testo (artt. 19 c.1, 37 c.11, 237 c.1) la voce dopo il `;` comincia con la minuscola
   `b)`. Con questa regex le frasi oltre il limite scendono da 3 a **2** (art. 3 c.2, 2.398 caratteri; art. 11
   c.4-bis, 1.911), entrambe divise alle virgole in pezzi di al massimo 316 caratteri. Non dividono: `D.Lgs. 81`,
   `art. 3`, `n. 185` (dopo il punto c'è una cifra).
2. **Spazio delle parti.** Tutte le parti di un comma usano lo stesso spazio,
   `LIMITE_CARATTERI - len(f"{intestazione}\n{comma}. [...] ")`: la prima parte resta un po' più corta del
   possibile, ma il conto è uno solo.
3. **Una parte sola.** Se un comma oltre il limite non si riesce a dividere (una sola "parola" lunghissima), resta
   un frammento normale `art{a}_c{c}`, senza `_p1`. Oggi non succede.
4. **Blocchi degli allegati:** con il raggruppamento goloso sono **351** (il design diceva "circa 325"). Totale
   atteso: 876 commi interi + 1.065 lettere + le parti dei 13 commi lunghi + 351 blocchi, circa 2.320.

## Attenzione in revisione

1. Comma con `numero=None` (il contratto lo prevede: `art5`, `"D.Lgs. 81/2008, art. 5"`): oggi non succede, ma
   non deve rompersi. Test `test_comma_senza_numero` (compito 1).
2. Comma con lettere tutte soppresse: nessun frammento, nemmeno l'introduzione da sola. Test
   `test_tutte_le_lettere_soppresse` (compito 1).
3. Parola più lunga dello spazio (es. un indirizzo web): resta intera in una parte, nessun ciclo infinito. Test
   `test_parola_piu_lunga_dello_spazio` (compito 2).
4. Allegato con testo di sole righe vuote: nessun frammento, nessun errore. Test `test_allegato_vuoto` (compito 3).
5. `--id` o `--articolo` inesistenti nel comando: un messaggio, nessuna eccezione. Test
   `test_main_id_inesistente` (compito 4).

---

### Compito 1: `Frammento`, formati del contratto e frammenti degli articoli

**File:**
- Crea: `retrieval/ingest/chunk.py`
- Crea: `retrieval/tests/test_chunk.py`

**Interfacce:**
- Usa: `from retrieval.ingest.parse import Articolo, Comma, Lettera, Allegato, Decreto` (dataclass del parser:
  `Comma(numero: str | None, testo: str, lettere: list[Lettera])`, `Lettera(numero: str, testo: str)`).
- Produce:
  - `LIMITE_CARATTERI: int = 1500`
  - `@dataclass(frozen=True) class Frammento` con i 14 campi dei vincoli globali (tipi come nel design, 5.1).
  - `_id(articolo: str, comma: str | None, lettera: str | None = None, parte: int | None = None) -> str`
  - `_fonte(articolo: str, comma: str | None, lettera: str | None = None) -> str`
  - `_url(articolo: str) -> str`
  - `_intestazione_articolo(articolo: Articolo) -> str` → `"Art. 73 - Informazione, formazione e addestramento"`
  - `frammenti_articolo(articolo: Articolo) -> list[Frammento]`

- [ ] **Passo 1: scrivere i test che falliscono** in `test_chunk.py`, con un aiuto `_articolo(numero, rubrica,
  commi, abrogato=False, sezione=None, sezione_nome=None)` che costruisce un `Articolo` con titolo `"III"`,
  `titolo_nome` `"Uso delle attrezzature di lavoro e dei dispositivi di protezione individuale"`, capo `"I"`,
  `capo_nome` `"Uso delle attrezzature di lavoro"`.
  - `test_campi_come_il_contratto`: `[c.name for c in fields(Frammento)]` è la lista dei vincoli globali; assegnare
    `frammento.testo = "x"` solleva `dataclasses.FrozenInstanceError`.
  - `test_comma_semplice`: art. `"73"`, rubrica `"Informazione, formazione e addestramento"`, `Comma("4", "Il datore
    di lavoro provvede.", [])` → un solo frammento **uguale** a `Frammento(id="art73_c4", testo="Art. 73 -
    Informazione, formazione e addestramento\n4. Il datore di lavoro provvede.", titolo="III", titolo_nome=...,
    capo="I", capo_nome=..., sezione=None, sezione_nome=None, articolo="73", articolo_rubrica="Informazione,
    formazione e addestramento", comma="4", allegato=None, fonte="D.Lgs. 81/2008, art. 73, comma 4",
    url="https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art73")`.
  - `test_sezione_nei_metadati`: articolo con `sezione="IV"`, `sezione_nome="Formazione, informazione e
    addestramento"` → il frammento ha gli stessi due valori.
  - `test_comma_con_lettere`: art. `"2"`, rubrica `"Definizioni"`, `Comma("1", "Ai fini del presente decreto si
    intende per:", [Lettera("a", "«lavoratore»: persona che svolge un'attività;"), Lettera("b-bis", "«preposto»:
    persona che sovrintende;")])` → `id` `["art2_c1_a", "art2_c1_b-bis"]`; il secondo ha `testo` `"Art. 2 -
    Definizioni\n1. Ai fini del presente decreto si intende per:\nb-bis) «preposto»: persona che sovrintende;"`,
    `fonte` `"D.Lgs. 81/2008, art. 2, comma 1, lettera b-bis)"`, `comma` `"1"`.
  - `test_lettere_soppresse_escluse`: lettere `a` normale, `b` `"LETTERA SOPPRESSA DAL D.LGS. 3 AGOSTO 2009, N.
    106"`, `c` `"LETTERA ABROGATA DALLA L. 17 OTTOBRE 2017, N. 161"` → solo `art2_c1_a`.
  - `test_tutte_le_lettere_soppresse`: le due lettere soppresse senza la `a` → `[]`.
  - `test_comma_abrogato_escluso`: `Comma("5", "COMMA ABROGATO DAL D.LGS. 3 AGOSTO 2009, N. 106", [])` e
    `Comma("6", "Testo.", [])` → solo `art3_c6`.
  - `test_articolo_abrogato`: `abrogato=True` con un comma normale → `[]`.
  - `test_url_senza_trattini`: art. `"3-bis"` → `id` `"art3-bis_c1"`, `url` che finisce per `"~art3bis"`;
    art. `"286-septies"` → `url` che finisce per `"~art286septies"`.
  - `test_comma_3_1`: art. `"18"`, `Comma("3.1", "Testo.", [])` → `id` `"art18_c3.1"`, `fonte`
    `"D.Lgs. 81/2008, art. 18, comma 3.1"`.
  - `test_comma_senza_numero`: art. `"5"`, rubrica `"Rubrica"`, `Comma(None, "Testo.", [])` → `id` `"art5"`,
    `fonte` `"D.Lgs. 81/2008, art. 5"`, `testo` `"Art. 5 - Rubrica\nTesto."`, `comma` `None`.

- [ ] **Passo 2: eseguire i test e vederli fallire**
  Run: `.venv/Scripts/python -m pytest retrieval/tests/test_chunk.py -q`
  Atteso: errore di import (`chunk.py` non esiste).

- [ ] **Passo 3: scrivere `chunk.py`**: docstring del modulo che spiega lo scopo (sezione 1 del design);
  `LIMITE_CARATTERI`, `Frammento`, una sezione "Formati del contratto" con `_id`, `_fonte`, `_url` (un commento
  che rimanda a `docs/contratti.md` su `main`); costanti `_COMMA_ABROGATO = "COMMA ABROGATO"` e
  `_LETTERA_ESCLUSA = ("LETTERA SOPPRESSA", "LETTERA ABROGATA")` (controllo con `startswith`);
  `frammenti_articolo` come nel design 5.2, punti 1, 2 e 4 (il punto 3, i commi lunghi, è del compito 2: per ora
  un comma lungo dà un frammento solo). Con `comma.numero` `None` la riga del comma è il testo senza `"N. "`.

- [ ] **Passo 4: eseguire i test** — stesso comando, atteso: tutti verdi; poi tutta la cartella
  (`.venv/Scripts/python -m pytest retrieval/tests -q`), atteso: 140 + 11 verdi.

- [ ] **Passo 5: commit** di `retrieval/ingest/chunk.py` e `retrieval/tests/test_chunk.py`:
  `retrieval: frammenti degli articoli (commi e lettere) con i metadati del contratto`

**Pausa: fine del compito 1.**

---

### Compito 2: divisione in parti dei commi lunghi

**File:**
- Modifica: `retrieval/ingest/chunk.py` (nuova sezione "Divisione dei testi lunghi" prima di `frammenti_articolo`;
  in `frammenti_articolo` il ramo dei commi oltre il limite)
- Test: `retrieval/tests/test_chunk.py` (in fondo)

**Interfacce:**
- Usa: `Frammento`, `_id`, `_fonte`, `_intestazione_articolo`, `LIMITE_CARATTERI` (compito 1).
- Produce:
  - `raggruppa(pezzi: list[str], spazio: int, separatore: str) -> list[str]`: mette insieme pezzi consecutivi
    uniti da `separatore` finché la lunghezza resta `<= spazio`; un pezzo più lungo di `spazio` sta da solo.
    La userà anche il compito 3 (con `"\n"`).
  - `dividi_in_frasi(testo: str) -> list[str]`: `_FINE_FRASE.split(testo)` (regex della precisazione 1).
  - `dividi_in_parti(testo: str, spazio: int) -> list[str]`: frasi; ogni frase più lunga di `spazio` divisa dopo
    le virgole (`re.compile(r"(?<=,)\s+")`); ogni pezzo ancora troppo lungo diviso tra le parole (`split()`);
    infine `raggruppa(pezzi, spazio, " ")`.

- [ ] **Passo 1: scrivere i test che falliscono**
  - `test_raggruppa_entro_lo_spazio`: `raggruppa(["aaa", "bbb", "ccc"], 7, " ") == ["aaa bbb", "ccc"]`.
  - `test_raggruppa_pezzo_troppo_lungo`: `raggruppa(["aaaaaaaaaa", "b"], 5, " ") == ["aaaaaaaaaa", "b"]`.
  - `test_dividi_in_frasi`: `dividi_in_frasi("Uno. Due; Tre: «Quattro» b) cinque; c) sei.") == ["Uno.", "Due;",
    "Tre:", "«Quattro» b) cinque;", "c) sei."]`.
  - `test_frasi_non_divise`: `dividi_in_frasi("Visto il D.Lgs. 81, art. 3, lettera a) del decreto, ecc. e
    altro.")` restituisce il testo intero in un elemento solo.
  - `test_frase_lunga_divisa_alle_virgole`: `dividi_in_parti("alfa beta, gamma delta, epsilon.", 12) ==
    ["alfa beta,", "gamma delta,", "epsilon."]`.
  - `test_pezzo_lungo_diviso_tra_parole`: `dividi_in_parti("parolalunga altraparola fine", 12) == ["parolalunga",
    "altraparola", "fine"]`.
  - `test_parola_piu_lunga_dello_spazio`: `dividi_in_parti("supercalifragilistico breve", 5) ==
    ["supercalifragilistico", "breve"]`.
  - `test_comma_lungo_in_parti`: art. `"19"`, rubrica `"Obblighi del preposto"`, comma `"1"` con testo
    `" ".join(f"Frase numero {i} del comma lungo." for i in range(80))` → almeno 2 frammenti; `id`
    `[f"art19_c1_p{k}" for k in range(1, n + 1)]`; tutti con `fonte` `"D.Lgs. 81/2008, art. 19, comma 1"` e
    `len(testo) <= LIMITE_CARATTERI`; il primo comincia con `"Art. 19 - Obblighi del preposto\n1. Frase numero 0 "`,
    il secondo con `"Art. 19 - Obblighi del preposto\n1. [...] Frase numero "`; togliendo da ogni testo la prima
    riga e il prefisso (`"1. "` o `"1. [...] "`), `" ".join(parti).split() == testo_del_comma.split()`.
  - `test_limite_compreso`: art. `"9"`, rubrica `"R"` (intestazione `"Art. 9 - R\n1. "`, 14 caratteri): con testo
    `"a" * 1486` (1.500 in tutto) un frammento `art9_c1`; con testo `("abcd " * 300).strip()` frammenti `art9_c1_p1`
    e `art9_c1_p2`.

- [ ] **Passo 2: eseguire i test e vederli fallire** —
  `.venv/Scripts/python -m pytest retrieval/tests/test_chunk.py -q`, atteso: errore di import di `raggruppa` (e
  quindi tutto il file); se si preferisce, importare le funzioni nuove dentro i test per vedere fallire solo quelli.

- [ ] **Passo 3: scrivere le tre funzioni e il ramo dei commi lunghi** in `frammenti_articolo` (design 5.2 punto 3 e
  5.3; precisazioni 2 e 3): spazio come nella precisazione 2; prima parte `"{intestazione}\n{comma}. {parte}"`,
  le successive `"{intestazione}\n{comma}. [...] {parte}"`; `id` con `parte=k`, `fonte` del comma. Commento sulla
  regex con gli esempi della precisazione 1.

- [ ] **Passo 4: eseguire i test** — atteso: tutti verdi in `test_chunk.py` e in tutta la cartella (151 + 9).

- [ ] **Passo 5: commit**: `retrieval: divisione per frasi dei commi oltre il limite`

**Pausa: fine del compito 2.**

---

### Compito 3: frammenti degli allegati e `crea_frammenti`

**File:**
- Modifica: `retrieval/ingest/chunk.py` (sezione "Allegati" dopo gli articoli, poi `crea_frammenti`)
- Test: `retrieval/tests/test_chunk.py` (in fondo)

**Interfacce:**
- Usa: `raggruppa` (compito 2), `Frammento`, `LIMITE_CARATTERI`.
- Produce:
  - `_id_allegato(numero: str, blocco: int) -> str` e `_fonte_allegato(numero: str) -> str` (nella sezione
    "Formati del contratto", accanto a `_id` e `_fonte`).
  - `frammenti_allegato(allegato: Allegato) -> list[Frammento]`
  - `crea_frammenti(decreto: Decreto) -> list[Frammento]`: frammenti degli articoli in ordine, poi degli allegati
    in ordine.

- [ ] **Passo 1: scrivere i test che falliscono**, con un aiuto `_allegato(numero, nome, testo, abrogato=False,
  solo_immagini=False)`.
  - `test_allegato_a_blocchi`: `"IV"`, nome `"Requisiti dei luoghi di lavoro"`, testo `"1. AMBIENTI DI LAVORO\n\n"`
    seguito da 40 righe `f"riga {i} " + "x" * 90` unite da `"\n"` → almeno 2 frammenti, `id`
    `[f"allIV_p{k}" for k in range(1, n + 1)]`; ogni `testo` comincia con `"Allegato IV - Requisiti dei luoghi di
    lavoro\n"`, non contiene `"\n\n"` ed è `<= LIMITE_CARATTERI`; le righe di tutti i blocchi (tolta la prima di
    ognuno) sono le righe non vuote del testo, nello stesso ordine; `fonte` `"D.Lgs. 81/2008, Allegato IV"`;
    `allegato` `"IV"`; `url`, `titolo`, `titolo_nome`, `capo`, `capo_nome`, `sezione`, `sezione_nome`,
    `articolo`, `articolo_rubrica`, `comma` tutti `None`.
  - `test_allegato_senza_nome`: `"XX"`, nome `None`, testo `"Riga."` → testo `"Allegato XX\nRiga."`.
  - `test_riga_piu_lunga_del_limite`: testo `"corta\n" + "y" * 2000 + "\nfinale"` → 3 frammenti, il secondo è la
    riga lunga da sola (oltre il limite).
  - `test_allegato_escluso`: `abrogato=True` → `[]`; `solo_immagini=True` → `[]`.
  - `test_allegato_vuoto`: testo `"\n\n"` → `[]`.
  - `test_id_allegato_bis`: `"I-bis"` → primo `id` `"allI-bis_p1"`.
  - `test_crea_frammenti_ordine`: `Decreto` con art. 73 (un comma), un articolo abrogato, allegato `"IV"` con una
    riga e `avvisi=[]` → `id` `["art73_c1", "allIV_p1"]`.

- [ ] **Passo 2: eseguire i test e vederli fallire** — atteso: import di `frammenti_allegato` non riuscito.

- [ ] **Passo 3: scrivere `frammenti_allegato` e `crea_frammenti`** (design 5.5): righe non vuote
  (`riga.strip()`), intestazione `"Allegato {numero} - {nome}"` o `"Allegato {numero}"`, spazio
  `LIMITE_CARATTERI - len(intestazione + "\n")`, `raggruppa(righe, spazio, "\n")`.

- [ ] **Passo 4: eseguire i test** — atteso: tutti verdi (160 + 7).

- [ ] **Passo 5: commit**: `retrieval: frammenti degli allegati a blocchi di righe e crea_frammenti`

**Pausa: fine del compito 3.**

---

### Compito 4: test sul file vero, comando di controllo, README

**File:**
- Crea: `retrieval/tests/test_chunk_decreto.py`
- Modifica: `retrieval/ingest/chunk.py` (in fondo: `main` e `if __name__ == "__main__":`)
- Modifica: `retrieval/README.md` (nuova sezione "### Chunking (`ingest/chunk.py`)" dopo "Parsing"; "Stato")

**Interfacce:**
- Usa: `crea_frammenti`, `LIMITE_CARATTERI`; `leggi_decreto`, `PERCORSO_PREDEFINITO` da `parse.py`;
  `ALLEGATI_VALIDI` da `retrieval/search.py`.
- Produce: `main(argv: list[str] | None = None) -> None`, uso
  `python -m retrieval.ingest.chunk [percorso] [--id ID] [--articolo N]`.

- [ ] **Passo 1: scrivere i test sul file vero** (fixture `decreto` e `frammenti` con `scope="module"`; docstring
  come in `test_parse_decreto.py`: i valori vengono dal design e dal mock, non da `chunk.py`):
  - `test_art73_c4_come_nel_mock`: `testo` comincia con `"Art. 73 - Informazione, formazione e
    addestramento\n4. Il datore di lavoro provvede "`; `fonte` `"D.Lgs. 81/2008, art. 73, comma 4"`; `titolo`
    `"III"`, `capo` `"I"`; `url` che finisce per `"~art73"`.
  - `test_art37_sezione_iv`: ogni frammento con `articolo == "37"` ha `sezione` `"IV"` e `sezione_nome`
    `"Formazione, informazione e addestramento"`.
  - `test_art2_c1_aa`: `fonte` `"D.Lgs. 81/2008, art. 2, comma 1, lettera aa)"`, `comma` `"1"`.
  - `test_art29_c7_lettere`: `"art29_c7_a"` e `"art29_c7_b"` tra gli `id`, `"art29_c7_c"` no.
  - `test_id_tutti_diversi`.
  - `test_oltre_il_limite_solo_art2_c1_a`: `[f.id for f in frammenti if len(f.testo) > LIMITE_CARATTERI] ==
    ["art2_c1_a"]`.
  - `test_nessun_testo_abrogato`: per i frammenti degli articoli, l'ultima riga del `testo` non comincia (dopo un
    eventuale `"N. "` o `"x) "`) con `"COMMA ABROGATO"`, `"LETTERA SOPPRESSA"`, `"LETTERA ABROGATA"`.
  - `test_conteggi`: `id` della forma `art{a}_c{c}` (regex `r"^art[^_]+_c[^_]+$"`) **876**; lettere
    (`r"^art[^_]+_c[^_]+_(?!p\d+$)[^_]+$"`) **1.065**; insieme degli `(articolo, comma)` con `id` `_p{k}` uguale ai
    13 del design 5.3: `("3","2"), ("3","10"), ("3","12-bis"), ("9","3"), ("11","4-bis"), ("13","6-bis"),
    ("14","1"), ("18","3.1"), ("19","1"), ("26","3"), ("37","11"), ("237","1"), ("300","1")`; insieme degli
    `allegato` dei frammenti = `ALLEGATI_VALIDI` meno `{"3A", "VII", "XXXVII", "XXXVIII", "XXXIX", "XLIII", "XLV",
    "LI"}` (47, i senza testo del contratto).
  - `test_parti_conservano_il_testo`: per ognuno dei 13 commi, come nel test del compito 2, le parole delle parti
    unite sono le parole di `comma.testo` preso dal `decreto`.
  - `test_allegati_conservano_le_righe`: per ogni allegato con testo, le righe dei suoi frammenti (tolta
    l'intestazione) sono le righe non vuote di `allegato.testo`.

- [ ] **Passo 2: eseguirli** — `.venv/Scripts/python -m pytest retrieval/tests/test_chunk_decreto.py -q`. Se uno
  fallisce: `superpowers:systematic-debugging`, mai adattare il valore atteso.

- [ ] **Passo 3: rompere apposta** (sono test aggiunti dopo il codice): (a) togliere `"LETTERA ABROGATA"` da
  `_LETTERA_ESCLUSA` → falliscono `test_nessun_testo_abrogato` e `test_conteggi`; (b) `LIMITE_CARATTERI = 1400`
  → fallisce `test_oltre_il_limite_solo_art2_c1_a` (oggi c'è una lettera tra 1.400 e 1.500 caratteri); (c) unire le righe dei blocchi con `" "` invece di `"\n"` → fallisce
  `test_allegati_conservano_le_righe`. Rimettere tutto e rieseguire.

- [ ] **Passo 4: scrivere i test del comando** (`capsys`, nello stesso file):
  - `test_main_conteggi`: `main([])` stampa una riga che comincia con `"Frammenti: "` e contiene `"art2_c1_a"`
    (elenco di quelli oltre il limite).
  - `test_main_id`: `main(["--id", "art2_c1_aa"])` stampa `"fonte: D.Lgs. 81/2008, art. 2, comma 1, lettera aa)"`.
  - `test_main_articolo`: `main(["--articolo", "29"])` stampa `"art29_c7_a"` e non `"art29_c7_c"`.
  - `test_main_id_inesistente`: `main(["--id", "art999_c1"])` stampa `"Frammento art999_c1 non trovato."`, senza
    eccezioni; `main(["--articolo", "999"])` stampa `"Articolo 999 non trovato."`.

- [ ] **Passo 5: eseguirli e vederli fallire** (`main` non esiste).

- [ ] **Passo 6: scrivere `main`** (design 5.7, stile di `parse.py`): senza opzioni stampa `Frammenti: N`, poi i
  conteggi per tipo (commi interi, lettere, parti, blocchi di allegato) e gli `id` oltre il limite; con `--id` tutti
  i campi del frammento, uno per riga (`nome: valore`, da `asdict`); con `--articolo` `id` e `testo` di ogni
  frammento dell'articolo; testi stampati interi. `sys.stdout.reconfigure(encoding="utf-8")` nel blocco
  `__main__`. Eseguire i test, atteso verdi; poi a mano `.venv/Scripts/python -m retrieval.ingest.chunk` e
  `--id art19_c1_p2` e guardare l'uscita con Diego.

- [ ] **Passo 7: README** — sezione "Chunking": cosa fa (design 1 e 5, in breve), formati di `id` e `fonte` con
  esempi, limite e perché, esclusioni, comando di controllo, conteggi veri stampati dal comando, limiti noti
  (design 7), stabilità degli `id` (5.6), rimando a design e piano. In "Stato" spuntare "chunking e metadati" con il
  numero di test. Togliere da "Parsing" la frase "la divisione in punti è di `chunk.py`" se non più esatta.

- [ ] **Passo 8: verifica finale** — `.venv/Scripts/python -m pytest retrieval/tests -q` (tutti verdi, numero
  annotato), `superpowers:verification-before-completion`, poi commit:
  `retrieval: test sul file vero, comando di controllo e README del chunking`.

**Pausa: fine del compito 4.** Poi revisione finale con un revisore in sola lettura
(`superpowers:requesting-code-review`), HANDOFF e `CLAUDE.local.md`.

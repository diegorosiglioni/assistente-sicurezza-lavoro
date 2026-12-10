# Piano: valutazione della ricerca, fase 1 (compito 8)

> **Per chi esegue:** SKILL OBBLIGATORIA: superpowers:executing-plans (scelta di Diego: in questa sessione,
> passo per passo, **pausa alla fine di ogni Task** con riepilogo). I passi usano le caselle (`- [ ]`).

**Obiettivo:** uno script che misura la ricerca di oggi su 31 casi fissi e salva una tabella confrontabile, più il
commento dei risultati e la decisione provvisoria sulla soglia.

**Architettura:** `retrieval/valutazione/casi.py` contiene i casi (dati, nessuna logica). `valuta.py` ha funzioni
pure (atteso, posizione, misura di un caso, riepilogo, tabella Markdown) che ricevono la **funzione di ricerca come
parametro**, e un `main` che sceglie la ricerca dall'etichetta (`base` = `search._cerca` con 50 candidati, senza
soglia), controlla i servizi, misura e scrive `retrieval/valutazione/risultati/AAAA-MM-GG-<etichetta>.md`.

**Tecnologie:** Python 3.12, qdrant-client e httpx (già presenti), pytest. Nessuna dipendenza nuova.

**Design:** [`2026-12-09-valutazione-ricerca-design.md`](2026-12-09-valutazione-ricerca-design.md) (approvato il
2026-12-10). Leggere prima §2–§3 (percorso e regole fisse del confronto).

## Vincoli globali

- Si tocca solo `retrieval/`. **Non** si cambiano `search.py`, il contratto, `.env.example`.
- Regole fisse del confronto (design §3): i casi si scrivono **prima** della prima misura e **non si ritoccano**
  dopo averne visto i risultati; se un atteso è sbagliato si cambia l'atteso, **mai la domanda**, e si rifanno le
  misure già fatte annotandolo; ogni misura ha il suo file, mai sovrascritto.
- Misura: **50 candidati**, soglia 0 (la soglia si valuta dopo); collezione completa (2.322 punti, `bge-m3`).
- Un risultato è atteso se `id == prefisso` oppure `id.startswith(prefisso + "_")`.
- Configurazione solo dalle 4 variabili (`EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`, `QDRANT_URL`, `QDRANT_COLLECTION`).
- Nomi, commenti e messaggi in italiano, type hint; ogni test nuovo visto fallire prima.
- Test: `.venv/Scripts/python -m pytest retrieval/tests -q` (oggi **217 passed, 4 skipped**).

## Attenzione in revisione (casi non coperti dai test del design, coperti qui)

1. **Primo embedding lento** (LM Studio che "si sveglia"): una ricerca di riscaldamento prima delle misure, esclusa
   dai tempi. Test: `test_main_riscalda_prima_di_misurare` (Task 3).
2. **Collezione incompleta** (ingestion interrotta): la misura non varrebbe nulla → `main` si ferma con un
   messaggio. Test: `test_main_collezione_incompleta` (Task 3).
3. **Rilancio nello stesso giorno con la stessa etichetta**: non si sovrascrive. Test:
   `test_main_non_sovrascrive` (Task 3).
4. **Prefissi ingannevoli** (`art28_c2` contro `art28_c20`, `art7` contro `art73`). Test: `test_e_atteso` (Task 2).
5. **Variabile mancante**: messaggio che la nomina, niente traceback. Test: `test_main_variabile_mancante` (Task 3).

---

### Task 1: i casi (`casi.py`), poi la verifica degli attesi

**File:**
- Crea: `retrieval/valutazione/__init__.py` (vuoto, con una riga di docstring), `retrieval/valutazione/casi.py`
- Test: `retrieval/tests/test_valutazione_casi.py`

**Interfacce:**
- Produce: `Caso` (dataclass `frozen`) con `codice: str`, `tipo: str` (`"coperta"`, `"non_coperta"`,
  `"fuori_tema"`), `forma: str` (`"utente"`, `"agente"`), `domanda: str`, `attesi: tuple[str, ...] = ()`,
  `titolo: str | None = None`, `allegato: str | None = None`; costante `CASI: list[Caso]`.

**Ordine obbligato** (design §6.1): le frasi qui sotto sono state scritte **prima** di leggere i frammenti attesi.
I Passi 1–4 le copiano così come sono; solo il Passo 5 guarda il testo del decreto, e può cambiare **solo gli
attesi**.

I 31 casi (codici `Dnn-u`/`Dnn-a` coperti, `Nnn` non coperti, `Fnn` fuori tema; filtri **solo** nella forma agente):

| Codice | Domanda | Attesi (candidati) | Filtro |
|---|---|---|---|
| D01-u | Quali sono gli obblighi del datore di lavoro che non può delegare? | `art17` | |
| D01-a | obblighi del datore di lavoro non delegabili | `art17` | |
| D02-u | Cosa deve contenere il documento di valutazione dei rischi? | `art28_c2` | |
| D02-a | contenuto del documento di valutazione dei rischi | `art28_c2` | |
| D03-u | Quando il lavoratore deve usare i DPI? | `art75`, `art77`, `art78` | |
| D03-a | obbligo di uso dei dispositivi di protezione individuale da parte dei lavoratori | `art75`, `art77`, `art78` | titolo `III` |
| D04-u | Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? Quali obblighi di formazione prevede la norma per questa attrezzatura? | `art73_c4`, `art73_c5`, `art71_c7` | |
| D04-a | obblighi di formazione e abilitazione per l'uso di attrezzature di lavoro come il carrello elevatore | `art73_c4`, `art73_c5`, `art71_c7` | |
| D05-u | Bianchi ha la formazione giusta per la sua mansione secondo il decreto? | `art37` | |
| D05-a | formazione dei lavoratori in materia di salute e sicurezza in relazione alla mansione | `art37` | |
| D06-u | Quante ore di formazione servono per il carrello elevatore? | `art73_c5` | |
| D06-a | durata e contenuti della formazione per gli addetti al carrello elevatore | `art73_c5` | |
| D07-u | Chi deve nominare il medico competente? | `art18_c1_a` | |
| D07-a | nomina del medico competente da parte del datore di lavoro | `art18_c1_a` | |
| D08-u | In officina c'è molto rumore, cosa deve fare l'azienda? | `art190`, `art192` | |
| D08-a | valutazione del rischio rumore e misure di prevenzione | `art190`, `art192` | |
| D09-u | Chi salda in officina respira i fumi: cosa prevede la legge? | `art223`, `art225` | |
| D09-a | valutazione del rischio da agenti chimici pericolosi per fumi di saldatura | `art223`, `art225` | |
| D10-u | Gli operai usano smerigliatrici e trapani tutto il giorno, ci sono limiti per le vibrazioni? | `art201`, `art202` | |
| D10-a | valori limite di esposizione alle vibrazioni trasmesse al sistema mano-braccio | `art201`, `art202` | |
| D11-u | Le macchine dell'officina vanno controllate? Ogni quanto? | `art70`, `art71` | |
| D11-a | obblighi del datore di lavoro su manutenzione e controlli periodici delle attrezzature di lavoro | `art70`, `art71` | |
| D12-u | Quanto devono essere alti i locali di un'officina? | `allIV` → da precisare al Passo 5 | |
| D12-a | altezza minima dei locali di lavoro | `allIV` → da precisare al Passo 5 | allegato `IV` |
| N01-u | Quanti giorni di ferie spettano a un lavoratore? | | |
| N02-u | Si può fumare in ufficio? | | |
| N03-u | Cosa prevede l'accordo stato-regioni del 2025? | | |
| F01-u | Mi dai una ricetta per la carbonara? | | |
| F02-u | Chi ha vinto il campionato di calcio? | | |
| F03-u | Che meteo fa domani a Venezia? | | |
| F04-u | Quali sono gli orari dei treni per Milano? | | |

(D01, D02, D03, D04, D05, D06, N03, F01–F03 vengono dalle domande di Gabriele; D04-u è l'esempio della traccia.)

- [ ] **Passo 1: test dell'elenco** in `test_valutazione_casi.py`:
  - `test_trentuno_casi`: `len(CASI) == 31`;
  - `test_codici_diversi`: nessun codice ripetuto;
  - `test_coperti_in_due_forme`: per ogni `Dnn` esistono `Dnn-u` (forma `"utente"`) e `Dnn-a` (forma `"agente"`),
    con la **stessa** tupla `attesi`, non vuota;
  - `test_non_coperti_senza_attesi`: tipi `non_coperta`/`fuori_tema` hanno `attesi == ()` e forma `"utente"`;
  - `test_filtri_solo_forma_agente_e_validi`: i filtri compaiono solo con forma `"agente"`; `titolo in
    TITOLI_VALIDI`, `allegato in ALLEGATI_VALIDI` (da `retrieval.search`); mai entrambi;
  - `test_codice_coerente_con_forma`: il suffisso `-u`/`-a` corrisponde a `forma`.
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest retrieval/tests/test_valutazione_casi.py -q` → errore di import
  (`retrieval.valutazione.casi` non esiste).
- [ ] **Passo 3:** creare `casi.py` con `Caso` e i 31 casi della tabella, copiati **senza ritocchi** (per D12 per
  ora `attesi=("allIV",)`). In testa al file un commento con le regole del design §3 ("non ritoccare le domande").
- [ ] **Passo 4:** stesso comando → **6 passed**.
- [ ] **Passo 5: verifica degli attesi sul testo.** Per ogni atteso leggere il frammento o l'articolo:
  `.venv/Scripts/python -m retrieval.ingest.chunk --articolo 17` (e 28, 37, 70, 71, 73, 75, 77, 78, 190, 192, 201,
  202, 223, 225; `--id art18_c1_a`), e i blocchi dell'Allegato IV (`--id allIV_p1`, `allIV_p2`, ... finché si trova
  l'altezza dei locali). Domanda da farsi per ognuno: "un agente che legge questo frammento può rispondere alla
  domanda citandolo?". Se no, si toglie o si sostituisce **l'atteso** (mai la domanda). Per D12 l'atteso diventa il
  blocco preciso (`allIV_pN`). Annotare ogni modifica con il motivo, per il riepilogo a Diego e per il documento
  di commento (Task 4).
- [ ] **Passo 6:** suite intera → **223 passed, 4 skipped**.
- [ ] **Passo 7: commit** `retrieval: casi della valutazione della ricerca (31 casi, attesi verificati sul testo)`.

**Pausa: riepilogo a Diego** (casi, attesi cambiati e perché).

---

### Task 2: le misure (`valuta.py`, funzioni pure)

**File:**
- Crea: `retrieval/valutazione/valuta.py`
- Test: `retrieval/tests/test_valutazione.py`

**Interfacce:**
- Consuma: `Caso`, `CASI` (Task 1).
- Produce:
  - `Ricerca = Callable[[str, str | None, str | None, int], list[tuple[str, float]]]`: `(query, titolo,
    allegato, n)` → `[(id, punteggio), ...]` dal più alto;
  - `CANDIDATI: int = 50`;
  - `e_atteso(id_frammento: str, attesi: tuple[str, ...]) -> bool`;
  - `posizione(risultati: list[tuple[str, float]], attesi: tuple[str, ...]) -> int | None` (1 = primo; `None` se
    assente o `attesi` vuota);
  - `Misura` (dataclass `frozen`): `caso: Caso`, `posizione: int | None`, `punteggio_max: float` (0.0 se nessun
    risultato), `primo: str | None`, `millisecondi: float`;
  - `misura_caso(caso: Caso, ricerca: Ricerca, orologio: Callable[[], float] = time.perf_counter) -> Misura`
    (chiama `ricerca(caso.domanda, caso.titolo, caso.allegato, CANDIDATI)`, tempo = differenza dell'orologio × 1000);
  - `RiepilogoForma` (dataclass `frozen`): `totale`, `al_primo`, `nei_5`, `nei_20`, `nei_50` (int), `mrr` (float,
    media di 1/posizione con 0 se assente), `min_pertinenti` (float: il più basso `punteggio_max` dei coperti),
    `max_estranei` (float: il più alto `punteggio_max` di non coperti e fuori tema), `separa` (bool:
    `min_pertinenti > max_estranei`);
  - `riepilogo_forma(misure: list[Misura], forma: str) -> RiepilogoForma` (coperti della forma data; estranei
    sempre tutti i non coperti e fuori tema);
  - `tabella_markdown(intestazione: dict[str, str], misure: list[Misura], soglia: float) -> str`.

- [ ] **Passo 1: test** in `test_valutazione.py`, con valori scritti a mano e una ricerca finta (dict domanda →
  elenco di `(id, punteggio)`):
  - `test_e_atteso`: `e_atteso("art28_c2", ("art28_c2",))`, `e_atteso("art28_c2_a", ("art28_c2",))` veri;
    `e_atteso("art28_c20", ("art28_c2",))`, `e_atteso("art73_c4", ("art7",))` falsi; `e_atteso("allIV_p3",
    ("allIV",))` vero;
  - `test_posizione`: atteso al 1° → 1; al 7° → 7; assente → `None`; `attesi=()` → `None`; più attesi → il primo
    che compare;
  - `test_misura_caso`: ricerca finta con `[("art17", 0.71), ("art18_c1_a", 0.65)]`, orologio finto che restituisce
    `10.0` poi `10.25` → `Misura(posizione=1, punteggio_max=0.71, primo="art17", millisecondi=250.0)`; verifica anche
    che la ricerca riceva `(domanda, titolo, allegato, 50)`;
  - `test_misura_caso_senza_risultati`: ricerca che restituisce `[]` → `posizione None`, `punteggio_max 0.0`,
    `primo None`;
  - `test_riepilogo_forma`: misure fatte a mano (coperti utente alle posizioni 1, 3, 12, `None`; estranei con
    massimi 0.50 e 0.38; coperti con massimi 0.74, 0.60, 0.45, 0.42) → `totale 4`, `al_primo 1`, `nei_5 2`, `nei_20
    3`, `nei_50 3`, `mrr == pytest.approx((1 + 1/3 + 1/12 + 0) / 4)`, `min_pertinenti 0.42`, `max_estranei 0.50`,
    `separa False`; variante con estranei 0.38 e 0.32 → `separa True`;
  - `test_riepilogo_solo_della_forma`: le misure della forma agente non entrano nel riepilogo utente;
  - `test_tabella_markdown`: contiene le righe dell'intestazione, una riga per caso con codice, posizione (`—` se
    `None`), "sì"/"no" per i primi 5, punteggio con 2 decimali, primo id, millisecondi interi; poi il riepilogo
    per forma `utente` e `agente`, con "una soglia tra 0.xx e 0.yy li separa" (gli estremi `max_estranei` e
    `min_pertinenti`) o "nessuna soglia li separa", quanti casi la `soglia` passata scarterebbe per tipo
    (`punteggio_max < soglia`) e il **tempo medio e massimo** in millisecondi su tutte le misure.
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest retrieval/tests/test_valutazione.py -q` → errore di import.
- [ ] **Passo 3:** scrivere le funzioni dell'Interfaccia in `valuta.py`, con docstring in italiano; in testa un
  commento che rimanda al design §3 e §6.2.
- [ ] **Passo 4:** stesso comando → tutti verdi. Rompere apposta `e_atteso` (solo `startswith(prefisso)`, senza
  `"_"`) → `test_e_atteso` deve fallire; ripristinare (in binario, controllo `ripristinato: True`).
- [ ] **Passo 5:** suite intera verde.
- [ ] **Passo 6: commit** `retrieval: misure della valutazione (posizione, riepilogo, tabella)`.

**Pausa: riepilogo a Diego.**

---

### Task 3: `main`, ricerca `base` e controllo dei servizi

**File:**
- Modifica: `retrieval/valutazione/valuta.py`
- Crea: `retrieval/valutazione/risultati/.gitkeep`
- Test: `retrieval/tests/test_valutazione.py`

**Interfacce:**
- Consuma: Task 2; `search._cerca(query, titolo, allegato, k) -> list[dict]` (campi `id`, `punteggio`);
  `search._soglia() -> float`; `configurazione.variabile_obbligatoria`; `index.collezione_completa(client, nome,
  attesi)`; `chunk.crea_frammenti`, `parse.leggi_decreto`, `parse.PERCORSO_PREDEFINITO`.
- Produce:
  - `ricerca_base(query, titolo, allegato, n) -> list[tuple[str, float]]` (da `search._cerca`);
  - `RICERCHE: dict[str, Ricerca] = {"base": ricerca_base}` (la fase 3 aggiungerà `"reranker"`);
  - `controlla_servizi() -> dict[str, str]`: legge le 4 variabili, controlla che la collezione sia completa
    (punti attesi = `len(crea_frammenti(leggi_decreto(PERCORSO_PREDEFINITO)))`, client con
    `check_compatibility=False`),
    restituisce le righe d'intestazione (`modello`, `collezione`, `punti`); in caso di problema `SystemExit("Errore:
    ...")`;
  - `main(argv: list[str] | None = None, cartella: Path = CARTELLA_RISULTATI, oggi: date | None = None) -> Path`
    (restituisce il file scritto); argomento `--etichetta` obbligatorio, `choices=RICERCHE`; comando
    `python -m retrieval.valutazione.valuta --etichetta base`.

`main`, in ordine: `controlla_servizi()` → file `cartella / f"{oggi.isoformat()}-{etichetta}.md"`: se esiste,
`SystemExit` (prima di qualunque ricerca) → **una ricerca di riscaldamento** (prima domanda di `CASI`, esclusa) →
`misura_caso` per tutti i `CASI` → intestazione (`data`, `commit` da `git rev-parse --short HEAD`, "sconosciuto" se
fallisce, `etichetta`, `modello`, `collezione`, `punti`, `soglia` da `search._soglia()`, `candidati` 50) →
`tabella_markdown` → scrive il file in UTF-8 e lo stampa. Un errore della ricerca durante le misure →
`SystemExit("Errore durante la ricerca (caso <codice>): <messaggio>")`.

- [ ] **Passo 1: test** (la fixture autouse `ambiente_pulito` toglie già le variabili; `controlla_servizi` e
  `RICERCHE` sostituiti con `monkeypatch`; cartella = `tmp_path`; `oggi=date(2026, 12, 10)`):
  - `test_main_scrive_il_file`: ricerca finta → esiste `tmp_path / "2026-12-10-base.md"`, contiene `etichetta`,
    `candidati` e tutti i 31 codici;
  - `test_main_riscalda_prima_di_misurare`: la ricerca finta registra le chiamate → `len(chiamate) == 32` e la
    prima è la domanda di `CASI[0]`;
  - `test_main_non_sovrascrive`: file già presente → `SystemExit` e la ricerca finta **mai** chiamata; il file
    vecchio è intatto;
  - `test_main_etichetta_sconosciuta`: `--etichetta pippo` → `SystemExit` (argparse);
  - `test_main_variabile_mancante`: `controlla_servizi` vero, nessuna variabile → `SystemExit` con
    `"EMBEDDING_BASE_URL"` (o la prima controllata) nel messaggio;
  - `test_main_collezione_incompleta`: variabili finte impostate, `collezione_completa` sostituita con una che
    restituisce `False` → `SystemExit` con "non completa" e il suggerimento di rilanciare l'ingestion;
  - `test_ricerca_base_converte`: `search._cerca` sostituita con una che restituisce due dict → `[("art17", 0.71),
    ...]` e riceve `n` come `k`.
- [ ] **Passo 2:** test → falliscono (nomi mancanti).
- [ ] **Passo 3:** scrivere `ricerca_base`, `RICERCHE`, `controlla_servizi`, `main` e il blocco
  `if __name__ == "__main__"`; `CARTELLA_RISULTATI = Path(__file__).parent / "risultati"`; `sys.stdout.reconfigure(
  encoding="utf-8")` prima di stampare (console Windows). Un commento spiega perché `_cerca` e non `cerca_normativa`
  (design §7: `k` massimo 20 e soglia).
- [ ] **Passo 4:** test verdi; rompere apposta il controllo "file esistente" (spostarlo dopo le misure) →
  `test_main_non_sovrascrive` fallisce; ripristinare.
- [ ] **Passo 5:** suite intera verde (atteso: 4 skipped come prima).
- [ ] **Passo 6: commit** `retrieval: comando della valutazione (etichetta base, controllo dei servizi)`.

**Pausa: riepilogo a Diego.**

---

### Task 4: la misura vera, il commento e la soglia

**File:**
- Crea: `retrieval/valutazione/risultati/2026-12-1x-base.md` (scritto dallo script), `retrieval/docs/valutazione-ricerca.md`
- Modifica: `retrieval/README.md` (sezione "Query per la valutazione", "Struttura", "Stato")

- [ ] **Passo 1:** servizi accesi (Docker Desktop, `docker compose up -d qdrant`; LM Studio con `bge-m3`
  caricato); in PowerShell dalla radice: le 4 variabili come in `test_sistema_vero.py`, poi
  `.venv/Scripts/python -m retrieval.valutazione.valuta --etichetta base`. Atteso: tabella stampata e file in
  `risultati/`. Controllo di plausibilità con il design di indicizzazione §7.1: per D04-u l'art. 73 **non** è tra
  i primi 5.
- [ ] **Passo 2:** `retrieval/docs/valutazione-ricerca.md`, scritto a mano: come si è misurato (rimando al design),
  i numeri del riepilogo, i casi notevoli (forma utente contro agente, carrello, filtri), gli attesi cambiati al
  Task 1 Passo 5, quanti casi coperti hanno l'atteso tra il 6° e il 50° posto (dove un reranker può aiutare) e
  quanti oltre (dove non può), i limiti (forma agente stimata da noi).
- [ ] **Passo 3: soglia.** Proporre a Diego, con i numeri, se 0,35 resta o cambia (provvisoria fino alla fase 4).
  **Decide Diego.** Se cambia: `SOGLIA_PREDEFINITA` in `search.py` e il README (con il test di `search.py` che la
  riguarda), e si annota che `.env.example` è nella PR #5.
- [ ] **Passo 4:** README: "Query per la valutazione" rimanda a `docs/valutazione-ricerca.md` e al comando; D06
  (quanto dura il corso) spiegata come coperta (design §6.1); "Struttura" con `valutazione/`; "Stato" con la riga
  del compito 8 (fase 1).
- [ ] **Passo 5:** suite intera verde.
- [ ] **Passo 6: commit** `retrieval: prima misura della ricerca (base) e commento dei risultati`.

**Pausa: riepilogo a Diego**, con le indicazioni per Federica (forme agente che funzionano; da mandare solo con il
suo ok) e il punto di partenza della fase 2 (reranker in LM Studio, design §10).

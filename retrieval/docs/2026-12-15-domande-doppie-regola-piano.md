# Domande doppie: regola sulle parti incomplete — piano di implementazione

> **Per chi esegue:** SKILL RICHIESTA: superpowers:executing-plans (in sessione, niente subagenti, come vuole Diego:
> **pausa alla fine di ogni Task** con riepilogo, e **pausa per la decisione di Diego** dopo le misure). I passi
> usano le caselle (`- [ ]`).

**Obiettivo:** le parti di una domanda doppia che non si capiscono da sole si cercano con la domanda intera; poi si
misura se così la divisione passa il criterio (domande nuove **e** vecchie) e Diego decide accesa o spenta.

**Architettura:** in `retrieval/divisione.py` una funzione pura `parte_incompleta` e una `_completa` applicata da
`dividi` dopo `_pulisci`: `cerca_normativa`, `valuta.ricerca_doppie` e `doppie.py --giudizi` la usano senza
modifiche. In `casi.py` le 23 domande nuove congelate; in `doppie.py` l'opzione `--gruppo nuove` (copertura delle
8 doppie + posizioni delle 15 singole) e in `valuta.py`/`doppie.py` un `--suffisso` per rimisurare lo stesso giorno
senza sovrascrivere.

**Tecnologie:** Python 3.12, pytest (venv `.venv`); LM Studio e Qdrant solo per le misure del Task 2.

**Design:** `retrieval/docs/2026-12-15-domande-doppie-regola-design.md` (`d3b1fe6`), approvato da Diego in chat
(2026-12-15, "approvo il piano continua") con il **criterio doppio**. Design di partenza:
`retrieval/docs/2026-12-15-domande-doppie-design.md` ("Misura e criterio").

## Vincoli globali

- Lavorare solo in `retrieval/`. **Non toccare** `agent/`, `mcp_server/`, `docker-compose.yml`, `.env.example`,
  `docs/contratti.md`. Contratto §1 invariato.
- **Non cambiano**: `PROMPT_SISTEMA`, `SCHEMA_RISPOSTA`, `_scegli_a_turno`, l'interruttore `RETRIEVAL_DIVIDI_DOMANDE`,
  i criteri dei due design.
- Regola (copiata dal design): una parte è **incompleta** se ha **meno di 4 parole** (`len(parte.split()) < 4`),
  **comincia con una lettera minuscola** o **finisce con ":"**. Per una parte incompleta si cerca con la **domanda
  intera** al suo posto; poi i doppioni si tolgono; con meno di 2 ricerche diverse si fa la ricerca di oggi.
- Le 23 domande e i loro attesi si copiano **alla lettera** dal design (sono congelate): mai ritoccarle.
- Criterio (accesa nella demo solo se passano **tutti e due**):
  1. **nuove**: copertura delle 8 doppie entro 3 **almeno +2** su `base`; 15 singole al massimo **1 caso in meno**
     nei primi 5 e MRR non peggiore di **1/15 ≈ 0,067**; tempo medio per ricerca al massimo **~10 s in più**;
  2. **vecchie** (rimisurate con la regola): copertura delle 12 doppie almeno +2 su `base`; casi fissi forma utente
     e forma agente e 30 estese: su ogni misura al massimo 1 caso in meno nei primi 5 e MRR non peggiore di un caso
     (≈0,083 su 12, ≈0,033 su 30); tempo al massimo ~10 s in più.
- Le basi vecchie **non si rimisurano** (la regola non tocca `base`): `2026-12-15-base.md`,
  `2026-12-15-query-reali-estesi-base.md`, `2026-12-15-copertura-base.md`.
- Misure **in fila**, mai in parallelo ad altre chiamate al 7B (falsano i tempi). Dall'host `127.0.0.1`.
- Italiano; type hint; commenti nei punti non ovvi. Script Python mai in un heredoc.
- Test: `.venv/Scripts/python -m pytest retrieval/tests -q` (oggi 559 passed, 5 skipped).
- Commit `retrieval: ...` con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Nessun push senza il sì di
  Diego.

## Punti da sorvegliare (Review Focus)

1. **Parte con spazi o ":" seguito da spazi** ("Elena Conti è RLS:  "): `parte_incompleta` fa `strip()` da sola, non
   si fida di chi la chiama → test `test_parte_incompleta` (caso "due_punti_con_spazi").
2. **Iniziale non alfabetica** («, cifra, "D.Lgs."): non è "minuscola", la parte non è incompleta per questo
   → test `test_parte_incompleta` (casi "virgolette", "cifra").
3. **Minuscola accentata** ("è obbligatorio…"): è minuscola → incompleta → test `test_parte_incompleta` ("accentata").
4. **Più parti incomplete**: la domanda intera compare **una volta sola** e con meno di 2 ricerche diverse si torna
   alla ricerca di oggi → `test_dividi_due_incomplete_una_volta` e `test_dividi_tutte_incomplete_e_singola`.
5. **Rimisurare lo stesso giorno**: un nome di file già usato ferma la misura **prima** di qualunque ricerca, anche
   con `--suffisso`; un suffisso con "/" o spazi è rifiutato → `test_main_suffisso` (valuta e doppie).

---

### Task 1: la regola in `dividi`

**File:**
- Modifica: `retrieval/divisione.py`
- Modifica: `retrieval/tests/test_divisione.py`
- Modifica: `retrieval/README.md` (sezione "Domande doppie": un paragrafo sulla regola)

**Interfacce:**
- Produce: `PAROLE_MINIME: int = 4`; `parte_incompleta(parte: str) -> bool`;
  `_completa(domanda: str, parti: list[str]) -> list[str]`; `dividi` invariata nella firma, ora restituisce
  `_completa(domanda, _pulisci(domanda, parti))` se doppia.

- [ ] **Passo 1: commit delle 5 misure del Task 5 vecchio (prima di toccare il codice)**

```bash
git add retrieval/valutazione/risultati/2026-12-15-{doppie,query-reali-estesi-doppie,copertura-base,copertura-doppie,giudizi-singole}.md
git commit -m "retrieval: misure del Task 5 delle domande doppie (criterio 2 non passato)"
```
Controllare con `git status --short` che resti solo `retrieval/lezioni/`.

- [ ] **Passo 2: test che falliscono** (in `test_divisione.py`, sezione nuova "--- regola sulle parti incomplete")

```python
@pytest.mark.parametrize("parte, atteso", [
    ("Ogni quanto?", True),                                   # 2 parole
    ("Che requisiti servono?", True),                         # 3 parole
    ("E se sono stranieri?", False),                          # 4 parole e maiuscola (P05 del design)
    ("che non può delegare?", True),                          # minuscola
    ("è obbligatorio il corso di formazione?", True),         # minuscola accentata
    ("Elena Conti è RLS:", True),                             # ":" finale
    ("Elena Conti è RLS:  ", True),                           # ":" finale con spazi
    ("Le macchine dell'officina vanno controllate?", False),
    ("«Chi nomina il medico competente?»", False),            # iniziale non alfabetica
    ("81 articoli parlano di formazione?", False),            # cifra iniziale
    ("Chi   nomina il   medico?", False),                     # spazi ripetuti: 4 parole
], ids=["due_parole", "tre_parole", "quattro_parole", "minuscola", "accentata", "due_punti",
        "due_punti_con_spazi", "completa", "virgolette", "cifra", "spazi_ripetuti"])
def test_parte_incompleta(parte, atteso):
    assert parte_incompleta(parte) is atteso


def test_dividi_parte_incompleta_diventa_domanda(divisione_finta):
    domanda = "Le macchine dell'officina vanno controllate? Ogni quanto?"
    divisione_finta["risposta"] = _risposta_json(True, ["Le macchine dell'officina vanno controllate?", "Ogni quanto?"])
    assert dividi(domanda) == ["Le macchine dell'officina vanno controllate?", domanda]


def test_dividi_domanda_intera_al_posto_giusto_e_senza_spazi(divisione_finta):
    # La domanda intera prende il POSTO della parte incompleta; gli spazi agli estremi si tolgono.
    divisione_finta["risposta"] = _risposta_json(True, ["Ogni quanto?", "Chi controlla le scale portatili?"])
    assert dividi("  Ogni quanto e chi controlla le scale portatili?  ") == [
        "Ogni quanto e chi controlla le scale portatili?", "Chi controlla le scale portatili?"]


def test_dividi_due_incomplete_una_volta(divisione_finta):
    divisione_finta["risposta"] = _risposta_json(
        True, ["Chi nomina il medico competente?", "Ogni quanto?", "che cosa controlla?"])
    assert dividi("Chi nomina il medico competente? Ogni quanto? che cosa controlla?") == [
        "Chi nomina il medico competente?", "Chi nomina il medico competente? Ogni quanto? che cosa controlla?"]


def test_dividi_tutte_incomplete_e_singola(divisione_finta):
    divisione_finta["risposta"] = _risposta_json(True, ["Ogni quanto?", "che non può delegare?"])
    assert dividi("Ogni quanto si fa e che non può delegare?") == []
```
`test_pulizia_delle_parti` oggi usa parti di una parola ("a", "b"), che la regola renderebbe incomplete: va
riscritto chiamando direttamente `divisione._pulisci("domanda", [...])` con le stesse parti e gli stessi `assert`
(la pulizia resta da sola, la regola ha i suoi test).

- [ ] **Passo 3: eseguire e vedere fallire**

Run: `.venv/Scripts/python -m pytest retrieval/tests/test_divisione.py -q`
Atteso: errore di import di `parte_incompleta` (tutti i test del file falliscono alla raccolta).

- [ ] **Passo 4: implementare in `retrieval/divisione.py`**

`PAROLE_MINIME: int = 4` con commento: stessa soglia di `PAROLE_MINIME_DOMANDA` dell'agente, ripetuta e non
importata (`retrieval/` non dipende da `agent/`). `parte_incompleta(parte)`: `strip()`, poi le tre condizioni del
design (minuscola: `testo[:1].islower()`). `_completa(domanda, parti)`: sostituisce ogni parte incompleta con
`domanda.strip()`, toglie i doppioni con `_chiave` mantenendo l'ordine, `[]` se ne restano meno di 2. In `dividi`:
`return _completa(domanda, _pulisci(domanda, parti)) if doppia else []`. Aggiornare la docstring del modulo (un
paragrafo "Regola sulle parti incomplete" con il perché: il 7B non completa "Ogni quanto?", rimando al design) e
quella di `dividi`.

- [ ] **Passo 5: test verdi e suite**

Run: `.venv/Scripts/python -m pytest retrieval/tests -q`
Atteso: tutto verde (559 + i nuovi), 5 skipped.

- [ ] **Passo 6: prove di mutazione** (copia nello scratchpad, sostituzione, test, ricopia con `cmp`): `< 4` → `< 3`;
  senza `strip()` in `parte_incompleta`; senza togliere i doppioni in `_completa`; `_completa` non chiamata in
  `dividi`. Ognuna deve far fallire almeno un test.

- [ ] **Passo 7: README** (sezione "Domande doppie", dopo la descrizione della divisione): la regola in una frase,
  l'esempio "Ogni quanto?" del design, rimando al design della regola.

- [ ] **Passo 8: commit**

```bash
git add retrieval/divisione.py retrieval/tests/test_divisione.py retrieval/README.md
git commit -m "retrieval: regola sulle parti incomplete nella divisione delle domande doppie"
```

**PAUSA: riepilogo a Diego.**

---

### Task 2: domande nuove, misura e decisione

**File:**
- Modifica: `retrieval/valutazione/casi.py` (`CASI_DOPPI_NUOVI`, `CASI_SINGOLI_NUOVI`)
- Modifica: `retrieval/valutazione/doppie.py` (`--gruppo vecchie|nuove`, `--suffisso`)
- Modifica: `retrieval/valutazione/valuta.py` (`--suffisso`, `suffisso_valido`)
- Modifica: `retrieval/tests/test_valutazione_casi.py`, `retrieval/tests/test_doppie.py`,
  `retrieval/tests/test_valutazione.py`
- Modifica: `retrieval/README.md` ("Misura della divisione": comandi nuovi; comando delle 30 estese corretto in
  `--nome estesi --da-file retrieval/valutazione/risultati/2026-12-15-query-reali-estesi.json`)
- Crea: `.superpowers/sdd/2026-12-15-domande-doppie-regola-piano/misure.sh` (non versionato)
- Crea (dalle misure): file in `retrieval/valutazione/risultati/`

**Interfacce:**
- Consuma: `dividi` con la regola (Task 1); `CasoDoppio`, `Caso`, `copertura`, `misura_doppio`,
  `tabella_copertura`, `valuta.misura_caso`, `valuta.riepilogo_forma`, `valuta._righe_riepilogo`.
- Produce:
  - `casi.CASI_DOPPI_NUOVI: list[CasoDoppio]` (P01–P08) e `casi.CASI_SINGOLI_NUOVI: list[Caso]` (S01–S15,
    `tipo="coperta"`, `forma="utente"`, codici senza "-u", come nel design);
  - `valuta.suffisso_valido(valore: str) -> str` (tipo argparse: minuscole, cifre e trattini interni, come `_nome`
    di `query_reali.py`; altrimenti `argparse.ArgumentTypeError`) e `--suffisso` facoltativo: file
    `{data}-{etichetta}-{suffisso}.md`;
  - `doppie.py`: `--gruppo` (`vecchie` predefinito = comportamento di oggi; `nuove`) e `--suffisso`. Nomi dei file:
    `copertura-{etichetta}`, `giudizi-singole` (vecchie); `copertura-nuove-{etichetta}`, `giudizi-nuove` (nuove);
    con `--suffisso` si aggiunge `-{suffisso}`.

- [ ] **Passo 1: test dei casi nuovi che falliscono** (in `test_valutazione_casi.py`)

`test_casi_nuovi_conteggi_e_codici` (8 doppie `P01`..`P08` con 2 parti ognuna, tutte con attesi; 15 singole
`S01`..`S15` coperte in forma utente, senza filtri); `test_casi_nuovi_uguali_al_design` (per ogni caso la riga
`f"| {codice} | {domanda} |"` compare nel file del design: domande congelate copiate alla lettera);
`test_attesi_nuovi_esistono_nel_decreto` (stessa regola del prefisso di `test_attesi_doppi_esistono_nel_decreto`);
`test_casi_nuovi_codici_e_domande_non_in_casi` (nessun codice e nessuna domanda già in `CASI`, `CASI_ESTESI`,
`CASI_DOPPI`).

- [ ] **Passo 2: eseguire e vedere fallire** — `pytest retrieval/tests/test_valutazione_casi.py -q`: ImportError.

- [ ] **Passo 3: scrivere i 23 casi in `casi.py`** in fondo, con un commento sul perché (domande scritte dopo il
  design della regola e congelate con `d3b1fe6`, prima di qualunque prova: decidono la misura) e i tre gruppi
  delle doppie (P01–P03 parti indipendenti, P04–P06 seconda parte dipendente, P07–P08 una frase con "e").

- [ ] **Passo 4: test verdi** — stesso comando: PASS.

- [ ] **Passo 5: test di `--suffisso` e `--gruppo` che falliscono**

In `test_valutazione.py`: `test_main_suffisso` (con `--suffisso regola` il file è `2026-12-15-doppie-regola.md`;
se esiste già: `SystemExit` **prima** di qualunque ricerca, ricerca finta mai chiamata; `--suffisso "a/b"` e
`"Regola"` → `SystemExit` di argparse). In `test_doppie.py`: `test_main_suffisso` (`--etichetta doppie --suffisso
regola` → `2026-12-15-copertura-doppie-regola.md`; `--giudizi --suffisso regola` → `2026-12-15-giudizi-singole-regola.md`;
file già esistente → `SystemExit` senza ricerche); `test_main_gruppo_nuove` (ricerca finta; il file
`2026-12-15-copertura-nuove-doppie.md` contiene una riga per ogni `P01`..`P08` e una per ogni `S01`..`S15`, la riga
"coperte entro 3: … su 8" e il riepilogo delle singole con "nei primi 5" e "MRR"; le domande ricevute dalla ricerca
sono quelle dei casi nuovi, nessuna di `CASI_DOPPI`); `test_main_giudizi_nuove` (giudica le 15 singole nuove, file
`2026-12-15-giudizi-nuove.md`, "su 15").

- [ ] **Passo 6: eseguire e vedere fallire** — `pytest retrieval/tests/test_valutazione.py retrieval/tests/test_doppie.py -q`.

- [ ] **Passo 7: implementare**

`valuta.py`: `suffisso_valido` e `--suffisso` (default nessuno), nome del file come sopra. `doppie.py`: le due
opzioni; `_misura_copertura` riceve la lista dei casi doppi e, con `nuove`, misura anche le singole con
`valuta.misura_caso` (stessa ricerca, dopo le doppie, stesso "misura o fermati") e aggiunge al documento una sezione
"Domande singole nuove" (codice, posizione, nei primi 5, ms) con `valuta._righe_riepilogo(valuta.riepilogo_forma(
misure, "utente"))` e i tempi; `_singole()` restituisce `CASI_SINGOLI_NUOVI` con `nuove`. Aggiornare la docstring
del modulo con i comandi nuovi.

- [ ] **Passo 8: suite verde** — `.venv/Scripts/python -m pytest retrieval/tests -q`: tutto verde, 5 skipped.

- [ ] **Passo 9: README e commit**

README: comandi del passo 10, comando delle estese corretto. Commit:
```bash
git add retrieval/valutazione/casi.py retrieval/valutazione/doppie.py retrieval/valutazione/valuta.py retrieval/tests/test_valutazione_casi.py retrieval/tests/test_doppie.py retrieval/tests/test_valutazione.py retrieval/README.md
git commit -m "retrieval: 23 domande nuove e misura della regola (--gruppo nuove, --suffisso)"
```

- [ ] **Passo 10: misure** (controllare prima LM Studio con `qwen2.5-7b-instruct-1m` e `text-embedding-bge-m3`, e
  Qdrant). `misure.sh` come quello del piano vecchio (stesse variabili su `127.0.0.1`, log `m*.log` nella sua
  cartella), in background, in quest'ordine:

```bash
$P -m retrieval.valutazione.doppie --gruppo nuove --etichetta base
$P -m retrieval.valutazione.doppie --gruppo nuove --etichetta doppie
$P -m retrieval.valutazione.doppie --gruppo nuove --giudizi
$P -m retrieval.valutazione.doppie --etichetta doppie --suffisso regola
$P -m retrieval.valutazione.valuta --etichetta doppie --suffisso regola
$P -m retrieval.valutazione.query_reali --nome estesi-regola --casi estesi --etichetta doppie --da-file retrieval/valutazione/risultati/2026-12-15-query-reali-estesi.json
$P -m retrieval.valutazione.doppie --giudizi --suffisso regola
```
Atteso: `exit 0` per tutte e 7.

- [ ] **Passo 11: tabella del criterio** (contare dai file, non a memoria): per ognuno dei due punti del criterio,
  ogni misura con base, regola, differenza, soglia, ✅/❌; accanto, per confronto, la misura senza regola
  (`2026-12-15-doppie.md`, `-copertura-doppie.md`, `-query-reali-estesi-doppie.md`). Elencare i casi che cambiano
  posizione e, dai giudizi, le singole nuove che la divisione cambia (parti dopo la regola).

- [ ] **Passo 12: commit delle misure**

```bash
git add retrieval/valutazione/risultati/
git commit -m "retrieval: misure della regola sulle parti incomplete (domande nuove e vecchie)"
```

**PAUSA: decisione di Diego (accesa o spenta).** Poi si riprende il Task 5 del piano vecchio (documenti) con il
suo ledger.

# Domande doppie in `cerca_normativa` — piano di implementazione

> **Per chi esegue:** SKILL RICHIESTA: superpowers:executing-plans (in sessione, come vuole Diego: **pausa alla fine
> di ogni Task** con riepilogo). I passi usano le caselle (`- [ ]`).

**Obiettivo:** quando la domanda è doppia, `cerca_normativa` fa una ricerca per parte e sceglie i k risultati a turno,
così l'agente riceve passaggi di ogni parte; accesa nella demo solo se passa il criterio.

**Architettura:** modulo nuovo `retrieval/divisione.py` (una chiamata a LM Studio con schema JSON: `doppia` e
`parti`); in `search.py` una funzione di ripiego `_parti` e una funzione pura `_scegli_a_turno`; nella valutazione
l'etichetta `doppie` (casi fissi ed estesi, riusando `valuta.py` e `query_reali.py`) e uno script nuovo per la
copertura delle 12 domande doppie.

**Tecnologie:** Python 3.12, httpx, qdrant-client, pytest (venv `.venv`).

**Design:** `retrieval/docs/2026-12-15-domande-doppie-design.md` (leggerlo prima: i valori vengono da lì).

## Vincoli globali

- Lavorare solo in `retrieval/`. **Non toccare** `agent/`, `mcp_server/`, `docker-compose.yml`, `.env.example`,
  `docs/contratti.md`.
- Contratto §1 invariato: al massimo `k` risultati, `punteggio` = coseno 0..1, risultati ordinati dal più alto, campo
  `query` = la domanda ricevuta.
- `cerca_normativa` non solleva mai eccezioni; ogni guasto della divisione = ricerca di oggi + `log.warning`.
- Accesa se `LLM_BASE_URL` e `LLM_MODEL` sono impostate e non vuote **e** `RETRIEVAL_DIVIDI_DOMANDE` non vale `"0"`
  (assente = accesa). Con reranker o riscrittura accesi la divisione non si usa.
- Chiamata: `POST {LLM_BASE_URL}/chat/completions`, `model` = `LLM_MODEL`, `temperature` 0, `max_tokens` 150,
  timeout 20 s, `response_format` con schema `{"doppia": bool, "parti": [string]}`. Parti: al massimo 3, al massimo
  200 caratteri, senza doppioni; meno di 2 parti valide = domanda singola. Nessun esempio preso dai casi nel prompt.
- Italiano per nomi, commenti e messaggi; type hint; commenti nei punti non ovvi (Diego deve saperlo spiegare).
- Test: `.venv/Scripts/python -m pytest retrieval/tests -q` (oggi 486 passed, 5 skipped). Dall'host `127.0.0.1`,
  mai `localhost`. Script Python mai in un heredoc.
- Commit in italiano `retrieval: ...` con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Nessun push
  senza il sì di Diego.

## Punti da sorvegliare (Review Focus)

1. **Parametri o filtri non validi**: l'errore arriva **senza** chiamare il modello (i controlli vengono prima della
   divisione: niente secondi persi). Test nel Task 3.
2. **Una parte senza risultati sopra la soglia**: l'altra parte riempie tutti i k posti; nessun `NESSUN_RISULTATO`
   finché almeno una lista ha risultati. Test nel Task 3.
3. **Lo stesso frammento in cima a due parti**: compare una volta sola e al suo posto entra il successivo. Test nel
   Task 3.
4. **Il modello risponde `doppia: true` con una parte sola, o parti uguali tra loro o alla domanda**: domanda
   singola, ricerca di oggi. Test nel Task 2.
5. **`RETRIEVAL_DIVIDI_DOMANDE=0` con le variabili `LLM_*` impostate**: spenta, il modello non si chiama. Test nel
   Task 2 (`divisione_attiva`) e nel Task 3 (`cerca_normativa`).

---

### Task 1: le 12 domande doppie con gli attesi per parte

Le domande si scrivono **prima** di leggere i frammenti e prima di qualunque misura; poi non si ritoccano (regole
fisse in cima a `casi.py`). Diego le approva **due volte**: le domande, poi gli attesi.

**File:**
- Modifica: `retrieval/valutazione/casi.py` (in fondo, gruppo separato)
- Test: `retrieval/tests/test_valutazione_casi.py`

**Interfacce:**
- Produce: `CasoDoppio` (dataclass frozen) con `codice: str` ("M01".."M12"), `domanda: str`,
  `parti: tuple[tuple[str, ...], ...]` (per ogni parte i prefissi di id attesi, stessa regola del prefisso di
  `Caso.attesi`); `CASI_DOPPI: list[CasoDoppio]`.

- [ ] **Passo 1: scrivere le 12 domande e mostrarle a Diego.** Forma utente, senza nomi di dipendenti. Nessun
  argomento delle 3 domande della prova del §8.4 né delle 4 doppie già in `casi.py`. Varietà fissata: 4 con due "?"
  e parti indipendenti; 4 in una sola frase con "e chi / e quali / e quando / e come"; 4 con la seconda parte che
  dipende dalla prima ("Ogni quanto?", "E se non lo fa?"); al massimo 1 delle 12 con tre parti. **Pausa: approvazione
  delle domande.**
- [ ] **Passo 2: fissare gli attesi per parte leggendo il testo dei frammenti** (non con la ricerca):
  `from retrieval.ingest.chunk import crea_frammenti, leggi_decreto, PERCORSO_PREDEFINITO` con `PYTHONPATH="$PWD"`.
  Domanda guida: "un agente che legge questo frammento può rispondere a questa parte citandolo?". Motivo accanto a
  ogni restrizione. **Pausa: approvazione degli attesi.**
- [ ] **Passo 3: scrivere i test** in `test_valutazione_casi.py`:

```python
def test_dodici_casi_doppi() -> None:
    assert len(CASI_DOPPI) == 12
    assert [c.codice for c in CASI_DOPPI] == [f"M{i:02d}" for i in range(1, 13)]


def test_doppi_almeno_due_parti_con_attesi() -> None:
    for caso in CASI_DOPPI:
        assert 2 <= len(caso.parti) <= 3, caso.codice
        assert all(parte for parte in caso.parti), caso.codice


def test_attesi_doppi_esistono_nel_decreto() -> None:
    # stessa regola del prefisso di test_attesi_esistono_nel_decreto, su ogni parte
    ...
```

- [ ] **Passo 4:** `.venv/Scripts/python -m pytest retrieval/tests/test_valutazione_casi.py -q` → FAIL (`CASI_DOPPI`
  non esiste).
- [ ] **Passo 5:** aggiungere `CasoDoppio` e `CASI_DOPPI` a `casi.py`, con un commento di gruppo come quello dei casi
  estesi (chi li ha scritti, quando, approvati prima della misura).
- [ ] **Passo 6:** stessi test → PASS; suite intera → 489 passed, 5 skipped.
- [ ] **Passo 7: commit** `retrieval: 12 domande doppie con gli attesi per parte (misura delle domande doppie)`.

### Task 2: `retrieval/divisione.py`

**File:**
- Crea: `retrieval/divisione.py`
- Modifica: `retrieval/tests/conftest.py` (aggiungere `LLM_BASE_URL`, `LLM_MODEL`, `RETRIEVAL_DIVIDI_DOMANDE` a
  `_VARIABILI_RETRIEVAL`, con un commento: senza, i test chiamerebbero LM Studio)
- Test: `retrieval/tests/test_divisione.py` (stesso schema di `test_riscrittura.py`: `httpx.post` finto che registra
  URL, corpo e timeout)

**Interfacce:**
- Produce: `ErroreDivisione(Exception)`; `divisione_attiva() -> bool`;
  `dividi(domanda: str, timeout: float = TIMEOUT_DIVISIONE) -> list[str]`: le parti (da 2 a `MAX_PARTI`) se la domanda
  è doppia, `[]` se è singola. Solleva `ErroreConfigurazione` (variabile mancante) o `ErroreDivisione` (rete, HTTP,
  risposta non valida). Costanti: `TIMEOUT_DIVISIONE = 20.0`, `MAX_TOKEN = 150`, `MAX_PARTI = 3`,
  `MAX_CARATTERI = 200`, `PROMPT_SISTEMA: str`, `SCHEMA_RISPOSTA: dict`.

- [ ] **Passo 1: test che falliscono** (nomi e asserzioni):
  - `test_attiva_solo_con_le_due_variabili` (parametrizzato come in `test_riscrittura.py`, sulle `LLM_*`);
  - `test_spenta_con_interruttore_a_zero`: `LLM_*` impostate, `RETRIEVAL_DIVIDI_DOMANDE="0"` → `False`; `"1"` o
    assente → `True`;
  - `test_corpo_della_richiesta`: URL `http://lm:1234/v1/chat/completions` (da `"http://lm:1234/v1/"`, niente `//`),
    `model`, `temperature == 0`, `max_tokens == 150`, `response_format.type == "json_schema"`, il timeout passato a
    `httpx.post` è `20.0`, il messaggio utente è la domanda;
  - `test_domanda_doppia`: `{"doppia": true, "parti": ["Chi nomina il medico?", "Ogni quanto la visita?"]}` → le due
    parti, nell'ordine;
  - `test_domanda_singola`: `{"doppia": false, "parti": []}` → `[]`; anche `{"doppia": false, "parti": ["a", "b"]}`
    → `[]`;
  - `test_una_parte_sola_e_singola`: `doppia: true` con una parte, o con due parti uguali (spazi e maiuscole a
    parte), o con parti uguali alla domanda → `[]`;
  - `test_pulizia_delle_parti`: parti non stringa e vuote scartate, spazi agli estremi tolti, troncate a 200
    caratteri, al massimo 3;
  - `test_errori` (parametrizzato): HTTP 500, `httpx.ConnectError`, `httpx.ReadTimeout`, contenuto non JSON,
    `content` null, `parti` non lista, `doppia` mancante → `ErroreDivisione`; variabile mancante →
    `ErroreConfigurazione`.
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest retrieval/tests/test_divisione.py -q` → FAIL (modulo assente).
- [ ] **Passo 3: scrivere `divisione.py`**, con docstring di modulo che spiega perché (§8.4, design). Modulo autonomo
  sul modello di `riscrittura.py` (stessa gestione di `HTTPStatusError` prima di `HTTPError`, stesso `_chiave` per
  i doppioni); `max_tokens` nel corpo. Il prompt chiede parti **complete e autonome** e `doppia: false` per una
  domanda sola; nessun esempio dai casi.
- [ ] **Passo 4:** test del modulo → PASS; suite intera → tutto verde (oltre ai 489).
- [ ] **Passo 5: prova a mano con il modello vero** (non è un test): `dividi` su 2 domande della prova del §8.4 e su
  1 domanda singola, con `LLM_BASE_URL=http://127.0.0.1:1234/v1` e `LLM_MODEL=qwen2.5-7b-instruct-1m`; annotare
  parti e secondi nel riepilogo del Task. Serve solo a vedere che lo schema e il prompt funzionano con il 7B; il
  prompt **non** si ritocca guardando le 12 domande del Task 1.
- [ ] **Passo 6: commit** `retrieval: modulo di divisione delle domande doppie (LLM con schema JSON)`.

### Task 3: la divisione in `cerca_normativa`

**File:**
- Modifica: `retrieval/search.py` (docstring di modulo: nuovo punto "7." nella lista "Come funziona" e le variabili)
- Modifica: `retrieval/README.md` (sezione "Domande doppie": cosa fa, quando è accesa, interruttore)
- Test: `retrieval/tests/test_search.py`

**Interfacce:**
- Consuma: `divisione.divisione_attiva()`, `divisione.dividi(domanda)` (Task 2).
- Produce: `_parti(query: str) -> list[str]` (parti, oppure `[]` se spenta, singola o guasta, con `log.warning` sul
  guasto e `log.info` delle parti usate); `_scegli_a_turno(liste: list[list[dict]], k: int) -> list[dict]`: funzione
  pura, al massimo `k` risultati **nell'ordine dei turni** (non riordinati), senza doppioni per `id`, liste finite
  saltate, liste ricevute intatte. Si importa come `from retrieval import divisione` (i test sostituiscono
  `divisione.dividi`).

- [ ] **Passo 1: test che falliscono.** Con un `_divisione_finta(monkeypatch, parti | Exception)` come
  `_riscrittura_finta` (imposta `LLM_BASE_URL` e `LLM_MODEL`, sostituisce `divisione.dividi`, restituisce le domande
  ricevute). Frammenti e embedding finti di `finti.py`: "formazione" trova art37_c1 (1,0) e art73_c4 (0,71);
  "rumore" trova art190_c1 (1,0). Calcolare a mano i coseni esatti prima di fissarli negli assert.
  - `test_a_turno_alterna_le_liste`: `_scegli_a_turno([[a, b, c], [x, y]], 4)` → `[a, x, b, y]`;
  - `test_a_turno_salta_i_doppioni`: `[[a, b], [a, c]]`, k=3 → `[a, b, c]`;
  - `test_a_turno_lista_finita`: `[[a], [x, y, z]]`, k=3 → `[a, x, y]`; con `[[], [x]]` → `[x]`;
  - `test_a_turno_non_cambia_le_liste`;
  - `test_divisione_spenta_non_chiama_il_modello` (variabili `LLM_*` assenti) e
    `test_divisione_con_interruttore_a_zero` (`LLM_*` impostate, `RETRIEVAL_DIVIDI_DOMANDE=0`): `dividi` non va
    chiamata, risultati uguali a oggi;
  - `test_domanda_doppia_una_ricerca_per_parte`: parti `["formazione", "rumore"]`, `k=2` → `art37_c1` e
    `art190_c1` (uno per parte), ordinati per punteggio decrescente, punteggi = coseni; `r["query"]` = domanda
    ricevuta;
  - `test_domanda_doppia_ordinata_per_punteggio`: con k=3 l'ordine finale è per punteggio decrescente, non per turno;
  - `test_parte_senza_risultati`: una parte sotto la soglia per tutti i frammenti → i k posti vanno all'altra;
  - `test_divisione_singola_ricerca_di_oggi`: `dividi` → `[]` → stessi risultati e stesso `k` passato a
    `_cerca_piu` di oggi (spia `_spia_su_cerca`);
  - `test_divisione_guasta_ripiego` (parametrizzato: `ErroreDivisione`, `ErroreConfigurazione`, `RuntimeError`):
    risultati di oggi, `errore is None`, un `WARNING` nel log;
  - `test_parametri_non_validi_senza_chiamare_il_modello`: `titolo="XXX"` e `k=0` → errore del contratto, `dividi`
    mai chiamata;
  - `test_divisione_con_filtro`: il filtro vale per tutte le parti;
  - `test_divisione_non_usata_con_riscrittura_o_reranker`: con la riscrittura accesa `dividi` non si chiama.
- [ ] **Passo 2:** `.venv/Scripts/python -m pytest retrieval/tests/test_search.py -q` → i nuovi FAIL.
- [ ] **Passo 3: modificare `_cerca_normativa`.** Dopo i controlli di parametri e filtri, e solo se reranker e
  riscrittura sono spenti: `parti = _parti(query)`. Con parti: `_cerca_piu(parti, titolo, allegato, k)`, soglia per
  lista (stesso blocco e stesso messaggio `NESSUN_RISULTATO` di oggi), poi
  `sorted(_scegli_a_turno(sopra_soglia, k), key=lambda r: r["punteggio"], reverse=True)` (stabile). Senza parti: il
  percorso di oggi, invariato. Commentare perché si ordina dopo la scelta (contratto §1).
- [ ] **Passo 4:** test di `test_search.py` → PASS; suite intera → tutto verde; `uvx ruff check --isolated --no-cache
  --select F,E9,E7,E4 retrieval/` pulito.
- [ ] **Passo 5:** README e docstring di `search.py` aggiornati.
- [ ] **Passo 6: commit** `retrieval: una ricerca per parte e scelta a turno per le domande doppie`.

### Task 4: la divisione nella valutazione

**File:**
- Modifica: `retrieval/valutazione/valuta.py`
- Crea: `retrieval/valutazione/doppie.py`
- Test: `retrieval/tests/test_valutazione.py`, `retrieval/tests/test_doppie.py`

**Interfacce:**
- Consuma: `divisione.dividi`, `search._cerca_piu`, `search._cerca`, `search._scegli_a_turno`, `CASI_DOPPI`,
  `CasoDoppio`, `e_atteso`, `posizione` di `valuta.py`.
- Produce:
  - `ricerca_doppie(query: str, titolo: str | None, allegato: str | None, n: int) -> list[tuple[str, float]]`:
    `dividi(query)` **senza ripiego** (un errore ferma la misura, come la riscrittura); con parti
    `_scegli_a_turno(_cerca_piu(parti, titolo, allegato, n), n)` **nell'ordine dei turni** (così i primi k sono
    esattamente i k che `cerca_normativa` darebbe all'agente); senza parti `_cerca(query, ..., n)`. Niente soglia.
  - `RICERCHE["doppie"] = ricerca_doppie`; `PUNTEGGI["doppie"] = "coseno (una ricerca per parte, scelta a turno)"`;
    `controlla_servizi("doppie")` esige `LLM_BASE_URL` e `LLM_MODEL` (e l'interruttore non a `"0"`) e li mette
    nell'intestazione. Così `query_reali --etichetta doppie` funziona senza modifiche.
  - `doppie.py`: `copertura(posizioni: list[int | None], k: int) -> bool` (tutte le parti con un atteso entro `k`);
    `misura_doppio(caso: CasoDoppio, ricerca: Ricerca) -> MisuraDoppia`, con `MisuraDoppia` dataclass frozen
    (`codice: str`, `posizioni: tuple[int | None, ...]` = per ogni parte la posizione del primo atteso tra 50,
    `secondi: float`); `main(argv, cartella, oggi) -> Path` con `--etichetta base|doppie`, che scrive
    `risultati/AAAA-MM-GG-copertura-<etichetta>.md` (intestazione come `valuta.py`; una riga per caso con le
    posizioni per parte, coperta entro 3, coperta entro 5, secondi; totali). Con `--giudizi` scrive invece
    `AAAA-MM-GG-giudizi-singole.md`: per ogni domanda singola in forma utente (casi coperti di `CASI` e
    `CASI_ESTESI`) le parti date da `dividi`, e il conteggio delle singole giudicate doppie. Nomi mai sovrascritti.
- [ ] **Passo 1: test che falliscono:**
  - `test_ricerca_doppie_a_turno` (con `dividi` e `_cerca_piu` finti): le posizioni seguono i turni;
  - `test_ricerca_doppie_singola_come_base`; `test_ricerca_doppie_errore_si_propaga`;
  - `test_controlla_servizi_doppie_senza_llm` → `SystemExit`;
  - `test_copertura`: `[1, 3]`, k=3 → `True`; `[1, 4]` → `False`; `[None, 1]` → `False`;
  - `test_misura_doppio_posizioni_per_parte` (ricerca finta);
  - `test_main_scrive_il_file_e_non_sovrascrive` (cartella temporanea, data fissa).
- [ ] **Passo 2:** i test → FAIL.
- [ ] **Passo 3:** implementare (riusare `posizione`, `_commit`, `controlla_servizi` di `valuta.py`; niente codice
  copiato).
- [ ] **Passo 4:** test → PASS; suite intera verde; ruff pulito.
- [ ] **Passo 5:** README di `retrieval/` (tabella dei file e sezione della valutazione: `--etichetta doppie`,
  `doppie.py`).
- [ ] **Passo 6: commit** `retrieval: etichetta doppie nella valutazione e misura della copertura`.

### Task 5: misure, decisione e documenti

Variabili dall'host per tutte le misure: quelle del retrieval su `127.0.0.1` (HANDOFF, "query_reali"), più
`LLM_BASE_URL=http://127.0.0.1:1234/v1`, `LLM_MODEL=qwen2.5-7b-instruct-1m`, `PYTHONIOENCODING=utf-8`. Base: si
riusano `2026-12-15-base.md` (casi fissi) e `2026-12-15-query-reali-estesi-base.md` (estese), stesso codice della
ricerca di oggi.

- [ ] **Passo 1: misure** (ognuna salva il suo file):
  1. `python -m retrieval.valutazione.valuta --etichetta doppie` (casi fissi);
  2. `python -m retrieval.valutazione.query_reali --da-file retrieval/valutazione/risultati/2026-12-15-query-reali-estesi.json --casi estesi --etichetta doppie`
     (stesse opzioni della misura `riscrittura` del §8.3, controllare nel README);
  3. `python -m retrieval.valutazione.doppie --etichetta base` e `--etichetta doppie` (copertura delle 12);
  4. `python -m retrieval.valutazione.doppie --giudizi`.
  5. osservazione del rischio "domanda con la precedente" (design): `dividi` su 3 testi nella forma di
     `testo_domanda` dell'agente (la precedente più una domanda di meno di 4 parole, per esempio
     "Chi è il preposto? Ogni quanto?"); parti annotate nel §8.5, non è un criterio.
- [ ] **Passo 2: tabella del criterio** (copertura entro 3: base contro doppie, differenza; per ogni misura delle
  singole: nei primi 5 e MRR, differenza; tempo medio), **contata** dai file, con i casi che cambiano.
  **Pausa: decisione di Diego** (accesa nella demo o no) sul criterio fissato nel design.
- [ ] **Passo 3: documenti.** `valutazione-ricerca.md` §8.5 (numeri, casi che cambiano, decisione) e una riga nel §9;
  README (stato: accesa o spenta); se resta spenta, l'interruttore predefinito si decide con Diego.
- [ ] **Passo 4 (solo se accesa): prova sul sistema vero.** `docker compose up -d --build mcp_server`, poi
  `python retrieval/valutazione/domande_doppie_agente.py <file>` sulle 3 domande del §8.4 e confronto con
  `2026-12-15-domande-doppie-agente.json` (osservazione, non criterio); nei log di `mcp_server` le parti usate.
- [ ] **Passo 5: commit** `retrieval: misure delle domande doppie e decisione`. Poi revisione finale e
  finishing-a-development-branch (PR solo con il sì di Diego).

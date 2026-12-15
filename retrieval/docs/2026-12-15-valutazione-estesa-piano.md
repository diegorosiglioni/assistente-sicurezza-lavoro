# Valutazione estesa (30 domande nuove con l'agente vero): piano

> **Per chi esegue:** superpowers:executing-plans **in sessione** (regola di Diego), pausa con riepilogo alla fine di
> ogni Task. Passi con le caselle (`- [ ]`).

**Obiettivo:** misurare su 30 domande nuove, con l'agente vero, dove si perde l'articolo giusto (agente o ricerca),
con la ricerca base e con il reranker.

**Architettura:** un gruppo di casi in più in `casi.py` (`CASI_ESTESI`); `query_reali.py` impara a usarlo
(`--casi estesi`), salva le `fonti` della risposta e aggiunge la tabella "dove si ferma ogni domanda". Raccolta una
volta sola con l'agente; la misura col reranker rilegge la raccolta (`--da-file`).

**Tecnologie:** Python 3.12, pytest, httpx; Qdrant, LM Studio (bge-m3, qwen2.5-7b-instruct-1m), `llama-server`
(reranker), agente di Federica in Docker.

**Design:** `retrieval/docs/2026-12-15-valutazione-estesa-design.md`.

## Vincoli globali

- Lavoro solo in `retrieval/`; branch `retrieval/chiusura-valutazione`; nessun push senza il sì di Diego.
- Regole fisse di `casi.py`: domande e attesi scritti prima di qualunque ricerca, mai ritoccati dopo i risultati.
- Comando di prima invariato: senza `--casi` vale `fissi` e i file prodotti sono quelli di prima.
- Le raccolte JSON già salvate (13/12) devono restare leggibili (`fonti` facoltativo).
- Italiano in commenti e messaggi; type hint; file scritti con `newline="\n"`.
- Test: `.venv/Scripts/python -m pytest retrieval/tests -q` (oggi 377 passed, 5 skipped).

## Da controllare in revisione

1. Fonte con formato inatteso (`"art. 17"` senza comma, `"Allegato 3A"`, testo libero, `sezione` assente): niente
   crash, conta "no" o "parziale" secondo la regola.
2. Caso con più ricerche, una con `k=3` e l'atteso al 4°, un'altra con `k` assente e l'atteso al 5°: entro il k sì.
3. Raccolta letta da file vecchio senza `fonti`: citazione "—" (non misurabile), non "no".
4. `--casi estesi` con `--da-file` di una raccolta dei casi fissi: errore chiaro (codice non del gruppo).
5. Caso con errore dell'agente e nessuna ricerca: passo "errore dell'agente", non "agente non cerca".

---

### Task 1: le 30 domande e i loro attesi

**File:**
- Modificare: `retrieval/valutazione/casi.py` (in fondo: `CASI_ESTESI`)
- Test: `retrieval/tests/test_valutazione_casi.py`

**Interfacce:**
- Produce: `CASI_ESTESI: list[Caso]`, 30 casi `E01-u` … `E30-u`, tutti `tipo="coperta"`, `forma="utente"`, senza filtri,
  con le domande approvate da Diego il 15/12 (testo identico a quello della chat).

- [ ] **Passo 1: test che falliscono** in `test_valutazione_casi.py`:
  `test_trenta_casi_estesi` (`len == 30`, codici `E01-u`…`E30-u` in ordine), `test_estesi_coperti_forma_utente`
  (tipo, forma, nessun filtro, attesi non vuoti), `test_estesi_codici_non_in_casi` (nessun codice in comune con
  `CASI`), `test_attesi_estesi_esistono_nel_decreto` (come `test_attesi_esistono_nel_decreto`, ogni prefisso
  prende almeno un frammento vero).
- [ ] **Passo 2:** eseguire, devono fallire per `ImportError` di `CASI_ESTESI`.
- [ ] **Passo 3: fissare gli attesi leggendo i frammenti** (non con la ricerca): per ogni domanda, `grep` sul testo
  dei frammenti (`crea_frammenti(leggi_decreto(...))`) dell'articolo o allegato ipotizzato e dei vicini; atteso =
  i frammenti con cui "un agente che li legge può rispondere citandoli". Motivo accanto quando si restringe.
- [ ] **Passo 4: mostrare a Diego la tabella domanda → attesi → motivo. Pausa: si va avanti solo con il suo ok.**
- [ ] **Passo 5:** scrivere `CASI_ESTESI` in `casi.py` con il commento delle regole fisse; test verdi; suite intera.
- [ ] **Passo 6: commit** `retrieval: 30 casi estesi in forma utente con gli attesi (valutazione estesa)`.

### Task 2: `query_reali` sui casi estesi

**File:**
- Modificare: `retrieval/valutazione/query_reali.py`
- Test: `retrieval/tests/test_query_reali.py`

**Interfacce:**
- Consuma: `CASI_ESTESI` (Task 1).
- Produce: `GRUPPI: dict[str, list[Caso]] = {"fissi": CASI, "estesi": CASI_ESTESI}`;
  `casi_utente(gruppo: str = "fissi") -> list[Caso]`; `misura_raccolte(..., gruppo: str = "fissi")`; opzione
  `--casi {fissi,estesi}` (predefinito `fissi`); `ATTESA_AGENTE = 300.0`.

- [ ] **Passo 1: test che falliscono:** `test_casi_utente_estesi` (30 casi, ordine di `CASI_ESTESI`);
  `test_misura_raccolte_estesi` (una raccolta `E01-u` con agente finto si misura con `gruppo="estesi"`, la colonna
  agente è `None`); `test_misura_raccolte_gruppo_sbagliato` (raccolta `E01-u` con `gruppo="fissi"` → `ValueError`);
  `test_main_casi_estesi` (con agente finto e `--casi estesi` chiede 30 domande); `test_attesa_agente_300`.
- [ ] **Passo 2:** eseguire, devono fallire.
- [ ] **Passo 3:** implementare; aggiornare il commento di `ATTESA_AGENTE` (agente a 240 s) e la docstring del modulo
  con `--casi`. Il riscaldamento usa il primo caso del gruppo scelto.
- [ ] **Passo 4:** test verdi, suite intera.
- [ ] **Passo 5: commit** `retrieval: query_reali sui casi estesi (--casi) e attesa dell'agente a 300 s`.

### Task 3: fonti citate e "dove si ferma ogni domanda"

**File:**
- Modificare: `retrieval/valutazione/query_reali.py`
- Test: `retrieval/tests/test_query_reali.py`

**Interfacce:**
- Produce:
  - `Raccolta.fonti: tuple[str, ...] | None = None` (le `sezione` delle `fonti` della risposta; `None` = non salvate,
    raccolte vecchie); salvato e riletto in JSON (campo facoltativo).
  - `id_da_fonte(sezione: str) -> str | None`: `"art. 17, comma 1, lettera a)"` → `"art17_c1_a"`,
    `"art. 73, comma 4"` → `"art73_c4"`, `"art. 3-bis"` → `"art3-bis"`, `"Allegato IV"` → `"allIV"`, altro → `None`.
  - `citazione(fonti: tuple[str, ...] | None, attesi: tuple[str, ...]) -> str`: `"sì"` | `"parziale"` | `"no"` |
    `"—"` (fonti `None`). Regole nel design ("Scelte di Claude").
  - `entro_il_k(righe_caso: list[RigaQuery]) -> bool`: vero se una ricerca ha l'atteso in posizione ≤ `k` della
    chiamata (5 se `k` assente).
  - `passo(righe_caso: list[RigaQuery]) -> str`, in quest'ordine: `"errore dell'agente"` (errore e nessuna ricerca),
    `"agente non cerca"`, `"k troppo piccolo"` (non entro il k, ma una ricerca ha l'atteso entro 5), `"ricerca non
    trova"`, `"non cita"` (citazione "no"), `"cita in parte"`, `"ok"` (citazione "sì" oppure "—").
  - In `tabella_query_reali`: riga "entro il k della chiamata" nel riepilogo delle query dell'agente; sezione
    `## Dove si ferma ogni domanda` con una riga per caso (`Caso | Ha cercato | Entro il k | Citazione | Passo |
    Ricerca forzata: posizione | Ricerca forzata: nei primi 5`) e i totali per passo; una riga che dice che le
    posizioni sono senza soglia.

- [ ] **Passo 1: test che falliscono:** `test_id_da_fonte` (i 4 esempi sopra più `"Allegato XLIII-bis"` →
  `"allXLIII-bis"`, `"art. 2, comma 1, lettera b-bis)"` → `"art2_c1_b-bis"`, `"testo libero"` → `None`);
  `test_citazione` (sì per `art17_c1_a` con atteso `art17`; sì per `allIV` con atteso `allIV_p2`; parziale per
  `art28` con atteso `art28_c2`; no per `art42_c1` con atteso `art37_c1`; `—` con `None`);
  `test_entro_il_k_piu_ricerche` (caso del punto 2 di "Da controllare"); `test_passo_*` (uno per esito, compresi i
  punti 3 e 5 di "Da controllare"); `test_fonti_json_andata_e_ritorno`; `test_json_vecchio_senza_fonti`;
  `test_tabella_dove_si_ferma` (la sezione c'è e i totali tornano).
- [ ] **Passo 2:** eseguire, devono fallire.
- [ ] **Passo 3:** implementare; `estrai_fonti(risposta: dict) -> tuple[str, ...]` tollerante (`fonti` assenti o non
  lista → `()`; elementi senza `sezione` saltati).
- [ ] **Passo 4:** test verdi, suite intera, `uvx ruff check --isolated --no-cache --select F,E9,E7,E4 retrieval/`.
- [ ] **Passo 5: commit** `retrieval: query_reali salva le fonti e dice dove si ferma ogni domanda`.

### Task 4: la misura

- [ ] **Passo 1: accendere:** `docker compose up -d qdrant`; `lms load text-embedding-bge-m3 --context-length 2048`;
  `lms load qwen2.5-7b-instruct-1m --context-length 8192 --identifier qwen2.5-7b-instruct-1m -y`; `llama-server`
  del reranker con `Start-Process` (come il 14/12); agente:
  `cd ../prova-agente && docker compose -p prova-agente up -d --build --no-deps mcp_server agent`;
  `GET http://127.0.0.1:8002/health` → `{"stato":"ok"}`.
- [ ] **Passo 2: raccolta e misura base:** `PYTHONIOENCODING=utf-8` e variabili del retrieval su `127.0.0.1`
  (HANDOFF, "Scoperte utili"), `RERANK_BASE_URL=""`:
  `python -m retrieval.valutazione.query_reali --nome estesi --casi estesi --etichetta base` (~30 × 45 s).
- [ ] **Passo 3: misura reranker:** `RERANK_BASE_URL=http://127.0.0.1:8081/v1`,
  `... --nome estesi --casi estesi --etichetta reranker --da-file retrieval/valutazione/risultati/2026-12-15-query-reali-estesi.json`.
- [ ] **Passo 4:** controllare a mano 3 casi (posizioni e citazione) contro il JSON; contare i totali a mano.
- [ ] **Passo 5: spegnere** quello che si è acceso (agente con `down` senza `-v`, modelli, `llama-server`, Qdrant).
- [ ] **Passo 6: commit** `retrieval: risultati della valutazione estesa (30 domande, agente vero, base e reranker)`.

### Task 5: lettura dei risultati

- [ ] **Passo 1:** sezione nuova in `retrieval/docs/valutazione-ricerca.md` (dopo il §8.1): tabella per passo, base
  contro reranker (entro il k, MRR delle query dell'agente, ricerca forzata nei primi 5 e MRR), con il valore di un
  caso (1/30 ≈ 0,033), e cosa è dell'agente e cosa della ricerca.
- [ ] **Passo 2:** mostrarla a Diego; poi la decisione sul reranker si riprende da qui.
- [ ] **Passo 3: commit** `retrieval: lettura della valutazione estesa`.

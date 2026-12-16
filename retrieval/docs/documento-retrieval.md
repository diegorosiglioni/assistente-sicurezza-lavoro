# Documento sul lavoro del retrieval (Diego) e validazione notturna del 14–15/12

Scritto da Claude nella notte tra il 14 e il 15 dicembre 2026, su richiesta di Diego, per decidere sul reranker e
chiudere il compito 8. Branch `retrieval/chiusura-valutazione`, codice misurato al commit `d76f55d` (nessuna modifica
al codice stanotte). **Ogni numero ha accanto la sua fonte**: un file della repo (`file:riga`), un file dei risultati
o un'uscita dei comandi eseguiti stanotte.

Le uscite di stanotte stanno **fuori dalla repo**, nello scratchpad della sessione
(`C:\Users\diegorosiglioni\AppData\Local\Temp\claude\s\860454097346\scratchpad\`, abbreviato **`S\`** in tutto il
documento). Un riavvio o una pulizia di Windows possono cancellarle. Le hanno prodotte tre controlli:

- **A**: revisione in sola lettura, `S\A\rapporto-A.md`;
- **B**: verifica sul sistema vero, `S\B\rapporto-B.md`;
- **C**: prove con l'agente vero di Federica, `S\C\rapporto-C.md`.

Le decisioni sono segnate **"da decidere: Diego"**. Qui i numeri sono riportati in modo neutro.

> **Istantanea della notte 14–15/12, non aggiornata dopo.** Le decisioni prese dopo stanno in
> [`valutazione-ricerca.md`](valutazione-ricerca.md): **reranker spento** (Diego, 2026-12-15, §8.2) e query reali,
> compresa la valutazione estesa su 30 domande nuove (§8.1). Dei problemi del §8 sono stati corretti il 2 (documentazione del
> compito 8), il 3 (attesa a 300 s) e il 6 ("entro il k"); parte delle cose da fare del §10 è fatta (§8.1 e §8.2, README di `retrieval/`, attesa a 300 s).

Convenzione: `README.md:riga` da solo è **`retrieval/README.md`**; il README della radice della repo è sempre scritto
"README radice".

---

## 1. Cosa fa la mia parte e dove sta

Il mio componente prende il testo vigente del **D.Lgs. 81/2008**, lo divide in **frammenti** citabili (un comma, una
lettera, un blocco di allegato) con i loro metadati, li trasforma in vettori e li mette in **Qdrant**. Poi offre
all'agente lo strumento **`cerca_normativa(query, titolo, allegato, k)`**, che restituisce i passaggi più vicini alla
domanda, ognuno con la `fonte` pronta da citare (es. `"D.Lgs. 81/2008, art. 73, comma 4"`).

```
data/raw/dlgs81_2008_akn.xml ──► ingest (parse → chunk → embedding → index) ──► Qdrant (2.322 punti)
                                                                                  ▲
agente (Federica) ──MCP──► mcp_server ──import──► retrieval/search.py: cerca_normativa
                                                       │ embedding della domanda
                                                       ▼
                                             LM Studio sull'host (text-embedding-bge-m3)
```

- Servizio Docker mio: **`ingest`** (esecuzione singola), più `qdrant` (`docker-compose.yml:10-18`).
- `search.py` **non è un servizio**: lo importa il server MCP di Federica (`retrieval/README.md:46-47`). Per questo
  si configura solo con variabili d'ambiente e dipende soltanto da `qdrant-client` e `httpx`.
- Il contratto con Federica è `docs/contratti.md` §1 (righe 19-118).

---

## 2. La pipeline passo per passo, con le scelte

### 2.1 Acquisizione (Normattiva)

- **File**: `data/raw/dlgs81_2008_akn.xml`, XML **Akoma Ntoso** monovigente. **Vigenza 2026-11-30**; ultima
  modifica incorporata **2026-04-07**, che è il campo `versione`. Scaricato il 2026-11-30, con SHA-256 annotato
  (`data/raw/README.md:9-17`).
- **Scelta**: XML Akoma Ntoso, perché articoli, commi e lettere sono marcati esplicitamente.
- **Scartati** (`data/raw/README.md`, "Perché XML Akoma Ntoso"):
  - il PDF, che perde la struttura;
  - l'HTML, che affida la struttura a classi CSS.
- Il file è **versionato**: gli atti normativi non hanno diritto d'autore, e così l'ingestion è riproducibile.

### 2.2 Parsing (`ingest/testo.py`, `ingest/parse.py`)

- **Risultato**: `leggi_decreto` (`parse.py:463`) dà **321 articoli** e **55 allegati** come `dataclass`
  (`retrieval/README.md:186-188`). Contati di nuovo stanotte dal revisore A sull'XML vero (`S\A\verifica_dati.out`).
- **Pulizia**:
  - vengono tolti i marcatori `((` `))` e le note `AGGIORNAMENTO`;
  - un `((15))` resta solo se è un valore e non un rinvio (`README.md:200-203`);
  - gli apostrofi diventano accenti (`attivita'` → `attività`; `README.md:204-207`).
- **Commi "incollati"**: negli artt. 18, 29, 99 e 211 l'XML lascia alcuni commi dentro il comma precedente. Si
  separano con l'elenco fisso `COMMI_INCOLLATI` (`parse.py:168`). Risultato: **1.114 commi, tutti con un numero**
  (`README.md:213-216`; ricontati da A).
- **Avvisi**: ciò che non si interpreta con certezza va negli avvisi e non si scarta mai in silenzio. Oggi gli
  avvisi sono 3, tutti verificati (`README.md:222-225`).

Alternative scartate:

| Scelta | Alternative scartate e perché | Fonte |
|---|---|---|
| oggetti Python in memoria, importati da `chunk.py` | **B**: file JSON intermedio (un file generato in più, due passaggi da tenere allineati); **C**: `parse.py` produce già i frammenti (mescola due compiti) | `docs/2026-12-01-parse-design.md:50-52` |
| `xml.etree` | `lxml` (dipendenza inutile) e l'HTML | `parse-design.md:59-61` |
| apostrofi convertiti in accenti | lasciarli com'erano (testo diverso da quello delle domande, fonti poco leggibili) | `parse-design.md:54-57` |
| `COMMI_INCOLLATI` come elenco fisso | una regola automatica, che sbaglierebbe sugli artt. 139 e 300 | `README.md:213-215`, `docs/2026-12-08-commi-incollati-design.md` |

### 2.3 Chunking e metadati (`ingest/chunk.py`)

- **Frammenti**: `crea_frammenti` (`chunk.py:317`) produce **2.322 frammenti** (`README.md:276-281`):
  - 876 commi interi;
  - 1.065 lettere;
  - 30 parti di commi lunghi;
  - 351 blocchi di allegato.
- **Intestazione**: ogni `testo` comincia con l'intestazione (`"Art. 73 - ..."`), così il frammento si capisce
  anche da solo.
- **Limite**: `LIMITE_CARATTERI = 1500` (`chunk.py:29`). L'unica eccezione voluta è `art2_c1_a`, di 1.780
  caratteri (`README.md:253-255`).
- **Esclusi**, perché l'agente li citerebbe come norma in vigore (`README.md:260-261`):
  - gli articoli, i commi e le lettere abrogati;
  - l'Allegato XXXIX;
  - i 7 allegati pubblicati solo come immagine.
- **Metadati**: i 15 campi del contratto, più `punteggio` al momento della ricerca:
  - `titolo`, `capo`, `sezione`, `sezione_nome`, `articolo`, `rubrica`, `comma`, `allegato`;
  - `id`, `fonte`, `url`, `versione`, ecc.
- **Formati di `id`/`fonte`** (`README.md:238-243`):
  - `art73_c4`;
  - `art2_c1_aa` (lettera);
  - `art19_c1_p2` (parte di comma);
  - `allIV_p12` (blocco di allegato).
- **`url`**: la pagina Normattiva dell'articolo; `None` per gli allegati.

Alternative scartate:

| Scelta | Alternativa scartata e perché | Fonte |
|---|---|---|
| commi: **un frammento per lettera**, con l'introduzione del comma ripetuta | un frammento per comma: la `fonte` non direbbe la lettera, e per l'art. 2 "comma 1" non basta | `docs/2026-12-08-chunk-design.md:64-70` |
| allegati: **blocchi di righe** fino al limite | un frammento per sezione numerata: gli allegati usano circa 55 stili di numerazione, troppo rischioso con questi tempi | `chunk-design.md:72-75` |

### 2.4 Embedding (`embedding.py`)

- **Come**: `POST {EMBEDDING_BASE_URL}/embeddings` a **LM Studio** sull'host, modello `text-embedding-bge-m3`.
- **Timeout**: 120 s per l'ingestion, 15 s per la ricerca (`embedding.py:24-25`).
- **Scelta A**, da `docs/2026-12-08-indicizzazione-ricerca-design.md:54-63`:
  - container leggeri, e Federica non installa modelli;
  - `bge-m3` è multilingue e regge fino a 8.192 token.
- **Scartate**:
  - **B**, la libreria nel container: immagini fino a ~2 GB con PyTorch, e `e5` tronca a 512 token;
  - **C**, un container di embedding a parte: un servizio in più nel file di Gabriele.

### 2.5 Indicizzazione (`ingest/index.py`)

- **Come**: lotti da 32 (`index.py:53`), un id di punto `uuid5` calcolato dall'`id` del frammento (`index.py:49, 76`),
  distanza coseno, indici `keyword` su `titolo` e `allegato`.
- **Metadati della collezione**: `{"modello_embedding", "versione"}` (`README.md:312-322`).
- **Idempotenza "salta solo se completa"** (`index.py:180-183`). Scartate (`indicizzazione-ricerca-design.md:65-72`):
  - "salta se esiste": una collezione interrotta resterebbe saltata per sempre;
  - "upsert di tutto a ogni avvio": ricalcolerebbe 2.322 embedding a ogni `docker compose up`.
- **Id dei punti**: scartati gli interi progressivi, che cambierebbero con il chunking
  (`indicizzazione-ricerca-design.md:132`).
- **Docker**: l'immagine contiene il codice e l'XML (`retrieval/Dockerfile:14-15`), con
  `ENTRYPOINT ["python", "-m", "retrieval.ingest.index"]` (`Dockerfile:27`), così `--ricrea` si aggiunge in coda.
  `index.py` aspetta che Qdrant sia pronto (`GET /readyz`, ~30 s).
  - Scartato il ciclo di attesa nel `CMD` del Dockerfile: codice nascosto in una riga e senza test
    (`docs/2026-12-09-ingest-docker-design.md:44`).

### 2.6 `cerca_normativa` (`search.py`)

Firma a `search.py:269`. Cosa fa, nell'ordine (`README.md:61-74`):

1. normalizza e controlla parametri e filtri;
2. controlla che la collezione esista e che sia stata calcolata con lo stesso `EMBEDDING_MODEL`, **prima**
   dell'embedding;
3. calcola l'embedding della domanda;
4. chiede a Qdrant i `k` frammenti più vicini, con il filtro se c'è;
5. `punteggio` = coseno arrotondato a 2 decimali;
6. applica la soglia `SOGLIA_PREDEFINITA = 0.35` (`search.py:67`): se non resta niente, `NESSUN_RISULTATO`.

**Nessuna eccezione verso l'agente**: c'è un `except Exception` finale come rete di sicurezza (`search.py:283`).

**Il caso del carrello**: il decreto non nomina mai il carrello. Strada scelta: **A**, la ricerca resta per
significato e riformulare tocca all'agente. Scartate (`indicizzazione-ricerca-design.md:272-280`):

- arricchire a mano i vettori dei commi dell'art. 73 (sarebbe conoscenza messa da noi);
- una ricerca ibrida o un reranker ("carrello" premia ancora di più l'Allegato V);
- un `k` più grande (l'art. 73 è al 122° posto).

Già nel mock erano state scartate le "parole chiave nascoste" dentro il testo, perché falserebbero la legge
(`docs/2026-11-30-mock-cerca-normativa-design.md:60-68`).

### 2.7 Reranker (esperimento, spento per predefinito)

`rerank.py` più un ramo in `search.py`, che si accende solo se è impostata `RERANK_BASE_URL`. Come funziona
(`README.md:144-157`):

- si chiedono **50 candidati** (`search.py:92`), la soglia si applica al coseno **prima** del riordino;
- il modello è `bge-reranker-v2-m3` su `llama-server`;
- `punteggio` = voto passato per la sigmoide;
- se il reranker non risponde: `SERVIZIO_NON_DISPONIBILE`, senza ripiego sull'ordine del coseno.

Scartati (`docs/2026-12-11-reranker-design.md:58-74`):

- il riordino solo in `valuta.py` (misurerebbe qualcosa che l'agente non può usare);
- il ripiego silenzioso (falserebbe la misura);
- 20 candidati, o candidati proporzionali a `k` (con `k=5` sarebbero solo 10).

### 2.8 Divisione delle domande doppie (accesa per predefinito, 15–16/12)

**Il problema** (`valutazione-ricerca.md`, §8.4): con una domanda che chiede due cose ("chi deve fare X e ogni
quanto?") la ricerca unica porta frammenti di una parte sola. Delle 12 doppie, solo 1 aveva tutte e due le parti
nei primi 3.

**Come funziona** (`divisione.py` più un ramo in `search.py`; README, "Domande doppie"):

- il modello dell'agente (`qwen2.5-7b-instruct-1m`, JSON con schema) dice se la domanda è doppia e la riscrive in
  2–3 domande complete;
- una ricerca per parte; i `k` risultati si scelgono **a turno** (il 1° di ogni parte, poi il 2°...) e si ordinano
  per coseno, quindi il contratto §1 non cambia;
- **regola**, nel codice: una parte incompleta (meno di 4 parole, minuscola iniziale o ":" finale) si cerca con la
  domanda intera;
- qualunque guasto del modello fa tornare alla ricerca di oggi, con un avviso nel log, mai un errore. Senza le
  `LLM_*` è spenta; si spegne anche con `RETRIEVAL_DIVIDI_DOMANDE=0`.

**Numeri** (§8.5, criterio fissato prima della misura):

- doppie coperte entro i primi 3: da 1 a **4 su 8** sulle domande nuove, da 1 a **6 su 12** sulle vecchie;
- singole dentro i margini (sulle 30 estese MRR −0,031 contro −0,033 ammessi: **margine stretto**);
- costo: circa **+5–9 s** a ricerca.

**Sul sistema vero** (16/12): accesa, tutte e due le parti stanno nei primi 3 in **9 doppie su 9**, spenta in 0
su 9. L'agente cerca in 6 su 9 e, quando cerca, cita le due parti in 6 su 6.

**Limite noto**: una parte con un pronome non viene presa dalla regola. Esempio del preposto: "Quali sanzioni
rischia se non li rispetta?". L'art. 56 sparisce e l'agente cita l'art. 14 c.15.

**Domande per la demo**:

- buone: **M08** (segnaletica e segnali con le mani: art. 163, 164, Allegato XXXII), **M05** (progettisti e
  macchine vendute), **M03** (lavori sotto tensione e lavoro a distanza);
- da evitare: il preposto e M01, dove l'agente aggiunge un "art. 46" inventato.

---

## 3. Il contratto §1 e il suo rispetto

**Revisione A**: **39 punti**, di cui **37 rispettati, 0 violati, 2 non verificabili** (`S\A\rapporto-A.md`, §1;
contate le righe della tabella, l'intestazione del rapporto dice 36 per errore).

| Gruppo di punti (contratti.md) | Esito | Prova principale | Test |
|---|---|---|---|
| firma: `query`, `titolo`, `allegato`, `k=5` in 1..20 (27-31) | rispettati | `search.py:269-274, 84-85, 135` | `test_search.py:64-79, 90-118` |
| 14 titoli e 55 allegati, valori e ordine (46-51) | rispettati: liste **identiche** tra contratto, codice e XML (script di A) | `search.py:47-59` | `test_search.py:41-52` |
| normalizzazione: maiuscole, spazi, `""` = nessun filtro, `"III"` non è un allegato (52-55) | rispettati | `search.py:156-169, 298-299` | `test_search.py:90-118` |
| 8 allegati senza testo → `NESSUN_RISULTATO` (57-59) | rispettato | `chunk.py:283-284` | `test_search.py:163-166` |
| 15 campi + `punteggio`, nomi e tipi (93-105) | rispettati | `chunk.py:32-57`, `index.py:193` | `test_chunk.py:54-59` |
| formati di `id` e `fonte`: comma, lettera, parte, `art{N}`, allegato (95, 102) | rispettati; script di A su **2.322 frammenti: 0 anomalie** | `chunk.py:67-104` | `test_chunk.py:68-157, 219-299` |
| `fonte` dell'allegato "eventualmente" con il punto (102) | rispettato: l'opzione **non è implementata**, ed è ammesso | `README.md:292` | — |
| `url`, `versione` (103-104) | rispettati (`2026-04-07` su tutti) | `chunk.py:89-94`, `parse.py:443-460` | `test_chunk_decreto.py:80-81` |
| `punteggio` 0..1, in ordine decrescente (105) | rispettato | `search.py:242-245` | `test_search.py:126-131` |
| i 4 codici di errore (107-118) | rispettati | `search.py:126-143, 306-318, 335-346, 326-333` | `test_search.py:64-277` |
| nessuna eccezione (12-14) | rispettato | `search.py:281-287` | `test_search.py:280-288` |
| descrizione dello strumento per il modello (35-40) | **non verificabile** qui: sta nel server MCP di Federica | — | — |
| comportamento sul sistema integrato | **non verificabile** per A; **verificato da B**, qui sotto | — | — |

**Sul sistema vero (B, collezione ricreata stanotte)**: **29 prove, 29 conformi, 0 eccezioni**
(`S\B\prove-contratto.md`).

Codici di errore:

| Codice | Come l'ha provocato B |
|---|---|
| `PARAMETRI_NON_VALIDI` | query `""`, `"   "` e `None`; `k` = 0, 21, `True`, `"5"`; due filtri insieme |
| `FILTRO_NON_VALIDO` | `titolo="XIV"`, `allegato="III"`, `allegato="LII"`, con la lista `valori_validi` esatta |
| `NESSUN_RISULTATO` | calcio, 0,33 < 0,35; `allegato="VII"` |
| `SERVIZIO_NON_DISPONIBILE` | porta chiusa di Qdrant o dell'embedding; variabile mancante; collezione inesistente; modello diverso |

Formati verificati sulla collezione vera:

| Formato | Esempio |
|---|---|
| comma | `art73_c4` / `art73_c4-bis` |
| lettera | `art17_c1_a` → `"..., lettera a)"` |
| parte di comma | `art19_c1_p2`, `art37_c11_p1` → fonte del comma |
| allegato | `allIV_p3` → `"D.Lgs. 81/2008, Allegato IV"`, `url` null |
| articolo senza commi e allegato con punto | **non esistono** nella collezione: 0 frammenti su 2.322 (`S\B\formati.py`). Il codice prevede il primo (`chunk.py:68-69`); il secondo non è implementato, ed è ammesso dal contratto |

**Tre osservazioni** di A, non violazioni:

- **O1**: la soglia si confronta con il punteggio **già arrotondato** (`search.py:245`, `:338`), quindi la soglia
  effettiva è circa 0,345;
- **O2**: con il reranker acceso `punteggio` è il voto, non una similarità; è scritto nel README, non nel contratto;
- **O3**: `docs/contratti.md:6` dice ancora "BOZZA".

---

## 4. Requisiti della traccia (righe D di `docs/requisiti.md`)

Nessuna casella è spuntata. Il file dice di spuntarle quando il requisito è "fatto **e verificato nel sistema
integrato**" (`requisiti.md:4`). Esiti dalla revisione A (§3 del suo rapporto):

| Riga | Requisito | Esito | Cosa manca |
|---|---|---|---|
| 13 | ricerca come strumento, chunk con metadati in DB vettoriale, filtri | **coperta** (lato D) | spunta, dopo il sistema integrato |
| 14 | D+F: citazione delle fonti presenti nei risultati | parziale: la parte D è fatta (`fonte`, `url`) | l'uso nelle risposte è di Federica |
| 23 | testo vigente da Normattiva, **data di vigenza nel README** | **parziale** | il README radice ha "_da indicare_" (righe 94-98) |
| 24 | metadati titolo, capo, articolo, comma o allegato | **coperta** | spunta |
| 25 | filtro per titolo e per allegato | **coperta** (provata anche sul sistema vero da B) | spunta |
| 26 | (facoltativo) guide INAIL | non coperta | scelta di non farlo |
| 31 | D+F: `cerca_normativa` con gli errori | **coperta** lato D | l'esposizione MCP è di Federica |
| 38 | F+D: ogni articolo citato è nei passaggi | parziale | lato F: il 13/12 D07 e D11 hanno risposto senza cercare; stanotte vedi §5.5 |
| 60 | script di ingestion | **coperta** | spunta |
| 61 | README: prerequisiti, comandi di ingestion e avvio | **parziale** | sezione "Ingestion dei documenti" del README radice |
| 62 | rapporto di valutazione con i limiti noti | **parziale** | `docs/rapporto_valutazione.md` ha una sola riga del retrieval (`:43`) |

---

## 5. La valutazione

### 5.1 Metodo

- **Casi**: **31 casi fissi** scritti prima della misura (`retrieval/valutazione/casi.py`):
  - 12 argomenti coperti, ognuno in due forme: **utente** (come scrive una persona) e **agente** (la nostra stima
    di come riformula l'agente; due casi hanno un filtro);
  - 3 non coperti;
  - 4 fuori tema.
- **Ricerca**: 50 candidati con soglia 0; si guarda dove finisce il primo **atteso** (gli attesi sono prefissi di
  `id`).
- **MRR** = media di 1/posizione. Con 12 casi **un caso vale ~0,08**: differenze più piccole sono rumore
  (`valutazione-ricerca.md:15-27`).
- **Regole fisse**: nessun ritocco delle domande o degli attesi dopo aver visto i risultati.

### 5.2 Numeri della ricerca base e del reranker (misure del 10–11/12, rifatte stanotte)

| Forma | Ricerca | al 1° | primi 5 | primi 20 | primi 50 | MRR |
|---|---|---|---|---|---|---|
| utente (12) | base | 4 | 8 | 9 | 10 | 0,448 |
| | reranker | 5 | 10 | 10 | 10 | 0,600 |
| agente (12) | base | 7 | 10 | 11 | 11 | 0,688 |
| | reranker | 8 | 11 | 11 | 11 | 0,753 |

- **Fonti**:
  - `valutazione-ricerca.md:31-34, 251-256`;
  - `retrieval/valutazione/risultati/2026-12-11-base.md` e `2026-12-11-reranker.md`;
  - **stanotte**: `S\B\risultati\2026-12-15-base.md` e `2026-12-15-reranker.md`.
- **Confronto con stanotte** (`S\B\confronto-base.txt`, `confronto-reranker.txt`): **0 differenze su 31 casi** in
  tutte e due le misure, riepiloghi identici, con gli embedding ricalcolati da capo. Le misure documentate restano
  valide.
- **Tempi per ricerca, stanotte** (fonti: le stesse due misure):
  - base: **644 ms** in media, massimo 718 (l'11/12: 672 e 847);
  - reranker: **9.761 ms**, massimo 14.974 (l'11/12: 9.832 e 15.283).
- **Lettura** (`valutazione-ricerca.md:258-263`):
  - **forma utente**: il reranker aggiunge 2 casi nei primi 5 e MRR +0,15, sopra il rumore;
  - **forma agente**: +1 caso e MRR +0,065, sotto il rumore;
  - fuori dai 50 candidati restano **D06** (tutte e due le forme) e **D09-u**: nessun reranker li recupera.

### 5.3 Soglia 0,35 (definitiva dal 13/12)

- **Forma utente**: nessuna soglia separa coperti ed estranei. Il coperto più basso è a 0,44 (D05-u), l'estraneo
  più alto a 0,58 (N02) (`valutazione-ricerca.md:169-170`).
- **Cosa scarta 0,35**: solo **F02** (calcio, 0,33). Confermato stanotte (`S\B\prove-contratto.md`, riga del calcio).
- **Sui voti del reranker**: nessuna soglia separa nemmeno lì. N02 a 0,54 supera 8 coperti su 12 della forma utente
  (`valutazione-ricerca.md:292-300`).
- **Decisione di Diego** (13/12): 0,35 definitiva (`valutazione-ricerca.md:197-207`).

### 5.4 Query reali del 13/12 (comportamento dell'agente che non esiste più)

Raccolta del 13/12 dall'agente di allora, cioè dal branch `agent/tempi-e-scadenze` di Federica fatto girare da noi.
Fonti: `retrieval/valutazione/risultati/2026-12-13-query-reali-prompt-attuale{.json,-base.md,-reranker.md}`,
ricalcolati dal revisore A (§5.3 del suo rapporto).

- Il modello scriveva query di 1–3 parole ("carrello", "fumi") e copiava la domanda 2 volte su 10.
- Usava `k=3` in 7 chiamate su 10.
- **D07 e D11 senza nessuna ricerca.**
- Atteso visto **entro il k** in **3 casi su 12** con la ricerca base e in **4** con il reranker (+D05).
- **MRR 0,234 → 0,304**. Con la domanda dell'utente così com'è: 0,448.

Due avvertenze trovate stanotte da A:

- il riepilogo dei file conta "nei primi 5" (4 casi, `...-base.md:39`), non "entro il k": **3** è un conteggio a
  mano;
- il +D05 del reranker non considera la soglia sul coseno applicata prima del riordino.

Dal commit `5bbe91c` l'agente passa a `cerca_normativa` la **domanda dell'utente** (o la sua parte normativa), non la
query del modello. Questa misura descrive quindi un comportamento superato.

### 5.5 Prove di stanotte con l'agente vero (codice della PR #13)

Fonti: `S\C\rapporto-C.md`, `S\C\risposte-complete.json`, `S\C\dettaglio.json`, `S\C\query-reali-base.md`,
`S\C\query-reali-reranker.md`.

**Come si è misurato**

- **Agente**: quello di Federica al commit **`788f1c0`** (`origin/agent/integrazione`), nel worktree
  `../prova-agente` in detached HEAD.
- **Modello e configurazione**: `qwen2.5-7b-instruct-1m`, contesto 8192, `AGENT_SCADENZA_SECONDI=240`.
- **Ricerca nel container**: l'agente cercava senza reranker (`RERANK_BASE_URL` assente, controllato con `env`).
- **Stesso codice**: il codice del retrieval è identico tra `788f1c0` e `d76f55d` (`git diff --stat` vuoto).
- **Domande**: le 12 coperte in forma utente, una conversazione nuova ciascuna, con 300 s di attesa.
- **Esito della raccolta**: 12 risposte HTTP 200, **0 errori**, 0 timeout. Tempo per domanda **medio 43,0 s,
  massimo 68,7 s**.
- **Misure**: le stesse ricerche sono state misurate dall'host con le funzioni di `query_reali` (50 candidati, senza
  soglia), con la ricerca base e con il reranker. In più, `cerca_normativa` vera con la soglia 0,35 e il `k`
  dell'agente, per vedere che cosa l'agente avrebbe ricevuto davvero.

**Caso per caso**

Origine delle query, dai log dell'agente (`S\C\rapporto-C.md` §4):

- **query del modello sostituita** dal codice con la domanda dell'utente: D02, D03, D08, D09, D10, D12;
- **ricerca forzata** dal codice, perché il modello aveva risposto senza cercare: D01, D04 e D05 (D04 e D05 sono
  domande combinate con un dipendente, quindi solo la parte normativa con k=5);
- **nessuna ricerca**: D06, D07, D11.

Nessuna chiamata ha usato filtri. "5 (pred.)" vuol dire che il `k` non era negli argomenti, quindi vale il
predefinito.

| Caso | Query passata | k | Posizione tra i 50 (base / reranker) | Entro il k (b / r) | Restituito con soglia (b / r) | Fonti citate contengono l'atteso | s |
|---|---|---|---|---|---|---|---|
| D01 obblighi non delegabili | domanda intera (forzata) | 3 | 1 / 1 | sì / sì | sì / sì | sì (art. 17 c.1) | 56,3 |
| D02 contenuto del DVR | domanda intera | 3 | 1 / 1 | sì / sì | sì / sì | sì (art. 28 c.2) | 68,7 |
| D03 uso dei DPI | domanda intera | 5 (pred.) | 1 / 1 | sì / sì | sì / sì | sì (art. 77 c.2) | 29,6 |
| D04 carrello, formazione | parte normativa, forzata: "Quali obblighi di formazione prevede la norma per questa attrezzatura?" | 5 | 4 / 3 | sì / sì | sì / sì | sì (art. 73 c.4) | 59,0 |
| D05 formazione per la mansione | domanda intera (forzata, combinata) | 5 | 5 / 2 | sì / sì | sì / sì | **no** (cita art. 42 c.1) | 61,8 |
| D06 ore per il carrello | **nessuna ricerca** | — | — | no / no | — | no | 19,7 |
| D07 nomina del medico | **nessuna ricerca** | — | — | no / no | — | no (il testo cita "articolo IV, comma 1" con `fonti` vuote) | 10,7 |
| D08 rumore | domanda intera | 3 | 1 / **2** | sì / sì | sì / sì | sì (art. 190 c.1) | 45,1 |
| D09 fumi di saldatura | domanda intera | 3 | oltre 50 / oltre 50 | no / no | no / no | no (Allegato IV, artt. 252 e 255 sull'amianto) | 46,4 |
| D10 vibrazioni | domanda intera | 3 | 4 / **2** | **no / sì** | **no / sì** | no (Allegato XXXV) | 59,1 |
| D11 controlli delle macchine | **nessuna ricerca** | — | — | no / no | — | no | 20,1 |
| D12 altezza dei locali | domanda intera | 5 (pred.) | 2 / 1 | sì / sì | sì / sì | parziale ("Allegato IV" contro `allIV_p2`) | 39,6 |

**Totali**

| | Base | Reranker | Fonte |
|---|---|---|---|
| casi con l'atteso **entro il k** dell'agente | **7** / 12 | **8** / 12 (+D10) | `S\C\rapporto-C.md` §7 |
| casi con l'atteso **restituito davvero** (soglia 0,35) | 7 | 8 | idem (la soglia non ha tolto nessun atteso prima del riordino) |
| atteso al 1° posto / nei primi 5 (tra i 50) | 4 / 8 | 4 / 8 | `S\C\query-reali-base.md:39`, `-reranker.md:40` |
| **MRR** delle query dell'agente | **0,433** | **0,486** | `S\C\query-reali-base.md:40`, `-reranker.md:41`, ricontato a mano |
| MRR della forma utente, stessa esecuzione | 0,448 | 0,600 | `S\C\query-reali-base.md:45`, `-reranker.md:46` |
| MRR della forma agente, stessa esecuzione | 0,688 | 0,753 | `:50` e `:51` degli stessi file |

Altri conteggi:

- casi senza nessuna ricerca: **3** (D06, D07, D11);
- errori: 0;
- 9 ricerche, di cui 8 con la domanda intera (`S\C\query-reali-base.md:54, 57`);
- casi in cui le fonti citate contengono l'atteso: 5 sì, 1 parziale, 6 no. Nota: D12 è "parziale" in questa
  conta fatta a mano; con la regola poi scritta nel codice (`query_reali.citazione`: un allegato citato per intero
  vale "sì", perché il contratto cita gli allegati per intero) sarebbe "sì", cioè 6 sì, 0 parziale, 6 no.

**Confronto con il 13/12**

| | 13/12 (agente `5f884ea`) | 15/12 (agente `788f1c0`) |
|---|---|---|
| MRR base → reranker | 0,234 → 0,304 | **0,433 → 0,486** |
| atteso entro il k, base → reranker | 3/12 → 4/12 (+D05) | **7/12 → 8/12** (+D10) |
| casi senza ricerche | 2 (D07, D11) | 3 (D06, D07, D11) |
| query uguale alla domanda | 2 su 10 | 8 su 9 |
| tempo medio / massimo per domanda | 47 s / 78 s | 43 s / 69 s |

**Che cosa cambia con il reranker**, sulla posizione migliore del caso (`S\C\rapporto-C.md` §8):

- **migliorano 4 casi**: D04 4→3, D05 5→2, D10 4→2, D12 2→1;
- **peggiora 1 caso**: D08 1→2;
- "entro il k" cambia **in 1 caso**, D10 (k=3);
- MRR **+0,053**, sotto il valore di un caso (~0,08).

**Perché l'agente resta sotto la forma utente** (0,433 contro 0,448 in base, 0,486 contro 0,600 con il reranker):

- quando l'agente passa la domanda intera, le posizioni sono **identiche** a quelle della forma utente;
- la differenza viene da **D07 e D11 senza ricerca**: nella forma utente sarebbero al 37° e al 3° posto in base, al
  2° e al 1° con il reranker. Per questo il distacco è più grande con il reranker;
- **D04**, con la sola parte normativa, va **meglio** della forma utente (4° contro 15°).

**Cose da segnalare a Federica** (comportamento dell'agente, non del retrieval):

- **D07** cita "articolo IV, comma 1" senza aver cercato e con `fonti` vuote: una citazione che non viene da
  `cerca_normativa` (regola 6, requisito 38);
- in **D06 e D11** il modello chiama `registro_formazione` con dipendenti inventati ("D007", "Macchina Officina"), e
  la ricerca forzata non scatta perché le domande non contengono parole di normativa;
- in **D09** l'agente cita gli artt. 252 e 255 (amianto) per una domanda sulla saldatura.

Una sola raccolta: il modello non risponde sempre allo stesso modo (D06 il 13/12 aveva una ricerca, stanotte no).

---

## 6. Decisione sul reranker (da decidere: Diego)

**Oggi il reranker è spento** nella demo e nei container: `RERANK_BASE_URL` non è impostata
(`retrieval/README.md:160-162`), come chiede Federica.

**Dati a favore del reranker**

- **Forma utente** (31 casi, misura rifatta stanotte): +2 casi nei primi 5 (8 → 10) e MRR +0,152, sopra il rumore
  (§5.2).
- **Agente vero stanotte**: 4 casi migliorano e 1 peggiora; +1 caso entro il k (D10); MRR +0,053 (§5.5).
- La soglia sul coseno non ha tolto nessun atteso prima del riordino (§5.5): il dubbio di A sul +D05 del 13/12 non si
  ripresenta stanotte.
- **Possibile in futuro**: se l'agente cercasse anche in D07 e D11, i numeri si avvicinerebbero alla forma utente,
  dove il guadagno è più grande. È una stima: nella forma utente quei due casi con il reranker sono al 2° e al 1°
  posto.

**Dati contro il reranker**

- **Agente vero**: +1 caso su 12 e MRR +0,053, sotto il valore di un caso (~0,08). Una sola raccolta.
- **Forma agente**: +1 caso e +0,065, sotto il rumore (§5.2).
- **Costo**: **~9,1 s in più a ricerca** (9.761 contro 644 ms, §5.2). Con 0,75 ricerche per domanda (9 su 12) fa
  circa **+7 s a domanda**, su 43 s medi. È una stima, non misurata con l'agente.
- **D08 peggiora** (1→2). Nella misura dell'11/12 il nuovo primo risultato, `art196_c1`, era comunque pertinente
  (`valutazione-ricerca.md:279`).
- Il reranker non recupera **D06** e **D09**, fuori dai 50 candidati.
- **Per accenderlo nei container** servirebbe un servizio `llama-server` nel Compose (file di Gabriele) e la
  variabile nel servizio di Federica, a un giorno dalla consegna. Sul solo processore costa ~20 s per i 50
  candidati (`retrieval/README.md:165`).

**Criterio proposto finora** (da Claude il 13/12, **non confermato**): reranker acceso solo con **almeno 2 casi in
più visti su 12** e **MRR oltre +0,08**.

| Dati | casi in più | MRR | Il criterio direbbe |
|---|---|---|---|
| query reali del 13/12 (agente superato) | +1 (3→4) | +0,070 (0,234→0,304) | spento |
| **agente vero, stanotte** | **+1** (7→8) | **+0,053** (0,433→0,486) | **spento** |
| forma utente, 31 casi (domanda così com'è) | +2 nei primi 5 (8→10) | +0,152 (0,448→0,600) | acceso |
| forma agente, 31 casi (nostra stima) | +1 (10→11) | +0,065 | spento |

**Con i dati nuovi il criterio direbbe "spento"**: sull'agente vero entrambe le condizioni non sono raggiunte.
Direbbe "acceso" solo sulla forma utente, che oggi l'agente non raggiunge per via di D07 e D11.

**Da decidere: Diego**

- confermare o cambiare il criterio (per esempio: contare i casi "entro il k" o "nei primi 5", e su quali dati);
- decidere acceso o spento;
- scrivere la decisione in `valutazione-ricerca.md` §8.2.

---

## 7. Esito della validazione di stanotte

| Controllo | Esito | Fonte |
|---|---|---|
| suite **senza servizi** | **377 passed, 5 skipped, 0 failed** (5,97 s). Saltati i 4 di `test_sistema_vero.py` ("mancano: EMBEDDING_BASE_URL, EMBEDDING_MODEL, QDRANT_URL, QDRANT_COLLECTION") e quello del reranker ("manca: RERANK_BASE_URL") | `S\B\pytest-senza-servizi.txt` (righe finali) |
| suite **con i servizi** (Qdrant, LM Studio con bge-m3, `llama-server`, variabili su `127.0.0.1`) | **382 passed, 0 skipped, 0 failed** (10,64 s) | `S\B\pytest-con-servizi.txt` |
| **ingestion da capo** `docker compose run --rm ingest --ricrea` | **336 s (5 min 36 s)**, 73 lotti, uscita 0. **2.322 punti**, vettori da **1.024**, distanza coseno, metadati `{"modello_embedding": "text-embedding-bge-m3", "versione": "2026-04-07"}`. Senza `--ricrea` dice "già completa" in 2,1 s | `S\B\ingest.txt`, `S\B\collezione-dopo-ingest.json`, `S\B\conteggio-esatto.json` |
| prove del contratto sulla collezione vera | 29 su 29 conformi, 0 eccezioni | `S\B\prove-contratto.md` |
| valutazione base e reranker rifatte | identiche a quelle dell'11/12 su 31 casi | `S\B\confronto-*.txt` |
| **ruff** `--isolated --select F,E9,E7,E4` (con `uvx`, niente nella `.venv`) | **3 errori E741** (variabile `l`) in `retrieval/tests/test_parse_decreto.py:90, 94, 99`. Solo stile, nei test; nessun errore F/E9 nel codice | `S\A\rapporto-A.md` §6 |
| **mypy** (con `uvx`, `--python-executable` con il percorso assoluto della `.venv`) | **19 errori in 6 file** (30 file controllati), uguali con e senza `--ignore-missing-imports`. Tutti rumore (parametri tipati `object` di proposito, tipi di qdrant-client, test), tranne un `# type: ignore` non valido a `query_reali.py:303` (cosmetico) | `S\A\mypy1.out`, `S\A\mypy2.out` |
| numeri dei documenti contro i file dei risultati | tutti quelli ricalcolabili **coincidono**. Non coincidono: §8 ancora "da fare" (`valutazione-ricerca.md:321-345`), "fino a 150 s" (`retrieval/README.md:508`), la casella della fase 4 (`README.md:571-573`) | `S\A\rapporto-A.md` §5 |
| type hint | codice di produzione **112/112** funzioni annotate; test **224 su 422** senza annotazioni | `S\A\type_hint.py` |

**Note di B sull'ambiente** (`S\B\rapporto-B.md`):

- Compose ha ricreato il container di Qdrant, perché ora l'immagine è fissata a `v1.20.3` mentre il vecchio
  container era `:latest`. Il volume è stato conservato.
- `lms load text-embedding-bge-m3` avvisa "2 models match" (bge-m3 e il reranker scaricato in LM Studio). Ha caricato
  bge-m3, ma il comando dell'HANDOFF non è univoco.
- Una porta chiusa su `127.0.0.1` costa ~2,2–2,5 s prima di `SERVIZIO_NON_DISPONIBILE`: Windows ritenta la
  connessione rifiutata.

**Stato dei servizi a fine notte** (`S\C\rapporto-C.md` §10). È spento tutto quello che era stato acceso stanotte:

- Qdrant: fermato con `stop`; container e volume intatti;
- `text-embedding-bge-m3` e `qwen2.5-7b-instruct-1m`: scaricati da LM Studio;
- `llama-server`: chiuso;
- container `prova-agente-*`: tolti con `down` senza `-v`, volumi conservati.

Restano accesi, perché lo erano già prima: il server di LM Studio e Docker Desktop. Il worktree `../prova-agente` è in
detached HEAD su `788f1c0`; `prova/agente-locale` è ancora a `5f884ea`.

---

## 8. Problemi trovati, in ordine di gravità (proposte, nulla è stato corretto)

1. **Il README radice non è compilato per la mia parte.**
   - Dove: README radice, righe 92-98: "Da completare (Diego)"; vigenza e comando sono "_da indicare_".
   - Effetto: lascia parziali i requisiti 23 e 61 a un giorno dalla consegna.
   - Proposta: compilare la sezione con una PR piccola del file condiviso:
     - fonte Normattiva;
     - vigenza 2026-11-30 e ultima modifica incorporata 2026-04-07;
     - `docker compose run --rm ingest [--ricrea]`;
     - tempo ~5–7 minuti;
     - rimando a `retrieval/README.md`.
2. **La documentazione del compito 8 è indietro rispetto ai dati.**
   - Dove: `valutazione-ricerca.md` §8 (321-345) dice "da fare"; `retrieval/README.md:571-573` dice che manca la
     misura delle query reali; `README.md:508` dice "fino a 150 s".
   - Proposta: riempire §8.1 con le misure del 13/12 **e di stanotte**, con le due avvertenze del §5.4 qui sopra;
     §8.2 con la decisione; aggiornare le caselle.
3. **`query_reali.py` aspetta l'agente meno di quanto l'agente può impiegare** (media).
   - Dove: `ATTESA_AGENTE = 180.0` (`query_reali.py:42-43`), contro `AGENT_SCADENZA_SECONDI=240`.
   - Effetto: una domanda tra 180 e 240 s va in timeout, il caso viene salvato **senza le ricerche fatte davvero** e
     conta come "senza ricerche" con MRR 0. Sulla misura del 13/12 non ha avuto effetto (massimo 78 s).
   - Proposta: 300 s, con il commento e il README aggiornati.
4. **I limiti del retrieval non sono nel rapporto di valutazione condiviso.**
   - Dove: `docs/rapporto_valutazione.md:39-44` ha una sola riga del retrieval; requisito 62.
   - Proposta: portare le righe di `valutazione-ricerca.md` §9 con una PR.
5. **La soglia si confronta con il punteggio arrotondato** (bassa, ma tocca il contratto).
   - Dove: `search.py:245` arrotonda, `search.py:338` confronta.
   - Effetto: soglia effettiva ≈ 0,345, mentre il contratto dice "supera" (`contratti.md:115`); manca un test sul
     bordo.
   - Proposta: confrontare il coseno grezzo, arrotondare solo in uscita, aggiungere i test a 0,3449 e 0,3451.
6. **Il riepilogo di `query_reali` conta "nei primi 5" anche quando l'agente ha usato `k=3`** (bassa).
   - Dove: `query_reali.py:383-392, 428`.
   - Effetto: chi legge il file vede 4 casi invece di 3.
   - Proposta: una riga "entro il k della chiamata"; almeno spiegarlo nel §8.1.
7. **Il client Qdrant non viene mai chiuso** (bassa, dedotta e non misurata).
   - Dove: `search.py:224`.
   - Effetto: un client nuovo a ogni ricerca; in un server MCP acceso per tutta la demo le connessioni le libera
     solo il garbage collector.
   - Proposta: `try/finally: client.close()`.
8. **`index.py` lascia uscire alcuni errori come traceback** (bassa).
   - Dove: `index.py:234-241`; riguarda `ValueError`, `RuntimeError` e un guasto di Qdrant alla riga 241.
   - Effetto: escono come traceback invece che come "Errore: ...".
   - Proposta: allargare l'`except` e spostare la riga 241 dentro il `try`.
9. **Un percorso assoluto con il nome utente è finito in un file versionato** (bassa).
   - Dove: `risultati/2026-12-13-query-reali-prompt-attuale-base.md:9`, scritto da `query_reali.py:554`.
   - Proposta: scrivere il percorso relativo.
10. **Cosmetici**:
    - `# type: ignore` non valido a `query_reali.py:303`;
    - 3 E741 nei test;
    - 224 funzioni di test senza type hint (regola 8, per il codice dei test);
    - il comando `lms load text-embedding-bge-m3` dell'HANDOFF è ambiguo (2 modelli; meglio indicare il modello
      esatto);
    - `docs/contratti.md:6` "BOZZA" (file condiviso).
11. **Un minore dell'HANDOFF è falso.**
    - Dove: `HANDOFF.md:82` dice che senza le variabili del retrieval `query_reali` "esce con codice 0".
    - A l'ha eseguito: esce con **1** e stampa l'errore su `QDRANT_URL`. Va tolto.

C non ha trovato problemi nel codice del retrieval. Quello che ha visto riguarda l'agente (§5.5).

---

## 9. Limiti noti

Da `valutazione-ricerca.md` §9 (347-363) e `retrieval/README.md`, più quello che è emerso stanotte.

- **Pochi casi**: 12 per forma, un caso vale ~0,08 di MRR. Gli attesi li abbiamo scelti noi, e in D07-u e D09-u il
  primo risultato risponde anche se non è tra gli attesi.
- **La soglia non separa** le domande pertinenti ma assenti dal decreto (fino a 0,66): deve accorgersene l'agente.
- **Il carrello**: `art73_c5` (durata della formazione) non è tra i primi 50 per nessuna forma (D06). C'è il rischio
  che l'agente citi le ore dell'Allegato XXI, che riguarda i lavori in quota (`valutazione-ricerca.md:75-82`).
- **Frammenti-lettera**: ogni lettera ripete l'introduzione del comma, e più lettere dello stesso comma possono
  occupare i primi 5 posti.
- **Allegati**: si citano per intero, non al punto; i 7 allegati solo immagine non sono ricercabili.
- **Ingestion interrotta**: lascia una collezione parziale che la ricerca usa in silenzio fino al rilancio di
  `ingest`.
- **Modello**: "modello registrato" è il **nome**, non il modello caricato davvero in LM Studio.
- **Reranker**:
  - provato un solo modello con 50 candidati;
  - ~10 s a ricerca sulla scheda grafica integrata (§5.2);
  - un frammento oltre il 50° per coseno resta perso;
  - il voto non dice "questo passaggio risponde".
- **Misure con l'agente**: una sola passata per raccolta (il modello non risponde sempre uguale), su un solo PC e a
  un solo turno.

---

## 10. Cose ancora da fare prima della consegna

1. **Decidere sul reranker** (§6), poi riempire `valutazione-ricerca.md` §8.1 (13/12 e stanotte, con le avvertenze)
   e §8.2 (decisione e criterio).
2. **README di `retrieval/`**: caselle della fase 4 e del compito 8 (`README.md:560-573`), "fino a 150 s" (`:508`),
   comando di `query_reali` con le variabili su `127.0.0.1`.
3. **PR del compito 8** verso `main` (branch `retrieval/chiusura-valutazione`, solo locale), dopo
   requesting-code-review e finishing-a-development-branch, **con l'ok di Diego**. Decidere se mettere nella stessa PR
   le correzioni piccole del §8 (3, 5, 6, 7) o se rimandarle.
4. **Sezione "Ingestion dei documenti" del README radice** (problema 1): file condiviso, PR a parte.
5. **Rapporto di valutazione** `docs/rapporto_valutazione.md`: le righe dei limiti del retrieval (file condiviso,
   PR).
6. **Requisiti da spuntare** (`docs/requisiti.md`): 13, 24, 25, 31 (lato D) e 60 sono coperti; 23 e 61 dopo il
   README radice; 62 dopo il rapporto. File condiviso, decisione aperta.
7. **Worktree di prova** `../prova-agente`: resta in detached HEAD su `origin/agent/integrazione`; il branch locale
   `prova/agente-locale` è invariato. Toglierlo o tenerlo: lo decide Diego (comandi in `HANDOFF.md`).
8. **Messaggio a Federica**: quello sulle query cortissime e su `k=3` è superato dal commit `5bbe91c`. Restano i
   punti di stanotte (§5.5, "Cose da segnalare a Federica"):
   - D07 con una citazione senza ricerca;
   - D06 e D11 con dipendenti inventati e nessuna ricerca;
   - D09 con gli articoli sull'amianto.

   Diego ha già commentato la PR #13: prima va controllato se questi punti ci sono già. Il testo va mostrato a Diego,
   e si pubblica solo con il suo sì.
9. Domande di verifica, alla fine (`retrieval/docs/domande-verifica.md`).

---

## 11. Come avviare e ripetere tutto

Dalla radice della repo, in Git Bash. Usare `127.0.0.1` e non `localhost`.

```bash
# servizi
docker compose up -d qdrant
lms server start
lms load text-embedding-bge-m3 --context-length 2048       # se "2 models match": scegliere bge-m3

# ingestion (nel container): salta se la collezione è completa; --ricrea rifà tutto (~5–7 min)
docker compose run --rm ingest
docker compose run --rm ingest --ricrea
curl -s http://127.0.0.1:6333/collections/dlgs81_2008     # points_count 2322, size 1024, metadata

# test
.venv/Scripts/python -m pytest retrieval/tests -v           # senza servizi: 377 passed, 5 skipped
export QDRANT_URL=http://127.0.0.1:6333 QDRANT_COLLECTION=dlgs81_2008 \
       EMBEDDING_BASE_URL=http://127.0.0.1:1234/v1 EMBEDDING_MODEL=text-embedding-bge-m3 \
       PYTHONIOENCODING=utf-8
.venv/Scripts/python -m pytest retrieval/tests -v -rs       # con i servizi (+ RERANK_BASE_URL per il quinto)

# valutazione (scrive in retrieval/valutazione/risultati/AAAA-MM-GG-<etichetta>.md, mai sovrascritto)
.venv/Scripts/python -m retrieval.valutazione.valuta --etichetta base
```

Reranker, in PowerShell (`retrieval/README.md:135-138`):

```powershell
& "C:\Users\diegorosiglioni\llama.cpp\b12977-vulkan\llama-server.exe" `
  -m "C:\Users\diegorosiglioni\.lmstudio\models\gpustack\bge-reranker-v2-m3-GGUF\bge-reranker-v2-m3-Q8_0.gguf" `
  --reranking --host 127.0.0.1 --port 8081 -c 8192 -np 1 -b 4096 -ub 4096 -ngl 99
```

Poi, nel terminale di Python:

```bash
export RERANK_BASE_URL=http://127.0.0.1:8081/v1
.venv/Scripts/python -m retrieval.valutazione.valuta --etichetta reranker
```

Agente di prova e query reali: comandi in `HANDOFF.md` ("Agente di prova", "Scoperte utili") e in
`retrieval/README.md` ("Query reali dell'agente"). Con l'agente nuovo serve un'attesa più lunga di 180 s
(problema 3).

---

## 12. Scheda per la presentazione (3 minuti)

1. **Cosa fa** (20 s). "Il mio componente trasforma il D.Lgs. 81/2008 in 2.322 frammenti citabili e dà all'agente
   lo strumento `cerca_normativa`, che restituisce i passaggi più vicini alla domanda con la fonte pronta: articolo,
   comma, lettera."
2. **Dati** (30 s). "Il testo vigente viene da Normattiva, in XML Akoma Ntoso e non PDF o HTML, perché la struttura è
   già marcata. Vigenza 30/11/2026, ultima modifica 7/4/2026, che è il campo `versione`. Ho dovuto gestire commi
   incollati, accenti scritti con l'apostrofo e articoli abrogati, che escludo perché l'agente li citerebbe come norma
   in vigore."
3. **Frammenti** (30 s). "Un frammento per comma e, nei commi con lettere, uno per lettera con l'introduzione
   ripetuta: così la fonte dice 'art. 2, comma 1, lettera aa)'. Gli allegati sono divisi in blocchi di righe."
4. **Ricerca** (40 s). "Gli embedding li calcola `bge-m3` in LM Studio, i vettori stanno in Qdrant, con filtri per
   titolo e allegato. La soglia è 0,35: scarta solo il palesemente estraneo, perché nessuna soglia separa le domande
   pertinenti da quelle assenti dal decreto; lì decide l'agente. Lo strumento non solleva mai eccezioni: risponde
   sempre con uno dei 4 codici di errore del contratto."
5. **Valutazione** (40 s). "31 casi fissi scritti prima della misura. Con la domanda così come la scrive l'utente
   l'atteso è nei primi 5 in 8 casi su 12; con un reranker, 10 su 12, ma a ~10 s per ricerca invece di 0,6. Il caso
   difficile è il carrello: il decreto non lo nomina. Con l'agente vero, che ora passa la domanda dell'utente, l'atteso
   arriva al modello in 7 casi su 12 (8 con il reranker)." Poi la decisione sul reranker (§6).
6. **Limiti** (20 s). Pochi casi; la soglia non separa; `art73_c5` fuori dai 50 candidati; allegati citati per
   intero.

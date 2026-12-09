# Design: indicizzazione (`index.py`) e ricerca vera (`cerca_normativa`)

Compiti 5 e 6 di Diego, progettati insieme perché dipendono dalle stesse scelte (modello di embedding,
collezione Qdrant, payload). Data: 2026-12-08. Stato: **bozza, da approvare**.

Contratto di riferimento: `docs/contratti.md`, sezione 1, **letto da `origin/main`** (più la PR #4 per i
formati di `id` e `fonte` di lettere e parti, già seguiti da `chunk.py`).

## 1. Perché

- La traccia chiede che i documenti siano "suddivisi in frammenti corredati di metadati, indicizzati in un
  database vettoriale e interrogabili con filtri sui metadati" (`docs/requisiti.md`, §1 e §2).
- Oggi `cerca_normativa` è un **mock** (10 commi scritti nel codice, punteggio a parole in comune, parole chiave
  nascoste per far trovare il carrello elevatore). Federica lo espone già all'agente: la versione vera deve
  avere **lo stesso formato** e trovare i passaggi **per significato** ("carrello" non compare in nessun
  articolo del decreto).
- Progettare indicizzazione e ricerca insieme fa arrivare prima a Federica lo strumento vero (consegna 16
  dicembre).

## 2. Obiettivi, non-obiettivi, anti-obiettivi

**Obiettivi**

- `retrieval/ingest/index.py`: legge il decreto (`leggi_decreto`), crea i frammenti (`crea_frammenti`), calcola
  gli embedding e li scrive in Qdrant; idempotente.
- `retrieval/search.py`: `cerca_normativa` vera, con lo stesso contratto del mock (validazione, filtri, soglia,
  tutti i codici di errore).
- Test senza Docker né LM Studio (Qdrant in memoria + embedding finto), più pochi test sul sistema vero che si
  saltano da soli se i servizi sono spenti.

**Non-obiettivi** (altri compiti)

- `retrieval/Dockerfile` reale e sezione "Ingestion" del README (compito 7).
- Le 10–15 query di prova e la calibrazione definitiva della soglia (compito 8; qui solo un primo valore).
- Ricerca ibrida (parole + vettori), riordino dei risultati (reranking), documenti INAIL.

**Anti-obiettivi** (sarebbe un fallimento anche se "funziona")

- Cambiare il formato del risultato o i codici di errore senza passare dal contratto.
- `cerca_normativa` che solleva un'eccezione verso l'agente (regola 5 di `CLAUDE.md`).
- Un `docker compose up` che ricalcola tutti gli embedding a ogni avvio.
- Container di Federica appesantito con PyTorch o modelli scaricati.

## 3. Vincoli

- Configurazione **solo da variabili d'ambiente** (regola 7): niente URL "localhost" fissi nel codice.
- `search.py` gira **dentro il container `mcp_server` di Federica** (lo importa: vedi `docker-compose.yml`), con
  le variabili di `.env` (tutti i servizi usano `env_file: .env`).
- LM Studio gira sull'host (`host.docker.internal:1234`); in LM Studio è già scaricato `gpustack/bge-m3-GGUF`
  (Q8).
- `.env.example` e `docker-compose.yml` non sono di Diego: modifiche solo con PR separata e accordo.
- Codice semplice e spiegabile alla presentazione; commenti e nomi in italiano, type hint.

## 4. Alternative considerate (scelta di Diego: **A**)

**Dove si calcolano gli embedding**

| | Come | Pro | Contro |
|---|---|---|---|
| **A. LM Studio sull'host, `bge-m3`** (scelta) | `ingest` e `mcp_server` chiamano `POST {EMBEDDING_BASE_URL}/embeddings` | container leggeri (`qdrant-client` + `httpx`); Federica non installa modelli; `bge-m3` multilingue, forte in italiano, fino a 8.192 token; nessun nuovo punto di guasto (senza LM Studio l'agente è comunque fermo) | l'ingestion vuole LM Studio acceso con `bge-m3`; un passaggio di rete in più |
| B. Libreria nel container (`fastembed`/`sentence-transformers`, es. `multilingual-e5-base`) | modello caricato in `ingest` e in `mcp_server` | indipendente da LM Studio, funziona offline | immagini pesanti (fino a ~2 GB con PyTorch); stesso modello da installare nel container di Federica; `e5` tronca a 512 token |
| C. Container di embedding a parte (es. text-embeddings-inference) | nuovo servizio in `docker-compose.yml` | separazione pulita | servizio in più nel file di Gabriele, il più pesante; troppo per 8 giorni |

**Cosa fa `index.py` se la collezione esiste già** (scelta di Diego: **2**)

1. Salta se esiste: semplicissimo, ma un'ingestion interrotta lascia una collezione incompleta saltata per
   sempre.
2. **Salta solo se è completa** (scelta): se la collezione esiste e ha tanti punti quanti frammenti non fa
   niente; altrimenti la ricrea da zero. Opzione `--ricrea` per forzare (cambio di modello o di chunking).
3. Upsert di tutto a ogni avvio: idempotente grazie agli UUID stabili, ma ricalcola 2.322 embedding a ogni
   `docker compose up` e vuole LM Studio acceso a ogni avvio.

## 5. Decisioni

### 5.1 Configurazione (variabili d'ambiente)

| Variabile | Valore proposto | Note |
|---|---|---|
| `EMBEDDING_BASE_URL` | `http://host.docker.internal:1234/v1` | **nuova**; separata da `LLM_BASE_URL` (di Federica): oggi coincidono, ma sono due servizi diversi |
| `EMBEDDING_MODEL` | `text-embedding-bge-m3` | oggi `da-decidere`; id letto da `GET /v1/models` nella prova (§7) |
| `QDRANT_URL` | `http://qdrant:6333` | già in `.env.example` |
| `QDRANT_COLLECTION` | `dlgs81_2008` | già in `.env.example` |
| `RETRIEVAL_SOGLIA_PUNTEGGIO` | **`0.35` provvisoria** | oggi `0.45`, pensata per il mock: con `bge-m3` scarterebbe "formazione carrello elevatore" (0,419, §7). Anche `SOGLIA_PREDEFINITA` in `search.py` passa a `0.35`. Ricontrollata su tutto il decreto appena l'indice esiste, fissata nel compito 8 |

`EMBEDDING_BASE_URL`, `EMBEDDING_MODEL` e la soglia cambiano `.env.example` (file condiviso): **una PR piccola a
parte**, da concordare con Federica e Gabriele.

**Variabili mancanti** *(scelta di Claude, dalla revisione del design)*: nessun valore predefinito nel codice per
`EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`, `QDRANT_URL`, `QDRANT_COLLECTION` (regola 7: niente URL fissi) e niente
`python-dotenv`. Se una manca (o è vuota): `index.py` si ferma con un messaggio che dice quale; `cerca_normativa`
restituisce `SERVIZIO_NON_DISPONIBILE` con lo stesso messaggio. Fuori dai container (test sul sistema vero,
comandi a mano su Windows) le variabili si impostano nella shell con `localhost`: i comandi vanno nel README.
`conftest.py` le cancella prima di ogni test, come già fa con le due variabili del mock.

Nessuna variabile per il percorso del file XML: `index.py` usa `PERCORSO_PREDEFINITO` di `parse.py`, ricavato
da `__file__` (relativo alla repo, quindi valido anche nel container se la repo vi è copiata), con un argomento
facoltativo da riga di comando come in `parse.py` e `chunk.py`. *(Scelta di Claude.)*

### 5.2 Modulo comune `retrieval/embedding.py` *(scelta di Claude)*

Una funzione sola usata da `index.py` e da `search.py`, così i due lati usano **sempre** lo stesso modello nello
stesso modo:

```python
def calcola_embedding(testi: list[str]) -> list[list[float]]: ...
```

- `POST {EMBEDDING_BASE_URL}/embeddings` con `{"model": EMBEDDING_MODEL, "input": testi}` (API compatibile
  OpenAI), con `httpx` (niente SDK `openai`: una chiamata sola).
- Con `bge-m3` **nessun prefisso** (`query:`/`passage:` servono solo per i modelli `e5`).
- Variabili lette a ogni chiamata (come `_soglia()` nel mock), così i test possono cambiarle.
- In caso di errore di rete o risposta non valida **solleva** un'eccezione propria (es. `ErroreEmbedding`):
  `index.py` la lascia passare (l'ingestion si ferma con il messaggio), `search.py` la trasforma in
  `SERVIZIO_NON_DISPONIBILE`.
- Timeout fisso nel codice (costante commentata), più lungo per l'ingestion che per la ricerca: la domanda di un
  utente non deve restare appesa.

### 5.3 Collezione Qdrant

- Nome da `QDRANT_COLLECTION`.
- Vettori: **dimensione ricavata dal primo embedding** (per `bge-m3` 1.024, non scritta nel codice), distanza
  **coseno**.
- **Payload** = `dataclasses.asdict(frammento)`: tutti i campi del contratto tranne `punteggio` (aggiunto dalla
  ricerca).
- **Indici sul payload** di tipo `keyword` per `titolo` e `allegato`: servono ai filtri della traccia.

### 5.4 Point id

- `uuid.uuid5(NAMESPACE, frammento.id)`, con `NAMESPACE` un UUID **fisso** scritto nel codice: stesso `id` →
  stesso UUID a ogni ingestion. Qdrant accetta come id solo interi senza segno o UUID, quindi `"art73_c4"` non
  si può usare direttamente; l'`id` del contratto resta nel payload ed è quello che restituisce la ricerca.
- Scartati gli interi progressivi: cambierebbero se il chunking cambiasse ordine o numero dei frammenti.

### 5.5 `index.py`: flusso

```text
frammenti = crea_frammenti(leggi_decreto(percorso))      # ValueError sugli id ripetuti: si lascia passare
se la collezione esiste:
    se non --ricrea e numero di punti == len(frammenti): stampa "già completa", fine
    altrimenti cancella la collezione
calcola il primo lotto di embedding → dimensione → crea la collezione + indici su titolo e allegato
per ogni lotto da ~32 frammenti: embedding dei testi → upsert dei punti (UUID, vettore, payload)
controllo finale: numero di punti == len(frammenti), altrimenti errore
stampa un riepilogo (frammenti, lotti, tempo, dimensione dei vettori)
```

- Comando: `python -m retrieval.ingest.index [percorso] [--ricrea]`.
- "Completa" vuol dire solo "stesso numero di punti": un cambio di modello con la stessa dimensione non si
  vede, per questo c'è `--ricrea` (limite noto, da scrivere nel README).
- Le funzioni ricevono il client Qdrant e la funzione di embedding come parametri (con valori predefiniti veri),
  così i test passano `QdrantClient(":memory:")` e un embedding finto. *(Scelta di Claude.)*

### 5.6 Limite di 1.500 caratteri

Resta `LIMITE_CARATTERI = 1500`: serve alla **precisione** (un frammento corto ha un significato più "a
fuoco"), non più al troncamento.

Token (dalla prova, §7): LM Studio non li conta (`usage` sempre 0) e ha caricato `bge-m3` con **2.048 token** di
contesto (su 8.192 possibili); un testo più lungo **non dà errore, viene troncato in silenzio**. Il tokenizer di
`bge-m3` (XLM-R, SentencePiece) produce al massimo un token per carattere, più 2 speciali: `art2_c1_a` (1.780
caratteri, il più lungo) ha quindi al massimo ~1.782 token < 2.048, nessun troncamento possibile. Nel README:
caricare `bge-m3` con un contesto di **almeno 2.048** (il predefinito).

### 5.7 `cerca_normativa` vera

Restano del mock (parti VERE): valori validi dei filtri, `_controlla_parametri`, `_normalizza_filtro`,
`_messaggio_filtro`, `_risposta`, `_errore`, `_soglia`, ordine dei controlli (parametri → filtri → servizio →
ricerca → soglia) e messaggio di `NESSUN_RISULTATO`.

Spariscono (parti FINTE): `_FRAMMENTI`, `_PAROLE_CHIAVE_FINTE`, `_PAROLE_VUOTE`, `_parole_significative`,
`_punteggio`, `RETRIEVAL_MOCK_GUASTO` (il guasto ora è vero). I test del mock legati al corpus finto vanno
riscritti sui nuovi test (§6). *(Scelta di Claude; Federica non usa `RETRIEVAL_MOCK_GUASTO`: il suo branch è
ancora lo scheletro.)*

Nuovo `_cerca(query, titolo, allegato, k)`:

1. `calcola_embedding([query])`.
2. `query_points` su Qdrant con `limit=k` e, se c'è, un filtro `titolo == ...` o `allegato == ...`.
3. Ogni risultato → payload + `punteggio` = coseno **portato a 0 se negativo** (il contratto dice 0..1),
   arrotondato a 2 decimali come nel mock *(scelta di Claude)*; ordinati dal più alto (Qdrant li dà già così).
4. Soglia applicata nel codice (non con `score_threshold` di Qdrant), così il messaggio di `NESSUN_RISULTATO`
   può riportare il punteggio massimo, come oggi.

Errori:

| Caso | Codice |
|---|---|
| LM Studio irraggiungibile, timeout, risposta non valida | `SERVIZIO_NON_DISPONIBILE` |
| Qdrant irraggiungibile | `SERVIZIO_NON_DISPONIBILE` |
| Collezione inesistente (ingestion non eseguita) | `SERVIZIO_NON_DISPONIBILE`, con un messaggio che lo dice |
| Qualsiasi altra eccezione imprevista | `SERVIZIO_NON_DISPONIBILE` dal `try/except` di sicurezza attorno a tutta la funzione (minore rimandato dal mock) |

Il messaggio di errore è in italiano e non contiene dettagli tecnici lunghi (è letto dal modello).

Il client Qdrant si crea a ogni chiamata (semplice; costo trascurabile rispetto all'embedding). *(Scelta di
Claude; si può tenere in cache se le query di prova mostrano lentezza.)*

### 5.8 Dipendenze

Nuovo `retrieval/requirements.txt` con `qdrant-client` e `httpx` (versioni con limite inferiore, come
`requirements-dev.txt`). Il Dockerfile di `mcp_server` (Federica) dovrà installarlo: da dire a Federica nella
PR. Installazione nella `.venv` durante il piano.

## 6. Test

- **Unitari, senza servizi**: `QdrantClient(":memory:")` (modalità locale di `qdrant-client`, supporta filtri e
  indici) + embedding finto deterministico (es. vettori fissi scelti a mano per pochi testi, così i punteggi
  attesi si calcolano a mano).
  - `index.py`: crea la collezione, numero di punti, UUID stabili, payload = `asdict`, salta se completa,
    ricrea se incompleta, `--ricrea`, errore se il conteggio finale non torna.
  - `search.py`: tutti i test del mock che non dipendono dal corpus finto restano; nuovi test su filtri,
    ordine, `k`, soglia, punteggio negativo → 0, `SERVIZIO_NON_DISPONIBILE` (embedding che solleva, Qdrant
    irraggiungibile, collezione mancante, eccezione imprevista).
- **Sul sistema vero** *(scelte di Claude, dalla revisione del design)*: **leggono soltanto** la collezione
  vera (`QDRANT_COLLECTION`), non scrivono mai; si **saltano da soli** se LM Studio o Qdrant non rispondono, le
  variabili mancano o la collezione non è completa (numero di punti diverso da `len(crea_frammenti(...))`).
  Passano se "formazione per attrezzature di lavoro che richiedono conoscenze particolari" ha l'art. 73 (c.4 o
  c.5) **tra i primi 5** e "formazione carrello elevatore" ha come primo risultato un frammento che parla di
  carrelli (cambiato il 2026-12-09, vedi §7.1: in origine era "formazione carrello elevatore" → art. 73), con la
  soglia forzata a `0` (così non si rompono quando il compito 8 ricalibra la soglia); con `allegato="VI"` solo
  frammenti dell'Allegato VI.
- Come sempre: test di regressione aggiunti dopo il codice "rotti apposta" per vederli fallire.

## 7. Prova con LM Studio (fatta il 2026-12-08, script da buttare fuori dalla repo)

| Cosa | Risultato |
|---|---|
| id del modello (`GET /v1/models`) | `text-embedding-bge-m3` (Q8_0, `gpustack`) |
| dimensione | 1.024, vettori già normalizzati (norma 1,0000) |
| token (`usage`) | sempre 0: LM Studio non li conta |
| contesto (`GET /api/v0/models/text-embedding-bge-m3`) | `max_context_length` 8.192, `loaded_context_length` **2.048** |
| testo di 7.503 caratteri | nessun errore: troncato in silenzio |
| lotto da 32 frammenti | 5,9 s → ingestion completa **~7 minuti** |

Punteggi (coseno) su 9 frammenti scelti a mano, **non** su tutto il decreto:

| Query | Primo | Secondo |
|---|---|---|
| "formazione carrello elevatore" | `art73_c5` 0,419 | `art73_c4` 0,415 |
| "quanto dura il corso per il carrello" | `art73_c5` 0,362 | `allIV_p12` 0,351 |
| "obblighi del datore di lavoro" | `art18_c1_a` 0,686 | `art73_c4` 0,641 |
| "ricetta della pasta alla carbonara" (fuori tema) | `art73_c5` 0,266 | `art2_c1_a` 0,252 |

Conseguenze: `bge-m3` trova l'art. 73 per significato (senza parole chiave nascoste); la soglia 0,45 è troppo
alta → **0,35 provvisoria** (§5.1). Con 0,35 "quanto dura il corso" restituisce l'art. 73 c.5 invece di
`NESSUN_RISULTATO` (come nel mock): va bene, è il comma che rimanda all'Accordo Stato-Regioni e l'agente può
dire che la durata non è nel decreto. Da rivedere nel compito 8.

Nel piano, appena la collezione vera esiste: rilanciare le stesse query su **tutto** il decreto e ricontrollare
0,35. Se `bge-m3` desse problemi, ci si ferma e si ridecide con Diego.

### 7.1 Ricontrollo sul decreto intero (2026-12-09, Task 5) e decisione

Ingestion vera: 2.322 punti, 1.024 dimensioni, **9 min 30 s** (stima: ~7), rilancio "già completa" in 1,8 s.
Vettori controllati: quelli salvati di `art73_c4`/`art73_c5` coincidono con quelli ricalcolati (coseno 1,0000).

**Il carrello.** Su tutto il decreto "formazione carrello elevatore" **non** trova l'art. 73 tra i primi 5: i
punteggi dell'art. 73 sono quelli di §7 (0,419 e 0,415), ma molti frammenti sono più vicini. In testa l'Allegato
V (`allV_p14` 0,544: la parola "carrello elevatore" c'è davvero, ma per il ribaltamento della macchina; "carrell"
compare in 6 frammenti, tutti di allegati) e commi sulla formazione di altri rischi (art. 136 ponteggi, art. 258
amianto). Posizione dell'art. 73 (migliore tra c.4 e c.5) secondo la domanda:

| Domanda | Primo risultato | Art. 73 |
|---|---|---|
| "formazione carrello elevatore" | `allV_p14` 0,544 | 122ª (0,419) |
| "che formazione serve per guidare il carrello elevatore?" | `allXXI_p3` 0,554 | 26ª (0,475) |
| "abilitazione per usare il carrello elevatore" | `allV_p14` 0,586 | 9ª (0,543) |
| "patentino del muletto" | `art27_c12` 0,416 | 856ª (0,271) |
| "attrezzature che richiedono una specifica abilitazione degli operatori" | `art71_c7_b` 0,658 | 10ª (0,629) |
| "formazione per attrezzature di lavoro che richiedono conoscenze particolari" | `art37_c4_c` 0,701 | **3ª** (0,678) |

**Decisione di Diego: strada A.** La ricerca resta com'è. Il collegamento "carrello → art. 73 c.5 → Accordo
Stato-Regioni" non è nel decreto (limite già noto): lo fa l'**agente**, riformulando la domanda con le parole del
decreto (da dire a Federica per il prompt, con il messaggio del Task 6). Il test sul sistema vero cambia di
conseguenza: (1) "formazione per attrezzature di lavoro che richiedono conoscenze particolari" → art. 73 (c.4 o
c.5) tra i primi 5; (2) "formazione carrello elevatore" → il primo risultato contiene "carrell" (la ricerca trova
i passaggi sul carrello). Scartate: **B** arricchire a mano il vettore dei commi dell'art. 73 con "carrelli
elevatori, gru..." (sono le parole chiave nascoste tolte dal mock: conoscenza messa da noi); ricerca ibrida o
reranker ("carrello" come parola premia ancora di più l'Allegato V; un reranker sui primi 50 non vede l'art. 73,
122°); `k` più grande (122 è troppo lontano).

**La soglia** (punteggio massimo, `k=5`, soglia 0):

| Pertinenti | max | Fuori tema | max |
|---|---|---|---|
| "obblighi del datore di lavoro" | 0,74 | "quanti giorni di ferie spettano?" | 0,50 |
| "valutazione del rischio rumore" | 0,72 | "orari dei treni" | 0,49 |
| "dispositivi di protezione individuale" | 0,67 | "ricetta della pasta alla carbonara" | 0,38 |
| "chi nomina il medico competente" | 0,65 | "chi ha vinto il campionato di calcio" | 0,32 |
| "quanto dura il corso per il carrello" | 0,56 | | |
| "formazione carrello elevatore" | 0,54 | | |
| "patentino del muletto" | 0,42 | | |

Su tutto il decreto i punteggi massimi sono più alti che su 9 frammenti, e **nessuna soglia separa** pertinenti e
fuori tema: tagliare "ferie" (0,50) taglierebbe anche "patentino del muletto" (0,42). *(Scelta di Claude, da
approvare)*: **0,35 resta** (nessuna modifica al codice): scarta solo il palesemente estraneo; decidere se i
risultati c'entrano tocca all'agente (da dire a Federica: `NESSUN_RISULTATO` arriverà di rado). Ricalibrata nel
compito 8 con le 10–15 query del rapporto.

## 7-bis. Quando la ricerca vera entra in `main` (scelta di Diego: **il mock resta finché funziona tutto insieme**)

- I compiti 5, 6 **e 7** (Dockerfile reale di `ingest`) si fanno su questo branch (`retrieval/indicizzazione`);
  la PR verso `main` si apre solo quando `docker compose up` + ingestion funzionano davvero. Fino ad allora
  Federica continua a usare il mock in `main`.
- Il compito 7 ha un suo piano, dopo questo (questo design copre 5 e 6).
- Intanto si avvisa Federica (solo con l'ok di Diego) che il suo Dockerfile dovrà installare
  `retrieval/requirements.txt`.
- La PR comunque non potrebbe entrare prima: viene dopo la PR #3 e quella di `chunk.py`.
- Import di `qdrant_client` e `httpx` **in cima** a `search.py` *(scelta di Claude)*: se mancano, il server MCP non
  parte e lo si vede subito; è un errore di installazione, non un errore dello strumento verso l'agente (la
  regola 5 riguarda le chiamate). Con la scelta di Diego non succede, perché la PR arriva insieme al Dockerfile.

Alternative scartate: PR subito con un interruttore `RETRIEVAL_MOCK=1` (due strade da mantenere e testare); PR
subito senza mock (l'ambiente di Federica si rompe fino al compito 7).

## 8. Cose da concordare con gli altri

- **Federica**: `retrieval/requirements.txt` da installare nel Dockerfile di `mcp_server`; `cerca_normativa`
  ora vuole Qdrant e LM Studio raggiungibili dal suo container; il formato non cambia.
- **Gabriele**: su Linux `host.docker.internal` richiede `extra_hosts` anche per `ingest` e `mcp_server` (oggi
  solo `agent` ce l'ha); su Windows con Docker Desktop funziona già. Da segnalare, non da cambiare noi.
- **Tutti**: PR su `.env.example` (`EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`, soglia).

## 9. Limiti noti (per il README)

- L'ingestion richiede LM Studio acceso con `bge-m3` caricato (contesto ≥ 2.048 token: oltre, LM Studio tronca
  in silenzio).
- La soglia 0,35 è provvisoria (compito 8).
- "Completa" = stesso numero di punti: dopo un cambio di modello serve `--ricrea`.
- Durante una ricreazione la ricerca vede una collezione parziale o assente (`SERVIZIO_NON_DISPONIBILE`).

## 10. Lasciato a chi costruisce

- Dimensione esatta dei lotti e valori dei timeout (con un commento sul perché).
- Nomi delle funzioni interne e dei test.
- Forma esatta dei messaggi di errore e del riepilogo di `index.py`.
- Ordine dei Task nel piano (purché prima l'indicizzazione, poi la ricerca, e il ricontrollo della soglia del §7
  appena la collezione vera esiste).

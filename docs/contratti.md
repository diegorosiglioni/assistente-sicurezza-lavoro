# Contratti tra i componenti

Questo documento è la **fonte di verità** sui formati scambiati tra i componenti.
Regola: **prima si modifica questo documento (via PR approvata da chi usa il contratto), poi il codice.**

Stato: **BOZZA**. Va confermata da tutti e tre i componenti prima di passare alle implementazioni vere.

Convenzioni generali:

- chiavi JSON in italiano, `snake_case`;
- testo in UTF-8;
- ogni strumento restituisce **sempre** un oggetto con il campo `errore`: `null` se tutto è andato bene,
  altrimenti `{"codice": "...", "messaggio": "..."}`. Gli strumenti **non sollevano eccezioni** verso
  l'agente: gli errori sono dati che l'agente deve leggere e gestire;
- i codici di errore sono stringhe in MAIUSCOLO, elencate in questo documento.

---

## 1. `cerca_normativa` (Diego → Federica)

Responsabile: **Diego** (implementazione in `retrieval/search.py`).
Utilizzatore: **Federica** (lo espone come strumento MCP in `mcp_server/`, senza cambiarne il formato).

### Firma Python

```python
def cerca_normativa(
    query: str,
    titolo: str | None = None,    # filtro facoltativo: uno dei 14 titoli, es. "III", "X-bis"
    allegato: str | None = None,  # filtro facoltativo: uno dei 55 allegati, es. "VI", "XLIII-bis", "3B"
    k: int = 5,                   # numero di risultati, 1..20
) -> dict: ...
```

Descrizione per il modello (da usare come `description` dello strumento MCP):

> Cerca passaggi del D.Lgs. 81/2008 (Testo Unico sulla salute e sicurezza nei luoghi di lavoro).
> Restituisce i passaggi più pertinenti con articolo, comma, titolo e punteggio. Usare i filtri
> `titolo` o `allegato` (numeri romani, es. "III", "X-bis") per restringere la ricerca. Citare solo
> articoli presenti nei risultati.

### Valori validi dei filtri

Ricavati dal testo vigente scaricato da Normattiva (`data/raw/dlgs81_2008_akn.xml`, vigenza 2026-11-30).

- `titolo` (14): `I`, `II`, `III`, `IV`, `V`, `VI`, `VII`, `VIII`, `IX`, `X`, `X-bis`, `XI`, `XII`, `XIII`.
- `allegato` (55): `I`, `I-bis`, `II`, `3A`, `3B`, `IV`, `V`, `VI`, `VII`, `VIII`, `IX`, `X`, `XI`, `XII`,
  `XIII`, `XIV`, `XV`, `XVI`, `XVII`, `XVIII`, `XIX`, `XX`, `XXI`, `XXII`, `XXIII`, `XXIV`, `XXV`, `XXVI`,
  `XXVII`, `XXVIII`, `XXIX`, `XXX`, `XXXI`, `XXXII`, `XXXIII`, `XXXIV`, `XXXV`, `XXXVI`, `XXXVII`,
  `XXXVIII`, `XXXIX`, `XL`, `XLI`, `XLII`, `XLIII`, `XLIII-bis`, `XLIII-ter`, `XLIV`, `XLV`, `XLVI`,
  `XLVII`, `XLVIII`, `XLIX`, `L`, `LI`.
  L'allegato III nel testo vigente è diviso in **3A** e **3B** (nomi ufficiali): `"III"` non è un valore valido.

Il confronto ignora maiuscole/minuscole e spazi agli estremi (`" x-BIS "` equivale a `"X-bis"`); in
`filtri` viene restituita la forma canonica qui sopra. Una stringa vuota equivale a nessun filtro.

Alcuni allegati sono validi come filtro ma **non hanno testo indicizzabile** (solo immagini
"Parte di provvedimento in formato grafico" o abrogati): 3A, VII, XXXVII, XXXVIII, XXXIX, XLIII, XLV, LI.
Filtrando su di essi si ottiene `NESSUN_RISULTATO`.

### Risultato (successo)

```json
{
  "query": "formazione carrello elevatore",
  "filtri": { "titolo": "III", "allegato": null },
  "risultati": [
    {
      "id": "art73_c4",
      "testo": "Il datore di lavoro provvede affinché i lavoratori incaricati dell'uso delle attrezzature che richiedono conoscenze e responsabilità particolari ...",
      "titolo": "III",
      "titolo_nome": "Uso delle attrezzature di lavoro e dei dispositivi di protezione individuale",
      "capo": "I",
      "capo_nome": "Uso delle attrezzature di lavoro",
      "sezione": null,
      "sezione_nome": null,
      "articolo": "73",
      "articolo_rubrica": "Informazione, formazione e addestramento",
      "comma": "4",
      "allegato": null,
      "fonte": "D.Lgs. 81/2008, art. 73, comma 4",
      "url": "https://www.normattiva.it/...",
      "versione": "2026-04-07",
      "punteggio": 0.83
    }
  ],
  "errore": null
}
```

Note sui campi:

| Campo | Tipo | Note |
|---|---|---|
| `id` | string | univoco e stabile tra un'ingestion e l'altra. Formato: `art{articolo}_c{comma}` per i commi (`art73_c4-bis`; solo `art{articolo}` se `comma` è `null`), `art{articolo}_c{comma}_{lettera}` per le lettere di un comma (`art2_c1_aa`, `art2_c1_b-bis`), `art{articolo}_c{comma}_p{K}` per le parti di un comma troppo lungo, con `K` da 1 (`art19_c1_p2`), `all{allegato}_p{M}` per i passaggi degli allegati, con `{allegato}` come nel campo `allegato` e `M` = numero progressivo del passaggio nell'allegato da 1 (`allVI_p3`, `allXLIII-bis_p1`) |
| `testo` | string | testo del frammento, **preceduto** dall'intestazione dell'articolo o dell'allegato; per le lettere, anche dall'introduzione del comma |
| `titolo`, `capo` | string \| null | numeri romani (anche `"X-bis"`); `null` per i frammenti degli allegati |
| `sezione`, `sezione_nome` | string \| null | **facoltativi**: alcuni capi sono divisi in sezioni (es. Titolo I, Capo III, Sezione IV "Formazione, informazione e addestramento"); `null` se il capo non ha sezioni o per gli allegati |
| `articolo` | string \| null | stringa, perché esistono articoli come `"73-bis"`; `null` per gli allegati |
| `comma` | string \| null | stringa (es. `"1"`, `"4-bis"`, `"3.1"`: alcuni commi sono numerati così nella legge, artt. 18 e 99); `null` se l'articolo non è diviso in commi o per gli allegati |
| `allegato` | string \| null | uno dei valori validi del filtro `allegato` (es. `"VI"`, `"3B"`); `null` per gli articoli |
| `fonte` | string | stringa già pronta da citare: è ciò che l'agente riporta nella risposta e l'app mostra sotto la risposta. Formati: `"D.Lgs. 81/2008, art. 73, comma 4"`; `"D.Lgs. 81/2008, art. 2, comma 1, lettera aa)"` per le lettere; le parti di un comma troppo lungo hanno la `fonte` del comma; `"D.Lgs. 81/2008, art. 5"` se `comma` è `null`; `"D.Lgs. 81/2008, Allegato VI"` per gli allegati, eventualmente seguito da `", punto 1.3"` se il passaggio corrisponde a un punto numerato |
| `url` | string \| null | collegamento alla pagina Normattiva dell'articolo; `null` per gli allegati |
| `versione` | string | data (ISO `AAAA-MM-GG`) del testo consolidato da cui viene il frammento (ultima modifica incorporata, letta dall'XML di Normattiva); uguale per tutti i frammenti; non è un filtro |
| `punteggio` | number | similarità 0..1, risultati ordinati dal più alto |

### Risultato (errori)

```json
{ "query": "...", "filtri": {...}, "risultati": [], "errore": { "codice": "NESSUN_RISULTATO", "messaggio": "Nessun passaggio pertinente trovato (punteggio massimo 0.31 < soglia 0.45)." } }
```

| Codice | Quando |
|---|---|
| `NESSUN_RISULTATO` | nessun passaggio supera la soglia minima di punteggio (`RETRIEVAL_SOGLIA_PUNTEGGIO`) |
| `FILTRO_NON_VALIDO` | `titolo` o `allegato` inesistente. Aggiunge il campo `valori_validi` (lista dei valori validi del filtro, nell'ordine indicato sopra) a `errore` |
| `PARAMETRI_NON_VALIDI` | `query` vuota, `k` fuori da 1..20, `titolo` e `allegato` passati insieme |
| `SERVIZIO_NON_DISPONIBILE` | Qdrant o il servizio di embedding non raggiungibili |

---

## 2. Strumenti sui dati strutturati (Federica)

Responsabile: **Federica**. Riportati qui perché l'agente e l'app ne mostrano i risultati.

### `registro_formazione(dipendente: str)`

`dipendente`: nome, cognome o identificativo (es. `"Bianchi"`, `"D007"`).

```json
{
  "dipendente": {
    "id": "D007",
    "nome": "Mario",
    "cognome": "Bianchi",
    "mansione": "Magazziniere",
    "attrezzature": ["carrello elevatore"],
    "corsi": [
      { "tipo": "Formazione generale", "data_svolgimento": "2020-04-01", "validita_anni": null },
      { "tipo": "Formazione carrello elevatore", "data_svolgimento": "2021-03-15", "validita_anni": 5 }
    ],
    "attrezzature_senza_corso": []
  },
  "errore": null
}
```

- `validita_anni`: intero positivo, oppure `null` se il corso **non ha scadenza** (es. formazione
  generale). Con `null` l'agente non chiama `calcola_scadenza`.
- `attrezzature_senza_corso`: lista di `{attrezzatura, corso_richiesto}`, calcolata **dal codice** con
  una tabella fissa attrezzatura → tipo di corso (carrello elevatore, piattaforma di lavoro elevabile,
  gru per autocarro). Contiene le attrezzature usate dal dipendente per cui nel registro **non c'è
  nessun corso** del tipo richiesto. Un corso presente ma scaduto non compare qui: la scadenza si
  verifica con `calcola_scadenza`. Esempio:
  `[{"attrezzatura": "carrello elevatore", "corso_richiesto": "Formazione carrello elevatore"}]`.
- In caso di errore `dipendente` è `null`.

| Codice | Quando |
|---|---|
| `DIPENDENTE_INESISTENTE` | nessuna corrispondenza |
| `NOME_AMBIGUO` | più corrispondenze. Aggiunge a `errore` il campo `candidati`: lista di `{id, nome, cognome, mansione}` (es. `{"codice": "NOME_AMBIGUO", "messaggio": "...", "candidati": [...]}`); l'agente deve chiedere chiarimento |
| `REGISTRO_NON_DISPONIBILE` | file del registro (`REGISTRO_DB_PATH`) assente o illeggibile |

### `calcola_scadenza(data_corso: str, validita_anni: int, data_riferimento: str | None = None)`

Deterministico: il calcolo è eseguito dal codice, mai dal modello. Date in formato ISO `YYYY-MM-DD`;
`data_riferimento` predefinita = data corrente.

```json
{
  "data_scadenza": "2026-03-15",
  "stato": "scaduto",
  "giorni_residui": -260,
  "errore": null
}
```

- `stato` ∈ `"valido"` | `"in_scadenza"` (entro 60 giorni, estremi compresi) | `"scaduto"`
- `giorni_residui` negativo se scaduto

| Codice | Quando |
|---|---|
| `DATA_NON_VALIDA` | data non parsabile o inesistente; `validita_anni` non positivo |

---

## 3. API dell'agente: `POST /chat` (Federica ↔ Gabriele)

Responsabile del server: **Federica** (servizio `agent`, porta 8002).
Client: **Gabriele** (backend `app`).

L'app invia **solo la cronologia della conversazione selezionata** (requisito 5.2).

### Richiesta

```json
{
  "conversazione_id": "6f1c2b0e-...",
  "messaggi": [
    { "ruolo": "utente", "contenuto": "Il dipendente Bianchi può usare il carrello elevatore?" },
    { "ruolo": "assistente", "contenuto": "..." },
    { "ruolo": "utente", "contenuto": "E quali obblighi prevede la norma?" }
  ]
}
```

- `ruolo` ∈ `"utente"` | `"assistente"`; l'ultimo messaggio è sempre dell'utente.
- Il system prompt è gestito dall'agente, non dall'app.

### Risposta (HTTP 200)

```json
{
  "risposta": "**Sì, ma ...**\n\n- ...",
  "fonti": [
    { "documento": "D.Lgs. 81/2008", "sezione": "art. 73, comma 4", "url": "https://www.normattiva.it/..." }
  ],
  "strumenti": [
    { "nome": "registro_formazione", "argomenti": { "dipendente": "Bianchi" }, "esito": "ok", "durata_ms": 12 },
    { "nome": "cerca_normativa", "argomenti": { "query": "formazione carrello elevatore", "k": 5 }, "esito": "ok", "durata_ms": 340 }
  ],
  "errore": null
}
```

- `risposta`: Markdown (elenchi, grassetto, tabelle).
- `fonti`: **solo** fonti presenti nei risultati di `cerca_normativa` effettivamente citate nella
  risposta (requisito 5). Per ogni risultato citato l'agente costruisce
  `{"documento": "D.Lgs. 81/2008", "sezione": ..., "url": ...}` dove:
  - `sezione` = campo `fonte` del risultato senza il prefisso `"D.Lgs. 81/2008, "`
    (es. `"art. 73, comma 4"`, `"Allegato VI, punto 1.3"`);
  - `url` = campo `url` del risultato (può essere `null`);
  - nessun duplicato (stessa `sezione`), nell'ordine di prima citazione.
- `strumenti`: strumenti invocati, in ordine, con `esito` calcolato dal codice:
  - `"vuoto"`: lo strumento ha funzionato ma non ha trovato nulla (`cerca_normativa` con
    `NESSUN_RISULTATO`, oppure `errore` nullo e lista `risultati` vuota);
  - `"errore"`: qualsiasi altro `errore` non nullo (es. `DIPENDENTE_INESISTENTE`, `NOME_AMBIGUO`,
    `FILTRO_NON_VALIDO`, `DATA_NON_VALIDA`), oppure chiamata MCP fallita;
  - `"ok"`: in tutti gli altri casi.

### Risposta in caso di errore gestito (HTTP 200)

```json
{ "risposta": null, "fonti": [], "strumenti": [], "errore": { "codice": "MODELLO_NON_DISPONIBILE", "messaggio": "LM Studio non risponde su http://host.docker.internal:1234" } }
```

| Codice | Quando |
|---|---|
| `MODELLO_NON_DISPONIBILE` | LM Studio spento, nessun modello caricato, o una **singola** chiamata al modello oltre `LLM_TIMEOUT_SECONDI` |
| `TEMPO_ESAURITO` | superata la scadenza **complessiva** della richiesta (`AGENT_SCADENZA_SECONDI`, predefinita 240 s), inferiore a `AGENT_TIMEOUT_SECONDI` dell'app (300 s), così l'app riceve sempre una risposta gestita |
| `MCP_NON_DISPONIBILE` | server MCP non raggiungibile |
| `ITERAZIONI_ESAURITE` | raggiunto `AGENT_MAX_ITERAZIONI` senza risposta finale |
| `ERRORE_INTERNO` | qualsiasi altra eccezione |

L'app deve gestire **anche** il caso in cui il servizio `agent` non risponda affatto (connessione
rifiutata, timeout di `AGENT_TIMEOUT_SECONDI`): mostra un messaggio di errore nella conversazione e resta
utilizzabile (requisiti 5.2 e 6.3).

### `GET /health`

`{"stato": "ok"}`: usato dall'app e da Docker Compose per sapere se l'agente è pronto.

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
    titolo: str | None = None,    # filtro facoltativo, numero romano: "I" ... "XIII"
    allegato: str | None = None,  # filtro facoltativo, numero romano: "I" ... "LI"
    k: int = 5,                   # numero di risultati, 1..20
) -> dict: ...
```

Descrizione per il modello (da usare come `description` dello strumento MCP):

> Cerca passaggi del D.Lgs. 81/2008 (Testo Unico sulla salute e sicurezza nei luoghi di lavoro).
> Restituisce i passaggi più pertinenti con articolo, comma, titolo e punteggio. Usare i filtri
> `titolo` o `allegato` (numeri romani) per restringere la ricerca. Citare solo articoli presenti
> nei risultati.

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
      "articolo": "73",
      "articolo_rubrica": "Informazione, formazione e addestramento",
      "comma": "4",
      "allegato": null,
      "fonte": "D.Lgs. 81/2008, art. 73, comma 4",
      "url": "https://www.normattiva.it/...",
      "punteggio": 0.83
    }
  ],
  "errore": null
}
```

Note sui campi:

| Campo | Tipo | Note |
|---|---|---|
| `id` | string | univoco e stabile tra un'ingestion e l'altra. Formato: `art{N}_c{M}` per i commi, `all{N}_p{M}` per i passaggi degli allegati |
| `testo` | string | testo del frammento, **preceduto** dall'intestazione dell'articolo o dell'allegato |
| `titolo`, `capo` | string \| null | numeri romani; `null` per i frammenti degli allegati |
| `articolo` | string \| null | stringa, perché esistono articoli come `"73-bis"`; `null` per gli allegati |
| `comma` | string \| null | stringa (es. `"1"`, `"4-bis"`); `null` se l'articolo non è diviso in commi o per gli allegati |
| `allegato` | string \| null | numero romano dell'allegato; `null` per gli articoli |
| `fonte` | string | stringa già pronta da citare: è ciò che l'agente riporta nella risposta e l'app mostra sotto la risposta |
| `url` | string \| null | collegamento alla pagina Normattiva, se disponibile |
| `punteggio` | number | similarità 0..1, risultati ordinati dal più alto |

### Risultato (errori)

```json
{ "query": "...", "filtri": {...}, "risultati": [], "errore": { "codice": "NESSUN_RISULTATO", "messaggio": "Nessun passaggio pertinente trovato (punteggio massimo 0.31 < soglia 0.45)." } }
```

| Codice | Quando |
|---|---|
| `NESSUN_RISULTATO` | nessun passaggio supera la soglia minima di punteggio (`RETRIEVAL_SOGLIA_PUNTEGGIO`) |
| `FILTRO_NON_VALIDO` | `titolo` o `allegato` inesistente. Aggiunge il campo `valori_validi` (lista) a `errore` |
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
      { "tipo": "Formazione carrello elevatore", "data_svolgimento": "2021-03-15", "validita_anni": 5 }
    ]
  },
  "errore": null
}
```

| Codice | Quando |
|---|---|
| `DIPENDENTE_INESISTENTE` | nessuna corrispondenza |
| `NOME_AMBIGUO` | più corrispondenze. Aggiunge `candidati`: lista di `{id, nome, cognome, mansione}`; l'agente deve chiedere chiarimento |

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
- `fonti`: **solo** fonti presenti nei risultati di `cerca_normativa` effettivamente citate
  (requisito 5). Costruite dall'agente a partire dal campo `fonte`/`url` dei risultati.
- `strumenti`: strumenti invocati, in ordine; `esito` ∈ `"ok"` | `"errore"` | `"vuoto"`.

### Risposta in caso di errore gestito (HTTP 200)

```json
{ "risposta": null, "fonti": [], "strumenti": [], "errore": { "codice": "MODELLO_NON_DISPONIBILE", "messaggio": "LM Studio non risponde su http://host.docker.internal:1234" } }
```

| Codice | Quando |
|---|---|
| `MODELLO_NON_DISPONIBILE` | LM Studio spento, nessun modello caricato o timeout |
| `MCP_NON_DISPONIBILE` | server MCP non raggiungibile |
| `ITERAZIONI_ESAURITE` | raggiunto `AGENT_MAX_ITERAZIONI` senza risposta finale |
| `ERRORE_INTERNO` | qualsiasi altra eccezione |

L'app deve gestire **anche** il caso in cui il servizio `agent` non risponda affatto (connessione
rifiutata, timeout di `AGENT_TIMEOUT_SECONDI`): mostra un messaggio di errore nella conversazione e resta
utilizzabile (requisiti 5.2 e 6.3).

### `GET /health`

`{"stato": "ok"}`: usato dall'app e da Docker Compose per sapere se l'agente è pronto.

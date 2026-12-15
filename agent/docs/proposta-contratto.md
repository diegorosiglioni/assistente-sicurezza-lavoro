# Proposta di modifica del contratto (Task C)

> **Stato (11/12):** approvata da Federica con 6 voci (aggiunto `REGISTRO_NON_DISPONIBILE`, `candidati`
> dentro `errore`) e portata in `docs/contratti.md` sul branch `docs/contratto-agente-strumenti`, insieme ai
> valori di `.env.example`. Questo file resta come traccia della discussione.

Testo da portare in `docs/contratti.md` con un'unica PR separata, sul branch
`docs/contratto-agente-strumenti`, **dopo il via libera di Federica** e con l'approvazione di Gabriele
(per `/chat`). Il codice di `mcp_server/` del gruppo A segue già questa proposta.

Contenuto della PR (solo questo):

1. `validita_anni` nullable in `registro_formazione`
2. campo `attrezzature_senza_corso` in `registro_formazione`
3. codice di errore `TEMPO_ESAURITO` in `/chat`
4. regola fonte → `{documento, sezione, url}` in `/chat`
5. regole del campo `esito` (`ok` / `vuoto` / `errore`) in `/chat`

In fondo ci sono **due domande aperte** emerse scrivendo il codice, da decidere prima della PR.

---

## Modifica 1 e 2: sezione 2, `registro_formazione`

Sostituire l'esempio JSON e aggiungere le note sotto.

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
      { "tipo": "Formazione carrello elevatore", "data_svolgimento": "2021-11-01", "validita_anni": 5 }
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

## Modifica 3: sezione 3, tabella degli errori di `/chat`

Aggiungere la riga e precisare quella esistente:

| Codice | Quando |
|---|---|
| `MODELLO_NON_DISPONIBILE` | LM Studio spento, nessun modello caricato, o una **singola** chiamata al modello oltre `LLM_TIMEOUT_SECONDI` |
| `TEMPO_ESAURITO` | superata la scadenza **complessiva** della richiesta (`AGENT_SCADENZA_SECONDI`, predefinita 150 s), inferiore a `AGENT_TIMEOUT_SECONDI` dell'app (180 s) così l'app riceve sempre una risposta gestita |

## Modifica 4: sezione 3, regola delle `fonti`

Sostituire il punto su `fonti` con:

- `fonti`: **solo** fonti presenti nei risultati di `cerca_normativa` effettivamente citate nella
  risposta (requisito 5). Per ogni risultato citato l'agente costruisce
  `{"documento": "D.Lgs. 81/2008", "sezione": ..., "url": ...}` dove:
  - `sezione` = campo `fonte` del risultato senza il prefisso `"D.Lgs. 81/2008, "`
    (es. `"art. 73, comma 4"`, `"Allegato VI, punto 1.3"`);
  - `url` = campo `url` del risultato (può essere `null`).
  - Nessun duplicato (stessa `sezione`), nell'ordine di prima citazione.

## Modifica 5: sezione 3, regola del campo `esito`

Sostituire il punto su `strumenti` con:

- `strumenti`: strumenti invocati, in ordine, con `esito` calcolato dal codice:
  - `"vuoto"`: lo strumento ha funzionato ma non ha trovato nulla (`cerca_normativa` con
    `NESSUN_RISULTATO`, oppure `errore` nullo e lista `risultati` vuota);
  - `"errore"`: qualsiasi altro `errore` non nullo (es. `DIPENDENTE_INESISTENTE`, `NOME_AMBIGUO`,
    `FILTRO_NON_VALIDO`, `DATA_NON_VALIDA`), oppure chiamata MCP fallita;
  - `"ok"`: in tutti gli altri casi.

---

## Domande aperte (da decidere prima della PR)

1. **Registro non disponibile.** Se il file SQLite manca o è illeggibile, `registro_formazione` non può
   usare nessuno dei due codici del contratto. Nel codice ho usato `REGISTRO_NON_DISPONIBILE`
   (analogo a `SERVIZIO_NON_DISPONIBILE` di `cerca_normativa`). Proposta: aggiungerlo alla PR come
   sesta modifica, oppure, se la PR deve restare di 5 punti, rinominarlo in `SERVIZIO_NON_DISPONIBILE`
   (già esistente nel contratto, nessuna modifica).
2. **Dove sta `candidati` per `NOME_AMBIGUO`.** Il contratto dice "aggiunge `candidati`" senza dire dove.
   Nel codice è **dentro** `errore`, come `valori_validi` di `FILTRO_NON_VALIDO`:
   `{"codice": "NOME_AMBIGUO", "messaggio": "...", "candidati": [...]}`. È solo una precisazione:
   va scritta nel contratto?

## Fuori dalla PR del contratto: `.env.example` (da concordare a parte)

Servono per il Task 4; vanno in una PR `docs/` a parte, oppure nella stessa se Federica preferisce.

```diff
-LLM_TIMEOUT_SECONDI=120
+LLM_TIMEOUT_SECONDI=60
-AGENT_MAX_ITERAZIONI=8
+AGENT_MAX_ITERAZIONI=6
+AGENT_SCADENZA_SECONDI=150
```

## Proposta successiva (11/12): nome del modello in `.env.example`

In LM Studio il modello scaricato si chiama `qwen2.5-7b-instruct-1m` (letto da `GET /v1/models`); con
`qwen2.5-7b-instruct` LM Studio risponde 400 o carica un altro modello. Da portare in `.env.example` con
una PR `docs/` (file condiviso, dopo il via libera):

```diff
-LLM_MODEL=qwen2.5-7b-instruct
+# Nome ESATTO come compare in GET http://localhost:1234/v1/models (contesto da caricare: 8192)
+LLM_MODEL=qwen2.5-7b-instruct-1m
```

## Proposta successiva (12/12): `LLM_TIMEOUT_SECONDI` a 120 (approvata da Federica)

Da applicare sul branch `docs/contratto-agente-strumenti` (`.env.example` e, per coerenza, il testo di
`TEMPO_ESAURITO`/`MODELLO_NON_DISPONIBILE` non cambia). Motivo: sul PC di prova (CPU, 2,6-4,4 token/s) la
chiamata finale al modello dura da sola 60-100 s; con 60 s finisce in `MODELLO_NON_DISPONIBILE`. Il limite
complessivo resta `AGENT_SCADENZA_SECONDI=150`, sotto i 180 s dell'app.

```diff
-LLM_TIMEOUT_SECONDI=60
+LLM_TIMEOUT_SECONDI=120
```

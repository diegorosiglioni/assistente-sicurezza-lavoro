# Piano della Fase 1: agente e strumenti

**Responsabile:** Federica. Piano approvato il 9/12, aggiornato l'11/12 con i tagli.
**Scadenza interna: lunedì 14/12 pomeriggio** (consegna ufficiale 16/12).

## Regole di lavoro

- Si lavora solo in `agent/`, `mcp_server/`, `data/registro/` e nella sezione "Dati strutturati" del
  README. `docs/`, README generale, `.env.example` e file di Diego o Gabriele: solo proposte di testo,
  con il via libera di Federica.
- Un branch `agent/<descrizione>` per gruppo di task, PR piccola appena i test sono verdi. Nessun push
  su `main`; push del branch solo dopo il via libera.
- Le modifiche al contratto vanno in un'unica PR separata (branch `docs/contratto-agente-strumenti`),
  da approvare prima di fare il merge del codice che le usa.
- Gli strumenti non sollevano mai eccezioni: gli errori tornano nel campo `errore` del contratto.
- Nessun URL o valore fisso nel codice: tutto da variabili d'ambiente.
- Calcoli sulle date sempre nel codice, mai nel modello.

## Stack

LangGraph (agente) + FastMCP con trasporto streamable HTTP (server MCP) + `qwen2.5-7b-instruct` in
LM Studio, contesto 8192.

## Esito Task 0 (verifica del tool calling, 9/12)

Script temporaneo con 12 richieste in italiano e le definizioni degli strumenti, inviato all'endpoint
OpenAI-compatibile di LM Studio (`temperature` 0), ripetuto 2 volte.

| Voce | Valore |
|---|---|
| Modello provato | `qwen2.5-7b-instruct-1m` |
| Richieste corrette | **24/24** (soglia: 11/12 per ripetizione) |
| Tool call finite come testo | **0** |
| Durata di una chiamata | **14–32 s** |

- Strumenti scelti correttamente in tutti i casi; date convertite in ISO (`20/11/2024` → `2024-11-20`);
  filtri `titolo`/`allegato` corretti; nessuno strumento per le richieste fuori ambito.
- Il nome in `LLM_MODEL` deve coincidere con il modello caricato in LM Studio (`-1m` compreso).
- La prova copre solo la **prima scelta** dello strumento, non la risposta finale dopo il risultato.
- **Rischio timeout:** 6 iterazioni × ~30 s ≈ 180 s, oltre la scadenza di 150 s. I casi di prova
  devono chiudersi in 2–3 chiamate al modello; al Task 4 si misurano durata reale e numero di chiamate
  del caso Bianchi. Se non bastano, si rivedono i limiti con Gabriele (`AGENT_TIMEOUT_SECONDI` dell'app).

## Decisioni

- **Registro:** seed SQLite con date **relative** a una data di riferimento (`--data-riferimento`,
  predefinita oggi), almeno 15 dipendenti. `genera_registro.py` si lancia come file; nessun
  `data/__init__.py`.
- **Nomi compatibili con le domande di prova:** Mario Bianchi (D007, carrello elevatore scaduto),
  Paolo Rossi (D003, specifica rischio alto in scadenza), Luca Rossi (D002, tutto valido), Anna Verdi
  (D004, specifica scaduta e primo soccorso valido). Nessun Neri, nessun altro Mario.
  "Mario Rossi" del mock di Gabriele diventa **Paolo Rossi**: solo testo da mandare a Gabriele.
- **Formazione generale:** `validita_anni` = `null`, nessuna scadenza. `validita_anni` nullable solo in
  `registro_formazione`; `calcola_scadenza` resta invariata e l'agente non la chiama se è `null`.
- **`attrezzature_senza_corso`** in `registro_formazione`: calcolato dal codice con una tabella fissa
  attrezzatura → tipo di corso.
- **`calcola_scadenza`:** `data_corso` successiva a `data_riferimento` → `DATA_NON_VALIDA`; bordo dei
  60 giorni compreso (`in_scadenza`); 29/02 → 28/02 negli anni non bisestili.
- **Timeout:** scadenza complessiva dell'agente 150 s (nuovo errore `TEMPO_ESAURITO`),
  `LLM_TIMEOUT_SECONDI` 60, massimo 6 iterazioni; tutto da variabili d'ambiente.
- **`/chat`:** ogni fonte diventa `{documento: "D.Lgs. 81/2008", sezione, url}`; nel registro degli
  strumenti `esito` vale `ok` / `vuoto` / `errore` secondo regole fisse.
- **Citazioni controllate nel codice:** articolo, comma e allegato citati nella risposta devono
  comparire nei passaggi restituiti da `cerca_normativa`. Avvertenza sul professionista sempre presente.

## Tagli (11/12)

- Niente `apri_segnalazione`.
- Niente `elenco_scadenze`: la domanda B2-3 ("chi ha corsi in scadenza nei prossimi 60 giorni?")
  resta un **limite noto**.
- Niente `AGENT_DATA_ODIERNA`: per i casi di prova si rigenera il seed con `--data-riferimento` e si
  annota la data nel rapporto di valutazione.
- La PR del contratto contiene solo: `validita_anni` nullable in `registro_formazione`, campo
  `attrezzature_senza_corso`, codice di errore `TEMPO_ESAURITO`, regola fonte →
  `{documento, sezione, url}`, regole del campo `esito` (`ok` / `vuoto` / `errore`).

## Dipendenze di retrieval

Non si aspetta il `requirements.txt` di Diego: si leggono gli import dei file in `retrieval/` e le
librerie esterne vanno in `mcp_server/requirements.txt`, con versioni fissate (client Qdrant
compatibile con il server v1.20.3). Nessun file dentro `retrieval/`. Il Dockerfile installa anche
`retrieval/requirements.txt` se esiste.

## Ordine e gruppi

| Gruppo | Task | Contenuto |
|---|---|---|
| A | 1 | seed del registro (`data/registro/genera_registro.py`) |
| A | 2 | `registro_formazione` e `calcola_scadenza` con test |
| — | C | PR del contratto (`docs/contratto-agente-strumenti`), testo preparato per approvazione |
| B | 3 | server MCP (FastMCP, streamable HTTP) |
| B | 4 | grafo LangGraph, prompt, controllo delle citazioni; misura dei tempi reali |
| B | 5 | `POST /chat` e `GET /health` |
| C | 6 | Dockerfile di `mcp_server` e `agent` |
| C | 7 | script dei 7 casi di prova |
| C | 8 | README |
| — | 9 | integrazione con `docker compose up` |

Ci si ferma a fine gruppo, con test verdi e un riepilogo di cosa è stato fatto e come verificarlo.

**Priorità assolute:** calcoli nel codice, controllo delle citazioni, errori gestiti,
`docker compose up` funzionante, 7 casi di prova registrati.

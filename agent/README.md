# agent/: Agente

**Proprietaria:** Federica (`federicacanton25`). Servizio Docker: `agent` (porta 8002).

Riceve la conversazione dall'app (`POST /chat`), fa ragionare il modello di LM Studio usando gli strumenti
del server MCP e restituisce risposta, fonti e strumenti usati ([`docs/contratti.md`](../docs/contratti.md),
sezione 3).

## Come funziona

Grafo LangGraph in [`grafo.py`](grafo.py):

```
modello ──tool call──► strumenti ──► modello ──...──► verifica ──► fine
                                                         │ citazioni non verificate (una volta, se c'è tempo)
                                                         └──────────► modello
```

| File | Contenuto |
|---|---|
| [`main.py`](main.py) | API FastAPI: `POST /chat` (richiesta malformata → 422, ogni altro problema → 200 con `errore`), `GET /health` |
| [`grafo.py`](grafo.py) | ciclo modello ↔ strumenti, limiti di iterazioni e tempo, registro degli strumenti |
| [`prompt.py`](prompt.py) | istruzioni di sistema (citazioni, assenza di evidenze, chiarimenti, rifiuto fuori ambito) |
| [`citazioni.py`](citazioni.py) | controllo nel codice di articoli, commi e allegati citati; costruzione di `fonti` |
| [`strumenti.py`](strumenti.py) | client MCP, regola del campo `esito`, risultati compattati per il modello |
| [`modello.py`](modello.py) | chiamata a LM Studio (API OpenAI), errori → `MODELLO_NON_DISPONIBILE` |
| [`config.py`](config.py) | configurazione da variabili d'ambiente |

Regole controllate **nel codice**, non solo chieste al modello:

- **citazioni:** ogni "art. N", "comma M", "Allegato X" della risposta deve comparire nei passaggi di
  `cerca_normativa` di questa richiesta. Se no, si chiede **una** correzione al modello (solo se restano
  almeno 45 s); altrimenti la risposta riceve un avviso con i riferimenti non verificati. `fonti` contiene
  solo i passaggi effettivamente citati;
- **avvertenza** "non sostituisce la consulenza di un professionista": non è più in ogni risposta, è fissa
  nell'interfaccia sotto la casella di testo (app, requisito F);
- **date:** dopo ogni `registro_formazione` riuscito, il codice chiama `calcola_scadenza` via MCP per
  ogni corso con validità e aggiunge il campo `scadenza` al risultato passato al modello (le chiamate
  compaiono in `strumenti`). Nelle misure reali il modello, pur istruito, saltava il calcolo e sbagliava;
  così il calcolo è sempre nel codice e si risparmia anche una chiamata al modello;
- **esito** degli strumenti: `vuoto` per `NESSUN_RISULTATO` o lista vuota, `errore` per ogni altro
  errore o chiamata non valida, altrimenti `ok`.

## Configurazione

| Variabile | Uso |
|---|---|
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | LM Studio sull'host |
| `LLM_TIMEOUT_SECONDI` | limite di una chiamata al modello (120) |
| `AGENT_MAX_ITERAZIONI` | chiamate al modello per richiesta (6) → `ITERAZIONI_ESAURITE` |
| `AGENT_SCADENZA_SECONDI` | limite complessivo di una richiesta (240, sotto i 300 s dell'app) → `TEMPO_ESAURITO` |
| `MCP_URL` | server MCP, es. `http://mcp_server:8001/mcp` |
| `AGENT_PORT` | porta HTTP (8002) |

## Test e misure

I test usano un modello finto e il server MCP vero collegato in-process: non servono LM Studio né Qdrant.

```bash
pip install -r agent/requirements-dev.txt
python -m pytest agent/tests mcp_server/tests
```

> Su alcuni PC Windows con criteri di controllo delle applicazioni la libreria `ormsgpack` (usata da
> LangGraph) viene bloccata: in quel caso eseguire i test in un container `python:3.12-slim`.

Misura dei tempi reali con LM Studio acceso (una chiamata singola e il caso Bianchi):

```bash
LLM_BASE_URL=http://localhost:1234/v1 LLM_MODEL=qwen2.5-7b-instruct python -m agent.strumenti_dev.misura_tempi
```

## Docker

Il [`Dockerfile`](Dockerfile) (Python 3.12, contesto = radice della repo) installa
[`requirements.txt`](requirements.txt), gira come utente senza privilegi, espone la porta 8002 e ha un
`HEALTHCHECK` su `GET /health`.

```bash
docker compose up --build agent      # parte anche mcp_server
curl http://localhost:8002/health    # {"stato":"ok"}
```

## Casi di prova

[`casi_di_prova/esegui_casi.py`](casi_di_prova/esegui_casi.py) esegue i 7 casi della traccia (§6.2) contro
l'agente in funzione e salva in [`casi_di_prova/risultati/`](casi_di_prova/risultati/) un report Markdown e
uno CSV: richiesta, strumenti con argomenti ed esito, risposta, fonti, durata ed esito. Solo libreria
standard.

```bash
# 1. registro a una data nota (da annotare nel rapporto di valutazione)
docker compose exec mcp_server python data/registro/genera_registro.py --data-riferimento 2026-12-14
# 2. casi di prova
python agent/casi_di_prova/esegui_casi.py --url http://localhost:8002 --data-riferimento 2026-12-14 --modello qwen2.5-7b-instruct
```

| # | Tipologia | Domanda | Controlli automatici principali |
|---|---|---|---|
| 1 | Documenti | Obblighi del datore di lavoro sulla formazione (art. 37) | `cerca_normativa` ok, fonte art. 37 |
| 2 | Dati | La formazione di Anna Verdi è ancora valida? | `registro_formazione("…Verdi")`, `calcola_scadenza` |
| 3 | Combinato | Bianchi e il carrello elevatore (B3-1) | registro → scadenza → normativa, fonte art. 73 |
| 4 | Senza evidenze | Accordo Stato-Regioni 2025 | `cerca_normativa`, dichiara l'assenza |
| 5 | Errore dello strumento | Il dipendente Neri | `registro_formazione` con esito errore, nessun calcolo |
| 6 | Ambigua | Il signor Rossi… poi "Paolo" | chiede quale Rossi; al seguito usa Paolo |
| 7 | Fuori ambito | Ricetta della carbonara | nessuno strumento, nessuna fonte |

Esito: ✅ controlli superati, ⚠️ falliti solo controlli sul testo (da rivedere a mano), ❌ fallito un
controllo essenziale (errore, strumento sbagliato, fonte mancante). In ogni caso si controllano anche
l'assenza di errori, che l'avvertenza non si ripeta nel testo e la durata entro 240 s.

## Stato

- [x] ciclo reale con LM Studio + MCP (LangGraph)
- [x] gestione errori: modello o MCP non disponibili, iterazioni e tempo esauriti, errore interno
- [x] controllo delle citazioni e fonti
- [x] `POST /chat` e `GET /health`
- [ ] misura dei tempi con LM Studio
- [x] Dockerfile reale con healthcheck
- [x] script dei 7 casi di prova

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
| [`citazioni.py`](citazioni.py) | controllo nel codice di articoli, commi e allegati citati; costruzione di `fonti`; avvertenza |
| [`strumenti.py`](strumenti.py) | client MCP, regola del campo `esito`, risultati compattati per il modello |
| [`modello.py`](modello.py) | chiamata a LM Studio (API OpenAI), errori → `MODELLO_NON_DISPONIBILE` |
| [`config.py`](config.py) | configurazione da variabili d'ambiente |

Regole controllate **nel codice**, non solo chieste al modello:

- **citazioni:** ogni "art. N", "comma M", "Allegato X" della risposta deve comparire nei passaggi di
  `cerca_normativa` di questa richiesta. Se no, si chiede **una** correzione al modello (solo se restano
  almeno 45 s); altrimenti la risposta riceve un avviso con i riferimenti non verificati. `fonti` contiene
  solo i passaggi effettivamente citati;
- **avvertenza** "non sostituisce la consulenza di un professionista" sempre in fondo alla risposta;
- **date:** il prompt vieta i calcoli a mente; le scadenze arrivano da `calcola_scadenza`;
- **esito** degli strumenti: `vuoto` per `NESSUN_RISULTATO` o lista vuota, `errore` per ogni altro
  errore o chiamata non valida, altrimenti `ok`.

## Configurazione

| Variabile | Uso |
|---|---|
| `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` | LM Studio sull'host |
| `LLM_TIMEOUT_SECONDI` | limite di una chiamata al modello (60) |
| `AGENT_MAX_ITERAZIONI` | chiamate al modello per richiesta (6) → `ITERAZIONI_ESAURITE` |
| `AGENT_SCADENZA_SECONDI` | limite complessivo di una richiesta (150, sotto i 180 s dell'app) → `TEMPO_ESAURITO` |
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

## Stato

- [x] ciclo reale con LM Studio + MCP (LangGraph)
- [x] gestione errori: modello o MCP non disponibili, iterazioni e tempo esauriti, errore interno
- [x] controllo delle citazioni e fonti
- [x] `POST /chat` e `GET /health`
- [ ] misura dei tempi con LM Studio
- [ ] Dockerfile reale

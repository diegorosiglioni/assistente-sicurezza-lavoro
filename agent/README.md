# agent/: Agente

**Proprietaria:** Federica (`federicacanton25`). Servizio Docker: `agent` (porta 8002).

## Responsabilità

- Grafo / ciclo dell'agente: alterna chiamate al modello (LM Studio, API OpenAI) ed esecuzione degli
  strumenti MCP, con condizione di arresto e **numero massimo di iterazioni** (`AGENT_MAX_ITERAZIONI`).
- Istruzioni (system prompt): citazione di articolo e comma solo se presenti nei risultati,
  dichiarazione di assenza di evidenze, richiesta di chiarimento se ambiguo, rifiuto motivato se
  fuori ambito, avvertenza "non sostituisce la consulenza di un professionista".
- API HTTP per l'app: `POST /chat` e `GET /health` ([`docs/contratti.md`](../docs/contratti.md), sezione 3).

## Stato

- [ ] mock di `POST /chat` e `GET /health` (risposta fissa, per sbloccare Gabriele)
- [ ] ciclo reale con LM Studio + MCP
- [ ] gestione errori (modello non disponibile, MCP non disponibile, iterazioni esaurite)
- [ ] Dockerfile reale

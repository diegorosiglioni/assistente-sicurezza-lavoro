# Query reali dell'agente

- **data**: 2026-12-13
- **commit**: e89177c
- **nome**: prompt-attuale
- **etichetta**: reranker
- **punteggio**: voto del reranker (sigmoide)
- **agente**: — (raccolta letta da file)
- **raccolta**: retrieval\valutazione\risultati\2026-12-13-query-reali-prompt-attuale.json
- **modello**: text-embedding-bge-m3
- **versione**: 2026-04-07
- **collezione**: dlgs81_2008
- **punti**: 2322
- **embedding_base_url**: http://127.0.0.1:1234/v1
- **qdrant_url**: http://127.0.0.1:6333
- **rerank_base_url**: http://127.0.0.1:8081/v1
- **candidati**: 50

## Ricerche

| Caso | Domanda | Query dell'agente | Copiata | Filtri | k | Esito | Posizione | Primo | Punteggio max | Utente | Agente | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D01-u | Quali sono gli obblighi del datore di lavoro che non può delegare? | Quali sono gli obblighi del datore di lavoro che non può delegare? | sì | — | 3 | ok | 1 | art17_c1_a | 1.00 | 1 | 1 |  |
| D02-u | Cosa deve contenere il documento di valutazione dei rischi? | valutazione rischi | no | — | 3 | ok | 12 | art2_c1_q | 1.00 | 1 | 1 |  |
| D03-u | Quando il lavoratore deve usare i DPI? | dispositivi di protezione individuale | no | — | — | ok | — | art74_c1 | 1.00 | 1 | 3 |  |
| D04-u | Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? Quali obblighi di formazione prevede la norma per questa attrezzatura? | carrello | no | — | 3 | ok | — | allV_p14 | 0.54 | 5 | 5 |  |
| D05-u | Bianchi ha la formazione giusta per la sua mansione secondo il decreto? | Bianchi ha la formazione giusta per la sua mansione secondo il decreto? | sì | — | 3 | ok | 2 | art258_c2-bis | 0.05 | 2 | 1 |  |
| D06-u | Quante ore di formazione servono per il carrello elevatore? | carrello elevatore formazione | no | — | — | ok | — | allV_p14 | 0.30 | — | — |  |
| D07-u | Chi deve nominare il medico competente? | nessuna ricerca | — | — | — | — | — | — | — | 2 | 2 |  |
| D08-u | In officina c'è molto rumore, cosa deve fare l'azienda? | rumori | no | — | 3 | ok | 1 | art190_c1_e | 0.60 | 2 | 1 |  |
| D09-u | Chi salda in officina respira i fumi: cosa prevede la legge? | fumi | no | — | 3 | ok | — | allIV_p37 | 0.46 | — | 1 |  |
| D10-u | Gli operai usano smerigliatrici e trapani tutto il giorno, ci sono limiti per le vibrazioni? | vibrazioni | no | — | 3 | ok | 15 | art204_c1 | 0.83 | 2 | 1 |  |
| D11-u | Le macchine dell'officina vanno controllate? Ogni quanto? | nessuna ricerca | — | — | — | — | — | — | — | 1 | 1 |  |
| D12-u | Quanto devono essere alti i locali di un'officina? | altezza locali officina | no | — | — | ok | 1 | allIV_p2 | 0.25 | 1 | 1 |  |

## Riepilogo

### Query dell'agente

- atteso al 1° posto: 3, nei primi 5: 4 (su 12 casi)
- MRR: 0.304

### Forma utente (stessa ricerca)

- atteso al 1° posto: 5, nei primi 5: 10 (su 12 casi)
- MRR: 0.600

### Forma agente (stessa ricerca)

- atteso al 1° posto: 8, nei primi 5: 11 (su 12 casi)
- MRR: 0.753

### Comportamento dell'agente

- casi senza ricerche: 2 (di cui con errore dell'agente: 0)
- casi con errore dell'agente: 0
- ricerche: 10 (in media 0.8 per caso)
- query copiate dalla domanda: 2 su 10
- ricerche non misurate (argomenti non validi): 0
- tempo dell'agente per domanda: medio 47 s, massimo 78 s

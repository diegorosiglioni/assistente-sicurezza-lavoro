# Valutazione della ricerca

- **data**: 2026-12-15
- **commit**: 518bfb6-modificato
- **etichetta**: riscrittura
- **punteggio**: RRF normalizzato (domanda + query riscritte)
- **modello**: text-embedding-bge-m3
- **versione**: 2026-04-07
- **collezione**: dlgs81_2008
- **punti**: 2322
- **embedding_base_url**: http://127.0.0.1:1234/v1
- **qdrant_url**: http://127.0.0.1:6333
- **riscrittura_base_url**: http://127.0.0.1:1234/v1
- **riscrittura_model**: qwen2.5-7b-instruct-1m
- **soglia**: 0.35
- **candidati**: 50

## Casi

| Codice | Tipo | Forma | Posizione | Atteso trovato | Nei primi 5 | Punteggio max | Primo risultato | ms |
|---|---|---|---|---|---|---|---|---|
| D01-u | coperta | utente | 4 | art17_c1_a | sì | 0.74 | art77_c1_a | 5703 |
| D01-a | coperta | agente | 1 | art17_c1_a | sì | 1.00 | art17_c1_a | 4898 |
| D02-u | coperta | utente | 1 | art28_c2_f | sì | 0.81 | art28_c2_f | 5302 |
| D02-a | coperta | agente | 1 | art28_c2_f | sì | 0.80 | art28_c2_f | 5306 |
| D03-u | coperta | utente | 2 | art77_c2_b | sì | 0.82 | art193_c2 | 4815 |
| D03-a | coperta | agente | 11 | art75_c1 | no | 1.00 | art74_c1 | 4771 |
| D04-u | coperta | utente | 1 | art73_c4 | sì | 0.82 | art73_c4 | 6201 |
| D04-a | coperta | agente | 3 | art73_c4 | sì | 1.00 | art73_c1_a | 5401 |
| D05-u | coperta | utente | 2 | art37_c4_b | sì | 0.64 | art258_c2-bis | 6108 |
| D05-a | coperta | agente | 1 | art37_c1_b | sì | 1.00 | art37_c1_b | 4433 |
| D06-u | coperta | utente | 30 | art73_c5 | no | 0.98 | allXXI_p1 | 4588 |
| D06-a | coperta | agente | — | — | no | 0.63 | art37_c2_a | 6526 |
| D07-u | coperta | utente | 23 | art18_c1_a | no | 0.95 | art25_c1_a | 4306 |
| D07-a | coperta | agente | 34 | art18_c1_a | no | 0.69 | art38_c1_b | 5817 |
| D08-u | coperta | utente | 1 | art192_c1_e | sì | 0.86 | art192_c1_e | 6408 |
| D08-a | coperta | agente | 1 | art190_c1_e | sì | 0.99 | art190_c1_e | 5254 |
| D09-u | coperta | utente | — | — | no | 0.50 | allIV_p37 | 5764 |
| D09-a | coperta | agente | 1 | art223_c1_e | sì | 0.94 | art223_c1_e | 7871 |
| D10-u | coperta | utente | 3 | art201_c1_a | sì | 0.66 | allXXXV_p2 | 6900 |
| D10-a | coperta | agente | 1 | art201_c1_a | sì | 1.00 | art201_c1_a | 6632 |
| D11-u | coperta | utente | 2 | art71_c11 | sì | 0.94 | art86_c1 | 5742 |
| D11-a | coperta | agente | 2 | art71_c4_a | sì | 0.99 | art64_c1_e | 5516 |
| D12-u | coperta | utente | 2 | allIV_p2 | sì | 0.99 | allIV_p3 | 5735 |
| D12-a | coperta | agente | 2 | allIV_p2 | sì | 0.96 | allIV_p3 | 7134 |
| N01-u | non_coperta | utente | — | — | — | 0.98 | art3_c13 | 4591 |
| N02-u | non_coperta | utente | — | — | — | 0.99 | allIV_p37 | 4172 |
| N03-u | non_coperta | utente | — | — | — | 0.77 | art41_c4-bis | 5845 |
| F01-u | fuori_tema | utente | — | — | — | 0.94 | allXIII_p3 | 4617 |
| F02-u | fuori_tema | utente | — | — | — | 0.96 | art4_c3 | 4266 |
| F03-u | fuori_tema | utente | — | — | — | 0.71 | allIV_p22 | 5762 |
| F04-u | fuori_tema | utente | — | — | — | 0.99 | art45_c3 | 4725 |

## Riepilogo

### Forma utente

- atteso al 1° posto: 3, nei primi 5: 9, nei primi 20: 9, nei primi 50: 11 (su 12)
- MRR: 0.472
- punteggio massimo più basso tra i coperti 0.50, più alto tra non coperti e fuori tema 0.99: nessuna soglia li separa

### Forma agente

- atteso al 1° posto: 6, nei primi 5: 9, nei primi 20: 10, nei primi 50: 11 (su 12)
- MRR: 0.621
- punteggio massimo più basso tra i coperti 0.63, più alto tra non coperti e fuori tema 0.99: nessuna soglia li separa

### Soglia attuale (0.35, sul coseno)

- i punteggi di questa misura non sono coseni (vedi «punteggio» nell'intestazione); la soglia agisce sul coseno, prima del riordino o della fusione

### Tempi

- per ricerca: medio 5520 ms, massimo 7871 ms

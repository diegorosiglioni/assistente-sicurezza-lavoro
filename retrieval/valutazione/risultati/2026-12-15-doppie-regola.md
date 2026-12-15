# Valutazione della ricerca

- **data**: 2026-12-15
- **commit**: 6dd8f40-modificato
- **etichetta**: doppie
- **punteggio**: coseno (una ricerca per parte, scelta a turno)
- **modello**: text-embedding-bge-m3
- **versione**: 2026-04-07
- **collezione**: dlgs81_2008
- **punti**: 2322
- **embedding_base_url**: http://127.0.0.1:1234/v1
- **qdrant_url**: http://127.0.0.1:6333
- **llm_base_url**: http://127.0.0.1:1234/v1
- **llm_model**: qwen2.5-7b-instruct-1m
- **soglia**: 0.35
- **candidati**: 50

## Casi

| Codice | Tipo | Forma | Posizione | Atteso trovato | Nei primi 5 | Punteggio max | Primo risultato | ms |
|---|---|---|---|---|---|---|---|---|
| D01-u | coperta | utente | 2 | art17_c1_a | sì | 0.76 | art64_c1_c | 6932 |
| D01-a | coperta | agente | 1 | art17_c1_a | sì | 0.77 | art17_c1_a | 6563 |
| D02-u | coperta | utente | 1 | art28_c2_a | sì | 0.70 | art28_c2_a | 4433 |
| D02-a | coperta | agente | 1 | art28_c2_a | sì | 0.68 | art28_c2_a | 4596 |
| D03-u | coperta | utente | 1 | art77_c2_d | sì | 0.74 | art77_c2_d | 4389 |
| D03-a | coperta | agente | 17 | art75_c1 | no | 0.64 | art74_c1 | 7058 |
| D04-u | coperta | utente | 8 | art73_c4 | no | 0.64 | allV_p47 | 10570 |
| D04-a | coperta | agente | 2 | art73_c4 | sì | 0.66 | art73_c1_a | 8768 |
| D05-u | coperta | utente | 5 | art37_c2_a | sì | 0.44 | art42_c1 | 7194 |
| D05-a | coperta | agente | 1 | art37_c1_b | sì | 0.73 | art37_c1_b | 7164 |
| D06-u | coperta | utente | — | — | no | 0.59 | allXXI_p4 | 6662 |
| D06-a | coperta | agente | — | — | no | 0.63 | allXXI_p13 | 9137 |
| D07-u | coperta | utente | 37 | art18_c1_a | no | 0.68 | art2_c1_h | 4345 |
| D07-a | coperta | agente | 5 | art18_c1_a | sì | 0.71 | art39_c6 | 6437 |
| D08-u | coperta | utente | 1 | art190_c1_f | sì | 0.56 | art190_c1_f | 4341 |
| D08-a | coperta | agente | 1 | art190_c1_e | sì | 0.73 | art190_c1_e | 6955 |
| D09-u | coperta | utente | — | — | no | 0.54 | allIV_p37 | 7610 |
| D09-a | coperta | agente | 1 | art223_c1_e | sì | 0.60 | art223_c1_e | 7486 |
| D10-u | coperta | utente | 4 | art201_c1_a | sì | 0.56 | allXXXV_p2 | 12205 |
| D10-a | coperta | agente | 1 | art201_c1_a | sì | 0.77 | art201_c1_a | 7418 |
| D11-u | coperta | utente | 4 | art71_c11 | sì | 0.60 | allV_p75 | 7237 |
| D11-a | coperta | agente | 1 | art71_c4_a | sì | 0.73 | art71_c4_a | 8331 |
| D12-u | coperta | utente | 2 | allIV_p2 | sì | 0.63 | allIV_p3 | 4335 |
| D12-a | coperta | agente | 2 | allIV_p2 | sì | 0.75 | allIV_p3 | 4388 |
| N01-u | non_coperta | utente | — | — | — | 0.53 | art254_c5 | 4408 |
| N02-u | non_coperta | utente | — | — | — | 0.58 | allIV_p37 | 4339 |
| N03-u | non_coperta | utente | — | — | — | 0.44 | art37_c2_b-bis | 4478 |
| F01-u | fuori_tema | utente | — | — | — | 0.41 | allXLII_p1 | 4341 |
| F02-u | fuori_tema | utente | — | — | — | 0.33 | allXLVIII_p2 | 4464 |
| F03-u | fuori_tema | utente | — | — | — | 0.41 | allIV_p24 | 4571 |
| F04-u | fuori_tema | utente | — | — | — | 0.39 | art45_c3-bis | 4576 |

## Riepilogo

### Forma utente

- atteso al 1° posto: 3, nei primi 5: 8, nei primi 20: 9, nei primi 50: 10 (su 12)
- MRR: 0.404
- punteggio massimo più basso tra i coperti 0.44, più alto tra non coperti e fuori tema 0.58: nessuna soglia li separa

### Forma agente

- atteso al 1° posto: 7, nei primi 5: 10, nei primi 20: 11, nei primi 50: 11 (su 12)
- MRR: 0.688
- punteggio massimo più basso tra i coperti 0.60, più alto tra non coperti e fuori tema 0.58: una soglia tra 0.58 e 0.60 li separa

### Soglia attuale (0.35)

- casi scartati (punteggio massimo sotto la soglia): coperta 0, non_coperta 0, fuori_tema 1

### Tempi

- per ricerca: medio 6314 ms, massimo 12205 ms

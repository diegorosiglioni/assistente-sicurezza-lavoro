# Copertura delle domande doppie

- **data**: 2026-12-15
- **commit**: 6dd8f40-modificato
- **gruppo**: nuove
- **etichetta**: base
- **punteggio**: coseno
- **modello**: text-embedding-bge-m3
- **versione**: 2026-04-07
- **collezione**: dlgs81_2008
- **punti**: 2322
- **embedding_base_url**: http://127.0.0.1:1234/v1
- **qdrant_url**: http://127.0.0.1:6333
- **candidati**: 50

## Domande doppie

| Codice | Posizioni per parte | Coperta entro 3 | Coperta entro 5 | s |
|---|---|---|---|---|
| P01 | 1, 36 | no | no | 0.6 |
| P02 | 1, 2 | sì | sì | 0.6 |
| P03 | 6, 2 | no | no | 0.6 |
| P04 | 2, 9 | no | no | 0.6 |
| P05 | 15, 31 | no | no | 0.6 |
| P06 | 1, 8 | no | no | 0.6 |
| P07 | 12, 1 | no | no | 0.6 |
| P08 | 1, 20 | no | no | 0.6 |

## Riepilogo

- coperte entro 3: 1 su 8, entro 5: 1 su 8
- secondi per domanda: medio 0.6 s, massimo 0.6 s

## Domande singole nuove

| Codice | Posizione | Nei primi 5 | s |
|---|---|---|---|
| S01 | 1 | sì | 0.7 |
| S02 | 1 | sì | 0.7 |
| S03 | 1 | sì | 0.7 |
| S04 | 2 | sì | 0.6 |
| S05 | 1 | sì | 0.7 |
| S06 | 1 | sì | 0.7 |
| S07 | 2 | sì | 0.8 |
| S08 | 2 | sì | 0.6 |
| S09 | 26 | no | 0.7 |
| S10 | 1 | sì | 0.7 |
| S11 | 1 | sì | 0.7 |
| S12 | 11 | no | 0.7 |
| S13 | 2 | sì | 0.6 |
| S14 | 1 | sì | 0.7 |
| S15 | 1 | sì | 0.7 |

- atteso al 1° posto: 9, nei primi 5: 13, nei primi 50: 15 (su 15)
- MRR: 0.742
- secondi per domanda singola: medio 0.7 s, massimo 0.8 s

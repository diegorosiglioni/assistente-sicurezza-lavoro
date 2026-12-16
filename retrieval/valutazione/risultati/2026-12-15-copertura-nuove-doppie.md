# Copertura delle domande doppie

- **data**: 2026-12-15
- **commit**: 6dd8f40-modificato
- **gruppo**: nuove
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
- **candidati**: 50

## Domande doppie

| Codice | Posizioni per parte | Coperta entro 3 | Coperta entro 5 | s |
|---|---|---|---|---|
| P01 | 1, 2 | sì | sì | 8.3 |
| P02 | 1, 2 | sì | sì | 10.0 |
| P03 | 5, 2 | no | sì | 10.7 |
| P04 | 1, 12 | no | no | 8.9 |
| P05 | 16, 35 | no | no | 7.2 |
| P06 | 1, 4 | no | sì | 8.1 |
| P07 | 1, 2 | sì | sì | 8.8 |
| P08 | 1, 2 | sì | sì | 8.8 |

## Riepilogo

- coperte entro 3: 4 su 8, entro 5: 6 su 8
- secondi per domanda: medio 8.9 s, massimo 10.7 s

## Domande singole nuove

| Codice | Posizione | Nei primi 5 | s |
|---|---|---|---|
| S01 | 1 | sì | 4.2 |
| S02 | 1 | sì | 7.1 |
| S03 | 1 | sì | 6.8 |
| S04 | 2 | sì | 4.4 |
| S05 | 1 | sì | 4.4 |
| S06 | 2 | sì | 7.4 |
| S07 | 2 | sì | 7.4 |
| S08 | 2 | sì | 4.3 |
| S09 | 26 | no | 7.4 |
| S10 | 1 | sì | 4.3 |
| S11 | 1 | sì | 8.5 |
| S12 | 3 | sì | 8.4 |
| S13 | 2 | sì | 6.1 |
| S14 | 1 | sì | 4.2 |
| S15 | 1 | sì | 4.4 |

- atteso al 1° posto: 8, nei primi 5: 14, nei primi 50: 15 (su 15)
- MRR: 0.725
- secondi per domanda singola: medio 6.0 s, massimo 8.5 s

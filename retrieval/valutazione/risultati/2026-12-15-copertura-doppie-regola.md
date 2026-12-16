# Copertura delle domande doppie

- **data**: 2026-12-15
- **commit**: 6dd8f40-modificato
- **gruppo**: vecchie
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
| M01 | 1, 2 | sì | sì | 8.5 |
| M02 | 1, 2 | sì | sì | 9.4 |
| M03 | 1, 2 | sì | sì | 9.6 |
| M04 | 1, 2, 18 | no | no | 10.6 |
| M05 | 1, 2 | sì | sì | 9.4 |
| M06 | —, 2 | no | no | 9.5 |
| M07 | 4, 2 | no | sì | 8.1 |
| M08 | 1, 2 | sì | sì | 11.1 |
| M09 | 1, 8 | no | no | 8.9 |
| M10 | 1, 2 | sì | sì | 8.8 |
| M11 | 1, — | no | no | 8.9 |
| M12 | 1, 37 | no | no | 7.9 |

## Riepilogo

- coperte entro 3: 6 su 12, entro 5: 7 su 12
- secondi per domanda: medio 9.2 s, massimo 11.1 s

# Copertura delle domande doppie

- **data**: 2026-12-15
- **commit**: 45f6c34-modificato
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
| M01 | 1, 2 | sì | sì | 8.6 |
| M02 | 1, 2 | sì | sì | 9.3 |
| M03 | 1, 2 | sì | sì | 9.5 |
| M04 | 1, 2, 18 | no | no | 10.6 |
| M05 | 1, 2 | sì | sì | 9.2 |
| M06 | —, 2 | no | no | 9.4 |
| M07 | 4, 2 | no | sì | 8.0 |
| M08 | 1, 2 | sì | sì | 10.9 |
| M09 | 1, 8 | no | no | 9.1 |
| M10 | 1, 2 | sì | sì | 8.7 |
| M11 | 1, — | no | no | 8.8 |
| M12 | 1, 37 | no | no | 7.8 |

## Riepilogo

- coperte entro 3: 6 su 12, entro 5: 7 su 12
- secondi per domanda: medio 9.2 s, massimo 10.9 s

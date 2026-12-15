# Copertura delle domande doppie

- **data**: 2026-12-15
- **commit**: 45f6c34-modificato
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
| M01 | 1, — | no | no | 0.6 |
| M02 | 1, — | no | no | 0.7 |
| M03 | 1, 18 | no | no | 0.7 |
| M04 | 5, 4, 2 | no | sì | 0.7 |
| M05 | 1, 4 | no | sì | 0.7 |
| M06 | —, 6 | no | no | 0.7 |
| M07 | 1, 2 | sì | sì | 0.6 |
| M08 | 1, 6 | no | no | 0.7 |
| M09 | 1, 4 | no | sì | 0.7 |
| M10 | 3, 21 | no | no | 0.7 |
| M11 | 1, — | no | no | 0.7 |
| M12 | 1, 10 | no | no | 0.7 |

## Riepilogo

- coperte entro 3: 1 su 12, entro 5: 4 su 12
- secondi per domanda: medio 0.7 s, massimo 0.7 s

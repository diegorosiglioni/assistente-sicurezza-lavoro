# data/registro/: Registro della formazione (dati fittizi)

**Proprietaria:** Federica.

`genera_registro.py` crea il registro SQLite letto dallo strumento `registro_formazione`
(`mcp_server/registro.py`). Solo libreria standard: non serve installare nulla.

```bash
python data/registro/genera_registro.py --db data/registro/registro.sqlite
python data/registro/genera_registro.py --db data/registro/registro.sqlite --data-riferimento 2026-12-14
```

- Il percorso si prende da `--db` oppure da `REGISTRO_DB_PATH`. Il file viene **sempre ricreato**,
  tranne con `--se-assente`: se il registro esiste ed è leggibile non viene toccato (lo usa il container
  `mcp_server` a ogni avvio, così il registro si crea al primo avvio e resta uguale ai riavvii).
- Le date dei corsi sono **relative** alla data di riferimento (predefinita: oggi): i casi "in regola",
  "in scadenza" e "scaduto" restano tali qualunque sia il giorno di generazione. Per i casi di prova si
  usa `--data-riferimento` e si annota la data nel rapporto di valutazione.
- Il database **non** è versionato (`*.sqlite` è in `.gitignore`).

## Struttura

| Tabella | Colonne |
|---|---|
| `dipendenti` | `id` (es. `D007`), `nome`, `cognome`, `mansione` |
| `attrezzature` | `dipendente_id`, `attrezzatura` |
| `corsi` | `dipendente_id`, `tipo`, `data_svolgimento` (AAAA-MM-GG), `validita_anni` (`NULL` = nessuna scadenza) |

## Contenuto: 16 dipendenti

Stati calcolati con `calcola_scadenza` alla data di riferimento (in scadenza = entro 60 giorni, estremi
compresi). La formazione generale non ha scadenza e non è riportata.

| ID | Dipendente | Mansione | Corsi con scadenza | Caso di prova |
|---|---|---|---|---|
| D001 | Giulia Ferrari | Impiegata amministrativa | specifica basso valido; primo soccorso **in scadenza** | |
| D002 | Luca Rossi | Manutentore | specifica alto valido; PLE valido (**tutto in regola**) | nome ambiguo |
| D003 | Paolo Rossi | Saldatore | specifica alto **in scadenza**; antincendio valido | nome ambiguo |
| D004 | Anna Verdi | Addetta al montaggio | specifica alto **scaduto**; primo soccorso valido | quesito sui dati |
| D005 | Marco Colombo | Tornitore | specifica alto valido | |
| D006 | Sara Ricci | Capo reparto produzione | specifica alto valido; preposto **scaduto** | |
| D007 | Mario Bianchi | Magazziniere | specifica medio valido; carrello elevatore **scaduto** | quesito combinato |
| D008 | Francesca Romano | Addetta alla verniciatura | specifica alto valido | |
| D009 | Giorgio Galli | Autista gruista | specifica alto valido; gru per autocarro valido; usa il carrello elevatore **senza corso** | |
| D010 | Elena Conti | Impiegata tecnica e RLS | specifica basso valido; RLS **in scadenza** | |
| D011 | Davide Marino | Operaio di produzione | solo formazione generale (neoassunto) | |
| D012 | Chiara Greco | Responsabile di produzione | dirigente valido; antincendio **in scadenza** (bordo: 60 giorni) | |
| D013 | Stefano Bruno | Operatore macchine CNC | specifica alto valido (bordo: 61 giorni); primo soccorso **scaduto** | |
| D014 | Valentina Costa | Addetta al magazzino | specifica medio valido; carrello elevatore valido | |
| D015 | Alessandro Fontana | Saldatore | specifica alto **scaduto** (da 5 giorni); antincendio **in scadenza** (scade oggi) | |
| D016 | Roberta Moretti | Impiegata ufficio acquisti | specifica basso valido | |

Vincoli per le domande di prova: due **Rossi** (nome ambiguo), un solo **Bianchi** e un solo **Mario**,
nessun **Neri** (dipendente inesistente).

Validità usate (valori tipici, solo per il prototipo): specifica, carrello elevatore, PLE, gru,
dirigente e antincendio 5 anni; primo soccorso 3; preposto 2; RLS 1.

# Design breve: commi "incollati" nel parser (`retrieval/ingest/parse.py`)

Data: 2026-12-08. Autore: Diego (con Claude). Stato: **approvato** da Diego il 2026-12-08 (eseguito: compiti 1–3 e revisione finale).
Correzione del compito 3, sul branch `retrieval/parsing-normattiva` (PR #3, non ancora revisionata).

## Perché

Preparando il chunking (compito 4) è emerso che in 4 articoli l'XML di Normattiva **non separa alcuni commi**:
stanno dentro il comma precedente (o dentro una sua lettera). Il parser li riproduce fedelmente, quindi
l'assistente citerebbe il comma sbagliato (es. "art. 29, comma 4" per un testo del comma 7). L'art. 29
(valutazione dei rischi) è tra i più citati.

Verifica sul sito (2026-12-08, pagine HTML degli artt. 18, 29, 99, 211): Normattiva ha la **stessa struttura**
(un solo blocco "comma"), ma ogni comma comincia con il suo numero. Sono commi veri.

| Articolo | Dove sono incollati | Commi da separare |
|---|---|---|
| 18 | testo del comma 3 | 3.1, 3.2, 3.3 (numerati così nella legge) |
| 29 | testo del comma 4 (le lettere a–c sono del comma 7) | 5, 6, 6-bis, 6-ter, 6-quater, 7 |
| 99 | testo della **lettera c)** del comma 1 | 1.1 |
| 211 | comma unico senza numero | 2, 3 (il primo diventa "1") |

Ricerca larga su tutti i commi e le lettere (marcatore "N." con N vicino al comma corrente e non già
presente): solo questi 4 articoli più 2 falsi positivi, **lasciati**: art. 139 ("punto 2.2.2." dell'Allegato
XVIII) e art. 300 (cita tra virgolette i commi di un'altra legge).

## Obiettivi, non obiettivi, anti-obiettivi

- **Obiettivo**: i 12 commi diventano commi separati, nell'ordine del decreto, con il numero giusto.
  Commi totali: 1.102 → **1.114**. Nessun comma resta con `numero=None`.
- **Non obiettivo**: trovare da soli casi nuovi in futuro (un nuovo testo vigente va ricontrollato a mano).
- **Anti-obiettivi**: perdere testo in silenzio; separare testo che non è un comma (falsi positivi).

## Approcci

| | Approccio | Perché sì / perché no |
|---|---|---|
| **A** ✅ (scelto da Diego) | **Elenco fisso dei casi noti** nel parser, come `solo_immagini` | Preciso, verificato sul sito, spiegabile; nessun falso positivo. Va aggiornato a mano se cambia il testo vigente. |
| B | Regola automatica "numero seguito da punto" | Falsi positivi certi (art. 300, art. 139, "n. 196."). |
| C | Correggere in `chunk.py` | Il parser è la fonte della struttura: il dato sbagliato resterebbe in `Decreto`. |

## Come funziona

- Costante `COMMI_INCOLLATI: dict[tuple[str, str | None], list[str]]`: chiave (articolo, comma che li contiene),
  valore = numeri dei commi da staccare, in ordine. Es. `("29", "4"): ["5", "6", "6-bis", "6-ter", "6-quater", "7"]`.
- Dopo aver letto un articolo, una funzione cerca ogni marcatore (`"5."`, `"6-bis."`, `"3.1."`...) nel testo del
  comma; se non c'è, nel testo della **sua ultima lettera** (caso art. 99).
  - Ogni marcatore deve comparire **esattamente una volta**, in ordine, all'inizio di una frase (preceduto da
    spazio, seguito da spazio facoltativo e da una lettera). Altrimenti il comma resta com'è e si aggiunge un
    **avviso** (nessuna perdita silenziosa).
  - Pezzo prima del primo marcatore → resta il comma originale. Ogni pezzo successivo → nuovo `Comma` con quel
    numero, inserito subito dopo, nell'ordine.
  - Marcatori nel testo del comma: le **lettere passano all'ultimo** nuovo comma (art. 29 → comma 7).
    Marcatori nell'ultima lettera: la lettera tiene il pezzo iniziale, i nuovi commi non hanno lettere (art. 99).
  - Comma originale senza numero (art. 211): se viene diviso, il primo pezzo prende numero **"1"** (deciso da
    Diego: un comma senza numero seguito da "2." è il comma 1).
- I rinvii a nota tra parentesi singole (es. `(15)` prima di "6.") restano in fondo al comma precedente: sono il
  "minore rimasto" già noto, da trattare nel suo branch.

## Test

- Unitari su commi finti: divisione nel testo, nell'ultima lettera, lettere spostate, comma senza numero,
  marcatore mancante o doppio → avviso e comma invariato.
- Sul file vero, con valori presi da Normattiva (non dal parser): elenco dei commi degli artt. 18, 29, 99, 211;
  le lettere dell'art. 29 sotto il comma 7; inizio del testo di alcuni commi nuovi; 1.114 commi in totale;
  artt. 139 e 300 invariati.
- Aggiornare i test esistenti che contano 1.102 commi o si aspettano il comma `None` dell'art. 211.

## Documenti da aggiornare

Errata nel design del parser, `retrieval/README.md` (numeri), `HANDOFF.md`. La correzione entra nella PR #3.

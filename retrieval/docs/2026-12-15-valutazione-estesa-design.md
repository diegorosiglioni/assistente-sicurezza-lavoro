# Valutazione estesa: 30 domande nuove con l'agente vero (design corto)

Data: 2026-12-15. Approvato da Diego in chat. Piano: `2026-12-15-valutazione-estesa-piano.md`.

## Perché

Con 12 casi un caso vale ~0,08 di MRR: le differenze (per esempio base contro reranker sull'agente vero, +0,053)
sono dentro il rumore. Diego vuole una misura più precisa e vuole distinguere **dove** si perde l'articolo giusto:

1. l'agente non cerca, o chiede troppi pochi risultati (Federica);
2. la ricerca non lo trova (Diego);
3. l'agente lo riceve ma cita altro (Federica).

## Cosa si fa

- **30 domande nuove** in forma utente (`E01-u` … `E30-u`), scelte da Claude e approvate da Diego il 15/12, tutte con
  risposta nel decreto, nessuna sugli argomenti dei 12 casi vecchi, 4 combinate con un dipendente del registro.
  Gli **attesi** si fissano leggendo il testo dei frammenti, **prima** di qualunque ricerca, e Diego li vede prima
  della misura. Stesse regole fisse dei 31 casi (`casi.py`): domande e attesi non si ritoccano dopo i risultati.
- Ogni domanda passa per **l'agente vero** (PR #13, `788f1c0`, worktree `../prova-agente`), conversazione nuova.
- Per ogni domanda tre misure, **base e reranker**:
  - l'agente ha cercato? con che query e che `k`? l'atteso era entro il `k`?
  - la ricerca sulle query dell'agente (posizione tra 50 candidati);
  - la **ricerca forzata** sulla domanda dell'utente, anche quando l'agente non ha cercato;
  - in più: le `fonti` della risposta contengono l'atteso? (sì / parziale / no).
- Una tabella "**dove si ferma ogni domanda**" con i totali, nel file dei risultati.

## Approcci considerati

- **Estendere `query_reali.py`** (scelto): misura già le query dell'agente e la domanda dell'utente per ogni caso,
  anche senza ricerche; mancano solo il gruppo di casi, le `fonti` e la tabella per passo.
- Script usa e getta nello scratchpad (come la notte del 14–15/12): più veloce, ma i numeri non sarebbero
  riproducibili né versionati, e finiscono nel §8 della valutazione.
- Estendere anche `valuta.py`: inutile, la ricerca forzata la fa già `query_reali` (colonna "Utente").

## Scelte di Claude (correggibili)

- Gruppo separato `CASI_ESTESI` in `casi.py`: i 31 casi e i loro numeri restano confrontabili con le misure passate.
- Opzione `--casi fissi|estesi` in `query_reali` (predefinito `fissi`: il comando di prima non cambia).
- `ATTESA_AGENTE` a 300 s (l'agente si ferma a 240 s: problema 3 del documento §8).
- "Entro il k" contato sul `k` della chiamata (5 se assente), senza soglia: la soglia 0,35 finora ha scartato solo
  F02 (calcio); lo si scrive nel file.
- Citazione: una fonte `art. N, comma C, lettera L)` diventa l'id `artN_cC_L`, `Allegato X` diventa `allX`.
  "sì" se l'id è un atteso secondo la regola del prefisso; per gli allegati `allX` vale "sì" se un atteso è un
  passaggio di quell'allegato (il contratto cita gli allegati per intero); "parziale" se la fonte è l'articolo o il
  comma che contiene un atteso; altrimenti "no".

## Fuori perimetro

Nessuna modifica all'agente, al contratto, al Compose. Niente casi non coperti o fuori tema (la soglia è già decisa).

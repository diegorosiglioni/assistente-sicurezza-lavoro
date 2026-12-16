# Domande doppie in `cerca_normativa`: una ricerca per parte — design breve

Data: 2026-12-15. Approvato da Diego in chat: approccio "il modello giudica ogni domanda, va bene"; criterio di
misura "va bene il criterio, procedi".

## Perché

Prova osservativa del 15/12 (`valutazione-ricerca.md` §8.4): con una domanda che ne contiene due ("Ogni quanto va
fatta la visita periodica e chi nomina il medico competente?") una sola ricerca porta tra i primi 5 gli articoli di
**tutte e due** le parti in **1 caso su 3**: una parte prende i posti dell'altra. Le metà cercate da sole trovano
l'articolo giusto in alto.

L'agente di Federica (codice congelato) passa a `cerca_normativa` la domanda intera dell'utente, di solito con
**k=3**. Il posto in cui intervenire è quindi dentro `cerca_normativa`.

## Obiettivi, non obiettivi, anti-obiettivi

- **Obiettivo**: quando la domanda è doppia, i k risultati contengono passaggi di **ogni** parte. Accesa nella demo
  se la misura passa il criterio (sotto).
- **Non obiettivi**: le domande doppie su cui l'agente non chiama `cerca_normativa` (2 su 3 nella prova: è codice
  dell'agente); più di k risultati (vedi "k"); toccare `agent/`, `mcp_server/`, il Compose, `.env.example` o il
  contratto; combinarla con reranker o riscrittura (spenti, combinazione non misurata).
- **Anti-obiettivi**: un errore verso l'agente per colpa del modello (si ripiega sempre sulla ricerca di oggi);
  domande singole che peggiorano; un `punteggio` che non è più un coseno (com'era con la RRF della riscrittura).

## Approcci considerati

| Approccio | Pro | Contro |
|---|---|---|
| **A. Il modello giudica ogni domanda** (scelto) | un solo percorso, semplice da spiegare; il modello sa completare una parte che dipende dalla prima ("Ogni quanto?" → "Ogni quanto va fatta la visita medica periodica?") | una chiamata al modello (qualche secondo) su ogni ricerca, anche sulle domande singole |
| B. Filtro a regole, poi il modello solo sulle domande sospette | domande singole veloci come oggi | una domanda doppia scritta in modo insolito sfugge al filtro; due meccanismi da spiegare |
| C. Solo regole (taglio su "?" ed "e chi / e quali...") | veloce, nessun modello | nei nostri casi la seconda parte dipende dalla prima: darebbe mezze domande (§8.4) |

Scelto **A** (Diego, 2026-12-15). B resta possibile dopo, come filtro davanti, se il tempo pesa troppo.

## Come funziona

1. **Divisione** (modulo nuovo `retrieval/divisione.py`, funzione `dividi(domanda) -> list[str]`). Una chiamata a
   LM Studio, compatibile OpenAI come `riscrittura.py`: `POST {LLM_BASE_URL}/chat/completions`, modello
   `LLM_MODEL`, `temperature` 0, **`max_tokens` piccolo** (circa 150: due domande brevi), **timeout breve** (circa
   20 s), `response_format` con schema JSON `{"doppia": bool, "parti": [string]}`. Il prompt chiede: se la domanda
   contiene più domande distinte, scriverle come domande **complete e autonome** (la seconda non deve dipendere
   dalla prima); altrimenti `doppia: false`. Nessun esempio preso dai casi di prova.
2. **Pulizia delle parti** (come `_pulisci` della riscrittura): solo stringhe non vuote, spazi tolti, al massimo
   200 caratteri, senza doppioni (confronto senza maiuscole e spazi ripetuti), **al massimo 3 parti**. Se dopo la
   pulizia restano meno di 2 parti la domanda si tratta come singola.
3. **Ricerca**. Domanda singola, o qualunque guasto della divisione (modello spento, HTTP, JSON non valido,
   timeout, variabile mancante): **la ricerca di oggi** con la domanda intera, con un avviso nel log in caso di
   guasto. Domanda doppia: una ricerca per **parte** (non per la domanda intera), `k` candidati per lista, gli stessi
   filtri per tutte, con `_cerca_piu` (un solo embedding per tutte le parti).
4. **Soglia** sul coseno di ogni lista, come oggi. Se tutte le liste sono vuote: `NESSUN_RISULTATO` come oggi.
5. **Scelta a turno** dei k risultati: il 1° della prima parte, il 1° della seconda, (il 1° della terza), poi il 2°
   della prima, e così via; un frammento già preso si salta, una lista finita si salta. Con k=3 e 2 parti: 2 posti
   alla prima e 1 alla seconda; con k=5: 3 e 2.
6. **Ordine finale per `punteggio` decrescente** (ordinamento stabile). `punteggio` resta il coseno: il contratto §1
   ("similarità 0..1, risultati ordinati dal più alto") non cambia.

**Quando è accesa.** Se `LLM_BASE_URL` e `LLM_MODEL` sono impostate e non vuote: nei container ci sono già, perché
`mcp_server` legge tutto `.env` (`env_file: .env`); nessuna variabile nuova nel Compose. Un interruttore facoltativo
`RETRIEVAL_DIVIDI_DOMANDE=0` la spegne (assente = accesa), per spegnerla nella demo senza cambiare codice.
`retrieval/tests/conftest.py` deve azzerare anche `LLM_BASE_URL`, `LLM_MODEL` e l'interruttore, così i test non
chiamano mai LM Studio. Con reranker o riscrittura accesi la divisione non si usa.

**k.** Al massimo k risultati, come dice il contratto ("numero di risultati"). Restituire k per parte (6 con k=3)
cambierebbe il contratto e costerebbe all'agente 10–40 s di lettura in più sul 7B su CPU (≈600 token a 15–72
token/s) in un contesto di 8192 token. Se la misura mostra che 1 posto per parte non basta, è la prima proposta da
fare a Federica.

## Misura e criterio (fissato PRIMA della misura)

- **12 domande doppie nuove**, scritte prima di qualunque misura e mai ritoccate dopo (stesse regole di `casi.py`),
  ognuna con gli **attesi per parte** verificati leggendo il testo dei frammenti. Varietà voluta: parti
  indipendenti, seconda parte che dipende dalla prima ("Ogni quanto?"), domande con "e chi / e quali" in una sola
  frase.
- **Copertura** = ogni parte ha almeno un atteso **tra i primi 3** (il k dell'agente). Si riporta anche tra i primi 5.
- **Criterio per tenerla accesa**, tutti e tre:
  1. copertura sulle 12 doppie: **almeno +2** rispetto alla ricerca di oggi;
  2. domande singole (casi fissi in forma utente e in forma agente, 30 estese in forma utente): su **ogni** misura al
     massimo **1 caso in meno** nei primi 5 e MRR non peggiore del valore di un caso (≈0,08 su 12, ≈0,033 su 30);
  3. tempo medio per ricerca **al massimo ~10 s in più**.
- Se non passa: il codice non si accende nella demo (si decide allora se unirlo spento o lasciarlo sul branch) e la
  misura va in `valutazione-ricerca.md` come per la riscrittura.
- Si conta anche quante domande singole il modello giudica doppie (informazione, non criterio).

## Rischi da guardare nella misura

- **Domanda con la precedente**: l'agente, se l'ultima domanda ha meno di 4 parole, passa la precedente più l'ultima
  (`agent/domande.py`, `testo_domanda`). Il modello potrebbe giudicarla doppia e dare metà dei posti alla domanda
  vecchia.
- **Il 7B che deraglia** (§8.3.2): limitato da `max_tokens` e dal timeout breve, con ripiego sulla ricerca di oggi.
- **Domanda singola giudicata doppia**: i posti si dividono tra due "parti" della stessa domanda; la misura sulle
  domande singole lo mostra.

## Lasciato a chi costruisce

- Se estrarre la chiamata HTTP comune con `riscrittura.py` o tenere un modulo autonomo (preferito: autonomo, se la
  duplicazione resta piccola e leggibile).
- Testo esatto del prompt (vincoli sopra) e valori esatti di `max_tokens` e timeout.
- Come la valutazione misura la divisione: etichetta nuova in `valuta.py` per i casi fissi; per le 30 estese e le 12
  doppie lo strumento più semplice che riusa il codice esistente (`query_reali --da-file`, script nuovo per la
  copertura).

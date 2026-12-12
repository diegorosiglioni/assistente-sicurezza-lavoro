# Design: misura delle query reali dell'agente

Data: 2026-12-12 (trentunesima sessione). Design breve, approvato da Diego in chat.

## Perché

La raccomandazione "reranker spento per l'agente" si regge su un'ipotesi: che l'agente passi a
`cerca_normativa` una query riformulata con il lessico del decreto (la "forma agente" dei casi). Nessuno lo
garantisce: la query la scrive il modello liberamente (prompt e descrizione del parametro non dicono come). Se
arrivasse la domanda dell'utente così com'è, la ricerca senza reranker va peggio (forma utente: 8 casi su 12
nei primi 5, contro 10 con il reranker). Serve **misurare le query vere**, invece di supporle.

## Obiettivi

- Sapere quale query (e quali filtri) l'agente vero passa a `cerca_normativa` per le 12 domande coperte in
  forma utente, e se è una copia della domanda.
- Misurare per quelle query la posizione dell'atteso con la stessa ricerca della valutazione (50 candidati,
  soglia 0), confrontata con le forme utente e agente misurate nella stessa esecuzione.
- Poter rifare la misura dopo una modifica del prompt di Federica (prima/dopo), e sulle stesse query con il
  reranker, senza richiamare l'agente.

Non obiettivi: misurare le risposte dell'agente (lo fa lo script dei casi di Federica); cambiare `casi.py`
(regola 1: le domande non si ritoccano); toccare `search.py`.

Anti-obiettivo: sovrascrivere o mescolare misure (regola 4: un file per misura, mai sovrascritto).

## Approcci (scelto A)

| | Approccio | Pro | Contro |
|---|---|---|---|
| **A** | Script che fa le domande all'agente vero (`POST /chat`) e legge gli `argomenti` di `strumenti` | Nostri casi con gli attesi; nessuna modifica al servizio | Serve l'agente acceso |
| B | Log delle query in `search.py`, letti dai log Docker | Cattura anche l'uso dall'interfaccia | Tocca il codice vero; niente attesi; parsing dei log |
| C | Report dei casi di prova di Federica | Già pronto | 7 casi, senza attesi |

## Com'è fatto (deciso con Diego)

File `retrieval/valutazione/query_reali.py`, comando
`python -m retrieval.valutazione.query_reali --nome prompt-attuale [--etichetta base|reranker] [--agente URL] [--da-file JSON]`.

1. **Raccolta** (salvo `--da-file`): per ogni caso coperto in forma utente, una conversazione nuova a
   `POST {agente}/chat` (contratto §3) con il solo messaggio dell'utente. Dalla risposta si prendono, in
   ordine, gli `argomenti` delle chiamate a `cerca_normativa` (`query`, `titolo`, `allegato`, `k`). Tutto
   salvato così com'è in `risultati/AAAA-MM-GG-query-reali-<nome>.json`.
2. **Misura**: per ogni query raccolta, la ricerca scelta da `--etichetta` (le stesse `ricerca_base` /
   `ricerca_reranker` di `valuta.py`, 50 candidati, niente soglia), con i filtri scelti dall'agente. Nella
   stessa esecuzione si misurano anche le forme utente e agente del caso, per il confronto.
3. **Risultato**: `risultati/AAAA-MM-GG-query-reali-<nome>-<etichetta>.md` con una riga per ricerca
   dell'agente (caso, domanda, query reale, copiata sì/no, filtri, posizione, primo, punteggio max, posizione
   forma utente e forma agente) e un riepilogo (casi con l'atteso al 1°, nei primi 5, MRR sulla migliore
   posizione per caso; casi in cui l'agente non ha cercato; query copiate).

## Scelte di Claude (correggibili)

- Indirizzo predefinito dell'agente `http://127.0.0.1:8002` (dall'host, IPv4), attesa massima 180 s per
  domanda (come l'app: l'agente si ferma da solo a 150 s con `TEMPO_ESAURITO`).
- Un errore dell'agente (HTTP, rete, campo `errore` non nullo) **non ferma** la raccolta: si registra nel JSON
  e il caso compare nel risultato come "errore agente". Raccogliere costa minuti, perderli per un caso no.
  Un errore della **ricerca** invece ferma tutto (come `valuta.py`: niente misure a metà).
- "Copiata" = query uguale alla domanda ignorando maiuscole, spazi agli estremi e punteggiatura finale.
- Se l'agente cerca più volte per un caso, una riga per ricerca; il riepilogo usa la posizione migliore.
- Controlli prima di partire: i file di uscita non devono esistere (regola 4); servizi controllati con
  `controlla_servizi` di `valuta.py`.
- `httpx` (già dipendenza del retrieval) per le chiamate; l'agente è un parametro (funzione) così i test usano
  un agente finto.

## Limiti

- Il modello non risponde sempre uguale: una passata è un campione, non una certezza.
- L'agente usa la soglia (0,35) e `k`: un atteso in posizione ≤ k con coseno sotto soglia non gli arriverebbe;
  la tabella riporta il punteggio massimo per vederlo.
- Solo le domande a un turno (forma utente dei casi): le domande di seguito ("e per questa attrezzatura?")
  non sono coperte.

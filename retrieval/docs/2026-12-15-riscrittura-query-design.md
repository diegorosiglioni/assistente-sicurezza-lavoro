# Riscrittura della query in `cerca_normativa` (esperimento) — design breve

Data: 2026-12-15. Approvato da Diego in chat ("sì, fallo come esperimento spento per predefinito").
Fonte della tecnica: lezione 8, slide 10, 11, 14 e 25 (`retrieval/lezioni/LLM_Lez_8.md`).

## Perché

Nelle misure molte domande non trovano il frammento giusto perché **la domanda usa parole diverse dal decreto**:
D09 "chi salda respira i fumi" contro "agenti chimici pericolosi" (oltre il 50° posto), E05-u "cosa rischia" contro
"è punito con" e E17-u (marcatura CE), entrambi fuori dai 50 candidati (`valutazione-ricerca.md` §3.1, §8.1.1). Il
reranker non li può recuperare: riordina solo i candidati che il coseno ha già trovato.

La "forma agente" del §3.1, cioè le stesse domande riscritte a mano con il lessico del decreto, ha portato l'atteso nei
primi 5 da 8 a 10 casi su 12 e l'MRR da 0,448 a 0,688. È un limite alto: quelle frasi le abbiamo scritte noi che
conoscevamo il decreto. Ha anche peggiorato D03 (dal 1° al 17° posto).

L'agente di Federica oggi passa a `cerca_normativa` la domanda dell'utente così com'è (`agent/grafo.py:262`): una
riscrittura fatta nell'agente verrebbe sostituita. Il posto giusto è dentro `cerca_normativa`.

## Obiettivi, non obiettivi, anti-obiettivi

- **Obiettivo**: misurare se una riscrittura con un LLM recupera i casi persi per le parole diverse, senza perdere
  quelli che oggi si trovano, e decidere se accenderla con lo stesso criterio del reranker.
- **Non obiettivi**: cambiare il contratto (nessun campo nuovo nel risultato), toccare `agent/`, `mcp_server/`,
  `.env.example`, il Compose; misurare la combinazione con il reranker (deciso spento il 15/12); la scomposizione delle
  domande composte come caso a parte (il modello può già dare più query).
- **Anti-obiettivi**: un errore verso l'agente per colpa del modello di riscrittura; un cambiamento nel comportamento
  di oggi quando la riscrittura è spenta; una misura falsata da ripieghi non visti.

## Approcci considerati

| Approccio | Pro | Contro |
|---|---|---|
| **A. Riscrittura dentro `cerca_normativa`, originale + 1–3 query, fusione RRF** (scelto) | vale per ogni chiamata, sta nella cartella di Diego, la domanda originale resta e la RRF limita i danni (D03) | una chiamata all'LLM in più a ricerca |
| B. Riscrittura nel prompt dell'agente | nessun costo in più nel retrieval | l'agente oggi sostituisce la query con la domanda dell'utente; cartella di Federica; il giorno prima della consegna |
| C. Solo query riscritta, senza originale, o fusione a punteggio massimo | più semplice | sola riscritta: rischio di allontanarsi dall'intento (D03 al 17°). Punteggio massimo: vince quasi sempre la domanda originale e la riscrittura non cambia nulla (slide 11) |

Scelto **A** (Diego, 2026-12-15), **spento per predefinito**, come il reranker.

## Come funziona

1. **Accensione**: la riscrittura è attiva solo se sono impostate **entrambe** le variabili `RISCRITTURA_BASE_URL`
   (server compatibile OpenAI, per esempio LM Studio) e `RISCRITTURA_MODEL` (per esempio `qwen2.5-7b-instruct-1m`).
   Lette a ogni chiamata. Non vanno in `.env.example` né nel Compose: nei container resta spenta. *(Scelta di Claude:
   due variabili proprie, come `RERANK_BASE_URL`, così non si dipende dalle variabili dell'agente.)*
2. **Riscrittura** (`retrieval/riscrittura.py`, nuovo): una chiamata `POST {RISCRITTURA_BASE_URL}/chat/completions`
   con un prompt in italiano ("scrivi da 1 a 3 query di ricerca brevi con le parole che userebbe il D.Lgs. 81/2008,
   senza nomi di persone"), `temperature` 0 e `response_format` con lo schema JSON `{"query": [stringhe]}` (slide 14).
   Il codice controlla la risposta: tiene solo stringhe non vuote, toglie i doppioni e quelle uguali alla domanda
   (senza badare a maiuscole e spazi), ne tiene **al massimo 3** e le tronca a 200 caratteri. Timeout 60 s. *(Numeri
   scelti da Claude.)*
3. **Ricerca**: un solo calcolo di embedding per tutte le query (originale + riscritte, `calcola_embedding` accetta
   una lista); per ognuna Qdrant restituisce **50 candidati** (`CANDIDATI_RERANK`), con gli stessi filtri.
4. **Soglia**: 0,35 sul coseno, applicata a **ogni lista prima della fusione**, come oggi. Se nessuna lista ha
   passaggi sopra soglia: `NESSUN_RISULTATO`, con il punteggio massimo tra tutte le liste.
5. **Fusione RRF** (slide 11): `punteggio_RRF(p) = Σ 1 / (60 + posto di p nella lista)`, sulle liste in cui `p`
   compare, senza doppioni (per `id`). Ordine per RRF decrescente; a parità, coseno migliore, poi ordine di prima
   comparsa. Si restituiscono i primi `k`. Il campo **`punteggio` diventa l'RRF normalizzato**: diviso per il massimo
   possibile (1° posto in tutte le liste, `numero_di_liste / 61`), quindi 0..1, 2 decimali. *(Corretto durante il
   piano: il contratto vuole i risultati "ordinati dal più alto" per `punteggio`; con il coseno migliore e l'ordine
   RRF non lo sarebbero. È la stessa scelta del reranker, dove `punteggio` è il voto e non il coseno. L'agente non usa
   il valore del punteggio: lo legge solo il modello.)* Con la riscrittura spenta, o senza query riscritte, il
   `punteggio` resta il coseno di oggi.
6. **Reranker**: se fosse acceso insieme, riordina i candidati fusi (sopra soglia) rispetto alla **domanda
   originale**, poi i primi `k`. Non misurato.
7. **Ripieghi** (slide 14): se il modello di riscrittura non risponde, risponde con un JSON non valido o senza query
   utilizzabili, si cerca con **la sola domanda originale**, cioè la ricerca di oggi, e si scrive un avviso nel log
   (`logging`, modulo `retrieval.search`). Mai un errore verso l'agente per colpa della riscrittura. Le query usate si
   scrivono nel log a livello INFO.

## Misura

- `valuta.py`: nuova etichetta **`riscrittura`** in `RICERCHE` (base + riscrittura + RRF sui 50 candidati, senza
  soglia, come la misura `base`; i punteggi sono RRF, quindi la tabella della soglia non li conta come coseni).
- **Il prompt non contiene esempi presi dai casi di prova** (niente "agenti chimici", "sanzioni"...): altrimenti la
  misura premierebbe un prompt adattato alle domande che conosciamo. *(Scelta di Claude.)* Nella misura **un ripiego ferma tutto** invece di passare in silenzio alla ricerca
  base, come per il reranker (design del reranker §4 C): una riscrittura mancata falserebbe il confronto. *(Scelta di
  Claude.)*
- Misure, stesso giorno e stessa collezione:
  1. `valuta --etichetta base` e `valuta --etichetta riscrittura` sui 31 casi fissi (12 coperti in due forme, non
     coperte, fuori tema);
  2. `query_reali --da-file retrieval/valutazione/risultati/2026-12-15-query-reali-estesi.json --casi estesi
     --etichetta riscrittura`: la ricerca forzata (domanda dell'utente) sulle 30 domande nuove, confrontata con la
     base già misurata. L'agente non serve.
- **Da guardare**: atteso nei primi 5 e al 1° posto, MRR, casi migliorati e peggiorati uno per uno (D03, D04, D09,
  E05-u, E17-u, E18-u, E20-u, E30-u), cosa fanno i non coperti e i fuori tema (la soglia), il tempo in più per ricerca.
- **Criterio** (lo stesso del reranker, §8.2): accesa solo con **almeno 2 casi in più** nei primi 5 e un **MRR più
  alto del valore di un caso** (~0,08 su 12, ~0,033 su 30), su **tutte e due** le misure, e con un tempo accettabile.
  **La decisione è di Diego.** Accenderla davvero vorrebbe dire aggiungere le variabili nel servizio di Federica (PR e
  accordo a parte).

## Cosa resta a chi costruisce

Il testo esatto del prompt, i nomi delle funzioni, la forma dei test (risposte finte di `httpx` come in
`test_rerank.py`, ricerca finta come in `test_search.py`), il README di `retrieval/` (sezione "Riscrittura
(esperimento)") e la sezione nuova in `valutazione-ricerca.md`.

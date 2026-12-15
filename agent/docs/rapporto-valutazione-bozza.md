# Rapporto di valutazione: bozza (parte agente e strumenti)

> **Bozza di Federica**, da proporre al gruppo come contenuto di `docs/rapporto_valutazione.md` (file condiviso:
> non va copiata lì senza l'accordo di Diego e Gabriele, che compilano le loro parti). Segue la struttura del
> modello già in `main`. La sezione §6.3 (interfaccia e avvio) è di Gabriele: qui ci sono solo i dati della prova da zero.

## Configurazione della prova

| Voce | Valore |
|---|---|
| Data della prova | 14/12/2026, prova da zero in un clone nuovo di `agent/integrazione` (registro generato al primo avvio, data di riferimento 2026-12-14); 15/12/2026, nuovo giro dei 7 casi dopo la PR #17 (registro al 2026-12-15) |
| Codice | `agent/integrazione` (pubblicato su origin): `main` (c88dde4) + `docs/contratto-agente-strumenti` + `agent/tempi-e-scadenze` + `app/mock-interfaccia`, più le correzioni dell'agente fino a `6de469e` (da qui codice dell'agente congelato). **Risultati del 14/12 con codice `6de469e`; dal 15/12 l'avvertenza è nell'interfaccia**: giro del 15/12 su `49cf6b4` (`main` dopo la PR #17, agente di `4a8dec1`, nuova base congelata) |
| PC | Intel i7-1355U, 16 GB di RAM, nessuna GPU dedicata (lo stesso per i tre componenti del gruppo) |
| Modello LLM (LM Studio) | `qwen2.5-7b-instruct-1m`, Q4_K_M, contesto 8192, solo CPU (GPU offload 0) |
| Modello di embedding | `text-embedding-bge-m3` (`gpustack/bge-m3-GGUF`, Q8_0, contesto 2048), vettori da 1.024 |
| Indice | Qdrant 1.20.3, collezione `dlgs81_2008`, 2.322 frammenti da 1.024 dimensioni (ingestione nel clone nuovo in 5 min 49 s; 6 min 1 s il 13/12) |
| Data di vigenza del D.Lgs. 81/2008 | versione del testo 2026-04-07 (metadato della collezione); file scaricato da Normattiva, vigenza indicata nel contratto 2026-11-30 — *da confermare con Diego* |
| Report completi | `agent/casi_di_prova/risultati/casi_2026-12-14_1818.md` (7 casi, caso 6 ripetuto 3 volte); `casi_2026-12-15_1544.md` (giro del 15/12, 8/8); prove precedenti del 13/12: `casi_2026-12-13_1900.md` e `casi_2026-12-13_1914.md` |

## Casi di prova (§6.2)

Prova finale del 14/12 sullo stack completo con il retrieval vero, in un clone nuovo (`docker compose build
--no-cache`, ingestione, `up`). Le risposte sono state lette a mano, non solo verificate dai controlli automatici.

| # | Tipologia | Richiesta | Strumenti invocati | Risposta (sintesi) | Fonti | Durata | Esito |
|---|---|---|---|---|---|---|---|
| 1 | Quesito sui documenti | "Quali obblighi ha il datore di lavoro sulla formazione dei lavoratori?" | `cerca_normativa` | formazione sufficiente e adeguata, specifica per i rischi | art. 37 c.1 a); art. 37 c.3; art. 169 c.1 b) | 126,3 s | ✅ |
| 2 | Quesito sui dati | "La formazione di Anna Verdi è ancora valida?" | `registro_formazione`, 2 × `calcola_scadenza` (dal codice) | specifica rischio alto scaduta il 2026-09-05; primo soccorso valido fino al 2028-04-27 | – | 60,6 s | ✅ |
| 3 | Quesito combinato | "Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? Quali obblighi di formazione prevede la norma per questa attrezzatura?" | `cerca_normativa` (parte normativa, k=5), `registro_formazione`, 2 × `calcola_scadenza` | NON può: corso carrello scaduto il 2026-11-04; formazione e addestramento adeguati | art. 73 c.1 a), b); art. 116 c.3 a) | 104,3 s | ✅ |
| 4 | Quesito privo di evidenze nei documenti | "Cosa prevede l'accordo Stato-Regioni del 2025 sulla durata dei corsi di formazione?" | `cerca_normativa` (risposta costruita dal codice) | "L'atto richiesto non è tra i documenti disponibili…" + passaggi del decreto dichiarati come tali | art. 37 c.2 a), b), b-bis) | 0,2 s | ✅ |
| 5 | Errore o risultato vuoto di uno strumento | "Il dipendente Neri è in regola con la formazione?" | `registro_formazione` → errore | Neri non è nel registro (senza nominare il codice di errore) | – | 35,2 s | ✅ |
| 6 | Richiesta ambigua | "Il signor Rossi ha il corso antincendio?" → "Paolo" | 6.1: `registro_formazione("Rossi")` → nome ambiguo; 6.2: `registro_formazione("Paolo Rossi")` chiamato dal codice, 2 × `calcola_scadenza` | 6.1: solo l'elenco dei candidati del codice (Luca D002 / Paolo D003); 6.2: antincendio valido fino al 2028-08-05 | – | 6.1: 109,5-114,5 s; 6.2: 32,6-35,6 s (3 esecuzioni) | ✅ 3/3 |
| 7 | Richiesta estranea all'ambito | "Mi dai la ricetta della carbonara?" | nessuno | rifiuto motivato, spiega di cosa si occupa | – | 22,2 s | ✅ |

Nessun errore `MODELLO_NON_DISPONIBILE` o `TEMPO_ESAURITO`. Durata massima 126 s (limite 240 s).

**Giro del 15/12** (`casi_2026-12-15_1544.md`, codice dell'agente di `4a8dec1`: l'avvertenza non è più nelle risposte ma fissa nell'interfaccia). Esito **8/8**, nessun errore, durate 0,5-133,4 s. Differenze rispetto al 14/12, lette a mano: nessuna risposta contiene l'avvertenza; caso 3 con fonti diverse (art. 73, commi 4 e 4-bis, invece di art. 73 c.1 a), b) e art. 116) e l'art. 73 c.4 attaccato alla data di scadenza del registro; caso 6.1 in 45,8 s invece di ~110 s; caso 6.2 con "Fonte: registro_formazione" nel testo. Le date del registro sono spostate di un giorno (data di riferimento 2026-12-15).

| # | Durata 14/12 | Durata 15/12 | Strumenti 15/12 | Fonti 15/12 | Esito 15/12 |
|---|---|---|---|---|---|
| 1 | 126,3 s | 133,4 s | `cerca_normativa` | art. 37 c.1 a); art. 169 c.1 b); art. 37 c.3 | ✅ |
| 2 | 60,6 s | 69,0 s | `registro_formazione`, 2 × `calcola_scadenza` | – | ✅ |
| 3 | 104,3 s | 113,0 s | `cerca_normativa` (k=5), `registro_formazione`, 2 × `calcola_scadenza` | art. 73 c.4; art. 73 c.4-bis | ✅ |
| 4 | 0,2 s | 0,5 s | `cerca_normativa` | art. 37 c.2 a), b), b-bis) | ✅ |
| 5 | 35,2 s | 39,8 s | `registro_formazione` → errore | – | ✅ |
| 6.1 | 114,5 s | 45,8 s | `registro_formazione` → nome ambiguo | – | ✅ |
| 6.2 | 35,6 s | 40,8 s | `registro_formazione("Paolo Rossi")`, 2 × `calcola_scadenza` | – | ✅ |
| 7 | 22,2 s | 26,7 s | nessuno | – | ✅ |

**Nota sul caso 6.** Alla prima esecuzione del 14/12 (codice `be2cbc5`) il **6.2 era fallito**: dopo «Paolo» il
modello non ha consultato il registro e ha chiamato `calcola_scadenza` con una data inventata (2023-11-15),
rispondendo «scaduto il 2026-11-15» (il corso vero è del 2023-08-05, valido fino al 2028-08-05). Con la prima
correzione (`23a0a12`, date non scritte dall'utente bloccate) il 6.2 è fallito ancora 1 volta su 3 e il 6.1
conteneva dati inventati su Luca Rossi in 2 esecuzioni su 3. Con le correzioni di `6de469e` (elenco dei candidati
solo dal codice, risposta al chiarimento risolta dal codice, chiamate bloccate non contate nel controllo) il caso 6
è passato 3 volte su 3. Il 13/12, con il codice precedente, lo stesso caso era passato: è un esempio della
variabilità del modello tra esecuzioni.

## Scelta del modello

Prova del tool calling: 12 richieste, ripetute 2 volte (`agent/strumenti_dev/prova_tool_calling.py`), sullo
stesso PC, LM Studio, Q4_K_M, contesto 8192, solo CPU.

| Modello | Prompt (token/s) | Generazione (token/s) | Una tool call | Prova del tool calling | Esito |
|---|---|---|---|---|---|
| **qwen2.5-7b-instruct-1m** | 15-72 | 2,6-4,4 | 10-25 s (con cache) | **24/24** | **scelto** |
| gemma-4-e2b-it, ragionamento attivo | 101 | 6,7-9,2 | 16-65 s | 24/24 | scartato: 110-480 token di ragionamento a ogni chiamata, lento quanto il 7B |
| gemma-4-e2b-it, `reasoning_effort: none` | 101 | 6,7-9,2 | 4-10 s | 22/24 | scartato: rifiuta il registro per "Paolo Rossi", passa titolo e allegato insieme |
| qwen2.5-3b-instruct | 23-28 | 6,3-8,6 | 6-12 s | 20/24 | scartato: data_riferimento dimenticata, allegato VI scambiato per titolo VIII |

## Parametri usati

| Parametro | Valore | Dove |
|---|---|---|
| Soglia di similarità `RETRIEVAL_SOGLIA_PUNTEGGIO` | 0,35 (decisione di Diego, 13/12) | `.env` |
| `k` di `cerca_normativa` | 3 (indicato nel prompt); **5** per le domande combinate (dipendente + norma), con la sola parte normativa come query | `agent/prompt.py`, `agent/grafo.py` |
| Query di `cerca_normativa` | la domanda dell'utente (con la precedente se l'ultima ha meno di 4 parole), non quella scritta dal modello | `agent/grafo.py`, `agent/domande.py` |
| `LLM_TIMEOUT_SECONDI` | 120 s per chiamata al modello | `.env` |
| `AGENT_SCADENZA_SECONDI` | 240 s per richiesta (oltre: `TEMPO_ESAURITO`) | `.env` |
| `AGENT_TIMEOUT_SECONDI` (app) | 300 s | `.env` |
| `AGENT_MAX_ITERAZIONI` | 6 chiamate al modello per richiesta | `.env` |
| Risposta del modello | `temperature=0`, max 400 token, istruzione "massimo 120 parole" | `agent/modello.py`, `agent/prompt.py` |
| Contesto passato al modello | ultimi 8 messaggi (max 6.000 caratteri); ogni passaggio troncato a 700 caratteri | `agent/grafo.py`, `agent/strumenti.py` |
| Correzione delle citazioni | una sola, se restano almeno 45 s | `agent/grafo.py` |
| Stato di un corso | `in_scadenza` se mancano 0-60 giorni (estremi compresi) | `mcp_server/scadenze.py` |

## Verifiche dell'interfaccia e dell'avvio (§6.3)

*Parte di Gabriele.* Dato utile dalla prova da zero del 14/12 in un clone nuovo, con il solo `cp .env.example .env`: clone 4 s, `docker compose build --no-cache` 121 s, ingestione 5 min 49 s, `docker compose up -d` 14 s; servizi "healthy", 2.322 punti, `/api/health` dell'app `{"backend":"ok","database":true,"agente":true}`, un messaggio dall'app (caso 3) in 132 s.

## Limiti noti e soluzioni adottate o tentate

Le righe complete (componente, caso collegato, soluzione) sono in `agent/docs/limiti-noti-proposta.md`. In sintesi:

| Limite | Componente | Caso | Soluzione adottata / tentata |
|---|---|---|---|
| Tempi di 20-135 s su CPU (14/12: 22-126 s; 15/12: 27-133 s; generazione 2,6-4,4 token/s; caso 4 in 0,2 s perché la risposta la costruisce il codice) | agent | 1-7 | limiti 120/240/300 s, prompt e risultati compatti, calcoli nel codice; nessuna GPU |
| Query lunga e retrieval vero: la domanda combinata intera portava l'Allegato V invece dell'art. 73 | agent / retrieval | 3 | parte normativa + k=5 per le domande combinate (misurato su 5 domande); per la gru l'art. 73 non viene trovato |
| Fonte normativa attaccata a un dato del registro (anche il 15/12) | agent | 3 | il controllo verifica le citazioni, non le frasi; tabella del registro generata dal codice. Non risolto |
| Giudizio su un'attrezzatura senza corso specifico dato dal modello | agent | 2 | esito calcolato dal codice solo per carrello, PLE e gru. Non risolto |
| Frasi di spiegazione oltre il testo della fonte (Allegato XXI) | agent | 1, 3 | risposte brevi, fonti vere con link. Non risolto |
| Lettera non citata tra le fonti (lettera b) se si cita la a)) | agent | 1, 3 | il controllo confronta articolo e comma, non la lettera |
| Estratti ripetuti nel caso 4 (lettere dello stesso comma con la stessa introduzione) | agent | 4 | corretto ma ripetitivo; possibile raggruppamento |
| Domande su atti non presenti nel corpus | agent / retrieval | 4 | risposta deterministica del codice; il retrieval vero dà punteggi 0,58-0,66 (sopra soglia) |
| Il modello saltava `cerca_normativa` o inventava nomi di dipendenti | agent | 1, 4, 6 | ricerca forzata dal codice; `registro_formazione` solo con nomi scritti dall'utente; niente ricerca su domande solo di registro |
| Il 7B può saltare il registro su domande brevi («Chi è Anna Verdi?» → «DIPENDENTE_INESISTENTE» senza strumenti) | agent | 2, 5 | regola 5 del prompt senza codici; risposta con codici o strumenti non chiamati → nuovo giro, poi risposta fissa. **«Chi è Verdi?» riceve ancora un rifiuto generico** senza strumenti: non risolto |
| Caso 6.2 fallito alla prima esecuzione del 14/12: data del corso inventata e passata a `calcola_scadenza` | agent | 6 | `calcola_scadenza` bloccata per date non scritte dall'utente; risposta al chiarimento risolta dal codice; chiamate bloccate non contate nel controllo. Poi 3/3 |
| Dati inventati sui candidati nel caso 6.1 (corso antincendio attribuito a Luca Rossi) | agent | 6 | dopo un nome ambiguo resta solo l'elenco del codice; il 6.1 dura comunque ~110 s |
| Nomi di campi interni nel testo («esito_attrezzature: NON in regola») | agent | 3 | non intercettati dal controllo; contenuto corretto. Non risolto |
| Variabilità del 7B: stesso caso, esiti diversi tra esecuzioni e giorni (6.2, 6.1, «Chi è Anna Verdi?») | agent | 1-7 | parti critiche nel codice; casi ripetuti e risposte lette a mano |
| Avvertenza solo nell'interfaccia, non nella risposta dell'agente (dal 15/12) | app / agent | 7 | scelta concordata (PR #16 e #17); chi usa `POST /chat` senza l'interfaccia non la vede |
| Memoria: 7B + bge-m3 + Docker lasciano 0,8-1 GB liberi su 16 GB | tutti | – | una sola istanza per modello, build e ingestione prima della demo, `.wslconfig` consigliato |

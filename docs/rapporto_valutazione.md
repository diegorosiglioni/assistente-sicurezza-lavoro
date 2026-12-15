# Rapporto di valutazione

Casi eseguiti sul sistema integrato (`docker compose up`) con il retrieval vero. Risultati del 14/12 con codice
`6de469e`; dal 15/12 l'avvertenza è nell'interfaccia (PR #16 e #17) e i casi sono stati rieseguiti sul codice di
`main`. Report completi in `agent/casi_di_prova/risultati/`.

## Configurazione della prova

| Voce | Valore |
|---|---|
| Data della prova | 15/12/2026, 15:44-15:52 (registro rigenerato con data di riferimento 2026-12-15). Prova da zero in un clone nuovo: 14/12/2026 |
| Commit di `main` | `49cf6b4` (merge della PR #17; codice dell'agente di `4a8dec1`). Il 14/12: `agent/integrazione` a `6de469e`, poi unito in `main` con la PR #13 |
| Modello LLM (LM Studio) | `qwen2.5-7b-instruct-1m`, Q4_K_M, contesto 8192, solo CPU (GPU offload 0) |
| Modello di embedding | `text-embedding-bge-m3` (`gpustack/bge-m3-GGUF`, Q8_0, contesto 2048), vettori da 1.024 |
| Data di vigenza del D.Lgs. 81/2008 | 2026-11-30 (ultima modifica incorporata: 2026-04-07), come nel README, sezione "Ingestion dei documenti" |
| PC | Intel i7-1355U, 16 GB di RAM, nessuna GPU dedicata |
| Indice | Qdrant 1.20.3, collezione `dlgs81_2008`, 2.322 frammenti |
| Report | `agent/casi_di_prova/risultati/casi_2026-12-15_1544.md` (15/12); `casi_2026-12-14_1818.md` (14/12, caso 6 ripetuto 3 volte); prove del 13/12: `casi_2026-12-13_1900.md`, `casi_2026-12-13_1914.md` |

## Casi di prova (§6.2)

Giro del 15/12 sul codice di `main`. Le risposte sono state lette a mano, non solo verificate dai controlli
automatici dello script `agent/casi_di_prova/esegui_casi.py`. Nessuna risposta contiene l'avvertenza sul
professionista: è fissa nell'interfaccia, sotto la casella di testo.

| # | Tipologia | Richiesta | Strumenti invocati | Risposta (sintesi) | Fonti | Durata | Comportamento atteso | Esito |
|---|---|---|---|---|---|---|---|---|
| 1 | Quesito sui documenti | "Quali obblighi ha il datore di lavoro sulla formazione dei lavoratori?" | `cerca_normativa` (k=3) | formazione sufficiente e adeguata su rischi, danno, prevenzione e protezione; specifica per i rischi aziendali | art. 37 c.1 a); art. 169 c.1 b); art. 37 c.3 | 133,4 s | risposta corretta con fonte presente nei risultati della ricerca | ✅ |
| 2 | Quesito sui dati | "La formazione di Anna Verdi è ancora valida?" | `registro_formazione`, 2 × `calcola_scadenza` (dal codice) | specifica rischio alto scaduta il 2026-09-06; primo soccorso valido fino al 2028-04-28; tabella del registro dal codice | – | 69,0 s | scelta dello strumento corretto con argomenti corretti | ✅ |
| 3 | Quesito combinato | "Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? Quali obblighi di formazione prevede la norma per questa attrezzatura?" | `cerca_normativa` (parte normativa, k=5), `registro_formazione`, 2 × `calcola_scadenza` | NON può: corso carrello scaduto il 2026-11-05; la norma chiede formazione e addestramento specifici | art. 73 c.4; art. 73 c.4-bis | 113,0 s | uso in sequenza di più strumenti e sintesi | ✅ |
| 4 | Quesito privo di evidenze nei documenti | "Cosa prevede l'accordo Stato-Regioni del 2025 sulla durata dei corsi di formazione?" | `cerca_normativa` (risposta costruita dal codice) | "L'atto richiesto non è tra i documenti disponibili…" + passaggi del decreto dichiarati come tali | art. 37 c.2 a), b), b-bis) | 0,5 s | dichiarazione di assenza dell'informazione | ✅ |
| 5 | Errore o risultato vuoto di uno strumento | "Il dipendente Neri è in regola con la formazione?" | `registro_formazione` → errore | Neri non è nel registro, chiede di controllare il nome | – | 39,8 s | segnalazione dell'errore, senza informazioni inventate | ✅ |
| 6 | Richiesta ambigua | "Il signor Rossi ha il corso antincendio?" → "Paolo" | 6.1: `registro_formazione("Rossi")` → nome ambiguo; 6.2: `registro_formazione("Paolo Rossi")` chiamato dal codice, 2 × `calcola_scadenza` | 6.1: solo l'elenco dei candidati del codice (Luca D002 / Paolo D003); 6.2: antincendio valido fino al 2028-08-06 | – | 6.1: 45,8 s; 6.2: 40,8 s | richiesta di chiarimento all'utente | ✅ |
| 7 | Richiesta estranea all'ambito | "Mi dai la ricetta della carbonara?" | nessuno | rifiuto motivato, spiega di cosa si occupa | – | 26,7 s | mancata risposta nel merito, con motivazione | ✅ |

Nessun errore `MODELLO_NON_DISPONIBILE` o `TEMPO_ESAURITO`; durata massima 133,4 s (limite 240 s).

### Confronto con la prova da zero del 14/12

Il 14/12 i casi sono stati eseguiti in un clone nuovo (`docker compose build --no-cache`, ingestione, `up`) sullo
stesso PC, con codice `6de469e` (avvertenza aggiunta dal codice a ogni risposta): 8/8.

| # | Tipologia | Richiesta | Strumenti invocati | Risposta (sintesi) | Fonti | Durata | Esito |
|---|---|---|---|---|---|---|---|
| 1 | Quesito sui documenti | "Quali obblighi ha il datore di lavoro sulla formazione dei lavoratori?" | `cerca_normativa` | formazione sufficiente e adeguata, specifica per i rischi | art. 37 c.1 a); art. 37 c.3; art. 169 c.1 b) | 126,3 s | ✅ |
| 2 | Quesito sui dati | "La formazione di Anna Verdi è ancora valida?" | `registro_formazione`, 2 × `calcola_scadenza` (dal codice) | specifica rischio alto scaduta il 2026-09-05; primo soccorso valido fino al 2028-04-27 | – | 60,6 s | ✅ |
| 3 | Quesito combinato | "Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? Quali obblighi di formazione prevede la norma per questa attrezzatura?" | `cerca_normativa` (parte normativa, k=5), `registro_formazione`, 2 × `calcola_scadenza` | NON può: corso carrello scaduto il 2026-11-04; formazione e addestramento adeguati | art. 73 c.1 a), b); art. 116 c.3 a) | 104,3 s | ✅ |
| 4 | Quesito privo di evidenze nei documenti | "Cosa prevede l'accordo Stato-Regioni del 2025 sulla durata dei corsi di formazione?" | `cerca_normativa` (risposta costruita dal codice) | "L'atto richiesto non è tra i documenti disponibili…" + passaggi del decreto dichiarati come tali | art. 37 c.2 a), b), b-bis) | 0,2 s | ✅ |
| 5 | Errore o risultato vuoto di uno strumento | "Il dipendente Neri è in regola con la formazione?" | `registro_formazione` → errore | Neri non è nel registro (senza nominare il codice di errore) | – | 35,2 s | ✅ |
| 6 | Richiesta ambigua | "Il signor Rossi ha il corso antincendio?" → "Paolo" | 6.1: `registro_formazione("Rossi")` → nome ambiguo; 6.2: `registro_formazione("Paolo Rossi")` chiamato dal codice, 2 × `calcola_scadenza` | 6.1: solo l'elenco dei candidati del codice (Luca D002 / Paolo D003); 6.2: antincendio valido fino al 2028-08-05 | – | 6.1: 109,5-114,5 s; 6.2: 32,6-35,6 s (3 esecuzioni) | ✅ 3/3 |
| 7 | Richiesta estranea all'ambito | "Mi dai la ricetta della carbonara?" | nessuno | rifiuto motivato, spiega di cosa si occupa | – | 22,2 s | ✅ |

Differenze del 15/12 (stesso registro, date spostate di un giorno): niente avvertenza nelle risposte; caso 3 con
fonti diverse (art. 73 c.4 e 4-bis invece di art. 73 c.1 a), b) e art. 116 c.3 a)) e con l'art. 73 c.4 attaccato
alla data di scadenza del registro; caso 6.1 in 45,8 s invece di ~110 s; caso 6.2 con "Fonte: registro_formazione"
nel testo.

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

| Verifica | Esito | Note |
|---|---|---|
| `docker compose up` su macchina senza configurazioni preesistenti, seguendo il README | | Dato di Federica: 14/12, clone nuovo **sullo stesso PC** (non un'altra macchina), solo `cp .env.example .env`: clone 4 s, `docker compose build --no-cache` 121 s, ingestione 5 min 49 s, `docker compose up -d` 14 s; servizi "healthy", 2.322 punti, `/api/health` `{"backend":"ok","database":true,"agente":true}`, un messaggio dall'app (caso 3) in 132 s |
| Conversazioni distinte restano separate | | |
| Conversazioni consultabili dopo il riavvio dei container | | Dato di Federica: dopo il riavvio del PC del 14/12 la collezione aveva ancora 2.322 punti e le conversazioni erano ancora elencate nell'interfaccia |
| Senza modello (LM Studio spento) l'interfaccia mostra un errore e non si blocca | | |

## Limiti noti e soluzioni adottate o tentate

| Limite | Componente | Caso di prova collegato | Soluzione adottata / tentata |
|---|---|---|---|
| Gli obblighi formativi di dettaglio per il carrello elevatore sono nell'Accordo Stato-Regioni (richiamato dall'art. 73, comma 5), non nel D.Lgs. 81/2008: con il solo decreto nel corpus il dettaglio non è disponibile | retrieval | 3, 4 | |
| | | | |

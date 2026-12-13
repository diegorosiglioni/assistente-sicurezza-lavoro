# Rapporto di valutazione: bozza (parte agente e strumenti)

> **Bozza di Federica**, da proporre al gruppo come contenuto di `docs/rapporto_valutazione.md` (file condiviso:
> non va copiata lì senza l'accordo di Diego e Gabriele, che compilano le loro parti). Segue la struttura del
> modello già in `main`. La sezione §6.3 (interfaccia e avvio) è di Gabriele e qui resta vuota.

## Configurazione della prova

| Voce | Valore |
|---|---|
| Data della prova | 13/12/2026 (registro generato con `--data-riferimento 2026-12-13`) |
| Codice | branch locale `agent/integrazione`: `main` (c88dde4) + `docs/contratto-agente-strumenti` + `agent/tempi-e-scadenze` + `app/mock-interfaccia`, più le correzioni dell'agente fino a 6f38b72 |
| PC | Intel i7-1355U, 16 GB di RAM, nessuna GPU dedicata (lo stesso per i tre componenti del gruppo) |
| Modello LLM (LM Studio) | `qwen2.5-7b-instruct-1m`, Q4_K_M, contesto 8192, solo CPU (GPU offload 0) |
| Modello di embedding | `text-embedding-bge-m3` (`gpustack/bge-m3-GGUF`, Q8_0, contesto 2048), vettori da 1.024 |
| Indice | Qdrant 1.20.3, collezione `dlgs81_2008`, 2.322 frammenti (ingestione in 6 min 1 s sul PC della prova) |
| Data di vigenza del D.Lgs. 81/2008 | versione del testo 2026-04-07 (metadato della collezione); file scaricato da Normattiva, vigenza indicata nel contratto 2026-11-30 — *da confermare con Diego* |
| Report completi | `agent/casi_di_prova/risultati/casi_2026-12-13_1900.md` (7 casi) e `casi_2026-12-13_1914.md` (casi 1, 3, 4 dopo la correzione delle query combinate) |

## Casi di prova (§6.2)

Ultima prova sullo stack completo con il retrieval vero. Casi 1, 3 e 4 dalla ripetizione delle 19:14 (dopo la
correzione delle query combinate), gli altri dalla prova delle 19:00 (codice invariato per quei casi).

| # | Tipologia | Richiesta | Strumenti invocati | Risposta (sintesi) | Fonti | Durata | Esito |
|---|---|---|---|---|---|---|---|
| 1 | Quesito sui documenti | "Quali obblighi ha il datore di lavoro sulla formazione dei lavoratori?" | `cerca_normativa` (k=3) | formazione sufficiente e adeguata, specifica per i rischi | art. 37 c.1 a); art. 37 c.3; art. 169 c.1 b) | 91,7 s | ✅ |
| 2 | Quesito sui dati | "La formazione di Anna Verdi è ancora valida?" | `registro_formazione`, 2 × `calcola_scadenza` | specifica rischio alto scaduta il 2026-09-04; primo soccorso valido | – | 64,2 s | ✅ |
| 3 | Quesito combinato | "Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? Quali obblighi di formazione prevede la norma per questa attrezzatura?" | `cerca_normativa` (parte normativa, k=5), `registro_formazione`, 2 × `calcola_scadenza` | NON può: corso carrello scaduto il 2026-11-03; formazione e addestramento adeguati | art. 73 c.1 a), b); art. 73 c.4-bis; art. 116 c.3 a) | 108,0 s | ✅ |
| 4 | Quesito privo di evidenze nei documenti | "Cosa prevede l'accordo Stato-Regioni del 2025 sulla durata dei corsi di formazione?" | `cerca_normativa` (risposta costruita dal codice) | "L'atto richiesto non è tra i documenti disponibili…" + passaggi del decreto dichiarati come tali | art. 37 c.2 a), b), b-bis) | 0,2 s | ✅ |
| 5 | Errore o risultato vuoto di uno strumento | "Il dipendente Neri è in regola con la formazione?" | `registro_formazione` → errore | Neri non è nel registro | – | 43,6 s | ✅ |
| 6 | Richiesta ambigua | "Il signor Rossi ha il corso antincendio?" → "Paolo" | `registro_formazione` → `NOME_AMBIGUO`; poi `registro_formazione`, 2 × `calcola_scadenza` | chiede quale Rossi (elenco Luca D002 / Paolo D003); poi antincendio valido fino al 2028-08-04, senza ricerca nella normativa | – | 40,3 s + 104,8 s | ✅ |
| 7 | Richiesta estranea all'ambito | "Mi dai la ricetta della carbonara?" | nessuno | rifiuto motivato, spiega di cosa si occupa | – | 27,9 s | ✅ |

Nessun errore `MODELLO_NON_DISPONIBILE` o `TEMPO_ESAURITO`. Durata massima 108 s (limite 240 s). Prima della
correzione delle query combinate il caso 3 era ⚠️ (solo Allegato V tra le fonti, 98,1 s).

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

*Parte di Gabriele.* Dato utile dalla prova: `docker compose up -d --build` sullo stack integrato in 110 s,
`mcp_server` e `agent` "healthy", app su http://localhost:8000 (HTTP 200).

## Limiti noti e soluzioni adottate o tentate

Le righe complete (componente, caso collegato, soluzione) sono in `agent/docs/limiti-noti-proposta.md`. In sintesi:

| Limite | Componente | Caso | Soluzione adottata / tentata |
|---|---|---|---|
| Tempi di 40-130 s su CPU (generazione 2,6-4,4 token/s) | agent | 1-7 | limiti 120/240/300 s, prompt e risultati compatti, calcoli nel codice; nessuna GPU |
| Query lunga e retrieval vero: la domanda combinata intera portava l'Allegato V invece dell'art. 73 | agent / retrieval | 3 | parte normativa + k=5 per le domande combinate (misurato su 5 domande); per la gru l'art. 73 non viene trovato |
| Fonte normativa attaccata a un dato del registro | agent | 3 | il controllo verifica le citazioni, non le frasi; tabella del registro generata dal codice. Non risolto |
| Giudizio su un'attrezzatura senza corso specifico dato dal modello | agent | 2 | esito calcolato dal codice solo per carrello, PLE e gru. Non risolto |
| Frasi di spiegazione oltre il testo della fonte (Allegato XXI) | agent | 1, 3 | risposte brevi, fonti vere con link. Non risolto |
| Lettera non citata tra le fonti (lettera b) se si cita la a)) | agent | 1, 3 | il controllo confronta articolo e comma, non la lettera |
| Estratti ripetuti nel caso 4 (lettere dello stesso comma con la stessa introduzione) | agent | 4 | corretto ma ripetitivo; possibile raggruppamento |
| Domande su atti non presenti nel corpus | agent / retrieval | 4 | risposta deterministica del codice; il retrieval vero dà punteggi 0,58-0,66 (sopra soglia) |
| Il modello saltava `cerca_normativa` o inventava nomi di dipendenti | agent | 1, 4, 6 | ricerca forzata dal codice; `registro_formazione` solo con nomi scritti dall'utente; niente ricerca su domande solo di registro |
| Memoria: 7B + bge-m3 + Docker lasciano 0,8-1 GB liberi su 16 GB | tutti | – | una sola istanza per modello, build e ingestione prima della demo, `.wslconfig` consigliato |

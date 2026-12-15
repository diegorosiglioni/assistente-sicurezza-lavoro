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
| Conversazioni distinte restano separate | ✅ | All'agente arriva solo la cronologia della conversazione aperta: test automatico `test_integrazione_cronologia_solo_della_conversazione_e_senza_errori` (4 messaggi contro 3) e caso 6 («Paolo» capito solo nella sua conversazione). 15/12 (main `7a15a64`): dopo le prove d'errore le due conversazioni restano distinte, ognuna con i suoi messaggi |
| Conversazioni consultabili dopo il riavvio dei container | ✅ | 15/12 (Gabriele, main `7a15a64`): `docker compose down` e `up -d`: 2 conversazioni prima e dopo, la conversazione di prova conserva tutti gli 8 messaggi (volume `app_data`). Dato di Federica: dopo il riavvio del PC del 14/12 la collezione aveva ancora 2.322 punti e le conversazioni erano ancora elencate nell'interfaccia |
| Senza modello (LM Studio spento) l'interfaccia mostra un errore e non si blocca | ✅ | 15/12 (Gabriele): modello scaricato con `lms unload`: in 1 s messaggio di errore nella conversazione («LM Studio ha risposto con errore 400 … No models loaded»), si può scrivere subito; ricaricato il modello, la stessa conversazione risponde di nuovo (caso 5 in 94 s). Nota: il messaggio cita `qwen2.5-7b-instruct` invece di `qwen2.5-7b-instruct-1m` |
| (in più) Server MCP fermo | ✅ | 15/12 (Gabriele): `docker compose stop mcp_server`: in 8 s messaggio di errore nella conversazione, interfaccia utilizzabile. Il testo è tecnico («Server MCP non raggiungibile: ExceptionGroup: unhandled errors in a TaskGroup (1 sub-exception)»): da rendere più leggibile |
| (in più) Agente fermo | ✅ | 15/12 (Gabriele): `docker compose stop agent`: «Impossibile contattare l'agente: il servizio è spento?» in 8 s; `/api/health` riporta `agente: false` |

## Limiti noti e soluzioni adottate o tentate

I numeri dei casi sono quelli della tabella del §6.2. Risultati del 14/12 con codice `6de469e`; dal 15/12 l'avvertenza è nell'interfaccia (giro del 15/12 su `49cf6b4`). La prima riga è di Diego; le altre sono della parte agente e strumenti (proposta in `agent/docs/limiti-noti-proposta.md`).

| Limite | Componente | Caso di prova collegato | Soluzione adottata / tentata |
|---|---|---|---|
| Gli obblighi formativi di dettaglio per il carrello elevatore sono nell'Accordo Stato-Regioni (richiamato dall'art. 73, comma 5), non nel D.Lgs. 81/2008: con il solo decreto nel corpus il dettaglio non è disponibile | retrieval | 3, 4 | |
| La domanda "chi ha corsi in scadenza nei prossimi 60 giorni?" (B2-3) non è supportata: gli strumenti minimi lavorano su un dipendente alla volta | agent / strumenti | 2 | Strumento `elenco_scadenze` deterministico progettato ma tagliato per i tempi di consegna |
| Tempi di risposta lunghi: il modello 7B gira solo su CPU (i7-1355U, generazione 2,6-4,4 token/s). Nella prova del 14/12 le risposte durano **20-130 s** (caso 7: 22 s; caso 1: 126 s; un messaggio dall'app sul caso 3: 132 s; caso 4: 0,2 s, perché la risposta la costruisce il codice), con 1-3 chiamate al modello. Nel giro del 15/12: **27-133 s** (caso 7: 26,7 s; caso 1: 133,4 s; caso 4: 0,5 s) | agent | 1-7 | Limiti da configurazione: 6 iterazioni, 120 s per chiamata, 240 s per richiesta (`TEMPO_ESAURITO`, sotto i 300 s dell'app); prompt breve, risultati compattati, scadenze calcolate dal codice. Nessuna GPU disponibile: i tempi restano lunghi |
| Il modello 7B a volte risponde a una domanda di normativa senza chiamare `cerca_normativa` (osservato sul caso 4 in 3 giri di correzione del prompt su 3) | agent | 1, 4 | **Ricerca forzata dal codice**: se la domanda contiene parole tipiche della normativa (obblighi, prevede, articolo, accordo, decreto…) e il modello risponde senza aver cercato, la risposta si scarta, il codice chiama `cerca_normativa` con la domanda dell'utente (k=3) e il modello risponde sui risultati. Costa una chiamata al modello in più (~20-65 s). Le domande di normativa senza quelle parole restano affidate al prompt e al controllo delle citazioni |
| Domanda su un atto che non è nel corpus ("accordo Stato-Regioni del 2025"): il modello attribuiva all'accordo il testo dell'art. 37, comma 2 del decreto (che parla di un accordo in Conferenza Stato-Regioni) | agent | 4 | Dopo 3 giri sul prompt, **correzione deterministica**: se la domanda nomina un atto diverso dal D.Lgs. 81/2008 (accordo Stato-Regioni, codice civile o penale, legge o decreto con numero diverso da 81/2008), la risposta la costruisce il codice senza il modello: frase standard "L'atto richiesto non è tra i documenti disponibili: l'assistente copre solo il D.Lgs. 81/2008" più i passaggi del decreto sullo stesso tema, dichiarati come testo del decreto. Limiti: il riconoscimento è a regole (un atto citato in modo insolito può sfuggire); una domanda che unisce il decreto e un atto esterno riceve la risposta standard. Verificato con il retrieval vero: la soglia di similarità (0,35) non basta, perché i passaggi sull'art. 37 hanno punteggi 0,58-0,66; la risposta costruita dal codice resta necessaria |
| Dopo un errore `NOME_AMBIGUO` il modello a volte non elencava i candidati e faceva chiamate inutili (`calcola_scadenza` con data vuota, `registro_formazione` ripetuto) | agent | 6 | Correzioni deterministiche: le chiamate a `calcola_scadenza` senza data o validità vengono bloccate dal codice (errore `ARGOMENTI_NON_VALIDI` al modello, non compaiono tra gli strumenti invocati); se nessun dipendente è stato trovato, la risposta è solo l'elenco dei candidati costruito dal codice (nome, ID, mansione) con la domanda "Quale intendi?" (vedi la riga sui dati inventati nel 6.1) |
| Il controllo delle citazioni riconosce le forme abituali ("art. 37, comma 1", "artt. 36 e 37", "comma 2 dell'art. 37", "Allegato VI"); forme insolite possono sfuggire, e riferimenti ad altre norme (es. codice civile) sono segnalati come non verificati | agent | 1, 3, 4 | Una correzione automatica chiesta al modello se restano almeno 45 s; altrimenti avviso visibile con i riferimenti non verificati. `fonti` contiene solo passaggi davvero restituiti da `cerca_normativa` |
| Le date del registro sono relative al giorno di generazione e `calcola_scadenza` usa la data del container: se il registro resta nel volume per giorni, gli stati si spostano | registro | 2, 3, 6 | Registro rigenerato con `--data-riferimento` uguale al giorno della prova, annotata nel report dei casi |
| Registro semplificato: una riga per tipo di corso, validità tipiche (non le ore né gli aggiornamenti), tabella attrezzatura → corso con 3 attrezzature | registro | 2, 3 | Dati fittizi documentati in `data/registro/README.md`; `attrezzature_senza_corso` calcolato dal codice |
| La ricerca del dipendente accetta solo nomi e cognomi esatti (maiuscole e "signor" ignorati): un refuso dà `DIPENDENTE_INESISTENTE` | registro | 5, 6 | Messaggio d'errore chiaro; con un nome ambiguo l'agente chiede quale dipendente si intende |
| Contesto del modello di 8192 token: della conversazione si tengono gli ultimi 8 messaggi (max 6000 caratteri) e ogni passaggio di normativa è troncato a 700 caratteri | agent | 6 | Limiti fissi nel codice, scelti misurando prompt e strumenti (≈ 1100 token) |
| L'avvertenza "non sostituisce la consulenza di un professionista" non è nella risposta dell'agente: è fissa nell'interfaccia, sotto la casella di testo (requisito F). Chi chiama `POST /chat` senza l'interfaccia non la riceve | app / agent | 7 | Scelta concordata il 15/12 (PR #16 e #17): prima il codice dell'agente la aggiungeva a ogni risposta, anche ai rifiuti. Nel giro del 15/12 nessuna delle 8 risposte la contiene (controllo "nessuna avvertenza ripetuta") e la pagina dell'app la mostra |
| Con il retrieval vero la domanda combinata intera ("Bianchi può continuare a usare il carrello? Quali obblighi prevede la norma…") portava in cima tre passaggi dell'Allegato V e nessun art. 73: la parte sul dipendente "sporca" la query | agent / retrieval | 3 | Misurate 5 domande combinate in 4 formulazioni: per le domande con un dipendente la query è la sola parte normativa e k=5. Carrello: da 0 a 4 passaggi pertinenti su 5; PLE: da 0 a 3; preposto, DPI e gru non peggiorano. **Per la gru nessuna formulazione trova l'art. 73** (restano Allegato V e art. 116): limite del retrieval su questa domanda. Tra le fonti del caso 3 compare anche l'art. 116, comma 3 (lavori su funi), poco pertinente |
| Il modello può attaccare una fonte normativa a un dato del registro (caso 3 del 13/12: "scaduto il 2026-11-03 (fonte: Allegato V)"; si ripete il 15/12: "scaduto il 2026-11-05 … [(art. 73, comma 4)]") | agent | 3 | Il controllo delle citazioni verifica che l'articolo citato sia tra i passaggi trovati, **non** che sostenga la frase. Le scadenze sono comunque nella tabella del registro generata dal codice. Non risolto |
| Giudizio su un'attrezzatura senza corso specifico dato dal modello (caso 2: "non può utilizzare l'avvitatore pneumatico" perché è scaduta la formazione specifica) | agent | 2 | L'esito per attrezzatura è calcolato dal codice solo per le 3 attrezzature con un corso dedicato (carrello, PLE, gru); per le altre il modello deduce da solo. La deduzione è plausibile ma non verificata dal codice. Si ripete nel giro del 15/12. Non risolto |
| Frasi di spiegazione che vanno oltre il testo della fonte (prova sui carrelli: l'Allegato XXI, corsi per lavori in quota, descritto come se riguardasse anche i carrelli elevatori) | agent | 1, 3 | Come sopra: il controllo verifica le citazioni, non il contenuto delle frasi. Mitigazione: risposte brevi (max ~120 parole) e passaggi veri mostrati come fonti con il link. Non risolto |
| Fonti più ampie della citazione: se il modello cita "art. 73, comma 1, lettera a)", tra le fonti compare anche la lettera b) dello stesso comma | agent | 1, 3 | Il controllo delle citazioni confronta articolo e comma, non la lettera (le lettere sono entrate nel contratto con la PR #4). Possibile sviluppo: confrontare anche la lettera |
| Caso 4 (atto esterno): i passaggi mostrati sono lettere dello stesso comma (art. 37, c. 2, a, b, b-bis) e, come prevede il contratto, ognuna è preceduta dall'introduzione del comma: i tre estratti troncati a 200 caratteri sembrano uguali | agent | 4 | Estratti corretti ma ripetitivi. Possibile sviluppo: raggruppare le lettere dello stesso comma o mostrare la parte dopo l'introduzione |
| Il 7B può saltare il registro su domande brevi su un dipendente (prova da zero del 14/12, prima della correzione: «Chi è Anna Verdi?» e «Chi è Verdi?» → risposta "DIPENDENTE_INESISTENTE" senza aver chiamato `registro_formazione`, con il codice preso dalla regola 5 del prompt; «Anna Verdi è in regola?» → chiamata scritta nel testo). Anna Verdi (D004) è nel registro e lo strumento la trova con «Anna Verdi», «Verdi, Anna», «Verdi» e «D004» | agent | 2, 5 | Mitigato dal codice: la regola 5 non nomina più i codici; se la risposta contiene un codice di errore o il nome di uno strumento non eseguito in quella richiesta, il codice chiede un nuovo giro al modello e, se si ripete o manca il tempo, dà una risposta fissa ("Non sono riuscito a consultare il registro…"). Costo: una chiamata al modello in più (~12-25 s) quando scatta. Dopo la correzione «Chi è Anna Verdi?», «Anna Verdi è in regola?» e «Dimmi di Anna Verdi» consultano il registro; **«Chi è Verdi?» riceve un rifiuto generico** («Non posso rispondere alla domanda su un individuo specifico…») senza strumenti e senza codici, quindi non è intercettato. Non risolto: il codice dell'agente è congelato |
| Caso 6.2 fallito alla prima esecuzione del 14/12 (report parziale delle 17:17, non incluso): dopo «Paolo» il 7B non ha consultato il registro e ha chiamato `calcola_scadenza` con una data inventata (2023-11-15, 3 anni; il corso vero di Paolo Rossi è del 2023-08-05, 5 anni), rispondendo «scaduto il 2026-11-15». Il 13/12 lo stesso caso era passato | agent | 6 | Tre correzioni nel codice: (a) `calcola_scadenza` chiamata dal modello è bloccata se la data non è stata scritta dall'utente (le scadenze del registro le calcola il codice); (b) se la risposta dell'utente sceglie un solo candidato dell'elenco scritto dal codice (nome o ID), `registro_formazione` la chiama il codice con il nome completo; (c) nel controllo su codici e strumenti nominati contano solo le chiamate eseguite. Dopo le correzioni: 6.2 ✅ in 3 esecuzioni su 3 (33-36 s) |
| Dati inventati nel caso 6.1: in 2 esecuzioni su 3 (14/12, prima della correzione) il 7B scriveva, prima dell'elenco dei candidati, «Luca Rossi ha completato il corso antincendio il 2023-11-15… Paolo Rossi non ha ancora completato questo corso» (Luca Rossi non ha corsi antincendio). Il controllo automatico del caso lo segnava comunque ✅ | agent | 6 | Dopo un nome ambiguo senza scheda il testo del modello si scarta e resta solo l'elenco costruito dal codice: 3 esecuzioni su 3 senza dati su Luca o Paolo, verificato leggendo il testo. Costo residuo: il 14/12 il 6.1 durava ~110 s perché il modello provava anche `cerca_normativa` (bloccata) e il suo testo finale veniva scartato; nel giro del 15/12 45,8 s, solo l'elenco del codice |
| Nomi di campi interni nel testo del modello (caso 3 del 14/12: «(esito_attrezzature: NON in regola)»; caso 6.2 del 15/12: «Fonte: registro_formazione», nome di uno strumento eseguito, quindi non intercettato) | agent | 3 | Il controllo intercetta codici di errore in MAIUSCOLO e nomi di strumenti, non i nomi dei campi dei risultati. Il contenuto è corretto, la forma no. Non risolto (codice congelato) |
| Variabilità del 7B tra esecuzioni e giorni diversi: stesso caso, stesso registro, esiti diversi (6.2 ✅ il 13/12, ❌ alla prima esecuzione del 14/12; 6.1 con o senza dati inventati; «Chi è Anna Verdi?» senza strumenti prima della modifica del prompt, con il registro dopo; «Formazione generale: scaduta» nel testo di una risposta la cui tabella dice «non scade»). Con `temperature=0` contano anche il prompt e la cache di LM Studio | agent | 1-7 | Le parti critiche sono nel codice (scadenze, tabella del registro, elenco dei candidati, risposta al chiarimento, atto esterno, ricerca forzata); il testo libero del modello resta variabile. Mitigazione per la valutazione: casi rieseguiti più volte (caso 6: 3 esecuzioni) e risposte lette a mano, non solo i controlli automatici |

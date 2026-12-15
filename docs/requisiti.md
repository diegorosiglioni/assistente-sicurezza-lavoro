# Requisiti (Traccia A) e responsabili

Riassunto operativo della traccia ([PDF originale](traccia/PF_ARTI_Assistente_agentico_con_recupero_doc.pdf)).
Ogni requisito ha un responsabile: si spunta quando è fatto **e verificato nel sistema integrato**.

Legenda: **D** = Diego (retrieval), **F** = Federica (agente e strumenti), **G** = Gabriele (applicazione), **Tutti**.

## 1. Requisiti comuni (§1.1)

- [ ] **F**: Modello linguistico locale esposto da LM Studio (endpoint compatibile con l'API OpenAI)
- [ ] **F**: Ciclo dell'agente: alterna chiamate al modello ed esecuzione degli strumenti, con condizione di arresto e **numero massimo di iterazioni esplicito**
- [ ] **F**: Strumenti esposti da almeno un server MCP, ognuno con nome, descrizione, parametri tipizzati, formato del risultato, condizioni di errore
- [x] **D**: Ricerca nei documenti come strumento; documenti in chunk con metadati, in DB vettoriale, interrogabili **con filtri sui metadati**
- [ ] **D + F**: Citazione delle fonti (documento e sezione), presenti nei risultati dello strumento di ricerca
- [ ] **F**: L'agente dichiara l'assenza di evidenze, gestisce errori e risultati vuoti; calcoli deterministici nel codice
- [ ] **G**: Interfaccia web conforme al §5
- [ ] **G + Tutti**: `docker compose up` avvia tutto (interfaccia, agente, server MCP, DB vettoriale, DB conversazioni); il README descrive prerequisiti, configurazione, ingestion, avvio

Esclusi dal perimetro: autenticazione, utenti e profili, autorizzazioni, pubblicazione su infrastrutture pubbliche.

## 2. Traccia A: corpus e dati

- [ ] **D**: Testo vigente del D.Lgs. 81/2008 da Normattiva; **data di vigenza nel README**
- [x] **D**: Metadati minimi per frammento: **titolo, capo, articolo, comma o allegato**
- [x] **D**: Filtro per **titolo** e per **allegato**
- [ ] **D** (facoltativo): guide e schede INAIL
- [ ] **F**: Registro fittizio (SQLite) con **≥ 15 dipendenti**: nome, mansione, attrezzature, corsi (tipo, data, validità in anni); casi **in regola, scaduti, in scadenza**

## 3. Traccia A: strumenti minimi (§2.4)

- [x] **D** (logica) + **F** (MCP): `cerca_normativa(query, titolo|allegato, k)`; errori: nessun risultato pertinente, titolo inesistente
- [ ] **F**: `registro_formazione(dipendente)`; errori: dipendente inesistente, nome ambiguo
- [ ] **F**: `calcola_scadenza(data_corso, validita_anni, data_riferimento?)`: stato valido / in scadenza entro 60 giorni / scaduto, giorni residui; errore: date non valide. **Deterministico**
- [ ] **F** (facoltativo): `apri_segnalazione(descrizione, reparto, gravità)` solo previa conferma esplicita

## 4. Traccia A: controlli specifici (§2.5)

- [ ] **F + D**: Ogni articolo citato è presente nei passaggi restituiti da `cerca_normativa`
- [ ] **F**: Se la norma non risponde al quesito, l'assistente lo dichiara
- [ ] **F**: L'assistente specifica che le risposte non sostituiscono la consulenza di un professionista

## 5. Interfaccia web (§5): G

- [ ] Pagina in due aree: a sinistra elenco conversazioni, a destra conversazione selezionata
- [ ] 1. Pulsante "Nuova conversazione"
- [ ] 2. Elenco dalla più recente, con titolo (inizio del primo messaggio); conversazione aperta evidenziata
- [ ] 3. Messaggi utente distinguibili da quelli dell'agente, ordine cronologico
- [ ] 4. Risposte in Markdown (elenchi, grassetto, tabelle); indicatore di attesa; invio bloccato durante l'elaborazione
- [ ] 5. Fonti sotto la risposta: documento, sezione, collegamento
- [ ] 6. (facoltativo) Pannello espandibile con strumenti invocati: argomenti, esito, durata
- [ ] 7. Campo di testo con pulsante di invio; il tasto Invio inoltra il messaggio
- [ ] Persistenza in DB su volume Docker: le conversazioni sopravvivono al riavvio dei container
- [ ] All'agente arriva solo la cronologia della conversazione selezionata
- [ ] Mancata risposta del modello o di un servizio: messaggio di errore nella conversazione, interfaccia utilizzabile
- [ ] (facoltativo) Streaming; rinomina ed eliminazione delle conversazioni

## 6. Consegna (§6): entro il 16 dicembre, Tutti

- [ ] Codice di tutti i componenti + `docker-compose.yml`
- [x] Script di ingestion dei documenti (**D**) e script di generazione del registro (**F**)
- [ ] README: prerequisiti, `.env.example`, comandi di ingestion e avvio, formati concordati
- [ ] Rapporto di valutazione con tabella dei casi di prova e limiti noti ([`rapporto_valutazione.md`](rapporto_valutazione.md))
- [ ] Verifica su macchina "pulita": `docker compose up` seguendo il README
- [ ] Conversazioni distinte e separate, consultabili dopo il riavvio
- [ ] Senza modello attivo l'interfaccia mostra un errore e non si blocca

## 7. Presentazione (§1.4)

Ognuno illustra la propria parte (scelte progettuali, limiti noti, dimostrazione nel sistema integrato)
e **deve saper rispondere su qualsiasi parte del sistema**. Prima della presentazione ciascuno legge
il codice e i README degli altri due componenti.

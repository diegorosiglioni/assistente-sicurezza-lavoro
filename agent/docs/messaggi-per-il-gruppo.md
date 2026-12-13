# Messaggi da mandare al gruppo

## A Gabriele: nomi del registro nelle domande di prova

> Ciao Gabriele, il registro vero è pronto (branch `agent/seed-registro`). Per allineare le domande di
> prova e l'agente finto servono due piccoli cambi nei tuoi file:
>
> 1. **Mario Rossi → Paolo Rossi.** Nel registro "Mario" è solo Mario Bianchi (D007), quindi in
>    `app/strumenti_dev/agente_finto.py` (risposta "ambigua") i due Rossi sono:
>    - Paolo Rossi (saldatore, D003)
>    - Luca Rossi (manutentore, D002)
> 2. **B6-2 in `app/strumenti_dev/domande_di_prova.md`:** il seguito di B6-1 diventa **"Paolo"**
>    (con "Mario" l'agente vero cercherebbe Mario Bianchi). Anche la nota sotto la tabella B6 va
>    aggiornata ("Paolo" invece di "Mario").
>
> Altre informazioni utili per le domande:
> - Bianchi (D007): il corso carrello elevatore è **scaduto** (non "in scadenza (101 giorni)" come
>   nell'agente finto: se vuoi allinea la tabella della risposta "combinato").
> - Anna Verdi (D004, addetta al montaggio): specifica rischio alto **scaduta**, primo soccorso valido.
> - Nessun Neri nel registro: B5-1 e B5-2 danno `DIPENDENTE_INESISTENTE`.
> - **B2-3** ("chi ha corsi in scadenza nei prossimi 60 giorni?") **non è supportata**: abbiamo tagliato
>   lo strumento `elenco_scadenze`. Resta un limite noto nel rapporto di valutazione.
>
> Grazie!

## A Gabriele: healthcheck in `docker-compose.yml` (proposta, da approvare)

> I Dockerfile di `mcp_server` e `agent` hanno già un `HEALTHCHECK` su `GET /health` (Python, senza curl),
> quindi in `docker-compose.yml` basta usare `condition: service_healthy`. Propongo di scriverlo anche
> nel compose, così si legge in un posto solo. Pezzi da cambiare (il resto dei servizi resta uguale):
>
> ```yaml
>   mcp_server:
>     # ... build, env_file, ports, volumes come ora ...
>     depends_on:
>       qdrant:
>         condition: service_started      # l'immagine di Qdrant non ha curl: niente healthcheck
>     healthcheck:
>       test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/health', timeout=2)"]
>       interval: 10s
>       timeout: 3s
>       retries: 3
>       start_period: 15s
>
>   agent:
>     # ... build, env_file, ports, extra_hosts come ora ...
>     depends_on:
>       mcp_server:
>         condition: service_healthy
>     healthcheck:
>       test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8002/health', timeout=2)"]
>       interval: 10s
>       timeout: 3s
>       retries: 3
>       start_period: 10s
>
>   app:
>     # ...
>     depends_on:
>       agent:
>         condition: service_healthy
> ```
>
> Note:
> - `/health` dell'agente risponde `ok` anche con LM Studio spento: così l'app parte comunque e mostra
>   l'errore `MODELLO_NON_DISPONIBILE` nella conversazione (requisito 6.3).
> - `mcp_server` genera il registro al primo avvio nel volume `registro_data` e non lo rigenera ai riavvii.
> - Con `AGENT_SCADENZA_SECONDI=150` l'agente risponde sempre prima dei tuoi 180 s (`TEMPO_ESAURITO`).

## A Gabriele: timeout dell'app a 300 s e indicatore di attesa (13/12, da inviare)

> Ciao Gabriele, abbiamo misurato l'agente vero sul nostro PC (i7-1355U, 16 GB, senza GPU, modello 7B
> in LM Studio solo su CPU). Nei 7 casi di prova del 13/12 le risposte durano da meno di 1 s (domanda
> su un atto esterno, risposta costruita dal codice) a circa 170 s (seguito del caso ambiguo, con il
> modello appena caricato); il caso combinato "Bianchi e carrello" circa 100 s.
>
> Ho aggiornato il contratto e `.env.example` nella PR del contratto (branch
> `docs/contratto-agente-strumenti`):
> - `LLM_TIMEOUT_SECONDI` 60 → **120**, `AGENT_SCADENZA_SECONDI` 150 → **240** (oltre, l'agente
>   risponde con `errore.codice = "TEMPO_ESAURITO"`);
> - il tuo `AGENT_TIMEOUT_SECONDI` 180 → **300**, così l'app riceve sempre la risposta gestita
>   dell'agente prima del suo timeout.
>
> Due richieste per l'app:
> 1. usare `AGENT_TIMEOUT_SECONDI` dal `.env` (300) nel client verso `/chat`, senza valori fissi nel
>    codice;
> 2. un indicatore di attesa mentre l'agente risponde, con un testo tipo "Sto consultando la normativa e
>    il registro: la risposta può richiedere fino a 4 minuti", e il pulsante di invio disattivato fino
>    alla risposta (due richieste insieme rallentano tutto: il modello è uno solo).
>
> Il tuo compose su `app/mock-interfaccia` usa già il mio agente e i healthcheck proposti: l'ho provato
> unendo in locale i branch e non ci sono conflitti. Grazie!

## A Diego: retrieval vero, soglia, dipendenze e caso 4 (13/12, da inviare)

> Ciao Diego, oggi vorrei fare l'integrazione in locale (branch `agent/integrazione`, niente su main).
> Qualche punto:
>
> 1. **Soglia di similarità.** In `main` `.env.example` ha `RETRIEVAL_SOGLIA_PUNTEGGIO=0.35`, sul tuo
>    `retrieval/indicizzazione` 0.45, nel codice il predefinito è 0.35 (commentato come provvisorio).
>    Quale valore usiamo per la demo? Per l'agente conta molto: con una domanda su qualcosa che non è nel
>    decreto, se i passaggi restano sotto soglia `cerca_normativa` dà esito `vuoto` e il modello dichiara
>    che l'informazione non è disponibile (regola 2 del prompt).
> 2. **`retrieval/requirements.txt`.** Il Dockerfile di `mcp_server` lo installa se c'è. Ora ha
>    `qdrant-client>=1.16` e `httpx>=0.27` senza versione fissa; io in `mcp_server/requirements.txt` fisso
>    `qdrant-client==1.20.1` (compatibile con Qdrant v1.20.3). Ti va bene fissare anche tu le versioni
>    (es. `qdrant-client==1.20.1`, `httpx==0.29.0`, le versioni oggi nel container `mcp_server`), così ingest e server MCP installano le stesse?
> 3. **Caso 4 "senza evidenze"** ("Cosa prevede l'accordo Stato-Regioni del 2025 sulla durata dei corsi?").
>    Con il mock il modello attribuiva all'accordo il testo dell'art. 37, comma 2 (che parla di un accordo
>    in Conferenza Stato-Regioni). Ho aggiunto nell'agente una regola deterministica: se la domanda nomina
>    un atto diverso dal D.Lgs. 81/2008, la risposta dice che l'atto non è tra i documenti e mostra i
>    passaggi del decreto come tali. Mi aiuterebbe sapere quale punteggio massimo dà il retrieval vero a
>    questa domanda (e a "Cosa prevede l'art. 2087 del codice civile?"): se resta sotto soglia, è già il
>    retrieval a dare `vuoto`.
> 4. **PR #3.** Risulta già unita in `main` (`retrieval/parsing-normattiva`, merge 0eb1d0e). Se intendevi
>    un'altra PR da rivedere (#9 chunking, #10 o #12 indicizzazione), dimmi quale e la guardo oggi.
> 5. **Per l'integrazione mi servono:** il branch da unire (`retrieval/indicizzazione`, che contiene anche
>    chunking?), il comando esatto dell'ingestion e quanto dura, e il nome esatto del modello di embedding
>    in LM Studio (`text-embedding-bge-m3`?). Sul mio PC bge-m3 non è ancora scaricato: da dove lo prendi?
>
> Grazie!

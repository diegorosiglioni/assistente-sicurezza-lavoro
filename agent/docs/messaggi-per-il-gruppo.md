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

## A Diego: retrieval vero, indice Qdrant, soglia, dipendenze e caso 4 (inviata il 13/12)

Inviata per email a diego.rosiglioni.25@stud.itsaltoadriatico.it. Oggetto: "Integrazione retrieval: indice
Qdrant, soglia, requirements e caso 4".

> Ciao Diego,
>
> vorrei integrare il tuo retrieval vero con agente e server MCP (in locale, su un branch agent/integrazione,
> niente su main). Ho letto il tuo branch retrieval/indicizzazione: il retrieval si aspetta text-embedding-bge-m3
> (gpustack/bge-m3-GGUF, Q8_0, contesto 2048) e l'ho già installato in LM Studio sul mio PC (vettori da 1024,
> funziona).
>
> Ti chiedo cinque cose:
>
> a) Indice Qdrant. Puoi passarmi lo snapshot (o il volume) della collezione dlgs81_2008, con 2.322 punti da
> 1.024 dimensioni? Così lo importo sul mio PC senza rifare gli embedding. Se non è possibile, quanto dura
> l'ingestione sul tuo PC? (Nel README vedo 6 min 40 s con Docker e 8-9 min dall'host: mi confermi?)
>
> b) Soglia di similarità. RETRIEVAL_SOGLIA_PUNTEGGIO vale 0,35 nel .env.example di main e 0,45 sul tuo branch
> retrieval/indicizzazione. Quale usiamo per la demo?
>
> c) Versioni in retrieval/requirements.txt. Ora qdrant-client e httpx sono con >=. Noi nel server MCP usiamo
> qdrant-client==1.20.1 e httpx==0.29.0: puoi fissarle anche tu, così ingest e server MCP installano le stesse?
>
> d) Caso 4 "senza evidenze" (domanda su un atto non presente nei documenti, per esempio "Cosa prevede l'accordo
> Stato-Regioni del 2025 sulla durata dei corsi di formazione?"). Come si comporta il tuo retrieval? Se per la
> soglia restituisce NESSUN_RISULTATO, il caso va bene così. Nell'agente ho comunque aggiunto una regola: se la
> domanda nomina un atto diverso dal D.Lgs. 81/2008, la risposta dice che l'atto non è tra i documenti
> disponibili.
>
> e) Ci sentiamo in videochiamata per integrare? Dimmi un orario stasera o domattina.
>
> Grazie!
> Federica Canton

Nota (13/12, dopo l'invio): l'ingestione l'ho poi fatta sul mio PC con l'immagine `ingest` del suo branch
(6 min 1 s, 2.322 punti da 1.024, metadati corretti), quindi lo snapshot del punto a) non è più indispensabile.

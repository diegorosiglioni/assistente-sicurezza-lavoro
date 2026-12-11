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

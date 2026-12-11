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

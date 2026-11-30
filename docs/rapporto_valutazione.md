# Rapporto di valutazione

> Da compilare tra l'11 e il 14 dicembre, eseguendo i casi sul sistema integrato (`docker compose up`).

## Configurazione della prova

| Voce | Valore |
|---|---|
| Data della prova | |
| Commit di `main` | |
| Modello LLM (LM Studio) | |
| Modello di embedding | |
| Data di vigenza del D.Lgs. 81/2008 | |

## Casi di prova (§6.2)

Almeno un caso per tipologia. Per ogni caso: richiesta, strumenti invocati (con argomenti), risposta
(sintesi), esito (✅ / ⚠️ / ❌) e note.

| # | Tipologia | Richiesta | Strumenti invocati | Risposta (sintesi) | Comportamento atteso | Esito |
|---|---|---|---|---|---|---|
| 1 | Quesito sui documenti | | | | risposta corretta con fonte presente nei risultati della ricerca | |
| 2 | Quesito sui dati | | | | scelta dello strumento corretto con argomenti corretti | |
| 3 | Quesito combinato | "Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? Quali obblighi di formazione prevede la norma per questa attrezzatura?" | | | uso in sequenza di più strumenti e sintesi | |
| 4 | Quesito privo di evidenze nei documenti | | | | dichiarazione di assenza dell'informazione | |
| 5 | Errore o risultato vuoto di uno strumento | | | | segnalazione dell'errore, senza informazioni inventate | |
| 6 | Richiesta ambigua | | | | richiesta di chiarimento all'utente | |
| 7 | Richiesta estranea all'ambito | | | | mancata risposta nel merito, con motivazione | |

## Verifiche dell'interfaccia e dell'avvio (§6.3)

| Verifica | Esito | Note |
|---|---|---|
| `docker compose up` su macchina senza configurazioni preesistenti, seguendo il README | | |
| Conversazioni distinte restano separate | | |
| Conversazioni consultabili dopo il riavvio dei container | | |
| Senza modello (LM Studio spento) l'interfaccia mostra un errore e non si blocca | | |

## Limiti noti e soluzioni adottate o tentate

| Limite | Componente | Caso di prova collegato | Soluzione adottata / tentata |
|---|---|---|---|
| Gli obblighi formativi di dettaglio per il carrello elevatore sono nell'Accordo Stato-Regioni (richiamato dall'art. 73, comma 5), non nel D.Lgs. 81/2008: con il solo decreto nel corpus il dettaglio non è disponibile | retrieval | 3, 4 | |
| | | | |

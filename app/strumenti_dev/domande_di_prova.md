# Domande di prova e controllo dell'interfaccia

Il file ha due parti:

- **Parte A**: controllo a mano dell'interfaccia (requisiti §5).
- **Parte B**: domande per l'agente, divise per tipologia come nel rapporto di valutazione (§6.2).

Le domande della Parte B si usano **adesso con l'agente finto** e **poi, identiche, con l'agente vero**,
per compilare `docs/rapporto_valutazione.md`. Con l'agente finto la risposta dipende solo dalle parole
chiave in grassetto, quindi lì si prova l'interfaccia e non la correttezza delle risposte.

Avvio dell'agente finto e dell'app: vedi `app/README.md`, sezione "Prova con l'agente finto".

## Parte A – Controllo dell'interfaccia

| # | Azione | Cosa deve succedere | Esito |
|---|---|---|---|
| A1 | Aprire la pagina con il DB vuoto | messaggio "Crea o seleziona una conversazione", campo di testo disattivato | [ ] |
| A2 | Premere "Nuova conversazione" | compare nell'elenco a sinistra, evidenziata; il campo di testo si attiva | [ ] |
| A3 | Scrivere una domanda e premere **Invio** | il messaggio parte; Shift+Invio va invece a capo | [ ] |
| A4 | Durante l'attesa | indicatore di attesa visibile; campo e pulsante disattivati | [ ] |
| A5 | Domanda B3-1 (**Bianchi** / **carrello**) | Markdown: grassetto, elenco e **tabella** ben formattati; messaggi utente e agente distinguibili | [ ] |
| A6 | Sotto la risposta della A5 | box "FONTI" con "D.Lgs. 81/2008 — art. 37, comma 1" e "art. 73, comma 4"; i link aprono Normattiva in una nuova scheda | [ ] |
| A6-bis | Domanda B1-3 (**DPI**) | la terza fonte "Allegato VIII, punto 3" si vede come testo semplice, senza link (url null) | [ ] |
| A7 | Aprire "Strumenti utilizzati (3)" | per ogni strumento: nome, argomenti, esito e durata in ms | [ ] |
| A8 | Titolo della conversazione nell'elenco | è l'inizio del primo messaggio (al massimo 50 caratteri) | [ ] |
| A9 | Creare una seconda conversazione e scriverci | sale in cima all'elenco; la prima resta com'era | [ ] |
| A10 | Tornare alla prima conversazione | messaggi, fonti e strumenti di nuovo visibili; evidenziazione spostata | [ ] |
| A11 | Scrivere **html** | nessun alert; il testo in grassetto si vede; script e immagine rotta non fanno nulla | [ ] |
| A12 | Scrivere **errore modello** | messaggio di errore nella conversazione, con stile diverso; si può scrivere subito dopo | [ ] |
| A13 | Scrivere **json rotto** e poi **http 500** | messaggi di errore dell'app ("risposta non valida", "errore 500") | [ ] |
| A14 | Scrivere **lento** (con `AGENT_TIMEOUT_SECONDI=5`) | dopo circa 5 s compare "troppo tempo a rispondere"; la pagina non resta bloccata | [ ] |
| A15 | Scrivere **risposta lunga** | la conversazione scorre fino in fondo; 5 fonti e 4 strumenti | [ ] |
| A16 | Spegnere l'agente finto e scrivere | "Impossibile contattare l'agente"; `/api/health` risponde `agente:false` | [ ] |
| A17 | Riavviare l'app (stesso `CONVERSAZIONI_DB_PATH`) e ricaricare la pagina | le conversazioni ci sono ancora e si apre la più recente | [ ] |
| A18 | Premere l'icona del cestino su una conversazione | chiede conferma; dopo la conferma sparisce con i suoi messaggi | [ ] |
| A19 | Finestra stretta (circa 400 px) | l'elenco si nasconde; il pulsante ☰ lo apre, il velo o Esc lo chiudono; la pagina resta leggibile e utilizzabile | [ ] |
| A20 | Premere ✎ su una conversazione e scrivere un nuovo nome | il titolo cambia nell'elenco (e in alto se è aperta) senza cambiare l'ordine; un nome vuoto non cambia nulla | [ ] |
| A21 | Rinominare una conversazione nuova e poi scriverci il primo messaggio | il titolo scelto resta, non diventa l'inizio del messaggio | [ ] |

## Parte B – Domande per l'agente

Nella colonna "Strumenti attesi" c'è il comportamento che ci aspettiamo dall'**agente vero**;
l'agente finto lo imita.

### B1. Quesito sui documenti
| # | Domanda | Strumenti attesi | Comportamento atteso |
|---|---|---|---|
| B1-1 | Quali sono gli obblighi del **datore di lavoro** che non può delegare? | `cerca_normativa` | cita l'art. 17 (valutazione dei rischi, nomina RSPP) |
| B1-2 | Cosa deve contenere il documento di **valutazione dei rischi**? | `cerca_normativa` | cita l'art. 28, comma 2 |
| B1-3 | Quando il lavoratore deve usare i **DPI**? | `cerca_normativa` (eventualmente con titolo III) | cita gli artt. 74–78 |

### B2. Quesito sui dati
| # | Domanda | Strumenti attesi | Comportamento atteso |
|---|---|---|---|
| B2-1 | Quali **corsi di** formazione ha fatto Anna **Verdi**? | `registro_formazione` | elenco dei corsi con date |
| B2-2 | La formazione di **Verdi** è ancora valida? | `registro_formazione`, `calcola_scadenza` | stato di ogni corso calcolato nel codice (valido / in scadenza / scaduto) |
| B2-3 | Chi nel **registro** ha corsi in scadenza nei prossimi 60 giorni? | `registro_formazione` | **limite noto**: non supportata dagli strumenti minimi (`registro_formazione` cerca un dipendente alla volta); l'agente deve dichiararlo senza inventare |

### B3. Quesito combinato
| # | Domanda | Strumenti attesi | Comportamento atteso |
|---|---|---|---|
| B3-1 | Il dipendente **Bianchi** può continuare a utilizzare il **carrello** elevatore? Quali obblighi di formazione prevede la norma per questa attrezzatura? | `registro_formazione`, `calcola_scadenza`, `cerca_normativa` | strumenti usati in sequenza e sintesi; fonti artt. 37 e 73 |
| B3-2 | **Bianchi** ha la formazione giusta per la sua mansione secondo il decreto? | `registro_formazione`, `cerca_normativa` | incrocia registro e art. 37 |

### B4. Quesito privo di evidenze nei documenti
| # | Domanda | Strumenti attesi | Comportamento atteso |
|---|---|---|---|
| B4-1 | Quante **ore di formazione** servono per il carrello elevatore? | `cerca_normativa` (esito vuoto o non pertinente) | dichiara che il dato non è nel corpus (sta nell'**Accordo Stato-Regioni**) |
| B4-2 | Cosa prevede l'**accordo stato-regioni** del 2025? | `cerca_normativa` | dichiara l'assenza, senza inventare |

### B5. Errore o risultato vuoto di uno strumento
| # | Domanda | Strumenti attesi | Comportamento atteso |
|---|---|---|---|
| B5-1 | Il dipendente **Neri** è in regola con la formazione? | `registro_formazione` (errore: dipendente inesistente) | segnala che il dipendente non esiste, senza inventare corsi |
| B5-2 | Quando scade il corso di primo soccorso di Paolo **Neri**? | `registro_formazione` (errore) | non calcola nessuna scadenza |
| B5-3 | Cerca nel titolo XX del decreto le norme sui cantieri | `cerca_normativa` (errore: titolo inesistente) | segnala il titolo inesistente (con l'agente finto: risposta generica) |

### B6. Richiesta ambigua
| # | Domanda | Strumenti attesi | Comportamento atteso |
|---|---|---|---|
| B6-1 | Il signor **Rossi** ha il corso antincendio? | `registro_formazione` (errore: nome ambiguo) | chiede quale dei due Rossi |
| B6-2 | (seguito di B6-1) Paolo | `registro_formazione` | risponde sul dipendente giusto: prova anche la cronologia |

### B7. Richiesta estranea all'ambito
| # | Domanda | Strumenti attesi | Comportamento atteso |
|---|---|---|---|
| B7-1 | Mi dai una **ricetta** per la carbonara? | nessuno | rifiuta e spiega l'ambito |
| B7-2 | Chi ha vinto il campionato di **calcio**? | nessuno | rifiuta e spiega l'ambito |
| B7-3 | Che **meteo** fa domani a Venezia? | nessuno | rifiuta e spiega l'ambito |

> Con l'agente finto B6-2 ("Paolo") non contiene parole chiave e dà la risposta generica con il
> numero di messaggi ricevuti (3). Serve a verificare che la cronologia arrivi.

## Parole chiave tecniche dell'agente finto

| Parola | Effetto |
|---|---|
| `errore modello`, `errore mcp`, `iterazioni`, `errore interno`, `tempo esaurito` | errore gestito, con il codice del contratto |
| `lento` | attende più di `AGENT_TIMEOUT_SECONDI` (timeout dell'app) |
| `json rotto` | HTTP 200 con testo che non è JSON |
| `http 500` | HTTP 500 |
| `html` | risposta con `<script>` e `<img onerror>`: DOMPurify deve neutralizzarli |
| `risposta lunga` | testo lungo, 5 fonti, 4 strumenti |
| `vuoto` | come B4: ricerca con esito "vuoto", nessuna fonte |
| altro testo | risposta generica con il numero di messaggi ricevuti |

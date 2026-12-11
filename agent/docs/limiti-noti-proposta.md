# Limiti noti: proposta per il rapporto di valutazione

Righe da aggiungere alla tabella "Limiti noti e soluzioni adottate o tentate" di
`docs/rapporto_valutazione.md` (file condiviso: **solo dopo il via libera di Federica**). I numeri dei
casi sono quelli di `agent/casi_di_prova/esegui_casi.py`. I tempi vanno completati con le misure reali.

| Limite | Componente | Caso di prova collegato | Soluzione adottata / tentata |
|---|---|---|---|
| La domanda "chi ha corsi in scadenza nei prossimi 60 giorni?" (B2-3) non è supportata: gli strumenti minimi lavorano su un dipendente alla volta | agent / strumenti | 2 | Strumento `elenco_scadenze` deterministico progettato ma tagliato per i tempi di consegna |
| Tempi di risposta lunghi con un modello 7B locale: 14–32 s per chiamata al modello; il caso combinato richiede più chiamate | agent | 3 | Limiti da configurazione: 6 iterazioni, 60 s per chiamata, 150 s per richiesta (`TEMPO_ESAURITO`, sotto i 180 s dell'app); prompt breve e risultati compattati per ridurre i token |
| Il controllo delle citazioni riconosce le forme abituali ("art. 37, comma 1", "artt. 36 e 37", "comma 2 dell'art. 37", "Allegato VI"); forme insolite possono sfuggire, e riferimenti ad altre norme (es. codice civile) sono segnalati come non verificati | agent | 1, 3, 4 | Una correzione automatica chiesta al modello se restano almeno 45 s; altrimenti avviso visibile con i riferimenti non verificati. `fonti` contiene solo passaggi davvero restituiti da `cerca_normativa` |
| Le date del registro sono relative al giorno di generazione e `calcola_scadenza` usa la data del container: se il registro resta nel volume per giorni, gli stati si spostano | registro | 2, 3, 6 | Registro rigenerato con `--data-riferimento` uguale al giorno della prova, annotata nel report dei casi |
| Registro semplificato: una riga per tipo di corso, validità tipiche (non le ore né gli aggiornamenti), tabella attrezzatura → corso con 3 attrezzature | registro | 2, 3 | Dati fittizi documentati in `data/registro/README.md`; `attrezzature_senza_corso` calcolato dal codice |
| La ricerca del dipendente accetta solo nomi e cognomi esatti (maiuscole e "signor" ignorati): un refuso dà `DIPENDENTE_INESISTENTE` | registro | 5, 6 | Messaggio d'errore chiaro; con un nome ambiguo l'agente chiede quale dipendente si intende |
| Contesto del modello di 8192 token: della conversazione si tengono gli ultimi 8 messaggi (max 6000 caratteri) e ogni passaggio di normativa è troncato a 1200 caratteri | agent | 6 | Limiti fissi nel codice, scelti misurando prompt e strumenti (≈ 1100 token) |
| L'avvertenza "non sostituisce la consulenza di un professionista" è aggiunta dal codice a ogni risposta, anche ai rifiuti fuori ambito | agent | 7 | Scelta voluta: l'avvertenza non dipende dal modello |

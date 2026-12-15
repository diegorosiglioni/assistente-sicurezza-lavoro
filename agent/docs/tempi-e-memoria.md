# Tempi, limiti e memoria sul PC della demo

PC (uguale per tutti e tre): Intel i7-1355U, 16 GB di RAM (15,7 utilizzabili), grafica integrata Intel,
nessuna GPU dedicata. LM Studio con `qwen2.5-7b-instruct-1m` Q4_K_M, contesto 8192, GPU offload 0.
Misure del 12/12 con `agent/strumenti_dev/misura_tempi.py` e `agent/strumenti_dev/velocita_modello.py`.

## 1. Misure del caso Bianchi (B3-1)

| Versione | Prefisso (istruzioni + strumenti) | Chiamate al modello | Durata | Risposta |
|---|---|---|---|---|
| prima delle correzioni (11/12) | ~1480 token | 3 | 243 s | ❌ corso scaduto dato per valido |
| correzioni 1-5 | 1479 token | 2 (21,5 + 91,9 s) | 113,6 s | ⚠️ corretta ma senza citazioni |
| + prompt e risultati compatti (prima stesura) | 1011 token | 3 | 112,6 s | ❌ niente ricerca, articolo inventato, "può continuare" |
| + regole rinforzate, scadenze in parole, esito per attrezzatura | 1086 token | 2 (19,7 + 103,8 s) | **123,7 s** | ✅ "NON può continuare", 3 fonti verificate |
| stessa versione, esecuzione con strumenti in sequenza | 1086 token | 3 (18,8 + 105,2 + 69,2 s) | 193,5 s | ✅ corretta |
| 13/12, prima dei giri sul caso 4 (registro al 13/12) | 1086 token | 2 | 90,5 s | ✅ "NON può continuare", art. 71 e 73 |
| 13/12, 7 casi finali (commit 2ee4e75) | 1086 + regola 2 più lunga | 2 | **98,0 s** | ✅ art. 71, comma 7; art. 73, commi 4 e 5 |

Cosa pesa: la **generazione** (2,6-4,4 token/s) e i token **nuovi** del prompt (15 token/s con offload 0).
Il prefisso uguale a ogni chiamata viene riusato dalla cache di LM Studio: la prima chiamata scende da
~70-100 s (a freddo) a ~10-25 s. La chiamata finale (risposta di ~150 token) resta sui 70-105 s.

### I 7 casi del 13/12 (stack Docker, registro al 2026-12-13)

Prova con il retrieval finto, prima dell'integrazione (report `casi_2026-12-13_0342` tolto perché superato). Prova finale sullo stack integrato con il retrieval vero: `agent/casi_di_prova/risultati/casi_2026-12-13_1900.md` e `casi_2026-12-13_1914.md`.

| Caso | Durata | Strumenti | Esito |
|---|---|---|---|
| 1 Quesito sui documenti | 101,9 s | cerca_normativa | ✅ art. 37, comma 1 |
| 2 Quesito sui dati (Anna Verdi) | 47,6 s | registro + 2 scadenze | ✅ specifica scaduta |
| 3 Combinato (Bianchi) | 98,0 s | cerca + registro + 2 scadenze | ✅ NON può continuare |
| 4 Senza evidenze (accordo 2025) | 89,2 s | cerca_normativa | ⚠️ attribuisce all'accordo il testo dell'art. 37, comma 2 |
| 5 Errore (Neri) | 35,5 s | registro → errore | ✅ |
| 6.1 Ambigua (Rossi) | 139,2 s | registro → errore, 2 calcola_scadenza vuote, registro | ❌ chiede chiarimento ma senza nominare Luca e Paolo |
| 6.2 Seguito ("Paolo") | 105,3 s | registro + 3 scadenze | ✅ antincendio valido |
| 7 Fuori ambito | 18,6 s | nessuno | ✅ |

Durata massima 139 s, sotto la scadenza proposta di 240 s.

## 2. Limiti proposti

| Variabile | Ora | Proposta | Perché |
|---|---|---|---|
| `LLM_TIMEOUT_SECONDI` | 60 → 120 (già proposto) | **120** | la chiamata finale dura 70-105 s |
| `AGENT_MAX_ITERAZIONI` | 6 | **6** | i casi usano 1-3 chiamate; 6 lascia spazio a una correzione |
| `AGENT_SCADENZA_SECONDI` | 150 | **240** | caso combinato 124-194 s misurati; 240 lascia ~45 s di margine sul caso peggiore |
| `AGENT_TIMEOUT_SECONDI` (app, Gabriele) | 180 | **300** | deve restare sopra la scadenza dell'agente (240 + margine di rete e coda) |

Regola che resta vera: `AGENT_SCADENZA_SECONDI` (240) < `AGENT_TIMEOUT_SECONDI` (300), quindi l'app riceve
sempre una risposta gestita (`TEMPO_ESAURITO`) invece di un timeout di rete.

Modifiche da portare nel contratto e in `.env.example` (branch `docs/contratto-agente-strumenti`, file
condivisi, **dopo il via libera di Federica**):

```diff
-LLM_TIMEOUT_SECONDI=60
+LLM_TIMEOUT_SECONDI=120
-AGENT_SCADENZA_SECONDI=150
+AGENT_SCADENZA_SECONDI=240
-AGENT_TIMEOUT_SECONDI=180
+AGENT_TIMEOUT_SECONDI=300
```

e in `docs/contratti.md`, riga di `TEMPO_ESAURITO`: "predefinita 240 s", "inferiore a `AGENT_TIMEOUT_SECONDI`
dell'app (300 s)".

### Testo per Gabriele

> Ciao Gabriele, abbiamo misurato l'agente sul nostro PC (lo stesso per tutti e tre: i7-1355U, 16 GB, senza
> GPU). Con il modello 7B in LM Studio una domanda combinata come "Bianchi e il carrello elevatore" richiede
> 2 chiamate al modello e dura **da 2 a 3 minuti e mezzo** (124-194 s misurati); le domande semplici
> 1-2 minuti. Abbiamo già ridotto il più possibile (prompt più corto, scadenze calcolate dal codice,
> risposte brevi), ma la generazione del modello resta a 3-4 parole al secondo.
>
> Per questo proponiamo:
> - `AGENT_SCADENZA_SECONDI` 150 → **240** (oltre, l'agente risponde `TEMPO_ESAURITO`);
> - il tuo `AGENT_TIMEOUT_SECONDI` 180 → **300**, così l'app riceve sempre la risposta gestita dell'agente
>   prima del suo timeout.
>
> Ti chiedo anche, se puoi, un indicatore di attesa nell'interfaccia che dica che la risposta può
> richiedere fino a 4 minuti. Le modifiche a `.env.example` e al contratto le metto nella PR del contratto,
> così le approvi lì. Grazie!

## 3. Memoria dello stack completo

Misure del 12/12 durante i casi di prova (Docker Desktop su WSL2, senza `.wslconfig`):

| Componente | Memoria | Note |
|---|---|---|
| LM Studio, modello 7B Q4_K_M (contesto 8192) | **4,7 GB** (`llama-server`) + 0,4 GB interfaccia | il blocco più grande |
| bge-m3 per gli embedding (Diego) | ~0,6-1,2 GB (stima, a seconda della quantizzazione) | serve **anche durante la demo**: ogni `cerca_normativa` calcola l'embedding della domanda |
| VM di Docker (vmmem) | 0,9 GB ora; **limite predefinito 7,6 GB** (metà della RAM) | la VM tende a tenersi la memoria usata |
| container: agent 123 MB, mcp_server 53 MB, qdrant 62 MB | ~0,25 GB | con il corpus vero Qdrant crescerà di poco (qualche migliaio di vettori da 1024) |
| app (Gabriele) | ~0,1-0,2 GB (stima) | |
| Windows + Chrome (0,85 GB) + VS Code (0,56 GB) | ~3-4 GB | |

Totale stimato durante la demo: 4,7 + 0,4 + 1 (bge-m3) + 1,5 (Docker) + 3,5 (Windows e programmi) ≈ **11-12 GB**
su 15,7: si sta dentro, ma con 0,6 GB liberi misurati già oggi (senza bge-m3 e senza app) il margine è
piccolo. L'11/12 il sistema ha interrotto i casi di prova per memoria esaurita (con due copie del 7B caricate).

**Rischi**
1. Due copie dello stesso modello in LM Studio (è già successo: `…-1m:2`) → +4,7 GB: esaurimento sicuro.
2. La VM di Docker può arrivare a 7,6 GB (per esempio durante le build delle immagini) e non restituisce
   subito la memoria a Windows.
3. Ingestion (embedding dell'intero decreto) durante la demo: picco di CPU e memoria su LM Studio.

**Raccomandazioni**
1. Creare `C:\Users\<utente>\.wslconfig` e poi `wsl --shutdown` (riavvia Docker Desktop):

   ```ini
   [wsl2]
   memory=4GB
   swap=4GB

   [experimental]
   autoMemoryReclaim=gradual
   ```

   4 GB bastano per i nostri container (~0,5 GB a regime) e per le build; `autoMemoryReclaim` restituisce a
   Windows la memoria non più usata. È un file personale del PC, non della repo: va creato da ognuno.
2. In LM Studio: **una sola istanza** del 7B (controllare con `lms ps` prima della demo), bge-m3 caricato,
   nessun altro modello; disattivare il caricamento automatico ("JIT") di modelli non richiesti.
3. Fare `docker compose build` e l'ingestion **prima** della demo, non durante.
4. Durante la demo: chiudere VS Code e le schede del browser che non servono.

## 4. Righe per il rapporto di valutazione (proposta)

Da aggiungere a `docs/rapporto_valutazione.md` (file condiviso, dopo il via libera).

### Scelta del modello

| Modello (LM Studio, Q4_K_M, contesto 8192, solo CPU) | Prompt (token/s) | Generazione (token/s) | Una tool call | Prova del tool calling (12 richieste × 2) | Esito |
|---|---|---|---|---|---|
| **qwen2.5-7b-instruct-1m** | 15-72 | 2,6-4,4 | 10-25 s (con cache) | **24/24** | **scelto** |
| gemma-4-e2b-it, ragionamento attivo | 101 | 6,7-9,2 | 16-65 s | 24/24 | scartato: 110-480 token di ragionamento a ogni chiamata, lento quanto il 7B |
| gemma-4-e2b-it, `reasoning_effort: none` | 101 | 6,7-9,2 | 4-10 s | 22/24 (soglia) | scartato: rifiuta il registro per "Paolo Rossi", passa titolo e allegato insieme |
| qwen2.5-3b-instruct | 23-28 | 6,3-8,6 | 6-12 s | 20/24 | scartato: sotto soglia (data_riferimento dimenticata, allegato VI scambiato per titolo VIII) |

### Limiti noti sui tempi

| Limite | Componente | Caso di prova collegato | Soluzione adottata / tentata |
|---|---|---|---|
| Sul PC del progetto (solo CPU) il modello genera 2,6-4,4 token/s: una risposta richiede 1-3,5 minuti | agent | 1-7 | Prompt e definizioni ridotti del 32%, prefisso identico per la cache di LM Studio, risposte di max ~120 parole, scadenze calcolate dal codice (una chiamata al modello in meno), strumenti chiamati insieme; limiti portati a 240 s (agente) e 300 s (app) |
| Il modello 7B a volte chiama gli strumenti uno alla volta invece che insieme: il caso combinato passa da 2 a 3 chiamate (124 → 194 s) | agent | 3 | Regola del prompt con un esempio; il limite di 240 s copre anche il caso peggiore misurato |
| Il modello 7B leggeva i giorni negativi come giorni mancanti e rispondeva "può continuare" con il corso scaduto | agent | 2, 3 | Scadenze passate al modello in parole ("SCADUTO il … (40 giorni fa)") ed esito per attrezzatura calcolato dal codice; tabella del registro con gli stati aggiunta dal codice a ogni risposta sui dipendenti |
| Modelli più piccoli più veloci ma meno affidabili nella scelta degli strumenti | agent | – | Confronto misurato (tabella sopra); scelto il 7B per correttezza |
| Memoria: con 16 GB lo stack completo (7B, bge-m3, Docker) lascia poco margine | tutti | – | Limite di memoria per Docker (`.wslconfig`), una sola istanza del modello, build e ingestion prima della demo |

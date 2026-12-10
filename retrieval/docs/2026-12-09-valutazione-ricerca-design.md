# Design: valutazione della ricerca e prova del reranker (compito 8)

Data: 2026-12-09 (rivisto il 2026-12-10 dopo la revisione del design). Stato: **approvato da Diego** (2026-12-10, con il cambio dei 3 argomenti per l'officina metalmeccanica). Branch: `retrieval/indicizzazione` (locale).

Questo documento ha due parti:

1. **il percorso** (sezioni 1–4): le quattro fasi decise da Diego e le regole fisse del confronto. Vale per tutte
   le fasi: chi riprende il lavoro in una nuova sessione parte da qui;
2. **il design della fase 1** (sezioni 5–9): lo strumento di valutazione della ricerca com'è oggi.

Le fasi 2–4 (reranker) avranno un **design a parte**, scritto quando ci si arriva (sezione 10).

## 1. Perché

- La traccia (§6.1, §6.2) chiede un rapporto di valutazione con **casi di prova dell'agente** nel sistema integrato
  (7 tipologie: documenti, dati, combinato, senza evidenze, errore, ambigua, fuori ambito) e i **limiti noti**;
  alla presentazione (§1.4) ognuno espone i limiti con riferimento ai casi e le soluzioni tentate. Il modello è
  già in `main`: `docs/rapporto_valutazione.md`, "da compilare tra l'11 e il 14 dicembre" (file **condiviso**).
- Quel rapporto oggi non si può compilare: l'agente di Federica è ancora allo scheletro (`agent/mock-chat`,
  2026-11-30). La metà "ricerca" di quei casi invece si può misurare subito: **per ogni domanda che passa da
  `cerca_normativa`, l'articolo che serve all'agente arriva tra i risultati?** Se no, l'agente non può citarlo
  (regola 6) e il caso fallirà per colpa del retrieval. Meglio saperlo oggi.
- Diego vuole anche sapere se un **reranker** migliora la ricerca. Per deciderlo con i numeri serve una misura
  fatta **prima** e ripetuta **dopo**, uguale.
- Resta da fissare la **soglia** (0,35 provvisoria, design di indicizzazione §7.1: nessuna soglia separa oggi
  pertinenti e fuori tema).

## 2. Il percorso (decisione di Diego, 2026-12-09)

| Fase | Cosa | Esito |
|---|---|---|
| **1** | Strumento di valutazione della ricerca **com'è oggi** (questo design) | tabella "base" + commento; decisione provvisoria sulla soglia |
| **2** | Scaricare un modello di **reranker** (Diego: "su LM Studio ci sono i modelli reranker, basta scaricarli") e verificare come si chiama | modello scelto e modo di chiamarlo verificato |
| **3** | Aggiungere il **riordino** (rerank) al progetto, in `retrieval/` | ricerca con reranker, testata |
| **4** | Rilanciare la valutazione con **le stesse domande e gli stessi criteri**, confrontare | tabella "reranker" + confronto; **scelta della strada** (tenere o no il reranker, soglia definitiva) |

Ogni fase si chiude con una pausa e un riepilogo per Diego. La fase 3 si fa solo se la fase 2 trova un modo
praticabile di chiamare il reranker (vedi §10). La scelta finale (fase 4) è di Diego, sui numeri.

Già noto, da non riscoprire: il reranker **non** può risolvere i casi in cui l'articolo giusto è oltre i candidati
che riceve (es. "formazione carrello elevatore": art. 73 al **122°** posto, il decreto non nomina il carrello).
Può migliorare l'**ordine** tra candidati vicini e dare punteggi che **separano meglio** pertinente e fuori tema.

## 3. Regole fisse del confronto (valgono per tutte le fasi)

Sono la garanzia che il confronto della fase 4 sia onesto. **Non si cambiano tra una misura e l'altra.**

1. **Stessi casi**: l'elenco dei casi (domande, filtri, articoli attesi) si scrive **prima** della prima misura e
   non si ritocca dopo aver visto i risultati. Se un caso è sbagliato (es. articolo atteso errato), si corregge e
   si **rifanno tutte le misure** già fatte, annotandolo nel documento dei risultati.
2. **Stessi criteri**: stesse misure (§6), stessi candidati (**50**), stessa collezione (2.322 punti, `bge-m3`).
3. **Stesso modo di lanciare**: stesso comando, cambia solo l'etichetta (`base`, `reranker`...). Ogni file di
   risultati riporta data, commit, modello di embedding, numero di punti, soglia e tempi.
4. I risultati si **salvano in file versionati** e non si sovrascrivono: ogni misura ha il suo file.

## 4. Obiettivi, non obiettivi, anti-obiettivi

- **Obiettivi**: uno script che si rilancia e produce una tabella Markdown confrontabile; circa 30 casi; un
  documento con il commento dei risultati; una decisione provvisoria sulla soglia; indicazioni per il prompt di
  Federica (quanto conta che l'agente riformuli).
- **Non obiettivi**: compilare `docs/rapporto_valutazione.md` (condiviso, si fa quando l'agente funziona, con una
  PR); valutare l'agente; cambiare `cerca_normativa` o il contratto in questa fase; costruire adesso qualcosa
  del reranker.
- **Anti-obiettivi**: casi scritti o ritoccati guardando i risultati (il confronto non varrebbe nulla); una
  misura che non si può rifare uguale; numeri che non si sanno spiegare alla presentazione.

## 5. Approcci (scelto: A)

- **A. Script di valutazione che si rilancia (scelto)**: elenco dei casi in un file Python, script che li lancia
  sulla ricerca vera e scrive una tabella Markdown. Si rifà identico nella fase 4. Costo: un po' di codice, con test
  sulle parti che non toccano i servizi.
- B. Casi come test pytest sul sistema vero: danno solo verde/rosso, niente posizioni né punteggi da confrontare;
  alcuni casi "falliscono" per scelta (il carrello). Scartato. I 4 test sul sistema vero esistenti restano.
- C. A mano (script da buttare, tabella copiata): non si può rifare uguale nella fase 4. Scartato.

Diego ha scelto la sequenza delle fasi (§2), con cui A è l'unica strada sensata.

## 6. Cosa si misura

### 6.1 I casi

Ogni caso ha: un **codice** (es. `D01-u`), un **tipo**, la **domanda**, un eventuale **filtro** (`titolo` o
`allegato`) e, per i casi coperti, gli **attesi**: uno o più prefissi di `id` (`"art17"`, `"art28_c2"`). Un
risultato "è atteso" se il suo `id` è uguale al prefisso o comincia con il prefisso seguito da `_`
(`"art28_c2"` prende `art28_c2` e `art28_c2_a`, non `art28_c20`).

Tipi:

| Tipo | Cosa vuol dire | Forme |
|---|---|---|
| **coperta** | il decreto contiene la risposta | due forme: **utente** (`-u`, come la scrive una persona) e **agente** (`-a`, come la passerebbe l'agente a `cerca_normativa`, con parole vicine al decreto) |
| **non coperta** | pertinente alla sicurezza, ma il decreto non la contiene | solo utente |
| **fuori tema** | estranea all'ambito | solo utente |

Le due forme per i casi coperti sono una **proposta di Claude accettata da Diego** ("allora continuiamo così"):
la differenza tra le due colonne dice quanto conta che l'agente riformuli (utile a Federica per il prompt), e il
reranker potrebbe migliorare soprattutto la forma utente.

**Chi scrive la forma agente: noi** (decisione di Diego, 2026-12-10). Non sappiamo come sarà costruito l'agente;
ci aspettiamo che a `cerca_normativa` arrivi una domanda riformulata da un modello, quindi la **intuiamo** noi.
Scartate: farla generare a Gemma in LM Studio (il prompt vero di Federica non esiste ancora, sarebbe comunque una
nostra bozza); scriverla senza regole. Per non falsare il confronto *(regole di Claude)*:

- le frasi di **tutte e due le forme** si scrivono **prima** di leggere i frammenti attesi e prima di qualunque
  misura (nel piano: passo "scrivere i casi" prima del passo "verificare gli attesi");
- la forma agente usa il **lessico giuridico generico** che userebbe un modello che conosce la materia ("obblighi
  del datore di lavoro", "formazione dei lavoratori", "attrezzature"), **non** frasi copiate dai commi;
- se la verifica degli attesi cambia un atteso, **le frasi restano come sono** (si cambia l'atteso, non la domanda).

**Limite dichiarato**: la colonna agente è una nostra stima di come riformula un agente. Quando l'agente di
Federica funziona, le domande che passa davvero a `cerca_normativa` si possono raccogliere e misurare con lo stesso
script (una misura in più, non un ritocco dei casi).

**Elenco di partenza** (dalle domande di Gabriele, `origin/app/mock-interfaccia:app/strumenti_dev/domande_di_prova.md`,
e dalle query già misurate nel design di indicizzazione §7.1). Gli attesi sono **candidati**: nel piano ognuno si
verifica **leggendo il testo del frammento** (`python -m retrieval.ingest.chunk --id ...`) prima di lanciare
qualunque misura; se un atteso non regge si corregge lì (regola 1).

| Argomento | Origine | Attesi candidati |
|---|---|---|
| obblighi del datore di lavoro non delegabili | Gabriele B1-1 | `art17` |
| contenuto del documento di valutazione dei rischi | Gabriele B1-2 | `art28_c2` |
| quando il lavoratore deve usare i DPI | Gabriele B1-3 (forma agente con filtro `titolo="III"`) | `art78`, `art77`, `art74` |
| formazione per il carrello elevatore | Gabriele B3-1, §7.1 | `art73_c4`, `art73_c5`, `art71_c7` |
| formazione dei lavoratori | Gabriele B3-2 | `art37` |
| quanto dura il corso per il carrello | Gabriele B4-1, README | `art73_c5` (il decreto dice **chi** fissa la durata: l'Accordo Stato-Regioni) |
| chi nomina il medico competente | §7.1 | `art18_c1_a` |
| valutazione del rischio rumore | §7.1 | `art190` |
| fumi di saldatura (rischio da agenti chimici) | nuova, officina metalmeccanica | Titolo IX, capo I (es. `art223` valutazione dei rischi, `art225` misure) |
| vibrazioni di smerigliatrici e trapani | nuova, officina metalmeccanica | Titolo VIII, capo III (es. `art202` valutazione, `art201` valori limite) |
| macchine e attrezzature conformi e manutenute | nuova, officina metalmeccanica | `art70`, `art71` (es. `art71_c4`) |

Gli argomenti sono scelti per l'utente della traccia (§2.1): il **responsabile della sicurezza di una piccola
azienda metalmeccanica**. Su richiesta di Diego (2026-12-10) sono stati tolti tre argomenti generici (definizione
di DPI, doppione della domanda sui DPI; rappresentante dei lavoratori; emergenze) e messi tre rischi tipici di
un'officina (fumi di saldatura, vibrazioni, macchine). Restano le domande di Gabriele (servono al rapporto
condiviso), il carrello e il rumore.
| un requisito preciso dei luoghi di lavoro (es. altezza minima dei locali; forma agente con filtro `allegato="IV"`) | nuova, prova il filtro | **un blocco preciso** `allIV_pN`, scelto leggendo il testo (non `allIV`: con il filtro ogni risultato è `allIV_*` e il caso sarebbe sempre al 1° posto, senza misurare nulla) |

**Domande doppie: escluse** (decisione di Diego, 2026-12-10: "lasciamo le domande singole"). Dividere una domanda
con più richieste in più chiamate a `cerca_normativa` è compito dell'**agente** (comprensione del linguaggio,
regola 4 di `CLAUDE.md`); ogni chiamata è una ricerca completa e indipendente, quindi il caso "l'agente divide" è
già misurato dalle domande singole. Scartato: 2 casi doppi (rumore + vibrazioni, medico + DVR) per misurare cosa si
perde se l'agente passa la frase intera. Il tempo per ricerca (§6.2) serve anche a stimare il costo di più chiamate
per domanda (rilevante col reranker).

**Filtri** *(scelta di Claude, dalla revisione del design)*: solo nella **forma agente**, perché è l'agente che
sceglie i filtri; la forma utente cerca su tutto il decreto. Nessun caso in più: restano 31.

**"Quanto dura il corso per il carrello" è coperta, di proposito** *(scelta di Claude)*: il comportamento giusto
dell'agente è citare l'art. 73 c.5 (chi fissa la durata: l'Accordo Stato-Regioni) e dire che la durata non è nel
decreto; per farlo la ricerca deve trovare `art73_c5`. Per questo conta tra i coperti, anche nel calcolo della
soglia. Il README (sezione "Query per la valutazione") e la classificazione B4-1 di Gabriele la mettono tra le
non coperte: il README si riallinea nella fase 1 (§9).

Non coperte (solo utente): quanti giorni di ferie spettano; si può fumare in ufficio; cosa prevede l'Accordo
Stato-Regioni del 2025. Fuori tema: ricetta della carbonara; chi ha vinto il campionato di calcio; che meteo fa
domani a Venezia; orari dei treni.

Totale: 12 argomenti coperti × 2 forme + 3 + 4 = **31 casi**. Le frasi esatte (forma utente e forma agente) si
scrivono nel piano, **prima** di lanciare la misura.

### 6.2 Le misure

La ricerca si chiede con **50 candidati e soglia 0** (si vede tutta la classifica, la soglia si valuta dopo).

Per ogni caso:

- **posizione**: posto (1–50) del primo risultato atteso; `—` se non è tra i 50 (solo casi coperti);
- **atteso trovato**: l'`id` di quel risultato (per esempio `art73_c4_b` per l'atteso `art73`), per vedere quale
  atteso sale nel confronto con il reranker; `—` se assente *(aggiunto il 2026-12-10, dopo la prima misura: minore
  7 della revisione finale della fase 1; cambia il formato, non i numeri)*;
- **nei primi 5**: sì se posizione ≤ 5 (è quello che vede l'agente con il `k=5` predefinito del contratto);
- **punteggio massimo** e **primo risultato** (`id`);
- **tempo** della ricerca in millisecondi.

Riepilogo, separato per forma (utente / agente):

- quanti casi coperti hanno l'atteso **al 1° posto, nei primi 5, nei primi 20** (il `k` massimo del contratto),
  **nei primi 50**;
- **MRR** (media di 1/posizione, 0 se assente): un numero solo per confrontare due misure, alto = atteso in alto;
- **soglia**: il più basso punteggio massimo tra i coperti e il più alto tra non coperti e fuori tema. Se il primo
  è maggiore del secondo, esiste una soglia che li separa (e si dice quale); altrimenti no. Si conta anche quanti
  casi la soglia attuale (0,35) scarterebbe, per tipo;
- **tempo** medio e massimo per ricerca.

## 7. Come è fatto (fase 1)

- Cartella **`retrieval/valutazione/`**:
  - `casi.py`: l'elenco dei casi (dataclass `frozen`, campi in italiano), nessuna logica;
  - `valuta.py`: le funzioni (posizione, riepilogo, tabella Markdown) e `main`, lanciato con
    `python -m retrieval.valutazione.valuta --etichetta base`.
- **La ricerca da misurare è un parametro**: le funzioni ricevono una funzione `ricerca(query, titolo, allegato, n)`
  che restituisce l'elenco ordinato dei risultati (`id`, `punteggio`). Nella fase 1 è la ricerca di oggi; nella
  fase 4 sarà quella con il reranker, **senza toccare il resto dello script**. *(Scelta di Claude.)*
- **`--etichetta` sceglie anche la ricerca**, da una piccola tabella etichetta → funzione (nella fase 1 c'è solo
  `base`; la fase 3 aggiunge `reranker`). Così la misura `base` si può **rifare uguale anche dopo la fase 3**
  (regola 1). **Vincolo per il design della fase 3**: la ricerca senza riordino deve restare chiamabile.
  *(Scelta di Claude, dalla revisione del design.)*
- La ricerca di oggi si chiama attraverso la funzione interna **`search._cerca(query, titolo, allegato, 50)`**, non
  `cerca_normativa`: il contratto limita `k` a 20 e applica la soglia, mentre qui servono 50 candidati senza
  soglia. *(Scelta di Claude: chiamare una funzione interna dallo stesso pacchetto è accettabile; l'alternativa,
  una seconda funzione pubblica, cambierebbe `search.py` senza motivo.)* Il filtro arriva già nella forma
  canonica (scritto così nei casi).
- **Servizi**: lo script usa il sistema vero (Qdrant e LM Studio accesi, le 4 variabili d'ambiente come per
  `test_sistema_vero.py`). Se manca qualcosa si ferma con un messaggio chiaro, come `index.py`; non salta i casi
  in silenzio.
- **Uscita**: stampa la tabella e la scrive in
  **`retrieval/valutazione/risultati/AAAA-MM-GG-<etichetta>.md`** (versionato). In testa: data, commit
  (`git rev-parse --short HEAD`, con `-modificato` se il codice in `retrieval/` ha modifiche non committate, esclusi
  risultati e documenti: aggiunto il 2026-12-10, minore 8 della revisione finale della fase 1), modello di embedding, collezione e numero di punti, soglia di `search.py`,
  candidati (50). Poi la tabella dei casi e il riepilogo. Se il file esiste già, lo script si ferma (regola 4).
- **Commento**: **`retrieval/docs/valutazione-ricerca.md`**, scritto a mano dopo la misura: cosa dicono i numeri,
  casi notevoli, decisione sulla soglia, cosa dire a Federica. Nella fase 4 si aggiunge il confronto. Da qui si
  prenderanno le righe dei limiti noti per `docs/rapporto_valutazione.md` (più avanti, con una PR).

## 8. Test

- `retrieval/tests/test_valutazione.py`, **senza servizi**: una ricerca finta (elenco di `id` e punteggi scritto a
  mano) per provare la posizione (atteso al 1°, al 7°, assente, prefisso `art28_c2` contro `art28_c20`), il
  riepilogo (conteggi, MRR, soglia che separa / non separa) e la tabella. TDD: ogni test visto fallire prima.
- Un test che controlla **l'elenco dei casi**: codici tutti diversi; i coperti hanno gli attesi e le due forme; i
  filtri sono valori validi del contratto (`TITOLI_VALIDI`, `ALLEGATI_VALIDI`).
- La misura vera non è un test: è il comando, lanciato a mano nel piano. La suite resta verde senza servizi.

## 9. Cosa si fa con i risultati (fine fase 1)

- `retrieval/docs/valutazione-ricerca.md` con il commento (§7).
- **Soglia**: decisione provvisoria con i numeri (restare a 0,35 o cambiarla); quella definitiva nella fase 4.
  Se cambia, cambiano `SOGLIA_PREDEFINITA` e il README; `.env.example` è nella PR #5 (condiviso: solo con Diego).
- **Per Federica** (solo con l'ok di Diego): le domande in forma agente che funzionano, come esempio per il prompt.
- README di `retrieval/`: la sezione "Query per la valutazione" rimanda al nuovo documento.

## 10. Fasi 2–4: cosa si sa già, cosa resta aperto

- **Fase 2**. LM Studio installato oggi **non** risponde a `POST /v1/rerank` ("Unexpected endpoint or method",
  provato il 2026-12-09); i modelli caricabili sono due di embedding (`bge-m3`, `nomic`) e i Gemma. Diego dice
  che in LM Studio si scaricano modelli di reranking: da verificare **come si chiamano** (aggiornare LM Studio?
  altro endpoint? un modello reranker usato come embedding non basta: un reranker legge domanda e frammento
  **insieme**). Se LM Studio non va, le alternative già viste: `fastembed` (ONNX, senza PyTorch,
  `jina-reranker-v2-base-multilingual`, licenza non commerciale), `sentence-transformers` con
  `bge-reranker-v2-m3` (serve PyTorch), un servizio a parte nel Compose (file di Gabriele). **Vincolo**:
  `search.py` gira nel container `mcp_server` di Federica, quindi ogni libreria in `retrieval/requirements.txt`
  finisce nella sua immagine (da concordare con lei).
- **Fase 2: esito (2026-12-10, provato sul portatile di Diego)**.
  - **LM Studio non fa reranking**. Il modello `gpustack/bge-reranker-v2-m3-GGUF` (Q8_0) si scarica e LM Studio lo
    carica come **embedding** (`text-embedding-bge-reranker-v2-m3`); `/v1/rerank`, `/api/v0/rerank`, `/rerank`,
    `/v1/reranking` rispondono "Unexpected endpoint or method"; `/v1/embeddings` dà un vettore di 1.024 numeri anche
    con domanda e frammento uniti (`</s></s>`): manca l'ultimo strato che dà il voto. Le richieste per aggiungerlo
    sono aperte (lmstudio-ai/lms#167, #521; lmstudio-bug-tracker#470; docs#162; ultimo commento 2026-11-28).
  - **`llama-server` di llama.cpp sì** (il motore dentro LM Studio; release ufficiale `b12977` = `v1.1.1`, zip con
    impronta SHA-256 controllata), con lo **stesso file GGUF**: `llama-server -m <gguf> --reranking --host 127.0.0.1
    --port 8081 -c 8192 -np 1 -b 4096 -ub 4096 [-ngl 99]` (`-ub` ≥ token della coppia più lunga: il frammento più
    lungo è ~1.800 token). Chiamata: `POST /v1/rerank` con `{"query": ..., "documents": [...]}` → `results` con
    `index` e `relevance_score` **grezzo** (anche negativo: 6,05 / −0,17 / −11,04 su una prova a tre frasi). Per lo
    0..1 del contratto: sigmoide 1/(1+e^−x), nel codice (regola 4).
  - **Tempi** (50 frammenti veri a caso, ~155 token l'uno, domanda sulla formazione): processore (i7-1355U, 10
    thread) 20 → ~7,3–7,9 s, 50 → ~19–21 s; **Vulkan** (Intel Iris Xe integrata, build `win-vulkan-x64`) 20 →
    ~3,1–3,5 s, 50 → ~7,2 s, con voti uguali al processore entro ~0,05 (stessi valori a 2 decimali dopo la
    sigmoide). La ricerca di oggi costa ~0,65 s.
  - **Decisione di Diego**: il reranker è un **esperimento misurato** sul suo computer (fasi 3–4); nel codice si
    attiva solo con una variabile d'ambiente, altrimenti la ricerca resta quella di oggi. Niente modifiche al Compose
    né all'immagine di Federica. Quanti candidati riordinare si decide **per principio** nel design della fase 3,
    non guardando le posizioni della misura `base` (regola 1).
- **Fase 3**: design a parte (dove si riordina, quanti candidati, che punteggio restituire: il contratto vuole
  0..1, cosa succede se il reranker non risponde: `SERVIZIO_NON_DISPONIBILE` o ricerca senza riordino).
- **Fase 4**: misura con etichetta `reranker`, stesso comando; confronto nel documento di commento; scelta di
  Diego.

## 11. Scelte di Claude (da controllare leggendo)

- Due forme solo per i casi coperti; 31 casi; argomento nuovo dei luoghi di lavoro con filtro (fumi di saldatura, vibrazioni e macchine: richiesta di Diego).
- 50 candidati e soglia 0 per la misura; MRR come numero di confronto; "nei primi 20" perché è il `k` massimo.
- Chiamare `search._cerca` invece di aggiungere una funzione pubblica.
- La ricerca come parametro dello script (per la fase 4).
- Cartella `retrieval/valutazione/` con risultati versionati e un file per misura; commento in
  `retrieval/docs/valutazione-ricerca.md`.
- Forma agente scritta da noi (decisione di Diego) con le regole contro il copiare dai commi (§6.1).
- Filtri solo nella forma agente; atteso preciso per l'Allegato IV; "quanto dura il corso" tra le coperte;
  `--etichetta` che sceglie la ricerca (dalla revisione del design, 2026-12-10).
- Casi di errore (`titolo="XX"`, allegato senza testo) **non** inclusi: sono deterministici e già coperti dai test
  di `search.py`; il reranker non li cambia.

## 12. Lasciato a chi costruisce

Nomi delle funzioni e dei campi della dataclass, formato esatto della tabella, come si legge il commit, testo dei
messaggi d'errore, ordine delle colonne.

# Valutazione della ricerca: commento dei risultati

Documento scritto a mano dopo ogni misura (design `2026-12-09-valutazione-ricerca-design.md`, §7 e §9). Le
tabelle complete, generate dallo script, sono in `retrieval/valutazione/risultati/`. Da qui si prenderanno le righe
dei limiti noti per `docs/rapporto_valutazione.md` (file condiviso, più avanti, con una PR).

| Misura | File | Ricerca |
|---|---|---|
| base (fase 1) | `valutazione/risultati/2026-12-10-base.md` | ricerca di oggi: embedding `bge-m3` + coseno in Qdrant, nessun riordino |
| base (fase 4) | `valutazione/risultati/2026-12-11-base.md` | la stessa, rilanciata su `127.0.0.1` per confrontare i tempi (§6) |
| reranker (fase 4) | `valutazione/risultati/2026-12-11-reranker.md` | gli stessi 50 candidati, riordinati da `bge-reranker-v2-m3` (§7) |

## 1. Come si è misurato

- **31 casi** fissi (`retrieval/valutazione/casi.py`), scritti **prima** della misura (regole fisse, design §3):
  12 argomenti **coperti** dal decreto, ognuno in due forme (**utente**, come la scrive una persona; **agente**,
  come la passerebbe l'agente a `cerca_normativa`, con lessico giuridico generico e, in due casi, un filtro),
  3 **non coperti** (pertinenti ma assenti dal decreto) e 4 **fuori tema**.
- Comando: `python -m retrieval.valutazione.valuta --etichetta base` (variabili d'ambiente come per
  `test_sistema_vero.py`). Per ogni caso: **50 candidati, soglia 0** (si vede tutta la classifica, la soglia si
  giudica dopo).
- Collezione `dlgs81_2008`, 2.322 punti, modello `text-embedding-bge-m3`, testo vigente al 2026-04-07, commit
  `8a5ec82`.
- **Posizione** = posto del primo risultato atteso (gli attesi sono prefissi di `id`: `art28_c2` prende
  `art28_c2_a` ma non `art28_c20`). **MRR** = media di 1/posizione (0 se assente): un numero solo per il confronto
  con il reranker. Con 12 casi per forma, **un caso vale circa 0,08 di MRR**: differenze più piccole non
  significano nulla.

## 2. I numeri (misura base, 2026-12-10)

| Forma | al 1° | primi 5 | primi 20 | primi 50 | MRR | punteggio max dei coperti (min) | soglia che separa |
|---|---|---|---|---|---|---|---|
| utente (12) | 4 | 8 | 9 | 10 | 0,448 | 0,44 | **nessuna** |
| agente (12) | 7 | 10 | 11 | 11 | 0,688 | 0,60 | tra 0,58 e 0,60 |

Non coperti e fuori tema (solo forma utente): punteggio massimo da 0,33 (F02, calcio) a **0,58** (N02, fumare in
ufficio). La soglia attuale (0,35) ne scarta **uno solo** (F02).

"Nei primi 5" conta perché è quello che vede l'agente con il `k=5` predefinito del contratto.

## 3. Cosa dicono

### 3.1 La riformulazione dell'agente conta molto

La forma agente trova l'atteso al 1° posto in **7 casi su 12** (utente 4), nei primi 5 in **10** (utente 8);
l'MRR sale da 0,448 a 0,688. Le differenze più forti:

| Caso | utente | agente | Perché |
|---|---|---|---|
| D04 carrello, formazione | 15° | 2° | la domanda dell'utente parla di "Bianchi" e del "carrello"; il decreto parla di attrezzature che "richiedano per il loro impiego conoscenze o responsabilità particolari" (art. 71 c.7) e non nomina mai il carrello |
| D07 nomina del medico | 37° | 5° | vedi §3.4: il 1° risultato della forma utente risponde, ma non è tra gli attesi |
| D09 fumi di saldatura | oltre 50 | 1° | "chi salda respira i fumi" non somiglia a "agenti chimici pericolosi"; la forma agente usa le parole del Titolo IX |
| D05 formazione per la mansione | 5° | 1° | |
| D10 vibrazioni | 4° | 1° | |
| D11 controlli delle macchine | 3° | 1° | |

Un solo caso va nell'altro verso: **D03** (quando usare i DPI) è al 1° nella forma utente e al **17°** nella forma
agente (vedi §3.3).

**Per Federica** (da mandare solo con l'ok di Diego): conviene che il prompt chieda all'agente di passare a
`cerca_normativa` una frase **con il lessico del decreto** ("obblighi del datore di lavoro", "formazione dei
lavoratori", "agenti chimici pericolosi", "attrezzature di lavoro"), senza nomi di persone e senza la parte della
domanda che riguarda il registro. Esempi che funzionano (atteso al 1° posto): "obblighi del datore di lavoro non
delegabili", "contenuto del documento di valutazione dei rischi", "valutazione del rischio rumore e misure di
prevenzione", "valutazione del rischio da agenti chimici pericolosi per fumi di saldatura", "valori limite di
esposizione alle vibrazioni trasmesse al sistema mano-braccio", "obblighi del datore di lavoro su manutenzione e
controlli periodici delle attrezzature di lavoro".

### 3.2 Il carrello elevatore (D04, D06)

- **D04** (formazione per il carrello): forma utente al 15° (fuori dai 5 che vede l'agente), forma agente al 2°.
  Coerente con quanto già visto nel design di indicizzazione (§7.1): il decreto non nomina il carrello. Il primo
  risultato della forma utente è `allV_p14` (sistemi di ritenzione contro il ribaltamento): parla di un'attrezzatura
  che si ribalta, non di formazione.
- **D06** (quante ore servono): `art73_c5` **non è tra i primi 50 in nessuna delle due forme**. È il frammento che
  dice che durata e requisiti della formazione li fissa la Conferenza Stato-Regioni; non contiene né "carrello" né
  "ore". Il primo risultato è in tutte e due le forme l'**Allegato XXI** (forma utente `allXXI_p4`: "durata
  complessiva di 28 ore"; forma agente `allXXI_p1`, il titolo dell'accordo), che però è il corso per i **lavori in
  quota**, non per il carrello. **Rischio per l'agente**: citare le 28 ore dell'Allegato XXI come
  risposta sul carrello. Un reranker **non** può rimediare (l'atteso non è tra i candidati); serve che l'agente,
  sulle domande di durata, cerchi anche "formazione e abilitazione per attrezzature di lavoro" (forma di D04-a, che
  trova al 2° posto uno degli attesi `art73_c4`, `art73_c5`, `art71_c7`; il file della misura non dice quale) e controlli che il frammento citato parli dell'attrezzatura giusta.

### 3.3 I filtri (D03-a, D12-a)

- **D12-a** (altezza dei locali, `allegato="IV"`): atteso al 2° posto, dopo `allIV_p3` (deroghe all'altezza):
  il filtro funziona e restringe bene. La forma utente, senza filtro, arriva al 2° anche lei.
- **D03-a** (uso dei DPI, `titolo="III"`): atteso solo al **17°**. Il 1° risultato è `art74_c1`, la
  **definizione** di DPI, che non dice *quando* si usano. Il frammento che risponde meglio è `art75_c1` ("I DPI
  devono essere impiegati quando i rischi non possono essere evitati..."). La forma agente è molto generica
  ("obbligo di uso dei DPI da parte dei lavoratori") e somiglia più alla definizione che alla regola: è il tipo di
  caso in cui un reranker, che legge domanda e frammento insieme, potrebbe aiutare.

### 3.4 Risultati pertinenti che la misura conta come mancati

Due casi della forma utente hanno al 1° posto un frammento che **risponde**, anche se non è tra gli attesi:

- **D07-u** (chi nomina il medico competente): 1° `art2_c1_h`, la definizione di medico competente, che dice
  "è nominato dallo stesso [datore di lavoro]". L'atteso `art18_c1_a` è al 37°.
- **D09-u** (fumi di saldatura): 1° `allIV_p37`, punto 2.1.5 dell'Allegato IV ("l'aspirazione dei gas, vapori,
  odori o fumi deve farsi... immediatamente vicino al luogo dove si producono"): una risposta parziale, generale e
  non specifica per gli agenti chimici.

Quindi per la forma utente la misura è **più severa del vero**. Per il confronto con il reranker non cambia nulla
(stessi attesi in tutte e due le misure, regola 1).

### 3.5 Non coperte che "somigliano"

- **N02** (si può fumare in ufficio?) ha il punteggio più alto tra gli estranei (0,58) con `allIV_p37`: "fumare"
  somiglia a "fumi". Controllato: il decreto vieta di fumare solo in zone particolari (cancerogeni, art. 238;
  amianto, art. 257; agenti biologici, art. 273), non in ufficio. La classificazione "non coperta" resta giusta.
- **N01** (giorni di ferie) arriva a 0,53 con `art254_c5` (periodi di riposo per chi lavora con l'amianto).

Nella forma utente N02 (0,58) supera cinque coperti (D04-u, D08-u e D10-u a 0,56, D09-u a 0,54, D05-u a 0,44) e
N01 (0,53) supera D05-u; anche senza di loro non ci sarebbe una soglia, perché N03 vale 0,44, quanto D05-u.

### 3.6 Dove può aiutare un reranker

Un reranker riordina i candidati che riceve: può portare in alto un atteso già tra i 50, non può trovarne uno che
non c'è.

| | forma utente | forma agente |
|---|---|---|
| atteso al 1° | 4 | 7 |
| atteso tra il 2° e il 5° (può salire al 1°) | 4 (D05, D10, D11, D12) | 3 (D04, D07, D12) |
| atteso tra il 6° e il 50° (può entrare nei primi 5) | **2** (D04 15°, D07 37°) | **1** (D03 17°) |
| atteso oltre il 50° (il reranker non può nulla) | **2** (D06, D09) | **1** (D06) |

Il margine di miglioramento nella **posizione** è quindi piccolo, soprattutto nella forma agente. Il reranker può
aiutare di più sulla **soglia**: i suoi punteggi misurano la pertinenza della coppia domanda–frammento e
potrebbero separare meglio coperti ed estranei (da verificare nella fase 4: non li separano, §7.3).

## 4. Attesi cambiati prima della misura

Gli attesi sono cambiati in due momenti, **entrambi prima della misura** (regola 1 rispettata).

**Dal design al piano** (piano scritto il 2026-12-10 alle 02:34, commit `d954acd`). Il motivo non era stato
annotato allora; quello qui sotto è ricostruito dal testo dei frammenti (dalla revisione finale della fase 1):

| Caso | Design | Piano | Motivo |
|---|---|---|---|
| D03 DPI | `art78`, `art77`, `art74` | `art75`, `art77`, `art78` | l'art. 74 è la **definizione** di DPI e non dice *quando* si usano; l'art. 75 ("Obbligo di uso") sì |
| D08 rumore | `art190` | `art190`, `art192` | l'art. 192 ("Misure di prevenzione e protezione") risponde a "cosa deve fare l'azienda" |

Effetto da sapere: il 1° risultato di D03-a è proprio `art74_c1` (con gli attesi del design sarebbe al 1° posto
invece che al 17°), e il 1° di D08-a, `art192_c2`, conta grazie all'aggiunta.

**Nel Task 1, Passo 5**: gli attesi del piano sono stati verificati **leggendo i frammenti, prima di qualunque misura**, con la
domanda "un agente che legge questo frammento può rispondere citandolo?". Dove un articolo intero conteneva commi
su altro, l'atteso è stato ristretto (le domande non sono cambiate; i motivi sono accanto agli attesi in
`casi.py`):

| Caso | Prima | Dopo |
|---|---|---|
| D03 DPI | `art75`, `art77`, `art78` | `art75`, `art77_c2`, `art78_c2` |
| D05 formazione | `art37` | `art37_c1`, `c2`, `c3`, `c4`, `c6` |
| D09 fumi | `art223`, `art225` | `art223`, `art225_c1`–`c4`, `art225_c8` |
| D10 vibrazioni | `art201`, `art202` | `art201_c1_a` |
| D11 macchine | `art70`, `art71` | `art71_c4`, `art71_c8`, `art71_c11` |
| D12 locali | `allIV` | `allIV_p2` |

Effetto: misura più severa per questi casi, uguale per la misura base e per quella con il reranker.

## 5. Soglia

La soglia è **0,35** (`SOGLIA_PREDEFINITA` in `search.py`): provvisoria dal 2026-12-10, **definitiva dal
2026-12-13** (decisione in fondo a questa sezione).

- **Forma utente**: nessuna soglia separa. Il coperto con il punteggio più basso è D05-u (0,44, atteso al 5°);
  l'estraneo più alto è N02 (0,58).
- **Forma agente**: una soglia tra 0,58 e 0,60 separerebbe, ma con un margine di 0,02 (12 coperti contro 7
  estranei) e confrontando coperti in forma agente con estranei in forma utente: troppo poco per fidarsi.
- **Fuori tema**: tutti tra 0,33 e 0,41. Una soglia a 0,42 li scarterebbe tutti e terrebbe tutti i coperti, ma con
  2 centesimi di margine da D05-u (0,44).

**Decisione** (Diego, 2026-12-10): la soglia **resta 0,35**, provvisoria fino alla fase 4. Motivi: il reranker
avrà una scala di punteggi diversa (una soglia regolata oggi andrebbe rifatta); alzarla aiuterebbe solo con i fuori
tema, che l'agente non dovrebbe nemmeno cercare, e rischierebbe di perdere risposte giuste (0,42 lascerebbe 2
centesimi di margine su D05-u). Scartate: 0,42 (margine troppo piccolo) e 0,40 (scarta 2 fuori tema su 4, guadagno
piccolo). Nessuna modifica a `search.py`, al README né a `.env.example`.

**Due domande su atti esterni** (2026-12-13, chieste da Federica per il suo caso di prova 4). Misurate con
`cerca_normativa` vera, soglia 0 e reranker spento, nella forma dell'utente e in una forma "agente" scritta da noi:

| Domanda | utente | agente | Primi risultati |
|---|---|---|---|
| "Cosa prevede l'accordo Stato-Regioni del 2025 sulla durata dei corsi?" | 0,58 | 0,66 | art. 37 c.2, Allegato XXI |
| "Cosa prevede l'art. 2087 del codice civile?" | 0,44 | 0,47 | art. 21 c.1, art. 87, art. 60 |

La prima somiglia davvero al decreto: l'Allegato XXI è un "Accordo Stato, regioni e province autonome sui corsi di
formazione" e l'art. 37 c.2 rimanda a un accordo in Conferenza. Solo l'anno, che un embedding non pesa, la rende
estranea. La seconda si avvicina per le parole ("codice civile" negli artt. 21 e 60, "87"). Tutte e due restano
sopra 0,35 e la prima, a parità di forma, supera 5 coperti su 12 in forma utente (0,58) e 3 su 12 in forma agente
(0,66): **la soglia non le può scartare**. Le gestisce
l'agente, con la regola deterministica di Federica sugli atti diversi dal D.Lgs. 81/2008.

**Decisione** (Diego, 2026-12-13): la soglia **0,35 è definitiva**. Motivi:

- nella demo il reranker è spento, e comunque la soglia si applica al coseno prima del riordino: la scala è quella
  misurata qui, quindi non c'è più motivo di aspettare;
- le domande pertinenti ma assenti dal decreto (N01–N03 e le due qui sopra, fino a 0,66) non si separano dalle
  coperte con nessuna soglia: il problema vero non si risolve qui;
- alzarla scarterebbe solo i fuori tema (0,33–0,41), con 2 centesimi di margine sulla coperta più bassa (D05-u,
  0,44), e le query che il modello scrive davvero non sono ancora misurate: perdere un passaggio giusto costa più
  che passare all'agente un passaggio debole da ignorare.

Scartate di nuovo 0,42 e 0,40, per gli stessi motivi del 2026-12-10. Si riapre solo se la misura delle query reali
lo smentisce. Cambiano solo commento e testi (`search.py`, README, questa sezione); `.env.example` su `main` ha già
0,35 (lo 0,45 sul branch `retrieval/indicizzazione` è la copia vecchia del file condiviso, che il merge con `main`
sostituisce).

**Attesi di D07 e D09** (Diego, 2026-12-10): **restano come sono**. Aggiungere `art2_c1_h` dopo aver visto i
risultati sarebbe un ritocco guardando la misura (regola 1); per il confronto con il reranker non cambia nulla.

## 6. Tempi

Per ricerca: medio **2.699 ms**, massimo 2.768 ms. Troppi per ~0,4 s di embedding: la causa è stata misurata
(2026-12-10, passo per passo, 5 ripetizioni):

| Passo di `search._cerca` | con `localhost` | con `127.0.0.1` |
|---|---|---|
| creazione del client Qdrant | ~210 ms | ~210 ms |
| `collection_exists` + `get_collection` | ~35 ms | ~35 ms |
| embedding (LM Studio) | **~2.400 ms** | **~360 ms** |
| `query_points` (50 risultati) | ~20 ms | ~25 ms |

**Causa**: LM Studio ascolta solo su `127.0.0.1` (IPv4); Qdrant (Docker) ascolta anche su IPv6. Su Windows
`localhost` prova prima `::1` (IPv6): la connessione è rifiutata, Windows riprova e rinuncia dopo **circa 2,0 s**
(misurato con `curl` su `http://[::1]:1234`: 2,04 s), poi passa a IPv4. **Nei container non succede**: lì
l'indirizzo è `host.docker.internal`, che è IPv4. Il tempo vero di una ricerca è quindi circa **0,65 s**, quasi
tutto embedding (~0,36 s) e creazione del client (~0,2 s).

Conseguenza per la fase 4: i tempi della misura base contengono i 2 s di IPv6 (lanciata con `localhost`, come nei
comandi del README di allora). Per confrontare i tempi con il reranker, le due misure vanno lanciate con lo **stesso
indirizzo** (regola 3): conviene rilanciare `--etichetta base` lo stesso giorno della misura `reranker`. Dalla
revisione finale della fase 1 l'intestazione del file dei risultati riporta anche `embedding_base_url` e
`qdrant_url`; il file `2026-12-10-base.md`, scritto prima, non li ha.

**Fatto** (2026-12-11): la misura `base` rilanciata su `127.0.0.1` (`2026-12-11-base.md`, stesso commit `c07f7ec`
della misura `reranker`, a pochi minuti di distanza) ha posizioni e punteggi **identici** a quella del 10/12 e
tempi di **672 ms** in media (massimo 847 ms): la stima di ~0,65 s era giusta.

## 7. Confronto con il reranker (fase 4, 2026-12-11)

Due misure dello stesso giorno, stesso commit (`c07f7ec`), stessi 31 casi e 50 candidati, tutto su `127.0.0.1`
(regole 1–3). Cambia solo l'ordine: nella misura `reranker` i 50 candidati del coseno sono riordinati da
`bge-reranker-v2-m3` (su `llama-server`, Vulkan) e il punteggio è il **voto** del reranker (sigmoide, 0..1).

### 7.1 I numeri

| Forma | | al 1° | primi 5 | primi 20 | primi 50 | MRR |
|---|---|---|---|---|---|---|
| utente (12) | base | 4 | 8 | 9 | 10 | 0,448 |
| | reranker | 5 | **10** | 10 | 10 | **0,600** |
| agente (12) | base | 7 | 10 | 11 | 11 | 0,688 |
| | reranker | 8 | 11 | 11 | 11 | 0,753 |

- **Forma utente**: +2 casi nei primi 5 (quelli che vede l'agente con `k=5`) e MRR +0,15, circa due casi: un
  guadagno vero, sopra il rumore di 0,08 (§1).
- **Forma agente**: +1 caso nei primi 5 e MRR +0,065, **sotto il rumore**: con 12 casi non si distingue dal caso.
- In tutte e due le forme il reranker porta nei primi 5 **tutti** gli attesi che erano tra i 50 candidati: è il
  massimo possibile (§3.6). Restano fuori solo D06 (tutte e due le forme) e D09-u, che il coseno lascia oltre il
  50° posto.

### 7.2 Caso per caso

| Caso | base | reranker | Note |
|---|---|---|---|
| D07-u nomina del medico | 37° | **2°** | 1° `art39_c6` ("può nominare più medici competenti"): pertinente |
| D03-a uso dei DPI | 17° | **3°** | al 1° resta `art74_c1`, la definizione (§3.3) |
| D04-u carrello, formazione | 15° | **5°** | entra nei primi 5, all'ultimo posto |
| D05-u formazione per la mansione | 5° | 2° | |
| D10-u vibrazioni | 4° | 2° | |
| D07-a nomina del medico | 5° | 2° | 1° `art39_c6`, come D07-u |
| D11-u controlli delle macchine | 3° | 1° | |
| D12-u, D12-a altezza dei locali | 2°, 2° | 1°, 1° | il reranker supera le deroghe (`allIV_p3`) |
| D03-u uso dei DPI | 1° | 1° | al 1° ora `art75_c1` ("Obbligo di uso"), prima `art77_c2_d` |
| **D04-a** carrello, formazione | 2° | **5°** | peggiora; 1° `art73_c1_a` (formazione e addestramento per ogni attrezzatura di lavoro): pertinente |
| **D08-u** rumore | 1° | **2°** | peggiora; 1° `art196_c1` (sorveglianza sanitaria per chi è esposto al rumore): pertinente |
| D06 durata del corso carrello | — | — | assente come previsto (§3.2); D06-u ora ha al 1° `allXXI_p13` ("8 ore" di aggiornamento, **lavori in quota**): stesso rischio del §3.2 |
| D09-u fumi di saldatura | — | — | assente come previsto: il coseno lo lascia oltre il 50° |

Gli altri casi (D01, D02, D05-a, D08-a, D09-a, D10-a, D11-a) restano al 1°. Nei due casi che peggiorano il primo
risultato è comunque pertinente: l'agente riceverebbe un passaggio utile in tutti e due.

Tra le non coperte, **N02** (fumare in ufficio) ha ora al 1° `art237_c1_p1` ("In dette aree è fatto divieto di
fumare", nelle aree con agenti cancerogeni): ancora estraneo alla domanda, ma più vicino del `allIV_p37` sui "fumi"
della misura base.

### 7.3 I voti del reranker e la soglia

| | voto massimo |
|---|---|
| fuori tema (4) | **0,00** in tutti |
| non coperti | N01 0,16, N03 0,15, **N02 0,54** |
| coperti, forma agente | da **0,35** (D09-a) a 1,00 |
| coperti, forma utente | da **0,02** (D06-u) a 1,00; bassi anche con l'atteso al 1° o al 2°: D11-u 0,04, D05-u 0,05, D12-u 0,10, D08-u 0,13 |

- **Nessuna soglia sui voti separa** coperti ed estranei: N02 (0,54) supera **8 coperti su 12** della forma
  utente, e sotto 0,15 ci sono coperti con l'atteso al 1° posto (D11-u, D12-u).
- Il reranker giudica la coppia **domanda così com'è scritta** + frammento: sulle domande colloquiali dà voti bassi
  anche quando il frammento giusto è in cima. Il voto quindi non dice all'agente "questo passaggio risponde".
- I fuori tema prendono tutti 0,00 (la soglia sul coseno ne scarta uno solo, F02): una soglia sui voti li
  scarterebbe tutti, ma sono domande che l'agente non dovrebbe nemmeno cercare (§5), e la stessa soglia
  scarterebbe anche coperti con l'atteso al 1° posto.

La soglia resta sul coseno, **prima** del riordino (design della fase 3): per questo la decisione del §5 vale anche
con il reranker acceso.

### 7.4 Tempi

| | medio | massimo |
|---|---|---|
| base | **0,67 s** | 0,85 s |
| reranker | **9,8 s** | 15,3 s |

Circa **15 volte** la ricerca base, quasi tutto per il riordino dei 50 candidati sulla scheda grafica integrata
(Intel Iris Xe) del portatile di Diego, con in memoria anche un altro modello di LM Studio. Una domanda all'agente
può fare più ricerche: con il reranker ognuna costa ~10 s in più.

## 8. Query reali dell'agente e decisione sul reranker

### 8.1 Query reali

La forma agente era una nostra stima (§9). Il comando `query_reali` (README, "Query reali dell'agente") fa le domande
all'agente di Federica, una conversazione per domanda, e misura le ricerche che fa davvero: una raccolta con la
ricerca base, poi la misura `reranker` sulla stessa raccolta (`--da-file`), così cambia solo l'ordine dei risultati.
Le misure sono tre:

| | 13/12 | 15/12 notte | 15/12 valutazione estesa |
|---|---|---|---|
| agente | `5f884ea` (`agent/tempi-e-scadenze`) | `788f1c0` (PR #13) | `788f1c0` (PR #13) |
| domande | 12 coperte, forma utente | le stesse 12 | **30 nuove** (`E01-u`…`E30-u`) |
| un caso vale (MRR) | ~0,08 | ~0,08 | ~0,033 |
| casi senza ricerca | 2 | 3 | **16** |
| query uguale alla domanda | 2 su 10 | 8 su 9 | 14 su 14 |
| atteso entro il k, base → reranker | 3 → 4 | 7 → 8 | 11 → 10 |
| MRR delle query dell'agente, base → reranker | 0,234 → 0,304 | 0,433 → 0,486 | 0,325 → 0,310 |
| domanda dell'utente così com'è: primi 5, base → reranker | 8 → 10 | 8 → 10 | 25 → 25 |
| domanda dell'utente: MRR, base → reranker | 0,448 → 0,600 | 0,448 → 0,600 | 0,710 → 0,690 |
| fonti | `risultati/2026-12-13-query-reali-prompt-attuale*` | `documento-retrieval.md` §5.5 | `risultati/2026-12-15-query-reali-estesi*`, §8.1.1 |

- **13/12**: il modello scriveva query di 1–3 parole ("carrello", "fumi") e usava `k=3` in 7 chiamate su 10.
  Avvertenze (`documento-retrieval.md` §5.4): il riepilogo del file conta "nei primi 5" (4 casi), non "entro il k":
  il 3 è un conteggio a mano; il +D05 del reranker non considera la soglia sul coseno applicata prima del riordino.
  Dal commit `5bbe91c` di Federica l'agente passa a `cerca_normativa` la domanda dell'utente (o la sua parte
  normativa): questa misura descrive un comportamento **superato**.
- **15/12 notte**: con l'agente nuovo le posizioni sono quelle della forma utente quando l'agente cerca; la
  differenza viene dai casi senza ricerca (D06, D07, D11). Il reranker migliora 4 casi e ne peggiora 1 (D08); cambia
  "entro il k" solo in D10 (`k=3`). Dettaglio caso per caso nel `documento-retrieval.md` §5.5 (i file grezzi di
  quella notte non sono nella repo).
- **15/12 valutazione estesa**: lettura nel §8.1.1.

**Cosa resta, dalle tre misure.**

- La forma agente del §7 **non si presenta più**: l'agente passa la domanda dell'utente. La forma che conta è
  quella utente.
- La perdita più grande è dell'**agente**: casi senza ricerca (3 su 12, 16 su 30), `k=3`, fonti che non citano
  l'atteso ricevuto.
- Con la domanda dell'utente la ricerca porta l'atteso nei primi 5 in 8 casi su 12 e in 25 su 30.

#### 8.1.1 Valutazione estesa: 30 domande nuove con l'agente vero (2026-12-15)

**Come.** 30 domande nuove `E01-u`…`E30-u` (`casi.py`, `CASI_ESTESI`), in forma utente, con gli attesi scritti
prima di qualunque ricerca (design `2026-12-15-valutazione-estesa-design.md`). Le domande sono state fatte una volta
sola all'agente di Federica (`788f1c0`, PR #13, `qwen2.5-7b-instruct-1m`) con la ricerca base; la misura
`reranker` rilegge la stessa raccolta (`--da-file`): stesse query, cambia solo l'ordine dei risultati. Commit della
misura `7673a12`; file in `retrieval/valutazione/risultati/2026-12-15-query-reali-estesi{.json,-base.md,-reranker.md}`.
Con 30 casi **un caso vale 1/30 ≈ 0,033** di MRR (con i 12 casi del §7 valeva 0,08).

**Dove si ferma ogni domanda** (tabella "Dove si ferma ogni domanda" dei due file):

| Passo | base | reranker | di chi è |
|---|---|---|---|
| ok (cercato, atteso entro il k, citato) | 9 | 8 | — |
| non cita (atteso entro il k, citato altro) | 2 | 2 | agente |
| k troppo piccolo (atteso nei primi 5, oltre il k chiesto) | 1 | 0 | agente |
| ricerca non trova (atteso oltre il k e oltre il 5°) | 2 | 4 | ricerca |
| agente non cerca | **16** | **16** | agente |
| **totale** | 30 | 30 | |

**Gli stessi numeri come misure della ricerca:**

| | base | reranker | differenza |
|---|---|---|---|
| atteso entro il k della chiamata | 11 | 10 | −1 caso |
| query dell'agente: al 1° / nei primi 5 | 8 / 12 | 8 / 10 | 0 / −2 |
| query dell'agente: MRR | 0,325 | 0,310 | −0,015 |
| ricerca forzata (domanda dell'utente, tutti i 30): al 1° / nei primi 5 | 18 / 25 | 17 / 25 | −1 / 0 |
| ricerca forzata: MRR | 0,710 | 0,690 | −0,020 (meno di un caso) |

Le righe della query dell'agente contano anche i 16 casi senza ricerca come mancati, quindi misurano soprattutto
l'agente. La **ricerca forzata** misura la ricerca da sola, su tutti i casi.

**Cosa è dell'agente** (19 dei 21 casi non "ok" nella base):

- **16 casi su 30 senza nessuna ricerca.** Nei log dell'agente il modello risponde più volte "con
  `cerca_normativa`" senza averla chiamata; l'agente rifà il giro e in 4 casi dà la risposta fissa. La ricerca
  forzata da sola li avrebbe trovati nei primi 5 in **13 su 16** (base; 15 su 16 con il reranker): restano fuori
  E18-u (11°), E20-u (9°) e E30-u (41°).
- **`k=3`** in 12 delle 14 chiamate (nelle altre 2, E17-u ed E24-u, `k` assente, cioè 5): E25-u (visita agli occhi al
  videoterminale) è perso per questo, con l'atteso `art176_c1_a` al 4° posto.
- **Non cita**: E02-u (RSPP, `art32_c2` al 1° posto, `fonti` vuote) ed E16-u (bagni, `allIV_p32` al 2°, cita
  l'Allegato XIII).
- **Le query sono la domanda dell'utente**: tutte e 14 le ricerche usano la domanda così com'è (11 riscritte dal
  codice dell'agente, "query del modello ... sostituita con ...", e 3 ricerche forzate dal codice). La forma agente
  del §7 quindi non si presenta: la forma che conta è quella **utente**.

**Cosa è della ricerca** (2 casi nella base, E05-u ed E17-u, in tutte e due le misure; con il reranker si
aggiungono E25-u ed E26-u, vedi sotto):

- **E05-u** ("cosa rischia il datore di lavoro se non fa il DVR?", attesi `art55_c1_a`, `art55_c2`, le sanzioni) ed
  **E17-u** (macchina con marcatura CE, attesi `art70_c1`, `art70_c2`): l'atteso **non è tra i 50 candidati** del
  coseno, quindi nessun riordino lo può recuperare. In E05-u la domanda dice "cosa rischia", il decreto dice
  "è punito con"; è lo stesso problema di parole diverse di D09 (§3).

**Reranker, caso per caso sulla ricerca forzata** (posizione dell'atteso, base → reranker):

| meglio | peggio |
|---|---|
| E18-u imbracature 11° → **1°** | E25-u videoterminale 4° → **8°** (esce dai primi 5) |
| E20-u coordinatore 9° → **5°** (entra nei primi 5) | E26-u sostanze chimiche 2° → **6°** (esce dai primi 5) |
| E22-u cartelli 2° → 1° | E19-u ponteggio 1° → 2° |
| E30-u copia del DVR 41° → 27° | E23-u movimentazione 1° → 3° |
| | E29-u agenti biologici 1° → 2° |

Due casi entrano nei primi 5 e due ne escono: **saldo zero nei primi 5, un caso in meno al 1° posto, MRR −0,02**.
È diverso dalla fase 4 (§7.1: forma utente +2 nei primi 5 e MRR +0,15 su 12 casi). Su 30 domande nuove il guadagno
non si ripete.

**Avvertenze per leggere i file:**

- La riga "Forma agente (stessa ricerca): 0 su 30, MRR 0.000" **non ha significato**: i casi estesi non hanno la
  forma agente.
- E26-u nella misura `reranker` è "ricerca non trova" ma con citazione "sì": la citazione viene dalla conversazione
  vera, fatta con la ricerca base; con il reranker l'agente avrebbe ricevuto altri tre passaggi.
- "Entro il k" e la tabella per passo ignorano la soglia 0,35 (scritto nei file).
- Una sola raccolta: il modello non è deterministico, rifacendo le domande alcuni casi possono cambiare passo
  (soprattutto tra "agente non cerca" e gli altri).
- L'agente è quello della PR #13, non ancora unita.

**Verifiche fatte:** nei log dell'agente 30 richieste e 14 ricerche, come nel file; E14-u, E25-u ed E16-u rifatti a
mano con `cerca_normativa` (fuori da `query_reali`, base e reranker): posizioni, primo risultato e citazioni
coincidono; i totali della tabella per passo ricontati a mano.

### 8.2 Decisione sul reranker

**Decisione di Diego (2026-12-15): il reranker resta spento** nella demo e nei container (`RERANK_BASE_URL` non
impostata), come chiedeva anche Federica. Il codice resta (`retrieval/rerank.py`, spento per predefinito) ed è
documentato come esperimento (§7, §8.1).

**Criterio** (proposto da Claude il 13/12): acceso solo con **almeno 2 casi in più** e un **MRR più alto di più di
un caso** (~0,08 su 12 casi, ~0,033 su 30). Applicato a tutti i dati:

| Dati | casi in più | MRR | Il criterio direbbe |
|---|---|---|---|
| forma utente, 31 casi (§7.1) | +2 nei primi 5 (8 → 10) | +0,152 | acceso |
| forma agente, 31 casi (§7.1, nostra stima) | +1 nei primi 5 | +0,065 | spento |
| query reali del 13/12 (agente superato) | +1 entro il k (3 → 4) | +0,070 | spento |
| agente vero, 15/12 notte, 12 casi | +1 entro il k (7 → 8) | +0,053 | spento |
| agente vero, valutazione estesa, 30 casi | −1 entro il k (11 → 10) | −0,015 | spento |
| domanda dell'utente, valutazione estesa, 30 casi | 0 nei primi 5 (25 → 25) | −0,020 | spento |

**Perché spento:**

- l'unico guadagno sopra il rumore (forma utente, 12 casi) **non si ripete** sulle 30 domande nuove: lì due casi
  entrano nei primi 5 e due ne escono (§8.1.1);
- sull'agente vero il guadagno è sotto il valore di un caso (15/12 notte) o negativo (valutazione estesa);
- le perdite più grandi sono dell'agente (ricerche non fatte, `k=3`) o fuori dai 50 candidati (D06, D09, E05,
  E17): il reranker non le recupera;
- costa **~9 s in più a ricerca** (§7.4, `documento-retrieval.md` §5.2);
- per accenderlo nei container servirebbero un servizio `llama-server` nel Compose (file di Gabriele) e la variabile
  nel servizio di Federica, a un giorno dalla consegna.

Per riaccenderlo (per esempio per una prova): `llama-server` con il reranker e `RERANK_BASE_URL` (README,
"Reranker (esperimento)").

### 8.3 Riscrittura della query (esperimento, 2026-12-15)

Design: `retrieval/docs/2026-12-15-riscrittura-query-design.md`; lezione 8, slide 10–11 e 25. Dentro
`cerca_normativa`, se accesa, `qwen2.5-7b-instruct-1m` (LM Studio, `temperature` 0) scrive da 1 a 3 query con il
lessico del decreto; si cerca con la domanda originale **più** quelle query (50 candidati ciascuna) e si fondono le
liste con la RRF (costante 60). **Decisione di Diego (2026-12-15): resta spenta** (`RISCRITTURA_BASE_URL` e
`RISCRITTURA_MODEL` non impostate, né in `.env.example` né nel Compose).

Misure (commit `518bfb6`; nelle intestazioni compare `518bfb6-modificato` per la cartella non versionata
`retrieval/lezioni/`, il codice misurato è quello del commit):

- casi fissi: `risultati/2026-12-15-base.md` contro `risultati/2026-12-15-riscrittura.md`;
- 30 domande estese, rilette dalla raccolta del 15/12 (`--da-file`, stesse query dell'agente):
  `risultati/2026-12-15-query-reali-estesi-base.md` contro `...-estesi-riscrittura.md`.

#### 8.3.1 Numeri

| Dati | Misura | base | riscrittura | differenza |
|---|---|---|---|---|
| casi fissi, forma utente (12) | al 1° posto | 4 | 3 | −1 |
| | nei primi 5 | 8 | 9 | +1 |
| | MRR | 0,448 | 0,472 | +0,024 |
| casi fissi, forma agente (12) | al 1° posto | 7 | 6 | −1 |
| | nei primi 5 | 10 | 9 | −1 |
| | MRR | 0,688 | 0,621 | −0,067 |
| estesi, domanda dell'utente (30) | al 1° posto | 18 | 15 | −3 |
| | nei primi 5 | 25 | **20** | **−5** |
| | MRR | 0,710 | 0,579 | −0,131 |
| estesi, query dell'agente (30) | entro il k | 11 | 8 | −3 |
| | MRR | 0,325 | 0,263 | −0,062 |
| tempo per ricerca (casi fissi) | medio | 643 ms | **5520 ms** | +4,9 s |

I totali degli estesi sono contati anche dalle righe della tabella "Dove si ferma ogni domanda" (tornano).

**Casi che cambiano** (posizione dell'atteso tra 50, "—" = fuori dai 50):

- casi fissi, migliorano: D04-u 15 → 1, D06-u — → 30, D05-u 5 → 2, D07-u 37 → 23, D03-a 17 → 11, D11-u 3 → 2;
- casi fissi, peggiorano: D07-a 5 → 34, D01-u 1 → 4, D03-u 1 → 2, D04-a 2 → 3, D11-a 1 → 2;
- estesi (domanda dell'utente), migliorano **2**: E25-u 4 → 1, E30-u 41 → 25;
- estesi, peggiorano **11**: E03-u 1 → 14, E04-u 1 → 14, E26-u 2 → 22, E18-u 11 → —, E10-u 3 → 9, E14-u 2 → 6,
  E02-u 1 → 3, E08-u 2 → 3, E16-u 2 → 4, E20-u 9 → 10, E23-u 1 → 3;
- **i casi per cui era pensata non si recuperano**: D09-u, E05-u ed E17-u restano fuori dai 50.

**Non coperte e fuori tema.** Il punteggio della riscrittura è la RRF normalizzata, non un coseno: un frammento
primo in tutte le liste vale 1,00 qualunque sia la domanda. Fuori tema e non coperte arrivano a 0,71–0,99 (F01-u, la
ricetta della carbonara, 0,94; F04-u 0,99), contro 0,33–0,58 di coseno nella misura base. Con la riscrittura accesa
il punteggio non dice più "quanto è vicino": l'agente (che lo legge) non potrebbe usarlo per accorgersi di una
domanda fuori tema. La soglia agisce sul coseno, per lista, prima della fusione.

#### 8.3.2 Perché va peggio (diagnosi)

Per 15 casi si è guardato dove sta l'atteso **in ogni lista** (domanda e query riscritte) e dopo la fusione
(script di diagnosi fuori dalla repo). Il codice è corretto: la lista della domanda dentro `_cerca_piu` è identica a
quella di `_cerca` in tutti i 15 casi, e i punteggi fusi tornano con la formula. Le cause sono due, nel design:

1. **Il modello spezza la domanda in parole singole.** E03-u "Il datore di lavoro può fare lui stesso l'RSPP?" →
   `datore lavoro`, `RSPP`, `compilazione`; E04-u → `rappresentante`, `lavoratori`, `formazione`; E18-u → `obbligo`,
   `uso`, `imbracature`; D09-u → `saldo`, `officina`, `fumi`. Una parola sola trova frammenti qualsiasi. Causa
   probabile: il prompt ("query brevi", "se la domanda ha più parti, scrivi una query per parte") letto da un modello
   7B come "una query per concetto". Quando le query sono frasi, la riscrittura funziona: E25-u
   `visita oculari lavoratori esposti a termini video` porta l'atteso da 4 a 1, D04-u
   `obbligo formazione attrezzature` da 15 a 1.
2. **La RRF su 50 candidati conta "in quante liste", quasi non "a che posto".** Con la costante 60 il 1° posto vale
   1/61 = 0,0164 e il 50° 1/110 = 0,0091: un frammento qualsiasi al 50° posto in **due** liste (0,018) batte il 1°
   posto della **sola** domanda. La domanda originale è un voto su quattro: E03-u ha l'atteso 1° nella lista della
   domanda e assente nelle tre di parole singole, e dopo la fusione è 14°. Succede anche con una riscrittura buona:
   in D01-u l'atteso è 1° in due liste su tre e finisce 4°, superato da un frammento a metà classifica in tutte e tre.

**Prova con un secondo prompt (annullata).** Un solo fattore cambiato (slide 25): frasi complete di 6–15 parole,
"non spezzare la domanda", più query solo per richieste distinte, un esempio generico sul rischio elettrico
(argomento assente dai casi). **Scritto dopo aver visto le diagnosi su questi casi.** Le query diventano frasi vere,
ma:

- su E04-u il modello **deraglia** (dopo metà della seconda query passa a testo in cinese e simboli ripetuti, non
  chiude il JSON, `finish_reason=length`): timeout di 60 s, due volte su due. Con il primo prompt, in più di 70
  chiamate, mai;
- nei 4 casi arrivati in fondo la fusione fa scendere comunque i primi posti della domanda (D03-u 1 → 6,
  E03-u 1 → 4: meglio del 14 del primo prompt, peggio di base); D09-u ed E05-u restano fuori dai 50 (il modello non
  tira fuori "agenti chimici" né "sanzioni").

Misurarlo per intero avrebbe richiesto altri due cambiamenti (tetto ai token in `riscrivi`, una regola per le
chiamate che deragliano). Il prompt 2 è stato annullato con `git revert` (`65874c8`, annullato da `5c9efcd`): il
codice sul branch è quello misurato.

#### 8.3.3 Criterio e decisione

Criterio del design (lo stesso del reranker, §8.2): accesa solo con **almeno 2 casi in più** nei primi 5 e un
**MRR più alto del valore di un caso** (~0,08 su 12, ~0,033 su 30), su **tutte e due** le misure, e con un tempo
accettabile.

| Dati | casi in più nei primi 5 | MRR | Il criterio direbbe |
|---|---|---|---|
| casi fissi, forma utente | +1 (8 → 9) | +0,024 | spenta |
| casi fissi, forma agente | −1 (10 → 9) | −0,067 | spenta |
| estesi, domanda dell'utente | −5 (25 → 20) | −0,131 | spenta |
| estesi, query dell'agente (entro il k) | −3 (11 → 8) | −0,062 | spenta |

**Decisione di Diego (2026-12-15): spenta.** Nessuna misura soddisfa il criterio, costa ~5 s in più a ricerca, il
punteggio smette di distinguere i fuori tema e i casi che doveva recuperare (D09, E05, E17) restano fuori. Il codice
resta (`retrieval/riscrittura.py`, spento per predefinito) ed è documentato come esperimento (README, "Riscrittura
(esperimento)").

Cosa servirebbe per riprovarla (non fatto): query a frase con un modello più stabile su JSON; nella fusione più peso
alla domanda originale o meno candidati per lista (per esempio i primi 10), così una lista rumorosa non mette in
minoranza il 1° posto della domanda; un tetto ai token in `riscrivi`. Prima di riaccenderla va concordato con
Federica il significato di `punteggio`: con la fusione è un voto RRF normalizzato, ancora 0..1 e ordinato come
chiede il contratto (§1 di `docs/contratti.md`), ma non più una similarità (un fuori tema arriva a 0,94–0,99).

**Avvertenze.** Una sola esecuzione per configurazione; `temperature` 0 ma modello locale (le query possono
cambiare con un'altra versione del modello o di LM Studio); le query dell'agente degli estesi sono quelle raccolte
il 15/12, quindi la riscrittura lavora sulle stesse domande della misura base.

### 8.4 Domande doppie (prova osservativa, 2026-12-15)

Una domanda che ne contiene due ("Ogni quanto va fatta la visita periodica **e** chi nomina il medico competente?")
è uno dei casi per cui la riscrittura era pensata. Dopo averla spenta si è guardato, **senza un criterio fissato
prima** e su 3 domande scritte apposta, che cosa succede oggi. È un'osservazione, non una misura: serve a dire se il
problema esiste, non quanto è grande.

Script e dati: `retrieval/valutazione/domande_doppie_ricerca.py` → `risultati/2026-12-15-domande-doppie-ricerca.json`
(ricerca diretta, rieseguita il 15/12 per salvarne l'output, uguale a quello della prima esecuzione);
`domande_doppie_agente.py` → `risultati/2026-12-15-domande-doppie-agente.json` (le 3 domande) e
`...-agente-meta.json` (le 4 metà e 2 ripetizioni delle domande doppie, identiche alla prima volta).

**`cerca_normativa` diretta** (senza filtri, k=5): la domanda intera porta tra i primi 5 gli articoli di **tutte e
due** le parti in **1 caso su 3**.

| Domanda | Articoli attesi | Domanda intera (primi 5) | Metà da sole |
|---|---|---|---|
| delega della valutazione dei rischi + chi elegge l'RLS | art. 17; art. 47 | solo art. 47 e 50 (5 su 5): **manca l'art. 17** | art. 17 1°; art. 47 1° |
| visita medica periodica + chi nomina il medico competente | art. 41; art. 2 c.1 h) o art. 18 | art. 41 2°, art. 25: **manca la nomina** | art. 41 2°; art. 2 c.1 h) 1° |
| obblighi del preposto + sanzioni | art. 19; art. 56 | art. 19 1°, art. 56 3° | (non divisa) |

Le metà da sole trovano l'articolo giusto in alto: il problema è che una parte "prende" tutti i posti dell'altra.

**L'agente** (container acceso il 15/12, immagine delle 09:29, prima delle PR #16 e #17: nelle risposte c'è ancora
l'avvertenza): con le 3 domande doppie chiama `cerca_normativa` **in 1 caso su 3** (il preposto, con la domanda
intera, grazie alla ricerca forzata dal codice dell'agente). Negli altri due non cerca: una volta cita a memoria gli
art. 10 e 13 (segnalati come non verificati dall'avviso), una volta dà la risposta fissa "Non sono riuscito a
completare la richiesta". Con le metà mette filtri `titolo` non chiesti dall'utente ("III" per la delega, "X" per
l'RLS, con fonti fuori tema) e sulla visita periodica non cerca. Dai log dell'agente (non salvati): alla correzione
delle citazioni il modello scrive "cerca_normativa" nel testo invece di chiamarlo, e una volta chiama
`registro_formazione` con un dipendente inventato ("D007").

**Nei nostri casi** (`casi.py`, 61 testi) le domande doppie sono 4 e in tutte la seconda parte dipende dalla prima
("Ogni quanto?", "Che requisiti servono?", "per questa attrezzatura", "e quando serve"): dividere sul "?" darebbe
mezze domande.

**Conclusione.** Il limite c'è, sia nella ricerca (una query per due argomenti) sia nell'agente (che spesso non
cerca). È uno **sviluppo futuro**: per esempio cercare sempre la domanda intera e aggiungere una ricerca per ogni
parte, solo quando la domanda è davvero doppia, fondendo le liste senza perdere il significato di `punteggio`. Va
misurato con un criterio fissato prima e un insieme di domande doppie con l'articolo atteso per ogni parte.

## 9. Limiti

- La **forma agente era una nostra stima** di come riformula l'agente di Federica (design §6.1). Misurato con
  l'agente vero (§8.1): oggi passa la domanda dell'utente, quindi la forma che conta è quella utente. Le misure con
  l'agente sono una sola raccolta per volta (il modello non è deterministico) e l'agente è quello della PR #13.
- **Pochi casi** (12 per forma): un caso sposta l'MRR di circa 0,08 e i conteggi di 1 su 12.
- Gli **attesi** li abbiamo scelti noi: in due casi (§3.4) il primo risultato risponde ma non è tra gli attesi.
- Non coperti e fuori tema esistono solo in forma utente: per la soglia si confrontano forme diverse.
- I tempi sono misurati sull'host Windows, non nel container (§6).
- **Reranker**: provato un solo modello (`bge-reranker-v2-m3`, Q8_0) con un solo numero di candidati (50); la
  soglia agisce sul coseno prima del riordino, quindi un passaggio può arrivare all'agente con un voto bassissimo
  (§7.3); un frammento oltre il 50° per coseno resta perso (D06, D09-u); tempi misurati su una scheda grafica
  integrata con un altro modello caricato (§7.4).
- **Frammenti-lettera**: nei commi con lettere ogni frammento ripete l'introduzione del comma (scelta del chunking,
  così ogni lettera si legge da sola). Su domande generiche più lettere dello stesso comma possono occupare più
  posti tra i primi 5 e togliere spazio ad altri articoli: osservato il 2026-12-13 sulle domande sulla durata dei
  corsi (art. 37 c.2, lettere a, b, b-bis). Non corretto: cambierebbe il chunking e andrebbero rifatte tutte le
  misure.
- **Domande doppie** (§8.4): una sola ricerca con la domanda intera copre le due parti in 1 caso su 3 (prova
  osservativa su 3 domande). Sviluppo futuro, non fatto.

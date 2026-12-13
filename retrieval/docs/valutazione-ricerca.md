# Valutazione della ricerca: commento dei risultati

Documento scritto a mano dopo ogni misura (design `2026-12-09-valutazione-ricerca-design.md`, §7 e §9). Le
tabelle complete, generate dallo script, sono in `retrieval/valutazione/risultati/`. Da qui si prenderanno le righe
dei limiti noti per `docs/rapporto_valutazione.md` (file condiviso, più avanti, con una PR).

| Misura | File | Ricerca |
|---|---|---|
| base (fase 1) | `valutazione/risultati/2026-12-10-base.md` | ricerca di oggi: embedding `bge-m3` + coseno in Qdrant, nessun riordino |
| reranker (fase 4) | da fare | — |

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
potrebbero separare meglio coperti ed estranei (da verificare nella fase 4).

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

## 7. Limiti

- La **forma agente è una nostra stima** di come riformulerà l'agente di Federica (design §6.1). Quando l'agente
  funziona, le domande che passa davvero a `cerca_normativa` si possono misurare con lo stesso script.
- **Pochi casi** (12 per forma): un caso sposta l'MRR di circa 0,08 e i conteggi di 1 su 12.
- Gli **attesi** li abbiamo scelti noi: in due casi (§3.4) il primo risultato risponde ma non è tra gli attesi.
- Non coperti e fuori tema esistono solo in forma utente: per la soglia si confrontano forme diverse.
- I tempi sono misurati sull'host Windows, non nel container (§6).

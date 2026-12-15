# Domande di verifica: retrieval (Diego)

Da fare **tutte alla fine del progetto** (Diego, 2026-12-09: "tutte le domande alla fine, dobbiamo finire il
progetto prima"; non proporle a fine compito né a fine sessione), **una alla volta**, aspettando la risposta.
Si comincia dalla 4 del mock (proposta di nuovo il 2026-12-09 e rimandata). A ogni `/chiudi-sessione` si aggiungono qui le domande nuove della sessione.

- **mock**: la 4 (posta tre volte, senza risposta): perché `type(k) is int` e non `isinstance`
  (`search.py:100`; con `isinstance`, `k=True` passerebbe come `k=1` perché `bool` è sottoclasse di `int`);
  poi: perché `titolo` + `allegato` insieme è `PARAMETRI_NON_VALIDI`; perché la normalizzazione dei filtri
  avviene prima dei controlli; come le parole chiave nascoste fanno trovare l'art. 73; perché "quanto dura il
  corso per il carrello" deve dare `NESSUN_RISULTATO`;
- **parser**: perché i `((N))` si trattano prima dei marcatori; regola degli accenti e apostrofo di apertura;
  perché un `<chapter>` può aprire due livelli; perché `Posizione` è `frozen`; ordine dei controlli sui
  paragrafi senza `<num>`; lettere isolate riattaccate; `solo_immagini` elenco fisso; artt. 233–234
  `sezione=None`; test con valori indipendenti dal parser;
- **correzione art. 138**: perché è sfuggito ai test; perché la regex del reviewer non bastava;
- **commi incollati**: perché `"3."` non riconosce `"3.1."` né `"6."` `"6-bis."`; perché un elenco fisso e
  non una regola automatica (artt. 139 e 300); perché se un marcatore compare due volte non si taglia;
  perché la separazione va fatta **prima** del controllo "comma senza numero"; come funziona il test del
  testo conservato (`monkeypatch` per leggere il decreto senza separazione);
- **design del chunking**: perché un frammento per lettera e non per comma; perché l'introduzione si ripete;
  perché il limite conta anche l'intestazione; perché l'`url` toglie il trattino; perché la copia del
  contratto nel branch era vecchia;
- **piano e Task 1**: perché `Frammento` è `frozen` e ha gli stessi nomi del contratto (`asdict`); perché i
  formati stanno in `_id`/`_fonte`/`_url`; perché un comma con tutte le lettere soppresse non dà frammenti;
  perché la regex delle frasi riconosce anche `b)` dopo il `;`; perché i test unitari usano valori scritti a
  mano;
- **Task 2–4**: perché `"ecc. e altro"` non taglia la frase e `"; c) sei"` sì; perché tutte le parti usano lo
  stesso spazio (`"[...] "`); perché un comma senza numero lungo non si divide; perché gli allegati si
  dividono per righe e non per frasi; perché in `raggruppa` un pezzo troppo lungo non crea un ciclo infinito;
  perché `test_id_tutti_diversi` è importante per Qdrant; cosa vuol dire "rompere apposta" un test e cosa
  sarebbe successo se la rottura (c) fosse passata senza `diff`;
- **domanda di Diego (nona sessione)**: perché si lancia tutta la suite e non solo i test di ciò che cambia
  (risposto: durante il lavoro solo il file toccato, a fine Task tutta la suite, perché costa un secondo e
  copre chi usa il codice cambiato).
- **design di indicizzazione e ricerca** (undicesima sessione): perché gli embedding da LM Studio e non una
  libreria nel container (pensare a dove gira `search.py`); perché il point id è un `uuid5` e non un numero
  progressivo; perché "salta solo se completa" e cosa non vede (cambio di modello con la stessa dimensione);
  perché la soglia 0,45 andava abbassata; perché `art2_c1_a` non può superare i 2.048 token; perché il mock
  resta in `main` fino al compito 7;
- **revisione finale di `chunk.py`** (decima sessione): perché un comma senza numero con lettere dava id
  duplicati e perché i test non se ne accorgevano; perché un frammento solo e non `art5_a`; perché un
  `ValueError` in `crea_frammenti` va bene ma in `cerca_normativa` no (regola 5); perché il test M3 usa una
  regex **più larga** di quella del codice (e cosa succede se un XML nuovo ha "COMMA SOPPRESSO"); perché il
  parametro `id` nascondeva una funzione di Python.
- **Task 1–3 di indicizzazione e ricerca** (dodicesima sessione): perché `variabile_obbligatoria` non ha un
  valore predefinito (cosa vuol dire `localhost` dentro un container); perché le variabili si leggono a ogni
  chiamata; perché l'ordine dei vettori si prende dal campo `index`; perché due timeout diversi (120 s e 15 s);
  perché la collezione si crea **dopo** il primo lotto; cosa succede se un'ingestion si interrompe a metà e la
  si rilancia; perché alla fine `indicizza` conta i punti (cosa farebbero due id uguali); come funziona
  l'embedding finto e perché lo `0.1` (vettore nullo); calcolare a mano il punteggio 0.71 di "formazione"
  su `art73_c4`; perché un coseno negativo diventa 0; perché la soglia si applica nel codice e non con
  `score_threshold`; perché due livelli di `try/except` in `cerca_normativa` e cosa protegge quello esterno;
  perché gli script di rottura scrivono in binario (CRLF).
- **Task 4–5** (tredicesima sessione): perché `_AMBIENTE_ORIGINALE` si legge all'import di `conftest.py` e
  cosa succederebbe leggendolo dentro la fixture; perché i test sul sistema vero si saltano invece di fallire;
  perché forzano la soglia a 0; perché la prova su 9 frammenti (design §7) trovava l'art. 73 e il decreto
  intero no; come abbiamo escluso che fosse un bug (coseno 1,0000); perché la strada B era la stessa cosa delle
  parole chiave nascoste; perché nessuna soglia separa pertinenti e fuori tema ("patentino del muletto" 0,42 vs
  "ferie" 0,50) e chi deve allora decidere; cosa prova la rottura con la carbonara.
- **Task 6 e revisione finale** (quattordicesima sessione): perché `config/embedding` parte da `main` e non
  dal nostro branch (cosa mostrerebbe la PR); perché `--no-track`; perché `EMBEDDING_BASE_URL` è separata da
  `LLM_BASE_URL` anche se oggi coincidono; perché abbiamo controllato il mock di `main` prima di cambiare la
  soglia in `.env.example`; perché la bozza dice all'agente di riformulare e non di "fidarsi" del primo
  risultato; perché un 4xx di LM Studio non è "non raggiungibile" (differenza tra rete giù e servizio che
  risponde con un errore); perché `check_compatibility=False` in `search.py` ma non in `index.py`; cosa vuol
  dire rivalutare un problema "per effetto" e non per l'etichetta del revisore.
- **correzioni della revisione finale** (quindicesima sessione): perché `except httpx.HTTPStatusError` deve
  stare **prima** di `except httpx.HTTPError`; perché `httpx.InvalidURL` andava nominato a parte; perché il
  test di `_crea_client` usa `_CREA_CLIENT_VERO` preso all'import; perché il test di Qdrant spento non usa un
  Qdrant vero su una porta chiusa (2 s a tentativo) e perché è comunque onesto (eccezione vista davvero);
  perché M2 sul sistema vero non scatta con un id sbagliato (LM Studio usa il modello caricato) e cosa
  rischiamo per questo; perché `git commit-tree` invece di `checkout` + `--amend` per M8; perché i commenti
  non hanno un test.
- **design del compito 7** (sedicesima sessione): perché `depends_on` non basta (avvio del container ≠ servizio
  pronto); perché l'attesa sta in `index.py` e non nel Compose o nel `CMD`; perché `/readyz` e non una
  chiamata qualsiasi; perché l'XML dentro l'immagine e non in un volume; perché `ENTRYPOINT` e non `CMD`;
  perché nei test l'attesa riceve `pronto` e `dormi` come parametri; perché la copia delle dipendenze va in uno
  strato prima del codice; cosa manda a Docker una build senza `.dockerignore`.
- **esecuzione del compito 7** (diciassettesima sessione): perché al Passo 3 i test rossi erano 9 e non 7;
  perché l'attesa con 15 tentativi durava 1 min 49 s (cosa non copre il `timeout=2` di httpx); perché un limite
  sul tempo e non sul numero di tentativi, e qual è il caso peggiore; perché `time.monotonic` e non
  `time.time`; come fa `_OrologioFinto` a provare l'attesa senza aspettare; perché al Passo 6 "In attesa di
  Qdrant" non è comparso e cosa resta quindi non provato dal vero; perché il contesto di build era 4 MB e non
  124 MB; perché le modifiche al Compose sono in una PR a parte, da `main`, con revisore Gabriele; perché
  `docker compose build` su un altro branch ha sovrascritto la nostra immagine `ingest`.
- **revisione finale del compito 7** (diciottesima sessione): perché la nota su Linux era diventata falsa
  senza che nessun test se ne accorgesse (e come l'abbiamo verificata invece); perché "Qdrant non raggiungibile"
  ora vuol dire "caduto dopo l'attesa"; perché Python come PID 1 ignora SIGTERM e cosa fa `STOPSIGNAL SIGINT`;
  perché un `QDRANT_URL` senza `http://` aspetta 30 s invece di fallire subito; perché il revisore lavora in sola
  lettura e perché la sua etichetta "Minore"/"Importante" non è l'ultima parola (rivalutare per effetto); perché
  la PR della ricerca vera non si apre oggi (cosa mostrerebbe).
- **metadati e valutazione** (ventitreesima sessione): perché il controllo del modello si fa **prima**
  dell'embedding e cosa prova `test_modello_controllato_prima_dell_embedding`; perché vettori di modelli diversi
  non si confrontano anche con la stessa dimensione; perché i metadati stanno nella collezione e non in un file;
  perché il controllo di `ErroreMetadati` sta al primo lotto e non alla fine; perché il revisore aveva detto
  "minore" e noi "importante" (gravità per effetto); perché il contratto va in un branch a parte da `main` e
  perché va in conflitto con la #4; perché `e_atteso` controlla il `"_"` (`art28_c20`, `art7`/`art73`); cos'è
  l'MRR e perché 3 decimali; perché gli estranei contano per entrambe le forme; perché `search._cerca` e non
  `cerca_normativa` nella valutazione; perché il riscaldamento; perché `open(..., "x")`; perché `open("w")`
  con un `newline` sbagliato ha svuotato il file; cosa dicono i numeri della misura (utente contro agente,
  soglia che separa solo per l'agente).
- **fine della fase 1** (ventiquattresima sessione): perché `localhost` costava 2 s a ricerca e `127.0.0.1` no
  (IPv6 `::1`, LM Studio solo su IPv4, connessione rifiutata riprovata da Windows) e perché nei container non
  succede; come si è trovata la causa (misurare ogni passo separatamente invece di indovinare); perché la soglia
  resta 0,35 (cosa cambierebbe a 0,42 e perché il reranker ha un'altra scala); perché non si aggiunge
  `art2_c1_h` agli attesi di D07 anche se risponde (regola 1); cosa può e cosa non può fare un reranker
  (riordina solo i candidati: D06 oltre il 50° resta perso); perché il cambio `art74`→`art75` andava dichiarato
  anche se fatto prima della misura; perché l'indirizzo dei servizi va nell'intestazione dei risultati.
- **minori della fase 1 e fase 2** (venticinquesima sessione): perché `e or ...` non ripiegava mai (un'eccezione
  è sempre "vera"; cosa definiscono `__bool__`/`__len__`); perché il vecchio test del riscaldamento "fotografava"
  il difetto; perché `trovato` è obbligatorio e non ha un valore predefinito; perché `:(top)` (da dove gira git)
  e perché si escludono risultati e documenti; perché il test di `_commit` usa una repo git vera e non un
  `subprocess` finto; perché un passo intermedio (solo il parametro) per vedere il rosso giusto; perché LM Studio
  non può fare da reranker anche avendo il file (file ≠ programma; embedding = un testo → vettore, reranker =
  coppia → voto; `--pooling rank`); perché il voto grezzo va passato per la sigmoide; perché Vulkan è più veloce
  e perché abbiamo confrontato i voti con il processore; perché quanti candidati riordinare va deciso per
  principio e non guardando le posizioni della misura `base`.
- **design della fase 3** (ventiseiesima sessione): differenza tra `k` (lo sceglie l'agente) e candidati (fissi
  nel codice); perché riordinare solo i `k` del top-k non serve; perché non candidati proporzionali a `k`;
  perché la soglia sul coseno va **prima** del riordino e perché allora un `punteggio` può stare sotto la soglia;
  perché niente ripiego silenzioso (e perché la lezione 8 invece ripiega); perché la sigmoide va scritta in due
  forme (overflow di `e^x`); perché voti a 2 decimali anche nella misura; perché `RERANK_BASE_URL` va tolta in
  `ambiente_pulito`; perché nella misura il reranker riordina tutti i 50 senza soglia e cosa non vede per questo.
- **piano e Task 1 della fase 3** (ventisettesima sessione): perché `_RERANK_ORIGINALE` separato da
  `_AMBIENTE_ORIGINALE`; perché `riordina` restituisce i voti nell'ordine dei testi e non riordina; perché un
  indice `true` passerebbe senza `type(i) is int` (e perché il controllo dell'insieme non basta); perché
  `len(risultati) != len(testi)` oltre all'insieme degli indici; perché `top_n` esplicito; perché
  `except ErroreConfigurazione` e non `Exception` in `reranker_attivo`; come si prova che il test "reranker spento
  nei test" serve (lanciarlo con la variabile impostata); perché `Infinity` in un corpo grezzo.
- **Task 2 della fase 3** (ventottesima sessione): perché `reranker_attivo()` si legge una volta sola, prima della
  ricerca (cosa succederebbe leggendolo due volte); perché `from retrieval import rerank` e non `from
  retrieval.rerank import riordina` (nome e `monkeypatch`); perché `sorted(..., reverse=True)` lascia l'ordine del
  coseno a parità di voto; perché si ordina sul voto non arrotondato; perché `_riordina` non taglia a `k`; perché 4
  test erano verdi prima del codice e come la rottura li rende utili; perché la rottura (b) è stata rifatta con il
  finto tollerante (un test che fallisce per il motivo sbagliato non prova niente); a cosa serve la spia su `_cerca`.
- **Task 3 e 4 della fase 3, revisione finale** (ventinovesima sessione): perché nella misura `reranker` non si
  contano i casi scartati (voti contro soglia sul coseno) e si rimanda alla misura `base` dello stesso giorno;
  perché la riga `punteggio` nell'intestazione; perché con `base` `RERANK_BASE_URL` non si legge; perché nei test
  `valuta.ricerca_reranker` e non l'import diretto (rosso test per test invece di un `ImportError`); perché un test
  che al rosso cade per la firma sbagliata va poi rotto apposta; perché `_RERANK_ORIGINALE` sta separato da
  `_AMBIENTE_ORIGINALE` (cosa succederebbe ai 4 test veri); perché il test vero usa un testo estraneo così lontano
  e cosa prova che il finto non prova; perché con `llama-server` spento la risposta è `SERVIZIO_NON_DISPONIBILE` e
  non l'ordine del coseno; perché il reranker ha portato `art73_c5` tra i primi 5 e perché una domanda sola non
  basta per decidere; cosa fa `zip(..., strict=True)` e perché senza un candidato sparirebbe in silenzio; perché
  `PUNTEGGI[etichetta]` va letto **prima** delle ricerche; perché un test che lega due costanti invece di derivarne
  una dall'altra; perché `math.isfinite(10**400)` solleva invece di dare `False`; perché GitHub non blocca il merge
  e perché la revisione serve lo stesso.
- **fase 4 del compito 8** (trentesima sessione): perché LM Studio con un reranker caricato restituisce un vettore
  e non un voto (cosa manca: l'ultimo strato; embedding contro cross-encoder); perché Qwen3-Reranker viene caricato
  come `llm` e come darebbe il voto (probabilità di "yes"); perché si rilancia la `base` lo stesso giorno invece di
  usare quella del 10/12; perché +0,065 di MRR nella forma agente non conta e +0,15 nella forma utente sì; perché i
  voti del reranker sono bassissimi sulle domande colloquiali anche con la risposta giusta al 1° e cosa vuol dire
  per una soglia sui voti; perché D06 e D09-u non potevano migliorare; perché un peggioramento come D04-a (2→5) può
  essere innocuo; perché in `cerca_normativa` F02 darebbe `NESSUN_RISULTATO` anche se nella misura il reranker lo
  riordina; quanto costerebbe accendere il reranker per l'agente e chi dovrebbe lavorarci.
- **query reali dell'agente** (trentunesima sessione): perché la query di `cerca_normativa` non deve contenere i
  commi; chi scrive davvero la query e perché oggi niente garantisce che sia riformulata; perché la "forma agente"
  dei casi è un'ipotesi e come la si verifica (campo `argomenti` di `strumenti` in `/chat`); perché il reranker
  recupera solo D04-u e D07-u e non D06-u e D09-u; perché riordinare solo i primi 20 non salverebbe D07-u; perché
  l'esempio nella descrizione del parametro non deve venire dai casi di prova; perché un errore dell'agente non
  ferma la raccolta ma un errore della ricerca sì; perché una sola passata con un modello linguistico è un
  campione e non una certezza.
- **comando delle query reali** (trentaduesima sessione): perché la raccolta salva il JSON prima di misurare e
  perché con `--da-file` si rimisura senza richiamare l'agente; perché un errore dell'agente non ferma la raccolta
  ma un errore della ricerca ferma la misura; perché i filtri dell'agente si normalizzano come in `cerca_normativa`
  e perché un filtro non valido dà "non misurata" invece di una posizione; cosa vuol dire `esito` (`ok`, `vuoto`,
  `errore`) e perché serve a leggere la tabella; perché il riepilogo usa la posizione **migliore** del caso; cos'è
  l'MRR e come si calcola sui 4 casi di prova (0,375); perché la ricerca di riscaldamento va fatta **prima** delle
  domande all'agente; perché si controlla `GET /health` e perché, se tutti i casi sono in errore, non si scrive la
  tabella; perché il file si apre con la modalità `"x"`; perché D07-u copiata finisce al 37° e riformulata al 1°;
  cosa sono gli argomenti `{"_testo": ...}`; perché i test sostituiscono `valuta.controlla_servizi` con monkeypatch
  e cosa vuol dire chiamare le funzioni "attraverso il modulo"; perché "Punteggio max" non è il punteggio
  dell'atteso.
- **minori del compito 7, PR e merge** (trentatreesima sessione): perché Python come PID 1 in un container ignora
  SIGTERM ma non SIGINT; cosa dicono i codici di uscita 137 e 130 (128 + numero del segnale); perché
  `STOPSIGNAL SIGINT` e non `init: true` o un gestore di SIGTERM; perché il nuovo test sull'ordine delle variabili
  passava subito e come si dimostra che sa fallire; perché `test_main_senza_variabili` non bastava; perché le PR
  #9 e #10 sono finite nei branch di base e non in `main` (cosa fa GitHub con la base di una PR a pila); come si
  risolve il conflitto della #4 e come si verifica che la soluzione non abbia perso niente (confronto delle righe
  cambiate prima e dopo); cosa fa `git merge-tree` e perché la prova di merge si fa in un worktree temporaneo;
  perché la #4 va unita prima della #12; perché GitHub permette il merge senza revisione e perché le regole 3 e 4
  la chiedono lo stesso.
- **stato delle PR e richiesta di revisione** (trentaquattresima sessione): cosa vuol dire "mergeable UNKNOWN" su
  GitHub e come si verifica in locale che una PR (la #7) non ha conflitti con `main`; perché il commento con la
  richiesta di revisione va su una sola PR e cita anche la #4; perché il piano di riserva ("unite senza
  revisione") va scritto prima e non dopo il merge.
- **soglia definitiva, versioni fissate e riallineamento** (trentacinquesima sessione): perché la soglia si applica
  a ogni frammento e quando diventa `vuoto`; perché "accordo Stato-Regioni del 2025" ha lo stesso punteggio di una
  domanda vera (Allegato XXI, l'anno che l'embedding non pesa) e perché la soglia non la può scartare; perché
  "art. 2087 del codice civile" arriva a 0,44 (somiglianza di parole); perché i confronti di punteggio si fanno a
  parità di forma (utente con utente, agente con agente); perché 0,42 lascerebbe solo 2 centesimi di margine e
  perché perdere un passaggio giusto costa più di uno debole; perché lo 0,45 sul branch non arrivava in `main`
  (copia vecchia di un file condiviso che la PR non tocca) e come lo si verifica con `git merge-tree`; perché
  fissare le versioni (`==`) e non lasciare `>=`, e perché si ricostruisce anche l'immagine di `ingest`; perché
  il push va fatto prima del merge; cosa fanno `git pull --ff-only` e `git branch -d` (e perché rifiuta un branch
  non unito); come si verifica che un branch a pila non abbia lavoro fuori da `main` (`git log --no-merges
  origin/main..<branch>`); perché dopo il merge il lavoro nuovo parte da un branch nuovo e non da `main`.
- **commento della fase 4 e pulizia** (trentaseiesima sessione): perché il guadagno del reranker nella forma utente
  (MRR +0,15) è "vero" e quello nella forma agente (+0,065) no, con 12 casi; perché il reranker non può fare meglio
  di "tutti gli attesi tra i 50 nei primi 5" e cosa resta fuori (D06, D09-u); perché i voti del reranker sono
  bassi sulle domande colloquiali anche con il frammento giusto in cima, e perché per questo non c'è una soglia sui
  voti; perché la soglia sul coseno vale anche con il reranker acceso (si applica prima del riordino); perché il
  criterio di una decisione conviene fissarlo prima di vedere la misura (come la regola 1 per gli attesi); perché
  le sezioni nuove sono state inserite senza rinumerare quelle citate altrove; perché prima di cancellare un
  registro ignorato da Git si copiano i minori ancora aperti.
- **query reali con l'agente lanciato da noi** (trentasettesima sessione): perché la misura va fatta con lo stesso
  modello della demo (qwen 7B) e non con un gemma già scaricato; cosa fa un `git worktree` e perché permette di
  far girare il codice di Federica senza toccare il proprio branch né il suo; perché `docker compose -p` e
  `--no-deps` evitano un secondo Qdrant; perché `query_reali` usa solo i 12 casi coperti in forma utente; cosa
  vuol dire "—" nella colonna Posizione e perché in quei casi nessun reranker può aiutare; perché conta il `k`
  chiesto dal modello (3) più del "primi 5"; perché l'MRR delle query reali (0,234) è più basso sia della forma
  utente (0,448) sia della forma agente (0,688), e cosa dice questo sulla leva del prompt; perché +1 caso e +0,07
  di MRR non bastano a giustificare il reranker; perché una sola raccolta è un limite (il modello non scrive
  sempre la stessa query).
- **validazione notturna e agente nuovo** (trentottesima sessione):
  - perché rifare l'ingestion da capo (`--ricrea`) e la valutazione dà posizioni identiche: embedding
    deterministici, stessi frammenti, stessi id;
  - che differenza c'è tra "entro il k", "restituito con soglia" e "nei primi 5", e perché con il reranker la soglia
    sul coseno può togliere un atteso **prima** del riordino;
  - perché con l'agente che passa la domanda intera l'MRR (0,433) si avvicina alla forma utente (0,448), e perché
    il distacco è più grande con il reranker (D07 e D11 senza ricerca);
  - perché una soglia confrontata sul punteggio arrotondato vale ~0,345 e non 0,35;
  - perché un timeout del client più corto di quello dell'agente fa perdere le ricerche fatte davvero;
  - perché i 5 test del sistema vero si saltano senza servizi e come si fanno girare;
  - cosa controllano ruff (`F`, `E9`) e mypy, e perché molti errori di mypy sono "rumore".
- **valutazione estesa e "dove si ferma ogni domanda"** (trentanovesima sessione):
  - quali sono i tre passi di una domanda (l'agente decide se cercare e con che k, la ricerca restituisce, l'agente
    cita) e di chi è ciascuno; perché sui 12 casi la maggior parte delle perdite è dell'agente;
  - perché per giudicare la ricerca serve la "ricerca forzata" sulla domanda dell'utente anche quando l'agente non
    cerca;
  - perché D09 ("chi salda respira i fumi") non trova l'art. 223 mentre D09-a sì, e perché un dizionario di
    sinonimi scritto guardando i casi renderebbe i numeri disonesti;
  - perché D06 non si può risolvere con la ricerca (le ore non sono nel decreto);
  - perché con 30 casi un caso vale ~0,033 di MRR e con 12 ~0,08;
  - perché gli attesi si fissano leggendo il testo dei frammenti **prima** della ricerca, e perché attesi "larghi"
    (un articolo intero) rendono un caso più facile;
  - come `id_da_fonte` e `citazione` decidono "sì", "parziale" e "no", e perché un allegato citato per intero conta
    "sì";
  - che cos'è una prova di mutazione e che cosa ha scoperto qui (k predefinito 50 non preso dai test).
- **riscrittura della query** (quarantesima sessione):
  - perché la riscrittura può recuperare frammenti fuori dai 50 candidati e il reranker no;
  - perché la domanda originale resta sempre tra le query (D03 dal 1° al 17° con la sola forma riscritta);
  - perché con lo "score massimo" la riscrittura non cambierebbe quasi nulla e con la RRF sì; come si calcola
    1/(60 + posto) e che cosa premia;
  - perché la riscrittura va dentro `cerca_normativa` e non nel prompt dell'agente;
  - perché `punteggio` diventa l'RRF normalizzato e non il coseno migliore (ordine richiesto dal contratto);
  - perché la soglia si applica al coseno di ogni lista prima della fusione;
  - perché in `cerca_normativa` c'è un ripiego e nella misura no;
  - perché il prompt non deve contenere esempi presi dai casi di prova;
  - perché la "forma agente" del §3.1 è un limite alto e non una previsione.
- **riscrittura della query, codice** (quarantunesima sessione):
  - perché la risposta del modello si legge due volte come JSON (corpo di `/chat/completions`, poi `content`);
  - perché la pulizia delle query (doppioni, domanda stessa, massimo 3, 200 caratteri) sta nel codice e non nel
    prompt (regola 4 di CLAUDE.md);
  - perché un blocco ```` ```json ```` si rifiuta invece di "estrarre" il JSON;
  - perché `conftest.py` toglie `RISCRITTURA_BASE_URL` e `RISCRITTURA_MODEL` in ogni test, e come lo si è provato;
  - perché un solo `calcola_embedding` per tutte le query e non uno per query;
  - perché con la fusione servono 50 candidati per lista anche a reranker spento;
  - calcolare a mano la RRF di "formazione" + "attrezzature" con i dati finti (art73_c4 0,98, gli altri 0,5);
  - perché la riscrittura sta fuori dal `try` che produce `SERVIZIO_NON_DISPONIBILE`, mentre un guasto
    dell'embedding resta un errore;
  - perché `sorted(..., reverse=True)` mantiene la prima comparsa a parità;
  - perché alcuni test nuovi passavano già prima del codice (riscrittura spenta, nessuna query nuova) e a che
    cosa servono lo stesso.
- **riscrittura della query, misure e diagnosi** (quarantaduesima sessione):
  - perché nella misura `ricerca_riscrittura` non ha ripiego, mentre `cerca_normativa` sì;
  - perché la sezione "Soglia" non rimanda più alla misura base quando la riscrittura è accesa;
  - leggere la tabella del §8.3.1 e dire perché, con il criterio del reranker, la riscrittura resta spenta;
  - spiegare con i numeri (1/61 e 1/110) perché un frammento al 50° posto in due liste batte il 1° posto della sola
    domanda;
  - perché in D01-u l'atteso, 1° in due liste su tre, finisce 4° dopo la fusione;
  - perché con la RRF una domanda fuori tema (la carbonara) può avere punteggio 0,94, e che cosa vuol dire per
    l'agente;
  - come si è controllato che il codice fosse corretto (lista della domanda in `_cerca_piu` uguale a `_cerca`);
  - perché il prompt 2 cambiava "un solo fattore" e perché va dichiarato che è stato scritto dopo le diagnosi;
  - che cosa vuol dire `finish_reason=length` e perché il modello che deraglia produce un timeout di 60 s;
  - perché il prompt 2 è stato annullato con `git revert` e non con `git reset`;
  - che cosa servirebbe per riprovare la riscrittura (due fattori: query a frase e peso della domanda nella fusione).
- **revisione finale e domande doppie** (quarantatreesima sessione):
  - perché la revisione finale l'ha fatta un subagente e che cosa gli è stato dato (e che cosa no);
  - come si dimostra che, con la riscrittura spenta, `cerca_normativa` si comporta come su `main`;
  - perché in `_pulisci` servono due chiavi (testo troncato e testo intero), e quale caso rompe la correzione "ovvia";
  - perché una domanda doppia cercata con un solo embedding perde una delle due parti;
  - perché nei nostri casi tagliare sui "?" produce mezze domande ("Ogni quanto?");
  - perché due ricerche dentro `cerca_normativa` non risolvono il caso in cui l'agente non cerca affatto;
  - perché una fusione a turno lascerebbe `punteggio` un coseno, mentre la RRF no;
  - perché le ripetizioni identiche con un modello a temperatura 0 non bastano a dire che il risultato è
    "giusto", e perché serviva il confronto con le metà.
- **domande doppie: design** (quarantaquattresima sessione):
  - perché la divisione con le regole sui "?" non basta nei nostri casi, e che cosa sa fare il modello in più;
  - perché la chiamata al modello dentro `cerca_normativa` si può accendere nella demo senza toccare il Compose
    (`env_file: .env`);
  - perché si restituiscono al massimo k risultati e non k per parte (contratto, token da leggere per il 7B su CPU);
  - come funziona la scelta a turno con k=3 e due parti, e perché dopo si riordina per punteggio;
  - perché con una domanda doppia non si cerca anche la domanda intera;
  - perché nella misura la lista resta nell'ordine dei turni e non per punteggio;
  - perché il criterio si fissa prima della misura e perché le 12 domande si scrivono prima di leggere i frammenti;
  - quale rischio porta `testo_domanda` dell'agente (domanda precedente più una corta) alla divisione.
- **domande doppie: le 12 domande e gli attesi** (quarantacinquesima sessione):
  - perché le domande si approvano prima di leggere i frammenti e gli attesi dopo, in due momenti separati;
  - perché nelle domande dipendenti (M09–M12) la seconda parte punta a un articolo diverso dalla prima;
  - che cosa vuol dire "copertura" di una domanda doppia e perché si conta entro 3;
  - perché `art83_c1` non è atteso per "a che distanza minima?" e che effetto ha sulla misura un atteso che è una
    tabella;
  - a che cosa serve la prova di mutazione su un atteso scritto male, e che cosa proverebbe se il test non fallisse.
- **domande doppie: `divisione.py` e il prompt** (quarantaseiesima sessione):
  - perché `max_tokens` piccolo e timeout breve sono una difesa contro il 7B che deraglia, e che cosa succede alla
    ricerca se scattano;
  - perché "doppia: true" con una parte sola, o con parti uguali alla domanda, si tratta come domanda singola;
  - perché `doppia: "sì"` (stringa) è un errore e non si interpreta come vero;
  - perché un modulo autonomo e non una funzione HTTP in comune con `riscrittura.py`;
  - che cosa è andato storto con le versioni A, B e C del prompt, e perché l'esempio di D è di un altro campo;
  - perché scegliere il prompt su poche domande è rischioso, e che effetto può avere la sovrapposizione di
    argomenti con M04, E15-u e D05 sulla misura;
  - che cosa dimostra una prova di mutazione sul controllo "almeno 2 parti".
- **domande doppie: `cerca_normativa` e la valutazione** (quarantasettesima sessione):
  - perché la divisione si chiama DOPO i controlli di parametri e filtri, e che cosa costerebbe il contrario;
  - perché si ordina per punteggio dopo la scelta a turno e non prima, e perché `sorted` deve essere stabile;
  - con `[[a, b], [a, c]]` e k=2, che cosa sceglie `_scegli_a_turno` e perché la seconda parte resta senza un
    frammento solo suo;
  - perché la divisione non si usa con reranker o riscrittura accesi;
  - perché un guasto della divisione in `cerca_normativa` è un ripiego, mentre nella misura ferma tutto;
  - perché `ricerca_doppie` restituisce i risultati nell'ordine dei turni e non per punteggio, e che cosa ha
    obbligato a cambiare `punteggio_max` in `misura_caso`;
  - perché la misura senza soglia è "prudente" per la copertura delle domande doppie;
  - perché nei test la domanda finta non contiene parole dell'embedding finto, e che cosa proverebbe un test che
    passa anche senza la divisione;
  - perché dopo un `docker compose up --build` la divisione sarebbe accesa senza toccare `.env`, e come si spegne.
- **domande doppie: misura, criterio e regola** (quarantottesima sessione):
  - perché un MRR che scende di 0,104 su 12 casi supera la soglia "un caso", e quanto vale un caso su 12 e su 30;
  - perché il 7B completa "e quando serve?" ma non "Ogni quanto?" scritto come frase a sé, e che cosa cerca
    Qdrant con "Ogni quanto?";
  - perché non si ritocca il prompt guardando gli errori delle domande di misura (misura contaminata);
  - la regola delle parti incomplete in una frase: quali tre segni e perché proprio 4 parole;
  - perché per una parte incompleta si cerca con la domanda intera invece di scartare la divisione, e che danno
    massimo può fare;
  - perché "E se sono stranieri?" (P05) è una prova di generalizzazione della regola;
  - perché il criterio sulle domande vecchie è "necessario ma non sufficiente".
- **regola sulle parti incomplete e misura** (quarantanovesima sessione):
  - perché `_completa` va applicata **dopo** `_pulisci` e che cosa succederebbe invertendo l'ordine;
  - perché una prima lettera minuscola si controlla con `testo[:1].islower()` e che cosa succede con «, una cifra o
    "è";
  - perché la regola non ha cambiato nulla sulle 12 doppie vecchie ma ha riportato la forma agente a 0,688;
  - perché il +3 sulle 8 doppie nuove non è "merito della regola" da sola;
  - che cosa vuol dire un margine di 0,002 sulla soglia delle estese, e perché un 7B a `temperature` 0 può
    comunque cambiare una parte;
  - perché S06 ("Cosa deve garantire il modello di organizzazione") sfugge alla regola;
  - a che cosa serve `--suffisso` e perché le basi vecchie non si sono rimisurate;
  - come un test controlla che le 23 domande siano copiate alla lettera dal design.
- **domande doppie sul sistema vero** (cinquantesima sessione):
  - perché "Quali sanzioni rischia se non li rispetta?" sfugge alla regola e che cosa trova da sola;
  - perché la prova sul sistema vero è un'osservazione e non un criterio, e perché la decisione resta "accesa";
  - perché in 3 domande doppie su 9 la divisione non serve a niente (l'agente non chiama `cerca_normativa`);
  - come si mostra in demo che la divisione funziona (log "parti usate", M08 accesa contro spenta);
  - che cosa costa in tempo la divisione anche su una domanda singola, e perché.

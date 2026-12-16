# retrieval/: Documenti e retrieval

**Proprietario:** Diego (`diegorosiglioni`). Servizio Docker: `ingest` (+ `qdrant`).

## Responsabilità

Acquisizione, pulizia, chunking, metadati, embedding e indicizzazione del D.Lgs. 81/2008;
strumento di ricerca `cerca_normativa` (contratto: [`docs/contratti.md`](../docs/contratti.md), sezione 1).

## Struttura prevista

```
retrieval/
├── Dockerfile             immagine del servizio "ingest" (python -m retrieval.ingest.index)
├── requirements.txt       dipendenze di ingest e del server MCP (versioni fissate: qdrant-client 1.20.1, httpx 0.29.0)
├── requirements-dev.txt   dipendenze solo per lo sviluppo (pytest)
├── configurazione.py      variabili d'ambiente obbligatorie (errore chiaro se mancano)
├── embedding.py           calcola_embedding: POST /v1/embeddings di LM Studio (bge-m3)
├── docs/                  design, piani e handoff del lavoro su retrieval
├── ingest/
│   ├── testo.py           pulizia del testo: marcatori, note, apostrofi → accenti
│   ├── parse.py           XML Normattiva → Titolo / Capo / Sezione / Articolo / Comma / Lettera / Allegato
│   ├── chunk.py           frammenti con metadati
│   └── index.py           embedding + scrittura in Qdrant (idempotente)
├── search.py              cerca_normativa(query, titolo, allegato, k) -> dict  (embedding + Qdrant)
├── rerank.py              riordina: voti del reranker da llama-server (esperimento, spento)
├── riscrittura.py         riscrivi: 0-3 query con il lessico del decreto da LM Studio (esperimento, spento)
├── divisione.py           dividi: le 2-3 parti di una domanda doppia da LM Studio (accesa)
├── valutazione/
│   ├── casi.py            i 31 casi fissi della valutazione della ricerca (domande e frammenti attesi)
│   ├── valuta.py          misura la ricerca sui casi e scrive una tabella Markdown (--etichetta base)
│   ├── query_reali.py     chiede all'agente vero le domande utente e misura le query che passa alla ricerca
│   ├── domande_doppie_*.py prova osservativa sulle domande doppie (ricerca diretta e agente), §8.4
│   ├── doppie.py          copertura delle 12 domande doppie (--etichetta base|doppie) e giudizi sulle singole
│   └── risultati/         un file per misura (AAAA-MM-GG-<etichetta>.md), mai sovrascritto
└── tests/                 test pytest (conftest.py azzera le variabili del retrieval prima di ogni test)
```

## Test

```bash
python -m venv .venv                                              # una volta sola, dalla radice della repo
.venv/Scripts/python -m pip install -r retrieval/requirements.txt -r retrieval/requirements-dev.txt
.venv/Scripts/python -m pytest retrieval/tests -v
```

Senza Docker né LM Studio i 4 test di `tests/test_sistema_vero.py` risultano `skipped`: per farli girare vedi
"Prova sul sistema vero" più sotto. Il quinto (`skipped` senza `llama-server`) prova il reranker: vedi "Reranker
(esperimento)".

`search.py` è importato dal server MCP di Federica: deve restare una funzione Python configurata solo da
variabili d'ambiente e con le dipendenze di [`requirements.txt`](requirements.txt) (`qdrant-client`, `httpx`).

## Ricerca (`cerca_normativa`)

Rispetta il contratto (`docs/contratti.md` su `main`, sezione 1), errori compresi. Design:
[`docs/2026-12-08-indicizzazione-ricerca-design.md`](docs/2026-12-08-indicizzazione-ricerca-design.md).

```python
from retrieval.search import cerca_normativa

risposta = cerca_normativa("formazione carrello elevatore", titolo="III", k=2)
# {"query": ..., "filtri": {"titolo": "III", "allegato": None}, "risultati": [...], "errore": None}
```

Come funziona:

1. normalizza i filtri (`" x-BIS "` → `"X-bis"`, `""` = nessun filtro) e controlla parametri e filtri;
2. controlla che la collezione esista e che sia stata calcolata con il modello `EMBEDDING_MODEL` (lo registra
   `index.py` nei metadati della collezione, vedi "Indicizzazione"): vettori di modelli diversi non sono
   confrontabili, anche con la stessa dimensione, e Qdrant risponderebbe lo stesso con risultati senza senso.
   Il controllo si fa **prima** dell'embedding: con il modello sbagliato LM Studio non viene chiamato;
3. trasforma la domanda in un vettore con **lo stesso modello dei frammenti** (`bge-m3` via LM Studio,
   `embedding.py`), con un timeout di 15 s;
4. chiede a **Qdrant** i `k` frammenti più vicini (somiglianza coseno), con il filtro su `titolo` o
   `allegato` se c'è;
5. `punteggio` = coseno arrotondato a 2 decimali (un coseno negativo diventa 0: il contratto dice 0..1);
6. tiene i frammenti con punteggio ≥ soglia; se non ne resta nessuno, `NESSUN_RISULTATO` con il punteggio
   massimo nel messaggio.

La ricerca è **per significato** (il mock usava parole chiave nascoste, ora tolte), ma trova i passaggi vicini
alle **parole della domanda**: "formazione carrello elevatore" dà per primo l'Allegato V (requisiti dei carrelli
elevatori), non l'art. 73, che è 122° (design §7.1); "formazione per attrezzature di lavoro che richiedono
conoscenze particolari" dà l'art. 73 al 3° posto. "Carrello" non compare in nessun articolo: collegarlo all'art.
73 (e all'Accordo Stato-Regioni) tocca all'**agente**, riformulando la domanda con le parole del decreto.
**Non solleva mai eccezioni** (regola 5 di `CLAUDE.md`): ogni problema
arriva nel campo `errore`, e un `try/except` di sicurezza attorno a tutta la funzione trasforma anche gli errori
imprevisti in `SERVIZIO_NON_DISPONIBILE`.

### Variabili d'ambiente (lette a ogni chiamata)

| Variabile | Effetto | Predefinito |
|---|---|---|
| `QDRANT_URL`, `QDRANT_COLLECTION` | dove sono i frammenti (scritti da `ingest/index.py`) | nessuno: se manca, `SERVIZIO_NON_DISPONIBILE` che la nomina |
| `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL` | LM Studio e modello (`text-embedding-bge-m3`): **gli stessi** dell'ingestion. `EMBEDDING_MODEL` si confronta (testo esatto) con il modello registrato nella collezione | nessuno: come sopra |
| `RETRIEVAL_SOGLIA_PUNTEGGIO` | punteggio minimo per restituire un passaggio; se non è un numero si usa il predefinito | `0.35` (definitiva: vedi sotto) |
| `RERANK_BASE_URL` | indirizzo di `llama-server` con il reranker (es. `http://127.0.0.1:8081/v1`): se c'è, i candidati vengono riordinati, vedi "Reranker (esperimento)" | nessuno: **reranker spento** (anche vuota o di soli spazi) |
| `RISCRITTURA_BASE_URL`, `RISCRITTURA_MODEL` | LM Studio e modello di chat che riscrive la domanda: se ci sono **tutte e due**, si cerca anche con le query riscritte, vedi "Riscrittura della query (esperimento)" | nessuno: **riscrittura spenta** (anche se ne manca una) |
| `LLM_BASE_URL`, `LLM_MODEL` | le variabili dell'**agente** (già in `.env`): se ci sono tutte e due, le domande doppie si dividono, vedi "Domande doppie" | nessuno: **divisione spenta** (anche se ne manca una) |
| `RETRIEVAL_DIVIDI_DOMANDE` | interruttore della divisione: `0` la spegne anche con le `LLM_*` impostate | nessuno: accesa (se ci sono le `LLM_*`) |

La soglia 0,35 viene da una prova su 9 frammenti (design §7). Ricontrollata su tutto il decreto (§7.1): nessuna
soglia separa le domande pertinenti da quelle fuori tema ("quanti giorni di ferie spettano?" arriva a 0,50,
"patentino del muletto", pertinente, solo a 0,42). Quindi 0,35 scarta solo il palesemente estraneo ("chi ha vinto
il campionato di calcio", 0,32) e **decidere se i risultati c'entrano tocca all'agente**: `NESSUN_RISULTATO`
arriva di rado. La prima misura del compito 8 (31 casi, 2026-12-10) lo conferma: nella forma utente nessuna soglia
separa coperti ed estranei (coperto più basso 0,44, estraneo più alto 0,58). Il 2026-12-13 due domande su atti
diversi dal decreto (accordo Stato-Regioni del 2025, art. 2087 del codice civile) sono arrivate a 0,66 e 0,47.
Decisione di Diego (2026-12-13): **0,35 definitiva**, con il reranker spento (la soglia si applica comunque al
coseno, prima dell'eventuale riordino). Numeri e motivi in [`docs/valutazione-ricerca.md`](docs/valutazione-ricerca.md), §5.

### Un esempio per ogni codice di errore

| Chiamata | `errore.codice` |
|---|---|
| `cerca_normativa("")`, `cerca_normativa("formazione", k=0)`, `cerca_normativa("formazione", titolo="III", allegato="VI")` | `PARAMETRI_NON_VALIDI` |
| `cerca_normativa("formazione", titolo="XIV")`, `cerca_normativa("formazione", allegato="III")` (va usato `3A`/`3B`) | `FILTRO_NON_VALIDO` (con `valori_validi`) |
| una domanda fuori tema, o un allegato senza testo (`allegato="VII"`, solo immagini) | `NESSUN_RISULTATO` |
| LM Studio o Qdrant spenti, una variabile mancante, collezione non ancora creata ("eseguire l'ingestion"), collezione calcolata con un modello diverso da `EMBEDDING_MODEL` o senza modello registrato (il messaggio mostra i due nomi e dice di rifare l'ingestion), vettori di dimensione diversa | `SERVIZIO_NON_DISPONIBILE` |

Limiti noti: durante una ricreazione della collezione (`index.py --ricrea`) la ricerca vede una collezione
parziale o assente; il client Qdrant si crea a ogni chiamata (semplice): costa ~0,2 s su ~0,67 s di una ricerca
(misurato il 2026-12-10 e 11, `docs/valutazione-ricerca.md` §6), lasciato così.

## Reranker (esperimento)

Design: [`docs/2026-12-11-reranker-design.md`](docs/2026-12-11-reranker-design.md). È un **esperimento**,
misurato il 2026-12-11 (compito 8, fase 4; confronto in [`docs/valutazione-ricerca.md`](docs/valutazione-ricerca.md),
§7): si accende solo a mano, con una variabile d'ambiente; spento, `cerca_normativa` è esattamente quella descritta
sopra. Nella demo e nei container è **spento**: decisione di Diego del 2026-12-15, dopo la misura delle query
reali dell'agente (§8 dello stesso documento: sulle 30 domande nuove il guadagno della fase 4 non si ripete, e costa
~9 s a ricerca).

**Cosa fa.** La ricerca confronta due vettori calcolati separatamente: domanda e frammento non si "vedono" mai
insieme. Un **reranker** (cross-encoder, qui `bge-reranker-v2-m3`) legge domanda e frammento **insieme** e dà un
voto di pertinenza: può portare in alto un frammento che il coseno aveva lasciato più in basso. Il codice è in
[`rerank.py`](rerank.py) (chiamata HTTP, gemello di `embedding.py`) e nel passo di riordino di `search.py`.

**Come si accende** (dall'host, Windows). LM Studio non sa usare un modello come reranker: lo serve
`llama-server` di llama.cpp (build `b12977` con Vulkan, fuori dalla repo), con il modello GGUF scaricato da LM
Studio:

```powershell
& "C:\Users\diegorosiglioni\llama.cpp\b12977-vulkan\llama-server.exe" `
  -m "C:\Users\diegorosiglioni\.lmstudio\models\gpustack\bge-reranker-v2-m3-GGUF\bge-reranker-v2-m3-Q8_0.gguf" `
  --reranking --host 127.0.0.1 --port 8081 -c 8192 -np 1 -b 4096 -ub 4096 -ngl 99
$env:RERANK_BASE_URL="http://127.0.0.1:8081/v1"   # nell'altro terminale, quello di Python
```

`-ub 4096` deve essere almeno quanto i token della coppia domanda + frammento più lunga (`art2_c1_a`, ~1.800
token). `127.0.0.1` e non `localhost`: su Windows `localhost` prova prima IPv6 e costa ~2 s a chiamata.

**Cosa cambia in `cerca_normativa`** con `RERANK_BASE_URL` impostata:

1. a Qdrant si chiedono **50 candidati** (`CANDIDATI_RERANK`, fisso: non dipende da `k`), non `k`;
2. la soglia (`RETRIEVAL_SOGLIA_PUNTEGGIO`) si applica al **coseno**, come oggi, **prima** del riordino; se non
   resta nessun candidato, `NESSUN_RISULTATO` come oggi e il reranker non viene chiamato;
3. il reranker dà un voto a ogni candidato rimasto (letto sul campo `testo`); si ordinano dal voto più alto (a
   parità resta l'ordine del coseno) e si tengono i primi `k`;
4. `punteggio` = **voto del reranker** passato per la sigmoide (llama-server dà voti grezzi, anche negativi: la
   sigmoide li porta in 0..1, come vuole il contratto), arrotondato a 2 decimali. Attenzione: un passaggio può
   avere `punteggio` **sotto la soglia** (es. 0,01): ha superato la soglia sul coseno, ed è il reranker a
   giudicarlo poco pertinente. Una soglia sui voti **non c'è**: nella fase 4 nessuna separa le domande coperte
   dalle estranee (coperte con l'atteso al 1° posto anche a 0,04; `docs/valutazione-ricerca.md`, §7.3).

Il formato della risposta non cambia. Se il reranker non risponde (spento, errore HTTP, timeout di 60 s, risposta
malformata): `SERVIZIO_NON_DISPONIBILE` con "reranker" e l'indirizzo nel messaggio, **senza ripiego** sull'ordine
del coseno (un ripiego silenzioso falserebbe la misura).

**Dove è acceso.** Solo sul computer di chi imposta la variabile. Nei container (Compose, `mcp_server` di
Federica) `RERANK_BASE_URL` non c'è, quindi il reranker è **spento**; anche nei test (`conftest.py` la toglie a
ogni test).

**Tempi** (portatile di Diego): ~7 s per i 50 candidati con Vulkan, ~20 s sul solo processore. Nella misura della
fase 4 (31 casi, Vulkan): **9,8 s** a ricerca in media (massimo 15,3 s) con il reranker, **0,67 s** senza.

**Limiti.** Il reranker riordina solo i candidati che riceve: un frammento oltre il 50° per coseno (es. l'art. 73
per "formazione carrello elevatore", 122°) resta perso.

**La misura.** Con Qdrant, LM Studio e `llama-server` accesi, le 4 variabili di "Prova sul sistema vero" e
`RERANK_BASE_URL`:

```bash
.venv/Scripts/python -m retrieval.valutazione.valuta --etichetta reranker
```

Stessi 31 casi e 50 candidati di `base`, riordinati dal reranker **senza soglia** (posizioni confrontabili con
`base`); nel file la riga `punteggio` dice "voto del reranker (sigmoide)". Limite: qui il reranker riordina tutti i
50, mentre `cerca_normativa` toglie prima quelli con coseno sotto la soglia.

## Riscrittura della query (esperimento)

Design: [`docs/2026-12-15-riscrittura-query-design.md`](docs/2026-12-15-riscrittura-query-design.md) (lezione 8,
slide 10–11 e 25). È un **esperimento**, misurato il 2026-12-15 e **spento** per decisione di Diego: peggiora la
ricerca (sulle 30 domande estese l'atteso nei primi 5 scende da 25 a 20) e costa ~5 s a ricerca. Numeri, diagnosi
e decisione in [`docs/valutazione-ricerca.md`](docs/valutazione-ricerca.md), §8.3. Spenta, `cerca_normativa` è
esattamente quella descritta sopra.

**Cosa fa.** Molte domande non trovano il frammento perché usano **parole diverse** da quelle del decreto
("respira i fumi" contro "agenti chimici"). Un modello di chat (LM Studio, `temperature` 0, risposta in JSON con
schema) scrive da 1 a 3 query con il lessico del decreto ([`riscrittura.py`](riscrittura.py)); si cerca con la
domanda originale **più** quelle query e si fondono le liste con la **Reciprocal Rank Fusion** (RRF): ogni lista dà
a un frammento 1 / (60 + posto) e si sommano.

**Come si accende** (dall'host, con il modello di chat caricato in LM Studio):

```bash
export RISCRITTURA_BASE_URL="http://127.0.0.1:1234/v1"
export RISCRITTURA_MODEL="qwen2.5-7b-instruct-1m"
```

**Cosa cambia in `cerca_normativa`** con le due variabili impostate:

1. la domanda va al modello, che restituisce 0..3 query (vuote, doppioni e la domanda stessa tolti; al massimo
   200 caratteri ciascuna);
2. si cerca con la domanda e con ogni query: **50 candidati** per lista (`CANDIDATI_RERANK`), con lo stesso filtro
   `titolo`/`allegato` per tutte;
3. la soglia si applica al **coseno** di ogni lista, **prima** della fusione;
4. le liste si fondono con la RRF (ogni frammento una volta sola) e si tengono i primi `k`; `punteggio` = voto RRF
   diviso il massimo possibile (1° in tutte le liste), quindi 0..1 come vuole il contratto, **ma non è un coseno**;
5. se il reranker è acceso, riordina i candidati fusi rispetto alla domanda originale.

Se il modello non dà query nuove resta una lista sola: niente fusione, i punteggi restano coseni. Se la riscrittura
non riesce (modello spento, timeout di 60 s, risposta non valida) si cerca con la **sola domanda**, cioè la ricerca
di oggi, e lo si scrive nel log (`riscrittura non riuscita, si cerca con la sola domanda`): la riscrittura non fa mai
arrivare un errore all'agente. Il formato della risposta non cambia.

**Dove è accesa.** Solo sul computer di chi imposta le due variabili: non sono in `.env.example` né nel Compose,
quindi nei container è **spenta**; anche nei test (`conftest.py` le toglie a ogni test).

**Perché va peggio** (§8.3.2): il modello 7B spezza spesso la domanda in parole singole (`obbligo`, `uso`,
`RSPP`), che trovano frammenti qualsiasi; e con la RRF su 50 candidati conta più "in quante liste" che "a che
posto", così tre liste rumorose mettono in minoranza il 1° posto della domanda. Un secondo prompt (frasi complete)
ha fatto deragliare il modello ed è stato annullato.

**La misura.** Con Qdrant e LM Studio accesi (embedding e modello di chat), le 4 variabili di "Prova sul sistema
vero" e le due della riscrittura:

```bash
.venv/Scripts/python -m retrieval.valutazione.valuta --etichetta riscrittura
```

Stessi 31 casi di `base`, 50 candidati per query, fusi, **senza soglia**; nel file la riga `punteggio` dice "RRF
normalizzato (domanda + query riscritte)". Nella misura **non c'è ripiego**: se la riscrittura non riesce la misura
si ferma dicendo il caso (ripiegare vorrebbe dire misurare `base` chiamandola "riscrittura").

## Domande doppie

Design: [`docs/2026-12-15-domande-doppie-design.md`](docs/2026-12-15-domande-doppie-design.md); piano:
[`docs/2026-12-15-domande-doppie-piano.md`](docs/2026-12-15-domande-doppie-piano.md). **Accesa** (decisione del
16/12): ha passato il criterio fissato prima della misura (copertura delle domande doppie, domande singole non
peggiori, tempo), sulle domande nuove e su quelle vecchie, con un margine stretto sulle 30 estese e ~5–9 s in più a
ricerca. Numeri e casi che cambiano in [`docs/valutazione-ricerca.md`](docs/valutazione-ricerca.md), §8.5.
**Limite noto**: una parte che si riferisce alla prima con un pronome ("Quali sanzioni rischia se non **li**
rispetta?") ha abbastanza parole per passare la regola e si cerca senza il suo soggetto (domanda del preposto: l'art.
56 sparisce, §8.5).

**Il problema** ([`docs/valutazione-ricerca.md`](docs/valutazione-ricerca.md), §8.4). Con una domanda che ne
contiene due ("chi deve fare X e ogni quanto?") una sola ricerca trova gli articoli di **tutte e due** le parti tra
i primi 5 solo in 1 caso su 3: la parte con i coseni più alti prende tutti i posti.

**Cosa fa.** Il modello dell'agente (LM Studio, `temperature` 0, risposta in JSON con schema, al massimo 150 token e
20 s) dice se la domanda è doppia e, se sì, la riscrive come 2–3 domande **complete** ("Ogni quanto?" diventa
"Ogni quanto va fatta la formazione?"), in [`divisione.py`](divisione.py).

**Regola sulle parti incomplete** (design
[`docs/2026-12-15-domande-doppie-regola-design.md`](docs/2026-12-15-domande-doppie-regola-design.md)). Il 7B non
sempre completa le parti: una parte con **meno di 4 parole**, che **comincia con la minuscola** o che **finisce con
":"** si cerca con la **domanda intera** al suo posto (`parte_incompleta`, nel codice e non nel prompt). Esempio:
"Le macchine dell'officina vanno controllate? Ogni quanto?" → ricerche "Le macchine dell'officina vanno
controllate?" e la domanda intera (non "Ogni quanto?"). Se così restano meno di 2 ricerche diverse, si fa la
ricerca di oggi.

Poi `cerca_normativa`:

1. fa una ricerca per **parte** (la domanda intera si cerca solo al posto di una parte incompleta), `k`
   candidati per lista, con lo stesso filtro `titolo`/`allegato` per tutte e un solo embedding per tutte le parti;
2. applica la soglia al coseno di ogni lista; se **tutte** sono vuote, `NESSUN_RISULTATO` come oggi (una parte
   senza risultati lascia i posti alle altre);
3. sceglie i `k` risultati **a turno** (`_scegli_a_turno`): il 1° di ogni parte, poi il 2° di ogni parte, e così
   via; un frammento già preso si salta. Con `k=3` e 2 parti: 2 posti alla prima e 1 alla seconda;
4. li ordina per `punteggio` decrescente: `punteggio` resta il **coseno** e il contratto non cambia (al massimo
   `k` risultati, ordinati dal più alto, `query` = la domanda ricevuta).

Domanda singola, oppure divisione non riuscita (modello spento, timeout, risposta non valida): la ricerca di
sempre con la domanda intera; il guasto si scrive nel log (`divisione non riuscita, si cerca con la domanda
intera`), mai un errore all'agente. Le parti usate si scrivono nel log (`parti usate: [...]`). I controlli di
parametri e filtri vengono **prima**: un errore del contratto non costa secondi di modello.

**Quando è accesa.** Se `LLM_BASE_URL` e `LLM_MODEL` sono impostate e `RETRIEVAL_DIVIDI_DOMANDE` non vale `0`, con
reranker e riscrittura spenti (esperimenti separati, misurati uno per volta). Nei container le `LLM_*` ci sono già
(`mcp_server` legge tutto `.env`): dopo un `docker compose up --build` con questo codice è **accesa**. Per
spegnerla senza toccare il codice:

```bash
# in .env, poi docker compose up -d mcp_server
RETRIEVAL_DIVIDI_DOMANDE=0
```

Nei test è sempre spenta (`conftest.py` toglie le tre variabili): i test sostituiscono `divisione.dividi`.

## Ingestion

### Parsing (`ingest/testo.py`, `ingest/parse.py`)

`leggi_decreto(percorso)` legge `data/raw/dlgs81_2008_akn.xml` e restituisce il decreto come oggetti
Python (`dataclass`): 321 articoli, ognuno con Titolo, Capo e Sezione (numero e nome), rubrica, commi e
lettere separate, più i 55 allegati. Niente file intermedi: `chunk.py` importa direttamente il risultato.
Design: [`docs/2026-12-01-parse-design.md`](docs/2026-12-01-parse-design.md); piano:
[`docs/2026-12-01-parse-piano.md`](docs/2026-12-01-parse-piano.md).

Comando di controllo (statistiche, avvisi e un articolo completo):

```bash
.venv/Scripts/python -m retrieval.ingest.parse --articolo 37
```

Decisioni principali:

- **Pulizia** (`testo.py`): via i marcatori di modifica `((` `))` e le note `---- AGGIORNAMENTO (n) ...`
  (sempre in fondo al testo: si taglia fino alla fine). Un numero tra doppie parentesi `((15))` si toglie
  solo se l'articolo o l'allegato ha la nota `AGGIORNAMENTO (15)` (è un rinvio); altrimenti è un valore
  modificato e resta: art. 138 c.2 "non superiore a ((20)) centimetri" → "20 centimetri".
- **Accenti**: nel file le lettere accentate sono scritte con l'apostrofo (`e'`, `attivita'`, `perche'`).
  Vocale + apostrofo a fine parola diventa accento: acuto per `-ché`, `né`, `sé`, grave negli altri casi
  (anche dopo un'elisione: `l'attivita'` → `l'attività`, `c'e'` → `c'è`). Restano come sono `po'` e i
  refusi dell'originale `gru'`, `autogru'`, `occorrere'`, e le virgolette (`'raccomandato'`).
- **Titoli, capi e sezioni**: nell'XML i `<chapter>` sono piatti e uno può aprire due livelli
  ("Titolo I PRINCIPI COMUNI Capo I ..."): si scorrono in ordine ricordando la posizione corrente.
  Nomi in maiuscolo resi leggibili (`PRINCIPI COMUNI` → `Principi comuni`).
- **Commi irregolari**: numero dentro il testo (`((4-bis. ...`), lettere in paragrafi separati (artt. 208,
  212: riattaccate al comma precedente), 6 articoli abrogati.
- **Commi "incollati"**: negli artt. 18, 29, 99 e 211 l'XML lascia alcuni commi dentro il comma precedente
  (es. art. 29: i commi 5–7 sono nel testo del comma 4). Su Normattiva sono commi veri: si separano con
  l'elenco fisso `COMMI_INCOLLATI` (non con una regola automatica, che sbaglierebbe sugli artt. 139 e 300).
  Il comma senza numero dell'art. 211 diventa il comma "1". In tutto **1.114 commi**, tutti con un numero.
  Design: [`docs/2026-12-08-commi-incollati-design.md`](docs/2026-12-08-commi-incollati-design.md).
- **Allegati**: numero nella forma del contratto (`I-bis`, `3A`, `XLIII-ter`), testo intero con gli a capo
  (la divisione in blocchi di righe è di `chunk.py`; la prima riga "ALLEGATO X" si toglie solo dopo averla controllata,
  altrimenti resta e va negli avvisi), nome dalla prima riga con 4 correzioni a mano (XXII, XXVIII,
  XLIII-ter, XLIX). `solo_immagini` sugli allegati elencati nel contratto, `abrogato` su XXXIX.
- **Avvisi**: ciò che non si interpreta con certezza va in `Decreto.avvisi`, mai scartato in silenzio. Oggi
  ci sono 3 avvisi, tutti verificati e corretti: nel Titolo IX, Capo II l'XML apre la Sezione II senza una
  Sezione I (gli artt. 233–234 restano senza sezione); `((20))` nell'art. 138 e `((5))` nell'Allegato I-bis
  sono tenuti come valori perché non hanno una nota (vedi "Pulizia"). Un avviso nuovo va guardato a mano.
- **Da sapere per il chunking**: alcune lettere sono scritte dentro il testo del comma, senza struttura
  nell'XML (es. art. 37, comma 11: "contenuti minimi:a) ... b) ..."); restano nel testo del comma.

### Chunking (`ingest/chunk.py`)

`crea_frammenti(decreto)` trasforma il decreto letto da `parse.py` nei **frammenti** che `index.py` trasformerà in
vettori: ognuno è un `Frammento` (dataclass `frozen`) con tutti i campi del contratto tranne `punteggio`, con gli
stessi nomi (`index.py` userà `asdict`). Il `testo` comincia sempre con un'intestazione (`"Art. 73 - Informazione,
formazione e addestramento"` oppure `"Allegato IV - Requisiti dei luoghi di lavoro"`), così ogni frammento si
capisce da solo anche senza i metadati. Design: [`docs/2026-12-08-chunk-design.md`](docs/2026-12-08-chunk-design.md);
piano: [`docs/2026-12-08-chunk-piano.md`](docs/2026-12-08-chunk-piano.md).

| Caso | `id` | `fonte` |
|---|---|---|
| Comma | `art73_c4` | `D.Lgs. 81/2008, art. 73, comma 4` |
| Lettera (un frammento per lettera, con l'introduzione del comma ripetuta) | `art2_c1_aa` | `D.Lgs. 81/2008, art. 2, comma 1, lettera aa)` |
| Parte di un comma lungo (dalla seconda: `"1. [...] "` davanti) | `art19_c1_p2` | quella del comma |
| Blocco di righe di un allegato | `allIV_p12` | `D.Lgs. 81/2008, Allegato IV` |

`url` è la pagina Normattiva dell'articolo con il numero senza trattini (`~art3bis`: con `~art3-bis` Normattiva
aprirebbe l'art. 3); `None` per gli allegati, che non hanno un indirizzo stabile.

`versione` è la data del testo consolidato (`"2026-04-07"`, l'ultima modifica incorporata), uguale per tutti i
frammenti: `parse.py` la legge dall'XML (`act/meta/identification/FRBRExpression/FRBRdate`, vedi
[`data/raw/README.md`](../data/raw/README.md)) e la mette in `Decreto.versione`; se manca, la lettura si ferma con
un errore invece di scrivere frammenti senza versione.

- **Limite**: `LIMITE_CARATTERI = 1500`, intestazione compresa (al massimo un token per carattere con
  `bge-m3`, quindi sotto i 2.048 token di contesto con cui LM Studio lo carica: vedi "Indicizzazione").
  Unica eccezione voluta: la lettera a) dell'art. 2 c.1 (1.780 caratteri), lasciata intera.
- **Commi lunghi** (13, senza lettere): divisi per frasi (dopo `.` `;` `:` seguiti da maiuscola, virgoletta,
  parentesi o marcatore di lettera come `b) `; non dopo `D.Lgs. 81` o `art. 3`), poi alle virgole, poi tra
  le parole; le frasi si rimettono insieme finché stanno nel limite.
- **Allegati**: blocchi di righe consecutive, le righe vuote saltate; una riga non si spezza mai.
- **Esclusi** (l'agente li citerebbe come norma in vigore): 6 articoli abrogati, 7 commi "COMMA ABROGATO",
  9 lettere "SOPPRESSA"/"ABROGATA", l'Allegato XXXIX (abrogato) e i 7 allegati pubblicati solo come immagine.
- **Stabilità degli `id`**: dipendono solo dai numeri e dall'ordine di parti e blocchi; a parità di XML e di
  limite sono sempre uguali. Se cambia il testo vigente o il limite, i `_p{k}` possono spostarsi: si rifà
  l'ingestion completa.

Comando di controllo (conteggi; `--id` stampa un frammento con tutti i campi, `--articolo` i frammenti di un
articolo, testi interi):

```bash
.venv/Scripts/python -m retrieval.ingest.chunk
.venv/Scripts/python -m retrieval.ingest.chunk --id art19_c1_p2
.venv/Scripts/python -m retrieval.ingest.chunk --articolo 29
```

```text
Frammenti: 2322
  commi interi: 876
  lettere: 1065
  parti di commi lunghi: 30
  blocchi di allegato: 351
Oltre il limite di 1500 caratteri: art2_c1_a (1780)
```

Limiti noti:

- Art. 34 c.1: il testo finisce con `"1- bis. COMMA ABROGATO ..."`, un comma abrogato rimasto dentro il comma 1
  nell'XML; finisce nel frammento `art34_c1` (non sposta testo vigente).
- Annotazioni redazionali dentro testi vigenti: `"PERIODO SOPPRESSO ..."` (artt. 51 c.8, 93 c.1, 235 c.3),
  `"2) NUMERO SOPPRESSO"` (art. 222 c.1), due righe `"NUMERO SOPPRESSO"` nell'Allegato I-bis: restano nei frammenti.
- I rinvii a nota tra parentesi singole (`"(14)"`) restano nel testo.
- Il contenuto dei 7 allegati solo immagini non è ricercabile.
- Gli allegati si citano per intero (`"Allegato IV"`), non al punto (`"Allegato IV, punto 1.3.1"`).
- Un comma senza numero oltre il limite non si dividerebbe (il contratto non ha un `id` per le sue parti), e uno
  con lettere darebbe un frammento solo `art5` con tutte le lettere (nemmeno per loro c'è un formato di `id`); nel
  decreto vigente non ce ne sono. Se due frammenti avessero lo stesso `id` (es. due commi senza numero nello
  stesso articolo) `crea_frammenti` si ferma con un `ValueError`: in Qdrant il secondo sovrascriverebbe il primo.
- I tagli per frase non sempre cadono in un punto elegante: nell'art. 300 c.1 (testo citato con numerazione
  interna) `art300_c1_p1` finisce con `" 3."` e la p2 comincia dal testo di quel punto; nell'art. 3 c.2 la frase
  troppo lunga si divide a una virgola (`"... articolo 17, comma 3,"` | `"della legge 23 agosto 1988 ..."`).
  Nessun testo si perde.
- `test_nessun_testo_abrogato` riconosce anche varianti di abrogazione che `chunk.py` oggi non esclude
  (`"COMMA SOPPRESSO"`, `"NUMERO ABROGATO"`...): se un XML aggiornato le introduce, il test fallisce e va
  aggiornato l'elenco in `chunk.py`.

### Indicizzazione (`ingest/index.py`)

Design: [`docs/2026-12-08-indicizzazione-ricerca-design.md`](docs/2026-12-08-indicizzazione-ricerca-design.md).

Legge il decreto, crea i frammenti, calcola gli embedding con **LM Studio** (modello `bge-m3`, sull'host) a
lotti di 32 e li scrive in una collezione **Qdrant**:

- **id del punto**: `uuid5` calcolato dall'`id` del frammento (Qdrant accetta solo interi o UUID), sempre lo
  stesso a ogni ingestion;
- **vettore**: l'embedding del testo; dimensione ricavata dal primo embedding (1.024 per `bge-m3`), distanza
  coseno;
- **payload**: tutti i campi del frammento (quelli del contratto tranne `punteggio`, quindi anche `versione`), con
  un indice `keyword` su `titolo` e `allegato` per i filtri;
- **metadati della collezione**: `{"modello_embedding": <EMBEDDING_MODEL>, "versione": <versione del testo>}`,
  registrati alla creazione (servono `qdrant-client` ≥ 1.16 e un Qdrant che li conservi). Stanno nella collezione
  e non in un file a parte, così nascono e spariscono con i vettori. Li usano l'idempotenza (qui sotto) e il
  controllo del modello di `cerca_normativa`. Per vederli:
  `curl -s http://127.0.0.1:6333/collections/dlgs81_2008` (campo `result.config.metadata`).

```bash
python -m retrieval.ingest.index            # salta se la collezione è già completa
python -m retrieval.ingest.index --ricrea   # rifà tutto comunque
```

Variabili d'ambiente obbligatorie (nessun valore predefinito nel codice: se ne manca una, si ferma subito e dice
quale): `QDRANT_URL`, `QDRANT_COLLECTION`, `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL`. I comandi per lanciarla da
Windows sul sistema vero sono più sotto ("Prova sul sistema vero").

**Idempotenza: "salta solo se completa".** Se la collezione esiste, ha tanti punti quanti frammenti **e** i suoi
metadati coincidono (stesso `EMBEDDING_MODEL`, stessa versione del testo), non fa niente (un `docker compose up`
ripetuto non ricalcola gli embedding). Altrimenti la cancella e la rifà da zero: dopo un'ingestion interrotta a
metà, dopo un cambio di modello o di testo vigente, e per una collezione creata prima dei metadati (non ne ha).
Alla fine controlla che i punti siano tanti quanti i frammenti e stampa
`Modello: text-embedding-bge-m3. Versione del testo: 2026-04-07.`

Limiti noti:

- Serve LM Studio acceso con `bge-m3` caricato, con un contesto di **almeno 2.048 token** (il predefinito):
  oltre, LM Studio tronca il testo **in silenzio**.
- "Completa" non vede un cambio di chunking che non cambia il numero di frammenti: lì serve `--ricrea`.
- Il modello registrato è il **nome** in `EMBEDDING_MODEL`: LM Studio calcola con il modello caricato, qualunque
  nome riceva. Se è caricato un altro modello, nessun controllo se ne accorge (a dimensione diversa, la ricerca
  dà `SERVIZIO_NON_DISPONIBILE`).
- Durante una ricreazione la ricerca vede una collezione parziale o assente.

### Prova sul sistema vero (da Windows, fuori dai container)

Servono **Docker Desktop** acceso (per Qdrant) e **LM Studio** acceso sull'host con `text-embedding-bge-m3`
caricato (contesto ≥ 2.048 token). Fuori dai container gli indirizzi sono `127.0.0.1` (dentro sarebbero `qdrant`
e `host.docker.internal`). Tutto dalla radice della repo.

**`127.0.0.1`, non `localhost`**: su Windows `localhost` prova prima l'indirizzo IPv6 `::1`, ma LM Studio ascolta
solo su IPv4 (`127.0.0.1`); la connessione è rifiutata e Windows rinuncia dopo circa 2 s, poi passa a IPv4. Ogni
ricerca costava così ~2,7 s invece di ~0,65 s (misurato il 2026-12-10, `docs/valutazione-ricerca.md` §6). Nei
container non succede: `host.docker.internal` è IPv4.

```bash
# Git Bash
docker compose up -d qdrant        # solo Qdrant (porta 6333, dati nel volume qdrant_data)
curl -s http://127.0.0.1:6333/collections
export QDRANT_URL=http://127.0.0.1:6333 QDRANT_COLLECTION=dlgs81_2008 \
       EMBEDDING_BASE_URL=http://127.0.0.1:1234/v1 EMBEDDING_MODEL=text-embedding-bge-m3
export PYTHONIOENCODING=utf-8      # facoltativo: senza, Git Bash stampa "gi�" invece di "già"
.venv/Scripts/python -m retrieval.ingest.index                                  # ingestion
.venv/Scripts/python -m pytest retrieval/tests/test_sistema_vero.py -v -rs      # test sul sistema vero
```

```powershell
# PowerShell
docker compose up -d qdrant
$env:QDRANT_URL="http://127.0.0.1:6333"; $env:QDRANT_COLLECTION="dlgs81_2008"
$env:EMBEDDING_BASE_URL="http://127.0.0.1:1234/v1"; $env:EMBEDDING_MODEL="text-embedding-bge-m3"
.venv/Scripts/python -m retrieval.ingest.index
.venv/Scripts/python -m pytest retrieval/tests/test_sistema_vero.py -v -rs
```

Misurato il 2026-12-09 (Qdrant 1.20.3, LM Studio con `bge-m3` Q8_0): **2.322 punti** da 1.024 dimensioni in
**9 min 30 s** (73 lotti da 32); il rilancio vede la collezione completa e finisce in ~2 s. Il 2026-12-10, con i
metadati: la collezione del giorno prima (senza metadati) è stata rifatta **da sola**, senza `--ricrea`, in
**8 min 20 s**; il rilancio dice `già completa` in 0,4 s (Qdrant 1.20.3 conserva i metadati). I 4 test di
[`tests/test_sistema_vero.py`](tests/test_sistema_vero.py) **leggono soltanto** e si **saltano da soli**
(`skipped`, con il motivo se si usa `-rs`) se manca una variabile, LM Studio o Qdrant non rispondono o la
collezione non è completa: senza servizi la suite resta verde. Con una variabile impostata e un servizio spento
il salto impiega 10–20 s (misurato con `localhost`, che su Windows prova prima IPv6 e poi IPv4).

Anche da qui l'ingestion **aspetta Qdrant**: se è spento non si ferma subito, ma stampa
`In attesa di Qdrant (http://127.0.0.1:6333)...` e dà l'errore dopo circa 30 s (vedi "Attesa di Qdrant" nella
sezione seguente).

### Con Docker (servizio `ingest`)

Design: [`docs/2026-12-09-ingest-docker-design.md`](docs/2026-12-09-ingest-docker-design.md). L'immagine
([`Dockerfile`](Dockerfile)) contiene il codice di `retrieval/` e il testo del decreto (`data/raw/`, vigenza
2026-11-30) e lancia `python -m retrieval.ingest.index`: legge il decreto, crea i frammenti, chiede gli embedding a
LM Studio sull'host e li scrive in Qdrant, poi **esce** (esecuzione singola, `restart: "no"`).

Prima di cominciare serve:

- **Docker Desktop** acceso;
- **LM Studio** acceso sull'host con `text-embedding-bge-m3` **caricato a mano** (contesto ≥ 2.048 token);
- un **`.env`** con le variabili di [`.env.example`](../.env.example), comprese `EMBEDDING_BASE_URL` e
  `EMBEDDING_MODEL` (PR #5). Con un `.env` vecchio `ingest` si ferma subito e dice quale variabile manca:
  `Errore: Variabile d'ambiente EMBEDDING_BASE_URL mancante o vuota: impostarla nel file .env (vedi .env.example).`

```bash
docker compose up --build                   # tutto il sistema: ingest parte insieme a Qdrant
docker compose run --rm ingest              # solo l'ingestion (fa partire anche Qdrant se è spento)
docker compose run --rm ingest --ricrea     # rifà tutto anche se la collezione è completa
docker compose logs ingest                  # i messaggi dell'ultima esecuzione
```

Misurato il 2026-12-09 (Windows 11, Docker Desktop, Qdrant 1.20.3, LM Studio con `bge-m3`):

- immagine di **346 MB** (125 MB di dipendenze: `qdrant-client` porta con sé `numpy` e `grpcio`; niente PyTorch,
  gli embedding li calcola LM Studio);
- prima ingestion (o `--ricrea`): **2.322 punti** da 1.024 dimensioni in **6 min 40 s** (73 lotti da 32);
- collezione già completa: `Collezione dlgs81_2008 già completa (2322 punti): niente da fare.` in **~3 s**.

**Attesa di Qdrant.** `depends_on` fa partire prima il container di Qdrant, ma non aspetta che risponda: per
questo `index.py` controlla `GET /readyz` ogni 2 s, per al massimo **circa 30 s** (stampa una volta
`In attesa di Qdrant (http://qdrant:6333)...`). Se Qdrant non arriva:
`Errore: Qdrant non pronto dopo circa 30 s (http://qdrant:6333).` (provato con `--no-deps` e Qdrant fermo: 35 s,
avvio del container compreso). Il limite è sul tempo e non sul numero di tentativi, perché con Qdrant spento ogni
tentativo dura ~8 s (il DNS di Docker impiega tanto a dire che il nome `qdrant` non esiste).

Errori tipici e cosa fare:

| Messaggio | Cosa fare |
|---|---|
| `Errore: Variabile d'ambiente ... mancante o vuota` | aggiungerla al `.env` (vedi `.env.example`) |
| `Errore: Servizio di embedding non raggiungibile ...` o `... ha risposto con un errore ...` | accendere LM Studio, caricare `bge-m3`, controllare `EMBEDDING_MODEL` |
| `Errore: Risposta non valida dal servizio di embedding ...` | la risposta non ha il formato degli embedding: controllare che `EMBEDDING_BASE_URL` sia l'indirizzo di LM Studio con `/v1` e che sia caricato `bge-m3` |
| `Errore: Qdrant non pronto dopo circa 30 s ...` | `docker compose up -d qdrant`, poi rilanciare |
| `Errore: Qdrant non ha conservato i metadati della collezione ...` | l'immagine di Qdrant è più vecchia dei metadati delle collezioni (succede con un `qdrant:latest` vecchio in cache): `docker compose pull qdrant` (o una versione fissata, es. 1.20.3), poi rilanciare. L'ingestion si ferma al primo lotto |
| `Errore: Qdrant non raggiungibile o in errore ...` | Qdrant era pronto ma è caduto durante l'ingestion: `docker compose up -d qdrant`, poi rilanciare `ingest` (rifà la collezione parziale) |

Limiti noti:

- **Ingestion interrotta** (Ctrl+C, LM Studio spento a metà...): resta una collezione **parziale** che
  `cerca_normativa` usa **in silenzio** (meno risultati, nessun errore) finché non si rilancia `ingest`, che se ne
  accorge (meno punti dei frammenti) e la rifà da zero.
- **Linux**: `host.docker.internal` funziona solo con `extra_hosts: ["host.docker.internal:host-gateway"]`,
  già presente in `docker-compose.yml` per `ingest` e `mcp_server` (PR #6). Su Windows e Mac con Docker Desktop
  non servirebbe.

## Query per la valutazione

Le domande di prova sono **31 casi fissi** in [`valutazione/casi.py`](valutazione/casi.py) (design:
[`docs/2026-12-09-valutazione-ricerca-design.md`](docs/2026-12-09-valutazione-ricerca-design.md)): 12 argomenti
**coperti** dal decreto, ognuno in forma **utente** e in forma **agente**, 3 **non coperti** e 4 **fuori tema**. Le
domande non si ritoccano dopo aver visto i risultati (regole fisse, design §3).

La misura si lancia con Qdrant e LM Studio accesi e le 4 variabili d'ambiente di "Prova sul sistema vero":

```bash
.venv/Scripts/python -m retrieval.valutazione.valuta --etichetta base
```

Stampa la tabella e la scrive in `valutazione/risultati/AAAA-MM-GG-base.md` (se il file esiste già si ferma: le
misure non si sovrascrivono). In testa al file c'è il commit del codice misurato: se finisce con `-modificato`, il
codice in `retrieval/` aveva modifiche non ancora committate (risultati e documenti esclusi). Il commento dei
risultati, la decisione sulla soglia e i limiti sono in [`docs/valutazione-ricerca.md`](docs/valutazione-ricerca.md).

Non coperte: il sistema deve rispondere che il decreto non contiene la risposta, senza inventare articoli. Con la
ricerca vera di solito **non** arriva `NESSUN_RISULTATO` (punteggi fino a 0,58, sopra la soglia): arrivano passaggi
poco pertinenti e deve accorgersene l'agente.

- Quanti giorni di ferie spettano a un lavoratore? (materia del contratto collettivo, non del decreto)
- Si può fumare in ufficio? (divieto di fumo: legge n. 3/2003; il decreto vieta di fumare solo in zone
  particolari, artt. 238, 257, 273)
- Cosa prevede l'accordo Stato-Regioni del 2025? (non è nel decreto)

**"Quante ore di formazione servono per il carrello elevatore?" è invece coperta** (design §6.1): la risposta giusta
dell'agente è citare l'art. 73, comma 5 (la durata la stabilisce la Conferenza Stato-Regioni) e dire che il numero
di ore non è nel decreto. Per farlo la ricerca deve trovare `art73_c5`, e oggi non lo trova tra i primi 50
(`docs/valutazione-ricerca.md`, §3.2).

### Query reali dell'agente (`valutazione/query_reali.py`)

La forma **agente** dei casi era un'ipotesi su come l'agente riformula la domanda. Questo comando la sostituisce con
il dato vero: fa all'agente le domande **in forma utente** (una conversazione nuova per ognuna, `POST /chat`,
contratto §3), legge dalla risposta gli `argomenti` delle chiamate a `cerca_normativa` e le `fonti` citate, e misura
dove finisce l'atteso con **quelle** query e **quei** filtri (stessa ricerca della valutazione: 50 candidati,
niente soglia). Nella stessa esecuzione misura anche le forme utente e agente del caso, per il confronto. Design:
[`docs/2026-12-12-query-reali-design.md`](docs/2026-12-12-query-reali-design.md) e, per i casi estesi,
[`docs/2026-12-15-valutazione-estesa-design.md`](docs/2026-12-15-valutazione-estesa-design.md). Risultati e
commento: [`docs/valutazione-ricerca.md`](docs/valutazione-ricerca.md) §8.1 (oggi l'agente passa la domanda
dell'utente così com'è).

Con agente, Qdrant e LM Studio accesi e le quattro variabili di "Prova sul sistema vero" (tutte su `127.0.0.1`);
per la misura `base` `RERANK_BASE_URL` va lasciata vuota o non impostata:

```bash
export PYTHONIOENCODING=utf-8 RERANK_BASE_URL=""
.venv/Scripts/python -m retrieval.valutazione.query_reali --nome estesi --casi estesi
# stesse query, misurate con il reranker (senza richiamare l'agente; serve llama-server, "Reranker (esperimento)"):
RERANK_BASE_URL=http://127.0.0.1:8081/v1 .venv/Scripts/python -m retrieval.valutazione.query_reali \
    --nome estesi --casi estesi --etichetta reranker \
    --da-file retrieval/valutazione/risultati/AAAA-MM-GG-query-reali-estesi.json
```

Opzioni: `--nome` (obbligatorio: minuscole, cifre e trattini; un nome si usa una volta al giorno), `--casi`
(`fissi` predefinito, le 12 domande coperte; `estesi`, le 30 domande nuove `E01-u`…`E30-u`), `--etichetta` (`base`
predefinita, oppure `reranker` o `riscrittura`), `--agente` (predefinito `http://127.0.0.1:8002`, la porta dell'agente dall'host),
`--da-file`. Con `--da-file` il gruppo `--casi` deve essere quello della raccolta: un codice che non è del gruppo
dà un errore.

Scrive due file in `valutazione/risultati/`, mai sovrascritti:

- `AAAA-MM-GG-query-reali-<nome>.json`: la **raccolta** (domanda, ricerche con esito e argomenti, anche quelli
  **grezzi** così come li ha scritti il modello, `fonti` della risposta, errore, secondi per caso). Si scrive subito
  dopo le domande, prima delle misure: se una ricerca fallisce, si riparte con `--da-file` senza rifare le domande
  (ognuna può costare fino a 300 s, l'attesa massima, la stessa dell'app). Il testo della risposta non si salva.
  Le raccolte vecchie senza `fonti` si leggono ancora: la citazione risulta "—", non misurabile.
- `AAAA-MM-GG-query-reali-<nome>-<etichetta>.md`: una riga per ricerca (query, se è **copiata** dalla domanda,
  filtri, `k`, esito per l'agente, posizione dell'atteso e accanto le posizioni delle forme utente e agente), un
  riepilogo (atteso al 1° posto, nei primi 5, entro il `k` della chiamata, MRR sulla posizione **migliore** del
  caso se l'agente ha cercato più volte, casi senza ricerche, query copiate, tempi dell'agente) e la tabella
  **"Dove si ferma ogni domanda"**: per ogni caso se l'agente ha cercato, se l'atteso era entro il suo `k`, se le
  `fonti` lo citano, e il **passo** in cui si perde (`ok`, `cita in parte`, `non cita`, `ricerca non trova`,
  `k troppo piccolo`, `argomenti non validi`, `agente non cerca`, `errore dell'agente`), con accanto la ricerca
  forzata (la domanda dell'utente, misurata anche quando l'agente non ha cercato).

Prima di cominciare il comando controlla tutto quello che può fallire in fretta: argomenti, `--da-file`, Qdrant e
collezione, file già esistenti, una ricerca di prova (embedding e, con `reranker`, il reranker) e
`GET /health` dell'agente. Così non si perdono minuti di domande per un servizio spento.

Un errore dell'agente in un caso (`TEMPO_ESAURITO`, connessione rifiutata, HTTP 500) **non** ferma la raccolta:
il caso compare con l'errore. Se però **tutti** i casi sono in errore (per esempio il modello di chat non è
caricato), la raccolta resta salvata ma la tabella **non** si scrive: non sarebbe una misura, e il nome resterebbe
occupato per tutto il giorno. Un errore della ricerca invece ferma tutto, come in `valuta.py`. Le ricerche con
argomenti che `cerca_normativa` avrebbe rifiutato (argomenti non JSON, filtro inesistente, due filtri, query
vuota) non si misurano: la tabella dice perché.

Limiti: il modello non risponde sempre allo stesso modo, quindi **una passata è un campione**, non una certezza.
L'agente riceve solo i primi `k` risultati con coseno sopra la soglia (0,35), mentre qui si misura senza soglia:
"Punteggio max" è il punteggio più alto tra i risultati (con `base`, `reranker` e `riscrittura` quello del
**primo**), non dell'atteso. Se è sotto la soglia l'agente non ha ricevuto niente (esito `vuoto`); un atteso nei
primi 5 ma con coseno sotto la soglia non gli sarebbe arrivato, e questa tabella non lo mostra (vale anche per
"entro il k" e per i passi). Con `--casi estesi` il riepilogo "Forma agente" dà 0 su 30: i casi estesi non hanno
la forma agente, quella riga non ha significato. Solo domande a un turno.

### Domande doppie (`valutazione/domande_doppie_ricerca.py`, `domande_doppie_agente.py`)

Prova osservativa del 15/12, senza criterio fissato prima: 3 domande che ne contengono due, cercate con
`cerca_normativa` (domanda intera e metà) e mandate all'agente vero. Risultati in `valutazione/risultati/` e
commento in [`docs/valutazione-ricerca.md`](docs/valutazione-ricerca.md) §8.4: la domanda intera copre le due
parti in 1 caso su 3. Uso nella docstring di ciascuno script.

### Misura della divisione delle domande doppie (`valutazione/doppie.py`, etichetta `doppie`)

Criterio fissato **prima** della misura nel design
([`docs/2026-12-15-domande-doppie-design.md`](docs/2026-12-15-domande-doppie-design.md), "Misura e criterio"). Con
Qdrant e LM Studio accesi (embedding **e** modello di chat), le 4 variabili di "Prova sul sistema vero" e le due
dell'agente:

```bash
export LLM_BASE_URL="http://127.0.0.1:1234/v1"
export LLM_MODEL="qwen2.5-7b-instruct-1m"

# 1. copertura delle 12 domande doppie (CASI_DOPPI): ricerca di oggi e divisione
.venv/Scripts/python -m retrieval.valutazione.doppie --etichetta base
.venv/Scripts/python -m retrieval.valutazione.doppie --etichetta doppie
# 2. domande singole: i 31 casi fissi e le 30 estese con la divisione accesa
.venv/Scripts/python -m retrieval.valutazione.valuta --etichetta doppie
#    (le 30 estese si rileggono dalla raccolta già salvata, senza richiamare l'agente)
.venv/Scripts/python -m retrieval.valutazione.query_reali --nome estesi --casi estesi --etichetta doppie \
    --da-file retrieval/valutazione/risultati/2026-12-15-query-reali-estesi.json
# 3. quante delle 42 singole in forma utente il modello giudica doppie (informazione, non criterio)
.venv/Scripts/python -m retrieval.valutazione.doppie --giudizi
```

**Regola sulle parti incomplete** (design
[`docs/2026-12-15-domande-doppie-regola-design.md`](docs/2026-12-15-domande-doppie-regola-design.md), criterio
doppio). Decidono le **23 domande nuove** congelate nel design (`CASI_DOPPI_NUOVI` P01–P08, `CASI_SINGOLI_NUOVI`
S01–S15 in `casi.py`); le vecchie si rimisurano con la regola. `--suffisso` (in `valuta.py` e `doppie.py`) aggiunge
un pezzo al nome del file, per rifare una misura lo stesso giorno senza sovrascrivere la prima.

```bash
# domande nuove: copertura delle 8 doppie e posizioni delle 15 singole, poi i giudizi sulle 15 singole
.venv/Scripts/python -m retrieval.valutazione.doppie --gruppo nuove --etichetta base
.venv/Scripts/python -m retrieval.valutazione.doppie --gruppo nuove --etichetta doppie
.venv/Scripts/python -m retrieval.valutazione.doppie --gruppo nuove --giudizi
# domande vecchie con la regola (le basi non cambiano: la regola non tocca la ricerca di oggi)
.venv/Scripts/python -m retrieval.valutazione.doppie --etichetta doppie --suffisso regola
.venv/Scripts/python -m retrieval.valutazione.valuta --etichetta doppie --suffisso regola
.venv/Scripts/python -m retrieval.valutazione.query_reali --nome estesi-regola --casi estesi --etichetta doppie \
    --da-file retrieval/valutazione/risultati/2026-12-15-query-reali-estesi.json
.venv/Scripts/python -m retrieval.valutazione.doppie --giudizi --suffisso regola
```

- **Copertura** (`AAAA-MM-GG-copertura-<etichetta>.md`): per ogni domanda doppia la posizione del primo atteso di
  **ogni parte** tra i 50 risultati; coperta se ogni parte ha un atteso entro 3 (il `k` dell'agente), si riporta
  anche entro 5. Criterio 1: `doppie` almeno +2 coperte rispetto a `base`.
- **Etichetta `doppie`** di `valuta.py` (e quindi di `query_reali.py`): `ricerca_doppie` divide la domanda con il
  modello, fa una ricerca per parte e restituisce i risultati **nell'ordine dei turni**, così i primi `k` sono
  quelli che l'agente riceverebbe. Domanda singola: la ricerca di oggi. **Nessun ripiego**: se la divisione non
  riesce la misura si ferma dicendo il caso. Niente soglia, come le altre etichette: in `cerca_normativa` una
  parte con tutti i coseni sotto 0,35 lascerebbe i suoi turni alle altre, qui no (misura prudente).
- **Giudizi** (`AAAA-MM-GG-giudizi-singole.md`): per ogni singola le parti date dal modello (`—` = singola) e i
  secondi per chiamata.

## Metadati minimi per frammento (traccia §2.2)

titolo, capo, articolo, comma **oppure** allegato. Filtri obbligatori: per **titolo** e per **allegato**.

## Stato

- [x] download del testo vigente (`data/raw/dlgs81_2008_akn.xml`, vigenza 2026-11-30) e ricognizione
      della struttura (note in [`data/raw/README.md`](../data/raw/README.md))
- [x] mock di `cerca_normativa` (47 test verdi;
      piano: [`docs/2026-11-30-mock-cerca-normativa-piano.md`](docs/2026-11-30-mock-cerca-normativa-piano.md))
- [x] parsing (`ingest/parse.py`, 140 test verdi in tutto; piani:
      [`docs/2026-12-01-parse-piano.md`](docs/2026-12-01-parse-piano.md),
      [`docs/2026-12-08-commi-incollati-piano.md`](docs/2026-12-08-commi-incollati-piano.md))
- [x] chunking e metadati (`ingest/chunk.py`, 182 test verdi in tutto; piano:
      [`docs/2026-12-08-chunk-piano.md`](docs/2026-12-08-chunk-piano.md)); i formati di `id` e `fonte` di
      lettere e parti sono nel contratto (PR #4, unita)
- [x] embedding e indicizzazione (`embedding.py`, `ingest/index.py`) e ricerca vera con filtri, soglia ed
      errori (`search.py`): 204 test verdi senza servizi, più 4 sul sistema vero (saltati senza servizi);
      piano: [`docs/2026-12-08-indicizzazione-ricerca-piano.md`](docs/2026-12-08-indicizzazione-ricerca-piano.md);
      prova sul sistema vero fatta il 2026-12-09 (2.322 punti, 4 test verdi); soglia 0,35, definitiva dal
      2026-12-13 (compito 8)
- [x] Dockerfile reale del servizio `ingest` con attesa di Qdrant (217 test verdi senza servizi; piano:
      [`docs/2026-12-09-ingest-docker-piano.md`](docs/2026-12-09-ingest-docker-piano.md)); provato il 2026-12-09
      con `docker compose`: ingestion completa nel container in 6 min 40 s, poi 4 test sul sistema vero verdi.
- [x] versione del testo in ogni frammento e metadati della collezione (modello di embedding, versione): l'ingestion
      rifà la collezione se cambiano, `cerca_normativa` rifiuta una collezione calcolata con un altro modello
      (238 test verdi senza servizi; piano:
      [`docs/2026-12-10-metadati-versione-modello-piano.md`](docs/2026-12-10-metadati-versione-modello-piano.md));
      campo `versione` nel contratto (PR #11, unita)
- [x] compito 8, valutazione della ricerca e prova del reranker (design:
      [`docs/2026-12-09-valutazione-ricerca-design.md`](docs/2026-12-09-valutazione-ricerca-design.md)):
      - [x] fase 1, misura della ricerca di oggi (`valutazione/`; piano:
            [`docs/2026-12-10-valutazione-ricerca-piano.md`](docs/2026-12-10-valutazione-ricerca-piano.md)):
            prima misura il 2026-12-10, commento in [`docs/valutazione-ricerca.md`](docs/valutazione-ricerca.md),
            soglia 0,35 confermata come provvisoria (definitiva dal 2026-12-13)
      - [x] fase 2, scelta del reranker: `bge-reranker-v2-m3` su `llama-server` (LM Studio non fa reranking)
      - [x] fase 3, riordino in `retrieval/` acceso da `RERANK_BASE_URL` (`rerank.py`, `search.py`, etichetta
            `reranker` nella valutazione; design:
            [`docs/2026-12-11-reranker-design.md`](docs/2026-12-11-reranker-design.md)); 307 test verdi senza
            servizi, più 5 sul sistema vero (il quinto è il reranker)
      - [x] fase 4: misure `base` e `reranker` dello stesso giorno (fatte il 2026-12-11) e confronto
            (commentato in [`docs/valutazione-ricerca.md`](docs/valutazione-ricerca.md), §7)
      - [x] query reali dell'agente (`valutazione/query_reali.py`): 12 domande il 2026-12-13 (agente di
            allora) e il 2026-12-15 (agente della PR #13), poi 30 domande nuove con lo stesso agente (`--casi estesi`; piano:
            [`docs/2026-12-15-valutazione-estesa-piano.md`](docs/2026-12-15-valutazione-estesa-piano.md));
            429 test verdi senza servizi, più 5 sul sistema vero; risultati in
            [`docs/valutazione-ricerca.md`](docs/valutazione-ricerca.md) §8.1
      - [x] decisione sul reranker (Diego, 2026-12-15): **spento**; motivi e criterio in §8.2
- [x] riscrittura della query, esperimento della lezione 8 (design:
      [`docs/2026-12-15-riscrittura-query-design.md`](docs/2026-12-15-riscrittura-query-design.md); piano:
      [`docs/2026-12-15-riscrittura-query-piano.md`](docs/2026-12-15-riscrittura-query-piano.md)):
      `riscrittura.py`, fusione RRF in `search.py`, etichetta `riscrittura` nella valutazione; 484 test verdi
      senza servizi, più 4 sul sistema vero verdi il 2026-12-15 (il quinto, del reranker, vuole `llama-server`);
      misurata il 2026-12-15 e **spenta** (Diego): peggiora la ricerca,
      numeri e diagnosi in [`docs/valutazione-ricerca.md`](docs/valutazione-ricerca.md) §8.3

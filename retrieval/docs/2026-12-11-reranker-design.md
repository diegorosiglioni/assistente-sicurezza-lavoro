# Design: riordino dei risultati con un reranker (compito 8, fase 3)

Data: 2026-12-11 (rivisto lo stesso giorno dopo la revisione del design). Stato: **approvato da Diego** (2026-12-11). Branch: `retrieval/indicizzazione` (locale).

Fa parte del percorso in 4 fasi del compito 8 (`retrieval/docs/2026-12-09-valutazione-ricerca-design.md`, §2):
fase 1 (valutazione della ricerca di oggi, chiusa), fase 2 (scegliere il reranker e come chiamarlo, chiusa: §10 di
quel documento), **fase 3 (questo design: aggiungere il riordino in `retrieval/`)**, fase 4 (rimisurare con gli
stessi casi e criteri, confrontare, scegliere). Le **regole fisse del confronto** (§3 di quel documento) valgono
anche qui.

## 1. Perché

- La ricerca di oggi confronta due vettori calcolati separatamente (domanda e frammento non si "vedono" mai
  insieme). Un **reranker** (cross-encoder) legge domanda e frammento **insieme** e dà un voto di pertinenza: può
  portare tra i primi `k` un frammento che il coseno aveva lasciato più in basso, e dare punteggi che separano
  meglio pertinente e fuori tema (lezione 8, slide 12: "dalla similarità alla valutazione congiunta").
- Diego vuole sapere, **con i numeri**, se conviene. Per questo il reranker è un **esperimento misurato**
  (decisione di Diego, fase 2): si accende solo sul suo computer con una variabile d'ambiente; spento, la ricerca
  resta esattamente quella di oggi.
- Cosa il reranker **non** può fare (già noto, design della valutazione §2): riordina solo i candidati che riceve.
  Un frammento oltre il 50° per coseno (es. art. 73 per "formazione carrello elevatore", al 122° posto) resta perso.

## 2. Cosa c'è già (fase 2, provato sul portatile di Diego)

- Modello: `bge-reranker-v2-m3` (GGUF Q8_0, scaricato da LM Studio in
  `C:\Users\diegorosiglioni\.lmstudio\models\gpustack\bge-reranker-v2-m3-GGUF\bge-reranker-v2-m3-Q8_0.gguf`).
  LM Studio **non** lo sa usare come reranker; lo serve **`llama-server`** (llama.cpp `b12977`, build Vulkan in
  `C:\Users\diegorosiglioni\llama.cpp\b12977-vulkan\`, fuori dalla repo):

  ```text
  llama-server.exe -m <gguf> --reranking --host 127.0.0.1 --port 8081 -c 8192 -np 1 -b 4096 -ub 4096 -ngl 99
  ```

  (`-ub 4096` ≥ token della coppia più lunga: il frammento più lungo, `art2_c1_a`, è ~1.800 token).
- Chiamata: `POST {base}/rerank` con `{"query": ..., "documents": [...]}` → `{"results": [{"index": i,
  "relevance_score": x}, ...]}`. Il voto `x` è **grezzo** (anche negativo: 6,05 / −0,17 / −11,04 in una prova):
  per lo 0..1 del contratto serve la **sigmoide** 1/(1+e^−x).
- Tempi con Vulkan: 20 candidati ~3,3 s, **50 candidati ~7,2 s** (sul solo processore ~20 s). La ricerca di oggi
  costa ~0,65 s.

## 3. Obiettivi, non obiettivi, anti-obiettivi

- **Obiettivi**
  - `cerca_normativa` con il riordino, acceso da `RERANK_BASE_URL`, testato senza servizi (TDD).
  - La **stessa** funzione di riordino usata da `cerca_normativa` e dalla valutazione (etichetta `reranker`):
    si misura quello che l'agente riceverebbe.
  - La misura `base` resta **rifacibile uguale** (vincolo del design della valutazione, §7).
- **Non obiettivi**
  - Compose, immagine di `mcp_server` (Federica), `.env.example` (file condiviso, PR #5): non si toccano.
  - Cambiare il contratto: si fa solo se, dopo la fase 4, Diego decide di tenere il reranker (§9).
  - Una soglia sui voti del reranker: si decide nella fase 4, con i numeri.
  - Espansione del contesto (dare al modello anche i commi vicini a quelli trovati): idea per dopo la consegna
    (§4, E).
- **Anti-obiettivi**
  - Un ripiego **silenzioso** sulla ricerca senza riordino quando il reranker non risponde: nasconderebbe il guasto
    e falserebbe la fase 4.
  - Un reranker acceso per sbaglio (nei container, nei test): spento è il valore predefinito.
  - Una tabella che mescola coseno e voti del reranker come se fossero la stessa scala.

## 4. Approcci

- **A. Riordino in `search.py`, acceso da una variabile d'ambiente (scelto)**: modulo nuovo `retrieval/rerank.py`
  (gemello di `embedding.py`) per la chiamata HTTP; `search.py` lo usa solo se `RERANK_BASE_URL` è impostata; la
  valutazione chiama la stessa funzione di riordino. Costo: un modulo, un ramo in `cerca_normativa`, test.
- B. Riordino **solo in `valuta.py`**: meno codice, ma misurerebbe qualcosa che l'agente non può usare. Scartato.
- C. **Ripiego** sull'ordine del coseno se il reranker non risponde (come la slide 14 della lezione 8: "Reranking
  non utilizzabile → si mantiene l'ordine vettoriale"): adatto a un reranker in produzione, non a un esperimento
  da misurare. Scartato (decisione di Diego, 2026-12-11: "punto 6 come proposto"). Se il reranker restasse acceso
  per l'agente, va ripensato.
- D. **Quanti candidati**: 20 (~3,3 s) o 50 (~7,2 s). Scelti **50** (decisione di Diego, 2026-12-11: il tempo di
  risposta non gli interessa): più candidati, più occasioni di portare in alto un frammento che il coseno aveva
  messo lontano. Scelta di principio, non presa guardando le posizioni della misura `base` (regola 1).
- E. Candidati **proporzionali a `k`** (es. 2×k o 4×k) o **commi vicini** nel decreto: scartati (2026-12-11). Con
  il `k=5` predefinito il reranker vedrebbe solo 10 candidati; i commi vicini non hanno indizi di pertinenza e
  cambierebbero cosa riceve il modello.
- Non riaperto: un LLM generativo come reranker (lezione 8, slide 13). La fase 2 si è chiusa con un cross-encoder
  dedicato (`bge-reranker-v2-m3` su `llama-server`).

## 5. Come funziona la ricerca con il reranker

Due numeri diversi (chiarito con Diego): **`k`** lo sceglie l'agente (1..20, 5 se non lo dice) ed è quanti
passaggi riceve il modello; i **candidati** sono fissi nel codice (50) e li vede solo il reranker.

```
RERANK_BASE_URL vuota o assente (oggi, valore predefinito):
  domanda → embedding → Qdrant: i k più vicini → soglia 0,35 sul coseno → al modello (da 0 a k)

RERANK_BASE_URL impostata:
  domanda → embedding → Qdrant: i 50 più vicini → soglia 0,35 sul coseno (toglie i singoli candidati sotto)
          → reranker: voto a ciascun candidato rimasto → dal voto più alto → primi k → al modello
```

Regole:

1. **Candidati**: `CANDIDATI_RERANK = 50` in `search.py`, fisso (non dipende da `k`).
2. **Soglia prima del riordino**: la soglia di oggi (`RETRIEVAL_SOGLIA_PUNTEGGIO`, 0,35 provvisoria) si applica al
   **coseno**, uno per uno, come oggi. Se non resta nessun candidato: `NESSUN_RISULTATO` con lo stesso messaggio di
   oggi (punteggio massimo **del coseno**), **senza chiamare il reranker**.
3. **Riordino**: il reranker riceve la domanda (la `query` di `cerca_normativa`) e il campo **`testo`** di ogni
   candidato rimasto (lo stesso testo da cui è stato calcolato l'embedding, intestazione compresa). I candidati si
   ordinano per voto dal più alto; a parità di voto resta l'ordine del coseno (ordinamento stabile). Si tengono i
   primi `k`.
4. **`punteggio` restituito = voto del reranker**, già passato per la sigmoide, arrotondato a 2 decimali come
   oggi. L'ordinamento usa il voto **non arrotondato**. Il formato della risposta non cambia (stessi campi, 0..1,
   dal più alto).
   **Attenzione (dalla revisione del design)**: con il reranker acceso la soglia agisce sul coseno, ma il
   `punteggio` mostrato è il voto. Quindi `cerca_normativa` può restituire un passaggio con `punteggio` 0,01, sotto
   `RETRIEVAL_SOGLIA_PUNTEGGIO`: ha superato la soglia **sul coseno**, come oggi, e il reranker lo giudica poco
   pertinente. Il filtro è lo stesso di oggi (tutti i passaggi restituiti hanno coseno ≥ 0,35), cambia solo ciò che
   il numero dice. Va scritto nel README e nel commento della fase 4; una soglia sui voti si decide nella fase 4.
5. **Reranker che non risponde** (rete, HTTP 4xx/5xx, timeout, risposta malformata) → **`SERVIZIO_NON_DISPONIBILE`**
   con un messaggio che nomina il reranker e l'indirizzo, come oggi per LM Studio. Nessun ripiego (§4, C).
6. **Spento** (variabile vuota, di soli spazi o assente): comportamento **identico** a oggi, compreso `limit=k` a
   Qdrant e nessuna chiamata al reranker.

## 6. Come è fatto

### 6.1 `retrieval/rerank.py` (nuovo, gemello di `embedding.py`)

- `reranker_attivo() -> bool`: `True` se `RERANK_BASE_URL` è impostata e non vuota (dopo `strip()`). Letta **a ogni
  chiamata**, come le altre variabili, così i test la cambiano.
- `riordina(domanda: str, testi: list[str], timeout: float = TIMEOUT_RERANK) -> list[float]`: un voto 0..1 per
  ogni testo, **nello stesso ordine di `testi`** (non riordina: ordina chi chiama). Lista vuota → `[]` senza
  chiamare il servizio.
  - URL: `variabile_obbligatoria("RERANK_BASE_URL").rstrip("/") + "/rerank"` (se manca: `ErroreConfigurazione`).
  - Corpo: `{"query": domanda, "documents": testi, "top_n": len(testi)}`. `top_n` esplicito per non dipendere dal
    valore predefinito di `llama-server` (vanno restituiti **tutti** i voti). Niente campo `model`: `llama-server`
    serve un solo modello, quello con cui è stato avviato.
  - Errori come in `embedding.py`: `httpx.HTTPStatusError` **prima** di `httpx.HTTPError`; `httpx.InvalidURL` a
    parte; JSON non valido o forma diversa → `ErroreRerank`.
  - Controlli sulla risposta (lezione del minore 4 di `embedding.py`, indici ripetuti non rilevati): ogni `index`
    da 0 a n−1 **esattamente una volta**; `relevance_score` numero finito. Altrimenti `ErroreRerank`.
  - **Sigmoide nel codice** (regola 4), in forma che non va in overflow per voti molto negativi: per x ≥ 0
    `1/(1+e^−x)`, per x < 0 `e^x/(1+e^x)`.
- `TIMEOUT_RERANK = 60.0` secondi *(scelta di Claude)*: 50 candidati costano ~7 s con Vulkan e ~20 s sul
  processore; Diego accetta l'attesa; oltre il minuto qualcosa non va.
- `class ErroreRerank(Exception)`.
- Nessuna libreria nuova: solo `httpx` (già in `requirements.txt`).

### 6.2 `retrieval/search.py`

- `CANDIDATI_RERANK: int = 50`.
- `_cerca` **non cambia** (embedding + Qdrant, coseno): la usano la ricerca di oggi e la valutazione `base`.
- Nuova `_riordina(query: str, risultati: list[dict]) -> list[dict]`: chiama `rerank.riordina` con i `testo`,
  restituisce una **nuova** lista ordinata per voto (§5, regola 3) con `punteggio` = voto arrotondato. La usano
  `_cerca_normativa` e `valuta.py`.
- `_cerca_normativa`: se `reranker_attivo()`, chiede a `_cerca` `CANDIDATI_RERANK` risultati invece di `k`; dopo
  la soglia (passo 5, invariato) un passo 6: `_riordina(...)[:k]`. `ErroreRerank` (e `ErroreConfigurazione`) →
  `SERVIZIO_NON_DISPONIBILE`. L'ordine dei controlli diventa: parametri → filtri → servizio e ricerca → soglia →
  riordino.
- Docstring del modulo: aggiungere il passo del riordino e `RERANK_BASE_URL` tra le variabili.

### 6.3 Configurazione

- `RERANK_BASE_URL` (facoltativa): per Diego `http://127.0.0.1:8081/v1` (`127.0.0.1` e non `localhost`: su
  Windows `localhost` prova prima IPv6 e costa ~2 s, ventiquattresima sessione).
- **Non** va in `.env.example` né nel Compose (non obiettivi): nei container è assente, quindi il reranker è
  spento. Si documenta solo nel README di `retrieval/`.
- `llama-server` lo avvia Diego a mano quando serve (comando nel §2 e nel README).

### 6.4 Valutazione (`retrieval/valutazione/valuta.py`)

- Nuova `ricerca_reranker(query, titolo, allegato, n)`: `search._cerca(..., n)` (50 candidati, **senza soglia**,
  come `base`) e poi `search._riordina` su **tutti** i 50 → `[(id, voto), ...]`. Stessi criteri di `base` (regola
  2: 50 candidati, soglia 0), quindi le posizioni 1–50 sono confrontabili.
- `RICERCHE = {"base": ricerca_base, "reranker": ricerca_reranker}`. `base` non dipende da `RERANK_BASE_URL`.
- `controlla_servizi`: con l'etichetta `reranker`, `RERANK_BASE_URL` è **obbligatoria** (altrimenti si ferma con un
  messaggio chiaro) e va nell'intestazione (`rerank_base_url`). Con `base` non si legge.
- Intestazione: una riga in più, **`punteggio`**: "coseno" per `base`, "voto del reranker (sigmoide)" per
  `reranker`, così chi legge un file sa che scala ha davanti. Cambia il formato di `base`, non i numeri: nella fase
  4 `base` si rilancia comunque lo stesso giorno.
- **Sezione "Soglia attuale"**: con `reranker` i punteggi sono voti, non coseni, e la soglia 0,35 agisce sul coseno
  **prima** del riordino. Al posto del conteggio dei casi scartati: una riga che lo dice e rimanda alla misura
  `base` dello stesso giorno (stessi 50 candidati, stesso punteggio massimo del coseno, quindi stessi casi
  scartati). Il resto del riepilogo (posizioni, MRR, "una soglia li separa?") vale anche sui voti ed è proprio
  quello che serve nella fase 4 per un'eventuale soglia del reranker.
- Il **riscaldamento** già presente copre anche la prima chiamata al reranker. La colonna "ms" comprende il
  riordino.
- **Voti a 2 decimali anche nella misura** *(scelta di Claude, dalla revisione del design)*: `ricerca_reranker`
  usa `_riordina` così com'è (stessa funzione di `cerca_normativa`). Il revisore ha notato che la sigmoide schiaccia
  i voti agli estremi (6,05 → 1,00) e che il controllo "una soglia li separa?" (`>` stretto) su valori arrotondati
  può dare "nessuna soglia" anche quando i voti veri si separerebbero al terzo decimale. Si tiene così perché una
  soglia si scrive in `RETRIEVAL_SOGLIA_PUNTEGGIO` e si confronta con il `punteggio` arrotondato che riceve l'agente:
  una separazione che esiste solo al terzo decimale non sarebbe una soglia utilizzabile né robusta. Stesso criterio
  di `base` (coseni a 2 decimali). Posizioni e MRR non cambiano: l'ordine usa il voto non arrotondato.
- **Modello del reranker nell'intestazione: no** *(scelta di Claude, dalla revisione del design)*. Servirebbe una
  chiamata in più a `llama-server` (`GET /models`) in `controlla_servizi`, che oggi non chiama servizi HTTP. Basta
  `rerank_base_url`: sul computer di Diego c'è un solo reranker, e il modello si scrive nel commento della fase 4 e
  nel README (comando di avvio).
- **Limite dichiarato** (da scrivere nel commento della fase 4): nella misura il reranker riordina tutti i 50,
  mentre in `cerca_normativa` i candidati con coseno sotto 0,35 vengono tolti **prima**. Un atteso con coseno sotto
  la soglia che il reranker porta in alto nella misura non arriverebbe all'agente. Si accetta per tenere gli stessi
  criteri di `base`.

### 6.5 README di `retrieval/`

Sezione "Reranker (esperimento)": cosa fa, come avviare `llama-server` (comando del §2), `RERANK_BASE_URL`, che
cosa cambia in `cerca_normativa` (§5), che è spento nei container, tempi, limiti (candidati oltre il 50°, soglia
sul coseno prima del riordino).

## 7. Test (TDD, ogni test visto fallire prima)

- **`retrieval/tests/test_rerank.py`**, senza servizi, con `httpx.post` finto come `test_embedding.py`:
  - voti nell'ordine di `testi` anche se la risposta arriva in un altro ordine;
  - sigmoide: 0 → 0,5; voto alto vicino a 1; voto molto negativo (es. −1000) vicino a 0 **senza errore**;
  - lista vuota: nessuna chiamata; URL con `/` finale; corpo inviato (`query`, `documents`, `top_n`);
  - errori → `ErroreRerank`: HTTP 4xx/5xx, rete giù, JSON non valido, forma diversa, indice mancante, **ripetuto**
    o fuori intervallo, voto non numerico; variabile mancante → `ErroreConfigurazione`;
  - `reranker_attivo`: assente, vuota, di soli spazi → `False`; impostata → `True`.
- **`retrieval/tests/test_search.py`**, con `_cerca`/`rerank.riordina` finti:
  - spento: `_cerca` riceve `k`, il reranker non viene chiamato, risultato identico a oggi;
  - acceso: `_cerca` riceve 50; i candidati sotto soglia **non** arrivano al reranker; ordine per voto; taglio a
    `k`; `punteggio` = voto arrotondato; a parità di voto resta l'ordine del coseno;
  - acceso e nessun candidato sopra soglia: `NESSUN_RISULTATO` e reranker **non** chiamato;
  - `ErroreRerank` → `SERVIZIO_NON_DISPONIBILE`, mai un'eccezione verso l'agente (regola 5).
- **`retrieval/tests/test_valutazione.py`**: `reranker` in `RICERCHE`; `ricerca_reranker` riordina tutti gli `n`
  candidati; `controlla_servizi` con `reranker` e variabile mancante si ferma; riga `punteggio` nell'intestazione;
  sezione della soglia per `reranker`.
- **Sistema vero** (`test_sistema_vero.py`, saltato se `RERANK_BASE_URL` non è impostata o `llama-server` non
  risponde, come gli altri): `riordina` dà un voto più alto a un testo pertinente che a uno estraneo.
- **`retrieval/tests/conftest.py`** *(dalla revisione del design)*: `RERANK_BASE_URL` va aggiunta alle variabili
  che `ambiente_pulito` toglie a ogni test (`_VARIABILI_RETRIEVAL`) e a quelle che `_AMBIENTE_ORIGINALE` salva
  all'import (per il test sul sistema vero). Senza, quando Diego lancia la suite con la variabile impostata per la
  fase 4, i test di oggi di `test_search.py` accenderebbero il reranker (anti-obiettivo del §3). Un test lo prova:
  con la variabile impostata prima della suite, `reranker_attivo()` dentro un test è `False`.
- La suite intera resta verde **senza** `llama-server` (oggi 266 passed, 4 skipped) **e** con `RERANK_BASE_URL`
  impostata.

## 8. Fase 4 (promemoria, invariata)

Con `llama-server` acceso: rilanciare `base` e lanciare `reranker` **lo stesso giorno**, stesso indirizzo
`127.0.0.1`; confronto nel commento `retrieval/docs/valutazione-ricerca.md`; scelta di Diego (tenere o no il
reranker, soglia definitiva). Dopo: il messaggio per Federica (rimandato da Diego).

## 9. Se dopo la fase 4 il reranker restasse acceso per l'agente (fuori da questo design)

Da concordare con Federica e Gabriele, con PR separate: descrizione di `punteggio` nel contratto ("similarità" →
voto di pertinenza) e di `SERVIZIO_NON_DISPONIBILE` (anche il reranker); un servizio `llama-server` nel Compose
(senza Vulkan, ~20 s per 50 candidati: rivedere i candidati); un eventuale tempo massimo dell'agente per gli
strumenti; ripensare il ripiego (§4, C).

## 10. Scelte di Claude (da controllare leggendo)

- `TIMEOUT_RERANK` di 60 s.
- `top_n` esplicito e nessun campo `model` nella richiesta.
- Controlli sulla risposta (indici esattamente una volta, voti finiti) e sigmoide senza overflow.
- A parità di voto resta l'ordine del coseno.
- `_cerca` invariata e `_riordina` separata, usata sia da `cerca_normativa` sia da `valuta.py`.
- Nella misura `reranker` niente soglia (stessi criteri di `base`), con il limite dichiarato (§6.4).
- Riga `punteggio` nell'intestazione e sezione della soglia sostituita per `reranker`.
- Un test sul sistema vero per il reranker.
- Dalla revisione del design (2026-12-11): voti a 2 decimali anche nella misura; niente modello del reranker
  nell'intestazione; `RERANK_BASE_URL` in `conftest.py`; avviso su `punteggio` sotto la soglia (§5, regola 4).

## 11. Lasciato a chi costruisce

Testo dei messaggi d'errore, nomi delle funzioni di test, ordine dei Task del piano, formulazione esatta della riga
della soglia per `reranker` e della sezione del README.

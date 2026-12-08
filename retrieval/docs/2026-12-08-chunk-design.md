# Design: chunking del D.Lgs. 81/2008 (`retrieval/ingest/chunk.py`)

Data: 2026-12-08. Autore: Diego (con Claude). Stato: **approvato** da Diego il 2026-12-08.
Compito 4 di `CLAUDE.local.md`, sul branch `retrieval/chunking` (creato da `retrieval/parsing-normattiva`,
perché la PR #3 del parser non è ancora unita). Le decisioni sono state prese con Diego nel brainstorming del
2026-12-08 (HANDOFF, "Decisioni per chunk.py"); quelle marcate **[scelta di Claude]** sono proposte da
controllare in lettura.

## 1. Scopo e perché

`cerca_normativa` restituisce "passaggi" del decreto, ognuno con la sua citazione (`fonte`) che l'agente riporta
all'utente. Il parser (`parse.py`) dà la struttura del decreto (articoli → commi → lettere, allegati come testo
intero); `chunk.py` la trasforma nei **frammenti** che il compito 5 (`index.py`) trasformerà in vettori e
scriverà in Qdrant, con i metadati del contratto.

Perché conta: la qualità della risposta dipende da cosa c'è in ogni frammento. Un frammento troppo grande
mescola argomenti (la ricerca per significato peggiora e la citazione è vaga); uno troppo piccolo perde il
contesto ("si intende per:" senza dire di quale articolo). E la citazione deve essere **precisa**: è il requisito
della traccia ("citando articolo e comma") e la regola 6 di `CLAUDE.md` (mai inventare articoli o commi).

## 2. Obiettivi, non obiettivi, anti-obiettivi

**Obiettivi**
- Ogni testo vigente del decreto (commi, lettere, allegati con testo) finisce in **almeno un frammento**.
- Ogni frammento ha i metadati del contratto (`docs/contratti.md` **su `main`**, sezione 1) tranne `punteggio`,
  che nasce dalla ricerca: `id`, `testo`, `titolo`, `titolo_nome`, `capo`, `capo_nome`, `sezione`,
  `sezione_nome`, `articolo`, `articolo_rubrica`, `comma`, `allegato`, `fonte`, `url`.
- La `fonte` cita la parte più piccola che il frammento contiene: comma, oppure comma e lettera.
- Frammenti sotto un limite di lunghezza (1.500 caratteri, sezione 5.4), con le poche eccezioni elencate.
- Un comando di controllo per guardare i frammenti a mano, come `parse.py --articolo N`.

**Non obiettivi** (altri compiti o fuori perimetro)
- Embedding, scrittura in Qdrant, idempotenza (compito 5); la ricerca e la soglia (compito 6).
- Dividere gli allegati per sezione numerata (scartato, sezione 4).
- Campi nuovi nel contratto (per esempio `lettera`): cambiano solo i formati di `id` e `fonte` per le lettere e
  le parti.
- Citare il punto di un allegato (`"Allegato VI, punto 1.3"`, che il contratto ammette come facoltativo): i
  blocchi di righe non corrispondono a un punto preciso.
- Togliere i rinvii a nota tra parentesi singole, `"... salute. (14)"`: branch piccolo a parte, dopo la PR #3.
- File intermedi su disco (JSON dei frammenti): `index.py` chiamerà direttamente le funzioni.

**Anti-obiettivi** (sarebbe un fallimento anche se "funziona")
- Una `fonte` che cita un comma o una lettera sbagliati.
- Testo vigente perso in silenzio, o testo abrogato indicizzato (l'agente lo citerebbe come norma in vigore).
- `id` che cambiano da un'ingestion all'altra a parità di testo (il contratto li vuole "stabili").
- Codice difficile da spiegare alla presentazione (regola 10).

## 3. Vincoli

- **Contratto vincolante** (regola 2). Fa fede la versione su **`main`** (PR #1, `930b065`): la copia nei branch
  `retrieval/parsing-normattiva` e `retrieval/chunking` è **più vecchia** (partono da `feb2918`, prima del merge
  della PR #1). I formati nuovi di `id` e `fonte` (lettere e parti) vanno aggiunti con una piccola PR separata su
  `docs/contratti.md` (file condiviso), approvata da Federica (sezione 6).
- Il mock (`retrieval/search.py`) fissa lo stile da seguire: testo `"Art. 73 - Informazione, formazione e
  addestramento\n4. Il datore di lavoro..."`, `id` `art73_c4` e `allVI_p1`, `fonte` `"D.Lgs. 81/2008, art. 73,
  comma 4"`, `url` `https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art73`.
- Il modello di embedding non è ancora scelto (compito 5): il limite di lunghezza deve stare in **una costante
  sola**, facile da cambiare.
- Calcoli deterministici nel codice (regola 4): la divisione non usa il modello.
- Consegna il 16 dicembre: pesare la semplicità.
- Italiano per nomi, commenti e messaggi; type hint (regola 8).

## 4. Approcci considerati (scelti da Diego il 2026-12-08)

**Commi.**
- **A, scelto** ("per le citazioni precise"): un frammento per comma; nei commi con lettere **un frammento per
  lettera**, con l'introduzione del comma ripetuta; i commi lunghi senza lettere divisi per frasi.
  Costo: circa 1.970 frammenti dagli articoli invece di circa 1.100, e l'introduzione ripetuta.
- B, scartato: un frammento per comma, diviso solo se supera il limite (`art2_c1_p2`). Più semplice, ma la `fonte`
  non direbbe la lettera: per l'art. 2 (definizioni) "art. 2, comma 1" non basta.

**Allegati.**
- **B, scelto** ("per semplicità"): blocchi di righe consecutive fino al limite, senza spezzare una riga.
- A, scartato: un frammento per sezione numerata (`1.`, `1.1`, `1.0.1`...). Più preciso, ma gli allegati usano
  circa 55 stili di numerazione diversi: rischioso con questi tempi.

## 5. Il design

### 5.1 Struttura dati

```python
@dataclass(frozen=True)
class Frammento:
    id: str                       # "art73_c4", "art2_c1_aa", "art19_c1_p2", "allIV_p12"
    testo: str                    # intestazione + testo (5.2, 5.5)
    titolo: str | None            # "III"; None per gli allegati
    titolo_nome: str | None
    capo: str | None              # None per gli allegati e per gli articoli senza capo
    capo_nome: str | None
    sezione: str | None           # "IV"; None se il capo non ha sezioni e per gli allegati
    sezione_nome: str | None      # "Formazione, informazione e addestramento"
    articolo: str | None          # "73", "3-bis"; None per gli allegati
    articolo_rubrica: str | None  # "Informazione, formazione e addestramento"; None per gli allegati
    comma: str | None             # "4", "4-bis", "3.1"; None per gli allegati
    allegato: str | None          # "IV", "I-bis", "3A"; None per gli articoli
    fonte: str                    # "D.Lgs. 81/2008, art. 73, comma 4"
    url: str | None               # pagina Normattiva dell'articolo; None per gli allegati
```

Gli stessi nomi e lo stesso ordine dei campi del contratto su `main` (senza `punteggio`): `index.py` userà `dataclasses.asdict(frammento)`
come payload di Qdrant. `frozen=True` come `Posizione` nel parser: un frammento non si modifica dopo la creazione.

Funzioni pubbliche:

```python
LIMITE_CARATTERI = 1500  # unico punto in cui sta il limite (5.4)

def frammenti_articolo(articolo: Articolo) -> list[Frammento]: ...
def frammenti_allegato(allegato: Allegato) -> list[Frammento]: ...
def crea_frammenti(decreto: Decreto) -> list[Frammento]: ...  # articoli in ordine, poi allegati in ordine
```

`chunk.py` non legge file: riceve il `Decreto` già letto (`leggi_decreto`). Il percorso dell'XML nel container
(variabile d'ambiente, regola 7) è affare di `index.py` (compito 5).

### 5.2 Articoli

Per ogni articolo **non abrogato** (`articolo.abrogato` falso) e per ogni comma:

1. **Comma abrogato** (testo che inizia con `"COMMA ABROGATO"`, 7 casi: artt. 3 c.5, 13 c.2, 41 c.8, 42 c.2,
   63 c.6, 81 c.3, 245 c.1): nessun frammento.
2. **Comma senza lettere, lungo fino al limite**: un frammento.
   - `testo`: `"Art. {numero} - {rubrica}\n{comma}. {testo del comma}"`.
   - `id` `art{numero}_c{comma}`; `fonte` `"D.Lgs. 81/2008, art. {numero}, comma {comma}"`.
3. **Comma senza lettere, oltre il limite** (13 casi, sezione 5.3): diviso in **parti** (5.3), un frammento
   per parte.
   - `testo` della prima parte come al punto 2; le parti successive `"Art. {numero} - {rubrica}\n{comma}. [...]
     {parte}"`. **[scelta di Claude]** "[...]" dice al lettore (e al modello) che il comma comincia prima.
   - `id` `art{numero}_c{comma}_p{k}` con k da 1; `fonte` uguale al punto 2, **senza** la parte: l'utente cita il
     comma, la parte è solo un dettaglio di come il testo è stato diviso.
4. **Comma con lettere**: un frammento **per lettera** non soppressa.
   - `testo`: `"Art. {numero} - {rubrica}\n{comma}. {introduzione}\n{lettera}) {testo della lettera}"`.
   - `id` `art{numero}_c{comma}_{lettera}` (es. `art2_c1_aa`, `art2_c1_b-bis`); `fonte` `"D.Lgs. 81/2008, art.
     {numero}, comma {comma}, lettera {lettera})"`.
   - Lettere che iniziano con `"LETTERA SOPPRESSA"` o `"LETTERA ABROGATA"` (9 casi: artt. 25 c.1 f; 29 c.7 c;
     41 c.2 e-bis; 41 c.3 a; 52 c.2 b, c, d; 136 c.4 d; 138 c.5 d): nessun frammento.
   - L'introduzione da sola non diventa un frammento: è ripetuta in ogni lettera.
   - Una lettera che con l'introduzione supera il limite **resta intera** (oggi un caso solo: art. 2 c.1 a),
     1.780 caratteri con l'intestazione). **[scelta di Claude]** Dividerla complicherebbe il codice per un solo
     caso, e 1.780 caratteri restano sotto i 512 token (sezione 5.4).

Metadati comuni a tutti i frammenti di un articolo: `titolo`, `titolo_nome`, `capo`, `capo_nome`, `sezione`,
`sezione_nome` dalla posizione dell'articolo (il parser li dà già; la sezione è `None` dove il capo non ne ha, e
negli artt. 233–234, vedi gli avvisi del parser); `articolo` = `articolo.numero`; `articolo_rubrica` = `articolo.rubrica`; `comma` =
`comma.numero` (dopo la correzione dei commi incollati non è mai `None` nel decreto vigente); `allegato` = `None`.
`url`: `https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art{numero senza
trattini}`. **Verificato su Normattiva il 2026-12-08**: `~art3bis` apre l'art. 3-bis, mentre `~art3-bis` apre
l'art. 3. Quindi `"286-septies"` diventa `~art286septies`.

### 5.3 Divisione in parti di un comma lungo

Serve per i **13 commi** senza lettere che con l'intestazione superano il limite: artt. 3 c.2 (4.388), 3 c.10,
3 c.12-bis, 9 c.3, 11 c.4-bis, 13 c.6-bis, 14 c.1, 18 c.3.1, 19 c.1, 26 c.3, 37 c.11, 237 c.1 (2.961), 300 c.1.
In alcuni (art. 19 c.1, 37 c.11, 237 c.1, 250 c.2) le
lettere sono scritte dentro il testo, senza struttura nell'XML.

1. Si divide il testo in **frasi**: un punto, un punto e virgola o i due punti, seguiti da uno spazio e da una
   maiuscola (o da una virgoletta o parentesi aperta). **[scelta di Claude]** Il punto e virgola conta come fine
   di frase perché nei commi lunghi separa le voci di un elenco (le lettere scritte nel testo).
2. Si mettono insieme le frasi consecutive finché la parte resta entro il limite (contando anche l'intestazione).
3. Una frase che **da sola** supera il limite (oggi 3: art. 3 c.2, 2.398 caratteri; 11 c.4-bis, 1.911; 19 c.1,
   1.652) si divide alle virgole, e in ultima istanza tra due parole. **[scelta di Claude]** Così la regola vale
   per qualunque testo, senza casi speciali.
4. Unendo le parti (senza gli "[...]" e l'intestazione) si deve riottenere il testo del comma, a meno degli spazi
   nei punti di taglio: è un test.

### 5.4 Il limite

`LIMITE_CARATTERI = 1500`, contando tutto il `testo` del frammento (intestazione compresa). È sotto i 512 token
che molti modelli multilingue accettano (in italiano circa 4 caratteri per token, quindi circa 375 token).
Si ricontrolla nel compito 5 con il modello scelto. Superano il limite **solo**:
- la lettera a) dell'art. 2 c.1, 1.780 caratteri (5.2, punto 4);
- le righe di allegato più lunghe del limite: oggi nessuna (5.5).

### 5.5 Allegati

Per ogni allegato **non abrogato** (XXXIX escluso) e **non solo immagini** (7 esclusi) restano 47 allegati con
testo, circa 325 blocchi.

- Il testo (con gli a capo del parser) si divide in **righe**; le righe vuote si saltano.
- Si mettono insieme le righe consecutive finché il blocco, con l'intestazione, resta entro il limite. Una riga
  non si spezza mai: una riga più lunga del limite resta da sola in un blocco (oggi non succede).
- `testo`: `"Allegato {numero} - {nome}\n{righe del blocco unite con \n}"`; se `nome` è `None` (6 allegati con
  testo), solo `"Allegato {numero}\n..."`.
- `id` `all{numero}_p{k}` con k da 1 (es. `allIV_p12`, `allI-bis_p1`, `all3B_p2`); `fonte` `"D.Lgs. 81/2008,
  Allegato {numero}"`; `url` `None` **[scelta di Claude, già nel brainstorming]**: Normattiva non ha un indirizzo
  stabile per il singolo allegato in questo schema.
- Metadati: `titolo`, `titolo_nome`, `capo`, `capo_nome`, `sezione`, `sezione_nome`, `articolo`,
  `articolo_rubrica`, `comma` = `None`;
  `allegato` = numero dell'allegato.

### 5.6 Stabilità degli `id`

Gli `id` dipendono solo dai numeri (articolo, comma, lettera) e dall'ordine delle parti e dei blocchi. A parità
di XML e di `LIMITE_CARATTERI` sono identici a ogni esecuzione. Se cambia il testo vigente o il limite, i numeri
`_p{k}` possono spostarsi: si rifà l'ingestion completa. Va bene per un prototipo; lo dice il README.

### 5.7 Comando di controllo

`python -m retrieval.ingest.chunk` stampa i conteggi (frammenti per tipo, frammenti oltre il limite con il loro
`id`). Con `--id art2_c1_aa` stampa quel frammento, metadati compresi. Con `--articolo 29` stampa tutti i
frammenti dell'articolo. Stesso stile di `parse.py --articolo N` (funzione `main(argv)`, testabile con `capsys`).

### 5.8 Numeri attesi (dai dati del 2026-12-08, da ricontrollare in esecuzione)

- Articoli non abrogati: 315. Commi 1.114, di cui 896 senza lettere (7 abrogati) e 218 con 1.074 lettere
  (9 soppresse o abrogate).
- Frammenti dagli articoli: circa 889 + le parti in più dei 13 commi lunghi + 1.065 lettere, cioè circa 1.980.
- Frammenti dagli allegati: circa 325. In tutto circa 2.300.

### 5.9 Test (TDD)

- **Unitari** su `Articolo`, `Comma`, `Lettera` e `Allegato` costruiti a mano (valori scritti nel test, non
  presi dal parser): comma semplice; comma con lettere; lettera soppressa; comma abrogato; articolo abrogato;
  comma lungo diviso per frasi; frase più lunga del limite; allegato a blocchi; riga più lunga del limite;
  allegato senza nome; allegato solo immagini o abrogato; `url` di un "-bis".
- **Sul file vero**: `art73_c4` con il testo che inizia come nel mock; i frammenti dell'art. 37 hanno `sezione`
  `"IV"` (come nel mock); `art2_c1_aa` con la sua `fonte`; l'art. 29
  ha i frammenti `art29_c7_a` e `art29_c7_b`, ma non `art29_c7_c` (soppressa); gli `id` sono tutti diversi;
  nessun frammento oltre il limite tranne `art2_c1_a`; nessun testo che inizi con "COMMA ABROGATO" o
  "LETTERA SOPPRESSA"; conteggi della sezione 5.8.
- **Conservazione del testo** (come per i commi incollati): per ogni comma diviso in parti, l'unione delle parti
  ridà il comma, spazi esclusi.
- "Rompere apposta" ogni test di regressione aggiunto dopo il codice.

## 6. Lavoro prima del codice: PR sul contratto

Branch `docs/contratto-frammenti` da `main`, solo `docs/contratti.md`, sezione 1, tabella dei campi. Il contratto
su `main` ha già: `art{articolo}_c{comma}` (anche `art73_c4-bis`), `all{allegato}_p{M}`, la `fonte` dei commi e
quella degli allegati (`"D.Lgs. 81/2008, Allegato VI"`), `sezione` e `sezione_nome`. Si **aggiunge** solo:
- `id`: `art{articolo}_c{comma}_{lettera}` per le lettere (`art2_c1_aa`, `art2_c1_b-bis`) e
  `art{articolo}_c{comma}_p{K}` per le parti di un comma lungo (`art19_c1_p2`).
- `fonte`: per le lettere `"D.Lgs. 81/2008, art. 2, comma 1, lettera aa)"`; le parti hanno la `fonte` del comma.
- `comma`: può valere anche `"3.1"` (commi numerati così nella legge, artt. 18 e 99).
- `url`: `null` per gli allegati (oggi il contratto dice solo "se disponibile").

Nessun campo nuovo, nessun cambio di tipo: per Federica cambia solo cosa può aspettarsi dentro `id` e `fonte`.
**In parallelo** (deciso da Diego il 2026-12-08, per i tempi): la PR sul contratto si apre subito e intanto si
scrive `chunk.py` sul branch `retrieval/chunking`. I formati di `id` e `fonte` stanno in due funzioni piccole
(`_id(...)`, `_fonte(...)`), così una modifica chiesta da Federica tocca un punto solo. La PR di `chunk.py` va in
`main` **solo dopo** l'approvazione del contratto: nessun codice con i formati nuovi entra prima dell'accordo
(regola 2).

## 7. Limiti noti (da scrivere nel README)

- Art. 34 c.1: il testo finisce con `"1- bis. COMMA ABROGATO DAL D.LGS. 14 SETTEMBRE 2015, N. ..."`. È un comma
  abrogato rimasto dentro il comma 1 nell'XML: finisce nel frammento `art34_c1`. Non sposta testo vigente, quindi
  si lascia (aggiungerlo a `COMMI_INCOLLATI` richiederebbe un marcatore con lo spazio, `"1- bis."`).
- Annotazioni redazionali rimaste dentro testi vigenti: `"PERIODO SOPPRESSO DAL D.L. ..."` (artt. 51 c.8, 93 c.1,
  235 c.3), `"2) NUMERO SOPPRESSO"` (art. 222 c.1), due righe `"NUMERO SOPPRESSO"` nell'Allegato I-bis. Non sono
  testo vigente ma non spostano niente: restano nei frammenti.
- I rinvii a nota tra parentesi singole (`"(14)"`) restano nel testo finché non c'è il branch apposito.
- 7 allegati sono solo immagini: il loro contenuto non è ricercabile.
- Gli allegati non hanno citazioni al punto (`"Allegato IV, punto 1.3.1"`): si cita l'allegato intero.

## 8. Lasciato a chi scrive il piano

- La regex delle frasi (5.3) e quella delle virgole: definirle guardando i 13 commi veri, con test.
- Dove stampare i frammenti nel comando di controllo (troncare i testi lunghi o no).
- La forma esatta dei messaggi dei test.
- Aggiornare `retrieval/README.md` (sezione "Ingestion", parte chunking, e "Stato").

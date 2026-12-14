# Design: `retrieval/ingest/parse.py` (lettura strutturata del D.Lgs. 81/2008)

Data: 2026-12-01. Autore: Diego (con Claude). Stato: **approvato** da Diego il 2026-12-01.
Compito 3 di `CLAUDE.local.md`. Branch: `retrieval/parsing-normattiva` (creato da
`retrieval/mock-cerca-normativa`, l'unico che contiene l'XML; da riallineare a `main` dopo il merge della PR #2).

## 1. Scopo e perché

`parse.py` legge `data/raw/dlgs81_2008_akn.xml` (Akoma Ntoso, vigenza 2026-11-30) e restituisce il decreto
**strutturato**: per ogni comma, in quale Titolo, Capo, Sezione e Articolo si trova; più i 55 Allegati.

È il primo anello della catena `parse.py → chunk.py → index.py → cerca_normativa` vera. Serve perché i
metadati che `cerca_normativa` restituisce (`titolo`, `capo`, `sezione`, `articolo`, `comma`, `allegato`,
`fonte`) sono quelli che l'agente **cita** e su cui funziona il filtro `titolo`: se sono sbagliati qui,
sono sbagliati ovunque.

## 2. Obiettivi, non obiettivi, anti-obiettivi

**Obiettivi**
- Tutti i 321 articoli con titolo, capo, sezione (numero e nome), numero, rubrica e commi; tutti i 55 allegati.
- Commi con le **lettere separate**, così `chunk.py` può dividere i commi lunghi (29 superano i 2.000 caratteri).
- Testo pulito e con **accenti veri** al posto degli apostrofi.
- Comando di controllo `python -m retrieval.ingest.parse` che stampa statistiche e un articolo.

**Non obiettivi** (sono di `chunk.py` / `index.py`)
- Dividere in frammenti, costruire `id`, `fonte`, `url`, intestazioni dei frammenti.
- Decidere cosa indicizzare (es. saltare gli abrogati o gli allegati solo-immagine).
- Dividere gli allegati in punti.

**Anti-obiettivi** (sarebbe un fallimento anche se "funziona")
- **Inventare** struttura che il testo non dice (es. un nome di sezione mancante).
- Perdere commi o lettere in silenzio: ciò che non si sa interpretare va **segnalato**, non scartato.
- Lasciare nel testo marcatori di modifica `((` `))`, rinvii `((15))` o note redazionali.

## 3. Vincoli

- Solo libreria standard (`xml.etree.ElementTree`, `re`, `dataclasses`); Python 3.12 con type hint.
- Nessun percorso assoluto: il percorso del file arriva come parametro (il default relativo alla repo è
  ammesso solo nel comando di controllo).
- Nomi e commenti in italiano; codice leggibile e spiegabile alla presentazione.
- I valori di titolo e allegato devono essere quelli **del contratto** (`docs/contratti.md`, PR #1):
  `"X-bis"`, `"I-bis"`, `"3A"`, `"XLIII-ter"`...

## 4. Approcci considerati

**Cosa restituisce** (scelto da Diego: **A**)

| | Approccio | Perché sì / perché no |
|---|---|---|
| **A** ✅ | Oggetti Python in memoria (`dataclass`), importati da `chunk.py` | Semplice, tipizzato, testabile; le lettere arrivano già separate. Il comando di controllo compensa il "non si vede". |
| B | Come A + file JSON intermedio su disco | Leggibile a occhio, ma un file generato in più da gestire e due passaggi da tenere allineati. |
| C | `parse.py` produce direttamente i frammenti | Mescola due compiti, più difficile da testare e da spiegare. |

**Apostrofi → accenti** (scelto da Diego: **convertire in `parse.py`**). Nel decreto non c'è alcuna lettera
accentata vera; ci sono 3.364 parole con apostrofo (169 forme diverse). Convertire avvicina il testo alle
domande degli utenti e all'italiano su cui sono addestrati i modelli di embedding, e rende leggibili le fonti
mostrate. Scartato "lasciare com'è" (stringhe diverse da quelle delle domande, fonti poco leggibili).

**Tecnica di lettura**: una sola strada sensata, `xml.etree` scorrendo i `<chapter>` in ordine e tenendo
lo "stato" (titolo/capo/sezione correnti). Scartati `lxml` (dipendenza non necessaria: la struttura degli
articoli è regolare) e l'HTML di Normattiva (già escluso nella scelta del formato, `data/raw/README.md`).

## 5. Il design

### 5.1 Dati restituiti

```python
@dataclass
class Lettera:
    numero: str            # "a", "b-bis", "ll" (senza la parentesi)
    testo: str

@dataclass
class Comma:
    numero: str | None     # "1", "4-bis"; None se l'articolo ha un unico comma senza numero
    testo: str             # testo del comma; se ha lettere, è l'introduzione ("I lavoratori devono: ")
    lettere: list[Lettera] # vuota se il comma non ha lettere

@dataclass
class Articolo:
    numero: str            # "20", "73-bis", "286-septies"
    rubrica: str           # "Obblighi dei lavoratori"
    titolo: str            # "I" ... "XIII", "X-bis"
    titolo_nome: str       # "Principi comuni"
    capo: str | None       # None nei titoli senza capi (X-bis, XII, XIII)
    capo_nome: str | None  # None se il capo non ha nome (Titolo X, Capo I)
    sezione: str | None
    sezione_nome: str | None
    commi: list[Comma]
    abrogato: bool         # True per i 6 articoli "ARTICOLO ABROGATO ..." (non 8: vedi Errata)

@dataclass
class Allegato:
    numero: str            # forma del contratto: "VI", "I-bis", "3A", "XLIII-ter"
    nome: str | None       # "Disposizioni concernenti l'uso delle attrezzature di lavoro"
    testo: str             # testo intero pulito, con gli a capo che separano i punti
    abrogato: bool         # es. Allegato XXXIX
    solo_immagini: bool    # "Parte di provvedimento in formato grafico" (3A, VII, ...)

@dataclass
class Decreto:
    articoli: list[Articolo]
    allegati: list[Allegato]
    avvisi: list[str]      # casi non interpretabili con certezza (vedi 5.4)

def leggi_decreto(percorso: Path) -> Decreto: ...
```

### 5.2 Titoli, capi e sezioni

I 57 `<chapter>` sono piatti e un'intestazione può contenere più livelli
(`num="Titolo I"`, `heading="PRINCIPI COMUNI Capo I Disposizioni generali"`). Per ogni `<chapter>`:
`num` + `heading` (tolti i marcatori `((` `))`) vengono divisi sulle parole `Titolo`, `Capo`, `Sezione`
seguite da un numero romano (anche `-bis`). Aprire un Titolo azzera capo e sezione; aprire un Capo azzera la
sezione. Gli articoli dentro il `<chapter>` prendono lo stato corrente.

Nomi in maiuscolo convertiti in "prima lettera maiuscola, resto minuscolo" (`PRINCIPI COMUNI` →
`Principi comuni`), come nell'esempio del contratto; i nomi già misti restano come sono.

Casi noti: titoli senza capi (X-bis, XII, XIII) → `capo=None`; Titolo X Capo I senza nome →
`capo_nome=None`; Titolo IX Capo II, Sezione I **assente** nell'XML (artt. 233–234) → `sezione=None` e un avviso.

### 5.3 Commi e lettere

Un `<paragraph>` è `num` + `content` (876), `num` + `list` (216, con `intro` + `point`) oppure solo
`content` (250). Questi ultimi si smistano così:
- `((` / `))` da soli (136) e note `--- AGGIORNAMENTO` (19): **scartati**;
- testo che inizia con un numero di comma (`((4-bis. ...`, `3. Il datore...`): comma, numero estratto dal testo;
- testo che inizia con una lettera (`a) le motivazioni...`, artt. 208 e 212): lettera **riattaccata al comma precedente**;
- `ARTICOLO ABROGATO ...`: articolo con `abrogato=True` e nessun comma;
- testo senza numero (art. 211): `numero=None` se è l'unico comma, altrimenti avviso.

Le `<section>` dentro gli articoli ("Note all'art. N", 9 casi) sono scartate.

### 5.4 Pulizia del testo (una funzione, applicata a tutto)

1. Spazi compattati (gli a capo restano solo dove separano i punti degli allegati).
2. Via i marcatori `((` `))` e i rinvii a nota `((15))`; via le note `--- AGGIORNAMENTO (n) ...` anche
   quando sono dentro il testo di un allegato.
3. Apostrofi → accenti: vocale + `'` non seguito da lettera. `-che'` → `-ché`, `ne'` → `né`, `se'` → `sé`;
   le altre vocali prendono l'accento grave (`e'` → `è`, `attivita'` → `attività`, `piu'` → `più`);
   maiuscole (`E'` → `È`). Eccezioni scritte a mano (`po'` resta). Le 169 forme vanno controllate tutte
   una volta e le principali coperte dai test.

Ciò che non si riesce a interpretare finisce in `Decreto.avvisi` (stampati dal comando di controllo), mai
scartato in silenzio.

### 5.5 Allegati

Nome `Allegato X` dell'XML → forma del contratto: `"Allegato I bis"` → `"I-bis"`,
`"Allegato III-Allegato 3A"` → `"3A"`, `"Allegato XLIII ter"` → `"XLIII-ter"`. Testo intero pulito.
`abrogato` e `solo_immagini` riconosciuti dal testo. Il `nome` si ricava dalla prima riga dopo
`ALLEGATO X` (es. `DISPOSIZIONI CONCERNENTI L'USO ...`); dove la regola non regge (es. Allegato I, con
`(articolo 14, comma 1)` prima del nome) si decide nel piano tra regola più fine ed elenco scritto a mano,
verificando tutti i 55.

### 5.6 Test (TDD) e verifica

- **XML piccoli scritti nei test** per ogni caso irregolare (intestazione con due livelli, lettera in
  paragrafo separato, numero nel testo, abrogato, sezione mancante, apostrofi).
- **Test sul file vero**: 14 titoli, 321 articoli, 55 allegati con i nomi del contratto, i titoli uguali a
  `TITOLI_VALIDI` e gli allegati uguali a `ALLEGATI_VALIDI` di `search.py`, nessun `((` o `'` da accento
  rimasto, art. 20 c.1 e art. 73 c.4/c.5 con i metadati già verificati a mano nel mock.
- Confronto finale a occhio con il comando di controllo su alcuni articoli scelti insieme.

## 6. Lasciato a chi scrive il piano

- Nomi esatti delle funzioni interne e ordine dei passi TDD.
- Regola esatta per il `nome` degli allegati (5.5) e per riconoscere `solo_immagini`.
- Dove mettere il comando di controllo (`if __name__ == "__main__"` in `parse.py` o un `__main__.py`).
- Aggiornare `retrieval/README.md` (sezione "Ingestion", parte parsing).

## Errata (dopo l'approvazione)

Correzioni scoperte durante l'esecuzione e la revisione; il testo sopra resta com'era stato approvato,
salvo il rimando nel commento di `abrogato`.

- **2026-12-01, articoli abrogati: 6, non 8** (103, 166, 171, 179, 265, 303), contati sul file.
- **2026-12-01, `((N))` non è sempre un rinvio a nota** (5.4, punto 2). Nell'art. 138 c.2
  ("non superiore a ((20)) centimetri") e nella tabella dell'Allegato I-bis (fattispecie 21, "((5))" crediti)
  è un valore modificato. Regola adottata: `((N))` si toglie solo se l'articolo o l'allegato contiene la
  nota `AGGIORNAMENTO (N)`, altrimenti resta `N` (`testo.numeri_note`, parametro `note` di `pulisci_testo`).
  Verificata su tutte le 21 occorrenze del corpo: 19 rinvii tolti, 2 valori tenuti.
- **2026-12-01, intestazione degli allegati** (5.5). La prima riga si toglie solo se inizia con "Allegato";
  altrimenti resta nel testo e finisce in `Decreto.avvisi`.
- **2026-12-08, commi "incollati"** (5.4 e commento di `Comma.numero`). In 4 articoli l'XML lascia alcuni
  commi dentro il comma precedente: art. 18 (3.1, 3.2, 3.3 nel comma 3), art. 29 (5, 6, 6-bis, 6-ter, 6-quater,
  7 nel comma 4), art. 99 (1.1 nella lettera c del comma 1), art. 211 (2 e 3 nel comma senza numero, che diventa
  "1"). Verificato su Normattiva: sono commi veri. Si separano con un elenco fisso (`COMMI_INCOLLATI`,
  `separa_commi_incollati`); commi 1.102 → 1.114 e nessun comma con `numero=None` nel decreto vigente. Il caso
  "art. 211: `numero=None` se è l'unico comma" del punto 5.4 non si presenta più. Dettagli:
  [`2026-12-08-commi-incollati-design.md`](2026-12-08-commi-incollati-design.md).

# data/raw/: corpus documentale

**Proprietario:** Diego.

Contiene il testo del **D.Lgs. 9 aprile 2008, n. 81** esportato da Normattiva
(gli atti normativi non sono soggetti a diritto d'autore, quindi il file è versionato per la riproducibilità).

| File | Formato | Fonte | Data di vigenza | Ultima modifica incorporata | Data di download |
|---|---|---|---|---|---|
| `dlgs81_2008_akn.xml` | XML Akoma Ntoso 3.0, testo **monovigente** (solo il testo in vigore alla data) | [normattiva.it](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81), link "caricaAKN" | 2026-11-30 | 2026-04-07 (versione consolidata) | 2026-11-30 |

URL di download esatto:
`https://www.normattiva.it/do/atto/caricaAKN?dataGU=20080430&codiceRedaz=008G0104&dataVigenza=20261130`

SHA-256: `cbdda505165a15b7100ac7426bd61a76e430813cdd69a8cb9ba0d14dd95ceff7`

La colonna "Ultima modifica incorporata" è il campo **`versione`** di ogni frammento restituito da
`cerca_normativa` (e uno dei metadati della collezione Qdrant). Il parser (`retrieval/ingest/parse.py`) la legge
dall'XML in `act/meta/identification/FRBRExpression/FRBRdate`, attributo `date`. Attenzione: nel file ci sono
altri `FRBRdate`, quello di `FRBRWork` è la data del decreto originale (`2008-04-09`) e ogni allegato ha il
proprio `FRBRExpression`; per questo si usa il percorso esplicito. La data di vigenza (`2026-11-30`) invece non
è nell'XML: è il parametro `dataVigenza` dell'URL di download.

## Perché XML Akoma Ntoso e non PDF o HTML

- **PDF**: perde la struttura e mescola intestazioni di pagina e sillabazioni al testo.
- **HTML** della pagina: struttura affidata a classi CSS pensate per la visualizzazione.
- **Akoma Ntoso**: standard per gli atti normativi; articoli (`<article>`), commi (`<paragraph>`) e
  lettere (`<point>`) sono marcati esplicitamente.

## Com'è fatto il file (ricognizione del 2026-11-30)

Annotazioni per chi scrive il parser (`retrieval/ingest/parse.py`):

- **Gerarchia piatta**: Titoli, Capi e Sezioni sono tutti `<chapter>` allo stesso livello, uno dopo
  l'altro; il livello si ricava dal testo di `<num>`/`<heading>` (es. num `Titolo III`, heading
  `USO DELLE ATTREZZATURE ... Capo I Uso delle attrezzature di lavoro`).
- **14 titoli**: I–XIII **più `X-bis`**.
- **321 articoli** (anche `3-bis`, `286-quinquies`), ognuno con `<num>`, `<heading>` (rubrica) e `<paragraph>` (commi).
- **Commi**: numero in `<num>` (`4.`, `4-bis.`). I `<paragraph>` senza numero sono di tre tipi:
  - 136 segnaposto `((` / `))` che racchiudono il testo modificato: da **scartare**;
  - note redazionali `--- AGGIORNAMENTO (N) ...`: da **scartare**;
  - pochi commi veri con il numero dentro il testo (es. art. 14-bis, `((1. Entro il ...`).
  - (scoperto il 2026-12-08) in 4 articoli alcuni commi sono **dentro il testo del comma precedente**, senza
    un paragrafo proprio: artt. 18, 29, 99, 211. Il parser li separa (`COMMI_INCOLLATI` in `parse.py`).
- **Lettere** `a)`, `b)`: `<point>` dentro `<list>` del comma, con un `<intro>` iniziale.
- `<section>` dentro 9 articoli = "Note all'art. N" redazionali: da **scartare**.
- **Accenti come apostrofi** (`e'`, `affinche'`, `responsabilita'`) e marcatori di modifica `(( ... ))`,
  `((15))` dentro il testo: di solito rinvio alla nota `AGGIORNAMENTO (15)`, ma 2 volte su 21 è un valore
  modificato senza nota (art. 138 c.2 `((20))` centimetri; Allegato I-bis, fattispecie 21, `((5))` crediti).
- **55 allegati** (non 51): esistono `I-bis`, `XLIII-bis`, `XLIII-ter`; l'allegato III è diviso in `3A` e `3B`.
  - Ogni allegato è **un unico blocco di testo** con a capo, numerato internamente (`1`, `1.1`, `1.0.1`, `1.3.1`...):
    la divisione in punti va fatta sul testo.
  - Alcuni sono **solo immagini** ("Parte di provvedimento in formato grafico"), es. VII, XXXVIII, XLV, 3A;
    il XXXIX è **abrogato**.
- **Lunghezza dei commi molto variabile**: art. 2 c.1 = 10.124 caratteri, art. 18 c.1 = 6.796,
  art. 15 c.1 = 2.653, mentre art. 77 c.5 = 209. Molti modelli di embedding leggono al massimo ~512
  token (~2.000 caratteri) e ignorano il resto: il chunking dovrà dividere i commi lunghi (es. per lettera).
- La parola **"carrello" non compare in nessun articolo** (solo 3 volte negli allegati): la domanda
  "carrello elevatore" deve trovare l'art. 73 (attrezzature che richiedono conoscenze particolari)
  per significato, non per parola.

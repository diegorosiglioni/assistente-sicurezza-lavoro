# Parser del D.Lgs. 81/2008 (`parse.py`): piano di implementazione

> **Esecuzione:** superpowers:executing-plans, **in sessione, passo per passo**, davanti a Diego.
> Prima di ogni compito: spiegare cosa e perché (con alternative scartate). Dopo ogni compito:
> 2-3 domande di verifica. I passi usano le caselle (`- [ ]`).

**Obiettivo:** `leggi_decreto(percorso)` restituisce tutto il D.Lgs. 81/2008 strutturato (321 articoli con
titolo/capo/sezione, commi e lettere; 55 allegati), con testo pulito e accenti veri.

**Architettura:** due moduli. `retrieval/ingest/testo.py` contiene solo funzioni su stringhe (pulizia,
accenti, nomi leggibili): facili da testare senza XML. `retrieval/ingest/parse.py` legge l'XML con
`xml.etree`, scorre i `<chapter>` tenendo la posizione corrente (titolo/capo/sezione) e costruisce le
`dataclass`. I casi irregolari sono testati con piccoli XML scritti nei test; il file vero ha test propri.

**Tecnologie:** Python 3.12, solo libreria standard; pytest nel `.venv`.

**Design:** `retrieval/docs/2026-12-01-parse-design.md` (approvato).

## Vincoli globali

- Solo libreria standard. Type hint ovunque. Nomi, commenti, messaggi in italiano. Commit `retrieval: <cosa fa>`.
- Si tocca solo `retrieval/`. Nessun percorso assoluto nel codice (il default del comando di controllo è
  relativo al file: `Path(__file__).resolve().parents[2] / "data" / "raw" / "dlgs81_2008_akn.xml"`).
- Spazio dei nomi XML: `http://docs.oasis-open.org/legaldocml/ns/akn/3.0`.
- Valori di titolo e allegato **identici** a `TITOLI_VALIDI` e `ALLEGATI_VALIDI` di `retrieval/search.py`.
- Niente si scarta in silenzio: ciò che non si interpreta va in `Decreto.avvisi`.
- Test: `.venv/Scripts/python -m pytest retrieval/tests -v`.

## Punti critici da verificare in revisione

1. La parola "Capo"/"Sezione" dentro un nome non deve aprire un livello finto → Compito 5 (tutti gli
   articoli hanno un `titolo` valido e i titoli in ordine sono esattamente `TITOLI_VALIDI`).
2. Una lettera isolata senza un comma prima a cui riattaccarla → avviso, non crash → Compito 3.
3. Una nota "AGGIORNAMENTO" **dentro** un comma numerato (art. 2 c.1, ultima lettera) va tolta → Compito 5.
4. Un apostrofo usato come virgoletta (`'raccomandato'`) non diventa accento → Compito 1.
5. Nomi in maiuscolo con accenti (`VIABILITA'`) → `Viabilità ...` → Compito 1.

---

### Compito 1: pulizia del testo

**File:**
- Crea: `retrieval/ingest/__init__.py` (vuoto); elimina `retrieval/ingest/.gitkeep`
- Crea: `retrieval/ingest/testo.py`
- Test: `retrieval/tests/test_testo.py`

**Interfacce prodotte:**
- `pulisci_testo(testo: str, a_capo: bool = False) -> str`
- `converti_accenti(testo: str) -> str`
- `nome_leggibile(nome: str) -> str`

- [ ] **Passo 1: scrivere i test che falliscono**

```python
from retrieval.ingest.testo import converti_accenti, nome_leggibile, pulisci_testo

def test_toglie_marcatori_e_rinvii_e_compatta_spazi():
    assert pulisci_testo("((Ogni lavoratore))  deve\n prendersi cura ((15))") == "Ogni lavoratore deve prendersi cura"

def test_taglia_la_nota_aggiornamento_fino_alla_fine():
    assert pulisci_testo("testo vero. ---------------- AGGIORNAMENTO (6) Il D. Lgs. 3 agosto 2009") == "testo vero."

def test_non_taglia_modulo_di_aggiornamento():
    assert pulisci_testo("6. MODULO DI AGGIORNAMENTO I datori") == "6. MODULO DI AGGIORNAMENTO I datori"

def test_a_capo_conserva_le_righe_non_vuote():
    assert pulisci_testo("1.1 Prima  riga\n\n   1.2 Seconda\n((\n", a_capo=True) == "1.1 Prima riga\n1.2 Seconda"

def test_accenti_gravi():
    assert converti_accenti("e' attivita' piu' puo' cio' cioe' Si' da' la'") == "è attività più può ciò cioè Sì dà là"

def test_accenti_acuti():
    assert converti_accenti("nonche' affinche' perche' sempreche' ne' se'") == "nonché affinché perché sempreché né sé"

def test_accenti_maiuscoli():
    assert converti_accenti("E' ATTIVITA'") == "È ATTIVITÀ"

def test_eccezioni_e_apostrofi_veri_restano():
    testo = "un po' piu' in basso; gru'; autogru'; occorrere' prevedere; 'raccomandato' significa; dell'uso"
    assert converti_accenti(testo) == "un po' più in basso; gru'; autogru'; occorrere' prevedere; 'raccomandato' significa; dell'uso"

def test_pulisci_testo_converte_anche_gli_accenti():
    assert pulisci_testo("((E' vietato))") == "È vietato"

def test_nome_leggibile():
    assert nome_leggibile("PRINCIPI COMUNI") == "Principi comuni"
    assert nome_leggibile("VIABILITÀ NEI CANTIERI") == "Viabilità nei cantieri"
    assert nome_leggibile("Sistema istituzionale") == "Sistema istituzionale"
    assert nome_leggibile("CONTENUTI MINIMI DEL Pi.M.U.S.") == "CONTENUTI MINIMI DEL Pi.M.U.S."
```

- [ ] **Passo 2: eseguire i test e vederli fallire**

Esegui: `.venv/Scripts/python -m pytest retrieval/tests/test_testo.py -v`
Atteso: errore di import (`retrieval.ingest.testo` non esiste).

- [ ] **Passo 3: implementare `retrieval/ingest/testo.py`**

`pulisci_testo`, in quest'ordine: (1) taglia da `-{3,}\s*AGGIORNAMENTO\s*\(\d+\)` fino alla fine
(`re.DOTALL`); (2) toglie i rinvii `\(\(\d+\)\)`; (3) toglie `((` e `))`; (4) `converti_accenti`;
(5) spazi: con `a_capo=False` tutti gli spazi bianchi diventano uno spazio; con `a_capo=True` ogni riga è
compattata, le righe vuote eliminate e le righe unite con `"\n"`; (6) `strip()`.

`converti_accenti`: una regex trova parola + vocale finale + apostrofo non seguito da lettera e non
preceduta da un apostrofo (virgoletta d'apertura):

```python
_ACCENTO = re.compile(r"(?<![\w'])(\w*?)([aeiouAEIOU])'(?![A-Za-z])")
_SENZA_ACCENTO = {"po", "gru", "autogru", "occorrere"}   # "po'" corretto; gli altri sono refusi dell'originale
```

Regola: se `(parola + vocale).lower()` è in `_SENZA_ACCENTO` lascia invariato; se la parola finisce in
`che`, o è `ne`/`se`, accento acuto (`é`/`É`); altrimenti accento grave (`à è ì ò ù` / `À È Ì Ò Ù`),
maiuscolo se la vocale era maiuscola.

`nome_leggibile`: se il nome contiene lettere ed è tutto maiuscolo (`nome == nome.upper()`), restituisce
prima lettera maiuscola e resto minuscolo; altrimenti lo restituisce invariato.

- [ ] **Passo 4: eseguire i test e vederli passare**

Esegui: `.venv/Scripts/python -m pytest retrieval/tests -v` → tutti verdi (i 47 vecchi + i nuovi).

- [ ] **Passo 5: commit**

```bash
git add retrieval/ingest retrieval/tests/test_testo.py
git commit -m "retrieval: pulizia del testo e conversione degli accenti"
```

---

### Compito 2: intestazioni di titoli, capi e sezioni

**File:**
- Crea: `retrieval/ingest/parse.py`
- Test: `retrieval/tests/test_parse.py`

**Interfacce:**
- Usa: `pulisci_testo`, `nome_leggibile` (Compito 1).
- Produce, in `parse.py`: le dataclass `Lettera`, `Comma`, `Articolo`, `Allegato`, `Decreto` con i campi
  esatti di §5.1 del design, più

```python
@dataclass(frozen=True)
class Posizione:
    titolo: str
    titolo_nome: str
    capo: str | None = None
    capo_nome: str | None = None
    sezione: str | None = None
    sezione_nome: str | None = None

def dividi_intestazione(num: str, heading: str) -> list[tuple[str, str, str | None]]: ...
# restituisce [(livello, numero, nome)], livello in {"Titolo", "Capo", "Sezione"}
```

- [ ] **Passo 1: scrivere i test che falliscono**

```python
from retrieval.ingest.parse import dividi_intestazione

def test_titolo_e_capo_nella_stessa_intestazione():
    assert dividi_intestazione("Titolo I", "PRINCIPI COMUNI Capo I Disposizioni generali") == [
        ("Titolo", "I", "Principi comuni"), ("Capo", "I", "Disposizioni generali")]

def test_capo_e_sezione():
    assert dividi_intestazione("Capo III", "Gestione della prevenzione nei luoghi di lavoro Sezione I MISURE DI TUTELA E OBBLIGHI") == [
        ("Capo", "III", "Gestione della prevenzione nei luoghi di lavoro"), ("Sezione", "I", "Misure di tutela e obblighi")]

def test_marcatori_e_bis():
    assert dividi_intestazione("((Titolo X-bis", "PROTEZIONE DALLE FERITE DA TAGLIO E DA PUNTA NEL SETTORE OSPEDALIERO E SANITARIO))") == [
        ("Titolo", "X-bis", "Protezione dalle ferite da taglio e da punta nel settore ospedaliero e sanitario")]

def test_capo_senza_nome():
    assert dividi_intestazione("Titolo X", "ESPOSIZIONE AD AGENTI BIOLOGICI Capo I") == [
        ("Titolo", "X", "Esposizione ad agenti biologici"), ("Capo", "I", None)]

def test_intestazione_senza_livello_restituisce_lista_vuota():
    assert dividi_intestazione("", "Testo qualsiasi") == []
```

- [ ] **Passo 2: eseguire e vedere fallire** (`pytest retrieval/tests/test_parse.py -v`, errore di import).

- [ ] **Passo 3: implementare dataclass e `dividi_intestazione`**

Testo = `pulisci_testo(num + " " + heading)`; i livelli si trovano con
`re.compile(r"\b(Titolo|Capo|Sezione)\s+([IVXL]+(?:-(?:bis|ter))?)\b")`; il nome di ogni livello è il testo tra
la sua corrispondenza e la successiva, passato a `nome_leggibile`; stringa vuota → `None`.
(Verificato sul file vero: 57 intestazioni, 42 con un livello e 15 con due, tutte iniziano con un livello.)

- [ ] **Passo 4: eseguire tutti i test** → verdi.

- [ ] **Passo 5: commit** `retrieval: struttura dati del parser e intestazioni di titoli, capi, sezioni`

---

### Compito 3: articoli, commi e lettere

**File:**
- Modifica: `retrieval/ingest/parse.py`
- Test: `retrieval/tests/test_parse.py`

**Interfacce:**
- Usa: `Posizione`, `Articolo`, `Comma`, `Lettera` (Compito 2), `pulisci_testo` (Compito 1).
- Produce: `leggi_articolo(elemento: ET.Element, posizione: Posizione, avvisi: list[str]) -> Articolo`
  (aggiunge stringhe ad `avvisi` per i casi non interpretabili).

- [ ] **Passo 1: scrivere i test che falliscono**, con un aiuto che costruisce un `<article>` dal testo:

```python
import xml.etree.ElementTree as ET
from retrieval.ingest.parse import Posizione, leggi_articolo

NS = "http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
POS = Posizione("I", "Principi comuni", "III", "Gestione della prevenzione nei luoghi di lavoro")

def _articolo(interno: str) -> ET.Element:
    return ET.fromstring(f'<article xmlns="{NS}"><num>Art. 20.</num><heading> Obblighi dei lavoratori</heading>{interno}</article>')
```

Test (nomi e asserzioni):
- `test_comma_semplice`: `<paragraph><num>1.</num><content><p>Ogni lavoratore deve ((prendersi)) cura</p></content></paragraph>`
  → `numero == "20"`, `rubrica == "Obblighi dei lavoratori"`, `titolo == "I"`, `capo == "III"`, `sezione is None`,
  `commi == [Comma("1", "Ogni lavoratore deve prendersi cura", [])]`, `abrogato is False`.
- `test_comma_con_lettere`: `<num>2.</num><list><intro><p>I lavoratori devono: </p></intro><point><num>a)</num><content><p>contribuire</p></content></point><point><num>b-bis)</num><content><p>osservare</p></content></point></list>`
  → `Comma("2", "I lavoratori devono:", [Lettera("a", "contribuire"), Lettera("b-bis", "osservare")])`.
- `test_scarta_segnaposto_e_note`: paragrafi senza `num` con `((`, con `))` e con `---------- AGGIORNAMENTO (6) Il D.Lgs. ...`
  attorno a un comma vero → resta solo quel comma, `avvisi == []`.
- `test_numero_dentro_il_testo`: paragrafo senza `num` con `((4-bis. Il Ministero della salute))` → `Comma("4-bis", "Il Ministero della salute", [])`.
- `test_lettera_isolata_riattaccata`: comma `6.` con testo `il datore comunica:` seguito da due paragrafi senza `num`
  `a) le motivazioni;` e `b) il livello;` → un solo comma con `lettere == [Lettera("a", "le motivazioni;"), Lettera("b", "il livello;")]`.
- `test_lettera_isolata_senza_comma_prima`: unico paragrafo `a) qualcosa` → `commi == []` e un avviso che contiene `"art. 20"`.
- `test_unico_comma_senza_numero`: unico paragrafo `((La sorveglianza sanitaria viene effettuata))` → `Comma(None, "La sorveglianza sanitaria viene effettuata", [])`, nessun avviso.
- `test_testo_senza_numero_dopo_altri_commi`: comma `1.` poi paragrafo senza numero `Testo strano` → 2 commi (il secondo con `numero None`) e un avviso con `"art. 20"`.
- `test_articolo_abrogato`: unico paragrafo `((ARTICOLO ABROGATO DAL D.LGS. 3 AGOSTO 2009, N. 106))` → `abrogato is True`, `commi == []`.
- `test_ignora_note_all_articolo`: un `<section>` con `Note all'art. 20` dopo un comma → solo il comma.
- `test_numero_bis`: `<num>Art. 73-bis.</num>` → `numero == "73-bis"`.

- [ ] **Passo 2: eseguire e vedere fallire.**

- [ ] **Passo 3: implementare `leggi_articolo`**

Numero da `<num>` con `Art\.\s*(\d+(?:-[a-z]+)?)\.?`; rubrica = `pulisci_testo(heading)`. Si scorrono solo i
figli `<paragraph>` (le `<section>` sono ignorate). Con `<num>`: numero = testo pulito senza il punto finale;
`<content>` → testo; `<list>` → `intro` come testo e ogni `<point>` come `Lettera` (numero senza `)`).
Senza `<num>`, sul testo pulito: vuoto → scartato; inizia con `ARTICOLO ABROGATO` → `abrogato=True`;
`^(\d+(?:-[a-z]+)?)\.\s+` → nuovo comma con quel numero; `^([a-z]{1,2}(?:-[a-z]+)?)\)\s+` → lettera del comma
precedente (se non c'è: avviso); altrimenti comma con `numero=None`, più un avviso se l'articolo ha altri
commi. Formato degli avvisi: `"art. {numero}: {descrizione} ({primi 60 caratteri del testo})"`.

- [ ] **Passo 4: eseguire tutti i test** → verdi.

- [ ] **Passo 5: commit** `retrieval: lettura di articoli, commi e lettere`

---

### Compito 4: allegati

**File:**
- Modifica: `retrieval/ingest/parse.py`
- Test: `retrieval/tests/test_parse.py`

**Interfacce:**
- Produce: `numero_allegato(nome_xml: str) -> str` e `leggi_allegato(doc: ET.Element) -> Allegato`
  (`doc` è l'elemento `<doc name="Allegato ...">`).

- [ ] **Passo 1: scrivere i test che falliscono**

```python
from retrieval.ingest.parse import leggi_allegato, numero_allegato

def test_numero_allegato():
    assert numero_allegato("Allegato VI") == "VI"
    assert numero_allegato("Allegato I bis") == "I-bis"
    assert numero_allegato("Allegato III-Allegato 3A") == "3A"
    assert numero_allegato("Allegato XLIII ter") == "XLIII-ter"
```

Con un aiuto `_allegato(nome, righe)` che costruisce
`<doc name="..."><mainBody><p>riga1\nriga2...</p></mainBody></doc>` nel namespace:
- `test_allegato_normale`: righe `ALLEGATO VI`, `((`, `DISPOSIZIONI CONCERNENTI L'USO DELLE ATTREZZATURE DI LAVORO`,
  `1.1 Le attrezzature e' bene`, `))` → `numero == "VI"`,
  `nome == "Disposizioni concernenti l'uso delle attrezzature di lavoro"`,
  `testo == "DISPOSIZIONI CONCERNENTI L'USO DELLE ATTREZZATURE DI LAVORO\n1.1 Le attrezzature è bene"` (la riga
  `ALLEGATO VI` è tolta), `abrogato is False`, `solo_immagini is False`.
- `test_nome_dopo_riferimento_articolo`: righe `ALLEGATO I`, `(articolo 14, comma 1)`, `Fattispecie di violazione`
  → `nome == "Fattispecie di violazione"`.
- `test_nome_assente_se_inizia_con_parte_o_lettera`: `Allegato XX` con seconda riga `A. Costruzione e impiego di scale portatili` → `nome is None`.
- `test_allegato_abrogato`: `ALLEGATO XXXIX`, `((ALLEGATO ABROGATO DAL D.LGS. 4 SETTEMBRE 2024, N. 135))` → `abrogato is True`, `nome is None`.
- `test_solo_immagini`: `Allegato VII` → `solo_immagini is True`; `Allegato VIII` → `False`.
- `test_nota_in_fondo_tolta`: ultima parte `-----------`, `AGGIORNAMENTO (70)`, `La L. 11 marzo 2026` → assente da `testo`.

- [ ] **Passo 2: eseguire e vedere fallire.**

- [ ] **Passo 3: implementare**

`numero_allegato`: testo dopo l'ultima occorrenza di `"Allegato "`, spazi → `-`.
`leggi_allegato`: `testo_intero = pulisci_testo(itertext di mainBody, a_capo=True)`; `testo` = tutte le righe
tranne la prima (`ALLEGATO X`). `nome`: prima riga di `testo` dopo aver saltato quelle che iniziano con
`(articol` (maiuscole o minuscole); `None` se manca o inizia con `A.`, `Parte`, `|`, `ALLEGATO ABROGATO`;
altrimenti `nome_leggibile(riga.rstrip("."))`. Correzioni scritte a mano, verificate sul file il 2026-12-01:

```python
_NOMI_CORRETTI: dict[str, str | None] = {
    "XLIII-ter": None,  # il "nome" è un frammento di tabella: "(Malattia professionale correlate all'amianto"
    "XLIX": "Ripartizione delle aree in cui possono formarsi atmosfere esplosive",  # la riga continua con "OSSERVAZIONE PRELIMINARE."
}
# Dal contratto (docs/contratti.md): allegati validi ma senza testo indicizzabile (XXXIX è abrogato, a parte)
ALLEGATI_SOLO_IMMAGINI: frozenset[str] = frozenset({"3A", "VII", "XXXVII", "XXXVIII", "XLIII", "XLV", "LI"})
```

`abrogato` = `testo` inizia con `ALLEGATO ABROGATO`; `solo_immagini` = numero in `ALLEGATI_SOLO_IMMAGINI`.

- [ ] **Passo 4: eseguire tutti i test** → verdi.

- [ ] **Passo 5: commit** `retrieval: lettura degli allegati`

---

### Compito 5: `leggi_decreto` sul file vero

**File:**
- Modifica: `retrieval/ingest/parse.py`
- Test: `retrieval/tests/test_parse.py` (XML piccolo) e `retrieval/tests/test_parse_decreto.py` (file vero)

**Interfacce:**
- Usa: `dividi_intestazione`, `leggi_articolo`, `leggi_allegato`.
- Produce: `leggi_decreto(percorso: Path) -> Decreto` e `PERCORSO_PREDEFINITO: Path` (vedi Vincoli globali).

- [ ] **Passo 1: test sull'XML piccolo** (in `test_parse.py`), con un `<akomaNtoso>` costruito nel test:
  `<body>` con due `<chapter>`: `Titolo I` / `PRINCIPI COMUNI Capo I Disposizioni generali` (art. 1) e
  `Capo II` / `Sistema istituzionale` (art. 5); poi `<chapter>` `Titolo II` / `LUOGHI DI LAVORO` (art. 62);
  `<attachments>` con un allegato `Allegato I`.
  - `test_posizione_si_eredita_e_si_azzera`: art. 1 → `("I", "I")`, art. 5 → `("I", "II")`, art. 62 → titolo `"II"` e `capo is None`.
  - `test_sezione_mancante_genera_avviso`: `Capo II` seguito da `Sezione II` (senza Sezione I) → un avviso che contiene `"Sezione II"`.
  - `test_legge_gli_allegati_in_ordine`: `[a.numero for a in decreto.allegati] == ["I"]`.

- [ ] **Passo 2: test sul file vero** (`test_parse_decreto.py`), con una fixture `scope="module"`
  `decreto = leggi_decreto(PERCORSO_PREDEFINITO)` (lettura una volta sola):
  - `test_titoli_come_nel_contratto`: titoli distinti degli articoli, in ordine di comparsa, `== TITOLI_VALIDI`.
  - `test_allegati_come_nel_contratto`: `[a.numero for a in decreto.allegati] == ALLEGATI_VALIDI`.
  - `test_numero_articoli`: 321 articoli, 8 con `abrogato`; numeri unici.
  - `test_art20_come_nel_mock`: titolo `"I"`/`"Principi comuni"`, capo `"III"`/`"Gestione della prevenzione nei luoghi di lavoro"`,
    sezione `"I"`/`"Misure di tutela e obblighi"`, rubrica `"Obblighi dei lavoratori"`, `commi[0].testo` inizia con
    `"Ogni lavoratore deve prendersi cura della propria salute"`.
  - `test_art73_comma_4`: capo `"I"`, `sezione is None`, il comma `"4"` contiene `"attrezzature in modo idoneo e sicuro"`.
  - `test_art37_comma_2_lettere`: `[l.numero for l in comma 2] == ["a", "b", "b-bis"]`.
  - `test_art208_lettere_riattaccate`: il comma `"6"` ha le lettere `a`…`g` (7).
  - `test_art2_nota_tolta`: nessun testo dell'art. 2 contiene `"AGGIORNAMENTO"`.
  - `test_art233_sezione_mancante`: `sezione is None` e un avviso contiene `"Titolo IX"`.
  - `test_testo_pulito`: in tutti i testi (commi, lettere, allegati) nessun `((`, `))` né `"AGGIORNAMENTO ("`;
    le parole con vocale + apostrofo rimaste (`re.findall(r"(\w+[aeiou])'(?![A-Za-z])", testo, re.I)`) sono
    solo in `{"po", "gru", "autogru", "occorrere", "raccomandato"}`.
  - `test_allegati_speciali`: `solo_immagini` esattamente su `ALLEGATI_SOLO_IMMAGINI`; `abrogato` solo su `"XXXIX"`;
    nome di `"VI"` `== "Disposizioni concernenti l'uso delle attrezzature di lavoro"`, di `"XVII"` `== "Idoneità tecnico professionale"`.

- [ ] **Passo 3: eseguire e vedere fallire.**

- [ ] **Passo 4: implementare `leggi_decreto`**

Scorre in ordine i `<chapter>` del `<body>`: per ogni livello di `dividi_intestazione` aggiorna la posizione
(`Titolo` azzera capo e sezione, `Capo` azzera la sezione; con `dataclasses.replace`); se si apre una
`Sezione` diversa da `"I"` mentre la sezione corrente è `None`, avviso
`"Titolo {t}, Capo {c}: si apre la Sezione {s} senza le precedenti"`. Gli `<article>` figli del `<chapter>` si
leggono con la posizione corrente. Gli allegati sono i `<doc>` di `<attachments>`, in ordine.

- [ ] **Passo 5: eseguire tutti i test** → verdi. Se un test sul file vero fallisce:
  superpowers:systematic-debugging, **non** adattare il test al risultato senza averlo capito.

- [ ] **Passo 6: commit** `retrieval: lettura completa del decreto (leggi_decreto)`

---

### Compito 6: comando di controllo e documentazione

**File:**
- Modifica: `retrieval/ingest/parse.py` (blocco `if __name__ == "__main__":` che chiama `main(argv: list[str] | None = None) -> None`)
- Modifica: `retrieval/README.md` (sezione "Ingestion", parte "Parsing")
- Test: `retrieval/tests/test_parse_decreto.py`

- [ ] **Passo 1: test** `test_comando_di_controllo(capsys)`: `main(["--articolo", "73"])` stampa righe che
  contengono `"Articoli: 321"`, `"Allegati: 55"` e `"Art. 73 - Informazione, formazione e addestramento"`.

- [ ] **Passo 2: eseguire e vedere fallire.**

- [ ] **Passo 3: implementare `main`** con `argparse`: argomenti facoltativi `percorso` (default
  `PERCORSO_PREDEFINITO`) e `--articolo` (default `"20"`). Stampa: numero di titoli, articoli (di cui abrogati),
  commi, lettere, allegati (di cui abrogati e solo immagini), tutti gli avvisi, poi l'articolo scelto
  (`Art. N - rubrica`, posizione, e ogni comma con le sue lettere).

- [ ] **Passo 4: eseguire** `.venv/Scripts/python -m retrieval.ingest.parse --articolo 37` e leggere l'output
  **insieme a Diego**: statistiche, avvisi (ognuno va capito: è un caso giusto da segnalare o un errore del
  parser?), art. 37 confrontato con Normattiva.

- [ ] **Passo 5: aggiornare `retrieval/README.md`**: cosa fa `parse.py`, come si lancia il comando di
  controllo, le decisioni (accenti, eccezioni, nomi degli allegati, avvisi).

- [ ] **Passo 6: tutti i test verdi**, poi commit `retrieval: comando di controllo del parser e README`

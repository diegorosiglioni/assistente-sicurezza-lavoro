# Design: mock di `cerca_normativa`

Data: 2026-11-30 · Autore: Diego · Branch: `retrieval/mock-cerca-normativa`
Dimensione: **piccola modifica** (design breve).
Revisione 2 (dopo la ricognizione di `data/raw/dlgs81_2008_akn.xml`): testo vero, 14 titoli, 55 allegati,
campi `sezione`/`sezione_nome`.

## Perché

Federica deve poter esporre `cerca_normativa` come strumento MCP e provare l'agente **subito**,
senza aspettare parsing, embedding e Qdrant. Il mock deve rispettare alla lettera il contratto
(`docs/contratti.md`, sezione 1, **nella versione del branch `docs/contratto-cerca-normativa`**),
compresi tutti i codici di errore.

## Obiettivi

- `retrieval/search.py` con `cerca_normativa(query, titolo=None, allegato=None, k=5) -> dict`
  importabile come `from retrieval.search import cerca_normativa`.
- Risultati diversi per domande diverse; filtri `titolo`/`allegato` funzionanti.
- Tutti e quattro i codici di errore ottenibili: `PARAMETRI_NON_VALIDI`, `FILTRO_NON_VALIDO`
  (con `valori_validi`), `NESSUN_RISULTATO`, `SERVIZIO_NON_DISPONIBILE`.
- Mai eccezioni verso il chiamante: sempre un dict con `errore`.
- Test con pytest in `retrieval/tests/`, scritti prima del codice (TDD).

## Non obiettivi

- Niente Qdrant, embedding, parsing automatico dell'XML (compiti 3–6).
- Nessuna modifica a `.env.example`, `mcp_server/`, `Dockerfile`.

## Anti-obiettivi

- Nessun testo inventato spacciato per legge: i frammenti sono **copiati verbatim** dall'XML vigente
  (tolti solo i marcatori `((`/`))`), così rispettiamo la regola 6 di CLAUDE.md.

## Approcci considerati

| | Approccio | Pro | Contro |
|---|---|---|---|
| A | Risposta fissa (sempre gli stessi 2–3 frammenti, filtrati) | minimo codice | stesso testo per ogni domanda; `NESSUN_RISULTATO` solo con trucchi |
| **B** | **Mini-corpus + punteggio per parole in comune** | domande diverse → risultati diversi; filtri e soglia reali | ~40 righe di "motore" che poi si buttano |

**Scelto: B** (deciso da Diego). Testo dei frammenti: **vero** (deciso da Diego dopo la ricognizione).

## Come è fatto

| Parte | Resta nella versione vera? |
|---|---|
| Costanti `TITOLI_VALIDI` (14, con `X-bis`) e `ALLEGATI_VALIDI` (55) come nel contratto | sì |
| Normalizzazione dei filtri (maiuscole, spazi, stringa vuota → nessun filtro) | sì |
| Validazione parametri → `PARAMETRI_NON_VALIDI` / `FILTRO_NON_VALIDO` | sì |
| Soglia da `RETRIEVAL_SOGLIA_PUNTEGGIO` (predefinita 0.45) e `NESSUN_RISULTATO` | sì |
| Costruzione del dict di risposta | sì |
| Corpus di 10 frammenti scritti nel codice e punteggio per parole in comune | **no** (embedding + Qdrant) |
| Parole chiave nascoste per frammento (vedi sotto) | **no** (le sostituisce l'embedding) |
| `RETRIEVAL_MOCK_GUASTO=1` → `SERVIZIO_NON_DISPONIBILE` | **no** (nella vera: Qdrant irraggiungibile) |

Ordine dei controlli (lo stesso della versione vera): parametri → filtri → servizio → ricerca → soglia.

**Punteggio finto:** parole significative della domanda (minuscole, `\w+`, più di 2 caratteri, senza una
breve lista di parole vuote) → quota di esse presenti nel frammento, arrotondata a 2 decimali.

**Parole chiave nascoste:** la ricognizione ha mostrato che "carrello" non compare in nessun articolo.
Con le sole parole in comune, la domanda tipica della demo ("Bianchi può usare il carrello elevatore?")
darebbe `NESSUN_RISULTATO` e Federica non potrebbe provare il caso principale. Per questo alcuni frammenti
hanno parole chiave aggiuntive (es. art. 71 c.7 e art. 73 c.4–5: `carrello elevatore muletto`), usate
**solo** per il punteggio e mai restituite. Simulano ciò che l'embedding farà per significato.
Alternative scartate: inserire "carrello" nel testo (falserebbe la legge); dizionario di sinonimi sulla
query (più codice per un mock).

**Corpus (10 frammenti veri):**

| id | titolo / capo / sezione | rubrica |
|---|---|---|
| art20_c1 | I / III / I | Obblighi dei lavoratori |
| art36_c1 | I / III / IV | Informazione ai lavoratori |
| art37_c1 | I / III / IV | Formazione dei lavoratori e dei loro rappresentanti |
| art37_c2 | I / III / IV | Formazione dei lavoratori e dei loro rappresentanti |
| art71_c7 | III / I / – | Obblighi del datore di lavoro |
| art73_c4 | III / I / – | Informazione, formazione e addestramento |
| art73_c5 | III / I / – | Informazione, formazione e addestramento |
| art77_c5 | III / II / – | Obblighi del datore di lavoro |
| allVI_p1 | Allegato VI, punto 1.1 | Disposizioni concernenti l'uso delle attrezzature di lavoro |
| allXXXIII_p1 | Allegato XXXIII, punto 1 | Movimentazione manuale dei carichi |

## Scelte mie (da controllare)

- `testo` = intestazione + a capo + testo del comma, es. `"Art. 73 - Informazione, formazione e addestramento\n4. Il datore di lavoro ..."`;
  per gli allegati `"Allegato VI - Disposizioni concernenti l'uso delle attrezzature di lavoro\n1.1 Le attrezzature ..."`.
- Gli apostrofi al posto degli accenti (`e'`) restano come nel testo Normattiva: la normalizzazione si
  decide nel compito del parsing.
- `url`: URN Normattiva per gli articoli
  (`https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art73`), `null` per gli allegati.
- Variabili d'ambiente lette **a ogni chiamata**, così i test possono cambiarle.
- `retrieval/__init__.py` e `retrieval/tests/__init__.py` vuoti, per `from retrieval.search import ...`.
- `RETRIEVAL_MOCK_GUASTO` documentata solo in `retrieval/README.md`.
- Solo libreria standard; pytest solo per i test.
- Il contratto aggiornato viaggia nella sua PR (`docs/contratto-cerca-normativa`), ma il mock non ne aspetta
  il merge: al 2026-11-30 nessun altro componente ha iniziato, quindi contratto e mock possono ancora cambiare
  insieme senza costi di coordinamento.

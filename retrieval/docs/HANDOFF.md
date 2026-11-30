# Handoff: retrieval (Diego)

Ultimo aggiornamento: **2026-11-30**, fine della prima sessione. Consegna del progetto: 16 dicembre 2026.

## Dove siamo

| Cosa | Stato |
|---|---|
| Spiegazione del RAG del progetto (da Normattiva a `cerca_normativa`) | fatta |
| Download del D.Lgs. 81/2008 vigente + ricognizione della struttura | **fatto** (`data/raw/`) |
| Bozza di modifica del contratto `cerca_normativa` | **fatta**, solo in locale sul branch `docs/contratto-cerca-normativa` |
| Mock di `cerca_normativa` | **in corso**: compito 1 di 6 fatto |

### Branch e commit (nessun push ancora fatto)

- `retrieval/mock-cerca-normativa` (branch di lavoro), commit locali non pushati (più il commit di questo handoff, `28155c3`):
  - `11e7dfe` testo vigente del D.Lgs. 81/2008 da Normattiva
  - `0fe9d13` design e piano del mock
  - `1402227` compito 1: scheletro di `search.py` con titoli e allegati validi
- `docs/contratto-cerca-normativa` (da `main`), 1 commit locale non pushato: `eb8c9b3`, sezione 1 di
  `docs/contratti.md` allineata al testo vigente. **Da decidere**: aprire la PR subito o a fine mock.

### Documenti da leggere per ripartire

1. `retrieval/docs/2026-11-30-mock-cerca-normativa-design.md`: design approvato (rev. 2)
2. `retrieval/docs/2026-11-30-mock-cerca-normativa-piano.md`: piano; il compito 1 è spuntato
3. `data/raw/README.md`: provenienza del testo e **tutte le scoperte sulla struttura dell'XML**
4. `docs/contratti.md` **sul branch `docs/contratto-cerca-normativa`** (`git show docs/contratto-cerca-normativa:docs/contratti.md`)
5. Registro di avanzamento (locale, ignorato da git):
   `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/progress.md`

## Decisioni prese (con il perché)

- **Mock = approccio B**: mini-corpus + punteggio per parole in comune. Domande diverse danno risultati
  diversi, filtri e soglia reali, e `NESSUN_RISULTATO` si ottiene senza trucchi. Scartati: A (risposta
  fissa), C (embedding veri: anticiperebbe la scelta del modello e porterebbe PyTorch), D (BM25
  sull'XML: richiede il parser), E (niente mock: blocca Federica), F (tabella domanda→risposta).
- **Testo vero** nei 10 frammenti del mock, copiato verbatim dall'XML (tolti solo `((`/`))`).
- **Parole chiave nascoste** (`carrello elevatore muletto` su art. 71 c.7, 73 c.4–5): "carrello" non
  compare mai nel decreto; simulano ciò che farà l'embedding. Usate solo nel punteggio, mai restituite.
- **`RETRIEVAL_MOCK_GUASTO=1`** simula `SERVIZIO_NON_DISPONIBILE` (vale solo per il mock).
- **Soglia su due livelli**: l'agente non dovrebbe cercare per domande fuori tema, ma lo strumento si
  difende comunque. Il caso importante è "pertinente ma non coperta dal decreto" (ferie, fumo, durata
  del corso per il carrello): lì `NESSUN_RISULTATO` impedisce di inventare articoli.
- **Formato scaricato**: XML Akoma Ntoso monovigente (non PDF né HTML), vigenza 2026-11-30.
- **Contratto** (bozza): 14 titoli (con X-bis), 55 allegati (I-bis, 3A/3B, XLIII-bis, XLIII-ter), filtri
  tolleranti a maiuscole e spazi, campi facoltativi `sezione`/`sezione_nome`, formato esatto di `id`/`fonte`.

## Scoperte sul testo che serviranno dopo (parsing e chunking)

Dettagli in `data/raw/README.md`. In breve:
- titoli, capi e sezioni sono `<chapter>` **piatti**: la gerarchia va ricostruita dal testo;
- da scartare: 136 finti commi `((`/`))`, note "AGGIORNAMENTO", `<section>` "Note all'art.";
- accenti scritti come apostrofi (`e'`);
- allegati = un unico blocco di testo, con alcuni solo immagini;
- **commi lunghissimi** (art. 2 c.1 = 10.124 caratteri): "un frammento per comma" non basta, i commi
  lunghi vanno divisi per lettera (oltre il limite di ~512 token dei modelli di embedding).

## Prossimo passo

**Compito 2 del piano**: `cerca_normativa` e `PARAMETRI_NON_VALIDI` (query vuota o non stringa, `k` fuori
da 1..20 o non intero, `bool` compresi; `titolo` e `allegato` insieme). Poi i compiti 3–6: filtri, corpus
vero e ricerca, soglia, guasto e README. Alla fine: revisione dell'intero branch, poi
superpowers:finishing-a-development-branch.

## Come lavorare con Diego

- Spiegare **prima** cosa e perché, con le alternative scartate; codice commentato; piccoli passi.
- Skill superpowers, **in sessione** (niente subagenti). Con executing-plans: **pausa alla fine di ogni
  compito** con 2-3 domande di verifica (la sua richiesta prevale sull'"esecuzione continua" della skill).
- Ricordare: le domande di verifica del compito 1 sono rimaste senza risposta.
- Comandi: `.venv/Scripts/python -m pytest retrieval/tests -v` (il venv `.venv` è già creato, pytest 9.2).

## Squadra

- Federica (agente, MCP, registro): al 2026-11-30 non ha ancora iniziato.
- Gabriele (app): **ha già iniziato**. Su `origin/app/mock-interfaccia` ci sono il back-end FastAPI,
  l'interfaccia web e il Dockerfile. La bozza di contratto su `cerca_normativa` non lo tocca.
- Secondo Diego i contratti si possono ancora cambiare liberamente; le modifiche a `docs/` passano comunque
  da una PR separata.

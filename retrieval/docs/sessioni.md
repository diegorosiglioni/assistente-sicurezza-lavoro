# Archivio delle sessioni: retrieval (Diego)

Storia del lavoro, dalla sessione più recente. **Non serve leggerlo per ripartire**: lo stato attuale e le
cose da fare sono in `retrieval/docs/HANDOFF.md`. Qui si cerca il perché di una decisione passata.
A ogni `/chiudi-sessione` si aggiunge in cima la sezione della sessione appena chiusa.

## Cinquantesima sessione (16/12): decisione "accesa", Task 5 chiuso, prova sul sistema vero

**Novità della repo**: nessuna; `origin/main` resta a `7a15a64` (su `main` dopo `b36fdc7` solo documenti di
`agent/`), nessuna PR nuova, issue #8 aperta.

**Decisioni di Diego**: divisione con la regola **accesa** ("accesa, procedi con il Task 5"). Dopo la prova sul
sistema vero (preposto peggiora) Claude ha proposto di spegnerla per predefinito nel codice; Diego ha **confermato
accesa** ("io voglio accenderla e voglio far vedere che funziona"), predefinito invariato (assente = accesa).
Revisione finale e finishing rimandati alla prossima sessione.

**Fatto**:
- Ledger: decisione scritta in tutti e due; piano della regola **Task 2 complete** (chiuso, piano finito).
- **Task 5 del piano vecchio complete** (`804d32a`, ledger `31b7342..804d32a`, suite **588 passed, 5 skipped**):
  - `valutazione-ricerca.md` **§8.5** nuovo: criterio (nuove e vecchie, senza e con regola), numeri ricontati dai
    file (script `confronta.py` nello scratchpad, coincidono con il ledger), casi che cambiano, giudizi, domanda con
    la precedente, sovrapposizione M04/E15-u/D05 (nessuno conta a favore), prova sul sistema vero, decisione,
    avvertenze (pronome, margine stretto, costo); riga del §9; frase "Fatto: §8.5" in fondo al §8.4. README: stato
    "accesa" e limite noto.
  - **Prova sul sistema vero**: `mcp_server` ricostruito dal branch (16/12 00:34; agente invariato, immagine del 15/12
    14:41). Le 3 domande del §8.4 (`risultati/2026-12-16-domande-doppie-agente.json`): delega/RLS e visita/medico
    l'agente non cerca (come il 15/12); **preposto peggiora**: parti "Quali sono gli obblighi del preposto?" +
    "Quali sanzioni rischia se non li rispetta?" (pronome, 6 parole: la regola non la prende), k=3 spenta art. 19,
    19, **56 c.1 a)**; accesa art. 19, 19, 14 c.15 (art. 56 sparisce anche con k=5); l'agente cita l'art. 14 c.15.
  - **9 doppie coperte nelle misure** (M01 M02 M03 M05 M08 M10 P01 P07 P08): ricerca diretta nel container k=3,
    accesa tutte e due le parti in 9/9, spenta una sola in 9/9. Agente (`risultati/2026-12-16-domande-doppie-demo.json`):
    cerca in 6/9 e cita le due parti in 6/6; M10 chiede un dipendente, P01 risposta fissa, P08 JSON inventato; M01
    aggiunge un "art. 46" con dei lux (segnalato dall'avvertenza).

**Scoperte**: una parte con un pronome ("li", "lo") e almeno 4 parole passa la regola e si cerca senza soggetto
(limite scritto, non corretto: cambiare la regola dopo le misure vorrebbe dire rifarle tutte). Domande buone per la
demo: M08 (segnaletica + segnali con le mani: accesa art. 163, 164, **Allegato XXXII**; spenta 163, 164, 163), M05,
M03; da evitare preposto e M01. `cerca_normativa` eseguito con `docker compose exec ... python -` scrive "parti
usate" sull'output dell'exec, non nei log del container. Uno script Python con l'output rediretto su file non mostra
niente fino alla fine (buffer: servirebbe `-u`).

**Ruling**: nessuno nuovo.

**Fotografia delle scoperte tolte dall'HANDOFF** (non servono più per ripartire):
- prova di un prompt senza toccare il file: nello script `divisione.PROMPT_SISTEMA = (...)` (`dividi` legge la
  costante a ogni chiamata); un esempio completo di un altro campo funziona, un esempio-schema no;
- domande doppie nei nostri casi (`casi.py`): 4 su 61 testi, in tutte la seconda parte dipende dalla prima;
- M12 parte 2 ha come unico atteso una tabella (`allIX_p2`): severo ma uguale per base e divisione;
- diagnosi per lista (§8.3.2): per capire una fusione guardare la posizione dell'atteso in ogni lista;
- punteggi grezzi: `cerca_normativa` con `RETRIEVAL_SOGLIA_PUNTEGGIO=0` e `RERANK_BASE_URL=""`;
- rapporto di valutazione: la versione vera è `docs/rapporto_valutazione.md` su `main` (PR #20);
- `cerca_normativa` dall'host: `PYTHONPATH="$PWD"` e le variabili su `127.0.0.1`; il nome di `--nome` di
  `query_reali` si usa una volta al giorno, `--suffisso` per una seconda misura della stessa etichetta;
- basi delle misure doppie: `2026-12-15-base.md` e `2026-12-15-query-reali-estesi-base.md`; misure in un colpo con
  `misure.sh` nelle cartelle dei due ledger (~15 e ~25 min, in background).

**Resta**: revisione finale del branch (tutti e due i piani; Diego sceglie se in sessione o con un subagente
revisore), finishing (push e PR solo con il sì di Diego); proposta di un paragrafo sulle domande doppie in
`documento-retrieval.md` (non ancora decisa); pulizia locale; domande di verifica.

## Quarantanovesima sessione (15/12): regola sulle parti incomplete, il criterio passa

**Novità della repo**: nessuna; `origin/main` resta a `7a15a64`, nessuna PR nuova.

**Decisioni di Diego**: design della regola approvato con il **criterio doppio** (domande nuove **e** vecchie;
"approvo il piano continua"); piano nuovo approvato ("si va bene"); execution in sessione, pausa a fine Task.
**Decisione accesa/spenta non ancora presa** (la sessione si è chiusa sulla domanda).

**Fatto** (piano `retrieval/docs/2026-12-15-domande-doppie-regola-piano.md`, ledger
`.superpowers/sdd/2026-12-15-domande-doppie-regola-piano/progress.md`, Task 1 e 2 completi, Task 2 in pausa per la
decisione):
- `390460b`: le 5 misure del Task 5 vecchio (senza regola), finalmente committate. `bad9442`: il piano.
- **Task 1** (`d72ff7a`): in `divisione.py` `PAROLE_MINIME = 4`, `parte_incompleta(parte)` (meno di 4 parole,
  minuscola iniziale con `testo[:1].islower()`, ":" finale; fa `strip()` da sola) e `_completa(domanda, parti)`
  (domanda intera al posto di ogni parte incompleta, doppioni tolti con `_chiave`, `[]` se restano meno di 2);
  `dividi` = `_completa(domanda, _pulisci(...))`: **l'ordine conta** (`_pulisci` toglie le parti uguali alla
  domanda). 15 test nuovi; `test_pulizia_delle_parti` ora chiama `_pulisci` (parti "a", "b" sarebbero
  incomplete). 7 mutazioni tutte prese. README: paragrafo sulla regola.
- **Task 2** (`6dd8f40`): `CASI_DOPPI_NUOVI` (P01–P08) e `CASI_SINGOLI_NUOVI` (S01–S15) in `casi.py`, con un test
  che controlla che ogni riga sia **alla lettera** nel design; `valuta.py`: `suffisso_valido`, `con_suffisso`,
  `--suffisso`; `doppie.py`: `--gruppo vecchie|nuove` (nuove: copertura delle 8 doppie + sezione "Domande singole
  nuove" con primi 5, MRR, tempi; giudizi sulle 15) e `--suffisso`. 6 mutazioni prese. README: comandi nuovi e
  comando delle 30 estese corretto (`--nome estesi --da-file ...`). Suite **588 passed, 5 skipped**.
- **Misure** (`ce3ba76`, 7 file, commit misurato `6dd8f40-modificato`):
  - nuove: doppie coperte entro 3 **1 → 4** (+3) ✅; 15 singole primi 5 13 → 14, MRR 0,742 → 0,725 (−0,017, soglia
    0,067) ✅; tempo +8,3 s (doppie), +5,3 s (singole) ✅;
  - vecchie con la regola: copertura 1 → 6 (uguale a senza regola) ✅; casi fissi utente 8/0,448 → 8/0,404 ✅
    (senza regola 7/0,385); agente 10/0,688 → **10/0,688** ✅ (senza regola 0,584 ❌); 30 estese utente
    25/0,710 → 25/0,679 (−0,031, soglia 0,033: **margine stretto**) ✅ (senza regola 24/0,666 ❌); tempo fissi +5,7 s;
  - giudizi: vecchie 9 → 8 su 42 (E30-u: tutte e due le parti incomplete → singola); nuove 3 su 15 (S06 tagliata
    senza segni: "Cosa deve garantire il modello di organizzazione" → 1° → 2°; S11, S12);
  - estese che cambiano rispetto alla base: E02-u 1 → 2 (senza regola 9), E20-u 9 → 6, E29-u 1 → 2, E30-u 41 → 41.

**Scoperte**: la regola non cambia nulla sulle 12 doppie vecchie (lì il modello scriveva parti complete): ripara
le **singole** tagliate. Le 23 nuove **non** sono state misurate senza regola (il criterio non lo chiede): il +3 è
della divisione con la regola contro la ricerca di oggi, non della regola da sola.

**Ruling** (ledger): piano committato a parte; `righe_singole` con righe proprie (niente riga sulla soglia: tra le
nuove non ci sono estranei); riga "gruppo" nell'intestazione della copertura; percorso del design nel test con
`Path(__file__).parents[1]`.

**Resta**: decisione di Diego (proposta di Claude: **accesa**, criterio passato sulle domande mai viste; margine
stretto da scrivere); Task 5 del piano vecchio (documenti, §8.5); revisione finale; finishing.

## Quarantottesima sessione (15/12): misure del Task 5, criterio non passato, design della regola

**Novità della repo**: nessuna; `origin/main` resta a `7a15a64` (ultima la PR #23, unita). Nessuna PR aperta.

**Fatto**:
- **Task 5, passo 1 (misure)**, commit misurato `45f6c34` (nelle intestazioni `-modificato` per
  `retrieval/lezioni/`), tutte exit 0; file in `retrieval/valutazione/risultati/` **non ancora committati**:
  `2026-12-15-doppie.md`, `2026-12-15-query-reali-estesi-doppie.md` (`--nome estesi --da-file`, come la
  riscrittura), `2026-12-15-copertura-base.md`, `2026-12-15-copertura-doppie.md`, `2026-12-15-giudizi-singole.md`.
- **Tabella del criterio** (contata dai file e ricontata a mano dalle righe):
  - criterio 1 (12 doppie, coperte entro 3): base **1**, doppie **6** (+5) ✅; entro 5: 4 → 7. Migliorano M01, M02,
    M03, M05, M08, M10; peggiorano M07 (prima parte al 4° posto) e M09 (entro 5: no).
  - criterio 2: casi fissi forma utente primi 5 8 → 7 (−1) ✅, MRR 0,448 → 0,385 (−0,063) ✅; forma agente primi 5
    10 → 10 ✅, **MRR 0,688 → 0,584 (−0,104 > 0,083) ❌** (D01-a 1→2, D11-a 1→4); 30 estese forma utente primi 5
    25 → 24 ✅, **MRR 0,710 → 0,666 (−0,045 > 0,033) ❌** (E02-u 1→9, E29-u 1→2); query dell'agente 0,325 → 0,295.
    Peggiora anche D11-u (3→47); migliorano D04-u (15→8), E20-u (9→6).
  - criterio 3: per ricerca 0,64 → 7,39 s (+6,75 s) sui casi fissi, 0,7 → 9,2 s sulle doppie ✅.
  - giudizi: **9 singole su 42** divise; 6,0 s medi a chiamata.
- **Passo 1.5** (rischio "domanda con la precedente", script nello scratchpad): "Chi è il preposto? Ogni quanto?",
  "Quando va rielaborato il DVR? Chi lo firma?", "Ogni quanto va aggiornata la formazione dei preposti? E i
  dirigenti?" → divise tutte e tre, **seconda parte mai completata**; 5,3–7,1 s.
- **Diagnosi**: (1) la seconda parte dipendente in una frase a sé non viene completata ("Ogni quanto?", "Che
  requisiti servono?"): cercata da sola porta frammenti a caso; il 7B completa solo quando è nella stessa frase
  (E20 "e quando serve?" → "Quando serve il coordinatore per la sicurezza?"); (2) singole tagliate su una relativa
  ("che non può delegare?") o sui due punti ("Elena Conti è RLS:").
- **Design della regola** (`d3b1fe6`, `retrieval/docs/2026-12-15-domande-doppie-regola-design.md`): parte
  **incompleta** se ha meno di 4 parole, comincia con la minuscola o finisce con ":"; per quella si cerca con la
  **domanda intera**; in `divisione.py` dentro `dividi` (dopo `_pulisci`). **23 domande nuove congelate** (8 doppie
  P01–P08, 15 singole S01–S15, argomenti non in `casi.py`, attesi letti sui frammenti). Criterio proposto: accesa
  solo se passa sulle **nuove** (+2 su 8; singole ≤1 caso in meno nei primi 5, MRR ≥ −1/15; ≤ ~10 s in più) **e** sulle
  **vecchie** con il criterio di prima (necessario, non sufficiente).
- Suite invariata: **559 passed, 5 skipped**.

**Decisioni di Diego**: chiesta la spiegazione di come divide; proposto da Claude di non ritoccare il prompt (misura
contaminata) con opzione A "unire spento"; Diego: **"proviamo il miglioramento"**, poi **"la regola nel codice"**
(scartati prompt nuovo e modello più grande, `gemma-4-26b`); **"approvo le domande e gli attesi, continua"**.
**In sospeso**: approvazione del design, in particolare criterio doppio (nuove **e** vecchie) o solo sulle nuove.

**Ledger**: nota del passo 1 e "Task 5: in pausa per la decisione di Diego". Nessun Ruling nuovo.

**Resta**: approvazione del design → writing-plans (2 Task: regola con TDD; domande nuove nella misura e misure con
pausa per la decisione) → misure → decisione (accesa/spenta; se spenta, predefinito dell'interruttore) → documenti
(§8.5, §9, README con il comando delle estese corretto, citazione di M04/E15-u/D05) → revisione finale e finishing.

## Quarantasettesima sessione (15/12): Task 3 e 4 delle domande doppie (`cerca_normativa` e valutazione)

**Novità della repo**: `origin/main` da `e0d904e` a **`7a15a64`** con la **PR #23** di Gabriele (solo
`app/README.md`: stato finale e limiti noti). Nessuna PR aperta; issue #8 aperta.

**Fatto**:
- **Commento sopra `PROMPT_SISTEMA`** corretto (`9dee42e`, ok di Diego: "sì, commit separato"): le 7 domande della
  prova a mano hanno testo diverso da M01–M12 e `casi.py`, ma 3 hanno lo stesso argomento (M04 parte 2, E15-u, D05).
- **Task 3 completo** (`7434c14`): in `search.py` `_parti` (ripiego con `log.warning`, `log.info` delle parti) e
  `_scegli_a_turno` (funzione pura, per posto: il 1° di ogni lista, poi il 2°; doppioni per `id` saltati).
  `_cerca_normativa`: divisione dopo i controlli di parametri e filtri, solo con reranker e riscrittura spenti; con
  parti una ricerca per parte (`k` per lista, stessi filtri), soglia per lista, scelta a turno, poi `sorted` per
  punteggio (stabile). 20 test nuovi in `test_search.py` (13 rossi prima, 7 di protezione verificati con 5 prove
  di mutazione). Docstring (punto 7, variabili) e README (sezione "Domande doppie", tabella delle variabili).
- **Task 4 completo** (`201d792`): etichetta `doppie` in `valuta.py` (`ricerca_doppie` nell'ordine dei turni, senza
  ripiego e senza soglia; `controlla_servizi("doppie")` esige `LLM_*` e interruttore non a `"0"`, righe `llm_*`
  nell'intestazione); nuovo `valutazione/doppie.py` (`copertura`, `MisuraDoppia`, `misura_doppio`,
  `--etichetta base|doppie` → `AAAA-MM-GG-copertura-<etichetta>.md`, `--giudizi` → `AAAA-MM-GG-giudizi-singole.md`
  sulle 42 singole in forma utente). 20 test nuovi (`test_valutazione.py`, `test_doppie.py`), 7 prove di mutazione
  tutte prese. README (struttura, sezione della misura).
- Suite **559 passed, 5 skipped**; ruff: solo i 3 E741 noti.

**Ruling** (ledger): Task 3: test in più; domanda finta neutra ("domanda doppia di prova") e parti
["rumore valori", "formazione"] nel test dell'ordine (con "formazione e rumore" l'ordine dei turni coincide già con
quello per punteggio); "a turno" per posto (l'unica lettura coerente con il test del piano `[[a,b],[a,c]] → [a,b,c]`).
Task 4: `punteggio_max` = massimo dei punteggi e non il primo (ordine dei turni); `doppie` con la sezione della
soglia di `base` (`ETICHETTE_COSENO`); niente soglia nella misura (limite scritto: misura prudente); test in più.

**Scoperte**:
- Il codice di `mcp_server` è **nell'immagine** (nessun volume su `retrieval/`): la demo in esecuzione non cambia;
  dopo un merge e `--build` la divisione è **accesa** (`LLM_*` in `.env`), si spegne con `RETRIEVAL_DIVIDI_DOMANDE=0`.
- mypy su `search.py`: **14 errori** (erano 9); i 5 nuovi del Task 3 hanno la causa del minore già rimandato.
- Nelle prove di mutazione con `subprocess` su Windows: `sys.executable` (un percorso relativo `.venv/...` non si
  avvia) e `encoding="utf-8", errors="replace"` con `PYTHONIOENCODING=utf-8`.
- Uno script di modifica di `valuta.py` è stato scritto in un heredoc (contro la regola): diff controllato, integro.

**Resta**: Task 5 (misure, tabella del criterio, decisione di Diego, documenti); il README dice di misurare le
estese con `query_reali` che interroga l'agente, il piano usa `--da-file`: da correggere nel Task 5.

## Quarantaseiesima sessione (15/12): Task 2 delle domande doppie (`divisione.py`, prompt scelto a mano)

**Novità della repo**: nessuna. `origin/main` ancora `e0d904e`, nessuna PR nuova dopo la #22; issue #8 aperta.

**Fatto**:
- **Task 2 completo** (`9ac961d`): `retrieval/divisione.py` (`dividi`, `divisione_attiva`, `ErroreDivisione`),
  modulo autonomo sul modello di `riscrittura.py`: `POST {LLM_BASE_URL}/chat/completions`, `temperature` 0,
  `max_tokens` 150, timeout 20 s, schema JSON `{doppia, parti}`; parti pulite (non stringhe, vuote, doppioni e
  uguali alla domanda scartate; max 3, max 200 caratteri); meno di 2 parti = singola; `doppia` non booleano o
  `parti` non lista = `ErroreDivisione`. Accesa con le due `LLM_*` e `RETRIEVAL_DIVIDI_DOMANDE` diverso da `"0"`.
  `conftest.py` azzera anche le tre variabili. 30 test in `test_divisione.py`, visti fallire (ImportError) e poi
  verdi; 4 prove di mutazione (minimo di 2 parti, interruttore, controllo di `doppia`, `max_tokens`) tutte prese.
  Suite **519 passed, 5 skipped**; ruff pulito.
- **Prova a mano col 7B e scelta del prompt** (decisione di Diego: "sì, porta il prompt D"). 4 versioni su 7
  domande (2 del §8.4, 2 doppie con parte dipendente e 3 singole scritte apposta):
  - **A** (generico, "ripeti l'argomento"): 2 singole su 3 divise per sbaglio (sotto-domande inventate:
    "formazione continua / iniziale"), "Ogni quanto va fatta" → "Quanto tempo fa", "medico competente" perso;
  - **B** (stretto: "non inventare domande", "con le parole dell'utente"): singole giuste, ma le parti dipendenti
    restano mezze domande ("E quando va aggiornato?");
  - **C** (B + schema astratto "Chi fa <argomento>?"): il 7B **copia l'esempio** come parte ("E chi lo fa?");
  - **D** (B + esempio completo di un altro campo, il contratto d'affitto): **6 su 7**; resta "Chi li controlla?".
    3,7–8,3 s a chiamata (media ≈ 6,3 s). Temperatura 0: due giri identici.

**Scoperte**:
- Il 7B copia alla lettera un esempio-schema nel prompt; un esempio completo e fuori campo funziona meglio.
- Senza "non inventare domande" il 7B divide in aspetti anche le domande singole.
- **Sovrapposizione di argomenti** (vista alla chiusura): le domande della prova hanno testo diverso da `casi.py`,
  ma "scale portatili / chi li controlla" ha l'argomento di **M04** parte 2, "uscita di emergenza" quello di
  **E15-u** (singola del criterio 2), "formazione dei lavoratori" quello di **D05**. Il testo di M01–M12 non è stato
  guardato e su M04 il prompt D non cambia nulla; il commento sopra `PROMPT_SISTEMA` e il messaggio di `9ac961d`
  dicono però "fuori da M01–M12 e da casi.py": da correggere e da citare nella misura.

**Ruling** (ledger): test in più rispetto al brief; prova a mano estesa da 3 a 7 domande e prompt da A a D.

**Resta**: Task 3 (`cerca_normativa`), 4 (valutazione), 5 (misura e decisione); correzione del commento.

## Quarantacinquesima sessione (15/12): piano delle domande doppie approvato, Task 1 (12 domande doppie)

**Novità della repo**: su `main` (ora `e0d904e`, il `main` locale è ancora a `b36fdc7`) sono unite tre PR nuove:
**#20** (Federica, `agent/integrazione`: rapporto di valutazione, README, 7 casi del 15/12; il rapporto vero è ora
`docs/rapporto_valutazione.md` su `main`), **#21** (restyling dell'interfaccia, logo FDG), **#22** (rinomina delle
conversazioni). Nessuna tocca `retrieval/`, `docs/contratti.md`, `mcp_server/`, il Compose o `.env.example`: il
branch `retrieval/domande-doppie` non ha conflitti. Nessuna PR aperta; issue #8 ancora aperta.

**Fatto**:
- **Piano delle domande doppie approvato** da Diego ("sì, approvo il piano"); executing-plans in sessione, ledger
  `.superpowers/sdd/2026-12-15-domande-doppie-piano/progress.md` (pre-flight: interfacce tra i Task coerenti).
- **Task 1 completo** (`8062a30`): `CasoDoppio` e `CASI_DOPPI` (M01–M12) in fondo a `retrieval/valutazione/casi.py`,
  tre test in `test_valutazione_casi.py`. Domande approvate da Diego **prima** di leggere i frammenti ("approvo
  continua"), attesi per parte fissati leggendo il testo con `crea_frammenti` (non con la ricerca) e approvati
  ("approvo gli attesi, continua"). Varietà: M01–M04 due "?" indipendenti (M04 con tre parti), M05–M08 una frase
  con "e chi / e quali / e quando / e come", M09–M12 seconda parte dipendente. Argomenti nuovi (illuminazione,
  ATEX, lavori sotto tensione, telelavoro, notifica preliminare, scale portatili, parapetti, progettisti e
  fabbricanti, sanzioni dei lavoratori, vigilanza, spogliatoi e refettorio, segnali gestuali, campi
  elettromagnetici, agenti biologici, tesserino in appalto, linee elettriche). Test visti fallire (ImportError),
  poi verdi; prova di mutazione (`art181_c20` → il test lo segnala). Suite **489 passed, 5 skipped**.

**Scoperte**:
- **M12, seconda parte** ("a che distanza minima?"): l'unico frammento che dà i numeri è una **tabella**
  (`allIX_p2`); `art83_c1` e `art117_c2` rimandano alla tabella senza numeri. Atteso severo ma uguale per la base
  e per la divisione.
- Le sanzioni dei lavoratori (`art59_c1_b`) sono atteso sia di M06 sia di M11 (casi diversi, nessun problema).
- Script di lettura nello scratchpad (non versionati): `leggi_frammenti.py` (testo per prefisso), `inizi.py`
  (inizio di ogni paragrafo di un allegato), `cerca_parole.py` (id dei frammenti con tutte le regex date).

**Decisioni di Diego**: piano approvato; 12 domande approvate; attesi approvati. Nessun Ruling nel ledger.

**Resta**: Task 2–5 del piano (divisione, `cerca_normativa`, valutazione, misure e decisione), revisione finale,
PR solo con il sì di Diego.

## Quarantaquattresima sessione (15/12): PR #18 e #19 unite, design e piano delle domande doppie

**Novità della repo**: Federica ha 5 commit nuovi su `agent/integrazione` (15/12 16:35, senza PR): README radice,
`docs/rapporto_valutazione.md` quasi completo (casi del 15/12, modello, parametri, più di 20 limiti, §6.3 con gli
esiti vuoti) e i risultati dei casi. Nel rapporto scrive che il codice dell'agente è **congelato**.
`agent/tempi-e-scadenze` è già contenuto in `main`.

**Fatto**:
- **PR #18** (riscrittura della query, spenta) aperta e **unita** (`a59a987`). Dentro c'è anche la **prova delle
  domande doppie** (`18105ca`): `retrieval/valutazione/domande_doppie_ricerca.py` e `domande_doppie_agente.py`,
  risultati `2026-12-15-domande-doppie-*.json`, §8.4 di `valutazione-ricerca.md`, una riga nel §9 e il README. La
  ricerca diretta è stata rieseguita per salvarne l'output: stessi numeri del 15/12 (1 doppia su 3 coperta). Le
  risposte dell'agente salvate hanno ancora l'avvertenza: immagine del container delle 09:29, prima delle PR #16/#17.
- **PR #19** (`docs/requisiti.md`, righe 13, 24, 25, 31, 60 spuntate) **unita** (`b36fdc7`). Verifica dentro il
  container `mcp_server`: ricerca, filtri per titolo e allegato, `FILTRO_NON_VALIDO`, `NESSUN_RISULTATO`.
- Ledger `.superpowers/sdd/2026-12-15-riscrittura-query-piano/` cancellato.
- **Domande doppie**: brainstorming, design (`57b8cda`, `retrieval/docs/2026-12-15-domande-doppie-design.md`) e piano
  (`98c9326`, `...-domande-doppie-piano.md`, 5 Task) sul branch nuovo `retrieval/domande-doppie` (da `main`
  `b36fdc7`, solo locale).

**Scoperte**:
- `mcp_server` legge tutto `.env` (`env_file: .env`): vede già `LLM_BASE_URL` e `LLM_MODEL`. Una chiamata al modello
  dentro `cerca_normativa` si può accendere nella demo **senza** toccare il Compose (la riscrittura usava variabili
  sue per scelta).
- Nel container "ricetta della carbonara" e una stringa senza senso passano la soglia 0,35 (5 risultati): già noto
  (§5, fuori tema 0,33–0,41), nella demo li rifiuta l'agente.
- `agent/domande.py` (`testo_domanda`): se l'ultima domanda ha meno di 4 parole l'agente passa la precedente più
  l'ultima. Con la divisione potrebbe sembrare una domanda doppia (rischio nel design).

**Decisioni di Diego**:
- niente righe nel rapporto di valutazione e **niente messaggio a Federica** ("andiamo noi avanti");
- il branch di Federica non si tocca;
- domande doppie: **il modello giudica ogni domanda** (approccio A; scartati B "filtro a regole + modello" e C "solo
  regole", che non completa "Ogni quanto?");
- **al massimo k risultati** (non k per parte: contratto, 10–40 s di lettura in più per il 7B su CPU, contesto 8192);
- **criterio** fissato prima: copertura delle 12 doppie entro i primi 3 almeno +2; sulle singole al massimo 1 caso in
  meno nei primi 5 e MRR non peggiore del valore di un caso, su ogni misura; tempo al massimo ~10 s in più;
- design approvato ("sì, approvo il design"). **Piano scritto, non ancora approvato.**

**Scelte di Claude nel design** (presentate a Diego): con una domanda doppia si cercano solo le parti (non la
domanda intera); scelta strettamente a turno poi ordine per punteggio (contratto §1 invariato); al massimo 3 parti;
interruttore facoltativo `RETRIEVAL_DIVIDI_DOMANDE=0`; `max_tokens` ~150 e timeout ~20 s; divisione non usata con
reranker o riscrittura accesi. Nel piano: nella misura la lista resta nell'ordine dei turni, così i primi k sono quelli
che riceverebbe l'agente.

**Resta**: approvazione del piano, poi Task 1 (12 domande, due approvazioni di Diego).

## Quarantatreesima sessione (15/12): revisione finale della riscrittura, prova sulle domande doppie

**Novità della repo**: nessuna (`origin/main` = `49cf6b4`; il `main` locale `b7352f8` è indietro di 4 commit, ma è
un antenato).

**Revisione finale del branch** `retrieval/riscrittura-query` (`49cf6b4..4038213`). **Decisione di Diego**: un
subagente revisore, non l'auto-revisione. Il pacchetto è stato fatto con `review-package` e il revisore ha avuto
design, piano ("Punti da guardare"), ledger e regole del progetto. Esito: **Ready to merge = Yes**, nessun
Critical né Important. Ha controllato riga per riga che il percorso spento sia equivalente a `main`: un'unica
differenza teorica, il messaggio (non il codice) con un embedding che restituisce più vettori. I 5 "Punti da
guardare" sono tutti implementati e testati, e i numeri del §8.3 coincidono con i file dei risultati.

**Correzioni dei Minor 1–3** (`6c37a5c`, scelte da Diego):
- Minor 3: `_pulisci` confrontava i doppioni sulla query intera ma salvava quella troncata a 200 caratteri. Ora
  confronta su **due chiavi**, testo troncato e testo intero. **Ruling**: la sola chiave troncata avrebbe fatto
  passare una domanda lunga ripetuta dal modello. Due test, `test_doppioni_dopo_il_taglio` (visto fallire) e
  `test_domanda_lunga_ripetuta_scartata` (verificato con una mutazione).
- Minor 2: commento non più vero in `test_tabella_markdown_soglia_con_il_reranker`.
- Minor 1: una frase nel §8.3.3. Prima di riaccendere la riscrittura va concordato con Federica il significato di
  `punteggio` (voto RRF, non similarità).
- Non corretti: Minor 4 (slide 14 contro 25: non si contraddicono) e Minor 5 (già nel ledger; dettaglio: con la
  riscrittura accesa i 60 s del ripiego superano `tempo_residuo()` dell'agente, `agent/grafo.py:395`).
- Suite **486 passed, 5 skipped**. Ruling e minori sono nel ledger.

**Prova sulle domande doppie** (chiesta da Diego, sul sistema vero; solo osservazione, script nello scratchpad).
Campione piccolo, temperatura 0, le ripetizioni sono identiche.
- Agente con 3 domande doppie:
  - "delega DVR + chi elegge l'RLS": 0 ricerche, cita a memoria gli art. 10 e 13, che l'avvertenza segnala come
    non verificati;
  - "visita periodica + chi nomina il MC": 0 ricerche, risposta fissa;
  - "preposto + sanzioni": giusta (art. 19 e 56), ma solo grazie al ripiego del codice di Federica, che cerca con la
    domanda intera.
  - Dai log: il modello non chiama mai gli strumenti alla prima chiamata. Quando risponde con citazioni il ripiego
    non scatta, e alla correzione **scrive** "cerca_normativa" nel testo invece di chiamarlo.
- Agente con le 4 metà: filtri `titolo` sbagliati ("III" per la delega, "X" per l'RLS, quindi fonti fuori tema);
  sulla visita periodica nessuna ricerca e `registro_formazione` chiamato con un dipendente inventato ("D007");
  "chi nomina il MC" restituisce art. 2, lettera h).
- `cerca_normativa` diretta, senza filtri, k=5:
  - la domanda doppia intera copre tutte e due le parti in 1 caso su 3. In "delega + RLS" i 5 posti vanno
    all'art. 47/50 e manca l'art. 17; in "visita + MC" l'art. 41 è 2° e manca la nomina;
  - le metà da sole vanno bene: art. 17 1°, art. 47 1°, art. 41 2°.
- **Domande doppie nei nostri casi** (`casi.py`, 61 testi): sono 4 e in **tutte** la seconda parte dipende dalla
  prima ("Ogni quanto?", "Che requisiti servono?", "per questa attrezzatura", "e quando serve"). Il taglio sui
  "?" da solo produrrebbe mezze domande.

**Decisioni di Diego**:
- servizi lasciati accesi;
- il lavoro "due ricerche per una domanda doppia" si fa **in un'altra chat**. Il prompt (autonomo, non `/riprendi`)
  gli è stato dato nella chat;
- la prova di oggi: salvarla nel repository o lasciarla nello scratchpad. Domanda fatta, non ancora risposta.

**Idee per le domande doppie** (non decise): la domanda intera si cerca sempre e le parti si aggiungono; le parti
le scrive il modello solo se la domanda è davvero doppia; fusione a turno al posto della RRF, così `punteggio`
resta un coseno; misura della "copertura" con il criterio fissato prima.

**Resta**: PR del branch (con il sì di Diego), rapporto di valutazione, messaggio a Federica (ora con le
osservazioni sull'agente), domande doppie nell'altra chat.

## Quarantaduesima sessione (15/12): riscrittura della query, Task 3–5, misure, diagnosi, spenta

**Novità della repo**: nessuna (`origin/main` = `49cf6b4`, nessuna PR aperta).

**Task 3** (`518bfb6`): in `valuta.py` `ricerca_riscrittura` (`[domanda, *riscrivi(domanda)]` → `_cerca_piu(..., n)`
→ `_fondi_rrf` se più liste, altrimenti la lista sola → primi `n`; **nessun ripiego**: un errore ferma la misura),
`RICERCHE`/`PUNTEGGI["riscrittura"]` ("RRF normalizzato (domanda + query riscritte)"), `controlla_servizi` con le due
variabili `RISCRITTURA_*` obbligatorie e nell'intestazione, `voti_reranker=etichetta != "base"` con il testo neutro
della soglia (tolto il rimando alla misura base: con la riscrittura i candidati cambiano). Docstring di
`query_reali.py`. 10 test nuovi o modificati, visti fallire. Suite 484 passed, 5 skipped.

**Task 4** (`412092c`): Qdrant e i due modelli erano già accesi. Prova a mano di `riscrivi`: D09-u → `saldo`,
`officina`, `fumi`; E05-u → `rischio`, `valutazione`, `documento`; D03-u → una frase buona (4–6 s a chiamata).
**Decisione di Diego**: misurare il prompt di oggi senza ritocchi. Misure `2026-12-15-base.md`,
`2026-12-15-riscrittura.md`, `2026-12-15-query-reali-estesi-riscrittura.md` (`--da-file`). Risultati (§8.3 di
`valutazione-ricerca.md`): casi fissi utente nei primi 5 8 → 9, MRR +0,024; agente 10 → 9, MRR −0,067; estesi,
domanda dell'utente, nei primi 5 **25 → 20**, MRR 0,710 → 0,579; query dell'agente entro il k 11 → 8; tempo
643 ms → 5520 ms. Estesi: 11 peggiorano, 2 migliorano; D09-u, E05-u, E17-u restano fuori dai 50. Fuori tema e non
coperte arrivano a 0,71–0,99 di punteggio RRF (la carbonara 0,94). Controllo a mano con `cerca_normativa` (E26-u,
E25-u, D04-u): coincide.

**Diagnosi** (chiesta da Diego, systematic-debugging; script nello scratchpad): il codice è corretto (lista della
domanda in `_cerca_piu` identica a `_cerca` in 15 casi su 15; punteggi fusi tornano con la formula). Due cause nel
design: (1) il modello 7B spezza la domanda in parole singole (prompt "query brevi", "una query per parte");
(2) la RRF con costante 60 su 50 candidati pesa poco il posto (1° = 0,0164, 50° = 0,0091): un frammento al 50° in
due liste batte il 1° della sola domanda, che è un voto su quattro (E03-u 1 → 14; D01-u 1 → 4 anche con una
riscrittura buona).

**Prompt 2** (`65874c8`, chiesto da Diego, un solo fattore): frasi complete, niente "una query per parte", esempio
generico sul rischio elettrico; 3 test nuovi visti fallire. Le query diventano frasi, ma su E04-u il modello
**deraglia** (cinese e simboli ripetuti, `finish_reason=length`, timeout 60 s, 2 volte su 2); nei 4 casi arrivati
in fondo D03-u 1 → 6, E03-u 1 → 4, D09-u ed E05-u ancora fuori. **Decisione di Diego**: annullato con `git revert`
(`5c9efcd`; codice identico a `412092c`, verificato con `git diff`).

**Decisione di Diego (15/12): riscrittura SPENTA.** Criterio del reranker non soddisfatto su nessuna misura.

**Task 5** (`1ff701d`): §8.3 di `valutazione-ricerca.md` (numeri, casi uno per uno, non coperte e fuori tema,
diagnosi, prompt 2 dichiarato scritto dopo le diagnosi, criterio e decisione, avvertenze); README: sezione
"Riscrittura della query (esperimento)", variabili, `rerank.py` e `riscrittura.py` nella struttura, `--etichetta
riscrittura`, voce nello Stato. Test sul sistema vero: 488 passed, 1 skipped (il reranker, senza `llama-server`).

**Ruling** (ledger): test in più nei Task 3 (taglio a n, nessuna query nuova, main con l'etichetta); ruff con i 3
E741 di prima; Task 4 senza `lms load` (già caricati); servizi non spenti (non accesi in sessione; Diego non ha
risposto); prompt 2 fuori piano e poi annullato; nel README anche `rerank.py`.

**Cosa resta**: revisione finale del branch (auto-revisione o subagente, sceglie Diego), finishing, PR con il suo sì;
rapporto di valutazione; messaggio a Federica; righe di `requisiti.md`; pulizia dei branch.

## Quarantunesima sessione (15/12): riscrittura della query, Task 1 e 2

**Novità della repo**: nessuna (`origin/main` = `49cf6b4`; il `main` locale era indietro di 4 commit, le PR #16 e #17).

**Decisione di Diego**: piano della riscrittura **approvato** così com'era; executing-plans in sessione dal Task 1,
pausa a fine Task. Ledger in `.superpowers/sdd/2026-12-15-riscrittura-query-piano/progress.md`.

**Task 1** (`12a7814`): `retrieval/riscrittura.py` (`riscrittura_attiva`, `riscrivi`, `ErroreRiscrittura`; prompt del
piano senza esempi dei casi; `temperature` 0; schema JSON `{"query": [...]}`; timeout 60 s; pulizia nel codice:
non stringhe, vuote, doppioni e la domanda stessa scartati, confronto senza maiuscole e spazi ripetuti, massimo 3,
200 caratteri; il blocco ```` ```json ```` si rifiuta). `conftest.py` toglie le due variabili in ogni test. 28 test;
mutazioni (limite di 3, domanda non esclusa, HTTP 500 non catturato) tutte scoperte; tolta la protezione di
`conftest.py`, 4 test falliscono. Suite 457 passed, 5 skipped.

**Task 2** (`b497910`): in `search.py` `_cerca_piu` (un embedding per tutte le query, una ricerca Qdrant per query,
stessi filtri), `_cerca` = `_cerca_piu([q])[0]` per la valutazione, `_query_riscritte` (ripiego con
`log.warning`, `log.info` delle query usate), `_fondi_rrf` (costante 60, punteggio RRF / (liste/61), parità coseno
poi prima comparsa), `COSTANTE_RRF`. Soglia sul coseno di ogni lista prima della fusione; 50 candidati con la
fusione; reranker, se acceso, sui candidati fusi rispetto alla domanda originale. 19 test nuovi (esempio:
"formazione" + "attrezzature" → art73_c4 0,98, art37_c1 0,5, allVI_p1 0,5). Mutazioni: 5 su 6 scoperte, la sesta
(payload dell'ultima comparsa) innocua. Suite **476 passed, 5 skipped**.

**Ruling** (nel ledger):
- Task 1: test in più del piano (prompt senza parole dei casi, spazi interni, URL malformato, corpo non valido);
  niente `"strict"` nello schema (non nel piano; se un server lo pretendesse → ripiego).
- Task 2: la spia `_spia_su_cerca` avvolge `_cerca_piu` (cerca_normativa chiama sempre lei; il piano diceva che
  `_cerca` restava per le spie); `_cerca_piu` introdotta prima dei test nuovi come refactor coperto dai test di oggi
  (altrimenti la raccolta di `test_search.py` falliva tutta); 3 test in più (liste intatte, log, reranker +
  riscrittura); mypy su `search.py` da 7 a 9 errori, stesso tipo di prima (parametri `object` di `_cerca_normativa`),
  non corretto.

**Resta**: Task 3 (etichetta `riscrittura` in `valuta.py`), Task 4 (misure), Task 5 (§8.3, decisione, README,
revisione, PR); poi rapporto di valutazione e messaggio a Federica.

## Quarantesima sessione (15/12): riscrittura della query, design e piano

**Lavoro fatto tra la trentanovesima e questa sessione, senza handoff** (ricostruito da git, non dalla chat):
Task 4 e 5 della valutazione estesa (`f533724` risultati, `bad860f` lettura, `24a1bec` decisione: **reranker
spento**, `57a8b66` README, `ab90962` correzioni dalla revisione), unito con la **PR #14** (15/12); README radice
"Ingestion" con la **PR #15** (`4f582aa`). Unite anche la PR #13 di Federica (14/12) e le PR #16 (app) e #17
(agent): avvertenza fissa nell'interfaccia invece che in ogni risposta. `main` = `49cf6b4`.

**Domanda di Diego**: nella lezione 8 si parla di riscrittura della query; nei test molte domande non trovano il
frammento perché le parole sono diverse: riscrivendo la query funzionerebbe meglio?

**Analisi** (dai dati già misurati):
- la "forma agente" del §3.1 era una riscrittura a mano con il lessico del decreto: primi 5 da 8 a 10 su 12, MRR
  da 0,448 a 0,688 (D09 da oltre il 50° al 1°, D04 dal 15° al 2°), ma D03 dal 1° al 17°: per questo la lezione
  tiene l'originale tra le query e fonde con la RRF (con lo score massimo la riscrittura non cambierebbe niente);
- E05-u, E17-u e D09 sono fuori dai 50 candidati: il reranker non li recupera, una query con altre parole sì;
  D06 no (le ore del carrello non sono nel decreto);
- l'agente sostituisce la query del modello con la domanda dell'utente (`agent/grafo.py:262`): la riscrittura va
  dentro `cerca_normativa`.

**Decisione di Diego**: farla **come esperimento spento per predefinito**, come il reranker.

**Fatto**: branch `retrieval/riscrittura-query` da `main` `49cf6b4`; design (`3bd0836`) e piano (`ffff0c1`).
Durante il piano una correzione al design: il contratto vuole i risultati "ordinati dal più alto" per `punteggio`
(`docs/contratti.md:105`), quindi con l'ordine RRF il `punteggio` diventa l'RRF normalizzato (come il voto del
reranker) e non il coseno migliore, come proposto all'inizio. Scelte di Claude da far controllare a Diego: due
variabili proprie, massimo 3 query da 200 caratteri, timeout 60 s, nessun esempio dei casi di prova nel prompt,
ripiego che nella misura ferma tutto, reranker dopo la fusione (non misurato).

**Resta**: approvazione del piano, poi Task 1–5. Suite **429 passed, 5 skipped** (nessun codice cambiato).

## Trentanovesima sessione (15/12): valutazione estesa con 30 domande nuove (Task 1–3 di 5)

**Novità della repo**: PR #7 di Gabriele **unita** in `main` il 14/12 (`main` = `09e0251`: interfaccia web, back-end
conversazioni, agente finto, timeout verso l'agente 300 s; nessun file del retrieval). PR #13 di Federica ancora
aperta a `788f1c0`, senza risposta al commento di Diego del 14/12 (che **non** contiene D07, D06/D11, D09). Merge di
`retrieval/chiusura-valutazione` con `origin/main`: pulito.

**Analisi chiesta da Diego** ("con quante domande va a buon fine la ricerca?"), sui 12 casi con l'agente vero:

- passo in cui si ferma ogni domanda (ricerca base): ok D01, D02, D03, D04, D08 (D12 in parte); l'agente non cerca
  D06, D07, D11; `k=3` con l'atteso al 4° D10; la ricerca non trova D09; l'agente riceve l'atteso e cita altro D05;
- per la sola ricerca (domanda dell'utente, k=5): 8/12 base, 10/12 reranker (recupera D04 15°→5° e D07 37°→2°);
- **D09**: l'art. 223 non nomina la saldatura ("saldatura" solo negli allegati); con termini tecnici (D09-a) è 1°;
- **D06**: le ore del carrello non sono nel decreto (art. 73 c.5 rinvia all'accordo Stato-Regioni): limite;
- scartati per la ricerca: parole chiave (le parole dell'utente non sono negli attesi), dizionario di sinonimi
  (tarato sul test), ingestion nuova a un giorno dalla consegna. La "doppia ricerca" (domanda + riformulazione) è
  rimasta un'idea, non misurata;
- corpus: c'è tutto il D.Lgs. 81/2008 (321 articoli, 55 allegati, 2.322 frammenti); non gli atti a cui rinvia né le
  guide INAIL (facoltative): non si aggiungono.

**Decisione di Diego**: misura più precisa con **30 domande nuove** in forma utente (scelte da Claude, approvate),
tutta la pipeline dell'agente, **ricerca forzata** anche quando l'agente non cerca, base e reranker. La decisione sul
reranker aspetta questi numeri (proposta di Claude, non confermata: criterio sulla ricerca, non sull'agente).

**Fatto** (design `2026-12-15-valutazione-estesa-design.md`, piano `2026-12-15-valutazione-estesa-piano.md`,
executing-plans in sessione):

- Task 1 `435bf3b`: `CASI_ESTESI` (E01-u…E30-u) in `casi.py`; attesi fissati leggendo i frammenti, approvati da Diego
  (tabella con i motivi nei commenti di `casi.py`); 4 test.
- Task 2 `118b933`: `query_reali --casi fissi|estesi` (predefinito `fissi`), `GRUPPI`, `ATTESA_AGENTE` 300 s; 6 test.
- Task 3 `3ab8c61`: `Raccolta.fonti` (facoltativo, JSON vecchi leggibili), `estrai_fonti`, `id_da_fonte`,
  `citazione` (sì/parziale/no/—), `entro_il_k`, `passo`, riga "entro il k della chiamata" e sezione "Dove si ferma
  ogni domanda"; verificati anche con 3 mutazioni (una sopravvissuta → test aggiunto).
- Suite: **429 passed, 5 skipped**.

**Ruling** (ledger del piano): passo "argomenti non validi" aggiunto (colpa dell'agente, non della ricerca); due test
vecchi adattati all'effetto voluto (`fonti=()`, conteggio solo nella sezione "Ricerche").

**Resta**: Task 4 (misura vera, servizi da accendere), Task 5 (lettura in `valutazione-ricerca.md`), poi decisione
sul reranker e il resto del compito 8.

## Trentottesima sessione (notte 14–15/12): validazione notturna e documento del retrieval

Lavoro notturno senza Diego, su sue istruzioni: nessuna modifica al codice, unico commit ammesso il documento.

**Novità del 14/12** (da Diego, non nell'HANDOFF precedente):

- Federica ha la PR **#13** (`agent/integrazione`, `788f1c0`, codice dell'agente a `6de469e`); Diego l'ha rivista e
  commentata.
- Dal commit `5bbe91c` l'agente passa a `cerca_normativa` la **domanda dell'utente**, non la query del modello. Nelle
  domande combinate passa solo la parte normativa, con k=5; la ricerca forzata usa k=3.
- La misura del 13/12 (`9259c2b`) descrive quindi un comportamento superato.

**Tre subagenti**, uscite nello scratchpad della sessione (`...\scratchpad\A`, `\B`, `\C`, fuori dalla repo):

- **A, revisione in sola lettura**:
  - contratto §1: 37 punti rispettati, 0 violati, 2 non verificabili;
  - bug: 1 di gravità media (`ATTESA_AGENTE` 180 s contro i 240 s dell'agente), 6 bassi (soglia sul punteggio
    arrotondato, client Qdrant mai chiuso, traceback in `index.py`, percorso assoluto in un risultato versionato,
    "primi 5" contro il k, `type: ignore` non valido);
  - ruff: 3 E741 nei test; mypy: 19 errori, tutti rumore;
  - numeri dei documenti: coincidono con i risultati.
  - Scoperto che il minore "`query_reali` esce con codice 0" è falso: esce con 1.
- **B, verifica sul sistema vero**:
  - suite: 377 passed e 5 skipped senza servizi; **382 passed** con i servizi;
  - ingestion da capo con `--ricrea`: **5 min 36 s**, 2.322 punti da 1.024 dimensioni, metadati giusti;
  - 29 prove del contratto, tutte conformi;
  - valutazione base e reranker rifatte: **0 differenze** con l'11/12.
- **C, agente vero `788f1c0`** (qwen 7B, 12 domande, 0 errori, 43 s medi a domanda):
  - atteso entro il k: **7/12 base, 8/12 con il reranker** (+D10);
  - MRR **0,433 → 0,486** (+0,053, sotto il rumore);
  - D06, D07 e D11 senza ricerca; D07 cita "articolo IV, comma 1" con `fonti` vuote.
  - Tutto spento alla fine. Restano accesi il server di LM Studio e Docker Desktop, che erano già accesi prima.
  - Il worktree `../prova-agente` è in **detached HEAD su `788f1c0`**; `prova/agente-locale` è ancora a `5f884ea`.

**Commit `11919be`**: `retrieval/docs/documento-retrieval.md`, con:

- pipeline e alternative scartate;
- contratto e requisiti;
- valutazione e decisione sul reranker, dati a favore e contro;
- validazione notturna;
- 11 problemi con le proposte di correzione;
- limiti, cose da fare, comandi, scheda per la presentazione.

**Con il criterio proposto il 13/12**, applicato all'agente vero, il risultato sarebbe "spento". **La decisione
resta di Diego.**

Suite finale: **377 passed, 5 skipped** (codice invariato).

## Trentasettesima sessione (2026-12-13, sera): misura delle query reali con l'agente lanciato da noi

- **Repo** (`git fetch`): nessuna novità. Issue #8 senza risposta di Federica; nessun branch nuovo (niente
  `agent/integrazione`, `agent/tempi-e-scadenze` fermo a `76b413e`); #7 aperta, ferma dal 12/12, 0 commenti.
  Agente spento su `127.0.0.1:8002`.
- **Scelta di Diego** (fra A: lanciare noi l'agente di Federica, B: chiudere senza misura, C: aspettare):
  **A**. Commento sulla **#8** pubblicato con il suo ok (issuecomment-7676412893): quando e su quale PC accende
  l'agente; intanto la misura sul PC di Diego dal suo branch unito in locale con `main`, senza push.
- **Modello**: Federica usa `qwen2.5-7b-instruct-1m` **Q4_K_M, contesto 8192** (`agent/docs/tempi-e-memoria.md`);
  qui c'erano solo gemma. Con l'ok di Diego scaricato (4,68 GB): `lms get qwen2.5-7b-instruct-1m@q4_k_m` **non
  lo trova** (niente "staff pick"); funziona
  `lms get "https://huggingface.co/lmstudio-community/Qwen2.5-7B-Instruct-1M-GGUF@Q4_K_M" --gguf -y`. Caricato
  con `lms load qwen2.5-7b-instruct-1m --context-length 8192 --identifier qwen2.5-7b-instruct-1m -y` (16 s).
- **Agente lanciato da noi**: worktree `../prova-agente`, branch **locale** `prova/agente-locale` = `origin/main` +
  `--no-ff` di `origin/docs/contratto-agente-strumenti` e `origin/agent/tempi-e-scadenze` (ordine della guida di
  Federica, nessun conflitto; `5f884ea`). `.env` del worktree = `.env.example` unito con `QDRANT_URL=
  http://host.docker.internal:6333` e `LLM_MODEL=qwen2.5-7b-instruct-1m` (soglia 0,35, bge-m3, reranker spento,
  6 iterazioni, 240 s). `docker compose -p prova-agente up -d --no-deps mcp_server agent`: niente secondo Qdrant,
  usa `progetto_finale-qdrant-1`. Registro generato al primo avvio (16 dipendenti, data 2026-12-13).
- **Inciampi**: il corpo di `POST /chat` è `{"messaggi":[{"ruolo":"utente","contenuto":...}]}` (contratto §3),
  non `messaggio`; `query_reali` fa anche le ricerche dall'host e senza le variabili del retrieval esce subito
  con "QDRANT_URL mancante" (exit 0): servono quelle di README "Prova sul sistema vero" su `127.0.0.1`.
- **Misura** (commit `9259c2b`, 3 file in `valutazione/risultati/2026-12-13-query-reali-prompt-attuale*`): 12 casi
  coperti in forma utente (non 31: `query_reali` usa solo quelli), ~10 minuti, 47 s medi a domanda (max 78).
  - Query del modello **cortissime**: "valutazione rischi", "carrello", "rumori", "fumi", "vibrazioni", "altezza
    locali officina"; 2 su 10 copiate dalla domanda (D01, D05); **k=3** in 7 ricerche su 10. **D07 e D11 senza
    nessuna ricerca** (regola 6: da segnalare a Federica).
  - Base: query del modello 1° posto 2, primi 5: 4, **MRR 0,234**; con le stesse ricerche forma utente 0,448,
    forma agente 0,688. Il modello vede l'atteso (entro il suo k) in **3 casi su 12** (D01, D08, D12).
  - Reranker (`--da-file`, `llama-server` acceso): MRR **0,304**; visti **4 su 12** (+D05: 5→2); D12 2→1, D02
    39→12 (non visto), D10 13→15. D03, D04, D06, D09: atteso **fuori dai 50** candidati, nessun reranker li
    recupera.
  - Lettura di Claude: il problema è la query, non l'ordine; passare la domanda dell'utente così com'è quasi
    raddoppierebbe l'MRR anche senza reranker (leva del prompt, di Federica). Limiti: una sola raccolta, 12 casi,
    tempi del PC di Diego.
- **Criterio proposto da Claude** (non ancora confermato da Diego): reranker acceso solo con **≥ 2 casi in più
  visti dal modello su 12 e MRR oltre il rumore (0,08)**; con questi dati → **spento**. Diego ha chiesto di vedere
  le domande dei test (mostrate: le 12 coperte nelle due forme, con la query reale e gli attesi) e ha chiuso la
  sessione senza decidere.
- Suite **377 passed, 5 skipped** (codice invariato).

## Trentaseiesima sessione (2026-12-13, sera): commento della fase 4, README, pulizia dei piani

- **Repo** (`git fetch`): nessuna novità. Issue #8 senza risposta di Federica (ultimo commento di Diego, 15:11
  UTC); nessun branch nuovo (niente `agent/integrazione`); #7 ferma dal 12/12, 0 commenti. Agente spento su
  `127.0.0.1:8002` per tutta la sessione: misura delle query reali non fatta.
- **Scelta di Diego**: chiusura del compito 8 (parte scritta) e poi pulizia di `.superpowers/sdd/`.
- **Commento della fase 4** (commit `57fe382`, `retrieval/docs/valutazione-ricerca.md`): tabella in cima con i
  tre file di misura; §6 con il "fatto" (base dell'11/12 su `127.0.0.1` = 672 ms, posizioni e punteggi identici
  al 10/12); **§7 nuovo** (numeri, caso per caso, voti e soglia, tempi), **§8 segnaposto** (query reali da
  misurare; decisione sul reranker "da prendere, Diego", con i soli fatti), Limiti spostati a **§9** (aggiunti
  reranker e frammenti-lettera). Numerazione scelta per non rompere i rimandi a §3.2, §5, §6 (README, `search.py`,
  `test_valutazione.py`). Fatti chiave scritti: utente primi 5 8→10, MRR +0,15 (vero); agente MRR +0,065 (sotto
  il rumore); il reranker porta nei primi 5 **tutti** gli attesi che ha tra i 50; peggiorano D04-a 2→5 e D08-u
  1→2, con un 1° pertinente (testi di `art73_c1_a` e `art196_c1` riletti); N02 0,54 supera **8 coperti su 12**
  della forma utente; `art237_c1_p1` contiene davvero "In dette aree è fatto divieto di fumare".
- **Correzioni di Claude prima del commit**: "la soglia sul coseno scarta (quasi) tutti i fuori tema" era falso
  (ne scarta uno, F02); "molti coperti" sostituito dal numero contato.
- **README** (stesso commit): reranker "misurato il 2026-12-11", spento nella demo, scelta dopo le query reali;
  "una soglia sui voti si decide nella fase 4" → "non c'è" (§7.3); tempi 9,8 s / 0,67 s; frase sul client Qdrant
  (~0,2 s su ~0,67 s, lasciato così: minore 9 della valutazione chiuso); casella fase 4 aperta con cosa manca;
  frasi superate su #4, #11 e soglia.
- **Criterio della decisione sul reranker**: Claude ha proposto di fissarlo prima della misura (spento se le
  query somigliano alla forma agente; da valutare se il modello copia la domanda e il reranker guadagna ≥ 2 casi
  nei primi 5). **Diego: "lo facciamo dopo"** → non scritto nel documento.
- **Pulizia** (ok di Diego): cancellate `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/`,
  `2026-12-01-parse-piano/`, `2026-12-08-commi-incollati-piano/` (ignorate da Git, non recuperabili). Prima
  controllati i 19 minori "deferred" dei registri: quasi tutti corretti nel codice (guardia su `leggi_allegato`,
  `try/except` in `search.py`, design §5.1 e stato del design dei commi, docstring di `_marcatore`, test sugli
  apostrofi, commi abrogati in `chunk.py`) o già nell'HANDOFF; i 3 rimasti copiati nei minori dell'HANDOFF.
- Suite **377 passed, 5 skipped** (codice invariato).

## Trentacinquesima sessione (2026-12-13): soglia definitiva, versioni fissate, merge di #4 e #12

- **Repo** (`git fetch`, mattina): #4 e #12 senza revisioni; issue #8 senza risposte; #7 ferma (MERGEABLE).
  Federica: branch nuovo `agent/tempi-e-scadenze` (`76b413e`, sopra `agent/docker-casi-prova`: ricerca forzata
  di `cerca_normativa` nelle domande di normativa, correzioni deterministiche per atti esterni e nomi ambigui,
  7 casi di prova del 13/12) con `agent/docs/integrazione.md` (integrazione **in locale** su `agent/integrazione`
  da `origin/main`: contratto, agente, `origin/retrieval/indicizzazione`, app; provata senza conflitti) e
  `agent/docs/messaggi-per-il-gruppo.md` (5 domande per Diego, segnate "da inviare"); `docs/contratto-agente-
  strumenti` a `99a9a1e` (limiti 120/240/300 s, §1 invariata). Agente spento per tutta la sessione.
- **Lo 0,45 che vedeva Federica**: è la copia vecchia di `.env.example` sul branch (da `feb2918`); la #12 non
  tocca il file, il merge di prova con `main` dà 0,35 (`git merge-tree` + `git show <albero>:.env.example`).
- **Misura dei punteggi per il caso 4 di Federica** (script nello scratchpad, `cerca_normativa` vera, soglia 0,
  reranker spento): "accordo Stato-Regioni del 2025 sulla durata dei corsi" max 0,58 (riformulata 0,66: art. 37
  c.2 e Allegato XXI, che è davvero un accordo Stato-Regioni sui corsi); "art. 2087 del codice civile" 0,44
  (riformulata 0,47: artt. 21, 87, 60 per somiglianza di parole); controllo "Quanto deve durare la formazione dei
  lavoratori?" 0,68. A parità di forma la prima supera 5 coperti su 12 (utente) e 3 su 12 (agente). Correzione
  data a Diego: prima avevo detto "sopra metà delle coperte", detto senza aver guardato i numeri per caso.
  Osservazione (non corretta): i frammenti-lettera dello stesso comma ripetono l'inizio del comma e su domande
  generiche occupano più posti tra i primi 5 (art. 37 c.2 a, b, b-bis).
- **Decisione di Diego**: soglia **0,35 definitiva** (scartate di nuovo 0,42 e 0,40). Motivi in
  `valutazione-ricerca.md` §5: reranker spento nella demo e soglia comunque sul coseno; le non coperte (fino a
  0,66) non si separano con nessuna soglia; alzarla toglierebbe solo i fuori tema con 2 centesimi di margine su
  D05-u. Commit `1f17eea` (commento in `search.py`, README, §5).
- **Versioni fissate** (minore 7 del compito 7, proposta di Federica, sì di Diego): `qdrant-client==1.20.1`,
  `httpx==0.29.0`; nel venv installata la 1.20.1; suite verde, 4 test sul sistema vero verdi, immagine `ingest`
  ricostruita con dentro `1.20.1 0.29.0`. Il file di Federica fissa solo `qdrant-client` (httpx le arriva con
  `mcp`): il commento lo dice. Commit `09b0772`.
- **Commento sulla issue #8** (testo mostrato prima, ok di Diego): risposte ai 5 punti di Federica (soglia, versioni,
  caso 4 con i punteggi, PR da rivedere #4 e #12, cosa serve per l'integrazione: branch, `docker compose run --rm
  ingest` ~7 min, `gpustack/bge-m3-GGUF` `bge-m3-Q8_0.gguf`, nome da `lms ls`), richiesta di avvisare quando
  l'agente è acceso.
- **Push** di `retrieval/indicizzazione` (ok di Diego): `343a807..09b0772`, #12 MERGEABLE CLEAN.
- **Merge di Diego** (a mano, senza revisione): #4 → `c7619b4`, #12 → `c88dde4` (`origin/main`).
- **Riallineamento**: `main` locale con `--ff-only` a `c88dde4`; suite su `main` 377 passed, 5 skipped; su `main`
  `.env.example` 0.35 e i formati della #4 nel contratto. Cancellati in locale (`-d`) gli 8 branch uniti; su
  GitHub (Diego: "cancella quello che decidi") gli stessi 8, dopo aver verificato che tutte le PR erano di Diego e
  che `retrieval/chunking` e `retrieval/parsing-normattiva` non avevano commit non-merge fuori da `main`. Lasciato
  `app/compose-ingest` (area di Gabriele). Branch nuovo `retrieval/chiusura-valutazione` da `main` per l'handoff.
- **Ruling**: misura del caso 4 con forme "agente" scritte da noi in aggiunta alle due domande di Federica — costo:
  sono nostre ipotesi, dette tali nel commento; handoff su un branch nuovo invece che su `main` — costo: nessuno.
- **Resta**: misura vera delle query reali (agente acceso), decisione sul reranker, chiusura del compito 8,
  descrizione della #12 non più aggiornabile (unita), pulizia `.superpowers/sdd/`, requisiti da spuntare.

## Trentaquattresima sessione (2026-12-12, sera): novità della repo e richiesta di revisione di #4 e #12

- **Repo** (`git fetch`): #4 e #12 senza revisioni né commenti (MERGEABLE CLEAN); issue #8 con il solo commento
  di Diego delle 16:07; Federica ancora senza PR (branch fermi all'11/12, ultimo `agent/docker-casi-prova`
  `15d95ed`); #7 di Gabriele ferma a `c7ba1df`, GitHub "UNKNOWN" ma `git merge-tree origin/main
  origin/app/mock-interfaccia` esce con 0: **nessun conflitto con `main`** (il dubbio sul Compose è chiarito).
- **Servizi**: agente su `127.0.0.1:8002` spento; Qdrant acceso (collezione `dlgs81_2008`); LM Studio con
  `text-embedding-bge-m3` caricato (contesto 2048, `lms ps`).
- **Commento sulla PR #12** (testo mostrato prima, pubblicato con il "si va bene" di Diego, 17:17 UTC):
  menziona `federicacanton25` e `gabrielefranz25-create` (per la #4), riassume #4 e #12, ordine del merge (#4 poi
  #12, li fa Diego) e piano di riserva (unire domenica mattina con la nota "unite senza revisione").
- Nessun commit di codice. Suite: 377 passed, 5 skipped.
- **Ruling**: un solo commento sulla #12 invece di uno per PR (una sola notifica a Federica) — costo: nessuno.
- **Resta**: merge di #4 e #12, misura vera domenica, soglia, pulizia delle cartelle `.superpowers/sdd/`, commento
  del compito 8. Proposto a Diego di cominciare oggi da soglia, pulizia o commento del compito 8: nessuna scelta.

## Trentatreesima sessione (2026-12-12): push, minori 1 e 5 del compito 7, PR #9–#12, conflitto della #4

- **Repo** (`git fetch` a inizio sessione): PR #3–#7 senza revisioni, issue #8 senza risposta, Federica ancora
  senza PR; agente di Federica spento (`127.0.0.1:8002`), Qdrant e LM Studio (`bge-m3`) accesi.
- **Push di `retrieval/indicizzazione`** (con il "sì, fai il push" di Diego) e **commento nella issue #8** a
  `federicacanton25` (il branch con la ricerca vera è su GitHub). Nei commit di Federica compare l'account
  `Federica06`, ma tra i collaboratori c'è `federicacanton25`: usato quello.
- `docs/Lezioni_7-8_RAG_teoria.md` escluso da Git con `.git/info/exclude` (scelta di Diego).
- **Minore 5 del compito 7** `4cd5b6e`: `test_main_controlla_le_variabili_prima_di_attendere_qdrant`, parametrico
  sulle 3 variabili lette dopo `QDRANT_URL`, con `attendi_qdrant` che fallisce se chiamata. Passa subito
  (regressione): rotto apposta spostando `attendi_qdrant` → 3 failed; ripristinato (diff vuoto) — 377 passed.
- **Minore 1 del compito 7** `343a807`: `STOPSIGNAL SIGINT` nel `retrieval/Dockerfile`. Misura con un'immagine di
  prova ferma in `attendi_qdrant` e `docker stop -t 10`: prima **10,4 s, codice 137** (SIGKILL), dopo **1,7 s,
  codice 130** (SIGINT); costo fisso di `docker stop` 0,4 s. Nei log resta il traceback di `KeyboardInterrupt`
  (lasciato: proposta di un messaggio pulito non accolta per ora). Immagine di prova cancellata.
- **PR aperte** (con l'ok di Diego, testi mostrati prima): **#9** chunking (base `retrieval/parsing-normattiva`),
  **#10** ricerca vera (base `retrieval/chunking`), **#11** campo `versione` del contratto (base `main`, revisori
  Federica e Gabriele). `retrieval/chunking` e `docs/contratto-versione` pushati per la prima volta.
- **Diego ha unito da sé** #11, #3, #5, #6, #9, #10 (16:19–16:21) senza revisioni. Conseguenze:
  - #9 e #10 sono finite nei **branch di base** (`retrieval/parsing-normattiva` ← `d00aca0`, `retrieval/chunking`
    ← `3cac1dd`) e **non in `main`**: GitHub sposta la base di una PR a pila solo se il branch della PR sotto
    viene cancellato. Su `main` restavano il mock di `search.py` e nessun `chunk.py`/`index.py`.
  - la **#4** è andata in conflitto con la #11 (la riga prevista nella tabella dei campi).
- **Conflitto della #4 risolto** `0001afa` (merge di `origin/main` in `docs/contratto-frammenti`, pushato con l'ok
  di Diego): tenute `fonte` e `url` della #4 più la riga `versione`; verificato che rispetto a `main` la #4 cambia
  le stesse 10 righe di prima. GitHub: MERGEABLE CLEAN.
- **PR #12** `retrieval/indicizzazione` → `main` ("sostituisce #9 e #10"): prova di merge con `git merge-tree`
  (nessun conflitto, 51 file solo in `retrieval/` e `data/raw/`) e in un worktree temporaneo (377 passed,
  5 skipped); revisore Federica; MERGEABLE CLEAN.
- **Ruling** (decisioni prese da Claude, con il costo se sbagliate):
  - "va bene" (risposta alla domanda precisa su push e PR 1–2) e "fai la cosa migliore" (domanda precisa sulla
    #12) presi come sì — costo: una PR da chiudere.
  - `STOPSIGNAL SIGINT` invece di `init: true` nel Compose (file di Gabriele), gestore di SIGTERM o `tini` — nessuno.
  - testa della #12 = `retrieval/indicizzazione` e non `retrieval/chunking` (che contiene il merge della #10) —
    nessuno, stesso contenuto.
- **Scoperte**: in Git Bash `git show origin/main:percorso` viene convertito come un percorso Windows → serve
  `MSYS_NO_PATHCONV=1`; `docker stop` di Docker 29.9 senza `-t` aspetta ~3 s (Compose 10 s); `bc` non c'è in Git
  Bash (usare `$(( ))`); `gh issue view` non accetta insieme `--comments` e `--json`.
- **Resta**: revisione di Federica su #4 e #12 (Diego ha chiesto se può già unire: tecnicamente sì, le regole 3 e 4
  chiedono la revisione; proposto un commento a Federica, testo non ancora preparato); merge #4 poi #12; misura vera
  delle query reali all'integrazione.

## Trentaduesima sessione (2026-12-12): comando `query_reali`, issue #8 per Federica

- **Repo** (`git fetch`): PR #3–#7 ancora senza revisioni; `main` a `930b065`; Federica ancora senza PR
  (`docs/contratto-agente-strumenti` a `be8c2a2`, `agent/docker-casi-prova` a `15d95ed`); #7 di Gabriele a `c7ba1df`.
- **Messaggio a Federica**: Gmail non collegabile e Claude in Chrome senza browser; Diego ha chiarito che con
  Federica si scrivono tramite le notifiche di GitHub. Con il suo "sì" è stata aperta la **issue #8** ("Retrieval:
  proposta sulla query di cerca_normativa e risposte alle domande", menzione a Federica; 0 commenti a fine
  sessione). Da ora "manda l'email" = issue o commento GitHub via `gh`, con testo e destinazione confermati.
- **Piano delle query reali**: Diego l'ha approvato chiedendo di scegliere io e procedere senza pause ("fai le prove
  che vuoi per quanto tempo vuoi"). Executing-plans in sessione, TDD, ogni test di regressione rotto apposta:
  - compito 1 `72a5b2b`: raccolta dall'agente (`estrai_chiamate`, `raccogli`, `agente_http`, JSON) — 331 passed;
  - compito 2 `c7bf313`: misura e tabella (`misura_raccolte`, `tabella_query_reali`) — 345 passed;
  - compito 3 `3010ce1`: comando `python -m retrieval.valutazione.query_reali --nome ...` (`--etichetta`,
    `--agente`, `--da-file`) e README — 362 passed;
  - revisione finale (revisore nuovo, opus, sola lettura): "With fixes", 0 critici, 2 importanti, 8 minori;
    correzioni `c77433a` — 374 passed, 5 skipped.
- **Prova vera** (Qdrant e LM Studio con `bge-m3` accesi da Claude, `--da-file` su un JSON scritto a mano, 8 s):
  D07-u copiata dalla domanda → 37° (= forma utente), riformulata con il lessico del decreto → **1°**; D06-u con
  filtro `titolo " iii "` → **2°** (forma utente: assente dai primi 50); codice sconosciuto → non misurato; errore
  `TEMPO_ESAURITO` → "nessuna ricerca". Avvio vero con l'agente spento: si ferma in 4 s senza scrivere file.
- **Ruling** (decisioni prese da Claude, con il costo se sbagliate):
  - `Chiamata` ha in più `esito` (da `strumenti[].esito`): dice se all'agente sono arrivati passaggi — costo: nessuno.
  - argomenti strani (query assente, filtri non stringa, `k` non intero o bool) accettati senza eccezioni — nessuno.
  - filtri normalizzati e argomenti controllati come in `cerca_normativa` (`_normalizza_filtro`,
    `_controlla_parametri`); se non validi la chiamata non si misura e la tabella dice perché — righe senza posizione.
  - `misura_raccolte` riceve la funzione di misura (`main` passa `valuta._cerca_o_fermati`) — nessuno.
  - colonne `esito` e `k` in tabella; domanda ed errore dell'agente solo nella prima riga del caso; nel riepilogo
    casi con errore e tempo dell'agente per domanda — tabella più larga.
  - ricerca di riscaldamento **prima** della raccolta (il piano la metteva dopo): LM Studio spento ferma subito.
  - `--da-file` letto e controllato prima dei servizi; avanzamento "[i/12]" stampato da `main`; funzioni di
    `valuta` usate attraverso il modulo (monkeypatch nei test) — nessuno.
  - revisione: importante 1 (argomenti del modello persi se non JSON) e 2 (agente spento → misura di soli errori)
    corretti con test rossi poi verdi: il JSON conserva `argomenti` grezzi ("argomenti non JSON" in tabella),
    `GET /health` prima della raccolta, nessuna tabella se tutti i casi sono in errore. Minore 6 rivalutato
    importante: README corretto ("Punteggio max" è il punteggio del 1° risultato, non dell'atteso).
  - non corretti: query non stringa misurata con `str()` (lo chiede il piano); `k` non intero misurato come 5;
    riepilogo "primi 5" fisso invece del `k` dell'agente (lo fissa il design); 50 candidati senza soglia, prompt non
    registrato, un solo turno (limiti del design).
- **Minori rimandati** (nell'HANDOFF): Ctrl+C perde la raccolta; `--da-file` accetta duplicati e lista vuota;
  intestazione della raccolta assente nel `.md` con `--da-file` e `--agente` ignorato; esito "errore" contato nel
  riepilogo; percorsi non testati e `NaN` in `secondi`; errore senza chiavi → "None: None"; colonna Filtri con gli
  spazi grezzi.
- **Incidente**: uno script in heredoc con `newline="\\n"` ha svuotato `test_query_reali.py`; ripristinato subito da
  git (`3010ce1`), nessuna perdita (è l'errore già annotato in `CLAUDE.local.md`).
- **Integrazione del branch**: proposto il push di `retrieval/indicizzazione`; Diego non ha ancora risposto.
  Qdrant e LM Studio (`bge-m3`) lasciati accesi per domenica.

## Trentunesima sessione (2026-12-12): novità del gruppo, scadenza anticipata, design della misura delle query reali

- **Repo** (`git fetch`): PR #3–#6 ancora senza revisioni; `main` a `930b065`. **Gabriele** ha aperto la **PR #7**
  (`app/mock-interfaccia`, 12/12 13:14, nessun revisore): interfaccia, back-end, agente finto e Compose con
  healthcheck; contiene anche il contenuto della nostra #6 (se la #7 viene unita, la #6 è doppia). **Federica**
  l'11/12 ha pushato `agent/seed-registro` → `agent/server-mcp` → `agent/docker-casi-prova` (a pila, nessuna PR):
  registro, server MCP, agente LangGraph, Dockerfile, 7 casi di prova; e `docs/contratto-agente-strumenti`
  (contratto: solo §2 registro e §3 `/chat`, §1 invariata; anche `.env.example`).
- **Cosa tocca a noi nel codice di Federica**: `mcp_server` importa `retrieval.search.cerca_normativa(query,
  titolo=, allegato=, k=)` e la avvolge in un try/except; il Dockerfile installa `retrieval/requirements.txt` se
  c'è (nota "Per Federica" risolta) e fissa `qdrant-client==1.20.1`; l'agente costruisce `fonti` togliendo
  `"D.Lgs. 81/2008, "` da `fonte` (compatibile con i formati della PR #4), tronca i passaggi a 1.200 caratteri,
  misura 14–32 s per chiamata al modello, scadenza 150 s. `agent/citazioni.py` legge "comma 3.1" come "3" (falso
  "non verificato" per artt. 18 e 99). La risposta di `/chat` riporta gli `argomenti` di ogni strumento: la query
  vera si vede senza toccare codice.
- **Email** (incollate da Diego; Claude in Chrome non si collega: elenco dei browser vuoto anche dopo `/chrome`):
  notifica della PR #7; **Federica (11/12)**: progetto da finire **lunedì 14/12**, **integrazione domenica 13/12**
  (le serve il retrieval funzionante), chiede di guardare il contratto, le librerie del retrieval, un try/except
  generale (già c'è, `search.py:282`), se la domanda "Quali obblighi ha il datore di lavoro sulla formazione dei
  lavoratori?" (art. 37) funziona (caso vicino D05: forma agente al 1°, utente al 5°; frase esatta non misurata);
  PR #3 rivista "entro sabato" (non ancora).
- **Domanda di Diego**: come essere sicuri che la query arrivi riformulata (e "con i commi giusti")? Risposta: i
  commi non vanno nella query (li trova il retrieval); oggi niente garantisce la riformulazione (prompt e
  descrizione del parametro non la chiedono); senza riformulazione la base mette l'atteso nei primi 5 in 8 casi
  utente su 12, il reranker in 10 (recupera D04-u e D07-u; D06-u e D09-u persi da entrambi). Rimedi: istruire il
  modello (descrizione di `query` + una frase nel prompt, file di Federica), reranker come piano B; scartati
  riformulazione dentro il retrieval (+14–32 s) e ricerca ibrida (tempo). **Decisione**: si misura con le query
  vere prima di decidere sul reranker.
- **Fatto**: testo per Federica (risposta all'email + proposta sulla query, esempio "segnaletica" scelto fuori dai
  casi per non falsare la misura), **da mandare Diego** (Claude non ha accesso alla posta). Design e piano della
  misura delle query reali (`2026-12-12-query-reali-design.md`, `-piano.md`): approccio A approvato da Diego, piano
  **da approvare**, nessun codice scritto.
- Suite **311 passed, 5 skipped** (codice invariato).

## Trentesima sessione (2026-12-11): fase 4 del compito 8, misure `base` e `reranker`

- **Repo**: nessuna novità. PR #3–#6 aperte, 0 revisioni (l'unico commento, sulla #3, è dell'8/12); `main` a
  `930b065`; branch di Federica (`6fa0900`) e Gabriele (`671d555`) fermi. `docs/Lezioni_7-8_RAG_teoria.md` (appunti
  di Diego, non versionato) lasciato stare.
- **LM Studio e i reranker**: Diego ha caricato in LM Studio `text-embedding-bge-reranker-v2-m3` e poi
  `Qwen3-Reranker-0.6B`. Verificato di nuovo: LM Studio carica il primo come **embedding** (vettore di 1.024
  numeri, non un voto) e Qwen3 come **llm** (chat); `POST /v1/rerank` risponde ancora "Unexpected endpoint or
  method" (con HTTP 200 e l'errore nel corpo). Qwen3-Reranker darebbe il voto come probabilità di "yes" (servono
  chat con il suo prompt e logprobs): scartato, compito nuovo e modello diverso da quello del design. Il reranker
  lo esegue `llama-server` (avviato da Claude con il comando del README, `{"status":"ok"}` dopo 1 s; prova a tre
  frasi sui DPI: regola +4,39, definizione −4,05, calcio −11,03, 0,27 s), fermato a fine sessione.
- **Misure** (commit `c07f7ec`, tutto su `127.0.0.1`, a pochi minuti di distanza; in LM Studio caricati `bge-m3` e
  Qwen3): `risultati/2026-12-11-base.md` e `2026-12-11-reranker.md`.
  - `base` di oggi = quella del 10/12 per posizioni e punteggi; tempi da 2.699 a **672 ms** (IPv4).
  - utente: al 1° 4→5, primi 5 8→**10**, MRR 0,448→**0,600**; agente: al 1° 7→8, primi 5 10→11, MRR
    0,688→0,753 (sotto il rumore di 0,08).
  - Migliorano D03-a 17→3 (al 1° resta `art74_c1`, la definizione), D07-u 37→2, D04-u 15→5, D05-u 5→2, D10-u
    4→2, D07-a 5→2, D11-u/D12-u/D12-a al 1°; D03-u al 1° ora con `art75_c1`. Peggiorano D04-a 2→5 (1°
    `art73_c1_a`) e D08-u 1→2 (1° `art196_c1`), entrambi con un 1° pertinente. D07: 1° `art39_c6` ("può nominare
    più medici competenti"). D06 e D09-u assenti come previsto; D06-u ora ha al 1° `allXXI_p13` ("aggiornamento
    ogni cinque anni, 8 ore", lavori in quota).
  - Voti: fuori tema tutti **0,00**; non coperti 0,15, 0,16, 0,54 (N02 con `art237_c1_p1`, "vietato fumare" nelle
    aree con cancerogeni: primo risultato migliore di `allIV_p37`); coperti agente min 0,35 (D09-a); coperti utente
    min **0,02**, con voti bassissimi anche con l'atteso al 1° (D11-u 0,04, D05-u 0,05, D12-u 0,10): nessuna
    soglia sui voti separa.
  - Tempi reranker: medio **9,8 s**, massimo 15,3 s (stima ~9 s; Qwen3 caricato sulla stessa scheda grafica).
- **Raccomandazione di Claude** (non ancora decisa): reranker **spento per l'agente** (esperimento documentato:
  guadagno vero solo nella forma utente, ~15 volte il tempo, lavoro con Federica e Gabriele a 5 giorni dalla
  consegna) e soglia **0,35 definitiva** sul coseno. Cambierebbe idea se l'agente passasse le domande dell'utente
  senza riformularle. **Decisione rimandata da Diego** alla prossima sessione.
- Suite **311 passed, 5 skipped** (codice invariato).

## Ventinovesima sessione (2026-12-11): Task 3 e 4 della fase 3, revisione finale, fase 3 chiusa

- **Repo**: nessuna novità. PR #3–#6 aperte, 0 revisioni e nessun commento nuovo; `main` a `930b065`; branch di
  Federica e Gabriele fermi. File non versionato nuovo, non nostro: `docs/Lezioni_7-8_RAG_teoria.md` (10/12,
  appunti di Diego), lasciato stare.
- **Task 3** (`1476291`): in `valuta.py` `ricerca_reranker` (stessi 50 candidati di `base`, `search._riordina` su
  tutti, senza soglia), `RICERCHE` con `base` e `reranker`, `PUNTEGGI` (riga `punteggio` nell'intestazione:
  "coseno" / "voto del reranker (sigmoide)"), `controlla_servizi(etichetta)` (con `reranker` pretende
  `RERANK_BASE_URL` e la scrive in `rerank_base_url`; con `base` non la legge), `tabella_markdown(...,
  voti_reranker)` (sezione "Soglia attuale (0.35, sul coseno)" che rimanda alla misura `base` dello stesso giorno al
  posto del conteggio). 7 test nuovi; rotture apposta di `tipo_di_punteggio` e `base_non_legge_il_reranker`.
- **Task 4** (`77396f8`): fixture `reranker_vero` con `_RERANK_ORIGINALE` separato; test vero "comma sulla
  formazione contro carbonara" (voti 0,93 contro 0,000016; con l'assert invertito fallisce); suite con
  `RERANK_BASE_URL` impostata **308 passed, 4 skipped** (i test di oggi non accendono il reranker); README: sezione
  "Reranker (esperimento)", riga `RERANK_BASE_URL`, stato del compito 8 (fasi 2 e 3 spuntate).
- **Prova a mano** (Qdrant, LM Studio, `llama-server`, `127.0.0.1`), domanda "formazione per attrezzature di lavoro
  che richiedono conoscenze particolari", `k=5`: **spento** 0,61 s → art37_c4_c 0,70, art73_c4-bis 0,69, art73_c4
  0,68, art116_c3_a 0,65, art116_c3_b 0,64; **acceso** 9,16 s → art73_c4-bis 0,99, art73_c4 0,99, art71_c7_a 0,96,
  art71_c7_b 0,85, **art73_c5** 0,77 (prima assente). `llama-server` chiuso → `SERVIZIO_NON_DISPONIBILE`
  "Reranker non raggiungibile (http://127.0.0.1:8081/v1/rerank) …" in 2,9 s. Una sola domanda: il giudizio è della
  fase 4.
- **Revisione finale** (revisore separato in sola lettura, `8a2a758..77396f8` senza `retrieval/docs`): nessun
  critico, nessun importante, "pronto". 4 minori; **Diego ha scelto di correggere 1, 3, 4**: `7a5d86a` (`zip(...,
  strict=True)` in `_riordina`), `9a99217` (`PUNTEGGI[etichetta]` letto subito in `main` + test che `PUNTEGGI` e
  `RICERCHE` abbiano le stesse etichette), `82a9d14` (test `valuta.CANDIDATI == search.CANDIDATI_RERANK` e
  commento). Ognuno con test visto fallire. Il 2 (voto intero enorme → `OverflowError` → messaggio generico) resta
  rimandato. Suite **311 passed, 5 skipped**. Cartella del piano cancellata.
- **Ruling** (dal ledger): Task 3, dati del test di `ricerca_reranker` cambiati (nel piano "a" era primo per coseno
  con coseno 0,10); Task 3, `valuta.ricerca_reranker` invece dell'import diretto (rosso test per test); Task 4,
  README prima della prova a mano (si aspettava Docker); Task 4, in `reranker_vero` una variabile di soli spazi
  conta come mancante. Punti lasciati dal revisore e tenuti così: `punteggio` = voto a reranker acceso (design §9),
  tempo massimo ~75 s, nessun ripiego, percorsi di Diego nel README, `reranker_vero` non intercetta `InvalidURL`
  (come `ambiente_vero`), test "spento" utile solo con la variabile, 200 caratteri del corpo HTTP nel messaggio,
  riga `punteggio` nel file `base`.
- **Docker**: `docker compose` fallisce con `dockerDesktopLinuxEngine` se l'app Docker Desktop non è aperta;
  Qdrant ha ritrovato la collezione (2.322 punti).
- **Domande di Diego**: a che punto è il progetto (la parte tecnica finisce con la fase 4; il rischio è
  l'integrazione: niente del lavoro vero è su `main`, l'agente di Federica è ancora lo scheletro); perché serve la
  revisione (GitHub non blocca: repo privato senza protezione; lo chiedono le regole 3 e 4 di
  `docs/workflow-git.md`). **Decisione di Diego**: niente solleciti per ora, prima finire la nostra parte.
- **Nota**: per spostare `PUNTEGGI[etichetta]` Claude ha usato uno script Python in un heredoc (contro la regola di
  `CLAUDE.local.md`); risultato controllato con il diff.
- **Restano**: fase 4, messaggio per Federica, PR in coda.

## Ventottesima sessione (2026-12-11): Task 2 della fase 3, HANDOFF diviso

- **Repo**: nessuna novità. PR #3–#6 aperte, nessuna revisione né commento nuovo; `main` a `930b065`.
- **Task 2 fatto** (`cb4e5aa`): in `retrieval/search.py` `CANDIDATI_RERANK = 50`, nuova `_riordina(query,
  risultati)` (nuova lista dal voto più alto, `punteggio` = voto a 2 decimali, ordine sul voto non arrotondato,
  parità → ordine del coseno, nessun taglio a `k`), passo 6 in `_cerca_normativa`: `rerank.reranker_attivo()` letto
  **una volta** prima della ricerca (decide sia i candidati sia il riordino), riordino solo di `sopra_soglia`, poi
  `[:k]`; `ErroreRerank`/`ErroreConfigurazione` → `SERVIZIO_NON_DISPONIBILE`, nessun ripiego. Import `from retrieval
  import rerank`. 9 test nuovi in `test_search.py` (reranker finto e spia su `_cerca`); al Passo 2 5 rossi e 4 verdi
  come da piano. Suite **300 passed, 4 skipped**.
- **Rotture apposta** dei 4 test già verdi: (a) sempre 50 candidati → `spento_non_chiamato` (e il vecchio
  `test_k_limita`); (b) riordino prima della soglia → `riceve_solo_i_candidati_sopra_soglia` per il motivo giusto;
  `nessun_candidato_sopra_soglia` falliva per il `KeyError` del finto, rifatta con il finto tollerante
  (`voti.get`, solo durante la rottura) → fallisce per il motivo giusto (5 risultati invece di
  `NESSUN_RISULTATO`); (c) `_riordina` con solo `id` e `punteggio` → `risultato_con_i_campi_del_contratto`. Diff di
  `search.py` identico al riferimento dopo ogni ripristino. Nota nel ledger, nessun `Ruling:`.
- **HANDOFF diviso** (`2a8a078`, proposta di Claude su domanda di Diego): `HANDOFF.md` corto (170 righe invece di
  1.070: solo ciò che serve per ripartire), questo archivio `sessioni.md` (sessioni 11–27 e fotografia dello stato
  prima della divisione), `domande-verifica.md` (vecchio punto 6). Uno script ha controllato che ogni riga del
  vecchio file stia in uno dei tre nuovi (mancano solo intestazione, vecchio prompt e introduzione del punto 6,
  riscritti). Aggiornate anche le skill personali `/riprendi` e `/chiudi-sessione` e `CLAUDE.local.md`.
- **Restano**: Task 3 e 4 del piano, revisione finale, fase 4.

## Ventisettesima sessione (2026-12-11): design della fase 3 approvato, piano, Task 1

- **Repo**: Federica ferma; PR #3–#6 aperte, 0 revisioni, nessun commento nuovo; `main` a `930b065`. **Gabriele** il
  2026-12-10 ha fatto due commit su `origin/app/mock-interfaccia` (`a7e2008` allinea il ramo a `main`, `671d555`
  integra il nostro `55a4e5a` della PR #6): usa già le nostre modifiche al Compose, motivo in più per chiedergli di
  approvare la #6.
- **Design della fase 3 approvato** da Diego e versionato: `a94ed81` (stato "approvato").
- **Piano** `retrieval/docs/2026-12-11-reranker-piano.md` (`8a2a758`), approvato da Diego. 4 Task: 1 `rerank.py` +
  reranker spento nei test; 2 riordino in `cerca_normativa`; 3 etichetta `reranker` in `valuta.py`; 4 test sul
  sistema vero (serve `llama-server` acceso), prova a mano e README. Scelta di Claude dichiarata nel piano:
  `_RERANK_ORIGINALE` separato da `_AMBIENTE_ORIGINALE` (altrimenti i 4 test veri di oggi salterebbero a reranker
  spento e userebbero il reranker a reranker acceso). Verificato: `httpx` 0.29 rifiuta `float("inf")` in `json=`
  (il test del voto infinito usa un corpo grezzo con `Infinity`).
- **Task 1 fatto** (`f9342dd`, ledger `.superpowers/sdd/2026-12-11-reranker-piano/progress.md`): `retrieval/rerank.py`
  (`reranker_attivo`, `riordina`, `ErroreRerank`, `TIMEOUT_RERANK` 60 s, sigmoide in due forme, controlli su indici
  e voti), 25 test in `test_rerank.py`, `RERANK_BASE_URL` in `_VARIABILI_RETRIEVAL` di `conftest.py`. Rotture apposta:
  sigmoide in una forma sola → `OverflowError` colto; senza controllo sul tipo degli indici → `indice_booleano` colto;
  con `RERANK_BASE_URL` impostata e senza `conftest.py` → `test_reranker_spento_in_ogni_test` rosso. In
  `reranker_attivo` `except ErroreConfigurazione` (non `Exception`). Nessun `Ruling:` nel ledger.
- Suite: **291 passed, 4 skipped**.
- **Restano**: Task 2, 3, 4 (pausa a fine di ognuno), poi revisione finale (revisore separato in sola lettura) e
  fase 4.

## Ventiseiesima sessione (2026-12-11): design della fase 3 (reranker) scritto e rivisto

- **Repo**: nessuna novità (`main` a `930b065`; Federica e Gabriele fermi; PR #3–#6 aperte, 0 revisioni, nessun
  commento nuovo). Nessun commit di codice in questa sessione.
- **Chiarimenti con Diego** (ha chiesto di capire bene il flusso): `k` lo sceglie l'agente (contratto, 1..20,
  predefinito 5) ed è quanti passaggi riceve il modello; i **candidati** sono fissi nel codice e li vede solo il
  reranker (lezione 8: "candidati per query" li decide la configurazione del server). Riordinare solo i `k` del
  top-k cambierebbe solo l'ordine, non l'insieme.
- **Decisioni di Diego**: "se ci mette un po' a dare la risposta a me non interessa" → **50 candidati** (non 20),
  tutti riordinati, al modello i primi `k`; **punto 6 come proposto** (`SERVIZIO_NON_DISPONIBILE`, niente ripiego
  silenzioso, anche se la slide 14 della lezione 8 ripiega sull'ordine vettoriale); scartati candidati
  proporzionali a `k` e commi vicini (espansione del contesto: idea per dopo la consegna).
- **Design scritto**: `retrieval/docs/2026-12-11-reranker-design.md` (datato 11 e non 10 come diceva il prompt).
  Riassunto: `retrieval/rerank.py` (`reranker_attivo`, `riordina` → voti 0..1 nell'ordine dei testi, sigmoide
  senza overflow, `top_n` esplicito, indici controllati, `TIMEOUT_RERANK` 60 s, `ErroreRerank`); in `search.py`
  `CANDIDATI_RERANK = 50`, `_cerca` invariata, nuova `_riordina` (usata anche da `valuta.py`), soglia 0,35 sul
  coseno **prima** del riordino, `punteggio` = voto a 2 decimali; `valuta.py` etichetta `reranker` (50 candidati
  senza soglia, tutti riordinati), riga `punteggio` nell'intestazione, sezione della soglia sostituita;
  `RERANK_BASE_URL` solo nel README (non `.env.example`, non Compose).
- **Revisore separato (sola lettura)**: nessuna contraddizione con il codice. Accolti nel design come scelte di
  Claude: `RERANK_BASE_URL` in `conftest.py` (`_VARIABILI_RETRIEVAL` e `_AMBIENTE_ORIGINALE`, altrimenti i test
  accendono il reranker quando Diego ha la variabile impostata); avviso che con il reranker un `punteggio` può
  stare sotto la soglia (soglia sul coseno, numero mostrato = voto); voti a 2 decimali anche nella misura (una
  separazione solo al terzo decimale non è una soglia usabile); niente modello del reranker nell'intestazione.
- Suite: **266 passed, 4 skipped** (invariata).
- **Restano**: Diego legge e approva (o corregge) il design → commit del design → superpowers:writing-plans →
  executing-plans con pausa a fine Task, TDD → fase 4.

## Venticinquesima sessione (2026-12-10): minori della fase 1, fase 2 (reranker) chiusa, proposta della fase 3

- **Repo**: nessuna novità (`main` a `930b065`; Federica e Gabriele fermi; PR #3–#6 aperte, 0 revisioni, nessun
  commento nuovo).
- **Minori 3, 4, 7, 8 della fase 1** (`47dd001`, TDD, ogni test visto fallire): 3 `str(e) or type(e).__name__`; 4
  errore nel riscaldamento → "(riscaldamento)" (il vecchio test fotografava il difetto: sostituito da due test,
  riscaldamento e caso D01-a); 7 colonna **"Atteso trovato"** (`Misura.trovato`, id vero, obbligatorio); 8 commit con
  **`-modificato`** se `git status --porcelain` trova modifiche in `:(top)retrieval` esclusi
  `retrieval/valutazione/risultati` e `retrieval/docs` (test su una **repo git vera** in `tmp_path`; rotture apposta:
  senza `:(top)` e senza esclusioni, entrambe prese). Design §6.2/§7 e README aggiornati. Minore 9 resta rimandato.
- **Decisioni di Diego**: correggere 3, 4, 7, 8; **messaggio per Federica rimandato** ("più avanti", per esempio dopo
  la fase 4: l'avviso sull'Allegato XXI potrebbe cambiare); reranker = **esperimento misurato** (solo sul suo
  computer, acceso da una variabile d'ambiente; niente Compose né immagine di Federica); prova Vulkan sì.
- **Fase 2 chiusa** (`82c74ae`, esito nel design §10): Diego ha scaricato da LM Studio
  `gpustack/bge-reranker-v2-m3-GGUF` (Q8_0); LM Studio lo cataloga come **embedding**
  (`text-embedding-bge-reranker-v2-m3`), rifiuta `/v1/rerank`, `/api/v0/rerank`, `/rerank`, `/v1/reranking` e da
  `/v1/embeddings` dà 1.024 numeri anche con la coppia (manca lo strato del voto). Richieste aperte su GitHub (lms#167,
  #521, bug-tracker#470, docs#162). **`llama-server`** (llama.cpp `b12977` = release stabile `v1.1.1`, zip con SHA-256
  controllata) con `--reranking` e lo stesso GGUF risponde a `POST /v1/rerank` (`results`: `index`,
  `relevance_score` grezzo, anche negativo → sigmoide per lo 0..1). Tempi: processore 20 candidati ~7,5 s, 50 ~20 s;
  **Vulkan** (Iris Xe) 20 ~3,3 s, 50 ~7,2 s, voti uguali al processore entro ~0,05.
- **Build Vulkan** copiata in **`C:\Users\diegorosiglioni\llama.cpp\b12977-vulkan\`** (fuori dalla repo). Avvio:
  `llama-server.exe -m C:\Users\diegorosiglioni\.lmstudio\models\gpustack\bge-reranker-v2-m3-GGUF\bge-reranker-v2-m3-Q8_0.gguf
  --reranking --host 127.0.0.1 --port 8081 -c 8192 -np 1 -b 4096 -ub 4096 -ngl 99` (pronto in ~2 s). Server spento a
  fine sessione. In LM Studio il reranker è ancora caricato (inutile: Diego può toglierlo dalla memoria).
- **Fase 3: design proposto in chat, NON ancora approvato** (Diego ha chiuso la sessione prima di rispondere):
  1. modulo nuovo `retrieval/rerank.py` (gemello di `embedding.py`): `riordina(domanda, testi)` → voti 0..1
     (sigmoide nel codice, regola 4), HTTP con `httpx` a `{RERANK_BASE_URL}/rerank`, `ErroreRerank`; nessuna
     libreria nuova;
  2. variabile **`RERANK_BASE_URL`** (Diego: `http://127.0.0.1:8081/v1`); vuota/assente = nessun riordino;
  3. **20 candidati sempre** (= `K_MASSIMO` del contratto, ~3,3 s con Vulkan; scartati 50, troppo lento, e "4×k"):
     20 da Qdrant → riordino → primi `k`;
  4. **soglia di oggi** (0,35 sul coseno) applicata **prima** del riordino (`NESSUN_RISULTATO` come oggi); una
     soglia sui voti del reranker si decide nella fase 4 con i numeri;
  5. `punteggio` restituito = voto del reranker (ordine "dal più alto" del contratto); se un giorno restasse
     acceso, descrizione del campo da concordare con Federica;
  6. reranker che non risponde → **`SERVIZIO_NON_DISPONIBILE`** (scartato il ripiego silenzioso: nasconderebbe il
     guasto e falserebbe la fase 4);
  7. valutazione: etichetta **`reranker`** = 50 candidati, primi 20 riordinati, altri 30 in coda (posizioni
     confrontabili fino al 50°); `base` resta chiamabile; nella tabella non mescolare coseno e voti (la riga della
     soglia attuale va gestita).
  Alternativa scartata: riordino solo in `valuta.py` (misurerebbe qualcosa che l'agente non può usare).
- Suite: **266 passed, 4 skipped**.
- **Restano**: approvazione del design della fase 3 → scriverlo in `retrieval/docs/2026-12-10-reranker-design.md`,
  revisore separato, piano, esecuzione; fase 4 (misura `reranker` + `base` rilanciata lo stesso giorno, stesso
  indirizzo `127.0.0.1`; scelta di Diego); messaggio per Federica dopo la fase 4.

## Ventiquattresima sessione (2026-12-10): fase 1 del compito 8 chiusa, causa dei 2,7 s

- **Repo**: nessuna novità (`main` a `930b065`; Federica e Gabriele fermi; PR #3–#6 aperte, 0 revisioni, nessun
  commento nuovo).
- **Task 4** (`4cce648`): commento `retrieval/docs/valutazione-ricerca.md` (numeri, casi notevoli, attesi cambiati,
  spazio per un reranker, tempi, limiti), file della misura `risultati/2026-12-10-base.md` **versionato**, README
  (struttura con `valutazione/`, "Query per la valutazione" con il comando e D06 tra le coperte, stato).
  - **Decisioni di Diego**: soglia **0,35 resta**, provvisoria fino alla fase 4 (scartate 0,42: 2 centesimi di
    margine su D05-u; 0,40: scarta 2 fuori tema su 4); attesi di D07 e D09 **invariati** (aggiungerli ora sarebbe
    un ritocco guardando i risultati, regola 1); `127.0.0.1` nel README **dopo** il Task 4, commit a parte.
  - **Scoperte**: D07-u ha al 1° `art2_c1_h` (la definizione: "è nominato dallo stesso [datore di lavoro]"), che
    risponde ma non è atteso; D09-u ha al 1° `allIV_p37` (aspirazione dei fumi, risposta parziale); N02 resta non
    coperta (il decreto vieta di fumare solo in zone particolari, artt. 238, 257, 273); D06: `art73_c5` oltre il
    50° in entrambe le forme, al 1° l'**Allegato XXI** (28 ore, ma è il corso per i **lavori in quota**): rischio
    che l'agente lo citi per il carrello.
- **I 2,7 s per ricerca: causa trovata** (systematic-debugging, misura passo per passo): LM Studio ascolta solo su
  `127.0.0.1`; su Windows `localhost` prova prima `::1`, la connessione è rifiutata e Windows rinuncia dopo
  **2,04 s** (`curl http://[::1]:1234`). Embedding ~2.400 ms con `localhost`, ~360 ms con `127.0.0.1`; creazione
  del client Qdrant ~210 ms; Qdrant ~50 ms. Ricerca vera **~0,65 s**. Nei container non succede
  (`host.docker.internal` è IPv4). Nessun bug nel codice.
- **Revisione finale della fase 1** (revisore separato, sola lettura, pacchetto limitato ai file del piano): 0
  Critici, 2 Importanti, 7 minori; numeri del commento tutti verificati. Correzioni `6122c89`: §4 del commento con
  gli attesi cambiati **dal design al piano** (D03 `art74`→`art75`, D08 + `art192`, fatti in `d954acd` prima della
  misura; motivo ricostruito, non annotato allora: il 1° di D03-a è proprio `art74_c1`); intestazione dei risultati
  con `embedding_base_url` e `qdrant_url` (`test_controlla_servizi_registra_gli_indirizzi`, visto fallire); minori
  5, 6, 7 **rivalutati a Importanti** (frasi false o non verificabili nel commento) e corretti. Minori rimandati:
  vedi "Minori rimandati dalla revisione finale della valutazione (fase 1)". Cartella del piano **cancellata**.
- **`127.0.0.1`** (`68a5bc5`): comandi del README ("Prova sul sistema vero", con la spiegazione) e commento di
  `test_sistema_vero.py`; i 4 test sul sistema vero passano con i nuovi indirizzi (~0,6 s per ricerca).
- Suite: **259 passed, 4 skipped**.
- **Restano**: decidere i minori rimandati; messaggio per Federica (forme agente che funzionano, avviso
  sull'Allegato XXI: §3.1–3.2 del commento; solo con l'ok di Diego); **fase 2** (reranker in LM Studio, design §10).
  Consigli del revisore per la fase 4: rilanciare `--etichetta base` lo stesso giorno della misura `reranker` (tempi
  confrontabili); punteggi del reranker arrotondati a 2 decimali come `_cerca`.

## Ventitreesima sessione (2026-12-10): metadati chiusi, valutazione Task 2–3 e misura vera

- **Repo**: nessuna novità (`main` a `930b065`; Federica e Gabriele fermi; PR #3–#6 aperte, 0 revisioni, nessun
  commento nuovo).
- **Piano dei metadati: chiuso** (cartella del piano cancellata).
  - **Task 4** `f78b3ce`: `search._controlla_modello` (dopo `collection_exists`, **prima** dell'embedding):
    collezione senza modello → "non indica il modello... eseguire di nuovo l'ingestion"; modello diverso → messaggio
    con i due nomi. Ruling: funzione separata; commento di `test_collezione_incompatibile` riscritto (ora il caso
    che resta è "LM Studio ha caricato un altro modello ma il nome è giusto").
  - **Task 5** `d5ea125` sul branch **`docs/contratto-versione`** (da `origin/main`, **locale, non pushato**):
    campo `versione` nell'esempio e nella tabella della sezione 1. **Conflitto di una riga con la PR #4** (la #4
    cambia la riga di `url`, `versione` va subito sotto): si risolve tenendo entrambe. Da decidere con Diego: PR da
    `main` (proposta) o a pila sulla #4.
  - **Task 6** `f8aff38`: README (`retrieval/`, `data/raw/`) + **prova sul sistema vero** (Qdrant 1.20.3, LM Studio
    bge-m3): collezione vecchia senza metadati → ricerca con "non indica il modello"; ingestion la rifà **da sola**
    (2.322 punti, 8 min 20 s); rilancio `già completa` in 0,4 s; `curl` mostra i metadati; `EMBEDDING_MODEL=altro` →
    `SERVIZIO_NON_DISPONIBILE` con i due nomi; suite con variabili vere **242 passed**.
  - **Revisione finale** (revisore separato, sola lettura): nessun Critico/Importante, 5 minori. Rivalutato il
    **minore 1** a Importante per effetto (un Qdrant vecchio ignora i metadati: ogni avvio rifà 9 min di embedding e
    ogni ricerca dice "rifare l'ingestion"). Correzioni `6c2c958`: `index.ErroreMetadati`, controllo in
    `_crea_collezione` al **primo lotto**, `Errore: Qdrant non ha conservato i metadati...` in `main`; minore 4
    (richiesto da Diego): `test_collezione_senza_modello` controlla "non indica il modello". Entrambi verificati
    rompendo apposta. **240 passed, 4 skipped**. Minori rimandati 2, 3, 5: vedi "Minori rimandati dalla revisione
    finale dei metadati".
- **Fase 1 del compito 8** (ledger `.superpowers/sdd/2026-12-10-valutazione-ricerca-piano/progress.md`):
  - **Task 2** `90778ce`: `valutazione/valuta.py`, funzioni pure (`e_atteso`, `posizione`, `Misura`, `misura_caso`,
    `RiepilogoForma`, `riepilogo_forma`, `tabella_markdown`), ricerca e orologio come parametri. Ruling: formato
    della tabella (colonne, "—" per i non coperti, MRR a 3 decimali), un test diviso in due, uno in più.
  - **Task 3** `8a5ec82`: `ricerca_base` (`search._cerca` con 50 candidati), `RICERCHE`, `controlla_servizi`,
    `main` (`--etichetta`, file mai sovrascritto, anche con `open(..., "x")`, riscaldamento, errore della ricerca →
    "Errore durante la ricerca (caso ...)"). Ruling: `collezione_completa` riceve anche i **metadati** (il piano era
    precedente); `versione` nell'intestazione; 2 test in più (errore della ricerca, Qdrant spento).
  - **Task 4, Passo 1 fatto**: misura vera in **`retrieval/valutazione/risultati/2026-12-10-base.md`** (**non
    versionato**: va nel commit del Passo 6; **non rilanciare**, il file esiste). Numeri:

    | Forma | al 1° | primi 5 | primi 20 | primi 50 | MRR | soglia che separa |
    |---|---|---|---|---|---|---|
    | utente (12) | 4 | 8 | 9 | 10 | 0,448 | nessuna (coperti min 0,44, estranei max 0,58) |
    | agente (12) | 7 | 10 | 11 | 11 | 0,688 | tra 0,58 e 0,60 |

    0,35 scarta solo 1 fuori tema. D04-u (carrello, utente): atteso al **15°** (plausibile, come §7.1); D04-a al 2°.
    **Anomalia**: 2,7 s per ricerca (medio 2.699 ms, max 2.768): ipotesi da verificare, `localhost` su Windows che
    prova prima IPv6 (vedi README, 10–20 s di salto con un servizio spento); provare con `127.0.0.1`.
- **Incidenti**: (1) uno script con `newline="\\n"` scritto dentro un heredoc letterale ha **svuotato**
  `test_valutazione.py` (`open("w")` tronca prima di validare `newline`): ricostruito da `90778ce` + test nuovi,
  nessuna perdita. Per modificare file: **Edit**, non script. (2) Git Bash mostra "�" per le lettere accentate
  nei messaggi: il file è UTF-8 giusto, è la console.
- **Restano** (Task 4): Passo 2 commento `retrieval/docs/valutazione-ricerca.md`; Passo 3 **proposta della soglia
  a Diego** (decide lui); Passo 4 README; Passi 5–6 suite e commit; poi revisione finale del piano della fase 1.

## Ventiduesima sessione (2026-12-10): piano dei metadati, Task 1–3

- **Repo**: nessuna novità (`main` a `930b065`; Federica e Gabriele fermi; PR #3–#6 aperte, 0 revisioni, nessun
  commento nuovo). La #3 non è unita: punto 8 e PR di `chunk.py` ancora in attesa.
- Piano `retrieval/docs/2026-12-10-metadati-versione-modello-piano.md` eseguito con `superpowers:executing-plans`,
  pausa a fine Task. **Ledger**: `.superpowers/sdd/2026-12-10-metadati-versione-modello-piano/progress.md`
  (Task 1–3 `complete`, con i Ruling): **ripartire dal Task 4**.
  - **Task 1** `4388c21`: `Decreto.versione` letta da `act/meta/identification/FRBRExpression/FRBRdate`
    (`_leggi_versione`; `ValueError` se manca o non valida); `parse` stampa `Versione del testo: 2026-04-07`.
    Scoperte: c'è anche un `FRBRdate` sotto `FRBRWork` (`2008-04-09`, decreto originale); **tutti** i 56
    `FRBRExpression` hanno `2026-04-07` (il test sul file vero non distingue l'allegato sbagliato: protegge il
    percorso esplicito). 228 passed.
  - **Task 2** `0495c7e`: `Frammento.versione: str | None = None` (ultimo campo), messa da `crea_frammenti` con
    `replace`; `finti.frammento` con `versione`; `CAMPI` e `test_campi_come_il_contratto` con `"versione"`.
    230 passed.
  - **Task 3** `b2c641b`: `embedding.METADATO_MODELLO`, `index.METADATO_VERSIONE`, `metadati_collezione`,
    `collezione_completa(..., metadati)` (punti **e** metadati), `indicizza(..., *, metadati)`, `main` stampa
    `Modello: ... Versione del testo: ...`; `conftest._decreto_vero()`; `requirements.txt` `qdrant-client>=1.16`;
    `finti.METADATI_FINTI`; `servizi_finti` imposta `EMBEDDING_MODEL=modello-finto`. Test nuovi verificati anche
    **rompendo apposta** il codice (4 failed). **235 passed, 4 skipped**.
- **Ruling** (tutti a costo nullo, nel ledger): nome del test che fallisce per `CAMPI` sbagliato nel piano;
  `test_campi_come_il_contratto` aggiornato; `test_main_qdrant_non_disponibile` usa `DECRETO_VUOTO` (main legge
  `decreto.versione`); commento di `test_ricrea_forzata` ("cambio di chunking", non "di modello").
- Incidente evitato: uno script Python con `write_text` su Windows aveva messo CRLF in `parse.py`; rimesso LF
  prima del commit. **Scrivere i file con `open(..., newline="\n")`**.
- Restano: **Task 4** (controllo del modello in `search.py`), **Task 5** (contratto su `docs/contratto-versione`,
  niente push), **Task 6** (README + prova sul sistema vero con Diego: Docker + LM Studio), poi revisione finale
  del piano (revisore separato in sola lettura) e cancellazione della cartella del piano.
- **Skill personali per cambiare chat** (richiesta di Diego): `/chiudi-sessione` (aggiorna HANDOFF e
  `CLAUDE.local.md`, commit dell'handoff senza push, mostra il prompt) e `/riprendi` (esegue il "Prompt per
  ripartire" qui sotto). In `.claude/skills/`, **escluse da Git** con `.git/info/exclude` (solo sul PC di Diego).

## Ventunesima sessione (2026-12-10): confronto con le slide e metadati (versione, modello)

- **Task 1 del piano della fase 1** (compito 8) risulta **fatto**: `cb2ae58` (31 casi in `retrieval/valutazione/casi.py`,
  attesi verificati sul testo, `test_valutazione_casi.py`). Suite: **224 passed, 4 skipped**. Prossimo: Task 2.
- **Confronto con le slide** del corso (`docs/Lezioni_7-8_RAG_teoria.md`, non versionato). Lezione 7 quasi tutta coperta; della lezione 8 c'è il contratto del
  tool, mancano la parte di Federica (agente, MCP, controllo delle citazioni nell'host) e il RAG avanzato (non
  richiesto dalla traccia). Spunti emersi, **non decisi** (da riprendere solo se resta tempo): `k` massimo 10
  invece di 20 (budget di contesto: 20 × 1.500 caratteri ≈ 30.000 per chiamata); descrizione del tool che dica
  cosa significa `NESSUN_RISULTATO`; nel README tra i limiti noti "niente overlap" e "una sola strategia di
  chunking provata"; da segnalare a Federica: controllo delle citazioni nell'host, resource MCP con
  `TITOLI_VALIDI`/`ALLEGATI_VALIDI`; a Gabriele: `extra_hosts` anche su `ingest` e `mcp_server` (già tra i minori).
- **Decisione di Diego**: aggiungere **versione del testo** nei frammenti e **modello di embedding** nei metadati
  della collezione. I contratti **si possono ancora cambiare**: Federica non ha cominciato a usarli (Diego,
  2026-12-10); la modifica va comunque sul branch `docs/contratto-versione` da `origin/main`, PR a parte.
- Versione = **opzione A** (Diego): data del testo consolidato letta dall'XML (`act/meta/identification/
  FRBRExpression/FRBRdate`, oggi `2026-04-07`). Scartata B (vigenza 2026-11-30: non è nell'XML, andrebbe scritta a
  mano). Approvate anche: collezione "completa" solo se coincidono numero di punti **e** metadati (la collezione
  di oggi, senza metadati, si rifà da sola); `cerca_normativa` rifiuta un modello diverso da `EMBEDDING_MODEL`
  (`SERVIZIO_NON_DISPONIBILE`, controllato prima dell'embedding).
- **Verificato**: `metadata` in `create_collection` esiste da `qdrant-client` **1.16.0** (1.15.1 no); il Qdrant in
  memoria lo conserva (`get_collection(nome).config.metadata`). Nell'XML ci sono **56** `FRBRExpression` (una per
  allegato): serve il percorso esplicito.
- **Design approvato** `retrieval/docs/2026-12-10-metadati-versione-modello-design.md` (`5f6d8f6`); **piano**
  `retrieval/docs/2026-12-10-metadati-versione-modello-piano.md` (`d510573` + ritocco), 6 Task: (1) `parse.py`
  `Decreto.versione`; (2) `Frammento.versione`; (3) metadati della collezione e completezza in `index.py`,
  `conftest`, `requirements.txt>=1.16`; (4) controllo del modello in `search.py`; (5) contratto su
  `docs/contratto-versione` (niente push); (6) README, HANDOFF e prova sul sistema vero (con Diego: Docker + LM
  Studio). Nessun Task eseguito.
- **Ordine deciso**: prima tutto il piano dei metadati, poi i Task 2–4 della fase 1 del compito 8 (la misura vera
  si fa sulla collezione definitiva).

## Ventesima sessione (2026-12-10): design approvato e piano della fase 1

- **Repo**: nessuna novità (`main` a `930b065`; PR #3–#6 aperte, 0 revisioni, nessun commento nuovo).
- **Builder check** del design fatto (revisore in sola lettura): 4 domande. Decise da Claude (nel design):
  filtri **solo nella forma agente**; atteso **preciso** per l'Allegato IV (non `allIV`, sempre 1° col filtro);
  `--etichetta` sceglie anche la ricerca (la misura `base` resta rifacibile dopo il reranker: **vincolo per la
  fase 3**); "quanto dura il corso" resta **coperta** (atteso `art73_c5`; README da riallineare).
- **Decisioni di Diego**: forma agente **scritta da noi** (non da Gemma), con le regole anti-copia (frasi scritte
  prima di leggere i commi, lessico generico, si cambia l'atteso e mai la domanda); **3 argomenti per l'officina
  metalmeccanica** (fumi di saldatura, vibrazioni, macchine) al posto di definizione DPI, RLS, emergenze; **niente
  domande doppie** (dividere la domanda è compito dell'agente; ogni chiamata è una ricerca indipendente).
- **Design approvato**: `retrieval/docs/2026-12-09-valutazione-ricerca-design.md` (`b2d9c94` + nota sulle doppie).
- **Piano** `retrieval/docs/2026-12-10-valutazione-ricerca-piano.md` (`d954acd`), 4 Task: (1) `casi.py` con i 31
  casi **già scritti nel piano** + verifica degli attesi sul testo; (2) funzioni pure di `valuta.py`; (3) `main`,
  ricerca `base`, controllo dei servizi; (4) misura vera, `retrieval/docs/valutazione-ricerca.md`, soglia (decide
  Diego), README. Esecuzione: `superpowers:executing-plans`, in sessione, pausa a fine Task.
- Spiegato a Diego: con una domanda doppia (o divisa in 3) l'agente fa più chiamate, ognuna una ricerca completa.

## Diciannovesima sessione (2026-12-09): brainstorming del compito 8 (valutazione + reranker)

- **Repo**: nessuna novità (`main` a `930b065`; Federica allo scheletro `6fa0900`, Gabriele a `895b34e`; PR #3–#6
  `MERGEABLE`, 0 revisioni, nessun commento nuovo).
- Spiegate a Diego ingestion e ricerca (com'è fatta oggi la sua parte).
- **Decisioni di Diego**: compito 8 = **valutazione della sola ricerca** dentro `retrieval/` (non il rapporto
  condiviso, che si compila quando c'è l'agente). Poi **percorso in 4 fasi**: (1) strumento di valutazione della
  ricerca di oggi; (2) scaricare un modello di **reranker** ("su LM Studio ci sono, basta scaricarli": da
  verificare, oggi `POST /v1/rerank` risponde "Unexpected endpoint"); (3) aggiungere il rerank in `retrieval/`;
  (4) rivalutare con **stesse domande e stessi criteri**, confrontare, scegliere. Approccio A (script che si
  rilancia); casi coperti in **due forme** (utente / agente).
- **Design scritto, NON ancora approvato**: `retrieval/docs/2026-12-09-valutazione-ricerca-design.md` (percorso,
  regole fisse del confronto §3, design della fase 1, scelte di Claude §11). Il **builder check** (revisore in sola
  lettura) era partito ma la sessione si è chiusa per limite d'uso prima di leggerne l'esito: **rifarlo**.
- Prossimo: rifare il builder check, sistemare il design, farlo approvare a Diego, poi `superpowers:writing-plans`.

## Diciottesima sessione (2026-12-09): revisione finale del compito 7

- **Repo**: nessuna novità (`git fetch`: `main` a `930b065`; Federica allo scheletro `6fa0900`, Gabriele a
  `895b34e`; PR #3, #4, #5, #6 `MERGEABLE`, 0 revisioni, nessun commento nuovo).
- **Revisione finale** (passo "Final Review" di `executing-plans`): pacchetto `c5bf14c..56cb835` + `55a4e5a`
  della PR #6, **un** revisore separato Opus in sola lettura. Esito: 0 critici, **1 importante**, 8 minori, "Sì,
  dopo le correzioni"; i 5 punti di "Attenzione in revisione" controllati sul codice e tutti OK; `qdrant_pronto`
  provato con 7 URL malformati (sempre `False`, mai eccezioni).
- **Importante I1**: la nota su Linux del README diceva che `extra_hosts` mancava ("file di Gabriele:
  segnalato"), ma la PR #6 lo aggiunge. **Corretto** in `4abd50f` insieme ai minori scelti da Diego (3, 4, 8):
  frase sull'attesa di Qdrant anche fuori da Docker, commento superato a `index.py:191`, 2 messaggi in più nella
  tabella degli errori ("Risposta non valida dal servizio di embedding", "Qdrant non raggiungibile o in errore"),
  riga di "Stato" completata. Solo documentazione e un commento: nessun test possibile, verifica contro
  `git show 55a4e5a:docker-compose.yml`. Suite **217 passed, 4 skipped**.
- **Descrizione della PR #6 aggiornata** (con l'ok di Diego, `gh pr edit`): una nota dice che `index.py` con
  l'attesa arriva in `main` con la PR della ricerca vera (fino ad allora il commento nel Compose anticipa codice
  che in `main` non c'è; `ingest` in `main` è ancora il segnaposto).
- **Ruling sui punti lasciati fuori dal revisore** (tutte: il codice resta com'è): `--ricrea` con LM Studio
  spento cancella prima (minore 3 già rimandato); "completa" = stesso numero di punti; immagine come root con
  `tests/` e `docs/`; ramo "aspetta e poi riesce" non provato dal vero; proxy HTTP; `mcp_server` non aspetta
  (Federica); "circa 30 s" con caso peggiore ~38 s.
- **Minori rimandati** nuovi: vedi "Minori rimandati dalla revisione finale del compito 7" più sotto.
- `finishing-a-development-branch`: **opzione 3** (Diego), `retrieval/indicizzazione` resta locale. Cartella
  `.superpowers/sdd/2026-12-09-ingest-docker-piano/` **cancellata** (le `Ruling` sono qui e nel messaggio a Diego).

## Diciassettesima sessione (2026-12-09): esecuzione del compito 7 e PR #6

- **Repo**: nessuna novità (`git fetch`: `main` a `930b065`; Federica allo scheletro `6fa0900`, Gabriele a
  `895b34e`; PR #3, #4, #5 `MERGEABLE`, 0 revisioni, nessun commento nuovo).
- Piano `retrieval/docs/2026-12-09-ingest-docker-piano.md` eseguito con `superpowers:executing-plans`, in
  sessione. **Registro**: `.superpowers/sdd/2026-12-09-ingest-docker-piano/progress.md` (Task 1–3 `complete`, con
  le `Ruling`; **non cancellare prima della revisione finale**). Nella stessa cartella: `build.log`, `ricrea.log`,
  `messaggio-gabriele.md` (superato dalla PR #6), `corpo-pr-compose.md`.
- **Task 1** (`b45a071`): `index.py` con `qdrant_pronto(url)` (GET `{url senza /}/readyz`, `True` solo con 200,
  `HTTPError`/`InvalidURL` → `False`) e `attendi_qdrant(url, pronto, dormi)`, chiamata da `main` dopo le 4
  variabili e prima del decreto → `SystemExit("Errore: Qdrant non pronto dopo circa 30 s (url).")`. Helper
  `_imposta_variabili` nei test; 7 test nuovi visti fallire (9 in rosso: anche i 2 casi di
  `test_main_qdrant_non_disponibile`, che ora salta l'attesa con `monkeypatch`; `Ruling`). Suite 216 + 4 saltati.
- **Task 2, scoperta al Passo 7**: con Qdrant fermo e `--no-deps` l'errore arrivava dopo **1 min 49 s**, non 30 s.
  Causa misurata nel container: il nome `qdrant` non esiste nel DNS di Docker e la risposta "non esiste" impiega
  ~4 s (`httpx.get` ~8 s); il `timeout=2` di httpx **non copre la risoluzione del nome**; 15 tentativi fissi
  presupponevano tentativi istantanei. **Strada A approvata da Diego**: commit **`4519b91`**, limite sul **tempo**
  (`ATTESA_MASSIMA_QDRANT = 30`, parametro `orologio=time.monotonic`, stop quando dopo la pausa si sarebbe oltre
  i 30 s; caso peggiore ~30 s + un tentativo); `_OrologioFinto` nei test, nuovo
  `test_attendi_qdrant_tentativi_lenti` (tentativi da 8 s → a 0, 10, 20 s). Nota di modifica nel piano. Rifatto
  il Passo 7: **34,6 s**. Suite **217 passed, 4 skipped**.
- **Task 2** (`56cb835`): `retrieval/Dockerfile` reale (come nel piano), README "Con Docker (servizio `ingest`)",
  "Struttura", "Stato". Misure: build 56 s; immagine **346 MB** (125 MB di dipendenze: `numpy`, `grpcio` da
  `qdrant-client`; niente PyTorch); `.env` vecchio → `Errore: Variabile d'ambiente EMBEDDING_BASE_URL mancante
  ...`, codice 1; **`.env` di Diego aggiornato** (con il suo ok: `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL=text-
  embedding-bge-m3`, soglia 0.35); "già completa" in ~3 s; `docker compose up ingest` con Qdrant fermo → codice 0
  in 2,5 s (**"In attesa di Qdrant" non comparso**: Qdrant pronto al primo controllo; il ramo "aspetta e poi
  riesce" è provato solo dai test, `Ruling`); `--ricrea` nel container **2.322 punti in 6 min 40 s** (da Windows
  erano 9 min 30 s); poi **4 passed** sul sistema vero.
- **Scoperta**: il contesto di build è di **4 MB**, non 124 MB: BuildKit manda solo i file che il Dockerfile copia
  (il design diceva il contrario). Nell'immagine finiscono 3 `__pycache__` (1 MB, innocui).
- **Task 3, decisione di Diego**: invece del messaggio, le modifiche al Compose **le facciamo noi**, con una PR
  revisionata da Gabriele (`docs/workflow-git.md`, regola 2). Branch **`app/compose-ingest`** (da `origin/main`
  `930b065`), commit `55a4e5a`: `extra_hosts` per `ingest` e `mcp_server`, `qdrant/qdrant:v1.20.3`, commento
  "niente healthcheck" e `.dockerignore` (`.venv/`, `.git/`, `.env`, `**/__pycache__/`, `.pytest_cache/`,
  `.superpowers/`). Verificato: Compose valido, 4 immagini costruite, Qdrant 1.20.3 ripartito con 2.322 punti,
  `COPY` di tutti i Dockerfile (anche sui branch di Federica e Gabriele) non toccati dal `.dockerignore`, con il
  Dockerfile vero toglie i 3 `__pycache__`. **PR #6** aperta con l'ok di Diego:
  <https://github.com/diegorosiglioni/assistente-sicurezza-lavoro/pull/6>, revisore Gabriele, `MERGEABLE`.
- Attenzione: `docker compose build` su un branch con il Dockerfile segnaposto **sovrascrive l'immagine
  `ingest`**; tornati su `retrieval/indicizzazione` va ricostruita (fatto). In Git Bash `git show ramo:file` e i
  percorsi `/srv/...` passati a Docker vanno protetti con `MSYS_NO_PATHCONV=1`.
- Stato a fine sessione: Qdrant **1.20.3** acceso (container ricreato dal branch della PR #6, stesso volume,
  collezione completa); immagine `ingest` del nostro branch; LM Studio con `bge-m3` caricato.

## Sedicesima sessione (2026-12-09): PR #5 e design + piano del compito 7

- **Repo**: nessuna novità (`git fetch` vuoto; `main` a `930b065`; Federica allo scheletro, Gabriele a `895b34e`;
  PR #3 e #4 `MERGEABLE`, nessuna revisione né commento nuovo dopo l'8/12). La copia locale di
  `app/mock-interfaccia` è indietro di un commit (non ci riguarda).
- **PR #5** aperta con l'ok esplicito di Diego (titolo, descrizione e revisori invariati):
  <https://github.com/diegorosiglioni/assistente-sicurezza-lavoro/pull/5>, `docs/variabili-embedding` → `main`,
  solo `.env.example`, revisori Federica e Gabriele, `MERGEABLE`. Cartella del piano di indicizzazione e ricerca
  **cancellata** (ledger, bozza, diff di revisione: le decisioni sono qui e in git).
- **Compito 7, brainstorming.** Decisione di Diego: **si tocca solo `retrieval/`**; per Compose, `.dockerignore`
  e `extra_hosts` si manda un messaggio a Gabriele ("le cose che non sono di mia pertinenza le faranno gli
  altri"). Per Qdrant non ancora pronto (`depends_on` aspetta l'avvio del container, non che risponda; parse +
  chunk impiegano 0,85 s) Diego ha scelto la **strada A**: attesa dentro `index.py` (scartate B "solo istruzioni
  + healthcheck di Gabriele" e C "ciclo nel `CMD`").
- **Scoperte**: l'immagine di Qdrant **non ha `curl`, `wget` né `bash`** (healthcheck nel Compose scomodo);
  `GET /readyz` risponde "all shards are ready"; nella radice **manca `.dockerignore`** (ogni build manda `.venv`,
  124 MB, e `.git`); il **`.env` di Diego è vecchio** (`EMBEDDING_MODEL=da-decidere`, niente
  `EMBEDDING_BASE_URL`, soglia 0.45): `ingest` si fermerebbe; si aggiorna nel Task 2 (con l'ok di Diego).
  `python:3.12-slim` non è ancora scaricata.
- **Design** `retrieval/docs/2026-12-09-ingest-docker-design.md` (`1871f91`, approvato) e **piano**
  `retrieval/docs/2026-12-09-ingest-docker-piano.md` (`0d9c4a5`), 3 Task: (1) `qdrant_pronto` + `attendi_qdrant`
  in `index.py` (15 tentativi ogni 2 s, ~30 s; 7 test nuovi → 216 passed); (2) Dockerfile (`ENTRYPOINT`, XML
  nell'immagine), prove sul sistema vero (`.env` vecchio, già completa, Qdrant e `ingest` insieme, `--no-deps`
  con Qdrant fermo, `--ricrea` completa ~10 min, 4 test sul sistema vero), README "Con Docker"; (3) bozza del
  messaggio per Gabriele, da mandare solo con l'ok di Diego. Scelte di Claude nel design (Diego le ha approvate
  col design): `/readyz`, 2 s/30 s nel codice, funzioni passate come parametri nei test, XML nell'immagine, copia
  di tutta `retrieval/`, `ENTRYPOINT`.
- Diego ha chiesto di **eseguire il piano in una nuova chat** (prompt in fondo).

## Quindicesima sessione (2026-12-09): correzioni della revisione finale

- **Repo**: nessuna novità (`git fetch` vuoto; `main` a `930b065`; Federica allo scheletro, Gabriele a `895b34e`;
  PR #3 e #4 aperte, nessuna revisione né commento nuovo).
- **Decisione**: Diego ha lasciato a Claude la scelta ("scegli te se sono realmente utili"): corretti **M2, M8 e i
  minori 1, 2, 5**; rimandati **3, 4, 6, 7** (ledger: `Final: minor (deferred)`).
- **Commit `0a23ee0`** su `retrieval/indicizzazione` (ogni correzione di codice con un test visto fallire prima):
  - **M2** `embedding.py`: `except httpx.HTTPStatusError` prima di `HTTPError` → "Il servizio di embedding ha
    risposto con un errore (HTTP 400, url): <primi 200 caratteri del corpo>"; `httpx.InvalidURL` (non è un
    `HTTPError`!) ora diventa `ErroreEmbedding`. Test `test_errore_http_riporta_codice_e_motivo`,
    `test_url_malformato` (vero httpx, porta "abc", nessuna rete).
  - **Minore 1** `search.py`: `_crea_client` con `check_compatibility=False` (verificato in
    `qdrant_remote.py:259`: altrimenti un thread con GET di versione per ogni client, cioè per ogni ricerca). Test
    `test_client_senza_controllo_di_versione` (finto `QdrantClient` che registra gli argomenti;
    `_CREA_CLIENT_VERO` preso all'import perché la fixture autouse lo sostituisce).
  - **Minore 2** `index.py`: `except (ResponseHandlingException, UnexpectedResponse)` → "Errore: Qdrant non
    raggiungibile o in errore (url): ...". Il costruttore di `QdrantClient` non si collega (0,2 s): il primo
    contatto è `collection_exists`. Con Qdrant spento arriva `ResponseHandlingException` dopo 2 s (misurato).
    Test `test_main_qdrant_non_disponibile[spento, errore_500]`.
  - **Minore 5**: commenti in `search.py` (soglia ricontrollata, §7.1), `test_sistema_vero.py` ("4 skipped"),
    `README.md` (limite: 2.048 token di contesto di `bge-m3`, non "512").
  - Suite: **209 passed, 4 skipped**; sul sistema vero (Qdrant + LM Studio accesi) **4 passed**. Attenzione: con
    `-W error::UserWarning` fallisce `test_indicizza_crea_collezione` per l'avviso del Qdrant in memoria che
    `conftest.py` zittisce apposta (non è un problema).
- **Scoperta**: LM Studio **non rifiuta un id di modello sconosciuto**: usa il modello di embedding caricato
  (risposta con `"model": "text-embedding-bge-m3"`). Quindi M2 scatta solo senza embedding caricato o con un
  5xx; non riprodotto sul vero per non scaricare `bge-m3`. Nuovo minore rimandato: un `EMBEDDING_MODEL` sbagliato
  non viene segnalato (si potrebbe confrontare il campo `model`).
- **M8**: `config/embedding` rinominato **`docs/variabili-embedding`**; commit **`f665ff9`** `docs: variabili
  dell'embedding (bge-m3 via LM Studio)` fatto con `git commit-tree` (stesso albero e genitore `930b065` di
  `99cd83b`, diff vuoto; nessun upstream). Il vecchio `99cd83b` resta solo nel reflog.
- **Bozza approvata da Diego** con tre aggiunte: `RETRIEVAL_K_PREDEFINITO` non letta da nessun codice; caricare
  `bge-m3` a mano (caricamento automatico > 15 s → `SERVIZIO_NON_DISPONIBILE`); un solo modello di embedding
  caricato (l'id sbagliato passa in silenzio). **Descrizione completa della PR pronta** (bozza + sezioni del
  template `.github/pull_request_template.md`: Come si prova, Checklist, Requisiti coperti, come nella PR #4):
  `.superpowers/sdd/2026-12-08-indicizzazione-ricerca-piano/corpo-pr-variabili-embedding.md`.
- **finishing-a-development-branch**: per `retrieval/indicizzazione` Diego ha scelto l'**opzione 3** (resta
  locale: PR dopo il compito 7, la #3 e quella di `chunk.py`).
- **Push e PR di `docs/variabili-embedding` NON fatti**: Diego aveva scritto "sì, fai il push e apri la PR", ma
  ha **rifiutato il comando** (push `-u` + `gh pr create --reviewer federicacanton25,gabrielefranz25-create`) e
  interrotto la sessione. Verificato: niente sul remoto. **Chiedere a Diego cosa cambiare prima di riprovare**
  (titolo, descrizione, revisori, momento).
- La cartella del piano **non è stata cancellata**: contiene bozza e descrizione non pubblicate.

## Quattordicesima sessione (2026-12-09): Task 6 e revisione finale

- **Repo**: nessuna novità (`git fetch` vuoto; `main` a `930b065`; Federica ferma allo scheletro, Gabriele a
  `895b34e`; PR #3 e #4 `MERGEABLE`, nessuna revisione né commento; revisori in attesa come prima).
- **Task 6, Passo 1**: branch **`config/embedding`** (locale, `--no-track`, da `origin/main`), commit **`99cd83b`**:
  `.env.example`, sezione Retrieval: `EMBEDDING_BASE_URL=http://host.docker.internal:1234/v1` (nuova),
  `EMBEDDING_MODEL=text-embedding-bge-m3`, `RETRIEVAL_SOGLIA_PUNTEGGIO=0.35`, 3 righe di commento;
  `RETRIEVAL_K_PREDEFINITO=5` lasciata (nessun codice la legge: `k=5` viene dalla firma del contratto). Verificato
  che il mock di `main` (legge la soglia) risponde uguale con 0,45 e 0,35 sulle 9 domande provate (solo un po' più
  permissivo, 2 parole su 5 = 0,40); l'agente finto di Gabriele non chiama il retrieval.
- **Task 6, Passo 2**: bozza del messaggio per Federica e Gabriele, da usare come **descrizione della PR** di
  `config/embedding`: `.superpowers/sdd/2026-12-08-indicizzazione-ricerca-piano/bozza-pr-config-embedding.md`
  (git-ignored; **non cancellare la cartella del piano prima di averla pubblicata**). Contiene: tabella delle 3
  variabili, aggiornare il proprio `.env`; ricerca vera sul branch, formato invariato, in `main` col compito 7;
  Federica: `requirements.txt` nel Dockerfile di `mcp_server`, LM Studio con modello linguistico + `bge-m3`
  caricati insieme; **l'agente riformula** (carrello: art. 73 122° vs 3° con "attrezzature di lavoro che
  richiedono conoscenze particolari"; frasi verificate sul testo dell'art. 73 c.4 e c.5; Accordo Stato-Regioni);
  **`NESSUN_RISULTATO` raro** (ferie 0,50 vs muletto 0,42: la pertinenza la giudica l'agente, regola 6); casi di
  `SERVIZIO_NON_DISPONIBILE`; Gabriele: `extra_hosts` su Linux per `ingest` e `mcp_server`, `ingest` ~10 min la
  prima volta. **Diego non l'ha ancora letta/approvata.** Due aggiunte proposte dalla revisione: dire che
  `RETRIEVAL_K_PREDEFINITO` non è letta da nessun codice; consigliare a Federica di caricare `bge-m3` **a mano** in
  LM Studio (con il caricamento automatico la prima ricerca può superare i 15 s → `SERVIZIO_NON_DISPONIBILE`).
- Ledger: `Task 6: complete` (suite 204 + 4 saltati), con le `Ruling`. Il Passo 3 (questo HANDOFF) fatto a fine
  sessione.
- **Revisione finale** (un revisore separato, Opus, sola lettura; pacchetto `review-e1df286..e505996.diff` nella
  cartella del piano, + `99cd83b`): **"con correzioni"**, 0 critici, 0 importanti, 9 minori; `Ruling` tutte
  ragionevoli; 5 punti di "Attenzione in revisione" tutti coperti; `99cd83b` coerente col codice. Affermazioni
  ricontrollate da Claude sul codice (vere; numeri di riga del revisore spostati). **Rivalutati per effetto**
  (nel ledger, righe `Final:`):
  - **M2 → importante**: `embedding.py:50-51`, un 4xx/5xx di LM Studio (es. `bge-m3` non caricato, id sbagliato)
    finisce in "Servizio di embedding **non raggiungibile**" e il corpo della risposta (che spiega il motivo) si
    perde; messaggio lungo con link in inglese per l'agente. Correzione: `except httpx.HTTPStatusError` separato
    prima di `HTTPError`, con codice e `risposta.text[:200]`; aggiungere anche `httpx.InvalidURL`.
  - **M8 → da correggere prima del push**: `docs/workflow-git.md` riga 25 vuole il prefisso **`docs/`** per
    `.env.example` (il piano diceva `config/`): `git branch -m config/embedding docs/variabili-embedding` e
    messaggio del commit `docs: variabili dell'embedding (bge-m3 via LM Studio)` (`git commit --amend` sul branch
    non pushato).
  - Minori: (1) `search.py:162` `_crea_client` senza `check_compatibility=False` (thread + GET di versione a ogni
    ricerca, avviso in inglese a Qdrant spento; la fixture lo fa già; **non** in `index.py`); (2) `index.py:129`
    Qdrant irraggiungibile → traceback invece di "Errore: ..." (prendere `ResponseHandlingException` e
    `UnexpectedResponse`; conta per il compito 7, `depends_on` senza healthcheck); (3) `index.py:84-88` la
    collezione si cancella prima di sapere se l'embedding funziona (calcolare il primo lotto prima del
    `delete_collection`); (4) `embedding.py:56` indici ripetuti (`[0, 0]`) non rilevati (controllo
    `== list(range(len(testi)))`); (5) commenti vecchi: `search.py:48-51` "da ricontrollare (Task 5)",
    `test_sistema_vero.py:5` "3 skipped" (sono 4), `README.md:168` "512 token"; (6) README: un'ingestion fallita
    a metà lascia una collezione parziale servita **in silenzio** finché non si rilancia; (7) query non
    serializzabile (dal server MCP arriva sempre `str`: si può lasciare).
  - **Proposta di Claude** (Diego non ha ancora risposto): correggere M2, M8 e i minori 1, 2, 5, ciascuno con un
    test che prima fallisce (i commenti senza test), poi suite intera; 3, 4, 6, 7 rimandati (`Final: minor
    (deferred)` nel ledger). Poi `finishing-a-development-branch` e cancellare la cartella del piano (dopo aver
    salvato la bozza).
  - Messe da parte dal revisore e decise da Claude (`Final: Ruling` nel ledger): arrotondamento prima della
    soglia, cambio di modello con la stessa dimensione, collezione parziale durante una ricreazione, carrello e
    soglia (§7.1), JIT di LM Studio (consiglio nella bozza), healthcheck/`extra_hosts` (compito 7, Gabriele), type
    hint nei test, client Qdrant non chiuso.

## Tredicesima sessione (2026-12-09): Task 4 e 5 (test e prova sul sistema vero)

- **Repo**: nessuna novità (`git fetch` vuoto; `main` a `930b065`; Federica ferma dall'1/12, Gabriele
  `app/mock-interfaccia` a `895b34e` dell'1/12; PR #3 e #4 `MERGEABLE`, nessuna revisione né commento nuovo).
- **Task 4** (`47bb497`): `retrieval/tests/test_sistema_vero.py` + fixture `ambiente_vero` in `conftest.py`
  (`_AMBIENTE_ORIGINALE` letto all'import, prima che `ambiente_pulito` cancelli le variabili; skip se manca una
  variabile, LM Studio o Qdrant non rispondono, collezione incompleta; `_frammenti_attesi` con
  `functools.cache`; client con `check_compatibility=False`). Verificati a mano tutti e 4 i motivi di skip. Con
  variabili impostate e un servizio spento lo skip impiega 10–20 s (`localhost` su Windows: IPv6 poi IPv4).
- **Task 5** (`58971d6`): `docker compose up -d qdrant` (Qdrant **1.20.3**, volume `qdrant_data`; container
  **lasciato acceso** a fine sessione, collezione `dlgs81_2008` completa). Ingestion vera: **2.322 punti**, 1.024
  dimensioni, **9 min 30 s** (stima 7); rilancio "già completa" in 1,8 s. In Git Bash le "à" escono `gi�` (console
  cp1252): `PYTHONIOENCODING=utf-8` (nel README).
- **Scoperta importante (design §7.1)**: su tutto il decreto "formazione carrello elevatore" **non** trova l'art.
  73 (**122°**; vettori controllati: coseno 1,0000 con quelli ricalcolati, non è un bug). Vince l'Allegato V
  (`allV_p14`, parla davvero di "carrello elevatore", ma per il ribaltamento), poi commi sulla formazione di altri
  rischi (art. 136, 258). "carrell" compare in 6 frammenti, tutti di allegati. Riformulando: "abilitazione per
  usare il carrello elevatore" → art. 73 9°; "formazione per attrezzature di lavoro che richiedono conoscenze
  particolari" → **3°**; "patentino del muletto" → 856°.
- **Decisione di Diego: strada A** (brainstorming): la ricerca resta com'è; il collegamento carrello → art. 73 →
  Accordo Stato-Regioni lo fa l'**agente** riformulando (da dire a Federica nel Task 6). Il test diventa due:
  `test_attrezzature_conoscenze_particolari_trova_art73` e `test_carrello_elevatore_trova_i_carrelli` (primo
  risultato contiene "carrell"). Rotti apposta (embedding della carbonara al posto della domanda, plugin pytest
  nello scratchpad): entrambi FAILED. Scartate: B (arricchire a mano il vettore dell'art. 73 = parole chiave
  nascoste), ibrida/reranker, `k` più grande.
- **Soglia** (approvata da Diego): **0,35 resta**. Nessuna soglia separa: pertinenti max 0,54–0,74 ma "patentino
  del muletto" 0,42; fuori tema "ferie" 0,50, "treni" 0,49, carbonara 0,38, calcio 0,32. La pertinenza la giudica
  l'agente; `NESSUN_RISULTATO` sarà raro (da dire a Federica); si fissa nel compito 8.
- README: sezione "Prova sul sistema vero" (Git Bash e PowerShell, numeri misurati), ricerca e soglia riscritte,
  query di valutazione aggiornate. Piano: nota di modifica al Task 5 Passo 4. Ledger: Task 4 e 5 `complete`, con
  le `Ruling`.
- **Osservazione per la revisione finale**: `search._crea_client` crea `QdrantClient` senza
  `check_compatibility=False`, quindi a ogni ricerca fa anche la richiesta di versione (e a Qdrant spento stampa un
  `UserWarning`). Non cambiato: da valutare nella revisione finale.
- Script da buttare nello scratchpad della sessione (`soglia.py`, `indaga.py`, `varianti.py`,
  `rottura_domanda.py`): i numeri sono nel design §7.1.

## Dodicesima sessione (2026-12-08/09): Task 1–3 del piano di indicizzazione e ricerca

- **Repo**: nessuna novità (`git fetch` vuoto; `main` a `930b065`; Federica e Gabriele fermi; PR #3 e #4
  `MERGEABLE`, nessuna revisione né commento; revisori in attesa: Federica sulla #3, Federica e Gabriele sulla #4).
- Piano eseguito con `superpowers:executing-plans`, in sessione, pausa a fine Task. **Registro (ledger)**:
  `.superpowers/sdd/2026-12-08-indicizzazione-ricerca-piano/progress.md` (git-ignored): Task 1–3 `complete`, con
  le `Ruling`. Il brief di un Task si rigenera con lo script `task-start` della skill (`.../executing-plans/scripts/
  task-start <piano assoluto> N`, stampa anche il BASE); a fine Task `task-done <piano> N <BASE> -- <comando test>`.
- **Task 1** (`247c876`): `retrieval/requirements.txt` (`qdrant-client>=1.12`, `httpx>=0.27`; nella `.venv`
  1.20.0 e 0.29.0), `retrieval/configurazione.py` (`variabile_obbligatoria`, `ErroreConfigurazione`),
  `retrieval/embedding.py` (`calcola_embedding(testi, timeout)`, `ErroreEmbedding`, `TIMEOUT_INGESTIONE` 120 s,
  `TIMEOUT_RICERCA` 15 s; ordine dal campo `index`, numero di vettori controllato, `rstrip("/")`), 12 test in
  `test_embedding.py` (finto `httpx.post`), `conftest.py` pulisce anche le 4 variabili nuove. Suite 196. Rotti
  apposta 3 modi (rstrip, ordinamento, conteggio): ognuno preso dal suo test.
- **Task 2** (`b31cecd`): `retrieval/ingest/index.py` (`NAMESPACE_FRAMMENTI`, `DIMENSIONE_LOTTO = 32`,
  `id_punto` = `uuid5`, `collezione_completa`, `indicizza(frammenti, client, nome, embedding, ricrea, lotto)`,
  `main [percorso] [--ricrea]`), `retrieval/tests/finti.py` (embedding finto a 5 dimensioni: 4 parole + `0.1`;
  5 frammenti finti), 9 test in `test_index.py` con `QdrantClient(":memory:")`, sezione "Indicizzazione" del
  README. Suite 205. Rotti apposta 3 modi (non salta mai, ignora `--ricrea`, senza controllo finale).
- **Task 3** (`c688b7e`): `search.py` vera. Tolte le parti FINTE (corpus, parole chiave nascoste,
  `RETRIEVAL_MOCK_GUASTO`); restano identiche le VERE; nuovi `_crea_client`, `_cerca` (collezione esiste? →
  embedding 15 s → `query_points` con filtro → `punteggio = round(max(score, 0), 2)`), `ErroreServizio`,
  `SOGLIA_PREDEFINITA = 0.35`; due livelli di protezione: errori previsti → `SERVIZIO_NON_DISPONIBILE` col loro
  messaggio, altri errori di servizio → col nome del tipo; `try/except` esterno su tutto (`_cerca_normativa`).
  `test_search.py`: fixture autouse `servizi_finti` (Qdrant in memoria + embedding finto), test di parametri e
  filtri invariati, tolti quelli del corpus finto, 20 nuovi con punteggi calcolati a mano. README: sezione
  "Ricerca (`cerca_normativa`)" e "Stato". Suite **204** (tolti più test di quanti aggiunti). Rotti apposta i 2
  modi del piano (`max`, `try` esterno).
- **`Ruling` (decisioni di Claude, nel ledger, da far vedere al revisore finale)**: Task 2: parametro
  `id_frammento` in `finti.frammento` (come M6); `main` controlla tutte e 4 le variabili prima di leggere il
  decreto (così non cancella una collezione incompleta per poi fermarsi); zittito solo l'avviso "Payload indexes
  have no effect in the local Qdrant" (`pytest_configure` in `conftest.py`); avanzamento stampato ogni 10 lotti;
  README "Test" installa anche `requirements.txt`. Task 3: al passo RED tutti i test del file in errore (fixture
  autouse); `test_parametri_controllati_prima_del_servizio` toglie `QDRANT_COLLECTION` (non `QDRANT_URL`, mai
  letta nei test); un test in più (`test_risultato_ha_i_campi_del_frammento`); tolto lo slice `[:k]` (lo fa
  `limit=k`); testo del messaggio del `try` esterno.
- **Inciampo (risolto, niente nel codice)**: lo script di rottura del Task 1 ha riscritto `embedding.py` con
  `write_text`, che su Windows mette CRLF; il commit è comunque LF (`autocrlf=true`). Da allora gli script di
  rottura leggono e scrivono **in binario** (`read_bytes`/`write_bytes`) e controllano `ripristinato: True`.
- Qdrant in memoria con un vettore di dimensione sbagliata dà `ValueError: shapes (5,5) and (3,) not aligned`
  (ramo generico); il Qdrant vero darà un errore HTTP 400, stesso ramo.
- Minore rimandato dal mock ancora aperto: la query viene restituita anche se non è serializzabile in JSON.

## Undicesima sessione (2026-12-08): design e piano di indicizzazione + ricerca vera

- **Repo**: nessuna novità (`main` a `930b065`; Federica e Gabriele fermi; PR #3 e #4 `MERGEABLE`, nessuna
  revisione né commento nuovo). La PR di `chunk.py` resta in attesa.
- **Branch nuovo `retrieval/indicizzazione`** (locale, da `retrieval/chunking` `e1df286`): design `05413c2`,
  piano `55b6d78`, più il commit di questo HANDOFF. **Si riparte da qui.**
- **Design** `retrieval/docs/2026-12-08-indicizzazione-ricerca-design.md` (compiti 5 e 6 insieme, approvato).
  Decisioni di Diego: **A** = embedding da **LM Studio con `bge-m3`** (scartate: libreria nel container, container
  di embedding a parte); idempotenza **"salta solo se completa"** (stesso numero di punti), altrimenti ricrea,
  `--ricrea` per forzare; **il mock resta in `main` finché funziona tutto insieme**: compiti 5, 6 **e 7** su questo
  branch, PR solo quando `docker compose up` + ingestion funzionano. Le scelte di Claude sono segnate nel design.
- **Prova con LM Studio** (design §7): id `text-embedding-bge-m3`, 1.024 dimensioni, vettori normalizzati;
  `usage` sempre 0 (LM Studio non conta i token); contesto caricato **2.048** (max 8.192) e testi più lunghi
  **troncati in silenzio** → `art2_c1_a` (1.780 caratteri) ≤ ~1.782 token, al sicuro; lotto da 32 in 5,9 s →
  ingestion ~7 minuti. Punteggi su 9 frammenti: "formazione carrello elevatore" 0,419 (`art73_c5`), carbonara
  0,266 → soglia **0,35 provvisoria** (0,45 scarterebbe il carrello), da ricontrollare su tutto il decreto (Task 5).
- **Revisione del design** (revisore separato, sola lettura): 3 domande; variabili mancanti e test sul sistema vero
  decise da Claude, l'ordine delle PR deciso da Diego (vedi sopra).
- **Piano** `retrieval/docs/2026-12-08-indicizzazione-ricerca-piano.md`, 6 Task: (1) `requirements.txt`,
  `configurazione.py`, `embedding.py`; (2) `index.py` + `tests/finti.py`; (3) `search.py` vera; (4) test sul
  sistema vero (fixture `ambiente_vero`); (5) ingestion vera con `docker compose up -d qdrant`, ricontrollo
  soglia, README; (6) branch `config/embedding` per `.env.example` e bozza per Federica/Gabriele (push e
  messaggi solo con l'ok di Diego). Diego l'ha accettato e ha chiesto di eseguirlo **in una nuova chat**.
- Per il Task 5 servono **Docker Desktop** (oggi era spento) e LM Studio acceso con `bge-m3`.
- Script della prova (da buttare): `scratchpad/prova_bge.py` della sessione (può sparire; i numeri sono nel
  design §7).

## Fotografia del 2026-12-11, prima della divisione dell'HANDOFF

Le sezioni di stato e di storia che erano nell'HANDOFF fino alla ventisettesima sessione, copiate così come
erano (titoli abbassati di un livello). Lo stato aggiornato è nell'HANDOFF; le domande di verifica (vecchio
punto 6 di "Cose da fare") sono in `retrieval/docs/domande-verifica.md`.

### Dove siamo

| Cosa | Stato |
|---|---|
| Download del D.Lgs. 81/2008 vigente + ricognizione della struttura | **fatto** (`data/raw/`) |
| Contratto `cerca_normativa` | **in `main`**: PR #1 unita da Federica il 2026-12-01 (merge commit `930b065`). **Attenzione**: la copia nei branch `retrieval/parsing-normattiva` e `retrieval/chunking` è **vecchia** (vedi sotto) |
| Contratto: formati di lettere e parti | **PR #4** aperta il 2026-12-08: <https://github.com/diegorosiglioni/assistente-sicurezza-lavoro/pull/4> (branch `docs/contratto-frammenti` da `main`, commit `9b8f527`, solo `docs/contratti.md`). Revisori richiesti a mano: Federica e Gabriele (`CODEOWNERS` **non** li ha assegnati da solo). In attesa |
| Mock di `cerca_normativa` | **in `main`**: PR #2 unita da Federica il 2026-12-01 (merge commit `bb878bc`) |
| Parser `parse.py` (compito 3) + correzione dei commi incollati | **PR #3**: <https://github.com/diegorosiglioni/assistente-sicurezza-lavoro/pull/3>, 28 commit, nessun conflitto. Correzione **pushata** il 2026-12-08 (`4430831..97e7046`) con un commento per Federica (issuecomment-7521475187). **140 test verdi**, 3 avvisi. Federica non ha ancora revisionato |
| Chunking `chunk.py` (compito 4) | design approvato (`retrieval/docs/2026-12-08-chunk-design.md`); piano (`retrieval/docs/2026-12-08-chunk-piano.md`) **eseguito tutto**: Task 1 `a158a0d`, Task 2 `0b6e71a`, Task 3 `a0739e3`, Task 4 `0c0f2e9`; **revisione finale fatta** (decima sessione), correzioni in `7e70e76`; **184 test verdi**. Sul file vero **2.322 frammenti** (876 commi interi, 1.065 lettere, 30 parti di 13 commi lunghi, 351 blocchi di 47 allegati), id tutti diversi, oltre il limite solo `art2_c1_a` (1.780). Branch locale **`retrieval/chunking`** (non pushato): **pronto per la PR**, da aprire quando la PR #3 è unita e la #4 approvata (decisione di Diego: per ora resta com'è) |
| Variabili dell'embedding in `.env.example` | **PR #5** aperta il 2026-12-09: <https://github.com/diegorosiglioni/assistente-sicurezza-lavoro/pull/5> (`docs/variabili-embedding`, `f665ff9`), revisori Federica e Gabriele. In attesa |
| `.env` di Diego | **aggiornato** il 2026-12-09 (diciassettesima sessione) con le variabili della PR #5 |
| Compito 7 (servizio `ingest` in Docker) | design `1871f91`, piano `0d9c4a5`, **eseguito**: Task 1 `b45a071`, correzione `4519b91`, Task 2 `56cb835`; **revisione finale fatta** (diciottesima sessione), correzioni `4abd50f`; 217 test verdi + 4 sul sistema vero. **Chiuso**: il codice arriva in `main` con la PR della ricerca vera |
| Compito 8 (valutazione della ricerca) + reranker | percorso in 4 fasi (valutazione di oggi → reranker in LM Studio → rerank in `retrieval/` → rivalutazione e scelta). Design **approvato** (`retrieval/docs/2026-12-09-valutazione-ricerca-design.md`), piano della fase 1 (`retrieval/docs/2026-12-10-valutazione-ricerca-piano.md`, 4 Task): **fase 1 chiusa** (ventiquattresima sessione): Task 1–4 (`cb2ae58`, `90778ce`, `8a5ec82`, `4cce648`), revisione finale e correzioni (`6122c89`); commento `retrieval/docs/valutazione-ricerca.md`; soglia 0,35 provvisoria; minori 3, 4, 7, 8 corretti (`47dd001`). **Fase 2 chiusa** (venticinquesima sessione, `82c74ae`, design §10): LM Studio non fa reranking, `llama-server` (llama.cpp) sì, ~3,3 s per 20 candidati con Vulkan; esperimento misurato. **Fase 3**: design **approvato** (`a94ed81`), piano `retrieval/docs/2026-12-11-reranker-piano.md` (`8a2a758`), **Task 1 di 4 fatto** (`f9342dd`, ventisettesima sessione); 291 passed, 4 skipped |
| Versione e modello di embedding nei metadati | **chiuso** (ventitreesima sessione): Task 1–6 (`4388c21`, `0495c7e`, `b2c641b`, `f78b3ce`, `f8aff38`), revisione finale e correzioni (`6c2c958`), prova sul sistema vero fatta. Contratto: `d5ea125` su `docs/contratto-versione` (**locale, PR da aprire** con l'ok di Diego; conflitto di una riga con la #4; va unito con o dopo la PR del retrieval) |
| Compose (`extra_hosts`, Qdrant v1.20.3, `.dockerignore`) | **PR #6** aperta il 2026-12-09: <https://github.com/diegorosiglioni/assistente-sicurezza-lavoro/pull/6> (`app/compose-ingest`, `55a4e5a`), revisore Gabriele. In attesa |

#### Branch

- `retrieval/parsing-normattiva` = `origin` (`97e7046`), è la PR #3.
- **`retrieval/chunking`** (locale, da `97e7046`): design (`ba57e21`, `32fc311`), piano (`8e27622`), Task 1
  (`a158a0d`), handoff ottava sessione (`8f0044c`), Task 2 (`0b6e71a`), Task 3 (`a0739e3`), Task 4 (`0c0f2e9`),
  handoff nona sessione (`b7df3ae`), correzioni della revisione finale (`7e70e76`), handoff decima sessione
  (`e1df286`). Pronto per la PR (vedi "Cose da fare", punto 2). Il punto di partenza del branch è **`97e7046`** (non
  `git merge-base main HEAD`, che è `feb2918` e includerebbe tutto il parser della PR #3): una PR verso `main`
  aperta oggi mostrerebbe 38 commit (parser compreso) invece dei ~11 del chunking.
- **`retrieval/indicizzazione`** (locale, non pushato, da `retrieval/chunking` `e1df286`): design (`05413c2`),
  piano (`55b6d78`), handoff undicesima sessione (`b987274`), Task 1 (`247c876`), Task 2 (`b31cecd`), Task 3
  (`c688b7e`), handoff dodicesima sessione (`ae72a5e`), Task 4 (`47bb497`), Task 5 (`58971d6`), handoff
  tredicesima sessione (`e505996`), handoff quattordicesima sessione (`0dca8f1`), **correzioni della revisione
  finale (`0a23ee0`)**, handoff quindicesima sessione (`76141bc`), **design del compito 7 (`1871f91`)**, **piano
  del compito 7 (`0d9c4a5`)**, handoff sedicesima sessione (`c5bf14c`), **Task 1 del compito 7 (`b45a071`)**,
  **correzione dell'attesa (`4519b91`)**, **Task 2 (`56cb835`)**, handoff diciassettesima sessione (`827dcf6`),
  **correzioni della revisione finale del compito 7 (`4abd50f`)**, handoff diciottesima sessione (`4ffbfaa`,
  `77dc32c`), **compito 8**: design in bozza + handoff (`97eae2a`), design rivisto (`5861cb7`), **design approvato
  (`b2d9c94`)**, **piano della fase 1 (`d954acd`)**, handoff ventesima sessione (`bdc441c`, `bea57a9`), **Task 1
  della fase 1 (`cb2ae58`)**, **design dei metadati (`5f6d8f6`)**, **piano dei metadati (`d510573`)**, più il commit
  dell'handoff della ventunesima sessione, **Task 1–3 del piano dei metadati (`4388c21`, `0495c7e`, `b2c641b`)**,
  handoff della ventiduesima sessione (`242182e`, `b6e54f6`), **Task 4–6 dei metadati (`f78b3ce`, `f8aff38`)**,
  **correzioni della revisione finale dei metadati (`6c2c958`)**, **Task 2–3 della fase 1 (`90778ce`, `8a5ec82`)**,
  handoff della ventitreesima sessione (`5975187`), **Task 4 della fase 1 (`4cce648`)**, **correzioni della
  revisione finale della fase 1 (`6122c89`)**, **`127.0.0.1` nei comandi (`68a5bc5`)**, handoff della
  ventiquattresima sessione (`0ca315c`), **minori 3, 4, 7, 8 della fase 1 (`47dd001`)**, **esito della fase 2
  (`82c74ae`)**, handoff della venticinquesima sessione (`2ceb2d1`), handoff della ventiseiesima sessione
  (`316131e`), **design della fase 3 approvato (`a94ed81`)**, **piano della fase 3 (`8a2a758`)**, **Task 1 della fase 3
  (`f9342dd`)**, più il commit dell'handoff della ventisettesima sessione. **Resta locale (opzione 3, confermata da Diego il 2026-12-09)**: la PR della ricerca vera si
  apre dopo il merge della PR #3 e la PR di `chunk.py` (oggi mostrerebbe anche parser e chunking). Revisioni
  finali fatte: compiti 5–6 su `e1df286..e505996`, compito 7 su `c5bf14c..56cb835`.
- **`app/compose-ingest`** = `origin` (`55a4e5a`, da `main` `930b065`, solo `docker-compose.yml` e
  `.dockerignore`): è la **PR #6**, revisore Gabriele.
- **`docs/variabili-embedding`** = `origin` (`f665ff9`, da `main` `930b065`, solo `.env.example`): è la **PR #5**.
  Nota: su `retrieval/indicizzazione` `.env.example` è ancora quello **vecchio** (le variabili nuove arrivano con la
  PR #5).
- `docs/contratto-frammenti` = `origin` (`9b8f527`, da `main`), è la PR #4.
- **`docs/contratto-versione`** (**locale, non pushato**, da `origin/main` `930b065`): `d5ea125`, solo
  `docs/contratti.md` (campo `versione`). PR da aprire con l'ok di Diego; dopo il merge della #4 va in conflitto di
  una riga (tenere entrambe le righe); va unita **con o dopo** la PR del retrieval (su `main` c'è il mock senza
  `versione`): scriverlo nella descrizione.
- Entrambi partono da `feb2918`, **prima** del merge della PR #1: la loro copia di `docs/contratti.md` non ha
  `sezione`/`sezione_nome` né i formati di `id`/`fonte` di `main`. **Il contratto si legge sempre da `main`**:
  `git show origin/main:docs/contratti.md`. (Il 2026-12-08 il design era stato scritto sulla copia vecchia; se ne
  è accorto il revisore, poi corretto.) Dopo il merge della PR #3, fare `git merge origin/main` in
  `retrieval/chunking`.

#### Controllo della repo del 2026-12-08 (inizio decima sessione)

- Nessuna novità (come a inizio nona sessione): `main` a `930b065`; Federica (`agent/mock-chat`) ancora allo
  scheletro iniziale (`6fa0900`); Gabriele fermo a `895b34e` (2026-12-01, solo `app/`, non ci riguarda). PR #3 e
  #4: `MERGEABLE`, nessuna revisione, nessun commento nuovo (sulla #3 solo il commento di Diego del 2026-12-08).
  Revisori in attesa: Federica sulla #3, Federica e Gabriele sulla #4.
- Su PR #1 e #2 GitHub non registra revisioni, solo il merge: per la PR #3 chiedere a Federica "Submit review".

### Correzione dei commi "incollati" (fatta, nella PR #3)

In 4 articoli l'XML lascia commi dentro il comma precedente (verificato su Normattiva): art. 18 (3.1–3.3 nel
c.3), 29 (5, 6, 6-bis, 6-ter, 6-quater, 7 nel c.4), 99 (1.1 nella lettera c del c.1), 211 (2 e 3 nel comma senza
numero, che diventa "1"). Elenco fisso `COMMI_INCOLLATI` + `separa_commi_incollati` in `parse.py`; falsi
positivi lasciati: artt. 139 e 300. Commi 1.102 → **1.114**, nessuno con `numero=None`.

- Design `retrieval/docs/2026-12-08-commi-incollati-design.md`, piano `...-commi-incollati-piano.md`.
- Commit: `2975d52` (funzioni + 10 test unitari), `e7ec1e8` (chiamata in `leggi_articolo` + 6 test sul file
  vero), `fc974fa` (documenti), `90ce40e` (prompt dell'HANDOFF), `97e7046` (minori della revisione).
- **Revisione finale** (revisore separato, sola lettura): nessun critico; 1 importante (prompt dell'HANDOFF
  vecchio, corretto); 6 minori, **4 corretti** su richiesta di Diego (test `test_commi_incollati_testo_conservato`
  "rotto apposta" in due modi, commenti di `Comma.numero` e `_marcatore`, stato del design), il `dict`
  modificabile lasciato. Il revisore ha verificato carattere per carattere che il testo si conserva.
- Registro: `.superpowers/sdd/2026-12-08-commi-incollati-piano/progress.md` (tutte le `Ruling`, tutte minori).

### Chunking: design approvato (`retrieval/docs/2026-12-08-chunk-design.md`)

Leggere il design: qui solo l'essenziale.

- **Articoli**: un frammento per comma (`art73_c4`); nei commi con lettere **uno per lettera** con
  l'introduzione ripetuta (`art2_c1_aa`, fonte "…, comma 1, lettera aa)"); **13 commi** senza lettere oltre il
  limite divisi in parti per frasi (`art19_c1_p2`, fonte del comma; parti successive con `"1. [...]"`); frasi
  più lunghe del limite divise alle virgole, poi tra parole. La lettera a) dell'art. 2 c.1 (1.780) resta intera.
- **Allegati**: blocchi di righe fino al limite (`allIV_p12`, fonte "D.Lgs. 81/2008, Allegato IV", `url` null),
  intestazione `"Allegato IV - {nome}"` (solo `"Allegato IV"` se `nome` è `None`).
- **Esclusi**: 6 articoli abrogati, 7 "COMMA ABROGATO", **9** lettere "SOPPRESSA"/"ABROGATA", Allegato XXXIX,
  7 allegati solo immagini.
- **Limite** `LIMITE_CARATTERI = 1500`, intestazione compresa, in una costante sola (ricontrollare nel compito 5).
- `Frammento` (dataclass `frozen`) con **tutti** i campi del contratto di `main` tranne `punteggio`, **compresi
  `sezione` e `sezione_nome`**; `index.py` userà `asdict`. Funzioni `frammenti_articolo`, `frammenti_allegato`,
  `crea_frammenti(decreto)`; formati in `_id(...)` e `_fonte(...)`. Comando `python -m retrieval.ingest.chunk`
  (`--id`, `--articolo`).
- `url`: `...;81~art{numero senza trattini}` (**verificato su Normattiva**: `~art3bis` apre il 3-bis,
  `~art3-bis` apre l'art. 3).
- Numeri attesi: circa 1.980 frammenti dagli articoli + 325 dagli allegati = circa 2.300.
- Limiti noti per il README: art. 34 c.1 con "1- bis. COMMA ABROGATO …" dentro; annotazioni "PERIODO SOPPRESSO"
  (artt. 51 c.8, 93 c.1, 235 c.3) e "NUMERO SOPPRESSO" (art. 222 c.1, Allegato I-bis); rinvii `(14)`;
  allegati citati per intero.
- **Decisione di Diego (2026-12-08): in parallelo.** La PR sul contratto si apre subito e intanto si scrive
  `chunk.py`; la PR di `chunk.py` va in `main` **solo dopo** l'approvazione del contratto da parte di Federica.

#### PR sul contratto (fatta: PR #4)

Branch `docs/contratto-frammenti` da `main`, solo la tabella "Note sui campi" della sezione 1 (5 righe): `id` di
lettere (`art2_c1_aa`, `art2_c1_b-bis`) e parti (`art19_c1_p2`); `testo` delle lettere preceduto anche
dall'introduzione del comma (aggiunta approvata da Diego, non era nel design); `comma` anche `"3.1"`; `fonte` delle
lettere (`"..., comma 1, lettera aa)"`), le parti con la fonte del comma; `url` `null` per gli allegati. Nessun
campo nuovo, nessun cambio di tipo. Se Federica chiede modifiche: cambiano `_id`/`_fonte` in `chunk.py`.

#### Esecuzione del piano (`retrieval/docs/2026-12-08-chunk-piano.md`)

- Con `superpowers:executing-plans`, **in sessione**, pausa a fine di ogni Task. Registro (ledger):
  `.superpowers/sdd/2026-12-08-chunk-piano/progress.md` (git-ignored): dice quali Task sono `complete`; i brief
  si rigenerano con lo script `task-start` della skill. Nel piano i titoli sono "Task N" (gli script lo
  richiedono; prima erano "Compito N").
- **Task 1 fatto** (`a158a0d`): `Frammento` (14 campi del contratto, `frozen`), `LIMITE_CARATTERI = 1500`,
  sezione "Formati del contratto" con `_id`, `_fonte`, `_url`, `_intestazione_articolo`, `frammenti_articolo`
  (commi, lettere, esclusioni). 11 test in `retrieval/tests/test_chunk.py`; suite 151 verdi.
- **Task 2 fatto** (`0b6e71a`, nona sessione): `raggruppa`, `dividi_in_frasi` (regex `_FINE_FRASE`),
  `dividi_in_parti` (frasi → virgole → parole) e il ramo dei commi oltre il limite (`art19_c1_p2`, `"1. [...] "`).
  9 test del piano + **1 in più**: `test_comma_senza_numero_lungo_resta_intero` (**Ruling**: un comma senza numero
  oltre il limite non si divide, perché le parti avrebbero tutte `id` `art5` e in Qdrant si sovrascriverebbero;
  oggi non succede; test rotto apposta). Sul file vero 13 commi → 30 parti, tutte entro il limite. Suite 161.
- **Task 3 fatto** (`a0739e3`): `_id_allegato`, `_fonte_allegato`, `frammenti_allegato` (righe non vuote,
  `raggruppa(..., "\n")`, `url` e metadati degli articoli `None`), `crea_frammenti`. 7 test; suite 168 (non 167
  come nel piano, per il test in più del Task 2). File vero: 351 blocchi, 47 allegati, 2.322 frammenti.
- **Task 4 fatto** (`0c0f2e9`): `retrieval/tests/test_chunk_decreto.py` (10 test sul file vero, rotti apposta nei
  tre modi del piano, + 4 test di `main`), `main(argv)` con `--id` e `--articolo`, README (sezione "Chunking",
  "Stato"). Suite **182 verdi**.
- **Ledger**: cancellato nella decima sessione, a revisione finita (le sue decisioni sono qui sotto).
- **Revisione finale fatta** (decima sessione), vedi la sezione seguente. `finishing-a-development-branch`:
  Diego ha scelto l'opzione 3, **branch lasciato com'è** (locale, non pushato).

#### Revisione finale di `chunk.py` (decima sessione, 2026-12-08)

Pacchetto `review-package` da `97e7046` a `b7df3ae` (9 commit); **un** revisore separato in sola lettura (Opus),
con piano, design, "Attenzione in revisione", `Ruling` del ledger e contratto da `origin/main` (più la PR #4).
Verdetto: **"Pronto per il merge: sì, con correzioni"**, 0 critici, 1 importante, 6 minori. Il revisore ha
ricontrollato tutti i numeri sul file vero e che il codice segua già i formati della PR #4.

- **Importante (corretto, `7e70e76`)**: con un comma **senza numero** `_id` dà sempre `art5`, quindi (a) un comma
  senza numero **con lettere** dava una lettera per frammento tutte con id `art5`; (b) due commi senza numero nello
  stesso articolo davano due `art5`. In Qdrant il secondo sovrascrive il primo: testo vigente perso in silenzio.
  Oggi non succede, ma il parser lo rende possibile (`parse.py:296-298` lettera isolata attaccata al comma prima;
  `parse.py:308-313` solo un avviso). Correzione approvata da Diego, in due parti:
  - comma senza numero con lettere → **un frammento solo** `art5` con introduzione e tutte le lettere non
    soppresse (stessa logica della `Ruling` del Task 2: il contratto non ha un formato per quelle lettere);
    test `test_comma_senza_numero_con_lettere`;
  - `crea_frammenti` solleva **`ValueError`** con gli id ripetuti (`Counter`); test `test_id_ripetuti_errore`.
    Non viola la regola 5 di `CLAUDE.md`: l'ingestion non è uno strumento dell'agente.
  - Entrambi i test visti fallire prima (`['art5', 'art5']`, `DID NOT RAISE`); suite 182 → **184**.
- **Minori corretti** (decisi da Diego): M1 commento datato su "compito 3"; M2 limiti noti nel README (tagli di
  `art300_c1_p1`, che finisce con `" 3."`, e di `art3_c2` a una virgola; comma senza numero con lettere; id
  ripetuti); M3 `test_nessun_testo_abrogato` controlla **ogni riga** dopo l'intestazione con la regex
  `^(COMMA|LETTERA|NUMERO|PERIODO|ARTICOLO)\s+(SOPPRESS|ABROGAT)`, più larga dei 3 marcatori esclusi (rotto
  apposta: fallisce su `art3_c5`); M4 (conteggio di `_tipo`) risolto dall'importante; M6 parametro `id` →
  `id_frammento`.
- **Minore lasciato**: M5, `python -m retrieval.ingest.chunk nonesiste.xml` finisce con un traceback (come
  `parse.py`).
- **Decisioni (`Ruling`) sui punti che il revisore ha lasciato da parte**: `parse.py` fuori perimetro (PR #3);
  **point id di Qdrant** solo interi o UUID → compito 5 (es. `uuid5` dall'`id`); **token reali** di `art2_c1_a`
  (1.780 caratteri) da verificare col tokenizer nel compito 5; introduzioni lunghe ripetute (art. 70 c.4, 856
  caratteri) da misurare con le query di prova; `--id` con `--articolo` e maiuscole: solo comando di controllo;
  testi vuoti e chiusura dopo le lettere: dipendono dal parser; spazi uniformati nei tagli: voluto.
- **Inciampi della nona sessione** (niente nel codice): un heredoc ha trasformato i `\n` dei test in a capo veri
  (ripristinato e riscritto con Edit); la rottura (c) con `sed` non aveva cambiato niente (vista dal `diff` vuoto,
  rifatta con uno script). Lezione: per sostituzioni con `\n` o virgolette usare Edit o uno script `.py`.
- **Precisazioni del piano** (dai dati, sezione 8 del design), approvate con il piano: regex delle frasi che
  taglia anche prima di un marcatore di lettera (`; b) verificare`), così le frasi oltre il limite sono 2 (artt. 3
  c.2 e 11 c.4-bis); stesso spazio per tutte le parti (calcolato con `"[...] "`); comma indivisibile = frammento
  normale senza `_p1`; allegati **351** blocchi (non ~325), totale circa 2.320.

### Revisioni del parser (2026-12-01)

**Prima revisione**: problema critico `((20))` dell'art. 138 c.2, corretto con la regola "un rinvio rimanda a
una nota che esiste". **Seconda revisione**: "Pronto per il merge: Sì". Artt. 37 e 138 identici a Normattiva.

#### Minori rimasti (decisi con Diego)

- Rinvii a nota tra parentesi **singole**, es. `"... salute. (14)"` (18 nei commi, 4 negli allegati): branch
  piccolo a parte, con prima l'analisi dei dati (un `(1)` può essere testo vero). Non blocca `chunk.py`.
- 40 spazi prima della punteggiatura e 9 `...` da `((...))`: **lasciati**.

### Cose da fare, in ordine

1. `git fetch`: novità di Federica e Gabriele, stato delle PR #3, #4, #5 e **#6** (revisioni? commenti?).
2. ~~Revisione finale di `chunk.py`~~: **fatta** (decima sessione, vedi sopra). Resta la **PR di `chunk.py`**,
   quando la PR #3 è unita e la #4 approvata: `git merge origin/main` in `retrieval/chunking` (vedi punto 8),
   suite verde, push e PR verso `main` (solo con l'ok **esplicito** di Diego). Se Federica chiede modifiche alla
   PR #4, cambiano `_id`/`_fonte` in `chunk.py` (e i test). Decidere con Diego se, nel frattempo, conviene una
   PR "a pila" con base `retrieval/parsing-normattiva` (mostra solo i commit del chunking).
3. Se le PR restano ferme: ricordare a Federica (e Gabriele per la #4) le revisioni, solo con l'ok di Diego.
4. **Compiti 5 e 6: piano chiuso** (correzioni fatte nella quindicesima sessione, `0a23ee0`; Ruling e minori
   rimandati già elencati a Diego; `retrieval/indicizzazione` resta locale, opzione 3). Restano, in ordine:
   a. ~~Decisione sulle correzioni e giro di correzioni~~: **fatti** (M2, M8, minori 1, 2, 5).
   b. ~~PR di `docs/variabili-embedding`~~: **fatta**, PR #5 (sedicesima sessione). Seguire revisioni e commenti.
   c. ~~Cancellare la cartella del piano~~: **fatto**.
   d. ~~Compito 7: eseguire il piano~~: **fatto** (diciassettesima sessione, Task 1–3 `complete`, PR #6).
   e. ~~Revisione finale del compito 7~~: **fatta** (diciottesima sessione, `4abd50f`; opzione 3; cartella del
      piano cancellata).
   f. Seguire la PR #6 (Gabriele): se chiede modifiche, si cambiano su `app/compose-ingest`.
   g0. ~~Versione e modello nei metadati~~: **fatto** (ventitreesima sessione, piano chiuso). Resta la PR di
      `docs/contratto-versione` (solo con l'ok di Diego; vedi "Branch").
   g. **Compito 8 + reranker** (in corso): design **`retrieval/docs/2026-12-09-valutazione-ricerca-design.md`**
      (percorso in 4 fasi e regole fisse del confronto, **approvato**).
      - ~~Fase 1~~: **chiusa** (ventiquattresima sessione: Task 1–4, revisione finale, correzioni `6122c89`,
        cartella del piano cancellata; ~~2,7 s per ricerca~~: spiegati, `127.0.0.1` in `68a5bc5`).
      - ~~Minori rimandati della fase 1~~: **decisi** (venticinquesima sessione): 3, 4, 7, 8 corretti in `47dd001`;
        resta il 9 (e la frase del README sul client Qdrant).
      - **Messaggio per Federica** (§3.1–3.2 di `valutazione-ricerca.md`): **rimandato da Diego** a più avanti
        (dopo la fase 4: l'avviso sull'Allegato XXI potrebbe cambiare). Mostrarlo a Diego prima, mandarlo solo con
        il suo ok.
      - ~~Fase 2~~: **chiusa** (`82c74ae`, design §10 "Fase 2: esito"): LM Studio no, `llama-server` sì (build
        Vulkan in `C:\Users\diegorosiglioni\llama.cpp\b12977-vulkan\`, comando di avvio nella venticinquesima
        sessione); esperimento misurato (decisione di Diego).
      - **Fase 3** (in corso): ~~decisioni~~ (50 candidati, `SERVIZIO_NON_DISPONIBILE`), ~~design scritto~~,
        ~~revisore separato~~: **fatti** (ventiseiesima sessione); ~~design approvato~~ (`a94ed81`), ~~piano~~
        (`retrieval/docs/2026-12-11-reranker-piano.md`, `8a2a758`), ~~Task 1~~ (`f9342dd`): **fatti** (ventisettesima
        sessione). **Prossimo: Task 2** (riordino in `cerca_normativa`), poi Task 3 e 4, con executing-plans in
        sessione, pausa a fine Task, TDD; ledger `.superpowers/sdd/2026-12-11-reranker-piano/progress.md`. Serve
        `llama-server` acceso solo al Task 4 (Passi 4–5). Poi revisione finale (revisore separato in sola lettura)
        e cancellazione della cartella del piano.
      - Fase 4: misura `reranker` + `base` rilanciata lo stesso giorno, stesso indirizzo (`127.0.0.1`); punteggi
        del reranker a 2 decimali come `_cerca`; confronto nel commento; scelta di Diego (tenere o no il reranker,
        soglia definitiva).
   h. Quando arriva la PR della ricerca vera: decidere con Diego se correggere prima i minori rimandati del
      compito 7 (soprattutto 1 e 5, poco costosi).
5. Branch piccolo per i rinvii a parentesi singole.
6. *(Domande di verifica: spostate in `retrieval/docs/domande-verifica.md`.)*
7. **Decisione aperta**: spuntare la riga 23 di `docs/requisiti.md` (file condiviso, PR a parte).
8. Dopo il merge della PR #3: cancellare `.superpowers/sdd/2026-11-30-mock-cerca-normativa-piano/`,
   `.superpowers/sdd/2026-12-01-parse-piano/`, `.superpowers/sdd/2026-12-08-commi-incollati-piano/`; poi
   `git merge origin/main` in `retrieval/chunking`. (Il ledger del chunking è già stato cancellato.)

#### Minori rimandati dal mock (servono per la `cerca_normativa` vera)

- ~~Manca un `try/except` di sicurezza attorno a tutta `cerca_normativa`~~: **fatto** nel Task 3 (`c688b7e`).
- La query viene restituita anche se non è serializzabile in JSON (ancora aperto: minore 7 della revisione
  finale, rimandato).

#### Minori rimandati dalla revisione finale di indicizzazione e ricerca (quindicesima sessione)

- 3: `index.py` cancella la collezione prima di sapere se l'embedding funziona (calcolare il primo lotto prima).
- 4: `embedding.py` non rileva indici ripetuti nella risposta (`[0, 0]`).
- 6: README: un'ingestion fallita a metà lascia una collezione parziale servita in silenzio (compito 7).
- 7: query non serializzabile in JSON (vedi sopra).
- Nuovo: un `EMBEDDING_MODEL` sbagliato non viene segnalato (LM Studio usa il modello caricato; confrontare il
  campo `model` della risposta).
- ~~Da riprendere nel compito 7: healthcheck di Qdrant / `depends_on`, `extra_hosts` (Gabriele), minore 6~~:
  **fatti** (attesa in `index.py`; `extra_hosts` nella PR #6; minore 6 scritto nel README "Con Docker").

#### Minori rimandati dalla revisione finale del compito 7 (diciottesima sessione)

- 1: Python è il PID 1 del container e ignora SIGTERM: `docker compose stop` o Ctrl+C durante l'ingestion
  aspettano 10 s prima del SIGKILL (dati salvi: il rilancio rifà la collezione). Rimedio: `STOPSIGNAL SIGINT` nel
  `retrieval/Dockerfile` (verifica solo con Docker: tempo di stop prima/dopo).
- 2: `QDRANT_URL` malformato (senza `http://`) → 30 s di attesa e "Qdrant non pronto" invece di un errore di
  configurazione.
- 5: nessun test che `main` legga le variabili **prima** di `attendi_qdrant` (Attenzione 1 del piano): con
  `EMBEDDING_BASE_URL` mancante, un `attendi_qdrant` finto che solleva `AssertionError`.
- 6: nel piano del compito 7 restano blocchi di codice con `TENTATIVI_QDRANT` (superati dalla nota di modifica).
- 7: `retrieval/requirements.txt` non fissa le versioni (`qdrant-client>=1.12`, `httpx>=0.27`).

#### Minori rimandati dalla revisione finale dei metadati (ventitreesima sessione)

- 2: ordine dei merge: la PR del contratto (`versione`) va unita con o dopo la PR del retrieval (su `main` c'è il
  mock senza `versione`); scriverlo nella descrizione della PR, più il conflitto di una riga con la #4.
- 3: `conftest.py:105` usa `_AMBIENTE_ORIGINALE["EMBEDDING_MODEL"]` senza `strip()`: con uno spazio finale i test
  sul sistema vero si saltano con un motivo fuorviante ("metadati diversi").
- 5: `search.py` fa `collection_exists` + `get_collection` + `query_points`: i primi due si possono unire (un
  `get_collection` con il 404 tradotto in "inesistente"); oggi più leggibile così.
- **Per Federica** (dal "lasciato fuori" del revisore): il suo `mcp_server` deve installare
  `retrieval/requirements.txt` (`qdrant-client` ≥ 1.16), altrimenti ogni ricerca dà `SERVIZIO_NON_DISPONIBILE`.

#### Minori rimandati dalla revisione finale della valutazione (fase 1, ventiquattresima sessione)

- ~~3, 4, 7, 8~~: **corretti** in `47dd001` (venticinquesima sessione).
- 9: il client Qdrant di `controlla_servizi` non viene chiuso (nessun effetto pratico).
- Dal revisore: la frase dei "Limiti noti" del README sul client Qdrant in cache ora ha il numero (~210 ms su
  ~650 ms per ricerca): aggiornarla quando si tocca quella parte.

### Squadra

- Federica (agente, MCP, registro): ha unito PR #1 e #2 senza revisione registrata; revisore delle PR #3 e #4. Il suo branch `agent/mock-chat` è ancora lo scheletro iniziale.
- Gabriele (app): `origin/app/mock-interfaccia` a `895b34e` (agente finto, test, domande di prova).
- Le modifiche a `docs/` (file condivisi) passano da una PR separata.

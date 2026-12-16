# Domande doppie: regola sulle parti incomplete (design)

Data: 2026-12-15. Seguito di [`2026-12-15-domande-doppie-design.md`](2026-12-15-domande-doppie-design.md).
Approccio scelto da Diego in chat ("la regola nel codice"); domande e attesi approvati in chat ("approvo le domande
e gli attesi, continua"). Domande **congelate** con il commit di questo file, prima di qualunque prova.

## Perché

La misura del Task 5 (piano `2026-12-15-domande-doppie-piano.md`) dà +5 sulle 12 doppie (1 → 6 coperte entro 3) ma
**non passa il criterio 2**: MRR dei casi fissi in forma agente −0,104 (soglia 0,083) e delle 30 estese in forma
utente −0,045 (soglia 0,033). Le cause, viste nei giudizi del modello:

1. **la seconda parte dipendente non viene completata** quando è una frase a sé ("Le macchine dell'officina vanno
   controllate? / **Ogni quanto?**", E02 "**Che requisiti servono?**"; anche le 3 domande "con la precedente":
   "Ogni quanto?", "Chi lo firma?", "E i dirigenti?"); cercata da sola, porta frammenti a caso;
2. **domande singole tagliate**: "Quali sono gli obblighi del datore di lavoro? / **che non può delegare?**",
   "**Elena Conti è RLS:** / ha diritto…", "Stefano Bruno… a norma? / **con la marcatura CE?**".

## Obiettivi, non obiettivi, anti-obiettivi

- **Obiettivo**: le parti che non si capiscono da sole non devono più prendere posti con una ricerca "a vuoto".
- **Non obiettivi**: cambiare il prompt (resta il prompt D); un modello diverso; cambiare `_scegli_a_turno`.
- **Anti-obiettivi**: misurare il miglioramento sulle stesse domande da cui è nata la regola (la misura che decide
  è sulle domande nuove); una regola che non si spiega in una frase.

## Approcci considerati

| Approccio | Pro | Contro |
|---|---|---|
| **A. Regola nel codice sulle parti incomplete** (scelto) | deterministica, testabile, si spiega in una frase; il danno è limitato (la domanda intera, cioè la ricerca di oggi, resta tra le liste) | sulle doppie dipendenti guadagna meno di una parte riscritta bene |
| B. Prompt nuovo (riscrivere sempre il soggetto; "una frase sola è singola") | se funziona, parti complete | 4 versioni nel Task 2 hanno spostato l'errore altrove; il 7B copia gli esempi |
| C. Modello più grande solo per la divisione (`gemma-4-26b`) | probabilmente parti migliori | variabile nuova, più memoria, più secondi a ricerca (criterio 3 a rischio) |

## La regola (fissata prima della misura)

Una parte è **incompleta** se vale almeno una di queste:

- ha **meno di 4 parole** (`len(parte.split()) < 4`: stessa soglia di `PAROLE_MINIME_DOMANDA` dell'agente, che
  sotto le 4 parole considera una domanda non autonoma);
- **comincia con una lettera minuscola** (è il seguito di una frase tagliata: "che non può delegare?");
- **finisce con ":"** (è l'inizio di una frase tagliata: "Elena Conti è RLS:").

Per una parte incompleta si cerca con la **domanda intera** al suo posto. Poi i doppioni si tolgono come oggi: se
tutte le parti sono incomplete restano meno di 2 ricerche diverse e si fa la ricerca di oggi.

Esempio: "Le macchine dell'officina vanno controllate? Ogni quanto?" → ricerche "Le macchine dell'officina vanno
controllate?" e la domanda intera (non "Ogni quanto?").

**Dove**: in `retrieval/divisione.py`, applicata da `dividi` sulle parti già pulite (`_pulisci`), così la usano
allo stesso modo `cerca_normativa` (`search._parti`), la misura (`valuta.ricerca_doppie`) e i giudizi
(`doppie.py --giudizi`, che mostreranno le parti dopo la regola). Prompt, schema, `_scegli_a_turno` e interruttore
non cambiano.

## Domande nuove (congelate)

Argomenti non presenti in `retrieval/valutazione/casi.py`; attesi verificati sul testo dei frammenti (prefissi di
`id`, stessa regola di `Caso.attesi`). Argomenti vicini a casi esistenti, ma con articoli diversi: chimici (P04 ~
D09), demolizione (S05, P08 ~ E27), elettrico (S03, S10 ~ M03).

### 8 doppie (P01–P08)

| Codice | Domanda | Attesi parte 1 | Attesi parte 2 |
|---|---|---|---|
| P01 | Quali titoli deve avere il medico competente? Si possono usare come luogo di lavoro i locali sotterranei? | art38_c1 | art65_c1, art65_c2 |
| P02 | Cosa bisogna controllare prima di far entrare un operaio in una fogna o in un pozzo nero? Il cantiere deve essere recintato? | art66_c1 | art109_c1 |
| P03 | Quanti rappresentanti dei lavoratori per la sicurezza servono in un'azienda con 300 dipendenti? Chi deve proteggere gli edifici dai fulmini? | art47_c7_b | art84_c1 |
| P04 | I lavoratori esposti ad agenti chimici pericolosi devono fare la sorveglianza sanitaria? Con che frequenza? | art229_c1 | art229_c2_b |
| P05 | Bisogna informare i lavoratori sui rischi? E se sono stranieri? | art36_c1_a, art36_c2_a | art36_c4 |
| P06 | Prima di lavorare su un tetto cosa si deve verificare? E se la resistenza non è sicura? | art148_c1 | art148_c2 |
| P07 | Come devono essere le porte dei locali di lavoro e chi deve valutare i rischi delle radiazioni ottiche artificiali? | allIV_p15, allIV_p16, allIV_p17 | art216_c1 |
| P08 | Entro quanto tempo va comunicato un infortunio all'INAIL e chi deve sorvegliare i lavori di demolizione? | art18_c1_r | art151_c1 |

P01–P03: due "?" con parti indipendenti; P04–P06: seconda parte dipendente in una frase a sé (P05 "E se sono
stranieri?" ha 4 parole e la maiuscola: la regola **non** la prende); P07–P08: una frase sola con "e".

### 15 singole (S01–S15)

| Codice | Domanda | Attesi |
|---|---|---|
| S01 | I luoghi di lavoro devono essere accessibili ai lavoratori disabili? | art63_c2 |
| S02 | Chi deve occuparsi della pulizia e della manutenzione dei luoghi di lavoro? | art64_c1_c, art64_c1_d |
| S03 | Luca Esposito fa lavori elettrici in officina: da quali rischi lo deve proteggere il datore di lavoro? | art80_c1 |
| S04 | Si possono lasciare i materiali sul bordo di uno scavo? | art120_c1 |
| S05 | Il materiale che viene dalla demolizione si può buttare dall'alto? | art153_c1 |
| S06 | Cosa deve garantire il modello di organizzazione e di gestione della sicurezza? | art30_c1 |
| S07 | Il servizio di prevenzione e protezione può essere affidato a una società esterna? | art31_c1 |
| S08 | Nelle visite mediche si controlla anche se il lavoratore beve alcol o usa droghe? | art41_c4 |
| S09 | Il medico competente può fare una visita per sapere se una lavoratrice è incinta? | art41_c3_b |
| S10 | Gli impianti elettrici vanno controllati periodicamente? | art86_c1 |
| S11 | In magazzino d'inverno fa molto freddo. Che temperatura deve esserci nei locali di lavoro? | allIV_p23, allIV_p24 |
| S12 | Anna Ricci è appena stata assunta: la formazione sulla sicurezza si fa durante l'orario di lavoro? | art37_c12 |
| S13 | Quando un ponteggio deve avere un progetto? | art133_c1 |
| S14 | Che cosa sono gli organismi paritetici? | art2_c1_ee, art51 |
| S15 | Il medico competente deve visitare gli ambienti di lavoro? | art25_c1_l |

Forme: domanda semplice; "e" dentro un solo argomento (S02, S08); nome e due punti (S03, S12); relativa (S05);
contesto e domanda (S11).

## Misura e criterio

Stesse definizioni del design di partenza (copertura = ogni parte con un atteso entro i primi 3; si riporta anche
entro 5). Base = ricerca di oggi sulle stesse domande. **Accesa nella demo solo se passa tutti e due:**

1. **Domande nuove** (quelle che decidono, mai viste dalla regola):
   - copertura delle 8 doppie: **almeno +2** rispetto alla base;
   - 15 singole: al massimo **1 caso in meno** nei primi 5 e MRR non peggiore del valore di un caso (1/15 ≈ 0,067);
   - tempo medio per ricerca **al massimo ~10 s in più**.
2. **Domande vecchie** (rimisurate con la regola: le 12 doppie M01–M12, i casi fissi in forma utente e agente, le 30
   estese): il criterio del design di partenza, invariato. Qui la regola è "vista", quindi passare è necessario ma
   non basta; non passare la esclude.

Si contano anche, per informazione, le singole nuove che la divisione cambia (parti dopo la regola).

## Lasciato a chi costruisce

Nomi delle liste nuove in `casi.py` e come `doppie.py` sceglie fra domande vecchie e nuove; test della regola
(casi limite: tutte le parti incomplete, parte incompleta uguale alla domanda, spazi); nomi dei file di risultato.

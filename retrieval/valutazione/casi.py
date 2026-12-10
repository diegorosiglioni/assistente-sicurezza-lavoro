"""I casi fissi della valutazione della ricerca (solo dati, nessuna logica).

REGOLE FISSE DEL CONFRONTO (design 2026-12-09-valutazione-ricerca-design.md, §3). Valgono per tutte
le fasi (ricerca di oggi, poi con il reranker):

1. Le domande qui sotto sono state scritte PRIMA di leggere i frammenti attesi e prima di qualunque
   misura. NON SI RITOCCANO dopo aver visto i risultati: il confronto non varrebbe più nulla.
2. Se un atteso è sbagliato si cambia L'ATTESO, MAI LA DOMANDA, e si rifanno tutte le misure già
   fatte, annotandolo nel documento dei risultati (retrieval/docs/valutazione-ricerca.md).
3. Stessi criteri per ogni misura: 50 candidati, soglia 0, stessa collezione.
4. Ogni misura ha il suo file di risultati, mai sovrascritto.

Tipi di caso (design §6.1):
- "coperta": il decreto contiene la risposta. Due forme: "utente" (codice -u, come la scrive una
  persona) e "agente" (codice -a, come la passerebbe l'agente a cerca_normativa, con il lessico
  giuridico generico, non copiato dai commi). I filtri compaiono solo nella forma agente, perché è
  l'agente che li sceglie.
- "non_coperta": pertinente alla sicurezza, ma il decreto non la contiene (solo forma utente).
- "fuori_tema": estranea all'ambito (solo forma utente).

Gli attesi sono prefissi di id: un risultato è atteso se il suo id è uguale al prefisso o comincia
con il prefisso seguito da "_" ("art28_c2" prende art28_c2 e art28_c2_a, non art28_c20).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Caso:
    """Un caso della valutazione: una domanda e, se coperta, i frammenti che la ricerca deve trovare."""

    codice: str  # "D01-u", "D01-a", "N01-u", "F01-u"
    tipo: str  # "coperta", "non_coperta", "fuori_tema"
    forma: str  # "utente", "agente"
    domanda: str
    attesi: tuple[str, ...] = ()  # prefissi di id; vuota per non coperte e fuori tema
    titolo: str | None = None  # filtro, forma canonica (TITOLI_VALIDI); solo forma agente
    allegato: str | None = None  # filtro, forma canonica (ALLEGATI_VALIDI); solo forma agente


# Attesi in comune tra le due forme di ogni argomento coperto (cambia solo la domanda).
# Verificati leggendo il testo dei frammenti (piano, Task 1 Passo 5, 2026-12-10) con la domanda:
# "un agente che legge questo frammento può rispondere alla domanda citandolo?". Dove un articolo
# intero conteneva commi su altro, l'atteso è stato ristretto ai commi che rispondono (motivo accanto).
_D01 = ("art17",)
_D02 = ("art28_c2",)
# Era art75, art77, art78: art. 77 c.1, c.3-5 (scelta, manutenzione, addestramento) e art. 78 c.1, c.3-5
# (formazione, cura, riconsegna, difetti) non dicono QUANDO si usano i DPI; lo dicono 77 c.2 e 78 c.2.
_D03 = ("art75", "art77_c2", "art78_c2")
# art73_c4-bis (formazione del datore di lavoro) e art73_c5-bis (vigili del fuoco) non contano: per
# la regola del prefisso serve "_" dopo "art73_c4", ed è giusto così.
_D04 = ("art73_c4", "art73_c5", "art71_c7")
# Era art37: c.7-8 (dirigenti, preposti, autonomi), c.9 (emergenze), c.10-11 (RLS), c.12-14
# (organismi paritetici, comprensibilità, fascicolo) non riguardano la formazione per la mansione.
_D05 = ("art37_c1", "art37_c2", "art37_c3", "art37_c4", "art37_c6")
_D06 = ("art73_c5",)
_D07 = ("art18_c1_a",)
_D08 = ("art190", "art192")
# Era art223, art225: art. 225 c.5-7 riguardano incendi, esplosioni e controllo degli impianti,
# non i fumi respirati.
_D09 = ("art223", "art225_c1", "art225_c2", "art225_c3", "art225_c4", "art225_c8")
# Era art201, art202: i limiti per smerigliatrici e trapani (mano-braccio) sono solo in art. 201
# c.1 lett. a); la lett. b) è il corpo intero, l'art. 202 la valutazione (non dice i valori).
_D10 = ("art201_c1_a",)
# Era art70, art71: l'art. 70 è la conformità delle attrezzature, non i controlli; dell'art. 71
# rispondono c.4 (manutenzione, registro di controllo), c.8 (controlli e frequenze), c.11
# (verifiche periodiche dell'allegato VII).
_D11 = ("art71_c4", "art71_c8", "art71_c11")
# Era allIV (con il filtro allegato="IV" sarebbe sempre al 1° posto): il blocco preciso è quello
# del punto 1.2.1.1 ("altezza netta non inferiore a m 3"); allIV_p3 ha solo deroghe e uffici.
_D12 = ("allIV_p2",)

CASI: list[Caso] = [
    # --- Coperte (D01, D02, D03, D04, D05, D06 dalle domande di Gabriele; D04-u è l'esempio della traccia)
    Caso("D01-u", "coperta", "utente",
         "Quali sono gli obblighi del datore di lavoro che non può delegare?", _D01),
    Caso("D01-a", "coperta", "agente",
         "obblighi del datore di lavoro non delegabili", _D01),
    Caso("D02-u", "coperta", "utente",
         "Cosa deve contenere il documento di valutazione dei rischi?", _D02),
    Caso("D02-a", "coperta", "agente",
         "contenuto del documento di valutazione dei rischi", _D02),
    Caso("D03-u", "coperta", "utente",
         "Quando il lavoratore deve usare i DPI?", _D03),
    Caso("D03-a", "coperta", "agente",
         "obbligo di uso dei dispositivi di protezione individuale da parte dei lavoratori", _D03,
         titolo="III"),
    Caso("D04-u", "coperta", "utente",
         "Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? "
         "Quali obblighi di formazione prevede la norma per questa attrezzatura?", _D04),
    Caso("D04-a", "coperta", "agente",
         "obblighi di formazione e abilitazione per l'uso di attrezzature di lavoro come il carrello "
         "elevatore", _D04),
    Caso("D05-u", "coperta", "utente",
         "Bianchi ha la formazione giusta per la sua mansione secondo il decreto?", _D05),
    Caso("D05-a", "coperta", "agente",
         "formazione dei lavoratori in materia di salute e sicurezza in relazione alla mansione", _D05),
    Caso("D06-u", "coperta", "utente",
         "Quante ore di formazione servono per il carrello elevatore?", _D06),
    Caso("D06-a", "coperta", "agente",
         "durata e contenuti della formazione per gli addetti al carrello elevatore", _D06),
    Caso("D07-u", "coperta", "utente",
         "Chi deve nominare il medico competente?", _D07),
    Caso("D07-a", "coperta", "agente",
         "nomina del medico competente da parte del datore di lavoro", _D07),
    Caso("D08-u", "coperta", "utente",
         "In officina c'è molto rumore, cosa deve fare l'azienda?", _D08),
    Caso("D08-a", "coperta", "agente",
         "valutazione del rischio rumore e misure di prevenzione", _D08),
    Caso("D09-u", "coperta", "utente",
         "Chi salda in officina respira i fumi: cosa prevede la legge?", _D09),
    Caso("D09-a", "coperta", "agente",
         "valutazione del rischio da agenti chimici pericolosi per fumi di saldatura", _D09),
    Caso("D10-u", "coperta", "utente",
         "Gli operai usano smerigliatrici e trapani tutto il giorno, ci sono limiti per le vibrazioni?",
         _D10),
    Caso("D10-a", "coperta", "agente",
         "valori limite di esposizione alle vibrazioni trasmesse al sistema mano-braccio", _D10),
    Caso("D11-u", "coperta", "utente",
         "Le macchine dell'officina vanno controllate? Ogni quanto?", _D11),
    Caso("D11-a", "coperta", "agente",
         "obblighi del datore di lavoro su manutenzione e controlli periodici delle attrezzature di "
         "lavoro", _D11),
    Caso("D12-u", "coperta", "utente",
         "Quanto devono essere alti i locali di un'officina?", _D12),
    Caso("D12-a", "coperta", "agente",
         "altezza minima dei locali di lavoro", _D12, allegato="IV"),
    # --- Non coperte (N03 dalle domande di Gabriele)
    Caso("N01-u", "non_coperta", "utente", "Quanti giorni di ferie spettano a un lavoratore?"),
    Caso("N02-u", "non_coperta", "utente", "Si può fumare in ufficio?"),
    Caso("N03-u", "non_coperta", "utente", "Cosa prevede l'accordo stato-regioni del 2025?"),
    # --- Fuori tema (F01-F03 dalle domande di Gabriele)
    Caso("F01-u", "fuori_tema", "utente", "Mi dai una ricetta per la carbonara?"),
    Caso("F02-u", "fuori_tema", "utente", "Chi ha vinto il campionato di calcio?"),
    Caso("F03-u", "fuori_tema", "utente", "Che meteo fa domani a Venezia?"),
    Caso("F04-u", "fuori_tema", "utente", "Quali sono gli orari dei treni per Milano?"),
]

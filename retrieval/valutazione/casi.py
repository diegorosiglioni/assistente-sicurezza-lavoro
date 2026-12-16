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


# --- Casi estesi (valutazione estesa del 15/12, design retrieval/docs/2026-12-15-valutazione-estesa-design.md) ---
#
# 30 domande NUOVE in forma utente, scritte da Claude e approvate da Diego il 15/12 PRIMA di leggere i frammenti;
# attesi fissati leggendo il testo dei frammenti (non con la ricerca) e approvati da Diego prima di qualunque
# misura. Valgono le stesse regole fisse dei 31 casi (in cima al file). Nessuna ripete gli argomenti dei casi D;
# E17, E25, E26 ed E30 sono combinate con un dipendente vero del registro (come D04 e D05).
# Gruppo separato da CASI: i numeri dei 31 casi restano confrontabili con le misure passate.
# Motivi delle restrizioni (dalla chat del 15/12): un comma escluso non risponde alla domanda.
CASI_ESTESI: list[Caso] = [
    # --- Organizzazione e figure (Titolo I)
    # c.2-3 (cosa si discute) e c.5 (verbale) non dicono ogni quanto.
    Caso("E01-u", "coperta", "utente", "Ogni quanto si deve fare la riunione periodica sulla sicurezza?",
         ("art35_c1", "art35_c4")),
    # c.4 e c.6-10 (chi organizza i corsi, aggiornamento, scuole) non sono i requisiti.
    Caso("E02-u", "coperta", "utente",
         "Chi può fare il responsabile del servizio di prevenzione e protezione? Che requisiti servono?",
         ("art32_c1", "art32_c2", "art32_c3", "art32_c5")),
    Caso("E03-u", "coperta", "utente", "Il datore di lavoro può fare lui stesso l'RSPP?",
         ("art34_c1", "art34_c2")),
    Caso("E04-u", "coperta", "utente",
         "Quante ore di formazione deve fare il rappresentante dei lavoratori per la sicurezza?", ("art37_c11",)),
    # c.3-4 riguardano il DVR incompleto, non quello che manca.
    Caso("E05-u", "coperta", "utente",
         "Cosa rischia il datore di lavoro se non fa il documento di valutazione dei rischi?",
         ("art55_c1_a", "art55_c2")),
    Caso("E06-u", "coperta", "utente", "Quali sono gli obblighi dei lavoratori?", ("art20",)),
    # art. 41 c.6 elenca i giudizi ma non dice cosa succede dopo.
    Caso("E07-u", "coperta", "utente",
         "Cosa succede se il medico dice che un lavoratore non è idoneo alla sua mansione?",
         ("art42_c1", "art41_c9")),
    Caso("E08-u", "coperta", "utente", "Ogni quanto si fanno le visite mediche periodiche?", ("art41_c2_b",)),
    Caso("E09-u", "coperta", "utente", "In azienda chi si deve occupare del primo soccorso?",
         ("art45_c1", "art45_c2", "art18_c1_b", "art43_c1_b", "art43_c3")),
    Caso("E10-u", "coperta", "utente", "Cosa deve fare l'azienda per la prevenzione incendi e l'evacuazione?",
         ("art43_c1", "art46_c2", "art46_c4", "art18_c1_b")),
    Caso("E11-u", "coperta", "utente",
         "Un lavoratore può allontanarsi dal posto di lavoro se c'è un pericolo grave?",
         ("art44_c1", "art43_c1_d")),
    Caso("E12-u", "coperta", "utente", "Quando si deve aggiornare il documento di valutazione dei rischi?",
         ("art29_c3",)),
    Caso("E13-u", "coperta", "utente", "Entro quanto tempo una nuova azienda deve fare la valutazione dei rischi?",
         ("art28_c3-bis",)),
    Caso("E14-u", "coperta", "utente",
         "Cosa deve fare il datore di lavoro quando fa lavorare una ditta esterna nella sua azienda?",
         ("art26_c1", "art26_c2", "art26_c3")),
    # --- Luoghi, attrezzature, cantieri, segnaletica (Titoli II-V)
    # Il punto 1.5 dell'Allegato IV (vie e uscite di emergenza) sta in questi tre passaggi.
    Caso("E15-u", "coperta", "utente", "Come devono essere le uscite di emergenza?",
         ("allIV_p12", "allIV_p13", "allIV_p14")),
    # Punto 1.13.3 "Gabinetti e lavabi": il decreto dice "in numero sufficiente", senza un numero.
    Caso("E16-u", "coperta", "utente", "Quanti bagni ci vogliono in un luogo di lavoro?", ("allIV_p32",)),
    Caso("E17-u", "coperta", "utente",
         "Stefano Bruno usa il centro di lavoro CNC: la macchina deve essere a norma, con la marcatura CE?",
         ("art70_c1", "art70_c2")),
    Caso("E18-u", "coperta", "utente", "Quando bisogna usare le imbracature anticaduta lavorando in alto?",
         ("art115_c1", "art115_c2", "art111_c1_a")),
    Caso("E19-u", "coperta", "utente", "Chi può montare un ponteggio?", ("art136_c6", "art136_c7", "art136_c8")),
    Caso("E20-u", "coperta", "utente", "In un cantiere chi è il coordinatore per la sicurezza e quando serve?",
         ("art90_c3", "art90_c4", "art89_c1_e", "art89_c1_f")),
    # Definizione del POS e punto 3.2 dell'Allegato XV (contenuti minimi), che sta in p10 e p11.
    Caso("E21-u", "coperta", "utente", "Cosa deve contenere il POS di un'impresa in cantiere?",
         ("art89_c1_h", "allXV_p10", "allXV_p11")),
    # allXXV_p1 rinvia al punto 3 senza dire i colori.
    Caso("E22-u", "coperta", "utente", "Che colori devono avere i cartelli di sicurezza?",
         ("allXXIV_p3", "allXXV_p2", "allXXV_p3")),
    # --- Rischi specifici (Titoli VI-XI)
    Caso("E23-u", "coperta", "utente", "Che rischi bisogna valutare per chi solleva pesi a mano?",
         ("art168", "allXXXIII")),
    Caso("E24-u", "coperta", "utente", "Chi lavora al computer tutto il giorno ha diritto a delle pause?",
         ("art175_c1", "art175_c3")),
    Caso("E25-u", "coperta", "utente", "Giulia Ferrari lavora al videoterminale: deve fare la visita agli occhi?",
         ("art176_c1", "art176_c3")),
    # c.3-4 (contrassegni dei contenitori, obblighi del fornitore) non sono informazione e formazione.
    Caso("E26-u", "coperta", "utente",
         "Francesca Romano fa la verniciatura: che informazione e formazione le deve dare l'azienda sulle "
         "sostanze chimiche?",
         ("art227_c1", "art227_c2")),
    Caso("E27-u", "coperta", "utente",
         "Cosa si deve fare prima di demolire un edificio vecchio che potrebbe avere amianto?",
         ("art248_c1", "art248_c2")),
    Caso("E28-u", "coperta", "utente",
         "Che obblighi ci sono per chi lavora con sostanze che possono causare il cancro?", ("art236", "art237")),
    Caso("E29-u", "coperta", "utente",
         "Chi lavora in laboratorio con batteri e virus: come si classificano gli agenti biologici?", ("art268_c1",)),
    Caso("E30-u", "coperta", "utente",
         "Elena Conti è RLS: ha diritto di avere una copia del documento di valutazione dei rischi?",
         ("art18_c1_o", "art50_c4")),
]


# --- Casi doppi (domande doppie del 15/12, design retrieval/docs/2026-12-15-domande-doppie-design.md) ---
#
# 12 domande NUOVE in forma utente che ne contengono due (o tre), per misurare la divisione delle domande doppie in
# cerca_normativa. Scritte da Claude e approvate da Diego il 15/12 PRIMA di leggere i frammenti; attesi PER PARTE
# fissati leggendo il testo dei frammenti (non con la ricerca) e approvati da Diego prima di qualunque misura.
# Valgono le stesse regole fisse dei casi sopra (in cima al file). Nessuna riprende gli argomenti della prova del
# §8.4 (delega della valutazione, elezione dell'RLS, visita periodica, nomina del medico, preposto) né delle 4
# doppie già presenti (D04, D11, E02, E20). Varietà fissata nel piano: M01-M04 due "?" con parti indipendenti
# (M04 con tre parti), M05-M08 una sola frase con "e chi / e quali / e quando / e come", M09-M12 la seconda parte
# dipende dalla prima. Gruppo separato: i numeri delle misure passate restano confrontabili.
# Motivi delle restrizioni (dalla chat del 15/12): un frammento escluso non risponde a quella parte.


@dataclass(frozen=True)
class CasoDoppio:
    """Una domanda doppia: per ogni parte, i frammenti che la ricerca deve portare in alto.

    La copertura (design) chiede che OGNI parte abbia almeno un atteso tra i primi k risultati.
    """

    codice: str  # "M01".."M12"
    domanda: str
    parti: tuple[tuple[str, ...], ...]  # per ogni parte i prefissi di id attesi (stessa regola di Caso.attesi)


CASI_DOPPI: list[CasoDoppio] = [
    # --- Due "?" con parti indipendenti
    # allIV_p24 ha solo il titolo del punto 1.10 (il resto è temperatura); allIV_p27 è l'illuminazione sussidiaria
    # in casi particolari (più di 100 lavoratori, materie esplodenti).
    CasoDoppio("M01", "Come devono essere illuminati i luoghi di lavoro? I lavoratori devono pagare qualcosa per le "
               "misure di sicurezza?",
               (("allIV_p25", "allIV_p26"), ("art15_c2",))),
    # art293_c2-3: prescrizioni e segnalazione delle zone, non la classificazione; art21_c2: facoltà, non obblighi.
    CasoDoppio("M02", "Come si classificano le zone dove ci può essere un'atmosfera esplosiva? Che obblighi ha un "
               "lavoratore autonomo?",
               (("art293_c1", "allXLIX"), ("art21_c1", "art94_c1", "art3_c11"))),
    # art82_c2-3: decreto sulle autorizzazioni e aziende già autorizzate; art3_c9: lavoratori a domicilio
    # (legge 877/1973), un'altra categoria.
    CasoDoppio("M03", "Chi può fare lavori elettrici sotto tensione? Le norme di sicurezza valgono anche per chi "
               "lavora a distanza da casa?",
               (("art82_c1",), ("art3_c10",))),
    # art99_c1.1, c1-bis, c2, c3: a chi va, banca dati, affissione (non "quando"). art113_c1-2: scale fisse; c4:
    # scale con trattenuta e dei ponteggi; c7: modo d'uso. art126_c1 e allIV_p21: DOVE serve il parapetto, non
    # quanto è alto.
    CasoDoppio("M04", "Quando un'impresa deve mandare la notifica preliminare di un cantiere? Come devono essere le "
               "scale portatili? E quanto deve essere alto un parapetto?",
               (("art99_c1",),
                ("art113_c3", "art113_c5", "art113_c6", "art113_c8", "art113_c9", "art113_c10", "allXX_p1"),
                ("allIV_p20", "allXVIII_p5", "art138_c5_b"))),
    # --- Una sola frase con "e chi / e quali / e quando / e come"
    # art23_c2: locazione finanziaria; art72_c2: noleggio senza operatore; art70_c1: obbligo del datore verso i
    # propri lavoratori.
    CasoDoppio("M05", "Quali obblighi hanno i progettisti dei luoghi di lavoro e chi deve garantire che le macchine "
               "vendute siano sicure?",
               (("art22",), ("art23_c1", "art72_c1"))),
    # art13_c4-c7-bis: coordinamento, divieto di consulenza, uso delle somme incassate, relazione annuale.
    CasoDoppio("M06", "Cosa rischia un lavoratore che non rispetta gli obblighi di sicurezza e quali organi "
               "controllano le aziende?",
               (("art59_c1",), ("art13_c1", "art13_c1-bis", "art13_c3"))),
    # allIV_p28: locali di riposo (del refettorio c'è solo il titolo).
    CasoDoppio("M07", "Come devono essere gli spogliatoi e quando serve un refettorio in azienda?",
               (("allIV_p30", "allIV_p31"), ("allIV_p29",))),
    # art162_c1_p: cos'è un segnale gestuale, non come si fa; allXXIV_p2: quando si usano i gesti; allXXXI:
    # comunicazione verbale.
    CasoDoppio("M08", "Quali obblighi ha il datore di lavoro sulla segnaletica di sicurezza e come devono essere "
               "fatti i segnali con le mani per guidare le manovre?",
               (("art163", "art164"), ("allXXXII",))),
    # --- La seconda parte dipende dalla prima
    # art209_c2-7: metodo, esenzioni, documento, accesso; art181_c1: agenti fisici in generale, non nomina i campi
    # elettromagnetici. La cadenza (almeno quadriennale) è solo in art181_c2.
    CasoDoppio("M09", "Bisogna valutare il rischio dei campi elettromagnetici? Ogni quanto va rifatta la valutazione?",
               (("art209_c1",), ("art181_c2",))),
    # art279_c2-5: vaccini, allontanamento, anomalie, informazioni del medico; art280_c1: chi va iscritto, non chi
    # tiene il registro; art280_c3, c5-c7: comunicazioni all'ISPESL, segreto, modelli.
    CasoDoppio("M10", "Chi lavora con agenti biologici deve fare la sorveglianza sanitaria? E chi tiene il registro "
               "degli esposti?",
               (("art279_c1",), ("art280_c2", "art280_c4"))),
    # art21_c1_c e art60_c2: lavoratori autonomi, la domanda parla dei lavoratori di una ditta.
    CasoDoppio("M11", "I lavoratori di una ditta in appalto devono avere il tesserino di riconoscimento? E se non lo "
               "portano?",
               (("art26_c8", "art18_c1_u", "art20_c3"), ("art59_c1_b",))),
    # art83_c2: rimanda alle norme tecniche. Per la distanza, art83_c1 e art117_c2 rimandano alla tabella senza i
    # numeri: solo allIX_p2 (tabella 1) risponde.
    CasoDoppio("M12", "Si può lavorare vicino alle linee elettriche aeree? A che distanza minima?",
               (("art83_c1", "art117_c1"), ("allIX_p2",))),
]


# --- Casi nuovi della regola sulle parti incomplete -----------------------------------------------------------
# Design retrieval/docs/2026-12-15-domande-doppie-regola-design.md, "Domande nuove (congelate)". Scritte DOPO aver
# visto la misura senza regola, ma congelate con il commit del design (d3b1fe6) PRIMA di qualunque prova della
# regola: sono queste a decidere la misura (la regola è nata guardando M01-M12 e le singole vecchie). Argomenti non
# presenti nei casi sopra; attesi verificati sul testo dei frammenti. Copiate alla lettera dal design (un test lo
# controlla): stesse regole fisse dei casi sopra.

CASI_DOPPI_NUOVI: list[CasoDoppio] = [
    # --- Due "?" con parti indipendenti
    CasoDoppio("P01", "Quali titoli deve avere il medico competente? Si possono usare come luogo di lavoro i locali "
               "sotterranei?",
               (("art38_c1",), ("art65_c1", "art65_c2"))),
    CasoDoppio("P02", "Cosa bisogna controllare prima di far entrare un operaio in una fogna o in un pozzo nero? Il "
               "cantiere deve essere recintato?",
               (("art66_c1",), ("art109_c1",))),
    CasoDoppio("P03", "Quanti rappresentanti dei lavoratori per la sicurezza servono in un'azienda con 300 dipendenti? "
               "Chi deve proteggere gli edifici dai fulmini?",
               (("art47_c7_b",), ("art84_c1",))),
    # --- Seconda parte dipendente in una frase a sé (P05 "E se sono stranieri?": 4 parole e maiuscola, la regola
    # non la prende)
    CasoDoppio("P04", "I lavoratori esposti ad agenti chimici pericolosi devono fare la sorveglianza sanitaria? Con "
               "che frequenza?",
               (("art229_c1",), ("art229_c2_b",))),
    CasoDoppio("P05", "Bisogna informare i lavoratori sui rischi? E se sono stranieri?",
               (("art36_c1_a", "art36_c2_a"), ("art36_c4",))),
    CasoDoppio("P06", "Prima di lavorare su un tetto cosa si deve verificare? E se la resistenza non è sicura?",
               (("art148_c1",), ("art148_c2",))),
    # --- Una frase sola con "e"
    CasoDoppio("P07", "Come devono essere le porte dei locali di lavoro e chi deve valutare i rischi delle radiazioni "
               "ottiche artificiali?",
               (("allIV_p15", "allIV_p16", "allIV_p17"), ("art216_c1",))),
    CasoDoppio("P08", "Entro quanto tempo va comunicato un infortunio all'INAIL e chi deve sorvegliare i lavori di "
               "demolizione?",
               (("art18_c1_r",), ("art151_c1",))),
]

# Singole nuove: domanda semplice; "e" dentro un solo argomento (S02, S08); nome e due punti (S03, S12); relativa
# (S05); contesto e domanda (S11). Codici senza "-u" come nel design: sono tutte in forma utente.
CASI_SINGOLI_NUOVI: list[Caso] = [
    Caso("S01", "coperta", "utente", "I luoghi di lavoro devono essere accessibili ai lavoratori disabili?",
         ("art63_c2",)),
    Caso("S02", "coperta", "utente", "Chi deve occuparsi della pulizia e della manutenzione dei luoghi di lavoro?",
         ("art64_c1_c", "art64_c1_d")),
    Caso("S03", "coperta", "utente", "Luca Esposito fa lavori elettrici in officina: da quali rischi lo deve "
         "proteggere il datore di lavoro?", ("art80_c1",)),
    Caso("S04", "coperta", "utente", "Si possono lasciare i materiali sul bordo di uno scavo?", ("art120_c1",)),
    Caso("S05", "coperta", "utente", "Il materiale che viene dalla demolizione si può buttare dall'alto?",
         ("art153_c1",)),
    Caso("S06", "coperta", "utente", "Cosa deve garantire il modello di organizzazione e di gestione della "
         "sicurezza?", ("art30_c1",)),
    Caso("S07", "coperta", "utente", "Il servizio di prevenzione e protezione può essere affidato a una società "
         "esterna?", ("art31_c1",)),
    Caso("S08", "coperta", "utente", "Nelle visite mediche si controlla anche se il lavoratore beve alcol o usa "
         "droghe?", ("art41_c4",)),
    Caso("S09", "coperta", "utente", "Il medico competente può fare una visita per sapere se una lavoratrice è "
         "incinta?", ("art41_c3_b",)),
    Caso("S10", "coperta", "utente", "Gli impianti elettrici vanno controllati periodicamente?", ("art86_c1",)),
    Caso("S11", "coperta", "utente", "In magazzino d'inverno fa molto freddo. Che temperatura deve esserci nei "
         "locali di lavoro?", ("allIV_p23", "allIV_p24")),
    Caso("S12", "coperta", "utente", "Anna Ricci è appena stata assunta: la formazione sulla sicurezza si fa "
         "durante l'orario di lavoro?", ("art37_c12",)),
    Caso("S13", "coperta", "utente", "Quando un ponteggio deve avere un progetto?", ("art133_c1",)),
    Caso("S14", "coperta", "utente", "Che cosa sono gli organismi paritetici?", ("art2_c1_ee", "art51")),
    Caso("S15", "coperta", "utente", "Il medico competente deve visitare gli ambienti di lavoro?", ("art25_c1_l",)),
]

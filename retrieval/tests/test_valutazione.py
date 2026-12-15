"""Test delle misure della valutazione (retrieval/valutazione/valuta.py), senza servizi.

Ricerche e orologi sono finti, con valori scritti a mano: così si controllano posizione, riepilogo e tabella
senza Qdrant né LM Studio (la misura vera è un comando lanciato a mano, design §8).
"""

import subprocess
from datetime import date

import httpx
import pytest
from qdrant_client.http.exceptions import ResponseHandlingException

from retrieval import divisione, rerank, riscrittura, search
from retrieval.valutazione import valuta
from retrieval.valutazione.casi import CASI, Caso
from retrieval.valutazione.valuta import (
    CANDIDATI,
    Misura,
    e_atteso,
    main,
    misura_caso,
    posizione,
    ricerca_base,
    riepilogo_forma,
    tabella_markdown,
)


def _coperto(codice: str, forma: str = "utente") -> Caso:
    return Caso(codice, "coperta", forma, f"domanda {codice}", attesi=("art17",))


def _estraneo(codice: str, tipo: str = "fuori_tema") -> Caso:
    return Caso(codice, tipo, "utente", f"domanda {codice}")


def _misura(caso: Caso, pos: int | None, massimo: float, millisecondi: float = 100.0) -> Misura:
    # Gli attesi dei casi finti sono ("art17",): l'atteso trovato è un suo comma, se c'è.
    trovato = "art17_c1" if pos is not None else None
    return Misura(caso=caso, posizione=pos, trovato=trovato, punteggio_max=massimo, primo="art1",
                  millisecondi=millisecondi)


# --- e_atteso e posizione --------------------------------------------------------------------


def test_e_atteso():
    assert e_atteso("art28_c2", ("art28_c2",))  # uguale al prefisso
    assert e_atteso("art28_c2_a", ("art28_c2",))  # una lettera del comma atteso
    assert not e_atteso("art28_c20", ("art28_c2",))  # un altro comma che comincia con le stesse cifre
    assert not e_atteso("art73_c4", ("art7",))  # un altro articolo
    assert e_atteso("allIV_p3", ("allIV",))  # un blocco dell'allegato atteso


def test_posizione():
    risultati = [(f"art{n}", 0.5) for n in range(1, 11)]  # art1 ... art10
    assert posizione(risultati, ("art1",)) == 1
    assert posizione(risultati, ("art7",)) == 7
    assert posizione(risultati, ("art99",)) is None  # assente
    assert posizione(risultati, ()) is None  # caso non coperto: nessun atteso
    assert posizione(risultati, ("art9", "art4")) == 4  # più attesi: il primo che compare


# --- misura_caso ------------------------------------------------------------------------------


def test_misura_caso():
    ricevuti = []

    def ricerca(query, titolo, allegato, n):
        ricevuti.append((query, titolo, allegato, n))
        return [("art18_c1_a", 0.71), ("art17_c1", 0.65)]

    tempi = iter([10.0, 10.25])  # orologio finto: inizio e fine, in secondi
    caso = Caso("D01-a", "coperta", "agente", "obblighi non delegabili", attesi=("art17",), titolo="I")
    misura = misura_caso(caso, ricerca, orologio=lambda: next(tempi))

    # trovato: l'id vero dell'atteso (art17_c1), non il prefisso (art17) né il primo risultato.
    assert misura == Misura(caso=caso, posizione=2, trovato="art17_c1", punteggio_max=0.71,
                            primo="art18_c1_a", millisecondi=250.0)
    assert ricevuti == [("obblighi non delegabili", "I", None, 50)]
    assert CANDIDATI == 50


def test_misura_caso_senza_risultati():
    tempi = iter([0.0, 0.1])
    misura = misura_caso(_coperto("D01-u"), lambda q, t, a, n: [], orologio=lambda: next(tempi))
    assert misura.posizione is None
    assert misura.trovato is None
    assert misura.punteggio_max == 0.0
    assert misura.primo is None


def test_misura_caso_punteggio_max_anche_se_non_ordinati():
    # La ricerca "doppie" restituisce i risultati nell'ordine dei turni, non per punteggio: il massimo va
    # cercato in tutta la lista, non preso dal primo (che è il massimo della PRIMA parte).
    tempi = iter([0.0, 0.1])
    misura = misura_caso(_coperto("D01-u"), lambda q, t, a, n: [("a", 0.5), ("b", 0.9)],
                         orologio=lambda: next(tempi))
    assert misura.punteggio_max == 0.9
    assert misura.primo == "a"  # il primo resta il primo restituito


# --- riepilogo_forma --------------------------------------------------------------------------


def _misure_esempio(massimi_estranei: tuple[float, float]) -> list[Misura]:
    """Coperti utente alle posizioni 1, 3, 12, assente (massimi 0.74, 0.60, 0.45, 0.42) più due estranei."""
    coperti = [
        _misura(_coperto("D01-u"), 1, 0.74),
        _misura(_coperto("D02-u"), 3, 0.60),
        _misura(_coperto("D03-u"), 12, 0.45),
        _misura(_coperto("D04-u"), None, 0.42),
    ]
    estranei = [
        _misura(_estraneo("N01", "non_coperta"), None, massimi_estranei[0]),
        _misura(_estraneo("F01"), None, massimi_estranei[1]),
    ]
    return coperti + estranei


def test_riepilogo_forma():
    r = riepilogo_forma(_misure_esempio((0.50, 0.38)), "utente")
    assert (r.totale, r.al_primo, r.nei_5, r.nei_20, r.nei_50) == (4, 1, 2, 3, 3)
    assert r.mrr == pytest.approx((1 + 1 / 3 + 1 / 12 + 0) / 4)
    assert r.min_pertinenti == 0.42
    assert r.max_estranei == 0.50
    assert r.separa is False


def test_riepilogo_forma_separa():
    r = riepilogo_forma(_misure_esempio((0.38, 0.32)), "utente")
    assert r.max_estranei == 0.38
    assert r.separa is True  # 0.42 > 0.38


def test_riepilogo_solo_della_forma():
    misure = _misure_esempio((0.50, 0.38)) + [_misura(_coperto("D01-a", "agente"), 1, 0.30)]
    utente = riepilogo_forma(misure, "utente")
    assert utente.totale == 4  # il caso agente non entra
    assert utente.min_pertinenti == 0.42  # e nemmeno il suo massimo 0.30
    agente = riepilogo_forma(misure, "agente")
    assert (agente.totale, agente.al_primo, agente.min_pertinenti) == (1, 1, 0.30)
    assert agente.max_estranei == 0.50  # gli estranei contano per entrambe le forme


# --- tabella_markdown -------------------------------------------------------------------------


def test_tabella_markdown():
    misure = _misure_esempio((0.50, 0.38)) + [
        _misura(_coperto("D01-a", "agente"), 2, 0.81, millisecondi=40.0),
        _misura(_coperto("D02-a", "agente"), 7, 0.55, millisecondi=400.0),
    ]
    intestazione = {"Data": "2026-12-10", "Commit": "abc1234"}
    testo = tabella_markdown(intestazione, misure, soglia=0.40)

    assert "- **Data**: 2026-12-10" in testo
    assert "- **Commit**: abc1234" in testo
    # Una riga per caso: codice, tipo, forma, posizione, atteso trovato, nei primi 5, punteggio massimo,
    # primo, millisecondi.
    assert "| Posizione | Atteso trovato | Nei primi 5 |" in testo  # intestazione allineata alle righe
    assert "| D01-u | coperta | utente | 1 | art17_c1 | sì | 0.74 | art1 | 100 |" in testo
    assert "| D03-u | coperta | utente | 12 | art17_c1 | no | 0.45 | art1 | 100 |" in testo
    assert "| D04-u | coperta | utente | — | — | no | 0.42 | art1 | 100 |" in testo
    assert "| F01 | fuori_tema | utente | — | — | — | 0.38 | art1 | 100 |" in testo  # niente "nei primi 5"
    assert "| D02-a | coperta | agente | 7 | art17_c1 | no | 0.55 | art1 | 400 |" in testo
    # Riepilogo per forma: utente non separa (0.42 < 0.50), agente sì (0.55 > 0.50).
    assert "### Forma utente" in testo and "### Forma agente" in testo
    assert "nessuna soglia li separa" in testo
    assert "una soglia tra 0.50 e 0.55 li separa" in testo
    # Soglia passata (0.40): scarta i casi con punteggio massimo < 0.40, per tipo.
    assert "coperta 0, non_coperta 0, fuori_tema 1" in testo
    # Tempi su tutte le misure: (6 × 100 + 40 + 400) / 8 = 130.
    assert "medio 130 ms, massimo 400 ms" in testo


def test_tabella_markdown_mrr():
    testo = tabella_markdown({}, _misure_esempio((0.50, 0.38)), soglia=0.35)
    assert "MRR: 0.354" in testo  # (1 + 1/3 + 1/12) / 4 = 0.3541...
    assert "al 1° posto: 1, nei primi 5: 2, nei primi 20: 3, nei primi 50: 3 (su 4)" in testo


def test_tabella_markdown_soglia_con_il_reranker():
    # Con il reranker i punteggi sono voti, ma la soglia agisce sul coseno PRIMA del riordino: contare i
    # casi con voto sotto 0.35 darebbe un numero sbagliato. La riga dice che la soglia agisce sul coseno.
    testo = tabella_markdown({}, _misure_esempio((0.50, 0.38)), soglia=0.35, voti_reranker=True)
    assert "casi scartati" not in testo
    assert "sul coseno" in testo
    assert "non sono coseni" in testo


def test_tabella_markdown_soglia_non_coseno():
    # Lo stesso testo vale per la riscrittura (punteggi RRF): neutro, dice che la soglia agisce sul coseno
    # PRIMA del riordino o della fusione. Niente rimando alla misura base: con la riscrittura le query nuove
    # portano candidati diversi, quindi i casi scartati non sono più quelli di base.
    testo = tabella_markdown({}, _misure_esempio((0.50, 0.38)), soglia=0.35, voti_reranker=True)
    assert "vedi «punteggio» nell'intestazione" in testo
    assert "prima del riordino o della fusione" in testo
    assert "misura base" not in testo


# --- main: il comando (con servizi finti) ------------------------------------------------------

OGGI = date(2026, 12, 10)
INTESTAZIONE_FINTA = {"modello": "modello-finto", "collezione": "prova", "punti": "2322"}


@pytest.fixture
def ricerca_finta(monkeypatch):
    """Sostituisce la ricerca "base" e il controllo dei servizi; registra le domande ricevute."""
    chiamate: list[str] = []

    def ricerca(query, titolo, allegato, n):
        chiamate.append(query)
        return [("art17", 0.71), ("art18_c1_a", 0.65)]

    monkeypatch.setitem(valuta.RICERCHE, "base", ricerca)
    monkeypatch.setattr(valuta, "controlla_servizi", lambda etichetta: dict(INTESTAZIONE_FINTA))
    return chiamate


def test_main_scrive_il_file(ricerca_finta, tmp_path):
    scritto = main(["--etichetta", "base"], cartella=tmp_path, oggi=OGGI)
    assert scritto == tmp_path / "2026-12-10-base.md"
    testo = scritto.read_text(encoding="utf-8")
    assert "- **etichetta**: base" in testo
    assert "- **candidati**: 50" in testo
    assert "- **modello**: modello-finto" in testo
    for caso in CASI:
        assert f"| {caso.codice} |" in testo


def test_main_scrive_il_tipo_di_punteggio(ricerca_finta, monkeypatch, tmp_path):
    # Chi legge un file dei risultati deve sapere che scala ha davanti: coseno (base) o voto (reranker).
    monkeypatch.setitem(valuta.RICERCHE, "reranker", valuta.RICERCHE["base"])  # la stessa ricerca finta
    base = main(["--etichetta", "base"], cartella=tmp_path, oggi=OGGI).read_text(encoding="utf-8")
    reranker = main(["--etichetta", "reranker"], cartella=tmp_path, oggi=OGGI).read_text(encoding="utf-8")
    assert "- **punteggio**: coseno" in base
    assert "- **punteggio**: voto del reranker (sigmoide)" in reranker


def test_main_riscrittura_punteggio_e_soglia(ricerca_finta, monkeypatch, tmp_path):
    # La misura "riscrittura": punteggi RRF, quindi intestazione giusta e sezione della soglia neutra
    # (main passa voti_reranker=True per ogni etichetta diversa da "base").
    monkeypatch.setitem(valuta.RICERCHE, "riscrittura", valuta.RICERCHE["base"])  # la stessa ricerca finta
    testo = main(["--etichetta", "riscrittura"], cartella=tmp_path, oggi=OGGI).read_text(encoding="utf-8")
    assert "- **punteggio**: RRF normalizzato (domanda + query riscritte)" in testo
    assert "non sono coseni" in testo
    assert "casi scartati" not in testo


def test_ricerche_disponibili():
    # "base" deve restare (la misura di oggi si rifà uguale); "reranker" è la misura della fase 4;
    # "riscrittura" l'esperimento della lezione 8; "doppie" la divisione delle domande doppie.
    assert set(valuta.RICERCHE) == {"base", "reranker", "riscrittura", "doppie"}


def test_ogni_ricerca_ha_il_suo_tipo_di_punteggio():
    # Dalla revisione finale (minore 3): un'etichetta nuova in RICERCHE va aggiunta anche a PUNTEGGI.
    assert set(valuta.PUNTEGGI) == set(valuta.RICERCHE)


def test_main_doppie_punteggio_coseno(ricerca_finta, monkeypatch, tmp_path):
    # La misura "doppie": i punteggi restano coseni (scelti a turno), quindi la sezione della soglia è quella
    # di "base" (conta i casi scartati), non quella neutra di reranker e riscrittura.
    monkeypatch.setitem(valuta.RICERCHE, "doppie", valuta.RICERCHE["base"])  # la stessa ricerca finta
    testo = main(["--etichetta", "doppie"], cartella=tmp_path, oggi=OGGI).read_text(encoding="utf-8")
    assert "- **punteggio**: coseno (una ricerca per parte, scelta a turno)" in testo
    assert "non sono coseni" not in testo
    assert "casi scartati" in testo


def test_main_etichetta_senza_punteggio_si_ferma_prima_di_cercare(ricerca_finta, monkeypatch, tmp_path):
    # Se il controllo sopra venisse dimenticato: ci si ferma SUBITO, non dopo 32 ricerche (minuti con il
    # reranker) perdendo la misura.
    monkeypatch.setitem(valuta.RICERCHE, "nuova", valuta.RICERCHE["base"])
    with pytest.raises(KeyError, match="nuova"):
        main(["--etichetta", "nuova"], cartella=tmp_path, oggi=OGGI)
    assert ricerca_finta == []


def test_main_riscalda_prima_di_misurare(ricerca_finta, tmp_path):
    # Il primo embedding di LM Studio può essere lento ("si sveglia"): una ricerca in più, esclusa
    # dai tempi, prima delle misure.
    main(["--etichetta", "base"], cartella=tmp_path, oggi=OGGI)
    assert len(ricerca_finta) == len(CASI) + 1 == 32
    assert ricerca_finta[0] == CASI[0].domanda


def test_main_non_sovrascrive(ricerca_finta, tmp_path):
    # Regola 4 del confronto: ogni misura ha il suo file, mai sovrascritto.
    vecchio = tmp_path / "2026-12-10-base.md"
    vecchio.write_text("misura di stamattina", encoding="utf-8")
    with pytest.raises(SystemExit, match="esiste già"):
        main(["--etichetta", "base"], cartella=tmp_path, oggi=OGGI)
    assert ricerca_finta == []  # fermo PRIMA di qualunque ricerca
    assert vecchio.read_text(encoding="utf-8") == "misura di stamattina"


def test_main_suffisso(ricerca_finta, tmp_path):
    # Una seconda misura della stessa etichetta nello stesso giorno (es. con la regola sulle parti incomplete).
    scritto = main(["--etichetta", "base", "--suffisso", "regola"], cartella=tmp_path, oggi=OGGI)
    assert scritto == tmp_path / "2026-12-10-base-regola.md"
    # Anche con il suffisso una misura non si sovrascrive, e ci si ferma PRIMA di cercare.
    ricerca_finta.clear()
    with pytest.raises(SystemExit, match="esiste già"):
        main(["--etichetta", "base", "--suffisso", "regola"], cartella=tmp_path, oggi=OGGI)
    assert ricerca_finta == []


@pytest.mark.parametrize("suffisso", ["a/b", "Regola", "due parole", "-regola", ""])
def test_main_suffisso_non_valido(ricerca_finta, tmp_path, suffisso):
    # Il suffisso finisce nel nome del file: solo minuscole, cifre e trattini interni (come --nome di query_reali).
    with pytest.raises(SystemExit):
        main(["--etichetta", "base", "--suffisso", suffisso], cartella=tmp_path, oggi=OGGI)
    assert ricerca_finta == []
    assert list(tmp_path.iterdir()) == []


def test_main_etichetta_sconosciuta(ricerca_finta, tmp_path):
    with pytest.raises(SystemExit):
        main(["--etichetta", "pippo"], cartella=tmp_path, oggi=OGGI)
    assert ricerca_finta == []


def test_main_errore_nel_riscaldamento(monkeypatch, tmp_path):
    # LM Studio spento fin dall'inizio: si rompe la ricerca di riscaldamento, che non è un caso.
    def ricerca_guasta(query, titolo, allegato, n):
        raise search.ErroreEmbedding("Servizio di embedding non raggiungibile")

    monkeypatch.setitem(valuta.RICERCHE, "base", ricerca_guasta)
    monkeypatch.setattr(valuta, "controlla_servizi", lambda etichetta: dict(INTESTAZIONE_FINTA))
    with pytest.raises(SystemExit, match=r"^Errore durante la ricerca \(riscaldamento\): Servizio"):
        main(["--etichetta", "base"], cartella=tmp_path, oggi=OGGI)
    assert list(tmp_path.iterdir()) == []  # nessun file a metà


def test_main_errore_in_un_caso(monkeypatch, tmp_path):
    # LM Studio spento a metà: un messaggio che dice il caso, non un traceback.
    chiamate = []

    def ricerca_che_si_rompe(query, titolo, allegato, n):
        chiamate.append(query)
        if len(chiamate) == 3:  # 1 = riscaldamento, 2 = D01-u, 3 = il secondo caso
            raise search.ErroreEmbedding("Servizio di embedding non raggiungibile")
        return [("art17", 0.71)]

    monkeypatch.setitem(valuta.RICERCHE, "base", ricerca_che_si_rompe)
    monkeypatch.setattr(valuta, "controlla_servizi", lambda etichetta: dict(INTESTAZIONE_FINTA))
    with pytest.raises(SystemExit, match=r"^Errore durante la ricerca \(caso D01-a\): Servizio"):
        main(["--etichetta", "base"], cartella=tmp_path, oggi=OGGI)
    assert list(tmp_path.iterdir()) == []  # nessun file a metà


def test_main_errore_senza_messaggio(monkeypatch, tmp_path):
    # Un'eccezione senza messaggio: al posto del messaggio vuoto, il nome della classe.
    def ricerca_guasta(query, titolo, allegato, n):
        raise RuntimeError()

    monkeypatch.setitem(valuta.RICERCHE, "base", ricerca_guasta)
    monkeypatch.setattr(valuta, "controlla_servizi", lambda etichetta: dict(INTESTAZIONE_FINTA))
    with pytest.raises(SystemExit, match=r"\): RuntimeError$"):
        main(["--etichetta", "base"], cartella=tmp_path, oggi=OGGI)


# --- controlla_servizi (vero, con variabili e Qdrant finti) ---------------------------------------


def _imposta_variabili(monkeypatch) -> None:
    for nome, valore in (("QDRANT_URL", "http://qdrant:6333"), ("QDRANT_COLLECTION", "prova"),
                         ("EMBEDDING_BASE_URL", "http://lm:1234/v1"), ("EMBEDDING_MODEL", "modello-finto")):
        monkeypatch.setenv(nome, valore)


def test_main_variabile_mancante(tmp_path):
    # La fixture autouse ambiente_pulito ha tolto le variabili: ci si ferma con il nome della prima.
    with pytest.raises(SystemExit, match=r"^Errore: .*QDRANT_URL"):
        main(["--etichetta", "base"], cartella=tmp_path, oggi=OGGI)


def test_main_collezione_incompleta(monkeypatch, tmp_path):
    # Ingestion interrotta (o fatta con un altro modello): misurare non avrebbe senso.
    _imposta_variabili(monkeypatch)
    ricevuti = {}

    def completa_finta(client, nome, attesi, metadati):
        ricevuti.update(nome=nome, attesi=attesi, metadati=metadati)
        return False

    monkeypatch.setattr(valuta, "collezione_completa", completa_finta)
    with pytest.raises(SystemExit, match=r"^Errore: .*non è completa.*ingestion"):
        main(["--etichetta", "base"], cartella=tmp_path, oggi=OGGI)
    # Confronto con i frammenti veri e con i metadati (modello e versione) dell'ingestion.
    assert ricevuti == {"nome": "prova", "attesi": 2322,
                        "metadati": {"modello_embedding": "modello-finto", "versione": "2026-04-07"}}


def test_controlla_servizi_registra_gli_indirizzi(monkeypatch):
    # I tempi dipendono dall'indirizzo: su Windows "localhost" costa ~2 s per ricerca in più di
    # "127.0.0.1" (docs/valutazione-ricerca.md, §6). Il file dei risultati deve dire quale si è usato,
    # altrimenti i tempi di due misure non si possono confrontare.
    _imposta_variabili(monkeypatch)
    monkeypatch.setattr(valuta, "collezione_completa", lambda client, nome, attesi, metadati: True)
    righe = valuta.controlla_servizi("base")
    assert righe["embedding_base_url"] == "http://lm:1234/v1"
    assert righe["qdrant_url"] == "http://qdrant:6333"


def test_controlla_servizi_reranker_senza_variabile(monkeypatch):
    # Misurare "reranker" senza sapere dove sta il reranker: ci si ferma subito, prima di qualunque ricerca.
    _imposta_variabili(monkeypatch)
    monkeypatch.setattr(valuta, "collezione_completa", lambda client, nome, attesi, metadati: True)
    with pytest.raises(SystemExit, match=r"^Errore: .*RERANK_BASE_URL"):
        valuta.controlla_servizi("reranker")


def test_controlla_servizi_reranker_registra_l_indirizzo(monkeypatch):
    # Come per LM Studio: i tempi dipendono dall'indirizzo, quindi va nel file dei risultati.
    _imposta_variabili(monkeypatch)
    monkeypatch.setenv("RERANK_BASE_URL", "http://127.0.0.1:8081/v1")
    monkeypatch.setattr(valuta, "collezione_completa", lambda client, nome, attesi, metadati: True)
    righe = valuta.controlla_servizi("reranker")
    assert righe["rerank_base_url"] == "http://127.0.0.1:8081/v1"


def test_controlla_servizi_base_non_legge_il_reranker(monkeypatch):
    # La misura base non dipende dal reranker: senza RERANK_BASE_URL funziona e non la scrive.
    _imposta_variabili(monkeypatch)
    monkeypatch.setattr(valuta, "collezione_completa", lambda client, nome, attesi, metadati: True)
    righe = valuta.controlla_servizi("base")
    assert "rerank_base_url" not in righe


def test_controlla_servizi_riscrittura_senza_variabili(monkeypatch):
    # Misurare "riscrittura" a riscrittura spenta misurerebbe la ricerca di oggi con un altro nome: stop subito.
    _imposta_variabili(monkeypatch)
    monkeypatch.setattr(valuta, "collezione_completa", lambda client, nome, attesi, metadati: True)
    with pytest.raises(SystemExit, match=r"^Errore: .*RISCRITTURA_"):
        valuta.controlla_servizi("riscrittura")


def test_controlla_servizi_riscrittura_registra(monkeypatch):
    # Indirizzo (tempi) e modello (le query dipendono dal modello) vanno nel file dei risultati.
    _imposta_variabili(monkeypatch)
    monkeypatch.setenv("RISCRITTURA_BASE_URL", "http://127.0.0.1:1234/v1")
    monkeypatch.setenv("RISCRITTURA_MODEL", "modello-che-riscrive")
    monkeypatch.setattr(valuta, "collezione_completa", lambda client, nome, attesi, metadati: True)
    righe = valuta.controlla_servizi("riscrittura")
    assert righe["riscrittura_base_url"] == "http://127.0.0.1:1234/v1"
    assert righe["riscrittura_model"] == "modello-che-riscrive"
    assert "rerank_base_url" not in righe


def test_controlla_servizi_doppie_senza_llm(monkeypatch):
    # Misurare "doppie" a divisione spenta misurerebbe la ricerca di oggi con un altro nome: stop subito.
    _imposta_variabili(monkeypatch)
    monkeypatch.setattr(valuta, "collezione_completa", lambda client, nome, attesi, metadati: True)
    with pytest.raises(SystemExit, match=r"^Errore: .*LLM_"):
        valuta.controlla_servizi("doppie")


def test_controlla_servizi_doppie_interruttore_a_zero(monkeypatch):
    # Anche con le LLM_* impostate: RETRIEVAL_DIVIDI_DOMANDE=0 vuol dire divisione spenta.
    _imposta_variabili(monkeypatch)
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:1234/v1")
    monkeypatch.setenv("LLM_MODEL", "modello-che-divide")
    monkeypatch.setenv("RETRIEVAL_DIVIDI_DOMANDE", "0")
    monkeypatch.setattr(valuta, "collezione_completa", lambda client, nome, attesi, metadati: True)
    with pytest.raises(SystemExit, match=r"^Errore: .*RETRIEVAL_DIVIDI_DOMANDE"):
        valuta.controlla_servizi("doppie")


def test_controlla_servizi_doppie_registra(monkeypatch):
    # Indirizzo (tempi) e modello (le parti dipendono dal modello) vanno nel file dei risultati.
    _imposta_variabili(monkeypatch)
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:1234/v1")
    monkeypatch.setenv("LLM_MODEL", "modello-che-divide")
    monkeypatch.setattr(valuta, "collezione_completa", lambda client, nome, attesi, metadati: True)
    righe = valuta.controlla_servizi("doppie")
    assert righe["llm_base_url"] == "http://127.0.0.1:1234/v1"
    assert righe["llm_model"] == "modello-che-divide"
    assert "riscrittura_base_url" not in righe and "rerank_base_url" not in righe


def test_main_qdrant_spento(monkeypatch, tmp_path):
    _imposta_variabili(monkeypatch)

    def spento(client, nome, attesi, metadati):
        raise ResponseHandlingException(httpx.ConnectError("connessione rifiutata"))

    monkeypatch.setattr(valuta, "collezione_completa", spento)
    with pytest.raises(SystemExit, match=r"^Errore: Qdrant non raggiungibile \(http://qdrant:6333\)"):
        main(["--etichetta", "base"], cartella=tmp_path, oggi=OGGI)


# --- _commit (con una repo git vera, in una cartella temporanea) ------------------------------------


def _git(cartella, *argomenti: str) -> str:
    # Autore finto e niente firma: il test non dipende dalla configurazione git di chi lo lancia.
    comando = ["git", "-c", "user.name=prova", "-c", "user.email=prova@example.invalid",
               "-c", "commit.gpgsign=false", *argomenti]
    return subprocess.run(comando, cwd=cartella, capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    """Una repo con la struttura della nostra: codice in retrieval/, più risultati, docs e un'altra cartella.

    Restituisce (radice, hash corto del commit). _commit si chiama da retrieval/valutazione, come quello vero.
    """
    for percorso in ("retrieval/search.py", "retrieval/valutazione/valuta.py",
                     "retrieval/valutazione/risultati/2026-12-10-base.md", "retrieval/docs/HANDOFF.md",
                     "agent/agente.py"):
        (tmp_path / percorso).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / percorso).write_text("prima\n", encoding="utf-8")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "primo")
    return tmp_path, _git(tmp_path, "rev-parse", "--short", "HEAD")


def test_commit_repo_pulita(repo):
    radice, hash_corto = repo
    assert valuta._commit(radice / "retrieval" / "valutazione") == hash_corto


@pytest.mark.parametrize("percorso", [
    "retrieval/search.py",  # codice modificato
    "retrieval/rerank.py",  # codice nuovo, non ancora aggiunto a git
])
def test_commit_codice_modificato(repo, percorso):
    # La misura non viene dal commit scritto: lo si dice, altrimenti non si saprebbe su quale codice è fatta.
    radice, hash_corto = repo
    (radice / percorso).write_text("dopo\n", encoding="utf-8")
    assert valuta._commit(radice / "retrieval" / "valutazione") == f"{hash_corto}-modificato"


def test_commit_ignora_risultati_docs_e_altre_cartelle(repo):
    # Il file di un'altra misura non ancora committato (fase 4: base e reranker lo stesso giorno), l'HANDOFF
    # e le cartelle degli altri non cambiano il codice della ricerca.
    radice, hash_corto = repo
    for percorso in ("retrieval/valutazione/risultati/2026-12-10-base.md",
                     "retrieval/valutazione/risultati/2026-12-11-base.md",
                     "retrieval/docs/HANDOFF.md", "agent/agente.py"):
        (radice / percorso).write_text("dopo\n", encoding="utf-8")
    assert valuta._commit(radice / "retrieval" / "valutazione") == hash_corto


def test_commit_fuori_da_una_repo(tmp_path):
    assert valuta._commit(tmp_path) == "sconosciuto"  # la misura vale lo stesso


# --- ricerca_base -----------------------------------------------------------------------------------


def test_ricerca_base_converte(monkeypatch):
    ricevuti = []

    def cerca_finta(query, titolo, allegato, k):
        ricevuti.append((query, titolo, allegato, k))
        return [{"id": "art17", "punteggio": 0.71, "testo": "..."}, {"id": "art18_c1_a", "punteggio": 0.65}]

    monkeypatch.setattr(search, "_cerca", cerca_finta)
    assert ricerca_base("nomina del medico", "I", None, 50) == [("art17", 0.71), ("art18_c1_a", 0.65)]
    assert ricevuti == [("nomina del medico", "I", None, 50)]


# --- ricerca_reranker -------------------------------------------------------------------------------


def test_stessi_candidati_della_ricerca_con_reranker():
    # Dalla revisione finale (minore 4): la misura "reranker" rappresenta cerca_normativa solo se il reranker
    # vede lo stesso numero di candidati. Le due costanti nascono separate (fase 1 e fase 3): se una cambia,
    # va cambiata anche l'altra, oppure va riscritto il limite nel README e nel commento della fase 4.
    assert CANDIDATI == search.CANDIDATI_RERANK


def test_ricerca_reranker_riordina_tutti_i_candidati(monkeypatch):
    ricevuti_cerca = []
    ricevuti_reranker = []

    def cerca_finta(query, titolo, allegato, k):
        ricevuti_cerca.append(k)
        # Già in ordine di coseno; "a" ha coseno 0.10, sotto la soglia 0.35.
        return [{"id": "x", "punteggio": 0.80, "testo": "testo x"},
                {"id": "y", "punteggio": 0.60, "testo": "testo y"},
                {"id": "a", "punteggio": 0.10, "testo": "testo a"}]

    def riordina_finta(domanda, testi):
        ricevuti_reranker.append(list(testi))
        return [0.5, 0.9, 0.1]  # un voto per testo, nell'ordine dei testi

    monkeypatch.setattr(search, "_cerca", cerca_finta)
    monkeypatch.setattr(rerank, "riordina", riordina_finta)
    assert valuta.ricerca_reranker("domanda", None, None, 50) == [("y", 0.9), ("x", 0.5), ("a", 0.1)]
    assert ricevuti_cerca == [50]
    # Tutti e 3 al reranker, anche "a" sotto soglia: stessi criteri di base (posizioni 1-50 confrontabili).
    assert ricevuti_reranker == [["testo x", "testo y", "testo a"]]


# --- ricerca_riscrittura (riscrittura e ricerca finte) ------------------------------------------

# Due liste fatte a mano: "b" è 2° nella prima e 1° nella seconda, quindi con la RRF passa davanti ad "a"
# (1° solo nella prima). Voti: b = 1/62 + 1/61, a = 1/61, c = 1/62; diviso il massimo 2/61:
# b 0.99, a 0.50, c 0.49. L'ordine NON è quello della prima lista: così si vede che la fusione c'è.
_LISTA_DOMANDA = [{"id": "a", "punteggio": 0.80}, {"id": "b", "punteggio": 0.70}]
_LISTA_RISCRITTA = [{"id": "b", "punteggio": 0.90}, {"id": "c", "punteggio": 0.60}]


def _cerca_piu_finta(ricevuti: list, liste: list[list[dict]]):
    def cerca_piu(query, titolo, allegato, k):
        ricevuti.append((list(query), titolo, allegato, k))
        return liste
    return cerca_piu


def test_ricerca_riscrittura_fonde(monkeypatch):
    ricevuti: list = []
    monkeypatch.setattr(riscrittura, "riscrivi", lambda domanda: ["q2"])
    monkeypatch.setattr(search, "_cerca_piu", _cerca_piu_finta(ricevuti, [_LISTA_DOMANDA, _LISTA_RISCRITTA]))
    risultati = valuta.ricerca_riscrittura("q", "TITOLO I", None, 50)
    # La domanda originale PRIMA, poi le riscritte; filtri e n passati così come sono.
    assert ricevuti == [(["q", "q2"], "TITOLO I", None, 50)]
    assert risultati == [("b", 0.99), ("a", 0.5), ("c", 0.49)]
    # Lo stesso ordine di _fondi_rrf (la funzione di cerca_normativa: si misura ciò che riceverebbe l'agente).
    assert risultati == [(r["id"], r["punteggio"]) for r in search._fondi_rrf([_LISTA_DOMANDA, _LISTA_RISCRITTA])]


def test_ricerca_riscrittura_taglia_a_n(monkeypatch):
    # Più query portano più frammenti: nel risultato al massimo n.
    monkeypatch.setattr(riscrittura, "riscrivi", lambda domanda: ["q2"])
    monkeypatch.setattr(search, "_cerca_piu", _cerca_piu_finta([], [_LISTA_DOMANDA, _LISTA_RISCRITTA]))
    assert valuta.ricerca_riscrittura("q", None, None, 2) == [("b", 0.99), ("a", 0.5)]


def test_ricerca_riscrittura_senza_query_nuove(monkeypatch):
    # Il modello non ha dato query nuove: una lista sola, niente fusione, i punteggi restano coseni
    # (come cerca_normativa, punto 2 della revisione).
    ricevuti: list = []
    monkeypatch.setattr(riscrittura, "riscrivi", lambda domanda: [])
    monkeypatch.setattr(search, "_cerca_piu", _cerca_piu_finta(ricevuti, [_LISTA_DOMANDA]))
    assert valuta.ricerca_riscrittura("q", None, None, 50) == [("a", 0.8), ("b", 0.7)]
    assert ricevuti == [(["q"], None, None, 50)]


def test_ricerca_riscrittura_errore_non_ripiega(monkeypatch):
    # Nella misura un errore della riscrittura NON diventa la ricerca di oggi (sarebbe misurare "base"
    # chiamandola "riscrittura"): si propaga, e _cerca_o_fermati ferma la misura dicendo il caso.
    ricevuti: list = []

    def riscrivi_guasta(domanda):
        raise riscrittura.ErroreRiscrittura("risposta non valida")

    monkeypatch.setattr(riscrittura, "riscrivi", riscrivi_guasta)
    monkeypatch.setattr(search, "_cerca_piu", _cerca_piu_finta(ricevuti, [_LISTA_DOMANDA]))
    with pytest.raises(riscrittura.ErroreRiscrittura, match="risposta non valida"):
        valuta.ricerca_riscrittura("q", None, None, 50)
    assert ricevuti == []  # nessuna ricerca con la sola domanda


# --- ricerca_doppie (design delle domande doppie, 2026-12-15) ------------------------------------------


def test_ricerca_doppie_a_turno(monkeypatch):
    # Una lista per parte, poi a turno: il 1° di ogni parte, poi il 2°... NELL'ORDINE DEI TURNI (non per
    # punteggio): così i primi k sono quelli che cerca_normativa sceglierebbe per l'agente.
    ricevuti: list = []
    monkeypatch.setattr(divisione, "dividi", lambda domanda: ["p1", "p2"])
    monkeypatch.setattr(search, "_cerca_piu", _cerca_piu_finta(ricevuti, [_LISTA_DOMANDA, _LISTA_RISCRITTA]))
    risultati = valuta.ricerca_doppie("q", "I", None, 50)
    assert ricevuti == [(["p1", "p2"], "I", None, 50)]  # le parti, non la domanda intera
    assert risultati == [("a", 0.8), ("b", 0.9), ("c", 0.6)]  # b compare una volta sola


def test_ricerca_doppie_taglia_a_n(monkeypatch):
    monkeypatch.setattr(divisione, "dividi", lambda domanda: ["p1", "p2"])
    monkeypatch.setattr(search, "_cerca_piu", _cerca_piu_finta([], [_LISTA_DOMANDA, _LISTA_RISCRITTA]))
    assert valuta.ricerca_doppie("q", None, None, 2) == [("a", 0.8), ("b", 0.9)]


def test_ricerca_doppie_singola_come_base(monkeypatch):
    # Domanda singola: la ricerca di oggi con la domanda intera.
    ricevuti: list = []
    monkeypatch.setattr(divisione, "dividi", lambda domanda: [])
    monkeypatch.setattr(search, "_cerca_piu", _cerca_piu_finta(ricevuti, [_LISTA_DOMANDA]))
    assert valuta.ricerca_doppie("q", None, None, 50) == [("a", 0.8), ("b", 0.7)]
    assert ricevuti == [(["q"], None, None, 50)]


def test_ricerca_doppie_errore_si_propaga(monkeypatch):
    # Nella misura un errore della divisione NON diventa la ricerca di oggi (come la riscrittura): si propaga, e
    # la misura si ferma dicendo il caso.
    ricevuti: list = []

    def dividi_guasta(domanda):
        raise divisione.ErroreDivisione("risposta non valida")

    monkeypatch.setattr(divisione, "dividi", dividi_guasta)
    monkeypatch.setattr(search, "_cerca_piu", _cerca_piu_finta(ricevuti, [_LISTA_DOMANDA]))
    with pytest.raises(divisione.ErroreDivisione, match="risposta non valida"):
        valuta.ricerca_doppie("q", None, None, 50)
    assert ricevuti == []

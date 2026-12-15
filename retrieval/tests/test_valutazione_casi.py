"""Test dell'elenco dei casi della valutazione (retrieval/valutazione/casi.py).

Controllano la forma dell'elenco, non la ricerca: quanti casi, codici, due forme per i coperti,
filtri validi, attesi che esistono nel decreto. Che gli attesi siano GIUSTI (rispondono alla
domanda) lo si è verificato leggendo il testo del decreto (piano, Task 1 Passo 5), non con un test.
"""

import re

from retrieval.ingest.chunk import crea_frammenti
from retrieval.ingest.parse import PERCORSO_PREDEFINITO, leggi_decreto
from retrieval.search import ALLEGATI_VALIDI, TITOLI_VALIDI
from retrieval.valutazione.casi import CASI


def test_trentuno_casi() -> None:
    assert len(CASI) == 31


def test_codici_diversi() -> None:
    codici = [caso.codice for caso in CASI]
    assert len(codici) == len(set(codici))


def test_coperti_in_due_forme() -> None:
    coperti = {caso.codice: caso for caso in CASI if caso.tipo == "coperta"}
    # Il numero dell'argomento: "D04-u" e "D04-a" -> "D04".
    argomenti = {codice[:-2] for codice in coperti}
    assert argomenti, "nessun caso coperto"
    for argomento in argomenti:
        utente = coperti.get(f"{argomento}-u")
        agente = coperti.get(f"{argomento}-a")
        assert utente is not None and agente is not None, f"{argomento}: manca una delle due forme"
        assert utente.forma == "utente"
        assert agente.forma == "agente"
        assert utente.attesi, f"{argomento}: attesi vuoti"
        # Stessi attesi nelle due forme: cambia solo come è scritta la domanda.
        assert utente.attesi == agente.attesi, f"{argomento}: attesi diversi tra le due forme"


def test_non_coperti_senza_attesi() -> None:
    estranei = [caso for caso in CASI if caso.tipo in ("non_coperta", "fuori_tema")]
    assert estranei
    for caso in estranei:
        assert caso.attesi == (), caso.codice
        assert caso.forma == "utente", caso.codice


def test_filtri_solo_forma_agente_e_validi() -> None:
    for caso in CASI:
        if caso.titolo is None and caso.allegato is None:
            continue
        # È l'agente che sceglie i filtri: la forma utente cerca su tutto il decreto.
        assert caso.forma == "agente", caso.codice
        assert not (caso.titolo and caso.allegato), f"{caso.codice}: titolo e allegato insieme"
        if caso.titolo is not None:
            assert caso.titolo in TITOLI_VALIDI, caso.codice
        if caso.allegato is not None:
            assert caso.allegato in ALLEGATI_VALIDI, caso.codice


def test_attesi_esistono_nel_decreto() -> None:
    """Ogni prefisso atteso prende almeno un frammento vero del decreto.

    Senza questo controllo un errore di battitura in un atteso ("art71_c08") darebbe "—" in ogni
    misura senza che nessuno se ne accorga. La regola del prefisso è riscritta qui a mano (stessa
    regola del design §6.1), non presa da valuta.py.
    """
    ids = [f.id for f in crea_frammenti(leggi_decreto(PERCORSO_PREDEFINITO))]
    for caso in CASI:
        for prefisso in caso.attesi:
            trovati = [i for i in ids if i == prefisso or i.startswith(prefisso + "_")]
            assert trovati, f"{caso.codice}: nessun frammento per l'atteso {prefisso!r}"


def test_codice_coerente_con_forma() -> None:
    for caso in CASI:
        assert re.fullmatch(r"[DNF]\d\d-[ua]", caso.codice), caso.codice
        suffisso = caso.codice[-1]
        assert caso.forma == {"u": "utente", "a": "agente"}[suffisso], caso.codice


# --- Casi estesi (valutazione estesa del 15/12, design 2026-12-15-valutazione-estesa-design.md) ---


def test_trenta_casi_estesi() -> None:
    from retrieval.valutazione.casi import CASI_ESTESI

    assert [c.codice for c in CASI_ESTESI] == [f"E{n:02d}-u" for n in range(1, 31)]


def test_estesi_coperti_forma_utente() -> None:
    from retrieval.valutazione.casi import CASI_ESTESI

    for caso in CASI_ESTESI:
        assert caso.tipo == "coperta", caso.codice
        assert caso.forma == "utente", caso.codice
        # La forma utente cerca su tutto il decreto: i filtri li sceglie l'agente.
        assert caso.titolo is None and caso.allegato is None, caso.codice
        assert caso.attesi, f"{caso.codice}: attesi vuoti"
        assert caso.domanda.strip(), caso.codice


def test_estesi_codici_non_in_casi() -> None:
    from retrieval.valutazione.casi import CASI_ESTESI

    # query_reali cerca i casi per codice: un codice in comune confonderebbe i due gruppi.
    assert not {c.codice for c in CASI_ESTESI} & {c.codice for c in CASI}


def test_attesi_estesi_esistono_nel_decreto() -> None:
    """Come test_attesi_esistono_nel_decreto, per i casi estesi."""
    from retrieval.valutazione.casi import CASI_ESTESI

    ids = [f.id for f in crea_frammenti(leggi_decreto(PERCORSO_PREDEFINITO))]
    for caso in CASI_ESTESI:
        for prefisso in caso.attesi:
            trovati = [i for i in ids if i == prefisso or i.startswith(prefisso + "_")]
            assert trovati, f"{caso.codice}: nessun frammento per l'atteso {prefisso!r}"


# --- Casi doppi (domande doppie del 15/12, design 2026-12-15-domande-doppie-design.md) ---


def test_dodici_casi_doppi() -> None:
    from retrieval.valutazione.casi import CASI_DOPPI

    assert len(CASI_DOPPI) == 12
    assert [c.codice for c in CASI_DOPPI] == [f"M{i:02d}" for i in range(1, 13)]


def test_doppi_almeno_due_parti_con_attesi() -> None:
    from retrieval.valutazione.casi import CASI_DOPPI

    for caso in CASI_DOPPI:
        assert caso.domanda.strip(), caso.codice
        # Una domanda doppia ha almeno due parti; al massimo tre (design: "al massimo 1 delle 12 con tre parti").
        assert 2 <= len(caso.parti) <= 3, caso.codice
        # Ogni parte ha almeno un atteso: altrimenti la sua copertura non si potrebbe misurare.
        assert all(parte for parte in caso.parti), caso.codice


def test_attesi_doppi_esistono_nel_decreto() -> None:
    """Come test_attesi_esistono_nel_decreto, su ogni parte dei casi doppi (stessa regola del prefisso)."""
    from retrieval.valutazione.casi import CASI_DOPPI

    ids = [f.id for f in crea_frammenti(leggi_decreto(PERCORSO_PREDEFINITO))]
    for caso in CASI_DOPPI:
        for numero, parte in enumerate(caso.parti, start=1):
            for prefisso in parte:
                trovati = [i for i in ids if i == prefisso or i.startswith(prefisso + "_")]
                assert trovati, f"{caso.codice} parte {numero}: nessun frammento per l'atteso {prefisso!r}"

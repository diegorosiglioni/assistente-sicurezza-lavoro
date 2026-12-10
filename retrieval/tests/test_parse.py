"""Test del parser (retrieval/ingest/parse.py) con piccoli XML scritti a mano.

Ogni test riproduce un caso irregolare del file vero. I test sul file vero sono in
test_parse_decreto.py.
"""

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from retrieval.ingest.parse import (
    Comma,
    Lettera,
    Posizione,
    dividi_intestazione,
    leggi_allegato,
    leggi_articolo,
    leggi_decreto,
    numero_allegato,
    separa_commi_incollati,
)

# Spazio dei nomi di Akoma Ntoso: tutti i tag dell'XML di Normattiva sono in questo namespace.
NS = "http://docs.oasis-open.org/legaldocml/ns/akn/3.0"

# --- dividi_intestazione ---------------------------------------------------------


def test_titolo_e_capo_nella_stessa_intestazione() -> None:
    assert dividi_intestazione("Titolo I", "PRINCIPI COMUNI Capo I Disposizioni generali") == [
        ("Titolo", "I", "Principi comuni"),
        ("Capo", "I", "Disposizioni generali"),
    ]


def test_capo_e_sezione() -> None:
    assert dividi_intestazione(
        "Capo III", "Gestione della prevenzione nei luoghi di lavoro Sezione I MISURE DI TUTELA E OBBLIGHI"
    ) == [
        ("Capo", "III", "Gestione della prevenzione nei luoghi di lavoro"),
        ("Sezione", "I", "Misure di tutela e obblighi"),
    ]


def test_marcatori_e_bis() -> None:
    assert dividi_intestazione(
        "((Titolo X-bis", "PROTEZIONE DALLE FERITE DA TAGLIO E DA PUNTA NEL SETTORE OSPEDALIERO E SANITARIO))"
    ) == [("Titolo", "X-bis", "Protezione dalle ferite da taglio e da punta nel settore ospedaliero e sanitario")]


def test_capo_senza_nome() -> None:
    assert dividi_intestazione("Titolo X", "ESPOSIZIONE AD AGENTI BIOLOGICI Capo I") == [
        ("Titolo", "X", "Esposizione ad agenti biologici"),
        ("Capo", "I", None),
    ]


def test_punto_finale_tolto_dal_nome() -> None:
    assert dividi_intestazione("((Sezione IV", "Ponteggi in legname e altre opere provvisionali.))") == [
        ("Sezione", "IV", "Ponteggi in legname e altre opere provvisionali")
    ]


def test_intestazione_senza_livello_restituisce_lista_vuota() -> None:
    assert dividi_intestazione("", "Testo qualsiasi") == []


# --- leggi_articolo ----------------------------------------------------------------

POS = Posizione("I", "Principi comuni", "III", "Gestione della prevenzione nei luoghi di lavoro")


def _articolo(interno: str, numero: str = "Art. 20.") -> ET.Element:
    """Costruisce un <article> con numero e rubrica fissi e i paragrafi dati."""
    return ET.fromstring(
        f'<article xmlns="{NS}"><num>{numero}</num><heading> Obblighi dei lavoratori</heading>{interno}</article>'
    )


def _par(testo: str, num: str | None = None) -> str:
    """Un <paragraph> con <content>; senza num se num è None (i casi irregolari)."""
    parte_num = f"<num>{num}</num>" if num is not None else ""
    return f"<paragraph>{parte_num}<content><p>{testo}</p></content></paragraph>"


def test_comma_semplice() -> None:
    avvisi: list[str] = []
    art = leggi_articolo(_articolo(_par("Ogni lavoratore deve ((prendersi)) cura", "1.")), POS, avvisi)
    assert art.numero == "20"
    assert art.rubrica == "Obblighi dei lavoratori"
    assert (art.titolo, art.capo, art.sezione) == ("I", "III", None)
    assert art.capo_nome == "Gestione della prevenzione nei luoghi di lavoro"
    assert art.commi == [Comma("1", "Ogni lavoratore deve prendersi cura", [])]
    assert art.abrogato is False
    assert avvisi == []


def test_rinvio_nella_rubrica_tolto() -> None:
    # Le note valgono per tutto l'articolo: anche un rinvio nella rubrica va tolto.
    nota = _par("---------- AGGIORNAMENTO (15) La L. 7 luglio 2009, n. 88 ha disposto...")
    elemento = ET.fromstring(
        f'<article xmlns="{NS}"><num>Art. 20.</num><heading>Obblighi dei lavoratori ((15))</heading>'
        f'{_par("Testo.", "1.")}{nota}</article>'
    )
    assert leggi_articolo(elemento, POS, []).rubrica == "Obblighi dei lavoratori"


def test_valore_tenuto_finisce_negli_avvisi() -> None:
    # "((20))" senza nota è tenuto come valore: è una deduzione, quindi va resa visibile.
    avvisi: list[str] = []
    art = leggi_articolo(_articolo(_par("non superiore a ((20)) centimetri.", "1.")), POS, avvisi)
    assert art.commi[0].testo == "non superiore a 20 centimetri."
    assert len(avvisi) == 1 and "art. 20" in avvisi[0] and "((20))" in avvisi[0]


def test_comma_con_lettere() -> None:
    lista = (
        "<paragraph><num>2.</num><list><intro><p>I lavoratori devono: </p></intro>"
        "<point><num>a)</num><content><p>contribuire</p></content></point>"
        "<point><num>b-bis)</num><content><p>osservare</p></content></point>"
        "</list></paragraph>"
    )
    art = leggi_articolo(_articolo(lista), POS, [])
    assert art.commi == [
        Comma("2", "I lavoratori devono:", [Lettera("a", "contribuire"), Lettera("b-bis", "osservare")])
    ]


def test_scarta_segnaposto_e_note() -> None:
    avvisi: list[str] = []
    interno = (
        _par("((")
        + _par("Ogni lavoratore", "1.")
        + _par("))")
        + _par("---------- AGGIORNAMENTO (6) Il D.Lgs. 3 agosto 2009, n. 106 ha disposto")
    )
    art = leggi_articolo(_articolo(interno), POS, avvisi)
    assert art.commi == [Comma("1", "Ogni lavoratore", [])]
    assert avvisi == []


def test_numero_dentro_il_testo() -> None:
    art = leggi_articolo(_articolo(_par("((4-bis. Il Ministero della salute))")), POS, [])
    assert art.commi == [Comma("4-bis", "Il Ministero della salute", [])]


def test_lettera_isolata_riattaccata() -> None:
    interno = _par("il datore comunica:", "6.") + _par("a) le motivazioni;") + _par("b) il livello;")
    art = leggi_articolo(_articolo(interno), POS, [])
    assert art.commi == [
        Comma("6", "il datore comunica:", [Lettera("a", "le motivazioni;"), Lettera("b", "il livello;")])
    ]


def test_lettera_isolata_senza_comma_prima() -> None:
    avvisi: list[str] = []
    art = leggi_articolo(_articolo(_par("a) qualcosa")), POS, avvisi)
    assert art.commi == []
    assert len(avvisi) == 1 and "art. 20" in avvisi[0]


def test_unico_comma_senza_numero() -> None:
    avvisi: list[str] = []
    art = leggi_articolo(_articolo(_par("((La sorveglianza sanitaria viene effettuata))")), POS, avvisi)
    assert art.commi == [Comma(None, "La sorveglianza sanitaria viene effettuata", [])]
    assert avvisi == []


def test_testo_senza_numero_dopo_altri_commi() -> None:
    avvisi: list[str] = []
    art = leggi_articolo(_articolo(_par("Primo comma", "1.") + _par("Testo strano")), POS, avvisi)
    assert art.commi == [Comma("1", "Primo comma", []), Comma(None, "Testo strano", [])]
    assert len(avvisi) == 1 and "art. 20" in avvisi[0]


def test_articolo_abrogato() -> None:
    art = leggi_articolo(_articolo(_par("((ARTICOLO ABROGATO DAL D.LGS. 3 AGOSTO 2009, N. 106))")), POS, [])
    assert art.abrogato is True
    assert art.commi == []


def test_ignora_note_all_articolo() -> None:
    nota = "<section><heading>Note all'art. 20</heading><content><p>nota</p></content></section>"
    art = leggi_articolo(_articolo(_par("Ogni lavoratore", "1.") + nota), POS, [])
    assert art.commi == [Comma("1", "Ogni lavoratore", [])]


def test_numero_bis() -> None:
    art = leggi_articolo(_articolo(_par("Testo", "1."), numero="Art. 73-bis."), POS, [])
    assert art.numero == "73-bis"


# --- allegati ----------------------------------------------------------------------


def _allegato(nome: str, righe: list[str]) -> ET.Element:
    """Costruisce un <doc name="Allegato ..."> con il testo dato, una riga per elemento."""
    testo = "\n".join(righe)
    return ET.fromstring(f'<doc xmlns="{NS}" name="{nome}"><mainBody><p>{testo}</p></mainBody></doc>')


def test_numero_allegato() -> None:
    assert numero_allegato("Allegato VI") == "VI"
    assert numero_allegato("Allegato I bis") == "I-bis"
    assert numero_allegato("Allegato III-Allegato 3A") == "3A"
    assert numero_allegato("Allegato XLIII ter") == "XLIII-ter"


def test_allegato_normale() -> None:
    righe = [
        "ALLEGATO VI",
        "((",
        "DISPOSIZIONI CONCERNENTI L'USO DELLE ATTREZZATURE DI LAVORO",
        "1.1 Le attrezzature e' bene",
        "))",
    ]
    allegato = leggi_allegato(_allegato("Allegato VI", righe), [])
    assert allegato.numero == "VI"
    assert allegato.nome == "Disposizioni concernenti l'uso delle attrezzature di lavoro"
    # La riga "ALLEGATO VI" è tolta; gli a capo tra i punti restano.
    assert allegato.testo == "DISPOSIZIONI CONCERNENTI L'USO DELLE ATTREZZATURE DI LAVORO\n1.1 Le attrezzature è bene"
    assert allegato.abrogato is False
    assert allegato.solo_immagini is False


def test_intestazione_tolta_senza_avvisi() -> None:
    # Sul file vero la prima riga è "ALLEGATO VI" (45 volte) o "Allegato VIII" (10): entrambe vanno bene.
    avvisi: list[str] = []
    leggi_allegato(_allegato("Allegato VI", ["ALLEGATO VI", "1.1 Testo"]), avvisi)
    leggi_allegato(_allegato("Allegato VIII", ["Allegato VIII", "1.1 Testo"]), avvisi)
    assert avvisi == []


def test_prima_riga_non_intestazione_tenuta_con_avviso() -> None:
    # Se la prima riga non è "Allegato ...", toglierla perderebbe testo vero: resta, e lo si segnala.
    avvisi: list[str] = []
    allegato = leggi_allegato(_allegato("Allegato VI", ["1.1 Le attrezzature", "1.2 Seconda"]), avvisi)
    assert allegato.testo == "1.1 Le attrezzature\n1.2 Seconda"
    assert len(avvisi) == 1 and "allegato VI" in avvisi[0]


def test_riga_che_inizia_con_allegato_ma_non_e_l_intestazione() -> None:
    # "ALLEGATO ABROGATO ..." inizia con "allegato" ma non è "ALLEGATO XXXIX": toglierla perderebbe
    # proprio la riga che dice che l'allegato è abrogato.
    avvisi: list[str] = []
    allegato = leggi_allegato(
        _allegato("Allegato XXXIX", ["ALLEGATO ABROGATO DAL D.LGS. 4 SETTEMBRE 2024, N. 135"]), avvisi
    )
    assert allegato.testo == "ALLEGATO ABROGATO DAL D.LGS. 4 SETTEMBRE 2024, N. 135"
    assert allegato.abrogato is True
    assert len(avvisi) == 1 and "allegato XXXIX" in avvisi[0]


def test_valore_tenuto_nell_allegato_finisce_negli_avvisi() -> None:
    avvisi: list[str] = []
    righe = ["ALLEGATO I-BIS", "per ciascun lavoratore:", "((5))"]
    allegato = leggi_allegato(_allegato("Allegato I bis", righe), avvisi)
    assert allegato.testo == "per ciascun lavoratore:\n5"
    assert len(avvisi) == 1 and "allegato I-bis" in avvisi[0] and "((5))" in avvisi[0]


def test_allegato_senza_testo() -> None:
    avvisi: list[str] = []
    allegato = leggi_allegato(ET.fromstring(f'<doc xmlns="{NS}" name="Allegato VI"></doc>'), avvisi)
    assert allegato.testo == ""
    assert avvisi == ["allegato VI: senza testo"]


def test_nome_dopo_riferimento_articolo() -> None:
    allegato = leggi_allegato(
        _allegato("Allegato I", ["ALLEGATO I", "(articolo 14, comma 1)", "Fattispecie di violazione"]),
        [],
    )
    assert allegato.nome == "Fattispecie di violazione"


def test_nome_assente_se_inizia_con_parte_o_lettera() -> None:
    allegato = leggi_allegato(
        _allegato("Allegato XX", ["ALLEGATO XX", "A. Costruzione e impiego di scale portatili"]),
        [],
    )
    assert allegato.nome is None


def test_nomi_corretti_a_mano() -> None:
    xlix = ["ALLEGATO XLIX", "RIPARTIZIONE DELLE AREE IN CUI POSSONO FORMARSI ATMOSFERE ESPLOSIVE OSSERVAZIONE PRELIMINARE."]
    assert leggi_allegato(_allegato("Allegato XLIX", xlix), []).nome == (
        "Ripartizione delle aree in cui possono formarsi atmosfere esplosive"
    )
    xxviii = ["Allegato XXVIII", "PRESCRIZIONI PER LA SEGNALAZIONE Dl OSTACOLI"]
    assert leggi_allegato(_allegato("Allegato XXVIII", xxviii), []).nome == (
        "Prescrizioni per la segnalazione di ostacoli e di punti di pericolo "
        "e per la segnalazione delle vie di circolazione"
    )
    # Sigla in maiuscole e minuscole: il nome non è tutto maiuscolo, e il punto finale è della sigla.
    xxii = ["ALLEGATO XXII", "CONTENUTI MINIMI DEL Pi.M.U.S."]
    assert leggi_allegato(_allegato("Allegato XXII", xxii), []).nome == "Contenuti minimi del Pi.M.U.S."


def test_allegato_abrogato() -> None:
    allegato = leggi_allegato(
        _allegato("Allegato XXXIX", ["ALLEGATO XXXIX", "((ALLEGATO ABROGATO DAL D.LGS. 4 SETTEMBRE 2024, N. 135))"]),
        [],
    )
    assert allegato.abrogato is True
    assert allegato.nome is None


def test_solo_immagini() -> None:
    grafico = ["Parte di provvedimento in formato grafico"]
    assert leggi_allegato(_allegato("Allegato VII", ["ALLEGATO VII", *grafico]), []).solo_immagini is True
    assert leggi_allegato(_allegato("Allegato VIII", ["Allegato VIII", "INDICAZIONI"]), []).solo_immagini is False


def test_nota_in_fondo_tolta() -> None:
    righe = ["ALLEGATO IV", "REQUISITI", "1. Testo vero", "-----------", "AGGIORNAMENTO (70)", "La L. 11 marzo 2026"]
    allegato = leggi_allegato(_allegato("Allegato IV", righe), [])
    assert allegato.testo == "REQUISITI\n1. Testo vero"


# --- leggi_decreto (XML piccolo) ----------------------------------------------------


def _capitolo(num: str, heading: str, *articoli: str) -> str:
    """Un <chapter> con gli articoli dati (numeri), ognuno con un comma."""
    interno = "".join(
        f"<article><num>Art. {n}.</num><heading>Rubrica {n}</heading>{_par('Testo', '1.')}</article>"
        for n in articoli
    )
    return f"<chapter><num>{num}</num><heading>{heading}</heading>{interno}</chapter>"


def _decreto(cartella: Path, capitoli: str, allegati: str = "", versione: str | None = "2026-04-07") -> Path:
    """Scrive un piccolo XML Akoma Ntoso nella cartella temporanea del test e ne restituisce il percorso.

    `versione`: data scritta in <meta> come nel file vero (FRBRExpression/FRBRdate); None = niente <meta>.
    """
    meta = (
        f'<meta><identification><FRBRExpression><FRBRdate date="{versione}" name=""/>'
        "</FRBRExpression></identification></meta>"
        if versione is not None
        else ""
    )
    xml = (
        f'<akomaNtoso xmlns="{NS}"><act>{meta}<body>{capitoli}</body>'
        f"<attachments>{allegati}</attachments></act></akomaNtoso>"
    )
    percorso = cartella / "decreto.xml"
    percorso.write_text(xml, encoding="utf-8")
    return percorso


def test_posizione_si_eredita_e_si_azzera(tmp_path: Path) -> None:
    # tmp_path: cartella temporanea fornita da pytest, diversa per ogni test.
    capitoli = (
        _capitolo("Titolo I", "PRINCIPI COMUNI Capo I Disposizioni generali", "1")
        + _capitolo("Capo II", "Sistema istituzionale", "5")
        + _capitolo("Titolo II", "LUOGHI DI LAVORO", "62")
    )
    decreto = leggi_decreto(_decreto(tmp_path, capitoli))
    art1, art5, art62 = decreto.articoli
    assert (art1.titolo, art1.capo, art1.capo_nome) == ("I", "I", "Disposizioni generali")
    assert (art5.titolo, art5.titolo_nome, art5.capo) == ("I", "Principi comuni", "II")
    assert (art62.titolo, art62.titolo_nome, art62.capo) == ("II", "Luoghi di lavoro", None)
    assert decreto.avvisi == []


def test_sezione_mancante_genera_avviso(tmp_path: Path) -> None:
    capitoli = (
        _capitolo("Titolo IX", "SOSTANZE PERICOLOSE Capo II Protezione da agenti cancerogeni", "233")
        + _capitolo("Sezione II", "Obblighi del datore di lavoro", "235")
    )
    decreto = leggi_decreto(_decreto(tmp_path, capitoli))
    art233, art235 = decreto.articoli
    assert art233.sezione is None  # non si inventa una "Sezione I"
    assert (art235.sezione, art235.sezione_nome) == ("II", "Obblighi del datore di lavoro")
    assert len(decreto.avvisi) == 1 and "Sezione II" in decreto.avvisi[0]


def test_legge_gli_allegati_in_ordine(tmp_path: Path) -> None:
    allegato = '<attachment><doc name="Allegato I"><mainBody><p>ALLEGATO I\nNome</p></mainBody></doc></attachment>'
    decreto = leggi_decreto(_decreto(tmp_path, _capitolo("Titolo I", "PRINCIPI COMUNI", "1"), allegato))
    assert [a.numero for a in decreto.allegati] == ["I"]


# --- versione del testo (data del consolidato in <meta>) ------------------------------


def test_versione_letta_dal_meta(tmp_path: Path) -> None:
    percorso = _decreto(tmp_path, _capitolo("Titolo I", "PRINCIPI COMUNI", "1"))
    assert leggi_decreto(percorso).versione == "2026-04-07"


def test_versione_mancante_errore(tmp_path: Path) -> None:
    # Meglio fermare l'ingestion che scrivere frammenti senza versione.
    percorso = _decreto(tmp_path, _capitolo("Titolo I", "PRINCIPI COMUNI", "1"), versione=None)
    with pytest.raises(ValueError, match="FRBRdate"):
        leggi_decreto(percorso)


def test_versione_non_valida_errore(tmp_path: Path) -> None:
    percorso = _decreto(tmp_path, _capitolo("Titolo I", "PRINCIPI COMUNI", "1"), versione="2026-13-45")
    with pytest.raises(ValueError, match="2026-13-45"):
        leggi_decreto(percorso)


# --- separa_commi_incollati --------------------------------------------------------
# Commi finti e tabella dei casi passata a mano: la tabella vera (COMMI_INCOLLATI) si prova sul file vero
# in test_parse_decreto.py.


def _numeri(commi: list[Comma]) -> list[str | None]:
    return [comma.numero for comma in commi]


def test_divisione_nel_testo() -> None:
    commi = [Comma("4", "Testo quattro. 5. Testo cinque. 6-bis. Testo sei bis.", [])]
    avvisi: list[str] = []
    risultato = separa_commi_incollati("29", commi, avvisi, casi={("29", "4"): ["5", "6-bis"]})
    assert _numeri(risultato) == ["4", "5", "6-bis"]
    assert [c.testo for c in risultato] == ["Testo quattro.", "Testo cinque.", "Testo sei bis."]
    assert avvisi == []


def test_lettere_passano_all_ultimo() -> None:
    # Art. 29: le lettere a), b), c) dell'XML stanno sotto il comma 4 ma sono del comma 7.
    lettere = [Lettera("a", "prima;"), Lettera("b", "seconda.")]
    commi = [Comma("4", "Quattro. 7. Le aziende:", lettere)]
    risultato = separa_commi_incollati("29", commi, [], casi={("29", "4"): ["7"]})
    assert risultato[0].lettere == []
    assert (risultato[1].numero, risultato[1].testo, risultato[1].lettere) == ("7", "Le aziende:", lettere)


def test_divisione_nell_ultima_lettera() -> None:
    # Art. 99: il comma 1.1 è finito dentro la lettera c) del comma 1.
    commi = [
        Comma("1", "Il committente trasmette:", [Lettera("a", "cantieri;"), Lettera("c", "Ultima lettera. 1.1. Nuovo comma.")]),
        Comma("1-bis", "Altro.", []),
    ]
    risultato = separa_commi_incollati("99", commi, [], casi={("99", "1"): ["1.1"]})
    assert _numeri(risultato) == ["1", "1.1", "1-bis"]
    assert risultato[0].lettere[-1] == Lettera("c", "Ultima lettera.")
    assert (risultato[1].testo, risultato[1].lettere) == ("Nuovo comma.", [])


def test_comma_senza_numero_diventa_1() -> None:
    # Art. 211: un comma senza numero seguito da "2." è il comma 1 (decisione di Diego).
    commi = [Comma(None, "Primo. 2. Secondo. 3. Terzo.", [])]
    risultato = separa_commi_incollati("211", commi, [], casi={("211", None): ["2", "3"]})
    assert _numeri(risultato) == ["1", "2", "3"]


def test_ordine_degli_altri_commi() -> None:
    commi = [Comma("1", "Uno.", []), Comma("3", "Tre. 3.1. Tre uno. 3.2. Tre due.", []), Comma("3-bis", "Bis.", [])]
    risultato = separa_commi_incollati("18", commi, [], casi={("18", "3"): ["3.1", "3.2"]})
    assert _numeri(risultato) == ["1", "3", "3.1", "3.2", "3-bis"]


def test_numeri_con_punto_e_bis() -> None:
    testo = "Tre. 3.1. Uno. 6-bis. Bis."
    risultato = separa_commi_incollati("18", [Comma("3", testo, [])], [], casi={("18", "3"): ["3.1", "6-bis"]})
    assert _numeri(risultato) == ["3", "3.1", "6-bis"]
    # "6." non deve riconoscere l'inizio di "6-bis.": il marcatore manca, quindi avviso e comma invariato.
    avvisi: list[str] = []
    risultato = separa_commi_incollati("18", [Comma("3", testo, [])], avvisi, casi={("18", "3"): ["6"]})
    assert _numeri(risultato) == ["3"] and len(avvisi) == 1


def test_marcatore_doppio_avviso() -> None:
    commi = [Comma("4", "Quattro, vedi 5. Altro. 5. Cinque.", [])]
    avvisi: list[str] = []
    risultato = separa_commi_incollati("29", commi, avvisi, casi={("29", "4"): ["5"]})
    assert risultato == commi  # invariato: nessuna perdita silenziosa
    assert len(avvisi) == 1 and "art. 29" in avvisi[0] and "'5'" in avvisi[0]


def test_marcatori_fuori_ordine_avviso() -> None:
    commi = [Comma("4", "Quattro. 6. Sei. 5. Cinque.", [])]
    avvisi: list[str] = []
    risultato = separa_commi_incollati("29", commi, avvisi, casi={("29", "4"): ["5", "6"]})
    assert risultato == commi
    assert len(avvisi) == 1


def test_marcatore_mancante_avviso() -> None:
    # Es. un testo vigente futuro in cui Normattiva ha già separato i commi: niente doppioni.
    commi = [Comma("4", "Quattro senza altri commi.", []), Comma("5", "Cinque.", [])]
    avvisi: list[str] = []
    risultato = separa_commi_incollati("29", commi, avvisi, casi={("29", "4"): ["5"]})
    assert risultato == commi
    assert len(avvisi) == 1


def test_articolo_non_in_elenco() -> None:
    commi = [Comma("1", "Uno. 2. Due.", [])]
    avvisi: list[str] = []
    assert separa_commi_incollati("20", commi, avvisi, casi={("29", "4"): ["5"]}) == commi
    assert avvisi == []

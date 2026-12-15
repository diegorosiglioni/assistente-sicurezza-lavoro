"""Scenari dell'agente con modello finto e strumenti MCP veri (registro generato + mock di cerca_normativa)."""

from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager

import pytest

from agent.citazioni import AVVERTENZA
from agent.grafo import MAX_MESSAGGI_STORIA, esegui, prepara_messaggi
from agent.modello import ModelloOpenAI, RispostaModello
from agent.strumenti import StrumentiMCP

from .conftest import DATA_RIF, ModelloFinto, chiamata, finale, risultati_strumenti, strumento

DOMANDA_BIANCHI = ("Il dipendente Bianchi può continuare a utilizzare il carrello elevatore? "
                   "Quali obblighi di formazione prevede la norma per questa attrezzatura?")


def chat(*contenuti: str) -> list[dict]:
    ruoli = ["utente", "assistente"]
    return [{"ruolo": ruoli[i % 2], "contenuto": c} for i, c in enumerate(contenuti)]


def esegui_sync(messaggi, modello, apri, imp):
    return asyncio.run(esegui(messaggi, modello, apri, imp, oggi=DATA_RIF))


def test_caso_combinato_bianchi(apri_strumenti, imp):
    def risposta_finale(messaggi):
        registro, normativa = risultati_strumenti(messaggi)[-2:]
        carrello = next(c for c in registro["dipendente"]["corsi"] if c["tipo"] == "Formazione carrello elevatore")
        # La scadenza arriva al modello già calcolata dal codice (calcola_scadenza via MCP), non da lui.
        assert carrello["scadenza"].startswith("SCADUTO il ")
        assert registro["dipendente"]["esito_attrezzature"]["carrello elevatore"].startswith("NON in regola")
        generale = next(c for c in registro["dipendente"]["corsi"] if c["tipo"] == "Formazione generale")
        assert generale["scadenza"] == "nessuna (non scade)"   # validita_anni null: nessun calcolo
        assert "art. 71, comma 7" in [r["fonte"] for r in normativa["risultati"]]
        return finale("**No**: il corso carrello elevatore di Mario Bianchi è **scaduto**.\n\n"
                      "La norma (art. 71, comma 7) richiede una formazione adeguata e specifica.")

    # Regola 8 del prompt: registro e normativa nella stessa risposta del modello.
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Bianchi"),
                                     chiamata("cerca_normativa", query="formazione carrello elevatore")),
                           risposta_finale)
    r = esegui_sync(chat(DOMANDA_BIANCHI), modello, apri_strumenti, imp)

    assert r["errore"] is None
    assert [s["nome"] for s in r["strumenti"]] == ["registro_formazione", "calcola_scadenza", "calcola_scadenza",
                                                   "cerca_normativa"]
    assert all(s["esito"] == "ok" and s["durata_ms"] >= 0 for s in r["strumenti"])
    assert r["strumenti"][0]["argomenti"] == {"dipendente": "Bianchi"}
    assert {s["argomenti"]["validita_anni"] for s in r["strumenti"][1:3]} == {5}
    assert len(modello.ricevuti) == 2                          # due sole chiamate al modello
    assert [(f["documento"], f["sezione"]) for f in r["fonti"]] == [("D.Lgs. 81/2008", "art. 71, comma 7")]
    # Domanda combinata (dipendente + norma): la query è la sola parte normativa della domanda, con k=5
    # (misure del 13/12 con il retrieval vero). Il retrieval finto (parole in comune) trova l'art. 71, comma 7.
    assert r["strumenti"][3]["argomenti"] == {
        "query": "Quali obblighi di formazione prevede la norma per questa attrezzatura?", "k": 5}
    assert r["fonti"][0]["url"].startswith("https://www.normattiva.it/")
    assert r["risposta"].endswith(AVVERTENZA) and "scaduto" in r["risposta"]
    # Tabella del registro aggiunta dal codice, prima dell'avvertenza.
    assert "Mario Bianchi (D007)" in r["risposta"] and "❌ SCADUTO il " in r["risposta"]
    assert r["risposta"].index("Dal registro") < r["risposta"].index(AVVERTENZA)
    # Il modello riceve istruzioni con la data e la domanda dell'utente.
    assert modello.ricevuti[0][0]["role"] == "system" and DATA_RIF.isoformat() in modello.ricevuti[0][0]["content"]
    assert modello.ricevuti[0][-1] == {"role": "user", "content": DOMANDA_BIANCHI}


def test_scadenze_non_calcolate_se_il_registro_da_errore(apri_strumenti, imp):
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Rossi")), finale("Quale Rossi?"))
    r = esegui_sync(chat("Rossi?"), modello, apri_strumenti, imp)
    assert [s["nome"] for s in r["strumenti"]] == ["registro_formazione"]


def test_solo_formazione_generale_nessun_calcolo(apri_strumenti, imp):
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Marino")), finale("Solo generale."))
    r = esegui_sync(chat("Davide Marino?"), modello, apri_strumenti, imp)
    assert [s["nome"] for s in r["strumenti"]] == ["registro_formazione"]


def test_nome_ambiguo_chiede_chiarimento(apri_strumenti, imp):
    def chiarimento(messaggi):
        errore = risultati_strumenti(messaggi)[-1]["errore"]
        assert errore["codice"] == "NOME_AMBIGUO" and len(errore["candidati"]) == 2
        return finale("Nel registro ci sono due Rossi: Luca (manutentore) e Paolo (saldatore). Quale intendi?")

    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Rossi")), chiarimento)
    r = esegui_sync(chat("Il signor Rossi ha il corso antincendio?"), modello, apri_strumenti, imp)
    assert r["errore"] is None and r["fonti"] == []
    assert r["strumenti"][0]["esito"] == "errore"
    assert "Quale intendi?" in r["risposta"]


def test_seguito_della_conversazione_arriva_al_modello(apri_strumenti, imp):
    modello = ModelloFinto(finale("Paolo Rossi ha il corso antincendio valido."))
    esegui_sync(chat("Il signor Rossi ha il corso antincendio?", "Quale dei due Rossi?", "Paolo"),
                modello, apri_strumenti, imp)
    assert [m["role"] for m in modello.ricevuti[0]] == ["system", "user", "assistant", "user"]


def test_dipendente_inesistente(apri_strumenti, imp):
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Neri")),
                           finale("Neri non è presente nel registro."))
    r = esegui_sync(chat("Il dipendente Neri è in regola?"), modello, apri_strumenti, imp)
    assert r["strumenti"][0]["esito"] == "errore" and r["errore"] is None


def test_nessun_risultato_ha_esito_vuoto(apri_strumenti, imp):
    modello = ModelloFinto(strumento(chiamata("cerca_normativa", query="ricetta carbonara")),
                           finale("L'informazione non è presente nei documenti disponibili."))
    r = esegui_sync(chat("Cosa prevede la norma sulla ricetta della carbonara?"), modello, apri_strumenti, imp)
    assert r["strumenti"][0]["esito"] == "vuoto" and r["fonti"] == []


def test_richiesta_fuori_ambito_senza_strumenti(apri_strumenti, imp):
    modello = ModelloFinto(finale("Mi occupo solo di sicurezza sul lavoro e formazione: non posso aiutarti con ricette."))
    r = esegui_sync(chat("Mi dai la ricetta della carbonara?"), modello, apri_strumenti, imp)
    assert r == {"risposta": r["risposta"], "fonti": [], "strumenti": [], "errore": None}
    assert r["risposta"].endswith(AVVERTENZA)


def test_citazione_inventata_chiede_una_correzione(apri_strumenti, imp):
    def corretta(messaggi):
        assert "art. 999" in messaggi[-1]["content"] and messaggi[-1]["role"] == "user"
        return finale("La formazione è disciplinata dall'art. 37, comma 1.")

    modello = ModelloFinto(strumento(chiamata("cerca_normativa", query="obblighi datore di lavoro formazione dei lavoratori")),
                           finale("Lo prevede l'art. 999, comma 1."), corretta)
    r = esegui_sync(chat("Quali obblighi ha il datore di lavoro sulla formazione dei lavoratori?"),
                    modello, apri_strumenti, imp)
    assert [f["sezione"] for f in r["fonti"]] == ["art. 37, comma 1"]
    assert "999" not in r["risposta"] and "Attenzione" not in r["risposta"]


def test_citazione_inventata_senza_tempo_per_correggere_viene_segnalata(apri_strumenti, imp):
    from dataclasses import replace
    imp = replace(imp, scadenza_secondi=30)   # sotto il margine per una correzione
    modello = ModelloFinto(finale("Lo prevede l'art. 2087 del codice civile e l'art. 37."))
    r = esegui_sync(chat("Chi paga la formazione?"), modello, apri_strumenti, imp)
    assert "non sono stati verificati: art. 2087, art. 37" in r["risposta"]
    assert r["fonti"] == [] and r["errore"] is None and len(modello.ricevuti) == 1


def test_argomenti_non_validi_e_strumento_sconosciuto(apri_strumenti, imp):
    from agent.modello import ChiamataStrumento
    rotta = ChiamataStrumento(id="c1", nome="registro_formazione", argomenti_grezzi="{non json")
    sconosciuto = chiamata("apri_segnalazione", testo="x")
    tipo_sbagliato = chiamata("calcola_scadenza", data_corso="2021-03-15", validita_anni="cinque")
    modello = ModelloFinto(strumento(rotta, sconosciuto, tipo_sbagliato), finale("Non sono riuscito a usare gli strumenti."))
    r = esegui_sync(chat("Bianchi? Corso del 2021-03-15"), modello, apri_strumenti, imp)
    assert [s["esito"] for s in r["strumenti"]] == ["errore", "errore", "errore"]
    assert r["strumenti"][0]["argomenti"] == {"_testo": "{non json"}
    assert r["errore"] is None


def test_iterazioni_esaurite(apri_strumenti, imp):
    sempre = [strumento(chiamata("registro_formazione", dipendente="Bianchi"))] * imp.max_iterazioni
    r = esegui_sync(chat("Bianchi?"), ModelloFinto(*sempre), apri_strumenti, imp)
    assert r["errore"]["codice"] == "ITERAZIONI_ESAURITE" and r["risposta"] is None
    # Gli strumenti già chiamati restano nel registro (registro_formazione più le scadenze calcolate dal codice).
    assert [x["nome"] for x in r["strumenti"]].count("registro_formazione") == imp.max_iterazioni


def test_tempo_esaurito(apri_strumenti, imp):
    from dataclasses import replace
    imp = replace(imp, scadenza_secondi=0.3)
    r = esegui_sync(chat("Bianchi?"), ModelloFinto(finale("tardi"), attesa=2), apri_strumenti, imp)
    assert r["errore"]["codice"] == "TEMPO_ESAURITO" and r["fonti"] == []


def test_modello_non_disponibile(apri_strumenti, imp):
    # Client OpenAI vero verso una porta chiusa: nessun LM Studio in ascolto.
    modello = ModelloOpenAI("http://127.0.0.1:9/v1", "x", "qualsiasi")
    r = esegui_sync(chat("Ciao"), modello, apri_strumenti, imp)
    assert r["errore"]["codice"] == "MODELLO_NON_DISPONIBILE" and "LM Studio" in r["errore"]["messaggio"]


def test_mcp_non_disponibile(imp):
    r = esegui_sync(chat("Ciao"), ModelloFinto(finale("x")), lambda: StrumentiMCP("http://127.0.0.1:9/mcp"), imp)
    assert r["errore"]["codice"] == "MCP_NON_DISPONIBILE"


def test_errore_imprevisto_diventa_errore_interno(apri_strumenti, imp):
    class Rotto:
        async def completa(self, *a, **k) -> RispostaModello:
            raise ZeroDivisionError("guasto")
    r = esegui_sync(chat("Ciao"), Rotto(), apri_strumenti, imp)
    assert r["errore"]["codice"] == "ERRORE_INTERNO"


def test_tool_call_nel_testo_viene_recuperata():
    from agent.modello import recupera_chiamate_dal_testo
    c = recupera_chiamate_dal_testo('<tool_call>\n{"name": "registro_formazione", "arguments": {"dipendente": "Verdi"}}\n</tool_call>')
    assert c[0].nome == "registro_formazione" and '"Verdi"' in c[0].argomenti_grezzi
    assert recupera_chiamate_dal_testo("<tool_call>{rotto}</tool_call>") == []


def test_prepara_messaggi_tiene_la_parte_recente():
    lunghi = chat(*[f"messaggio {i} " + "x" * 2000 for i in range(11)])
    messaggi = prepara_messaggi(lunghi, DATA_RIF)
    assert messaggi[0]["role"] == "system"
    assert messaggi[1]["role"] == "user"                       # mai iniziare da un messaggio dell'assistente
    assert messaggi[-1]["content"].startswith("messaggio 10")  # l'ultima domanda c'è sempre
    assert len(messaggi) - 1 <= MAX_MESSAGGI_STORIA


@pytest.mark.parametrize("n", [1, 3])
def test_strumenti_paralleli_nella_stessa_risposta(apri_strumenti, imp, n):
    chiamate = [chiamata("calcola_scadenza", data_corso="2021-03-15", validita_anni=5 + i,
                         data_riferimento="2026-12-11") for i in range(n)]
    modello = ModelloFinto(strumento(*chiamate), finale("fatto"))
    r = esegui_sync(chat("Scadenze di un corso del 2021-03-15?"), modello, apri_strumenti, imp)
    assert len(r["strumenti"]) == n
    tool = [m for m in modello.ricevuti[1] if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in tool] == [c.id for c in chiamate]


@asynccontextmanager
async def _non_usato():
    yield None


def test_prefisso_del_prompt_identico_a_ogni_chiamata(apri_strumenti, imp):
    """Istruzioni e definizioni degli strumenti non cambiano tra le chiamate: LM Studio ne riusa la cache."""
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Bianchi"),
                                     chiamata("cerca_normativa", query="carrello elevatore")), finale("ok"))
    esegui_sync(chat(DOMANDA_BIANCHI), modello, apri_strumenti, imp)
    secondo = ModelloFinto(finale("ok"))
    esegui_sync(chat("Altra domanda"), secondo, apri_strumenti, imp)
    sistemi = [m[0] for m in modello.ricevuti + secondo.ricevuti]
    strumenti = modello.strumenti_ricevuti + secondo.strumenti_ricevuti
    assert all(s == sistemi[0] for s in sistemi) and all(t == strumenti[0] for t in strumenti)
    assert [t["function"]["name"] for t in strumenti[0]] == sorted(t["function"]["name"] for t in strumenti[0])
    # La seconda chiamata della stessa richiesta estende la prima: stesso inizio dei messaggi.
    assert modello.ricevuti[1][:len(modello.ricevuti[0])] == modello.ricevuti[0]


def test_definizioni_compatte(apri_strumenti, imp):
    modello = ModelloFinto(finale("ok"))
    esegui_sync(chat("Ciao"), modello, apri_strumenti, imp)
    testo = json.dumps(modello.strumenti_ricevuti[0])
    assert '"title"' not in testo and '"anyOf"' not in testo
    scadenza = next(t for t in modello.strumenti_ricevuti[0] if t["function"]["name"] == "calcola_scadenza")
    assert scadenza["function"]["parameters"]["properties"]["data_riferimento"]["type"] == "string"
    assert scadenza["function"]["parameters"]["required"] == ["data_corso", "validita_anni"]


def test_citazione_senza_ricerca_chiede_di_cercare(apri_strumenti, imp):
    def dopo_correzione(messaggi):
        assert "Chiama cerca_normativa" in messaggi[-1]["content"]
        return strumento(chiamata("cerca_normativa", query="formazione carrello elevatore"))
    modello = ModelloFinto(finale("Lo dice l'art. 36, comma 4."), dopo_correzione,
                           finale("Serve formazione specifica (art. 73, comma 4)."))
    r = esegui_sync(chat("Cosa serve per il carrello?"), modello, apri_strumenti, imp)
    assert [s["nome"] for s in r["strumenti"]] == ["cerca_normativa"]
    assert [f["sezione"] for f in r["fonti"]] == ["art. 73, comma 4"] and "Attenzione" not in r["risposta"]


def test_domanda_di_normativa_senza_ricerca_la_ricerca_la_fa_il_codice(apri_strumenti, imp):
    """Il modello risponde senza cercare; il codice chiama cerca_normativa con la domanda."""
    domanda = "Cosa prevede la norma sulla durata dei corsi di formazione?"

    def sui_risultati(messaggi):
        assert messaggi[-2]["tool_calls"][0]["function"]["name"] == "cerca_normativa"
        assert "senza cercare" not in str(messaggi)   # la risposta scartata non resta nella cronologia
        return finale("L'informazione non è presente nei documenti disponibili.")

    modello = ModelloFinto(finale("Risposta data senza cercare."), sui_risultati)
    r = esegui_sync(chat(domanda), modello, apri_strumenti, imp)
    assert [s["nome"] for s in r["strumenti"]] == ["cerca_normativa"]
    assert r["strumenti"][0]["argomenti"] == {"query": domanda, "k": 3}
    assert "non è presente" in r["risposta"] and r["errore"] is None and len(modello.ricevuti) == 2


@pytest.mark.parametrize("domanda", ["Mi dai la ricetta della carbonara?", "La formazione di Anna Verdi è ancora valida?",
                                     "Il dipendente Neri è in regola con la formazione?", "Paolo"])
def test_nessuna_ricerca_forzata_fuori_dalla_normativa(apri_strumenti, imp, domanda):
    modello = ModelloFinto(finale("Risposta."))
    r = esegui_sync(chat(domanda), modello, apri_strumenti, imp)
    assert r["strumenti"] == [] and len(modello.ricevuti) == 1


def test_ricerca_forzata_una_sola_volta(apri_strumenti, imp):
    """Se dopo la ricerca forzata il modello risponde ancora senza cercare, la risposta resta quella."""
    modello = ModelloFinto(finale("Senza cercare."), finale("Ancora niente."))
    r = esegui_sync(chat("Quali obblighi ha il preposto?"), modello, apri_strumenti, imp)
    assert [s["nome"] for s in r["strumenti"]] == ["cerca_normativa"] and len(modello.ricevuti) == 2


def test_ricerca_forzata_non_se_il_modello_ha_cercato(apri_strumenti, imp):
    modello = ModelloFinto(strumento(chiamata("cerca_normativa", query="obblighi formazione")), finale("Fatto."))
    r = esegui_sync(chat("Quali obblighi ha il datore di lavoro?"), modello, apri_strumenti, imp)
    assert [s["nome"] for s in r["strumenti"]] == ["cerca_normativa"] and len(modello.ricevuti) == 2


def test_parole_della_normativa():
    from agent.grafo import domanda_di_normativa
    for si in ["Quali obblighi ha il datore di lavoro sulla formazione dei lavoratori?",
               "Cosa prevede l'accordo Stato-Regioni del 2025?", "Cosa dice l'art. 37?", "Che sanzioni ci sono?",
               DOMANDA_BIANCHI]:
        assert domanda_di_normativa(si), si
    for no in ["Il signor Rossi ha il corso antincendio?", "La formazione di Anna Verdi è ancora valida?", "Paolo",
               "Mi dai la ricetta della carbonara?"]:
        assert not domanda_di_normativa(no), no


def test_atto_esterno_risposta_del_codice_senza_modello(apri_strumenti, imp):
    """Caso 4: nessun testo del decreto attribuito all'accordo; il modello non viene chiamato."""
    from agent.domande import FRASE_ATTO_ESTERNO
    domanda = "Cosa prevede l'accordo Stato-Regioni del 2025 sulla durata dei corsi di formazione?"
    modello = ModelloFinto()
    r = esegui_sync(chat(domanda), modello, apri_strumenti, imp)
    assert modello.ricevuti == [] and r["errore"] is None
    assert [s["nome"] for s in r["strumenti"]] == ["cerca_normativa"]
    assert r["strumenti"][0]["argomenti"] == {"query": domanda, "k": 3}
    assert r["risposta"].startswith(FRASE_ATTO_ESTERNO) and r["risposta"].endswith(AVVERTENZA)
    assert "accordo stato-regioni del 2025 prevede" not in r["risposta"].lower()
    sezioni = [f["sezione"] for f in r["fonti"]]
    assert all(f"**{x}**" in r["risposta"] for x in sezioni)
    if sezioni:
        assert "testo del decreto, non dell'atto richiesto" in r["risposta"]


def test_atto_esterno_senza_risultati(apri_strumenti, imp, monkeypatch):
    from agent.domande import FRASE_ATTO_ESTERNO
    monkeypatch.setenv("RETRIEVAL_SOGLIA_PUNTEGGIO", "0.99")
    r = esegui_sync(chat("Cosa dice la legge n. 123/2007?"), ModelloFinto(), apri_strumenti, imp)
    assert r["risposta"].startswith(FRASE_ATTO_ESTERNO) and r["fonti"] == []


def test_nome_ambiguo_elenco_dei_candidati_e_scadenze_vuote_bloccate(apri_strumenti, imp):
    """Caso 6.1 reale: dopo NOME_AMBIGUO il modello chiamava calcola_scadenza a vuoto e non nominava i candidati."""
    vuote = [chiamata("calcola_scadenza", data_corso="", validita_anni=3), chiamata("calcola_scadenza")]
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Rossi")), strumento(*vuote),
                           strumento(chiamata("registro_formazione", dipendente="Rossi")),
                           finale("Il nome è ambiguo: puoi specificare?"))
    r = esegui_sync(chat("Il signor Rossi ha il corso antincendio?"), modello, apri_strumenti, imp)
    assert [s["nome"] for s in r["strumenti"]] == ["registro_formazione", "registro_formazione"]
    bloccate = [json.loads(m["content"]) for m in modello.ricevuti[2] if m["role"] == "tool"][-2:]
    assert all(b["errore"]["codice"] == "ARGOMENTI_NON_VALIDI" for b in bloccate)
    testo = r["risposta"]
    assert "Luca Rossi (D002" in testo and "Paolo Rossi (D003" in testo
    assert testo.count("Luca Rossi") == 1                       # stesso NOME_AMBIGUO ripetuto: un solo elenco
    assert testo.index("Paolo Rossi") < testo.index(AVVERTENZA)


def test_nessun_elenco_candidati_se_il_dipendente_e_stato_trovato(apri_strumenti, imp):
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Rossi")),
                           strumento(chiamata("registro_formazione", dipendente="Paolo Rossi")), finale("Paolo ok."))
    r = esegui_sync(chat("Rossi antincendio?", "Quale Rossi?", "Paolo"), modello, apri_strumenti, imp)
    assert "più dipendenti" not in r["risposta"] and "Paolo Rossi (D003)" in r["risposta"]


def test_calcola_scadenza_con_argomenti_validi_non_bloccata(apri_strumenti, imp):
    modello = ModelloFinto(strumento(chiamata("calcola_scadenza", data_corso="2021-03-15", validita_anni=5)), finale("ok"))
    r = esegui_sync(chat("Scadenza di un corso del 2021-03-15 di 5 anni?"), modello, apri_strumenti, imp)
    assert [s["esito"] for s in r["strumenti"]] == ["ok"]



# --- (a) query = domanda dell'utente, (b) nomi dell'utente, caso 6.2 ---------------------------------------

def _messaggi_tool(modello: ModelloFinto, chiamata_n: int) -> list[dict]:
    return [json.loads(m["content"]) for m in modello.ricevuti[chiamata_n] if m["role"] == "tool"]


def test_query_e_la_domanda_dell_utente_e_i_filtri_restano(apri_strumenti, imp):
    domanda = "Quali obblighi di formazione sono previsti per i lavoratori che usano i carrelli elevatori?"
    modello = ModelloFinto(strumento(chiamata("cerca_normativa", query="carrelli elevatori", titolo="III", k=2)),
                           finale("Ecco."))
    r = esegui_sync(chat(domanda), modello, apri_strumenti, imp)
    assert r["strumenti"][0]["argomenti"] == {"query": domanda, "titolo": "III", "k": 2}


def test_query_con_la_domanda_precedente_se_l_ultima_e_corta(apri_strumenti, imp):
    modello = ModelloFinto(strumento(chiamata("cerca_normativa", query="dirigente", allegato="VI")), finale("Ecco."))
    r = esegui_sync(chat("Quali obblighi di formazione ha il preposto?", "Ecco gli obblighi.", "E il dirigente?"),
                    modello, apri_strumenti, imp)
    assert r["strumenti"][0]["argomenti"] == {
        "query": "Quali obblighi di formazione ha il preposto? E il dirigente?", "allegato": "VI"}


def test_registro_bloccato_con_un_nome_inventato(apri_strumenti, imp):
    """Prova del 13/12: per una domanda sui carrelli il modello ha cercato nel registro "Doe John"."""
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Doe John")),
                           finale("Di quale dipendente parli?"))
    r = esegui_sync(chat("Chi usa i carrelli elevatori deve avere un corso?"), modello, apri_strumenti, imp)
    assert r["strumenti"] == [] and r["errore"] is None
    (bloccata,) = _messaggi_tool(modello, 1)
    assert bloccata["errore"]["codice"] == "DIPENDENTE_NON_INDICATO"
    assert "chiedi all'utente di quale dipendente parla" in bloccata["errore"]["messaggio"]


@pytest.mark.parametrize("conversazione,dipendente", [
    (("Il signor Rossi ha il corso antincendio?", "Quale Rossi?", "Paolo"), "Paolo Rossi"),   # in messaggi diversi
    (("Com'è messo d007 con la formazione?",), "D007"),                                        # ID, minuscole
    (("La formazione di ANNA VERDI è valida?",), "Verdi, Anna"),
    (("Il dipendente Bianchi è in regola?",), "signor Bianchi"),                               # parola di cortesia
])
def test_registro_con_un_nome_scritto_dall_utente(apri_strumenti, imp, conversazione, dipendente):
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente=dipendente)), finale("Ecco."))
    r = esegui_sync(chat(*conversazione), modello, apri_strumenti, imp)
    assert r["strumenti"][0]["nome"] == "registro_formazione" and r["strumenti"][0]["argomenti"]["dipendente"] == dipendente


def test_caso_6_2_niente_ricerca_su_una_domanda_di_registro(apri_strumenti, imp):
    """Caso 6.2 del 13/12: dopo "Paolo" il modello cercava anche "addetto antincendio" nella normativa."""
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Paolo Rossi"),
                                     chiamata("cerca_normativa", query="addetto antincendio", k=3)),
                           finale("Paolo Rossi ha l'antincendio valido."))
    r = esegui_sync(chat("Il signor Rossi ha il corso antincendio?", "Quale Rossi intendi?", "Paolo"),
                    modello, apri_strumenti, imp)
    assert "cerca_normativa" not in [s["nome"] for s in r["strumenti"]]
    assert r["strumenti"][0]["nome"] == "registro_formazione"
    bloccata = _messaggi_tool(modello, 1)[-1]
    assert bloccata["errore"]["codice"] == "RICERCA_NON_NECESSARIA"
    assert "Paolo Rossi (D003)" in r["risposta"]


def test_ricerca_permessa_se_la_domanda_sul_dipendente_parla_di_norma(apri_strumenti, imp):
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Bianchi"),
                                     chiamata("cerca_normativa", query="carrello")), finale("Ecco."))
    r = esegui_sync(chat(DOMANDA_BIANCHI), modello, apri_strumenti, imp)
    assert "cerca_normativa" in [s["nome"] for s in r["strumenti"]]


def test_domanda_combinata_parte_normativa_e_k5_solo_con_un_dipendente(apri_strumenti, imp):
    domanda = ("Anna Verdi deve usare l'imbracatura anticaduta: quali obblighi di formazione e addestramento "
               "prevede la norma per questi DPI?")
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Anna Verdi"),
                                     chiamata("cerca_normativa", query="DPI anticaduta", k=3)), finale("Ecco."))
    r = esegui_sync(chat(domanda), modello, apri_strumenti, imp)
    ricerca = next(s for s in r["strumenti"] if s["nome"] == "cerca_normativa")
    assert ricerca["argomenti"] == {
        "query": "quali obblighi di formazione e addestramento prevede la norma per questi DPI?", "k": 5}
    # Stessa domanda senza registro: query intera, k del modello.
    modello = ModelloFinto(strumento(chiamata("cerca_normativa", query="DPI anticaduta", k=3)), finale("Ecco."))
    r = esegui_sync(chat(domanda), modello, apri_strumenti, imp)
    assert r["strumenti"][0]["argomenti"] == {"query": domanda, "k": 3}



# --- Codici e strumenti scritti senza chiamata (prova del 14/12) --------------------------------------

def test_chi_e_anna_verdi_senza_registro_nuovo_giro(apri_strumenti, imp):
    """Il 7B rispondeva "DIPENDENTE_INESISTENTE" senza chiamare registro_formazione: si chiede un nuovo giro."""
    from agent import prompt
    modello = ModelloFinto(finale("DIPENDENTE_INESISTENTE. Non trovo informazioni su Anna Verdi nel registro."),
                           strumento(chiamata("registro_formazione", dipendente="Anna Verdi")),
                           finale("Anna Verdi è addetta al montaggio."))
    r = esegui_sync(chat("Chi è Anna Verdi?"), modello, apri_strumenti, imp)
    assert r["errore"] is None
    assert r["strumenti"][0]["nome"] == "registro_formazione"
    assert r["strumenti"][0]["argomenti"] == {"dipendente": "Anna Verdi"}
    assert modello.ricevuti[1][-1] == {"role": "user", "content": prompt.CORREZIONE_REGISTRO_NON_CONSULTATO}
    assert "Anna Verdi (D004)" in r["risposta"] and "DIPENDENTE_INESISTENTE" not in r["risposta"]


def test_strumento_scritto_nel_testo_nuovo_giro(apri_strumenti, imp):
    """«Anna Verdi è in regola?»: il 7B scriveva la chiamata nel testo invece di farla."""
    from agent import prompt
    modello = ModelloFinto(finale('Chiama registro_formazione per ottenere i corsi (dipendente: "Anna Verdi").'),
                           strumento(chiamata("registro_formazione", dipendente="Anna Verdi")),
                           finale("Anna Verdi ha la formazione specifica scaduta."))
    r = esegui_sync(chat("Anna Verdi è in regola?"), modello, apri_strumenti, imp)
    assert modello.ricevuti[1][-1]["content"] == prompt.CORREZIONE_REGISTRO_NON_CONSULTATO
    assert [s["nome"] for s in r["strumenti"]][0] == "registro_formazione"
    assert "registro_formazione" not in r["risposta"] and "Anna Verdi (D004)" in r["risposta"]


def test_due_risposte_senza_registro_danno_la_risposta_fissa(apri_strumenti, imp):
    from agent import prompt
    modello = ModelloFinto(finale("DIPENDENTE_INESISTENTE. Verdi non figura nel registro."),
                           finale("Verdi non è nel registro (DIPENDENTE_INESISTENTE)."))
    r = esegui_sync(chat("Chi è Verdi?"), modello, apri_strumenti, imp)
    assert r["errore"] is None and r["strumenti"] == [] and r["fonti"] == []
    assert r["risposta"].startswith(prompt.RISPOSTA_REGISTRO_NON_CONSULTATO)
    assert "DIPENDENTE_INESISTENTE" not in r["risposta"] and AVVERTENZA in r["risposta"]
    assert len(modello.ricevuti) == 2                          # un solo nuovo giro


def test_codice_ricevuto_davvero_dallo_strumento_non_si_corregge(apri_strumenti, imp):
    """Neri non è nel registro: lo strumento restituisce DIPENDENTE_INESISTENTE e il modello può riportarlo."""
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Neri")),
                           finale("Neri non è presente nel registro (DIPENDENTE_INESISTENTE)."))
    r = esegui_sync(chat("Il dipendente Neri è in regola con la formazione?"), modello, apri_strumenti, imp)
    assert len(modello.ricevuti) == 2
    assert r["strumenti"][0]["esito"] == "errore"
    assert r["risposta"].startswith("Neri non è presente nel registro")


def test_fuori_ambito_e_atto_esterno_senza_nuovo_giro(apri_strumenti, imp):
    from agent.domande import FRASE_ATTO_ESTERNO
    modello = ModelloFinto(finale("Mi dispiace, non mi occupo di ricette: rispondo su sicurezza sul lavoro."))
    r = esegui_sync(chat("Mi dai la ricetta della carbonara?"), modello, apri_strumenti, imp)
    assert len(modello.ricevuti) == 1 and r["risposta"].startswith("Mi dispiace")
    modello = ModelloFinto()                                   # caso 4: risposta costruita dal codice
    r = esegui_sync(chat("Cosa prevede l'accordo Stato-Regioni del 2025 sulla durata dei corsi di formazione?"),
                    modello, apri_strumenti, imp)
    assert modello.ricevuti == [] and r["risposta"].startswith(FRASE_ATTO_ESTERNO)



# --- calcola_scadenza con date inventate (caso 6.2 del 14/12) ------------------------------------------

def test_caso_6_2_data_inventata_bloccata(apri_strumenti, imp):
    """Dopo «Paolo» il modello chiamava calcola_scadenza con una data inventata invece del registro."""
    modello = ModelloFinto(strumento(chiamata("calcola_scadenza", data_corso="2023-11-15", validita_anni=3)),
                           strumento(chiamata("registro_formazione", dipendente="Paolo Rossi")),
                           finale("Paolo Rossi ha il corso antincendio valido."))
    r = esegui_sync(chat("Il signor Rossi ha il corso antincendio?", "Quale Rossi intendi?", "Paolo"),
                    modello, apri_strumenti, imp)
    (bloccata,) = _messaggi_tool(modello, 1)
    assert bloccata["errore"]["codice"] == "DATA_CORSO_NON_INDICATA"
    assert "registro_formazione" in bloccata["errore"]["messaggio"]
    assert [s["argomenti"] for s in r["strumenti"] if s["nome"] == "calcola_scadenza"] != [] \
        and all(s["argomenti"].get("data_corso") != "2023-11-15" for s in r["strumenti"])
    assert r["strumenti"][0]["nome"] == "registro_formazione"
    assert "Paolo Rossi (D003)" in r["risposta"]
    # Il corso antincendio vero di D003 (registro alla data di riferimento dei test) è valido.
    tabella = r["risposta"].split("Paolo Rossi (D003)")[1]
    riga = next(x for x in tabella.splitlines() if "Addetto antincendio" in x)
    assert "✅" in riga


@pytest.mark.parametrize("domanda", [
    "Un corso fatto il 2024-03-01 con validità 5 anni quando scade?",
    "Un corso fatto il 01/03/2024 con validità 5 anni quando scade?",
    "Un corso fatto il 1 marzo 2024 con validità 5 anni quando scade?",
])
def test_data_scritta_dall_utente_non_bloccata(apri_strumenti, imp, domanda):
    modello = ModelloFinto(strumento(chiamata("calcola_scadenza", data_corso="2024-03-01", validita_anni=5)),
                           finale("Scade il 2029-03-01."))
    r = esegui_sync(chat(domanda), modello, apri_strumenti, imp)
    assert [(s["nome"], s["esito"]) for s in r["strumenti"]] == [("calcola_scadenza", "ok")]


def test_chiamate_del_codice_a_calcola_scadenza_non_bloccate(apri_strumenti, imp):
    """Le scadenze dei corsi del registro le calcola il codice (aggiungi_scadenze) con date che l'utente non ha
    scritto: quelle chiamate non passano dal blocco e compaiono tra gli strumenti con esito ok."""
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Anna Verdi")),
                           finale("Anna Verdi ha la specifica scaduta."))
    r = esegui_sync(chat("La formazione di Anna Verdi è ancora valida?"), modello, apri_strumenti, imp)
    assert [s["nome"] for s in r["strumenti"]] == ["registro_formazione", "calcola_scadenza", "calcola_scadenza"]
    assert all(s["esito"] == "ok" for s in r["strumenti"])
    assert all("errore" not in m for m in _messaggi_tool(modello, 1))   # nessuna chiamata bloccata



# --- Caso 6 del 14/12: elenco del codice, chiarimento risolto dal codice, chiamate bloccate ------------

def _elenco_rossi() -> str:
    from agent.strumenti import elenco_candidati
    return "Il nome è ambiguo.\n\n" + elenco_candidati([{"richiesta": "Rossi", "candidati": [
        {"id": "D002", "nome": "Luca", "cognome": "Rossi", "mansione": "Manutentore"},
        {"id": "D003", "nome": "Paolo", "cognome": "Rossi", "mansione": "Saldatore"}]}])


def test_nome_ambiguo_resta_solo_l_elenco_del_codice(apri_strumenti, imp):
    """(1) Caso 6.1: il 7B scriveva corsi e date inventati per Luca Rossi prima dell'elenco."""
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Rossi")),
                           finale("Luca Rossi ha completato l'antincendio il 2023-11-15; Paolo Rossi no."))
    r = esegui_sync(chat("Il signor Rossi ha il corso antincendio?"), modello, apri_strumenti, imp)
    assert "2023-11-15" not in r["risposta"] and "completato" not in r["risposta"]
    assert r["risposta"].startswith('**Nel registro ci sono più dipendenti per "Rossi"**')
    assert "Luca Rossi (D002, Manutentore)" in r["risposta"] and "Paolo Rossi (D003, Saldatore)" in r["risposta"]
    assert AVVERTENZA in r["risposta"] and r["fonti"] == []


def test_dipendente_inesistente_il_testo_del_modello_resta(apri_strumenti, imp):
    """(1) non scatta: Neri non è ambiguo, è assente."""
    modello = ModelloFinto(strumento(chiamata("registro_formazione", dipendente="Neri")),
                           finale("Neri non è presente nel registro."))
    r = esegui_sync(chat("Il dipendente Neri è in regola con la formazione?"), modello, apri_strumenti, imp)
    assert r["risposta"].startswith("Neri non è presente nel registro.") and "più dipendenti" not in r["risposta"]


@pytest.mark.parametrize("risposta", ["Paolo", "D003", "d003", "Paolo Rossi", "il signor Paolo"])
def test_chiarimento_risolto_dal_codice(apri_strumenti, imp, risposta):
    """(2) Caso 6.2: la risposta sceglie un solo candidato dell'elenco del codice: registro chiamato dal codice."""
    modello = ModelloFinto(finale("Paolo Rossi ha l'antincendio valido fino al 2028."))
    r = esegui_sync(chat("Il signor Rossi ha il corso antincendio?", _elenco_rossi(), risposta),
                    modello, apri_strumenti, imp)
    assert r["strumenti"][0]["nome"] == "registro_formazione"
    assert r["strumenti"][0]["argomenti"] == {"dipendente": "Paolo Rossi"}
    assert r["strumenti"][0]["esito"] == "ok"
    assert len(modello.ricevuti) == 1                          # il modello risponde sui dati, una sola chiamata
    assert any(m["role"] == "tool" for m in modello.ricevuti[0])
    assert "Paolo Rossi (D003)" in r["risposta"]


@pytest.mark.parametrize("conversazione", [
    ("Il signor Rossi ha il corso antincendio?", None, "Rossi"),                 # entrambi i candidati
    ("Il signor Rossi ha il corso antincendio?", None, "il secondo"),            # nessuna parola del nome
    ("Il signor Rossi ha il corso antincendio?", None, "Paolo ha anche la PLE?"),  # domanda nuova
    ("Il signor Rossi ha il corso antincendio?", "Quale Rossi intendi? Luca o Paolo?", "Paolo"),  # testo libero
    ("Il signor Rossi ha il corso antincendio?",),                               # «Rossi» senza chiarimento
])
def test_chiarimento_non_scatta(apri_strumenti, imp, conversazione):
    """(2) non scatta: il primo a rispondere è il modello, come nel flusso normale."""
    messaggi = [c if c is not None else _elenco_rossi() for c in conversazione]
    modello = ModelloFinto(finale("Di quale dipendente parli?"))
    r = esegui_sync(chat(*messaggi), modello, apri_strumenti, imp)
    assert r["strumenti"] == [] and len(modello.ricevuti) == 1
    assert not any(m["role"] == "tool" for m in modello.ricevuti[0])


def test_domanda_con_data_scritta_dall_utente_flusso_normale(apri_strumenti, imp):
    """Nessuna delle tre regole scatta: data scritta dall'utente, calcola_scadenza eseguita, strumento nominato."""
    modello = ModelloFinto(strumento(chiamata("calcola_scadenza", data_corso="2024-03-01", validita_anni=5)),
                           finale("Scade il 2029-03-01 (calcolata con calcola_scadenza)."))
    r = esegui_sync(chat("Un corso fatto il 2024-03-01 con validità 5 anni quando scade?"), modello,
                    apri_strumenti, imp)
    assert [(s["nome"], s["esito"]) for s in r["strumenti"]] == [("calcola_scadenza", "ok")]
    assert len(modello.ricevuti) == 2 and r["risposta"].startswith("Scade il 2029-03-01")


def test_chiamata_bloccata_non_conta_come_chiamata(apri_strumenti, imp):
    """(3) Caso 6.2, esecuzione 1: calcola_scadenza bloccata (data inventata) e risposta che la nomina con la data
    inventata. Prima passava perché la chiamata bloccata contava come fatta; ora nuovo giro e poi risposta fissa."""
    from agent import prompt
    modello = ModelloFinto(strumento(chiamata("calcola_scadenza", data_corso="2023-11-15", validita_anni=3)),
                           finale("Scade il 2026-11-15 (calcolata con calcola_scadenza)."),
                           finale("Scadenza 2026-11-15, calcolata con calcola_scadenza."))
    r = esegui_sync(chat("Il signor Rossi ha il corso antincendio?", "Quale Rossi intendi?", "Paolo"),
                    modello, apri_strumenti, imp)
    assert r["strumenti"] == [] and len(modello.ricevuti) == 3
    assert "calcola_scadenza" in modello.ricevuti[2][-1]["content"]           # richiesta del nuovo giro
    assert r["risposta"].startswith(prompt.RISPOSTA_STRUMENTI_NON_CHIAMATI)
    assert "2026-11-15" not in r["risposta"]

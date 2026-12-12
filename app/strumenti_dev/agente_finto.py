"""Agente finto per provare l'interfaccia senza il servizio `agent` (contratto: docs/contratti.md §3).

Solo per le prove in locale: non è un servizio Docker e non entra nell'immagine dell'app.
La risposta si sceglie con parole chiave nell'ultimo messaggio dell'utente (vedi SCENARI):
vince il primo scenario che ha una parola (intera) presente nel messaggio. Le domande da provare sono in
domande_di_prova.md, nella stessa cartella.

Avvio (dalla radice della repo):
    .\\.venv\\Scripts\\python.exe -m uvicorn agente_finto:app --app-dir app/strumenti_dev --port 8002
"""
import os
import re
import time

from fastapi import FastAPI
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel

app = FastAPI(title="Agente finto")

AVVERTENZA = "\n\n> Le risposte non sostituiscono la consulenza di un professionista della sicurezza."


class Messaggio(BaseModel):
    ruolo: str
    contenuto: str


class RichiestaChat(BaseModel):
    conversazione_id: str
    messaggi: list[Messaggio]


# --- Piccoli costruttori, per scrivere gli scenari in poco spazio -------------------------------

def fonte(articolo: int, comma: int | None = None) -> dict:
    sezione = f"art. {articolo}" + (f", comma {comma}" if comma else "")
    url = f"https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2008-04-09;81~art{articolo}"
    return {"documento": "D.Lgs. 81/2008", "sezione": sezione, "url": url}


def fonte_allegato(allegato: str, punto: str | None = None) -> dict:
    # Per gli allegati il contratto ammette url null: il front-end mostra la fonte senza link.
    sezione = f"Allegato {allegato}" + (f", punto {punto}" if punto else "")
    return {"documento": "D.Lgs. 81/2008", "sezione": sezione, "url": None}


def strumento(nome: str, argomenti: dict, esito: str = "ok", durata_ms: int = 15) -> dict:
    return {"nome": nome, "argomenti": argomenti, "esito": esito, "durata_ms": durata_ms}


def risposta(testo: str, fonti: list | None = None, strumenti: list | None = None) -> dict:
    return {"risposta": testo, "fonti": fonti or [], "strumenti": strumenti or [], "errore": None}


def errore(codice: str, messaggio: str) -> dict:
    return {"risposta": None, "fonti": [], "strumenti": [], "errore": {"codice": codice, "messaggio": messaggio}}


# --- Scenari: l'ordine conta (prima i casi tecnici, poi quelli di dominio) ----------------------
# "speciale" indica i casi che non restituiscono un JSON normale (vedi chat()).

SCENARI: list[dict] = [
    # Casi tecnici
    {"nome": "errore_modello", "parole": ["errore modello"],
     "risposta": errore("MODELLO_NON_DISPONIBILE", "LM Studio non risponde (agente finto).")},
    {"nome": "errore_mcp", "parole": ["errore mcp"],
     "risposta": errore("MCP_NON_DISPONIBILE", "Server MCP non raggiungibile (agente finto).")},
    {"nome": "iterazioni", "parole": ["iterazioni"],
     "risposta": errore("ITERAZIONI_ESAURITE", "Raggiunto il numero massimo di iterazioni (agente finto).")},
    {"nome": "errore_interno", "parole": ["errore interno"],
     "risposta": errore("ERRORE_INTERNO", "Errore imprevisto (agente finto).")},
    {"nome": "tempo_esaurito", "parole": ["tempo esaurito"],
     "risposta": errore("TEMPO_ESAURITO", "Superato il tempo massimo della richiesta (agente finto).")},
    {"nome": "lento", "parole": ["lento"], "speciale": "lento"},
    {"nome": "json_rotto", "parole": ["json rotto"], "speciale": "json_rotto"},
    {"nome": "http_500", "parole": ["http 500"], "speciale": "http_500"},
    {"nome": "html", "parole": ["html"],
     "risposta": risposta("Prova di sicurezza: <script>alert(1)</script> <img src=x onerror=alert(2)> "
                          "**il grassetto invece deve vedersi**.")},
    {"nome": "risposta_lunga", "parole": ["risposta lunga"],
     "risposta": risposta(
         "## Obblighi principali\n\n"
         + "\n\n".join(f"### {i}. Punto di prova\n\n" + "Testo di riempimento per provare lo scorrimento "
                       "della conversazione e la lettura di risposte lunghe. " * 3 for i in range(1, 9))
         + AVVERTENZA,
         [fonte(15, 1), fonte(17, 1), fonte(18, 1), fonte(28, 2), fonte_allegato("VIII", "3")],
         [strumento("cerca_normativa", {"query": "obblighi datore di lavoro", "k": 5}, durata_ms=320),
          strumento("cerca_normativa", {"query": "misure generali di tutela", "titolo": "I", "k": 5}, durata_ms=290),
          strumento("registro_formazione", {"dipendente": "Bianchi"}, durata_ms=11),
          strumento("calcola_scadenza", {"data_corso": "2022-03-12", "validita_anni": 5}, durata_ms=2)])},

    # Tipologie del rapporto di valutazione (§6.2)
    {"nome": "fuori_ambito", "parole": ["ricetta", "calcio", "meteo", "barzelletta"],
     "risposta": risposta(
         "Mi dispiace, posso rispondere solo su **salute e sicurezza sul lavoro** (D.Lgs. 81/2008) "
         "e sulla formazione dei dipendenti presenti nel registro. Questa richiesta è fuori dal mio ambito.")},
    {"nome": "ambigua", "parole": ["rossi"],
     "risposta": risposta(
         "Nel registro ci sono **due dipendenti** con cognome Rossi:\n\n"
         "- Paolo Rossi (saldatore, D003)\n- Luca Rossi (manutentore, D002)\n\n"
         "A quale ti riferisci?",
         strumenti=[strumento("registro_formazione", {"dipendente": "Rossi"}, esito="errore", durata_ms=9)])},
    {"nome": "errore_strumento", "parole": ["neri"],
     "risposta": risposta(
         "Non ho trovato nessun dipendente **Neri** nel registro della formazione, quindi non posso dire "
         "nulla sui suoi corsi. Controlla il nome o indicami nome e cognome." + AVVERTENZA,
         strumenti=[strumento("registro_formazione", {"dipendente": "Neri"}, esito="errore", durata_ms=8)])},
    {"nome": "assenza_evidenze", "parole": ["accordo stato-regioni", "ore di formazione", "vuoto"],
     "risposta": risposta(
         "Nei documenti a mia disposizione **non ho trovato** l'informazione richiesta. Il D.Lgs. 81/2008 "
         "rimanda per la durata e i contenuti dei corsi agli accordi Stato-Regioni, che non fanno parte del "
         "corpus indicizzato." + AVVERTENZA,
         strumenti=[strumento("cerca_normativa", {"query": "durata ore formazione", "k": 5},
                              esito="vuoto", durata_ms=280)])},
    {"nome": "combinato", "parole": ["bianchi", "carrello"],
     "risposta": risposta(
         "**Sì, ma solo con la formazione specifica in corso di validità.**\n\n"
         "- Il datore di lavoro assicura una formazione sufficiente e adeguata (art. 37, comma 1).\n"
         "- Per le attrezzature che richiedono conoscenze particolari serve un'abilitazione (art. 73, comma 4).\n\n"
         "| Dipendente | Corso | Svolto il | Validità | Stato |\n|---|---|---|---|---|\n"
         "| Bianchi | Carrello elevatore | 12/03/2022 | 5 anni | **in scadenza** (101 giorni) |"
         + AVVERTENZA,
         [fonte(37, 1), fonte(73, 4)],
         [strumento("registro_formazione", {"dipendente": "Bianchi"}, durata_ms=12),
          strumento("calcola_scadenza", {"data_corso": "2022-03-12", "validita_anni": 5}, durata_ms=2),
          strumento("cerca_normativa", {"query": "formazione carrello elevatore", "k": 5}, durata_ms=340)])},
    {"nome": "dati", "parole": ["verdi", "corsi di", "registro"],
     "risposta": risposta(
         "Ecco la situazione formativa di **Anna Verdi** (reparto produzione):\n\n"
         "| Corso | Svolto il | Validità | Stato |\n|---|---|---|---|\n"
         "| Formazione generale | 10/01/2020 | — | valido |\n"
         "| Rischio specifico alto | 15/02/2020 | 5 anni | **scaduto** da 289 giorni |\n"
         "| Primo soccorso | 20/11/2024 | 3 anni | valido (719 giorni) |" + AVVERTENZA,
         strumenti=[strumento("registro_formazione", {"dipendente": "Verdi"}, durata_ms=10),
                    strumento("calcola_scadenza", {"data_corso": "2020-02-15", "validita_anni": 5}, durata_ms=2),
                    strumento("calcola_scadenza", {"data_corso": "2024-11-20", "validita_anni": 3}, durata_ms=2)])},
    {"nome": "documenti", "parole": ["valutazione dei rischi", "dpi", "rspp", "datore di lavoro"],
     "risposta": risposta(
         "Secondo il D.Lgs. 81/2008:\n\n"
         "1. la **valutazione di tutti i rischi** e l'elaborazione del documento (DVR) sono obblighi del datore di "
         "lavoro **non delegabili** (art. 17, comma 1);\n"
         "2. il documento deve indicare, tra l'altro, le misure di prevenzione e i DPI adottati (art. 28, comma 2);\n"
         "3. lo schema per l'individuazione e l'uso dei DPI è nell'Allegato VIII."
         + AVVERTENZA,
         [fonte(17, 1), fonte(28, 2), fonte_allegato("VIII", "3")],
         [strumento("cerca_normativa", {"query": "obblighi non delegabili valutazione rischi", "k": 5},
                    durata_ms=310)])},
]


def scegli_scenario(testo: str) -> dict | None:
    """Primo scenario con una parola chiave presente nel testo (senza distinguere maiuscole).

    Si cercano parole intere (\\b = confine di parola): altrimenti "prossimi" conterrebbe "rossi".
    """
    testo = testo.lower()
    for scenario in SCENARI:
        if any(re.search(rf"\b{re.escape(parola)}\b", testo) for parola in scenario["parole"]):
            return scenario
    return None


@app.get("/health")
def health() -> dict:
    return {"stato": "ok"}


@app.post("/chat")
def chat(richiesta: RichiestaChat):
    scenario = scegli_scenario(richiesta.messaggi[-1].contenuto)

    if scenario is None:
        # Nessuna parola chiave: il conteggio serve a verificare che arrivi solo la conversazione aperta.
        return risposta(f"Risposta generica dell'agente finto: ho ricevuto "
                        f"{len(richiesta.messaggi)} messaggi di questa conversazione.")

    speciale = scenario.get("speciale")
    if speciale == "lento":
        # Un secondo in più del timeout dell'app, così è l'app a rinunciare per prima.
        time.sleep(float(os.getenv("AGENT_TIMEOUT_SECONDI", "180")) + 1)
        return risposta("Risposta arrivata troppo tardi.")
    if speciale == "json_rotto":
        return PlainTextResponse("questo non è JSON")
    if speciale == "http_500":
        return JSONResponse(status_code=500, content={"detail": "errore non gestito (agente finto)"})
    return scenario["risposta"]

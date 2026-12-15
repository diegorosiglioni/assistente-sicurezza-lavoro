// Interfaccia chat: parla solo con il back-end, sotto /api (stesso server che serve questa pagina).

let idAperta = null; // id della conversazione mostrata a destra

const elenco = document.getElementById("elenco");
const titolo = document.getElementById("titolo");
const messaggi = document.getElementById("messaggi");
const attesa = document.getElementById("attesa");
const avviso = document.getElementById("avviso");
const modulo = document.getElementById("modulo");
const testo = document.getElementById("testo");
const invia = document.getElementById("invia");

// Unico punto che chiama il back-end. In caso di problemi lancia un Error leggibile.
async function api(metodo, percorso, corpo) {
  const opzioni = { method: metodo, headers: {} };
  if (corpo !== undefined) {
    opzioni.headers["Content-Type"] = "application/json";
    opzioni.body = JSON.stringify(corpo);
  }
  let risposta;
  try {
    risposta = await fetch("/api" + percorso, opzioni);
  } catch (e) {
    throw new Error("Il server non è raggiungibile, riprova più tardi.");
  }
  if (!risposta.ok) {
    throw new Error("Errore del server (" + risposta.status + "), riprova più tardi.");
  }
  if (risposta.status === 204) return null;
  return risposta.json();
}

function formattaData(iso) {
  return new Date(iso).toLocaleString("it-IT");
}

async function caricaElenco() {
  const conversazioni = await api("GET", "/conversazioni");
  elenco.innerHTML = "";
  for (const c of conversazioni) {
    const li = document.createElement("li");
    if (c.id === idAperta) li.classList.add("selezionata");

    const descrizione = document.createElement("div");
    descrizione.className = "testo";
    const nome = document.createElement("div");
    nome.className = "nome";
    nome.textContent = c.titolo;
    const data = document.createElement("div");
    data.className = "data";
    data.textContent = formattaData(c.aggiornata_il);
    descrizione.append(nome, data);

    const rinomina = document.createElement("button");
    rinomina.className = "azione";
    rinomina.type = "button";
    rinomina.title = "Rinomina conversazione";
    rinomina.textContent = "✎";
    rinomina.addEventListener("click", (evento) => {
      evento.stopPropagation(); // come per l'eliminazione: non aprire la conversazione
      eseguiConAvviso(() => rinominaConversazione(c.id, c.titolo));
    });

    const elimina = document.createElement("button");
    elimina.className = "azione";
    elimina.type = "button";
    elimina.title = "Elimina conversazione";
    elimina.textContent = "×";
    elimina.addEventListener("click", (evento) => {
      evento.stopPropagation(); // non aprire la conversazione che si sta eliminando
      eseguiConAvviso(() => eliminaConversazione(c.id));
    });

    li.append(descrizione, rinomina, elimina);
    li.addEventListener("click", () => eseguiConAvviso(() => apriConversazione(c.id)));
    elenco.append(li);
  }
  return conversazioni;
}

async function apriConversazione(id) {
  const conversazione = await api("GET", "/conversazioni/" + id);
  idAperta = id;
  titolo.textContent = conversazione.titolo;
  messaggi.innerHTML = "";
  for (const m of conversazione.messaggi) mostraMessaggio(m);
  impostaAttesa(false);
  await caricaElenco();
  testo.focus();
}

async function nuovaConversazione() {
  const nuova = await api("POST", "/conversazioni");
  await apriConversazione(nuova.id);
}

async function rinominaConversazione(id, titoloAttuale) {
  const nuovo = prompt("Nuovo nome della conversazione:", titoloAttuale);
  if (nuovo === null) return; // annullato
  const pulito = nuovo.trim().slice(0, 100); // stesse regole del back-end
  if (!pulito || pulito === titoloAttuale) return;
  await api("PATCH", "/conversazioni/" + id, { titolo: pulito });
  if (id === idAperta) titolo.textContent = pulito;
  await caricaElenco();
}

async function eliminaConversazione(id) {
  if (!confirm("Eliminare la conversazione e tutti i suoi messaggi?")) return;
  await api("DELETE", "/conversazioni/" + id);
  if (id === idAperta) chiudiConversazione();
  await caricaElenco();
}

function chiudiConversazione() {
  idAperta = null;
  titolo.textContent = "Crea o seleziona una conversazione";
  messaggi.innerHTML = "";
  impostaAttesa(false);
}

async function inviaMessaggio() {
  const contenuto = testo.value.trim();
  if (!contenuto || idAperta === null) return;

  nascondiAvviso();
  impostaAttesa(true);
  testo.value = "";
  // Il messaggio dell'utente compare subito, senza aspettare l'agente.
  const segnaposto = mostraMessaggio({ ruolo: "user", contenuto: contenuto });
  try {
    const esito = await api("POST", "/conversazioni/" + idAperta + "/messaggi", { testo: contenuto });
    mostraMessaggio(esito.risposta);
    // Il titolo (primo messaggio) e l'ordine dell'elenco possono essere cambiati.
    const conversazioni = await caricaElenco();
    const aperta = conversazioni.find((c) => c.id === idAperta);
    if (aperta) titolo.textContent = aperta.titolo;
  } catch (e) {
    // Messaggio non salvato: lo togliamo e lo rimettiamo nel campo per riprovare.
    segnaposto.remove();
    testo.value = contenuto;
    mostraAvviso(e.message);
  } finally {
    impostaAttesa(false);
    testo.focus();
  }
}

// Aggiunge un messaggio in fondo alla conversazione e restituisce l'elemento creato.
function mostraMessaggio(m) {
  const div = document.createElement("div");
  div.className = "messaggio " + m.ruolo;

  if (m.ruolo === "assistant") {
    // Markdown convertito in HTML e poi ripulito da script e attributi pericolosi.
    div.innerHTML = DOMPurify.sanitize(marked.parse(m.contenuto));
    if (m.fonti && m.fonti.length > 0) div.append(creaFonti(m.fonti));
    if (m.strumenti && m.strumenti.length > 0) div.append(creaStrumenti(m.strumenti));
  } else {
    div.textContent = m.contenuto; // utente ed errore: testo semplice
  }

  messaggi.append(div);
  messaggi.scrollTop = messaggi.scrollHeight;
  return div;
}

function creaFonti(fonti) {
  const box = document.createElement("div");
  box.className = "fonti";
  const intestazione = document.createElement("strong");
  intestazione.textContent = "FONTI";
  const ul = document.createElement("ul");
  for (const f of fonti) {
    const li = document.createElement("li");
    const etichetta = f.documento + " — " + f.sezione;
    if (f.url) {
      const a = document.createElement("a");
      a.href = f.url;
      a.target = "_blank";
      a.rel = "noopener";
      a.textContent = etichetta;
      li.append(a);
    } else {
      li.textContent = etichetta;
    }
    ul.append(li);
  }
  box.append(intestazione, ul);
  return box;
}

function creaStrumenti(strumenti) {
  const details = document.createElement("details");
  details.className = "strumenti";
  const summary = document.createElement("summary");
  summary.textContent = "Strumenti utilizzati (" + strumenti.length + ")";
  const ul = document.createElement("ul");
  for (const s of strumenti) {
    const li = document.createElement("li");
    const durata = s.durata_ms === null || s.durata_ms === undefined ? "—" : s.durata_ms + " ms";
    li.textContent = s.nome + " " + JSON.stringify(s.argomenti) + " → " + s.esito + ", " + durata;
    ul.append(li);
  }
  details.append(summary, ul);
  return details;
}

// Durante l'attesa (o senza conversazione aperta) non si può scrivere.
function impostaAttesa(attivo) {
  attesa.hidden = !attivo;
  const bloccato = attivo || idAperta === null;
  testo.disabled = bloccato;
  invia.disabled = bloccato;
}

function mostraAvviso(messaggio) {
  avviso.textContent = messaggio;
  avviso.hidden = false;
}

function nascondiAvviso() {
  avviso.hidden = true;
}

// Esegue un'azione e, se fallisce, mostra l'avviso invece di bloccare la pagina.
async function eseguiConAvviso(azione) {
  try {
    nascondiAvviso();
    await azione();
  } catch (e) {
    mostraAvviso(e.message);
  }
}

document.getElementById("nuova").addEventListener("click", () => eseguiConAvviso(nuovaConversazione));

modulo.addEventListener("submit", (evento) => {
  evento.preventDefault();
  inviaMessaggio();
});

// Invio = invia, Shift+Invio = a capo.
testo.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter" && !evento.shiftKey) {
    evento.preventDefault();
    inviaMessaggio();
  }
});

// Avvio: elenco e, se c'è, apertura della conversazione più recente.
eseguiConAvviso(async () => {
  const conversazioni = await caricaElenco();
  if (conversazioni.length > 0) await apriConversazione(conversazioni[0].id);
});

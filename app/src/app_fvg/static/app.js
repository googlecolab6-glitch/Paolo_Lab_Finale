// Interfaccia dell'assistente di viaggio FVG: JavaScript semplice, nessun framework.
// Ogni dato che arriva dal server o dall'utente si inserisce con textContent;
// l'unica eccezione è il Markdown dell'assistente, sanificato con DOMPurify.

const elenco = document.getElementById("elenco");
const contenitoreMessaggi = document.getElementById("messaggi");
const suggerimento = contenitoreMessaggi.querySelector(".vuoto");
const indicatoreAttesa = document.getElementById("attesa");
const campoTesto = document.getElementById("testo");
const pulsanteInvia = document.getElementById("invia");

let idAperta = null; // id della conversazione mostrata a destra

// Chiama l'API e restituisce il JSON; ogni stato diverso da 2xx diventa un'eccezione.
async function chiamaApi(percorso, opzioni = {}) {
  const risposta = await fetch(percorso, opzioni);
  if (!risposta.ok) {
    throw new Error(`${percorso}: HTTP ${risposta.status}`);
  }
  return risposta.json();
}

function crea(tag, classe, testo) {
  const elemento = document.createElement(tag);
  if (classe) elemento.className = classe;
  if (testo !== undefined) elemento.textContent = testo;
  return elemento;
}

function mostraErroreApplicazione(errore) {
  console.error(errore);
  mostraMessaggio({ tipo: "errore", testo: "L'applicazione non risponde. Controlla la connessione e riprova." });
}

async function caricaElenco() {
  const conversazioni = await chiamaApi("/api/conversazioni"); // già ordinate dalla più recente
  elenco.replaceChildren();
  for (const conversazione of conversazioni) {
    // Il pulsante dentro il <li> rende la voce raggiungibile e attivabile da tastiera.
    const voce = crea("li");
    voce.dataset.id = conversazione.id;
    voce.classList.toggle("aperta", conversazione.id === idAperta);
    const pulsante = crea("button", "");
    pulsante.type = "button";
    pulsante.textContent = conversazione.titolo;
    pulsante.title = conversazione.titolo;
    pulsante.addEventListener("click", () => apriConversazione(conversazione.id).catch(mostraErroreApplicazione));
    voce.append(pulsante);
    elenco.append(voce);
  }
  return conversazioni;
}

async function apriConversazione(id) {
  idAperta = id;
  for (const voce of elenco.children) {
    voce.classList.toggle("aperta", voce.dataset.id === id);
  }
  const conversazione = await chiamaApi(`/api/conversazioni/${encodeURIComponent(id)}`);
  // Se nel frattempo l'utente ha aperto un'altra conversazione, questa risposta è vecchia.
  if (id !== idAperta) return;
  contenitoreMessaggi.replaceChildren();
  if (conversazione.messaggi.length === 0) {
    contenitoreMessaggi.append(suggerimento);
  }
  conversazione.messaggi.forEach(mostraMessaggio);
}

async function nuovaConversazione() {
  const conversazione = await chiamaApi("/api/conversazioni", { method: "POST" });
  await caricaElenco();
  await apriConversazione(conversazione.id);
  campoTesto.focus();
}

// messaggio: {tipo: "utente" | "assistente" | "errore", testo, fonti, strumenti, citazioni_scartate}
function mostraMessaggio(messaggio) {
  suggerimento.remove();
  const riquadro = crea("div", `messaggio ${messaggio.tipo}`);
  if (messaggio.tipo === "assistente") {
    const corpo = crea("div", "markdown");
    corpo.innerHTML = DOMPurify.sanitize(marked.parse(messaggio.testo));
    for (const link of corpo.querySelectorAll("a")) {
      link.target = "_blank";
      link.rel = "noopener";
    }
    riquadro.append(corpo);
    const fonti = messaggio.fonti || [];
    const strumenti = messaggio.strumenti || [];
    const scartate = messaggio.citazioni_scartate || [];
    if (fonti.length > 0) riquadro.append(mostraFonti(fonti));
    if (strumenti.length > 0 || scartate.length > 0) riquadro.append(mostraStrumenti(strumenti, scartate));
  } else {
    riquadro.textContent = messaggio.testo;
  }
  contenitoreMessaggi.append(riquadro);
  riquadro.scrollIntoView({ block: "end" });
}

// Le fonti vengono SOLO dal campo `fonti` della risposta, mai dal testo del modello.
function mostraFonti(fonti) {
  const blocco = crea("div", "fonti");
  blocco.append(crea("strong", "", "Fonti"));
  const lista = crea("ul");
  for (const fonte of fonti) {
    const link = crea("a", "", `[${fonte.numero}] ${fonte.documento} – ${fonte.sezione}`);
    // Niente href con schemi come "javascript:": solo indirizzi web.
    if (/^https?:\/\//.test(fonte.url)) {
      link.href = fonte.url;
      link.target = "_blank";
      link.rel = "noopener";
    }
    const voce = crea("li");
    voce.append(link);
    lista.append(voce);
  }
  blocco.append(lista);
  return blocco;
}

function mostraStrumenti(strumenti, citazioniScartate) {
  const pannello = crea("details", "strumenti");
  pannello.append(crea("summary", "", `Strumenti utilizzati (${strumenti.length})`));
  const lista = crea("ul");
  for (const chiamata of strumenti) {
    const voce = crea("li");
    voce.append(
      crea("strong", "", chiamata.nome), " ",
      crea("code", "", JSON.stringify(chiamata.argomenti)), " ",
      crea("span", `esito ${chiamata.esito}`, chiamata.esito),
      ` · ${chiamata.durata_ms} ms`,
    );
    if (chiamata.errore) {
      voce.append(crea("div", "errore-strumento", chiamata.errore.messaggio));
    }
    lista.append(voce);
  }
  pannello.append(lista);
  if (citazioniScartate.length > 0) {
    pannello.append(crea("p", "scartate", `Citazioni scartate dal controllo: ${citazioniScartate.length}`));
  }
  return pannello;
}

function impostaAttesa(attiva) {
  campoTesto.disabled = attiva;
  pulsanteInvia.disabled = attiva;
  indicatoreAttesa.hidden = !attiva;
  if (!attiva) campoTesto.focus();
}

async function inviaMessaggio() {
  const testo = campoTesto.value.trim();
  if (testo === "") return;
  impostaAttesa(true);
  try {
    if (idAperta === null) await nuovaConversazione();
    const id = idAperta;
    mostraMessaggio({ tipo: "utente", testo });
    campoTesto.value = "";
    // L'API risponde sempre 200, anche se l'agente non è raggiungibile: in quel caso
    // la conversazione salvata contiene un messaggio di tipo "errore".
    await chiamaApi(`/api/conversazioni/${encodeURIComponent(id)}/messaggi`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messaggio: testo }),
    });
    if (id === idAperta) await apriConversazione(id);
    await caricaElenco(); // titolo e ordine possono essere cambiati
  } catch (errore) {
    campoTesto.value = testo; // il turista non deve riscrivere il messaggio
    mostraErroreApplicazione(errore);
  } finally {
    // Sempre, anche dopo un errore: la pagina deve restare utilizzabile.
    impostaAttesa(false);
  }
}

document.getElementById("nuova").addEventListener("click", () => {
  nuovaConversazione().catch(mostraErroreApplicazione);
});

document.getElementById("modulo").addEventListener("submit", (evento) => {
  evento.preventDefault();
  inviaMessaggio();
});

// Invio invia; Maiusc+Invio lascia il comportamento normale (a capo).
campoTesto.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter" && !evento.shiftKey) {
    evento.preventDefault();
    inviaMessaggio();
  }
});

// All'avvio si apre la conversazione più recente, se esiste.
async function avvia() {
  const conversazioni = await caricaElenco();
  if (conversazioni.length > 0) await apriConversazione(conversazioni[0].id);
}

avvia().catch(mostraErroreApplicazione);

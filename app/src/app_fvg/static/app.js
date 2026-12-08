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

// --- Turno in corso (streaming, spec §15.6) ---------------------------------------------------------------------
// Durante il turno un riquadro "assistente in corso" mostra i passi (strumenti) e una bozza di testo semplice.
// La bozza NON è la risposta: citazioni non verificate, si svuota a ogni strumento_inizio. Alla fine si rilegge
// la conversazione dal server, che mostra la versione verificata con fonti e "Strumenti utilizzati".

const ETICHETTE_STRUMENTI = {
  cerca_luoghi: "Cerco nella guida",
  meteo: "Controllo il meteo",
  distanza: "Calcolo la distanza",
};

function accorcia(valore, massimo = 80) {
  const testo = typeof valore === "string" ? valore : JSON.stringify(valore);
  return testo.length > massimo ? testo.slice(0, massimo) + "…" : testo;
}

// Gli argomenti principali di ogni strumento, in una riga leggibile.
function argomentiPrincipali(nome, argomenti) {
  const a = argomenti || {};
  if ("grezzi" in a) return accorcia(a.grezzi);
  if (nome === "cerca_luoghi") {
    const filtri = [a.localita, a.sezione].filter(Boolean).map((v) => accorcia(v)).join(", ");
    return [a.query ? accorcia(a.query) : "", filtri ? `(${filtri})` : ""].filter(Boolean).join(" ");
  }
  if (nome === "meteo") return [a.localita, a.data].filter(Boolean).map((v) => accorcia(v)).join(", ");
  if (nome === "distanza") return [a.da, a.a].filter(Boolean).map((v) => accorcia(v)).join(" → ");
  return Object.values(a).filter((v) => v !== null && v !== "").map((v) => accorcia(v, 40)).join(", ");
}

function descriviPasso(nome, argomenti) {
  const etichetta = ETICHETTE_STRUMENTI[nome] || nome;
  const dettagli = argomentiPrincipali(nome, argomenti);
  return dettagli ? `${etichetta}: ${dettagli}…` : `${etichetta}…`;
}

function formattaDurata(ms) {
  if (ms < 1000) return `${ms} ms`;
  return `${(ms / 1000).toLocaleString("it-IT", { maximumFractionDigits: 1 })} s`;
}

// Scorre in fondo solo se l'utente è già in fondo: chi è risalito a leggere non viene spostato.
function aggiornaRestandoInFondo(modifica) {
  const c = contenitoreMessaggi;
  const inFondo = c.scrollHeight - c.scrollTop - c.clientHeight < 60;
  modifica();
  if (inFondo) c.scrollTop = c.scrollHeight;
}

function creaTurnoInCorso() {
  suggerimento.remove();
  const riquadro = crea("div", "messaggio assistente in-corso");
  const passi = crea("ul", "passi");
  passi.hidden = true;
  const bozza = crea("div", "bozza");
  riquadro.append(passi, bozza);
  aggiornaRestandoInFondo(() => contenitoreMessaggi.append(riquadro));
  return {
    riquadro,
    aggiungi(evento) {
      // Se nel frattempo l'utente ha aperto un'altra conversazione, il riquadro non è più nella pagina.
      if (!riquadro.isConnected) return;
      aggiornaRestandoInFondo(() => {
        if (evento.tipo === "testo") {
          bozza.textContent += evento.testo; // testo semplice, mai HTML
        } else if (evento.tipo === "strumento_inizio") {
          bozza.textContent = ""; // il testo scritto prima di uno strumento non è la risposta
          const voce = crea("li", "passo", descriviPasso(evento.nome, evento.argomenti));
          voce.dataset.nome = evento.nome;
          passi.append(voce);
          passi.hidden = false;
        } else if (evento.tipo === "strumento_fine") {
          // Il passo è il primo ancora aperto con lo stesso nome (gli strumenti girano uno alla volta).
          const voce = [...passi.children].find((v) => v.dataset.nome === evento.nome && !v.dataset.esito);
          if (!voce) return;
          const riuscito = evento.esito === "ok";
          voce.dataset.esito = evento.esito;
          voce.classList.add(riuscito ? "ok" : "errore");
          voce.append(" ", crea("span", "esito-passo", `${riuscito ? "✓" : "✗"} ${formattaDurata(evento.durata_ms)}`));
          if (!riuscito && evento.errore) voce.append(crea("div", "errore-strumento", evento.errore.messaggio));
        }
      });
    },
  };
}

// Legge la risposta come server-sent events ("data: <json>" + riga vuota) e chiama `suEvento` per ognuno.
// Restituisce l'evento `fine`; se lo stream si chiude prima, solleva un'eccezione.
async function leggiEventi(risposta, suEvento) {
  const lettore = risposta.body.getReader();
  const decodificatore = new TextDecoder();
  let resto = "";
  try {
    for (;;) {
      const { value, done } = await lettore.read();
      resto += decodificatore.decode(value || new Uint8Array(), { stream: !done });
      resto = resto.replace(/\r\n/g, "\n");
      let confine;
      while ((confine = resto.indexOf("\n\n")) !== -1) {
        const blocco = resto.slice(0, confine);
        resto = resto.slice(confine + 2);
        const dati = blocco.split("\n").filter((r) => r.startsWith("data:")).map((r) => r.slice(5).trim()).join("");
        if (dati === "") continue;
        const evento = JSON.parse(dati);
        if (evento.tipo === "fine") return evento;
        suEvento(evento);
      }
      if (done) throw new Error("Streaming interrotto prima dell'evento fine");
    }
  } finally {
    // Anche dopo un errore: la connessione non resta aperta (dopo `fine` non c'è altro da leggere).
    lettore.cancel().catch(() => {});
  }
}

async function inviaMessaggio() {
  const testo = campoTesto.value.trim();
  if (testo === "") return;
  impostaAttesa(true);
  let turno = null;
  try {
    if (idAperta === null) await nuovaConversazione();
    const id = idAperta;
    mostraMessaggio({ tipo: "utente", testo });
    campoTesto.value = "";
    // POST con corpo: serve fetch con il lettore dello stream (EventSource fa solo GET).
    const risposta = await fetch(`/api/conversazioni/${encodeURIComponent(id)}/messaggi/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messaggio: testo }),
    });
    if (!risposta.ok) throw new Error(`messaggi/stream: HTTP ${risposta.status}`);
    turno = creaTurnoInCorso();
    // Gli eventi arrivano sempre e finiscono con `fine`, anche se l'agente non è raggiungibile:
    // in quel caso la conversazione salvata contiene un messaggio di tipo "errore".
    await leggiEventi(risposta, (evento) => turno.aggiungi(evento));
    // La risposta di `fine` è già salvata: rileggendo la conversazione si vede la versione verificata.
    if (id === idAperta) await apriConversazione(id);
    await caricaElenco(); // titolo e ordine possono essere cambiati
  } catch (errore) {
    if (turno) turno.riquadro.remove(); // la bozza non è una risposta: non resta a metà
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

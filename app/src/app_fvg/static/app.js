// Interfaccia dell'assistente di viaggio FVG: JavaScript semplice, nessun framework.
// Ogni dato che arriva dal server o dall'utente si inserisce con textContent;
// l'unica eccezione è il Markdown dell'assistente, sanificato con DOMPurify.

const elenco = document.getElementById("elenco");
const contenitoreMessaggi = document.getElementById("messaggi");
const suggerimento = contenitoreMessaggi.querySelector(".benvenuto"); // accoglienza con le domande d'esempio
const indicatoreAttesa = document.getElementById("attesa");
const cronometro = document.getElementById("cronometro");
const notaLenta = document.getElementById("nota-lenta");
const statoAttesa = document.getElementById("stato-attesa"); // "Sto pensando…" o "Sto scrivendo la risposta…"
const campoTesto = document.getElementById("testo");
const pulsanteInvia = document.getElementById("invia");

let idAperta = null; // id della conversazione mostrata a destra
let turnoInCorso = false; // durante un turno non si può eliminare una conversazione

// Icone disegnate qui (testo fisso del programma, mai dati dell'utente: per questo si possono mettere in innerHTML).
const ICONE = {
  cerca_luoghi: '<path d="M4 4.5A1.5 1.5 0 0 1 5.5 3H20v15H5.5A1.5 1.5 0 0 0 4 19.5z"/><path d="M4 19.5A1.5 1.5 0 0 0 5.5 21H20v-3"/>',
  meteo: '<path d="M7 15a4 4 0 0 1-.4-8A5.5 5.5 0 0 1 17 8a3.5 3.5 0 0 1 0 7z"/><path d="M9 18l-1 3M13 18l-1 3M17 18l-1 3"/>',
  distanza: '<circle cx="6" cy="18" r="2"/><circle cx="18" cy="6" r="2"/><path d="M8 18h5a3 3 0 0 0 0-6h-2a3 3 0 0 1 0-6h5"/>',
  rinomina: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13.5 6.5l4 4"/>',
  fissa: '<path d="M9 3h6l-1 7 4 4H6l4-4z"/><path d="M12 14v7"/>',
  elimina: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
  altro: '<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/>',
};

function icona(nome) {
  const contenitore = crea("span", "icona");
  contenitore.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
    stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${ICONE[nome] || ICONE.altro}</svg>`;
  return contenitore;
}

// Chiama l'API e restituisce il JSON (null se la risposta è vuota, 204); ogni stato diverso da 2xx è un'eccezione.
async function chiamaApi(percorso, opzioni = {}) {
  const risposta = await fetch(percorso, opzioni);
  if (!risposta.ok) {
    throw new Error(`${percorso}: HTTP ${risposta.status}`);
  }
  return risposta.status === 204 ? null : risposta.json();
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
  const conversazioni = await chiamaApi("/api/conversazioni"); // già ordinate: prima le fissate, poi dalla più recente
  elenco.replaceChildren(...conversazioni.map(voceElenco));
  return conversazioni;
}

function pulsanteAzione(nome, etichetta, azione) {
  const pulsante = crea("button", `azione ${nome}`);
  pulsante.type = "button";
  pulsante.title = etichetta;
  pulsante.setAttribute("aria-label", etichetta);
  pulsante.append(icona(nome));
  pulsante.addEventListener("click", azione);
  return pulsante;
}

// Una voce dell'elenco: titolo (apre la conversazione), rinomina, elimina.
function voceElenco(conversazione) {
  // I pulsanti dentro il <li> rendono la voce raggiungibile e attivabile da tastiera.
  const voce = crea("li");
  voce.dataset.id = conversazione.id;
  voce.classList.toggle("aperta", conversazione.id === idAperta);
  const apri = crea("button", "apri", conversazione.titolo);
  apri.type = "button";
  apri.title = conversazione.titolo;
  apri.addEventListener("click", () => apriConversazione(conversazione.id).catch(mostraErroreApplicazione));
  const elimina = pulsanteAzione("elimina", "Elimina la conversazione", () => chiediConfermaEliminazione(voce, conversazione));
  elimina.disabled = turnoInCorso;
  const fissa = pulsanteAzione("fissa", conversazione.fissata ? "Togli dalle fissate" : "Fissa in alto",
    () => cambiaFissata(conversazione).catch(mostraErroreApplicazione));
  fissa.setAttribute("aria-pressed", String(conversazione.fissata));
  voce.classList.toggle("fissata", conversazione.fissata);
  voce.append(apri, fissa, pulsanteAzione("rinomina", "Rinomina la conversazione", () => avviaRinomina(voce, conversazione)), elimina);
  return voce;
}

async function cambiaFissata(conversazione) {
  await chiamaApi(`/api/conversazioni/${encodeURIComponent(conversazione.id)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ fissata: !conversazione.fissata }),
  });
  await caricaElenco();
  elenco.querySelector(`li[data-id="${CSS.escape(conversazione.id)}"] .fissa`)?.focus(); // la voce si è spostata
}

// La prima dell'elenco può essere una fissata vecchia: per aprire "l'ultima usata" conta la data.
function piuRecente(conversazioni) {
  return conversazioni.reduce((a, b) => (b.aggiornata_il > a.aggiornata_il ? b : a));
}

// Rinomina sul posto: Invio o clic altrove salvano, Esc annulla.
function avviaRinomina(voce, conversazione) {
  const modulo = crea("form", "modulo-titolo");
  const campo = crea("input");
  campo.value = conversazione.titolo;
  campo.maxLength = 100; // come LUNGHEZZA_MASSIMA_TITOLO nel server
  campo.setAttribute("aria-label", "Nuovo titolo della conversazione");
  modulo.append(campo);
  voce.replaceChildren(modulo);
  campo.focus();
  campo.select();

  let chiuso = false; // Invio e la perdita del fuoco arrivano entrambi: si salva una volta sola
  async function chiudi(salva) {
    if (chiuso) return;
    chiuso = true;
    const titolo = campo.value.trim();
    if (salva && titolo !== "" && titolo !== conversazione.titolo) {
      await chiamaApi(`/api/conversazioni/${encodeURIComponent(conversazione.id)}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ titolo }),
      });
    }
    await caricaElenco();
    elenco.querySelector(`li[data-id="${CSS.escape(conversazione.id)}"] .apri`)?.focus();
  }
  modulo.addEventListener("submit", (evento) => {
    evento.preventDefault();
    chiudi(true).catch(mostraErroreApplicazione);
  });
  campo.addEventListener("blur", () => chiudi(true).catch(mostraErroreApplicazione));
  campo.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape") chiudi(false).catch(mostraErroreApplicazione);
  });
}

// Conferma dentro la voce stessa (niente finestre del browser): "Annulla" ha il fuoco, perché eliminare non si annulla.
function chiediConfermaEliminazione(voce, conversazione) {
  if (turnoInCorso) return;
  const domanda = crea("span", "", "Eliminare questa conversazione?");
  const si = crea("button", "si", "Elimina");
  const no = crea("button", "no", "Annulla");
  si.type = no.type = "button";
  si.addEventListener("click", () => eliminaConversazione(conversazione.id).catch(mostraErroreApplicazione));
  no.addEventListener("click", () => caricaElenco().catch(mostraErroreApplicazione));
  voce.classList.add("conferma");
  voce.replaceChildren(domanda, si, no);
  no.focus();
}

async function eliminaConversazione(id) {
  if (turnoInCorso) return;
  await chiamaApi(`/api/conversazioni/${encodeURIComponent(id)}`, { method: "DELETE" });
  const conversazioni = await caricaElenco();
  if (id !== idAperta) return;
  // Era quella aperta: si passa alla più recente rimasta, o alla pagina d'accoglienza.
  if (conversazioni.length > 0) {
    await apriConversazione(piuRecente(conversazioni).id);
  } else {
    idAperta = null;
    contenitoreMessaggi.replaceChildren(suggerimento);
  }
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
  // Se quella aperta è ancora vuota si usa lei: l'elenco non si riempie di "Nuova conversazione" vuote.
  if (idAperta !== null && suggerimento.isConnected) {
    campoTesto.focus();
    return;
  }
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
    scriviMarkdown(corpo, messaggio.testo);
    riquadro.append(corpo);
    const fonti = messaggio.fonti || [];
    const strumenti = messaggio.strumenti || [];
    const scartate = messaggio.citazioni_scartate || [];
    const prefisso = `fonte-${messaggio.id ?? ++contatoreMessaggi}-`; // id delle schede, unico nella pagina
    collegaCitazioni(corpo, fonti, prefisso);
    riquadro.append(mostraRagionamento(componiRagionamento(strumenti, fonti, scartate)));
    if (fonti.length > 0) riquadro.append(mostraFonti(fonti, prefisso));
    if (strumenti.length > 0 || scartate.length > 0) riquadro.append(mostraStrumenti(strumenti, scartate));
  } else {
    riquadro.textContent = messaggio.testo;
  }
  contenitoreMessaggi.append(riquadro);
  riquadro.scrollIntoView({ block: "end" });
}

let contatoreMessaggi = 0;

// L'unico punto in cui il testo del modello diventa HTML: Markdown sanificato, link in una scheda nuova.
function scriviMarkdown(elemento, testo) {
  elemento.innerHTML = DOMPurify.sanitize(marked.parse(testo));
  for (const link of elemento.querySelectorAll("a")) {
    link.target = "_blank";
    link.rel = "noopener";
  }
}

// Chiuso all'inizio: si apre con il pulsante. C'è solo nelle risposte finite, mai durante il turno.
function mostraRagionamento(passi) {
  const blocco = crea("div", "ragionamento");
  const pulsante = crea("button", "", "Mostra ragionamento");
  pulsante.type = "button";
  pulsante.setAttribute("aria-expanded", "false");
  const lista = crea("ol");
  lista.hidden = true;
  lista.append(...passi.map((passo) => crea("li", "", passo)));
  pulsante.addEventListener("click", () => {
    lista.hidden = !lista.hidden;
    pulsante.setAttribute("aria-expanded", String(!lista.hidden));
    pulsante.textContent = lista.hidden ? "Mostra ragionamento" : "Nascondi ragionamento";
  });
  blocco.append(pulsante, lista);
  return blocco;
}

// Trasforma i rimandi "[n]" del testo in numeri cliccabili che portano alla scheda della fonte n.
// Solo i numeri presenti in `fonti` (verificate dall'agente); il resto resta testo. Si lavora sui nodi di testo
// già sanificati, quindi nessun HTML nuovo arriva dal modello.
function collegaCitazioni(corpo, fonti, prefisso) {
  const numeri = new Set(fonti.map((fonte) => String(fonte.numero)));
  if (numeri.size === 0) return;
  const esploratore = document.createTreeWalker(corpo, NodeFilter.SHOW_TEXT, {
    acceptNode: (nodo) => (nodo.parentElement.closest("a, code, pre") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
  });
  const nodi = [];
  while (esploratore.nextNode()) nodi.push(esploratore.currentNode);
  for (const nodo of nodi) {
    const pezzi = nodo.textContent.split(/\[(\d+)\]/); // pari: testo, dispari: numero del rimando
    if (pezzi.length === 1) continue;
    const frammento = document.createDocumentFragment();
    pezzi.forEach((pezzo, i) => {
      if (i % 2 === 0) {
        if (pezzo) frammento.append(pezzo);
      } else if (numeri.has(pezzo)) {
        const rimando = crea("a", "cit", pezzo);
        rimando.href = `#${prefisso}${pezzo}`;
        rimando.setAttribute("aria-label", `Fonte ${pezzo}`);
        rimando.addEventListener("click", (evento) => {
          evento.preventDefault();
          evidenziaFonte(`${prefisso}${pezzo}`);
        });
        frammento.append(rimando);
      } else {
        frammento.append(`[${pezzo}]`);
      }
    });
    nodo.replaceWith(frammento);
  }
}

function evidenziaFonte(id) {
  const scheda = document.getElementById(id);
  if (!scheda) return;
  const senzaMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  scheda.scrollIntoView({ block: "nearest", behavior: senzaMovimento ? "auto" : "smooth" });
  scheda.querySelector("a")?.focus({ preventScroll: true });
  scheda.classList.add("evidenziata");
  setTimeout(() => scheda.classList.remove("evidenziata"), 1200);
}

// Le fonti vengono SOLO dal campo `fonti` della risposta, mai dal testo del modello.
function mostraFonti(fonti, prefisso) {
  const blocco = crea("div", "fonti");
  blocco.append(crea("h3", "", fonti.length === 1 ? "Fonte" : "Fonti"));
  const lista = crea("ol");
  for (const fonte of fonti) {
    const link = crea("a");
    link.append(crea("span", "numero", String(fonte.numero)));
    const testo = crea("span");
    testo.append(crea("span", "documento", fonte.documento), crea("span", "sezione", `${fonte.sezione} · Wikivoyage`));
    link.append(testo);
    // Niente href con schemi come "javascript:": solo indirizzi web.
    if (/^https?:\/\//.test(fonte.url)) {
      link.href = fonte.url;
      link.target = "_blank";
      link.rel = "noopener";
    }
    const voce = crea("li", "fonte");
    voce.id = `${prefisso}${fonte.numero}`;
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
    // Riga leggibile ("Cerco nella guida: …") e sotto gli argomenti esatti passati dal modello.
    const voce = crea("li");
    const dettagli = crea("div");
    const etichetta = ETICHETTE_STRUMENTI[chiamata.nome] || chiamata.nome;
    const argomenti = argomentiPrincipali(chiamata.nome, chiamata.argomenti);
    dettagli.append(
      crea("strong", "", etichetta), argomenti ? `: ${argomenti} ` : " ",
      crea("span", `esito ${chiamata.esito}`, chiamata.esito === "ok" ? "✓" : "✗ errore"),
      ` ${formattaDurata(chiamata.durata_ms)}`,
      crea("code", "", `${chiamata.nome} ${JSON.stringify(chiamata.argomenti)}`),
    );
    if (chiamata.errore) {
      dettagli.append(crea("div", "errore-strumento", chiamata.errore.messaggio));
    }
    voce.append(icona(chiamata.nome), dettagli);
    lista.append(voce);
  }
  pannello.append(lista);
  if (citazioniScartate.length > 0) {
    pannello.append(crea("p", "scartate", `Citazioni scartate dal controllo: ${citazioniScartate.length}`));
  }
  return pannello;
}

// Le risposte su CPU durano minuti: il cronometro fa vedere che il sistema lavora, e dopo un po' una nota spiega perché.
const SECONDI_PRIMA_DELLA_NOTA = 45;
let intervalloCronometro = null;
const STO_PENSANDO = "Sto pensando…";
const STO_SCRIVENDO = "Sto scrivendo la risposta…";
// Prima di usare uno strumento il modello a volte scrive una frase ("Controllo la guida"): non è la risposta, quindi i testi corti aspettano.
const CARATTERI_PRIMA_DI_MOSTRARE = 60;

function avviaCronometro() {
  const inizio = Date.now();
  const aggiorna = () => {
    const secondi = Math.floor((Date.now() - inizio) / 1000);
    cronometro.textContent = `${Math.floor(secondi / 60)}:${String(secondi % 60).padStart(2, "0")}`;
    notaLenta.hidden = secondi < SECONDI_PRIMA_DELLA_NOTA;
  };
  aggiorna();
  intervalloCronometro = setInterval(aggiorna, 1000);
}

function impostaAttesa(attiva) {
  turnoInCorso = attiva;
  campoTesto.disabled = attiva;
  pulsanteInvia.disabled = attiva;
  for (const pulsante of elenco.querySelectorAll(".elimina")) pulsante.disabled = attiva;
  for (const pulsante of suggerimento.querySelectorAll("button")) pulsante.disabled = attiva;
  indicatoreAttesa.hidden = !attiva;
  statoAttesa.textContent = STO_PENSANDO;
  clearInterval(intervalloCronometro);
  if (attiva) avviaCronometro();
  else campoTesto.focus();
}

// --- Turno in corso (streaming, spec §15.6) ---------------------------------------------------------------------
// Finché il modello ragiona e usa gli strumenti si vede solo "Sto pensando…"; quando scrive, un riquadro mostra la bozza già
// formattata (grassetti e numeri delle fonti). La bozza NON è la risposta: citazioni non verificate, si svuota a ogni strumento_inizio. Alla fine si rilegge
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
  const bozza = crea("div", "bozza markdown");
  riquadro.append(bozza);
  aggiornaRestandoInFondo(() => contenitoreMessaggi.append(riquadro));
  let testo = "";
  let previsto = false; // un solo ridisegno per fotogramma, anche se arrivano molti pezzi insieme
  const daMostrare = () => testo.trim().length >= CARATTERI_PRIMA_DI_MOSTRARE;
  function ridisegna() {
    previsto = false;
    if (!riquadro.isConnected) return;
    aggiornaRestandoInFondo(() => {
      scriviMarkdown(bozza, daMostrare() ? preparaBozza(testo) : "");
      numeriDellaBozza(bozza);
    });
  }
  return {
    riquadro,
    aggiungi(evento) {
      if (evento.tipo === "testo") {
        testo += evento.testo;
      } else if (evento.tipo === "strumento_inizio") {
        testo = ""; // il testo scritto prima di uno strumento non è la risposta
      } else {
        return;
      }
      statoAttesa.textContent = daMostrare() ? STO_SCRIVENDO : STO_PENSANDO;
      if (!previsto) {
        previsto = true;
        requestAnimationFrame(ridisegna);
      }
    },
  };
}

// "[1]" della bozza con l'aspetto delle citazioni finali, ma senza collegamento: le fonti non sono ancora verificate.
function numeriDellaBozza(bozza) {
  const esploratore = document.createTreeWalker(bozza, NodeFilter.SHOW_TEXT);
  const nodi = [];
  while (esploratore.nextNode()) nodi.push(esploratore.currentNode);
  for (const nodo of nodi) {
    const pezzi = nodo.textContent.split(/\[(\d+)\]/);
    if (pezzi.length > 1) nodo.replaceWith(...pezzi.map((pezzo, i) => (i % 2 ? crea("span", "cit", pezzo) : pezzo)));
  }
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

// Domande d'esempio della pagina d'accoglienza: un clic e la domanda parte (comodo anche in una dimostrazione).
const NOMI_STRUMENTI = { cerca_luoghi: "Guida", meteo: "Meteo", distanza: "Distanza" };
for (const pulsante of suggerimento.querySelectorAll(".esempi button")) {
  const testo = crea("span");
  testo.append(pulsante.dataset.domanda, crea("span", "strumento", NOMI_STRUMENTI[pulsante.dataset.strumento]));
  pulsante.replaceChildren(icona(pulsante.dataset.strumento), testo);
  pulsante.addEventListener("click", () => {
    campoTesto.value = pulsante.dataset.domanda;
    inviaMessaggio();
  });
}

// All'avvio si apre la conversazione più recente, se esiste.
async function avvia() {
  const conversazioni = await caricaElenco();
  if (conversazioni.length > 0) await apriConversazione(piuRecente(conversazioni).id);
}

avvia().catch(mostraErroreApplicazione);

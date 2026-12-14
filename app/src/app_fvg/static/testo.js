// Funzioni sul testo, senza pagina: le usa app.js e le provano i test con Node (app/tests/test_testo.js).

// Mentre il modello scrive, il testo arriva a pezzi e cita con [F2]. Qui diventa Markdown già presentabile: grassetti chiusi anche se
// l'ultimo è a metà, citazioni numerate [1], [2]… in ordine di comparsa (come fa l'agente alla fine), niente marcatori spezzati in coda.
function preparaBozza(testo) {
  const numeri = new Map();
  const numera = (gruppo) => [...new Set(gruppo.match(/F\d{1,3}/gi).map((e) => {
    const etichetta = e.toUpperCase();
    if (!numeri.has(etichetta)) numeri.set(etichetta, numeri.size + 1);
    return numeri.get(etichetta);
  }))].map((n) => `[${n}]`).join("");
  return testo
    .replace(/[ \t]*(\[[^\]\n]*|\bF\d{0,3}|\n[ \t]*(\d{1,2}\.?|[-*]))$/, "") // citazione o punto d'elenco ancora a metà
    .replace(/\[\s*F\d{1,3}(?:[,\s]+F\d{1,3})*\s*\](?!\()|\bF\d{1,3}\b/gi, (m) => (/^\[|^F/.test(m) ? numera(m) : m))
    .replace(/^(\s*\d{1,2}\.)[ \t]*\n[ \t]*(?=\*\*)/gm, "$1 ") // "2." a capo "**nome**"
    .split("\n").map(chiudiGrassetti).join("\n");
}

// I pezzi dispari fra "**" sono in grassetto: senza spazi ai bordi ("** nome **" non è Markdown valido) e chiusi se manca la fine.
function chiudiGrassetti(riga) {
  const pezzi = riga.split("**");
  if (pezzi.length === 1) return riga;
  return pezzi.map((pezzo, i) => {
    if (i % 2 === 0) return pezzo;
    const ultimo = i === pezzi.length - 1;
    const dentro = (ultimo ? pezzo.replace(/\*$/, "") : pezzo).trim();
    return dentro === "" ? "" : `**${dentro}**`;
  }).join("");
}

// Il ragionamento in parole semplici, ricavato solo da ciò che l'agente ha fatto davvero (strumenti, fonti, citazioni tolte).
// Se un tentativo non è riuscito e lo stesso strumento dopo ha funzionato, si racconta solo la strada seguita.
// Tutti i tentativi restano in "Strumenti utilizzati".
function componiRagionamento(strumenti, fonti, scartate) {
  const passi = [];
  strumenti.forEach((s, i) => {
    const dopo = strumenti.slice(i + 1).filter((x) => x.nome === s.nome);
    if (s.esito !== "ok" && dopo.length > 0) return; // superato da un tentativo successivo
    const a = s.argomenti || {};
    const riuscito = s.esito === "ok";
    if (s.nome === "cerca_luoghi") {
      const dove = a.localita ? ` per ${a.localita}` : "";
      const coperto = a.al_coperto === true ? ", solo posti al chiuso" : "";
      passi.push(`Ho cercato nella guida «${a.query || "informazioni"}»${dove}${coperto}: ${riuscito ? "ho trovato dei passaggi." : "non ho trovato nulla."}`);
    } else if (s.nome === "meteo") {
      passi.push(`Ho controllato il meteo di ${a.localita || "questa località"}${a.data ? ` (${a.data})` : ""}${riuscito ? "." : ": previsione non disponibile."}`);
    } else if (s.nome === "distanza") {
      passi.push(`Ho calcolato la distanza in linea d'aria fra ${a.da || "?"} e ${a.a || "?"}${riuscito ? "." : ": non disponibile."}`);
    }
  });
  if (passi.length === 0) passi.push("Ho risposto senza usare strumenti.");
  if (fonti.length > 0) {
    const pagine = [...new Set(fonti.map((f) => `${f.documento} (${f.sezione})`))];
    passi.push(`Ho basato la risposta su ${pagine.join(", ")}.`);
  }
  if (scartate.length > 0) passi.push("Ho tolto le citazioni che non corrispondevano a nessun passaggio della guida.");
  return passi;
}

if (typeof module !== "undefined") module.exports = { preparaBozza, componiRagionamento };

// Prove delle funzioni di static/testo.js: `node --test app/tests/test_testo.js` (le lancia anche pytest, test_testo_js.py).
const test = require("node:test");
const assert = require("node:assert");
const { preparaBozza, componiRagionamento } = require("../src/app_fvg/static/testo.js");

const casi = [
  ["1. **Castello** [F1]", "1. **Castello** [1]"],
  ["1. ** Castello ** [F1]", "1. **Castello** [1]"],
  ["2.\n  ** Duomo ** [F2]", "2. **Duomo** [1]"],
  ["1. **Cast", "1. **Cast**"],
  ["1. **Castello*", "1. **Castello**"],
  ["1. **", "1. "],
  ["Duomo [F", "Duomo"],
  ["Duomo [F3] e torre [F1], ancora [F3]", "Duomo [1] e torre [2], ancora [1]"],
  ["Feste [F1, F2]", "Feste [1][2]"],
  ["**F1**: castello", "**[1]**: castello"],
  ["Vedi [sito](http://x.it)", "Vedi [sito](http://x.it)"],
  ["a **b** c **d** e", "a **b** c **d** e"],
  ["Castello\n2", "Castello"],
  ["Formula 1 e febbraio", "Formula 1 e febbraio"],
];
for (const [prima, dopo] of casi) test(JSON.stringify(prima), () => assert.strictEqual(preparaBozza(prima), dopo));

test("a ogni lettera nessun marcatore grezzo", () => {
  const testo = "Ecco:\n\n1. **Castello di Gorizia** [F2]\n   Sul colle.\n2. **Duomo** [F1, F3]\n";
  for (let i = 1; i <= testo.length; i++) {
    const b = preparaBozza(testo.slice(0, i));
    assert.ok(!/F\d|\[F?$/.test(b) && (b.match(/\*\*/g) || []).length % 2 === 0, JSON.stringify(b));
  }
});

const cerca = (argomenti, esito = "ok") => ({ nome: "cerca_luoghi", argomenti, esito });
test("solo la strada seguita", () => {
  const passi = componiRagionamento([cerca({ query: "prezzo", localita: "Grotta Gigante" }, "errore"),
    cerca({ query: "prezzo", localita: "Borgo Grotta Gigante" })], [{ documento: "Borgo Grotta Gigante", sezione: "Cosa vedere" }], []);
  assert.deepStrictEqual(passi, ["Ho cercato nella guida «prezzo» per Borgo Grotta Gigante: ho trovato dei passaggi.",
    "Ho basato la risposta su Borgo Grotta Gigante (Cosa vedere)."]);
});
test("tutto fallito: si dice", () => {
  assert.deepStrictEqual(componiRagionamento([cerca({ query: "a" }, "errore"), cerca({ query: "b" }, "errore")], [], []),
    ["Ho cercato nella guida «b»: non ho trovato nulla."]);
});
test("senza strumenti", () => assert.deepStrictEqual(componiRagionamento([], [], []), ["Ho risposto senza usare strumenti."]));

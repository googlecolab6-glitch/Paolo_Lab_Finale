# Librerie di terze parti

Scaricate una volta da jsDelivr il 2026-12-01 e committate così come sono: la pagina funziona anche senza rete
(nessuna CDN a runtime). Non modificare questi file; per aggiornarli riscaricarli indicando la nuova versione.

| File | Libreria | Versione | Licenza | Origine |
|---|---|---|---|---|
| `marked.min.js` | [marked](https://github.com/markedjs/marked) (Markdown → HTML) | 18.4.0 | MIT | `https://cdn.jsdelivr.net/npm/marked@18.4.0/lib/marked.umd.js` |
| `purify.min.js` | [DOMPurify](https://github.com/cure53/DOMPurify) (sanificazione dell'HTML) | 3.5.0 | Apache-2.0 oppure MPL-2.0 (a scelta) | `https://cdn.jsdelivr.net/npm/dompurify@3.5.0/dist/purify.min.js` |

Note:
- Da marked 16 il pacchetto non contiene più `marked.min.js` nella radice: la build UMD ufficiale (già minificata)
  è `lib/marked.umd.js`, salvata qui con il nome `marked.min.js`. Espone la variabile globale `marked`
  (si usa `marked.parse(testo)`).
- DOMPurify espone la variabile globale `DOMPurify` (si usa `DOMPurify.sanitize(html)`).
- Le righe finali `sourceMappingURL` puntano a file `.map` non inclusi: servono solo agli strumenti per
  sviluppatori del browser e la loro assenza non ha effetti sulla pagina.

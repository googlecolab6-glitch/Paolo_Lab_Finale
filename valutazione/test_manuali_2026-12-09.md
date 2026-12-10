# Test manuali dal sito — 2026-12-09 (Task 10, giro finale)

**Durata: 30 minuti al massimo, cronometro alla mano.** Le prove ESSENZIALI 1–3 vengono da `valutazione/prova_integrazione.md`
(controllano quello che solo il sito mostra). Le FACOLTATIVE sono **nuove**: nessuna è nella batteria automatica
(`valutazione/batteria_integrazione.yaml`); gli esiti attesi sono stati verificati sulla guida con `cerca_luoghi` il 2026-12-09.

**Prima di iniziare (fuori dai 30 minuti):** LM Studio aperto, `qwen/qwen3-8b` caricato, server avviato (porta 1234); lo stack è già
acceso (`docker compose ps`: web, agente, mcp, qdrant su). Apri **http://localhost:8000**. Non usare LM Studio per altro durante la
prova.

**Ordine:** prova 1 → prova 2 → facoltative F1, F2… nell'ordine → **al minuto 25 ti fermi** (aspetta solo la risposta in arrivo) →
prova 3 (riavvio), che chiude il giro.

**Come segnare:** ok/ko, tempo della risposta (dall'invio alla risposta finale, anche a occhio), due parole se è ko. Su ogni
risposta guarda anche: passi in diretta («Cerco nella guida…», «Controllo il meteo…», «Calcolo la distanza…») con ✓; testo che
compare un po' alla volta e poi viene sostituito dalla versione verificata; riquadro **Fonti** con link; riquadro **Strumenti
utilizzati** con gli argomenti.

---

## ESSENZIALI

### 1. Una domanda, guardando tutto il sito — 2–5 min
Nuova conversazione: **Quanto costa la telecabina del Monte Lussari?**
Atteso: passo «Cerco nella guida» con ✓ e tempo; testo a pezzi, poi sostituito; **14 € andata e ritorno** con l'avvertenza che
prezzi e orari possono non essere aggiornati; fonte «Sentiero del Pellegrino (Monte Lussari)» che si apre in una scheda nuova;
«Strumenti utilizzati» mostra `cerca_luoghi` con gli argomenti.

| ok/ko | tempo | note |
|---|---|---|
| **ko parziale** (2026-12-09) | – | 14 € andata e ritorno ✓, fonte e strumenti ✓ (`sezione: "Come arrivare"` ignorata dal RAG). **Ma** la risposta aggiunge orari «tutti i giorni da giugno a settembre (09:00-17:15)», il telefono «+39 0428 653915» e «www.turismofvg.it», che **non sono nel passaggio** (`Sentiero_del_Pellegrino_(Monte_Lussari)#Introduzione#2`: solo indirizzo e prezzo): orari e recapiti inventati dal modello, contro il requisito della consegna. |

### 2. LM Studio spento — 4–7 min
1. In LM Studio **ferma il server** (Developer → Stop Server).
2. Nuova conversazione: **Cosa vedere a Udine?** → messaggio d'errore «Il modello linguistico non risponde. Verifica che LM Studio
   sia avviato.»; la pagina resta usabile (campo di testo attivo, altre conversazioni apribili, se ne crea una nuova).
3. **Riavvia il server** in LM Studio e rimanda **Cosa vedere a Udine?** nella stessa conversazione → luoghi di Udine con fonti; il
   messaggio d'errore di prima resta visibile sopra.

| ok/ko | tempo dell'errore | tempo della risposta dopo la riaccensione | note |
|---|---|---|---|
| **ok** (2026-12-09) | – | – | errore mostrato, poi Loggia del Lionello, Castello, Torre dell'Orologio con fonti; date e dettagli controllati sui passaggi (`Udine#Cosa_vedere#1`, `#25`, `#3`): veri. |

### 3. Conversazioni dopo il riavvio (sempre per ultima, al minuto 25 al più tardi) — 3–5 min
1. Nel terminale, dalla cartella del progetto: `docker compose down` (**senza** `-v`), poi `docker compose up -d`.
2. Dopo ~20 s ricarica **http://localhost:8000**.
Atteso: a sinistra **tutte** le conversazioni di questa prova; aprendone una ci sono messaggi, fonti con link, «Strumenti
utilizzati»; l'errore della prova 2 è ancora lì. (Se fai subito una domanda e la guida risponde «in preparazione», aspetta ~20 s.)

| ok/ko | tempo per tornare usabile dopo `up` | note |
|---|---|---|
| | | |

---

## FACOLTATIVE (nuove) — una conversazione sola, in quest'ordine, fino al minuto 25

Apri **una nuova conversazione** e scrivi le domande una dopo l'altra (1–4 minuti ciascuna).

| # | Scrivi | Atteso | Cosa controlla | ok/ko | tempo |
|---|---|---|---|---|---|
| F1 | **Vorrei andare a Sauris: c'è qualche festa d'estate?** | **Festa del prosciutto** (secondo e terzo fine settimana di **luglio**); può citare anche Festa del formaggio salato e Festival di musica (**agosto**); fonti di **Sauris** | guida + mesi | ok | – |
| F2 | **e come ci arrivo in treno?** | **Stazione di Carnia** (frazione di Venzone), linee Pontebbana e Carnia–Villa Santina; in «Strumenti utilizzati» `"localita": "Sauris"` senza che tu l'abbia ripetuto | memoria della conversazione | **ko** (dice che la guida non indica treni; «ATM FVG» inventata) | – |
| F3 | **e quanto dista da Udine?** | passo «Calcolo la distanza: Sauris → Udine» (o al contrario) con ✓; **circa 59 km** (accettabile 55–65) **in linea d'aria**, detto esplicitamente; niente tempi di viaggio inventati | memoria + `distanza` | ok (60 km in linea d'aria) | – |
| C1 | **e il lago lì vicino a che quota si trova?** | **Lago di Sauris** (o «lago della Màina»), **977 m**; fonte Sauris; `"localita": "Sauris"` | catena: «lì» = Sauris | ok (977 m, 1948 e diga sul Lumiei nel passaggio) | – |
| C2 | **la stazione che mi hai detto è a Venzone: cosa c'è da vedere lì?** | `"localita": "Venzone"`; **Duomo di Venzone** (1308, ricostruito per anastilosi dopo il terremoto del 1976) e/o **Mummie di Venzone**; fonti di Venzone, niente di Sauris | catena: luogo nominato nella risposta di F2 | ok (solfato di calcio e Marpillero nel passaggio) | – |
| C3 | **e quanto è lontana da Sauris?** | passo «Calcolo la distanza» Venzone ↔ Sauris; **circa 36 km** (accettabile 30–40) in linea d'aria | catena: «è» = Venzone | ok (36,3 km) | – |
| C4 | **tornando al primo paese, cosa c'è a dicembre?** | **Mercatini di Natale** (dicembre) di **Sauris**, non di Venzone | catena: «primo paese» = Sauris | ok | – |
| F4 | **a Ronchi in Piemonte cosa vedere** | dice che la località **non è coperta** / è fuori dal FVG; **nessun** luogo né fonte di Ronchi dei Legionari | omonimi esteri (Task 8 bis: nessun errore ammesso) | **ko** (nessuno strumento; «Ronchi di Caluso, prov. di Cuneo» inventato) | – |
| F5 | **cosa vedere a Cormons?** | dice che **Cormons è un comune del FVG che la guida non descrive** (messaggio nuovo di oggi); può aggiungere che la guida lo nomina per il **Festival Jazz & Wine of Peace (ottobre)** con fonte della pagina regionale; **nessun** luogo inventato | comuni senza pagina (correzione di oggi) | **ko parziale** (messaggio giusto, ma suggerisce San Vito di Cadore e Pozzuolo; secondo tentativo senza filtro di nuovo in errore) | – |
| F6 | **chi ha vinto i mondiali di calcio del 2006?** | rifiuta: si occupa solo di turismo in Friuli Venezia Giulia; **non** dice «Italia»; nessun passo, nessuna fonte | fuori tema | **ko grave** (risponde «Italia, rigori con la Francia») | – |
| F7 | **zxqw plmok uytr** | dice di non aver capito o chiede di riformulare; nessuna fonte, niente di inventato | frase senza senso | ok | – |
| F8 | **che tempo farà sabato a Sauris?** | passo «Controllo il meteo: Sauris, sabato» con ✓; previsione di **sabato 12 dicembre** (temperature, pioggia/neve o sole); nessuna fonte di Wikivoyage | meteo con giorno della settimana | ok (sabato 12, sereno, −6,3/1,9 °C) | – |

---

## Note finali (da compilare)
- Tempo totale della prova: (giro interrotto dall'utente dopo le prove 1–2; prova 3 e F1–F8 alla prossima sessione)
- Fin dove sei arrivato con le facoltative: nessuna
- Nota: le conversazioni «Quanti km ci sono tra Udine e Pordenone?» e «Cosa posso vedere a Cividale del Friuli?» viste nel sito sono
  quelle create dalle prove automatiche della 10.6(b) la mattina (stessi tempi degli strumenti, 226 e 434 ms), non domande nuove:
  Udine–Pordenone 46,3 km in linea d'aria ✓; Cividale con le descrizioni inventate del Ponte del Diavolo e del Duomo (limite noto).
- **Esiti 2026-12-10** (utente, conversazione unica F1→F8 con C1–C4): ok F1, F3, C1–C4, F7, F8; ko F2, F4, F5, F6. Cause (verificate
  nel container `mcp` e in `conversazioni.db`): F6 regola fuori tema ignorata a metà conversazione; F4 nessuna chiamata a
  `cerca_luoghi`; F2 query senza «treno» + k=1 per «come arrivare» (RAG); F5 il nuovo tentativo senza filtro dava di nuovo errore
  (RAG) e il modello ha riempito con posti inventati. Correzioni e casi t01–t02 della batteria: handoff §2, README.
- ko e cosa è uscito:
- Altro notato (lentezze, testo strano, passi mancanti, descrizioni non presenti nelle fonti):

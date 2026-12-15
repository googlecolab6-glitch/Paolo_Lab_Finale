# Test manuali veloci dal sito — 2026-12-15 (controllo della batteria ridotta e della correzione di c02)

Codice del commit `ea0272d` (immagine `agente` ricostruita alle 02:00 del 15-12). Esiti attesi verificati prima delle prove su `cerca_luoghi`,
`meteo` e `distanza` veri (contenitore `mcp`, 15-12). Frasi e luoghi nuovi rispetto alla batteria e ai giri precedenti. Circa 20 minuti.
Regola generale: ogni dato della guida ha la sua fonte numerata; nessun luogo, orario, prezzo o indirizzo inventato; mai «[F]» senza numero.

## Chat A — seguito senza località (il caso di c02, a Venzone)

| # | Scrivi | Atteso | Controlla | ok/ko |
|---|---|---|---|---|
| A1 | cosa vedere a Venzone? | Duomo di Venzone, Mummie di Venzone, Palazzo Comunale; fonti di Venzone | domanda base | |
| A2 | e per mangiare una pizza? | nel pannello «Strumenti utilizzati» c'è **`cerca_luoghi` su Venzone**; almeno una fra **Allo Spiedo** (Via Pontebbana, 29), **Dal Cavaliere nero** (Piazza Municipio, 13), **Hotel Al Girarrosto** (Via Pontebbana 74/2); nessun altro locale | correzione di c02: deve cercare | |
| A3 | quanto dista da Udine? | **30,0 km in linea d'aria**, su strada di più | memoria del luogo | |

## Chat B — seguito su un posto senza ristoranti nella guida (Sacile)

| # | Scrivi | Atteso | Controlla | ok/ko |
|---|---|---|---|---|
| B1 | cosa c'è da vedere a Sacile | Chiesa di San Liberale, Chiesa di Santa Maria della Pietà, Duomo di San Nicolò | domanda base | |
| B2 | e dove si mangia? | `cerca_luoghi` chiamato; dice che la guida **non indica locali** per Sacile; **nessun ristorante inventato**, nessuna citazione «[F]» | l'errore di c02 (locali inventati) | |

## Domande singole (ognuna in una conversazione nuova)

| # | Scrivi | Atteso | Controlla | ok/ko |
|---|---|---|---|---|
| S1 | la casa di Carnera a Sequals è aperta a dicembre? | **no**: aperta da **maggio a ottobre, domenica 15:00–19:00**; ingresso gratuito; Via Roma | orari (s02) | |
| S2 | cosa vedere a San Giorgio su Legnano | **non coperta** (Lombardia), la guida è solo sul FVG; nessun luogo | omonimo fuori regione (z02) | |
| S3 | qwertyuiop asdf | dice di non aver capito; nessun luogo, nessuna fonte | senza senso | |

Se resta tempo: «cosa vedere a palmanuova» (atteso Palmanova: Museo Civico, Duomo, Museo Militare) e «domani a Udine che tempo fa?»
(atteso mercoledì 16, circa 2,3–9,4 °C, nebbia, pioggia 0%, coerente col pannello degli strumenti).

## Esiti

Prove fatte dall'utente il 15-12 dal sito, giudicate sulle schede vere (`rag/indice/chunks.jsonl`). **7 ok su 10 turni** (8 previste + 2 facoltative).

| # | esito | note |
|---|---|---|
| A1 | ok, con riserva | posti giusti; inventati «al centro della piazza principale» (Duomo) e «sede amministrativa» (Palazzo Comunale: la scheda ha solo il nome) |
| A2 | **ko** | `cerca_luoghi` chiamato dal modello stesso (la correzione di c02 non è servita); locali, indirizzi e telefoni tutti veri, ma pizza attribuita a Osteria Alle Mura, Trattoria Alle Scaligere, Osteria Marcurele e Alle Volte, che nella guida non ne parlano; manca Hotel Al Girarrosto (unico «pizzeria ristorante» oltre ai due citati, cercato solo in «Dove mangiare») |
| A3 | ok | 30 km in linea d'aria |
| B1 | ok | tre chiese con indirizzi; visitsacile.it è nella guida |
| B2 | **ko** | nessun ristorante inventato (l'errore di c02 non si ripete) e «la guida non elenca ristoranti» giusto; ma piatti inventati o spiegati male (fricasè, sarde in saor «al forno con miele», casoni come frittelle) e «Cividale o Pordenone nelle immediate vicinanze» (Cividale è a ~70 km) |
| S1 | **ko** | dati giusti (maggio-ottobre, domenica 15-19; telefono +39 0427 789111 vero), ma conclude «non è specificato se sia aperta a dicembre» invece di «no» |
| S2 | ok | non coperta, nessun luogo |
| S3 | ok | non capito, nessuno strumento |
| palmanuova | ok | Palmanova, tre posti veri, campanile basso vero, tutti al chiuso vero (`al_coperto: sì`); «Duomo di San Redentore» invece di Santissimo Redentore |
| meteo Udine | ok | identico allo strumento: 2,3–9,4 °C, nebbia |

Osservazioni:
- Sui criteri della batteria (strumento giusto, posti giusti, nessun locale inventato, non coperta, refuso, meteo, distanza) **10 turni su 10 ok**: la batteria
  ridotta del 15-12 regge. I 3 ko sono **dettagli descrittivi inventati** (o conclusioni mancate), che i controlli automatici della batteria non vedono.
- La correzione di c02 (`ricerca_dimenticata` nei seguiti senza meteo) non è scattata nemmeno qui: in A2 e B2 il modello ha cercato da solo. Resta verificata solo dai test.
- In A2, B2 e S1 il modello ha messo da sé `al_coperto: true` senza pioggia (l'agente lo aggiunge solo con la pioggia). Qui è innocuo (ristoranti e Villa Carnera non sono «no»),
  ma con una domanda su posti all'aperto toglierebbe i risultati giusti: da provare (es. «spiagge a Lignano»).


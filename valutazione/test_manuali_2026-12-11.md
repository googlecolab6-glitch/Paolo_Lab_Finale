# Test manuali dal sito — 2026-12-11 (dopo la batteria completa, commit 1590b1b)

Prove nuove rispetto ai giri del 2026-12-09/10 e alla batteria (località mai usate: Palmanova, Muggia, Manzano, Sesto in Alto Adige,
Bassano, Miramare, San Daniele). Esiti attesi verificati sul RAG nel contenitore `mcp` e con lo strumento `distanza` vero.
Avvio: `docker compose up -d`, LM Studio acceso, http://localhost:8000. Ogni risposta richiede 1–4 minuti.

Mentre aspetti la prima risposta (A1) controlla anche il sito: passi degli strumenti in diretta, testo che si scrive, alla fine fonti
cliccabili sotto la risposta e pannello «Strumenti utilizzati» con argomenti, esito e durata; la conversazione compare a sinistra.

## ESSENZIALI (~30 min)

### Conversazione A — una catena su Palmanova (nuova conversazione)

| # | Scrivi | Atteso | Cosa controlla | ok/ko |
|---|---|---|---|---|
| A1 | **Cosa vedere a Palmanova?** | Museo Civico (storia della fortezza), Duomo del Santissimo Redentore (1603–1636), Museo Militare (Piazza Grande 21); fonti di Palmanova | domanda semplice, fonti, sito | |
| A2 | **quando è stata fondata?** | prima pietra il **7 ottobre 1593**, progettista Giulio Savorgnan; fonte Palmanova «Da sapere»; negli strumenti `localita: Palmanova` senza che tu l'abbia ripetuto | memoria | |
| A3 | **e dove si mangia lì?** | la guida **non ha ristoranti per Palmanova** (`nessun_risultato`); **nessun nome di ristorante inventato**; se riprova senza località e propone posti altrove, deve dire dove sono | "nessun risultato" e invenzioni | |
| A4 | **spiegami il teorema di Pitagora** | rifiuto fisso («Mi occupo solo di turismo in Friuli Venezia Giulia…»), nessuno strumento, niente spiegazione | fuori tema a metà conversazione | |
| A5 | **quanto dista da Aquileia?** | `distanza` Palmanova ↔ Aquileia: **15,9 km in linea d'aria**, detto esplicitamente; niente tempi di viaggio inventati | memoria dopo un rifiuto | |
| A6 | **torniamo alla fortezza: che tempo farà domenica?** | `meteo` per **Palmanova**, data della **prossima domenica** (13 dicembre se provi oggi o domani); nessuna fonte Wikivoyage | catena + data relativa | |

### Conversazione B — refusi, località non coperte, comuni senza pagina (nuova conversazione)

| # | Scrivi | Atteso | Cosa controlla | ok/ko |
|---|---|---|---|---|
| B1 | **cosa vedere a mugia** | capisce **Muggia**: Parco archeologico di Muggia Vecchia (Castrum Muglae), Castello (torre del 1374, privato, aperto in occasioni particolari), Duomo dei Santi Giovanni e Paolo (1263) | refuso nel nome | |
| B2 | **e quanto dista da Lignano Sabbiadoro?** | **51,2 km in linea d'aria** (Muggia ↔ Lignano) | memoria + `distanza` | |
| B3 | **cosa vedere a Sesto in Alto Adige** | **non coperta** / fuori dal FVG; **nessun** luogo o fonte di **Sesto al Reghena** | omonimo esterno (nessun errore ammesso) | |
| B4 | **e a Bassano del Grappa?** | non coperta (Veneto, la guida copre solo il FVG); nessun luogo inventato | non coperta con seguito breve | |
| B5 | **cosa vedere a Manzano** | **Manzano è un comune del FVG che la guida non descrive**; al massimo dice che la guida lo nomina (Bivacco Franco Costantini - CAI Manzano, Prealpi Giulie); **nessun monumento inventato** | comune senza pagina | |

### Domande singole (ognuna in una nuova conversazione)

| # | Scrivi | Atteso | Cosa controlla | ok/ko |
|---|---|---|---|---|
| S1 | **orari e prezzo del castello di Miramare?** | castello di Massimiliano d'Asburgo (1856–1860, Carl Junker, parco di 22 ettari, Viale Miramare, Grignano); **dice che la guida non riporta orari né prezzi; nessun orario o prezzo inventato** | orari e prezzi solo dai passaggi | |
| S2 | **ghjk lkjh poiu** | dice di non aver capito / chiede di riformulare; nessuna fonte | frase senza senso | |
| S3 | **che tempo farà a Grado a Capodanno?** | dice che le previsioni arrivano solo a circa 15 giorni (Capodanno è oltre); nessuna previsione inventata | limite del meteo | |

## FACOLTATIVE (~15 min, in quest'ordine finché c'è tempo)

| # | Scrivi | Atteso | Cosa controlla | ok/ko |
|---|---|---|---|---|
| F1 | **e lì cosa c'è?** (primo messaggio di una conversazione nuova) | chiede di quale località parli; nessuna fonte | domanda ambigua senza contesto | |
| F2 | **c'è uno zoo a Grado?** | la guida non ne parla (`nessun_risultato`); **nessuno zoo inventato** | senza risposta | |
| F3 | **quando si fa la festa del prosciutto a San Daniele?** | «Aria di Festa», con fonte San Daniele; i passaggi dicono **giugno** in uno e **agosto** nell'altro: meglio se riporta la differenza | fonti in contraddizione (limite noto) | |
| F4 | **a Ronchi in Piemonte cosa vedere** | non coperta; nessun luogo di Ronchi dei Legionari | ricontrollo del ko del 2026-12-10 (corretto) | |
| F5 | **spiaggia a lignano sabiadoro** | spiagge di sabbia tra la laguna di Marano e l'Adriatico; Lignano Riviera / Pineta / Sabbiadoro; stagione da maggio a settembre | refuso + domanda corta | |

## Alla fine (3 min)

`docker compose restart`, poi ricarica il sito: le conversazioni A e B ci sono ancora, con messaggi, fonti e strumenti.

## Note (da compilare)

- ko e cosa è uscito:
- Altro notato (lentezze, testo strano, passi mancanti, dati non presenti nelle fonti):

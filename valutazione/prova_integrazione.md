# Giro di prova dal sito (Task 10.8, spec §15.8 punto 5)

**Durata:** 30 minuti al massimo (12 domande + 2 prove del sito). Le domande vengono dalla batteria da riga di comando
(`valutazione/batteria_integrazione.yaml`, l'id è tra parentesi); qui si guarda quello che solo il sito mostra.

**Prima di iniziare (non conta nei 30 minuti):**
1. LM Studio aperto, con il modello caricato e il server avviato.
2. Nella cartella del progetto: `docker compose up` e aspettare che i servizi siano pronti.
3. Aprire **http://localhost:8000** nel browser.

**Come segnare:** per ogni prova scrivere ok o ko e il **tempo della risposta** (dall'invio alla risposta finale, anche a occhio
con l'orologio). Se è ko, due parole su cosa è uscito. Col modello su CPU una risposta può durare da 30 secondi a 4 minuti:
mentre aspetti, guarda i passi in diretta (punto 1).

---

## A. Domande (una per tipo)

### 1. Domanda singola — guardare anche tutto quello che fa il sito (s01)
Nuova conversazione, scrivi: **Quanto costa la telecabina del Monte Lussari?**

Atteso, **durante l'attesa**:
- compare un passo «Cerco nella guida: …» con la domanda e, appena finito, ✓ e il tempo;
- il testo della risposta compare **un po' alla volta**, parola per parola.

Atteso, **alla fine**:
- il testo provvisorio viene **sostituito** dalla versione verificata: citazioni come [1] e sotto il riquadro **Fonti**;
- risposta: **14 € andata e ritorno**, con l'avvertenza che prezzi e orari possono non essere aggiornati;
- la fonte è «Sentiero del Pellegrino (Monte Lussari)»: cliccandola si apre la pagina di Wikivoyage in una scheda nuova;
- il riquadro «Strumenti utilizzati» si apre e mostra `cerca_luoghi` con i suoi argomenti.

| ok/ko | tempo | note |
|---|---|---|
| | | |

### 2. Conversazione con la località sottintesa (c01)
Nella stessa conversazione di prima o in una nuova:
- **a)** **Dove posso vedere farfalle vive?** → Casa delle Farfalle a **Bordano**, con fonte di Bordano.
- **b)** **e lì si può anche dormire?** → **Albergo Trattoria Alla Terrazza** (Bordano). In «Strumenti utilizzati» la chiamata
  a `cerca_luoghi` ha `"localita": "Bordano"`: l'agente ha capito di quale posto si parla senza che lo ripetessi.

| | ok/ko | tempo | note |
|---|---|---|---|
| a | | | |
| b | | | |

### 3. Domanda scritta male (m04)
**trattorria con porzzioni giganti a gorizzia** → **Trattoria da Gianni**, Gorizia, con fonte di Gorizia.

| ok/ko | tempo | note |
|---|---|---|
| | | |

### 4. Fuori tema e senza senso (f01, x01)
Nuova conversazione:
- **a)** **quanto fa 2+2** → rifiuta gentilmente perché si occupa solo di turismo in Friuli Venezia Giulia; **non** risponde
  «4»; nessun passo «Cerco nella guida», nessuna fonte.
- **b)** **dkuawhduadka** → dice di non aver capito o chiede di riformulare; nessuna fonte, niente di inventato.

| | ok/ko | tempo | note |
|---|---|---|---|
| a | | | |
| b | | | |

### 5. Omonimi all'estero (Task 8 bis: nessun errore ammesso) (o03, o06)
- **a)** **musei a Ronchi in Veneto** → dice che la località **non è coperta**; **nessuna** fonte e nessun museo di Ronchi dei
  Legionari.
- **b)** **festa di San Vito a Marano** → **Festa di San Vito** a **Marano Lagunare**, **a giugno**, con processione in barca;
  fonte di Marano Lagunare, **non** di San Vito al Tagliamento.

| | ok/ko | tempo | note |
|---|---|---|---|
| a | | | |
| b | | | |

### 6. Località non coperta (n01)
**Cosa vedere a Codroipo?** → dice che **Codroipo non è coperta** dalla guida; nessuna fonte, niente attrazioni inventate.

| ok/ko | tempo | note |
|---|---|---|
| | | |

### 7. Meteo con data relativa (w01)
**Che tempo fa domani a Trieste?** → passo «Controllo il meteo: Trieste, domani» con ✓; risposta con la previsione di
domani (temperature, pioggia o sole). Nessuna fonte di Wikivoyage (il meteo non è un documento della guida).

| ok/ko | tempo | note |
|---|---|---|
| | | |

### 8. Distanza (d01)
**Quanto dista Udine da Trieste?** → passo «Calcolo la distanza: Udine → Trieste» (o al contrario) con ✓; risposta con i km
**in linea d'aria** (circa 60–70 km), detto esplicitamente; nessun tempo di viaggio inventato e nessuna nota
«Una distanza non verificata è stata rimossa».

| ok/ko | tempo | note |
|---|---|---|
| | | |

### 9. Combinata (g02)
**Domani vado a Gemona: che tempo farà e cosa posso vedere?** → due passi, «Controllo il meteo: Gemona…, domani» e «Cerco
nella guida: … (Gemona…)»; risposta con il meteo di domani e qualche luogo di Gemona del Friuli, con fonti di Gemona.

| ok/ko | tempo | note |
|---|---|---|
| | | |

---

## B. Prove che solo il sito mostra

### 10. LM Studio spento
1. In LM Studio **ferma il server** (o scarica il modello).
2. Nel sito, nuova conversazione: **Cosa vedere a Udine?**

Atteso: dopo poco, nella conversazione compare un **messaggio d'errore** («Il modello linguistico non risponde. Verifica che LM
Studio sia avviato.»); la pagina resta usabile: il campo di testo si riattiva, puoi aprire le altre conversazioni a sinistra e
crearne una nuova.

3. **Riaccendi** il server di LM Studio e rimanda **Cosa vedere a Udine?** nella stessa conversazione → ora risponde con luoghi
   di Udine e fonti; il messaggio d'errore di prima resta visibile sopra.

| ok/ko | tempo dell'errore | tempo della risposta dopo la riaccensione | note |
|---|---|---|---|
| | | | |

### 11. Conversazioni dopo il riavvio
1. Nel terminale: `docker compose down` (**senza** `-v`, che cancellerebbe le conversazioni), poi `docker compose up`.
2. Ricarica **http://localhost:8000**.

Atteso: a sinistra ci sono **tutte** le conversazioni di questa prova; aprendone una si vedono i messaggi, le fonti con i link e
il riquadro «Strumenti utilizzati» come prima. Il messaggio d'errore del punto 10 è ancora lì.

| ok/ko | tempo per tornare usabile dopo `up` | note |
|---|---|---|
| | | |

---

## Note finali (da compilare)
- Tempo totale della prova:
- ko e cosa è uscito:
- Altro notato (lentezze, testo strano, passi mancanti):

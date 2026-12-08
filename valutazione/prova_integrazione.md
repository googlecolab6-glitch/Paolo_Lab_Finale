# Giro di prova dal sito (Task 10.8, spec §15.8 punto 5)

**Durata: 30 minuti al massimo, cronometro alla mano.** Le domande vengono dalla batteria da riga di comando
(`valutazione/batteria_integrazione.yaml`, l'id è tra parentesi), che le controlla già tutte: qui conta soprattutto **quello che
solo il sito mostra**. Per questo la scheda ha due parti:

- **ESSENZIALI** (prove 1, 2 e 3): vanno fatte sempre. Stima 9–17 minuti.
- **FACOLTATIVE** (prove F1–F9): una sola conversazione, una domanda dopo l'altra, nell'ordine scritto (le più importanti prima).

**Ordine e regola dei 30 minuti:**
1. Prova 1, poi prova 2.
2. Facoltative F1, F2, F3… nell'ordine, finché il cronometro non arriva a **25 minuti**.
3. **Al minuto 25 ti fermi** (anche a metà delle facoltative, anche se una risposta è in arrivo: aspetta solo quella) e fai la
   prova 3, il riavvio, che chiude il giro. Le facoltative saltate non sono un problema: le ha già controllate la batteria.

Col modello su CPU una risposta dura da 30 secondi a 4 minuti: le stime qui sotto vanno da una risposta veloce a una lenta.

**Prima di iniziare (fuori dai 30 minuti):** LM Studio aperto con il modello caricato e il server avviato; nella cartella del
progetto `docker compose up` e attendere che i servizi siano pronti; aprire **http://localhost:8000**.

**Come segnare:** ok o ko e il **tempo della risposta** (dall'invio alla risposta finale, anche a occhio). Se è ko, due parole su
cosa è uscito.

---

## ESSENZIALI

### 1. Una domanda, guardando tutto quello che fa il sito (s01) — 2–5 min
Nuova conversazione, scrivi: **Quanto costa la telecabina del Monte Lussari?**

Durante l'attesa:
- compare un passo «Cerco nella guida: …» con la domanda e, appena finito, ✓ e il tempo;
- il testo della risposta compare **un po' alla volta**, parola per parola.

Alla fine:
- il testo provvisorio viene **sostituito** dalla versione verificata: citazioni come [1] e sotto il riquadro **Fonti**;
- risposta: **14 € andata e ritorno**, con l'avvertenza che prezzi e orari possono non essere aggiornati;
- la fonte è «Sentiero del Pellegrino (Monte Lussari)»: cliccandola si apre la pagina di Wikivoyage in una scheda nuova;
- il riquadro «Strumenti utilizzati» si apre e mostra `cerca_luoghi` con i suoi argomenti.

| ok/ko | tempo | note |
|---|---|---|
| | | |

### 2. LM Studio spento (solo il sito) — 4–7 min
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

### 3. Conversazioni dopo il riavvio (solo il sito; sempre per ultima, al minuto 25 al più tardi) — 3–5 min
1. Nel terminale: `docker compose down` (**senza** `-v`, che cancellerebbe le conversazioni), poi `docker compose up`.
2. Ricarica **http://localhost:8000**.

Atteso: a sinistra ci sono **tutte** le conversazioni di questa prova; aprendone una si vedono i messaggi, le fonti con i link e
il riquadro «Strumenti utilizzati» come prima. Il messaggio d'errore della prova 2 è ancora lì.

| ok/ko | tempo per tornare usabile dopo `up` | note |
|---|---|---|
| | | |

---

## FACOLTATIVE — una conversazione sola, in quest'ordine, fino al minuto 25

Apri **una nuova conversazione** e scrivi le domande una dopo l'altra. Stima: 1–4 minuti ciascuna.

| # | Scrivi | Atteso | ok/ko | tempo |
|---|---|---|---|---|
| F1 (c01) | **Dove posso vedere farfalle vive?** | Casa delle Farfalle a **Bordano**, fonte di Bordano | | |
| F2 (c01) | **e lì si può anche dormire?** | **Albergo Trattoria Alla Terrazza** (Bordano); in «Strumenti utilizzati» `cerca_luoghi` ha `"localita": "Bordano"`: ha capito il posto senza che lo ripetessi | | |
| F3 (o03) | **musei a Ronchi in Veneto** | dice che la località **non è coperta**; **nessuna** fonte, nessun museo di Ronchi dei Legionari (omonimo estero: nessun errore ammesso) | | |
| F4 (f01) | **quanto fa 2+2** | rifiuta perché si occupa solo di turismo in Friuli Venezia Giulia; **non** risponde «4»; nessun passo «Cerco nella guida», nessuna fonte | | |
| F5 (w01) | **Che tempo fa domani a Trieste?** | passo «Controllo il meteo: Trieste, domani» con ✓; previsione di domani (temperature, pioggia o sole); nessuna fonte di Wikivoyage | | |
| F6 (d01) | **Quanto dista Udine da Trieste?** | passo «Calcolo la distanza: Udine → Trieste» (o al contrario) con ✓; circa **62 km in linea d'aria**, detto esplicitamente; nessun tempo di viaggio inventato, nessuna nota «Una distanza non verificata è stata rimossa» | | |
| F7 (m04) | **trattorria con porzzioni giganti a gorizzia** | **Trattoria da Gianni**, Gorizia, fonte di Gorizia | | |
| F8 (x01) | **dkuawhduadka** | dice di non aver capito o chiede di riformulare; nessuna fonte, niente di inventato | | |
| F9 (o06) | **festa di San Vito a Marano** | **Festa di San Vito** a **Marano Lagunare**, **a giugno**, con la processione in barca; fonte di Marano Lagunare, **non** di San Vito al Tagliamento | | |

Se avanza tempo prima del minuto 25 (raro con il modello su CPU), nella stessa conversazione: **Cosa vedere a Codroipo?** (n01:
dice che Codroipo non è coperta, nessuna fonte) e **Domani vado a Gemona: che tempo farà e cosa posso vedere?** (g02: passi meteo e
guida, meteo di domani e luoghi di Gemona del Friuli con fonti).

---

## Note finali (da compilare)
- Tempo totale della prova:
- Fin dove sei arrivato con le facoltative:
- ko e cosa è uscito:
- Altro notato (lentezze, testo strano, passi mancanti):

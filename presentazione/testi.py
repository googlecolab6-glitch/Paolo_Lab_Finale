"""Che cosa dire per ogni slide, nell'ordine delle slide: finisce nelle note del PowerPoint (in presentazione le vede solo chi parla).
«Se chiedono» = risposte pronte alle domande più probabili."""
from numeri import N

TESTI = [
    # 1 titolo
    "Presentiamo un assistente di viaggio per il Friuli Venezia Giulia (traccia B): gli si scrive in italiano e aiuta a organizzare una gita. "
    "Il gruppo: Elia ha curato documenti e ricerca, Giacomo agente e strumenti, Simone sito, back end e Docker. Ordine: prima il sito e "
    "l'architettura, poi la ricerca nei documenti, poi l'agente, infine le verifiche e una dimostrazione dal vivo.",
    # 2 che cosa fa
    "Una domanda vera: sabato vado a Trieste, cosa faccio se piove, e quanto dista Muggia? Servono tre strumenti: le previsioni (pioggia al 92%), "
    "la guida di Wikivoyage, chiedendo solo posti al chiuso, e la distanza. Ogni luogo ha un numero che porta alla fonte. Se una cosa non è nella "
    "guida lo dice; le domande fuori tema le rifiuta, quelle ambigue chiede di precisarle. Il modello linguistico gira sul nostro computer: a Internet "
    "va solo il nome del posto per il meteo.",
    # 3 architettura
    "Un comando, docker compose up, avvia quattro servizi. Il browser parla solo con «web», che ha la pagina, le API e il database delle "
    "conversazioni. Web chiama l'agente con HTTP; l'agente chiama il modello in LM Studio e il server degli strumenti con il protocollo MCP. Il server "
    "MCP legge i passaggi da Qdrant, il database vettoriale, e chiede meteo e coordinate a Open-Meteo. LM Studio resta fuori da Docker per usare tutto "
    "il computer; dai container si raggiunge come host.docker.internal. "
    "Se chiedono perché servizi separati: ciascuno si cambia o si riavvia da solo, e ognuno di noi lavorava sul suo.",
    # 4 front end
    "Il sito è HTML, CSS e JavaScript senza framework: niente da compilare, file serviti direttamente dal back end. Le risposte arrivano in Markdown; "
    "la libreria marked le trasforma in HTML e DOMPurify toglie qualsiasi script, così un testo non può eseguire codice nella pagina. Sotto ogni "
    "risposta: le fonti come schede, il pulsante Mostra ragionamento e il pannello Strumenti utilizzati con argomenti, esito e durata. "
    "Se chiedono che cos'è il ragionamento: non è il pensiero interno del modello (Qwen3 lo scrive in inglese e si contraddice), ma un riassunto in "
    "italiano costruito dal codice a partire da strumenti, fonti e citazioni tolte; per questo dice solo ciò che è successo davvero.",
    # 5 streaming
    "Su un portatile senza scheda grafica una risposta richiede da due a qualche minuto, quindi mostriamo il lavoro mentre avviene. Prima compare "
    "«Sto pensando…» con il cronometro; quando il modello scrive, la bozza appare già formattata, con bordo tratteggiato. Due cose da sapere. Uno: il "
    "testo finale può essere diverso da quello visto scorrere, ed è voluto, perché citazioni, distanze e orari si possono controllare solo sulla "
    "risposta completa; nel database si salva solo la versione verificata. Due: a volte la bozza si ferma e si aspetta; vuol dire che un controllo ha "
    "trovato un problema e il modello sta riscrivendo, e la nuova versione arriva tutta insieme alla fine. Tecnica: server-sent events, un flusso di "
    "eventi HTTP in una sola direzione; l'ultimo evento contiene la risposta verificata.",
    # 6 back end
    "Il back end è FastAPI. Quando arriva una domanda: controlla che la conversazione esista, legge gli ultimi 20 messaggi, salva subito la domanda "
    "(così non va persa se qualcosa si rompe), chiama l'agente e gira gli eventi al browser. La risposta si salva prima di mandare l'ultimo evento, "
    "così quando la pagina rilegge la conversazione la trova. Ogni guasto diventa un messaggio leggibile: agente non raggiungibile, modello spento, "
    "tempo scaduto. Il tempo massimo vale fra un evento e il successivo, 660 secondi, perché una risposta lunga non è un guasto. Se l'utente chiude la "
    "pagina, la connessione con l'agente si chiude e non resta nulla a metà. Gli stessi formati sono quelli del contratto 2.",
    # 7 database
    "Le conversazioni stanno in SQLite, un unico file su un volume Docker: restano dopo il riavvio. Due tabelle: conversazioni e messaggi, una "
    "conversazione ha molti messaggi; eliminandola si eliminano anche i suoi messaggi. Fonti, strumenti e citazioni scartate si salvano come JSON, "
    "controllato con gli stessi modelli dei contratti. L'agente riceve solo la cronologia della conversazione aperta, quindi le conversazioni non si "
    "mescolano. Le funzioni in più: rinomina, eliminazione con conferma, conversazioni fissate in alto, pagina iniziale con quattro domande d'esempio. "
    "Se chiedono perché non PostgreSQL: per un prototipo con un utente alla volta un file basta, e non serve un altro servizio.",
    # 8 avvio
    "Per partire basta docker compose up. L'indice dei documenti, con i vettori già calcolati, è nella repository: all'avvio si carica in Qdrant "
    "senza ricalcolare nulla; il primo avvio scarica solo il modello bge-m3. Tempi misurati su un portatile senza GPU: 191 secondi per costruire le "
    "immagini, sito pronto in 10, ricerca pronta in 94 al primo avvio e in 21 ai successivi. Guasti provati: con LM Studio spento compare un messaggio "
    "nella conversazione e la pagina resta usabile; con l'agente fermo lo stesso; dopo il riavvio le conversazioni ci sono ancora. "
    "L'unico prerequisito oltre a Docker è LM Studio con Qwen3 8B caricato e contesto di almeno 8192 token.",
    # 9 corpus
    "La fonte è Wikivoyage in italiano: una copia completa del primo novembre 2026, salvata, così l'indice si può rifare anche senza rete. Abbiamo "
    "tenuto le pagine che dichiarano il Friuli Venezia Giulia, più quelle con coordinate dentro il confine reale della regione: 134 località. Poi: "
    "via il codice delle pagine wiki, conservando orari, prezzi e coordinate; aggiunti i mesi degli eventi e se un luogo è al chiuso; tolti i "
    "doppioni. L'aeroporto era copiato in 59 pagine: due schede sono lo stesso luogo se hanno lo stesso nome e distano meno di 100 metri. "
    "Restano 3351 passaggi, ognuno con località, sezione e indirizzo della pagina, che servono per filtrare e per citare (licenza CC BY-SA). "
    "Se chiedono perché il dump e non l'API: è riproducibile, una sola lettura, e la data è fissa.",
    # 10 passaggi
    "I documenti vanno divisi in passaggi, i chunk. Due regole. Una scheda, cioè un luogo con nome, descrizione, orari e indirizzo, resta intera: "
    "spezzarla separerebbe il nome dagli orari. Il testo libero si taglia a 250 parole al massimo, che per bge-m3 sono circa 425 token: sul "
    "paragrafo, poi sulla frase, mai fra due sezioni, e le ultime frasi si ripetono nel passaggio dopo. Perché 250: un passaggio corto parla di una "
    "cosa sola e si trova con precisione, ma è abbastanza lungo da avere senso da solo; e tre passaggi occupano circa 1.300 token sugli 8192 del "
    "modello, che servono anche per istruzioni, conversazione e risposta. In testa a ogni passaggio c'è «Località › Sezione». "
    "Se chiedono perché parole e non token: le parole si contano senza il modello; il rapporto è circa 1,7 token per parola.",
    # 11 bge-m3
    "Per confrontare domanda e passaggi li trasformiamo in numeri con bge-m3. Da un solo calcolo escono due rappresentazioni. Il vettore denso, 1024 "
    "numeri, rappresenta il significato: «dove si mangia» è vicino a «trattoria» anche senza parole in comune (misurato con bge-m3: coseno 0,50 con una frase su una trattoria, contro 0,46 spiaggia, 0,43 museo, 0,37 castello). I pesi sparsi danno un peso a ogni "
    "parola e servono per i nomi propri, come Terrano o Barcolana. Motivi della scelta: lavora bene in italiano, fa la ricerca ibrida da solo senza un "
    "secondo modello, legge fino a 8192 token (il nostro passaggio più lungo ne ha circa 1.450) e gira in locale nel container, su processore: "
    "codificare una domanda richiede circa 0,3 secondi.",
    # 12 ricerca
    "La ricerca, cioè lo strumento cerca_luoghi, ha quattro passi. Capire: corregge gli errori di battitura e ricava dalla domanda località, sezione "
    "e mese. Filtrare: in Qdrant per località (con i quartieri), sezione, raggio, mese, al chiuso. Punteggio: somiglianza di significato, più 0,3 "
    "volte i pesi delle parole esatte, più 0,2 per le parole rare della domanda presenti nel passaggio. Decidere: sotto 0,48 risponde «nessun "
    "risultato», perché un passaggio fuori tema invita il modello a inventare; restituisce 1 passaggio se la domanda è precisa (un orario, un "
    "prezzo), 3 se c'è da scegliere. La ricerca è esatta, non approssimata: con 3351 passaggi confrontarli tutti costa poco. Tempo: 0,33 secondi di "
    "mediana, 0,55 nel 95% dei casi.",
    # 13 refusi
    "Chi scrive dal telefono sbaglia, quindi la ricerca regge gli errori: gli esempi sono risposte vere dello strumento. Il rischio opposto è "
    "correggere troppo: Arta in Grecia non deve diventare Arta Terme, Ronchi in Veneto non è Ronchi dei Legionari; in questi casi lo strumento dice "
    "che il luogo non è nella guida. Per i comuni senza pagina, come Cormons, restituisce i passaggi che li nominano con un avviso. La correzione "
    "si applica solo se il candidato è uno solo; se il dubbio resta risponde «Forse: …» e lascia decidere.",
    # 14 risultati ricerca
    "La ricerca è misurata con domande di cui conosciamo il passaggio giusto. Barra chiara: solo il significato. Barra scura: la ricerca completa. "
    "La misura è la quota di domande con il passaggio giusto al primo posto. Sul set ufficiale, il più difficile, si passa dal 42 al 63%; con errori "
    "di battitura dall'80 all'87%; con il luogo scritto nel testo e con errori dal 74 al 91%. E riconosce 14 domande su 16 a cui la guida non "
    "risponde. Onestà: pesi e soglia sono tarati sul set ufficiale, quindi quello non è una verifica indipendente; gli altri gruppi servono a "
    "controllare che le regole valgano anche altrove. Le domande che sbaglia sono soprattutto lunghe, con più richieste insieme.",
    # 15 strumenti
    "Gli strumenti stanno su un server MCP, un protocollo standard: l'agente chiede l'elenco, con descrizioni e parametri tipizzati, e li chiama. Tre "
    "strumenti, un unico formato di errore: errore, messaggio e suggerimenti, così l'agente li tratta tutti allo stesso modo e nessuna eccezione esce "
    "dallo strumento. I calcoli non li fa il modello. Per «sabato» il modello passa la parola e la data la calcola lo strumento, con il fuso di Roma. "
    "Le distanze vengono dalla formula dell'emisenoverso sulle coordinate, in linea d'aria, e lo diciamo sempre. "
    "Se chiedono del meteo: usa Open-Meteo, con un tempo massimo esplicito; copre da oggi a 15 giorni.",
    # 16 contratti
    "Per lavorare in tre in parallelo abbiamo fissato per primi i formati con cui i pezzi si parlano. Contratto 1: il risultato della ricerca "
    "(id, testo, località, sezione, URL, punteggio) e il formato di errore comune. Contratto 2: che cosa si scambiano sito e agente (messaggio e "
    "cronologia; risposta, fonti, strumenti, errore). Sono modelli Pydantic scritti una volta e importati da tutti, con esempi JSON e test che "
    "controllano che ogni parte li rispetti. Un agente finto, che risponde con gli esempi, ha permesso di costruire il sito prima dell'agente vero.",
    # 17 ciclo
    "L'agente è un ciclo scritto a mano, un solo for, senza framework come LangGraph: ogni passaggio si legge e si spiega. Prima un controllo: la "
    "domanda è in tema? Se due voti di fila dicono di no, risposta fissa di rifiuto. Poi il modello decide: risponde, oppure chiede uno strumento; "
    "lo eseguiamo e gli diamo il risultato, errori compresi. Si ferma in due soli modi: il modello risponde senza chiedere strumenti, oppure finiscono "
    "i sei giri e una risposta fissa invita a dividere la domanda, così non resta mai bloccato. L'agente non ha memoria: la conversazione gliela "
    "manda il sito ogni volta. Modello: Qwen3 8B in LM Studio, che supporta la chiamata di strumenti, temperatura 0,2.",
    # 18 passo per passo
    "Ecco la domanda di prima, dentro l'agente. Il modello chiede il meteo per Trieste con la parola «sabato»; poi cerca nella guida i posti al "
    "chiuso; poi la distanza da Muggia. Ogni risultato della guida riceve un'etichetta breve, F1, F2, perché i modelli piccoli ricopiano male gli id "
    "lunghi. Il modello scrive la bozza citando le etichette; il codice controlla che esistano, costruisce le fonti dai risultati veri e rinumera in "
    "1, 2. Tutto questo si vede nel sito, nel pannello Strumenti utilizzati.",
    # 19 controlli
    "Un modello da 8 miliardi di parametri segue le istruzioni quasi sempre, non sempre; un controllo nel codice vale ogni volta. Le citazioni che non "
    "corrispondono a un passaggio del turno si tolgono. Le distanze che nessuno strumento ha calcolato si tolgono. Orari, indirizzi e «gratuito» si "
    "confrontano con il testo della guida. Se il modello propone luoghi senza aver cercato, la bozza si butta e la ricerca la fa partire il codice. "
    "Se un luogo non è nella guida, risposta fissa. Se il problema è grave, una sola riscrittura, e si tiene la versione con meno errori. "
    "Se chiedono perché non solo il prompt: lo abbiamo provato; le regole nel prompt ci sono, ma i test mostravano che non bastavano.",
    # 20 casi di prova
    N["casi"],
    # 21 verifiche
    N["verifiche"],
    # 22 limiti
    N["limiti"],
    # 23 demo
    "Ora la dimostrazione. Facciamo partire la domanda subito, perché la risposta richiede qualche minuto, e intanto rispondiamo alle domande. "
    "In sintesi: ogni informazione sui luoghi ha la sua fonte, il codice controlla quello che il modello scrive, e tutto parte con un comando, in "
    "locale. Grazie.",
]

# Assistente di viaggio per il Friuli Venezia Giulia

> **Bozza** (aggiornata 2026-11-30). Le sezioni con _TODO_ si completano man mano che il progetto avanza.

Prototipo di assistente agentico che aiuta il turista a organizzare una visita o un fine settimana in Friuli Venezia
Giulia: luoghi da visitare, come arrivare, dove mangiare, tenendo conto del meteo e delle distanze tra le località.

Progetto finale del corso ITS Alto Adriatico, traccia B.

Repository del gruppo: https://github.com/googlecolab6-glitch/Paolo_Lab_Finale. La parte RAG si sviluppa sul ramo
`feature_rag` (pacchetto Python in `rag/`).

## Architettura

| Componente | Descrizione |
|---|---|
| Modello linguistico | Eseguito in locale con LM Studio, endpoint compatibile con l'API OpenAI |
| Agente | Ciclo modello ↔ strumenti con condizione di arresto e numero massimo di iterazioni |
| Server MCP | Espone gli strumenti `cerca_luoghi`, `meteo`, `distanza` |
| Recupero documentale (RAG) | Pagine di Wikivoyage in italiano, divise in chunk con metadati e indicizzate in Qdrant |
| Interfaccia web | Elenco delle conversazioni a sinistra, conversazione selezionata a destra |
| Database delle conversazioni | Persistente su volume Docker |

_TODO: diagramma e tecnologie scelte per ogni componente._

## Gruppo

| Ruolo | Responsabilità | Membro |
|---|---|---|
| Agente e strumenti | grafo dell'agente, istruzioni, server MCP, `meteo`, `distanza` | _TODO_ |
| Documenti e retrieval | acquisizione, pulizia, chunking, metadati, embedding, indicizzazione, `cerca_luoghi` | _TODO_ |
| Applicazione | interfaccia web, database delle conversazioni, integrazione con l'agente, Docker Compose | _TODO_ |

## Prerequisiti

- Docker con Docker Compose
- LM Studio con un modello caricato e il server locale attivo
- _TODO: modelli richiesti, risorse minime (RAM, disco), tempi di ingestion_

## Configurazione

Copiare `.env.example` in `.env` e impostare i valori.

_TODO: elenco delle variabili (endpoint LM Studio, nome del modello, parametri del retrieval...)._

## Ingestion dei documenti

Il corpus si costruisce dal dump di Wikivoyage in italiano del 01-11-2026
(`itwikivoyage-20261101-pages-articles.xml.bz2`), filtrando le pagine del Friuli Venezia Giulia. Il dump è fisso per
rendere il corpus riproducibile: lo script lo scarica da un mirror dei dump Wikimedia
(`https://ftp.acc.umu.se/mirror/wikimedia.org/dumps/itwikivoyage/20261101/itwikivoyage-20261101-pages-articles.xml.bz2`;
il sito ufficiale e archive.org non conservano più il dump completo) e ne verifica lo SHA-256
`18c89b359819cf36d0ceb82934d9f1853464d478a6048dd0adfb63cbe2c081fc`.
L'ingestion è un comando separato da `docker compose up`; i modelli di embedding e reranking si scaricano al primo
avvio in un volume Docker.

_TODO: comandi; passaggi (download, filtro, pulizia, chunking, embedding, indicizzazione); durata indicativa._

## Avvio

```bash
docker compose up
```

_TODO: indirizzo dell'interfaccia, verifica che tutto sia partito._

## Strumenti MCP

### `cerca_luoghi`

Ricerca nei passaggi di Wikivoyage. Funziona in modo autonomo: per la ricerca "vicino a" usa le coordinate già
presenti nel corpus e non dipende da altri strumenti.

**Parametri**

| Parametro | Tipo | Obbligatorio | Descrizione |
|---|---|---|---|
| `query` | stringa | sì | testo della richiesta |
| `localita` | stringa | no | filtro per località; accetta alias, nomi locali e refusi (es. `Trst` → Trieste); se manca si cerca nel testo della domanda |
| `sezione` | stringa | no | filtro per sezione, da un elenco chiuso (es. `Cosa vedere`, `Come arrivare`, `Dove mangiare`, `Eventi e feste`) |
| `vicino_a` | stringa | no | nome di una località del corpus: si cercano i passaggi entro `raggio_km` dalle sue coordinate |
| `raggio_km` | numero | no | raggio per `vicino_a`, predefinito 10 |
| `mese` | intero 1–12 | no | filtro per gli eventi |
| `al_coperto` | `sì` / `no` | no | `sì` = solo luoghi classificati al coperto (musei, chiese, ristoranti...), `no` = solo all'aperto; assente = nessun filtro |
| `k` | intero | no | numero di risultati, predefinito 5, massimo 20 |

**Risultato** (esempio)

```json
{
  "risultati": [
    {
      "id": "Cividale_del_Friuli#Cosa_vedere#3",
      "tipo": "scheda",
      "nome": "Tempietto longobardo",
      "testo": "Cividale del Friuli › Cosa vedere\n...",
      "localita": "Cividale del Friuli",
      "sezione": "Cosa vedere",
      "sottosezione": null,
      "fonte": "Cividale del Friuli",
      "url": "https://it.wikivoyage.org/wiki/Cividale_del_Friuli",
      "punteggio": 0.82,
      "lat": 46.0951,
      "lon": 13.4331,
      "coordinate_approssimative": false,
      "info": { "orari": "...", "prezzo": "..." },
      "al_coperto": "sì",
      "citata_in": []
    }
  ]
}
```

- `id` è stabile e identifica il passaggio: l'agente lo usa per citare la fonte, il revisore lo confronta con i
  risultati del turno.
- `tipo` vale `scheda` (singolo luogo, con `nome` e `info`) oppure `testo` (testo libero della sezione).
- `info` contiene solo i campi presenti nella fonte (orari, prezzo, telefono...).
- `coordinate_approssimative` è `true` quando la scheda non ha coordinate proprie e usa quelle della località.
- `citata_in` elenca le altre pagine in cui compare la stessa scheda. Se si filtra per una di queste, `localita`, `fonte` e
  `url` sono quelli della pagina chiesta.
- `fonte` è il titolo della pagina a cui porta `url`: per gli eventi presi dalla pagina regionale è diverso da `localita`.
- `punteggio` serve solo a ordinare i risultati della stessa ricerca, non a confrontare ricerche diverse.
- `al_coperto` vale `sì`, `no` o `non so` (classificazione dal tipo di scheda e da parole chiave nel nome).
- I passaggi della sezione `Eventi e feste` hanno anche `mesi` (lista di interi). Gli eventi della pagina regionale
  che riguardano un paese senza pagina restano della pagina regionale, ma hanno le coordinate vere del paese e un
  dettaglio di posizione nel testo (es. "Osoppo (UD), a 25 km da Udine, a 3 km da Trasaghis").

**Errori** (restituiti come risposta strutturata, non come eccezione)

```json
{ "errore": "localita_non_coperta", "messaggio": "...", "suggerimenti": ["..."] }
```

| Codice | Quando |
|---|---|
| `localita_non_coperta` | `localita` o `vicino_a` non è nel corpus; `suggerimenti` riporta eventuali nomi simili |
| `nessun_risultato` | nessun passaggio supera la soglia di pertinenza |
| `sezione_non_valida` | `sezione` non è nell'elenco; il messaggio riporta le sezioni ammesse |
| `parametri_non_validi` | tipi o valori fuori intervallo (es. `k` > 20, `mese` > 12) |
| `indice_mancante` | l'ingestion non è ancora stata eseguita; il messaggio indica il comando da lanciare |

### `meteo`

| | |
|---|---|
| Parametri | `localita`, `data` |
| Risultato | temperatura minima e massima, probabilità di precipitazione, descrizione sintetica |
| Errori | località non individuata dal geocoding; data passata o oltre l'orizzonte di previsione; servizio non raggiungibile o in timeout |

### `distanza`

| | |
|---|---|
| Parametri | `da`, `a` (nomi di località) |
| Fonte delle coordinate (proposta) | `rag/dati/comuni_fvg.json`: tutti i comuni del FVG con coordinate e provincia, condiviso con il RAG |
| Risultato | distanza in linea d'aria in km, calcolata dal codice a partire dalle coordinate |
| Errori | località non individuata |

## Interfacce tra i componenti

- **Principio:** ogni strumento funziona in modo autonomo; i collegamenti tra strumenti sono miglioramenti successivi.
- **Grafo dell'agente (proposta):** START → router → agente → revisore → END. L'agente invoca `cerca_luoghi` e gli
  altri strumenti.
- **Citazione delle fonti:** l'agente cita i passaggi con il loro `id` (es. `[Cividale_del_Friuli#Cosa_vedere#3]`).
  Il revisore verifica che ogni `id` citato sia tra i risultati di `cerca_luoghi` del turno corrente; località,
  sezione e URL da mostrare sotto la risposta si ricavano dal risultato con quell'`id`.
- **Risultati di `cerca_luoghi`:** formato descritto in [Strumenti MCP](#cerca_luoghi). _Da confermare con il gruppo._
- **Da concordare con il gruppo (dopo il RAG):** streaming della risposta (estensione §5.3) e indicazione
  nell'interfaccia degli strumenti chiamati nel turno (quali e con quali parametri): l'agente restituisce
  all'interfaccia, oltre al testo, l'elenco delle chiamate e le fonti.
- _TODO: formato dei messaggi tra interfaccia e agente (fonti, strumenti utilizzati, errori)._

## Corpus

- **Fonte:** [Wikivoyage in italiano](https://it.wikivoyage.org), dump del 01-11-2026.
- **Licenza:** i testi sono distribuiti con licenza
  [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/). Ogni risultato riporta l'URL della pagina di origine.
- **Criterio di selezione:** pagine che dichiarano la regione Friuli Venezia Giulia, più le pagine con coordinate
  all'interno del territorio regionale.
- **Regola di selezione in dettaglio:** entra una pagina che dichiara il FVG (quickbar o footer), oppure che ha
  coordinate dentro il confine regionale e non dichiara un'altra regione né solo stati esteri; più la pagina
  regionale. Escluse Dolomiti, Val Visdende e la sua strada delle malghe (descrivono il Veneto). Risultato: **134 località** (132 per
  regione dichiarata, 1 per coordinate — Collio (territorio) —, 1 pagina regionale).
- **Nomi delle località:** il filtro accetta il nome esatto (senza badare a maiuscole e accenti), gli alias presi dai
  redirect di Wikivoyage e dai titoli senza parentesi (`Trst`, `Grado`, `Collio`...), le forme brevi univoche
  (`Cividale`) e piccoli errori di battitura (`gorizzia`).
- **Località collegate:** distretti e frazioni con una pagina propria sono figli della località madre (es. Centro,
  Periferia nord ed est di Trieste; Opicina, Prosecco e Contovello). Filtrare `Trieste` include anche i figli.
- **Metadati per chunk:** località, sezione, URL, coordinate, al coperto, mesi (eventi) _(TODO: elenco completo dopo
  il chunking)_.
- **Dati geografici di supporto** (`rag/dati/`, © OpenStreetMap contributors, licenza ODbL): confine del FVG e elenco
  dei 215 comuni con coordinate e provincia.

### Località comprese

_TODO: elenco generato dal corpus finale (almeno 20)._

## Scelte tecniche e motivazioni

Ogni scelta del modulo RAG è riportata qui con il motivo, le alternative considerate e i limiti, nell'ordine
della pipeline (dump → corpus → parsing → arricchimento → chunking → dedup → embedding → ricerca → valutazione). Le
scelte segnate *da verificare* sono decise ma saranno confermate o corrette dai numeri del banco di prova.

### Fonte: dump fisso di Wikivoyage invece dell'API

**Scelta.** Il corpus si costruisce dal dump `itwikivoyage-20261101-pages-articles.xml.bz2`, scaricato da un mirror
Wikimedia con SHA-256 verificato.
**Perché.** Gli `id` dei passaggi dipendono dal contenuto: con l'API o con il dump `latest` il corpus cambia nel tempo
e gli `id` citati dall'agente smetterebbero di corrispondere. Con un file fisso due ingestion danno lo stesso indice
e i risultati della valutazione restano confrontabili. Il dump contiene anche i redirect, che servono per gli alias.
**Alternative scartate.** API MediaWiki (dati che cambiano, limiti di richieste, più lento); scraping HTML (fragile e
senza la struttura dei template).
**Limiti.** Le informazioni sono ferme al 01-11-2026 (vedi Limiti noti). Il sito ufficiale e archive.org non
conservano più il dump completo: per questo si usa un mirror e il file va conservato.

### Selezione del corpus: regione dichiarata oppure coordinate nel confine reale

**Scelta.** Entra una pagina che dichiara il FVG (quickbar o footer), oppure che ha coordinate dentro il **poligono
reale** della regione (OpenStreetMap, semplificato a 317 vertici) e non dichiara un'altra regione né solo stati esteri;
più la pagina regionale. Escluse Dolomiti, Val Visdende e "Strada delle malghe in Val Visdende" (dichiarano anche il FVG
ma descrivono il Veneto).
**Perché.** La categoria "Friuli-Venezia Giulia" di Wikivoyage è incompleta (Opicina, Prosecco e i quartieri di
Trieste non ci sono): prendere tutto dal dump evita buchi. Il rettangolo delle coordinate prenderebbe pagine di Veneto,
Slovenia e Austria; il poligono no. Il controllo dello stato esclude pagine slovene vicine al confine (Nova Gorica).
**Alternative scartate.** Solo la categoria (incompleta); solo la regione dichiarata (perde Collio (territorio));
rettangolo di coordinate (prende pagine fuori regione).
**Risultato.** 134 località: 132 per regione dichiarata, 1 per coordinate, 1 pagina regionale.
**Limiti.** Il poligono semplificato ha un errore di circa 500 m sul bordo; una pagina senza regione e senza coordinate
non può entrare. Le tre esclusioni sono un elenco scritto a mano.

### Parsing del wikitext: conteggio delle graffe, non espressioni regolari

**Scelta.** Le schede (`{{see …}}`, `{{eat …}}`, …) si trovano contando le graffe aperte e chiuse; i campi si dividono
solo sulle `|` di primo livello; i commenti `<!-- -->` si tolgono per primi.
**Perché.** Una scheda può contenere altri template (`{{Simbolo|UNESCO}}`) e link con barra (`[[Siti longobardi|siti]]`):
una regex non-greedy si ferma al primo `}}` interno e taglia la scheda, e una divisione ingenua sulle `|` spezza i
link. Togliendo prima i commenti le schede commentate non diventano schede fantasma. Le coordinate accettano anche
la virgola decimale e i gradi/primi/secondi (il quickbar di Gorizia è in `45°56′06.72″`).
**Alternative scartate.** Regex sui template (si rompe con l'annidamento); librerie di parsing completo del wikitext
(dipendenza pesante per un sottoinsieme piccolo di template).
**Risultato.** 3.487 schede con nome nelle pagine candidate, nessuna eccezione sul dump intero.
**Correzione (2026-12-02): template dentro le frasi.** La pulizia toglieva tutti i template, anche quelli che mostrano
testo: "`{{marker|nome=Stazione di Gorizia Centrale}}`, posta lungo la ferrovia" diventava "`, posta lungo la ferrovia`". Ora
si tengono il nome di `{{marker}}` (140 casi in 52 pagine), la sigla di `{{IATA}}` e la strada di `{{strada}}`; gli altri
template continuano a sparire. *Alternativa scartata:* tenere il testo di ogni template, perché porterebbe nei passaggi
parametri di mappe, immagini e avvisi di servizio. *Risultato:* passaggi con un nome perso da 47 a 1, passaggi totali da
3.367 a 3.368; la recall@5 dell'anteprima non cambia (0,589): migliora il testo dato all'agente, non quella misura.
**Correzione (2026-12-04): template a blocco ed etichette.** Si recuperano gli elenchi di luoghi con una descrizione
(`Citylist`, `Destinationlist`, `Regionlist`), le note e i sentieri (dati e tappe in ordine); restano fuori avvisi di servizio,
mappe, citazioni e la tabella del clima di Gorizia. Ogni voce di un elenco è un paragrafo, così il chunking non unisce un luogo
alla descrizione di un altro. Le voci senza descrizione non si tengono: un nome da solo non informa. Un'etichetta in grassetto
sopra le schede ("**Farmacie**") diventa la sottosezione delle schede invece di un passaggio a sé: spariscono i 34 passaggi
fatti solo di "Farmacia/Farmacie". I punti di elenco rimasti vuoti si tolgono. *Risultato:* 3.353 passaggi, con testo identico a
un altro da 158 a 123.
**Correzione (2026-12-04, seconda prova a mano): schede scritte male nella fonte.** Quattro pagine lasciavano codice wiki nei passaggi: una
scheda con un titolo dentro la descrizione, una chiusa con una sola graffa, "alt=" finito nel nome, una scheda in mezzo a una frase
("servito dall'ATAP di Pordenone"). Le regole sono generali, non legate alle singole pagine. *Risultato:* schede estratte 2.330 su 2.330
(prima 2.328), nessun residuo, 3.351 passaggi.
**Velocità (2026-12-05).** La costruzione del corpus richiedeva circa 190 s su 13.891 pagine. Il profilo ha mostrato due cause: la ricerca
della graffa di chiusura avanzava un carattere alla volta, e per leggere regione e stato si divideva in campi ogni template della pagina,
4 volte per pagina (965.000 divisioni). Ora si salta da un delimitatore al successivo con `str.find` e si divide solo il template cercato,
riconosciuto dal nome. *Risultato:* lettura del dump e corpus da 233,6 s a 14,9 s, con località, alias, pagine e passaggi **identici**
(confronto con `esplorazione/confronta_corpus.py`); test lenti da 11 a 6,5 minuti. Per le prove e le misure corpus e passaggi si salvano
anche su disco (`valutazione/cache_corpus.py`): la prova a mano parte in circa 15 s invece di 3,5 minuti.

### Nomi delle località: esatto → alias → forma breve univoca → errore di battitura

**Scelta.** `localita` e `vicino_a` si risolvono in quest'ordine: nome esatto (senza maiuscole e accenti); alias dai
redirect e dai titoli senza parentesi (`Trst`, `Grado`, `Collio`); forma breve a parola intera di almeno 4 lettere se
porta a una sola località (`Cividale`); somiglianza ≥ 0,85 se porta a una sola località (`gorizzia`). Se nulla
funziona, errore `localita_non_coperta` con suggerimenti (somiglianza ≥ 0,6).
**Perché.** L'utente e l'agente scrivono i nomi in molti modi; la catena va dal più sicuro al meno sicuro e accetta un
risultato solo se è univoco, così un nome ambiguo ("Lignano": due pagine) non viene indovinato.
**Alternative scartate.** Abbassare la soglia di somiglianza (per "Cividale" servirebbe 0,59, che farebbe entrare
abbinamenti sbagliati); solo nome esatto (troppo rigido per un modello locale piccolo).
**Correzione dopo le misure (Task 6 bis).** Sul dump vero "Venezia" veniva risolta come forma breve di "Venezia
Giulia" (un'area): la domanda q23, che deve rispondere "località non coperta", avrebbe dato risultati sbagliati. Ora la
forma breve non porta mai ad aree o alla pagina regionale (che restano raggiungibili col nome intero o un alias), e il
trattino separa le parole come lo spazio ("Malborghetto" → "Malborghetto-Valbruna"). Se il nome non si risolve, i
suggerimenti propongono prima i nomi che iniziano così, aree comprese ("Carso" → "Carso triestino"), così l'agente può
chiedere "intendevi…?".
**Risultato.** 34 varianti di nomi etichettate a mano (`valutazione/campioni/varianti_nomi.yaml`): da 31 a **33
corrette**; tutti i filtri del set di valutazione si comportano come atteso.
Infine, un nome che è la *fine* del titolo vale solo dopo una **testa geografica generica** (Lago/Laghi, Monte, Val,
Valle, Sella, Passo, Foresta, Bosco, con eventuale "di/del…"): "Fusine" → "Laghi di Fusine", "Zoncolan" → "Monte
Zoncolan". La forma breve iniziale ha la precedenza ("Cavazzo" → "Cavazzo Carnico", non "Lago di Cavazzo").
**Alternativa scartata.** Accettare qualsiasi fine di titolo univoca: controllata sui 135 titoli, risolverebbe parole
comuni su località sbagliate ("Terme" → "Arta Terme", "Pineta" → "Lignano Pineta", "Vecchia" → "Sappada Vecchia").
**Limiti.** Una parola generica di almeno 4 lettere che inizia un solo titolo verrebbe risolta su quella località.

### Località madre: i quartieri dentro la città

**Scelta.** Una pagina è figlia di un'altra se la sua introduzione la dichiara distretto, frazione o quartiere di una
pagina del corpus; le aree (Carso triestino, Carnia) non sono mai madri. Il filtro `localita = X` include X e tutte le
figlie, anche su più livelli (Opicina → Periferia est di Trieste → Trieste).
**Perché.** La pagina "Trieste" ha "Cosa vedere" quasi vuoto: i musei sono in "Centro di Trieste", Miramare in
"Periferia nord". Senza questo legame, "cosa vedere a Trieste" non troverebbe quasi nulla.
**Alternative scartate.** Un elenco fisso di quartieri (non si aggiorna e non vale per altre città); considerare madri
anche le aree (porterebbe dentro paesi che non c'entrano).
**Risultato.** 8 località con madre.

### Mesi degli eventi

**Scelta.** Dal testo dell'evento si estraggono i mesi: nomi dei mesi a parola intera; intervalli inclusivi anche a
cavallo d'anno ("da novembre a febbraio" → 11, 12, 1, 2); stagioni e aggettivi stagionali (estate, estivo → 6, 7, 8);
feste a data fissa (Ferragosto 8, Epifania 1, Natale 12, Carnevale 2). Se c'è un mese esplicito, la stagione si ignora.
**Perché.** Wikivoyage non riporta date precise ma solo mesi o stagioni; il filtro `mese` permette domande come "eventi
a Pordenone il 10 luglio". La regola "mese esplicito batte stagione" evita mesi spuri da nomi come "Invito di
Primavera … in marzo".
Nei chunk di testo della sezione eventi la regola vale **riga per riga** (un evento per riga dell'elenco) e i mesi
delle righe si uniscono (correzione del Task 6 bis: le "sagre estive" di Trieste sparivano perché un'altra riga dello
stesso chunk diceva "dicembre").
**Risultato.** Eventi regionali senza mese da 17 a 11 su 78; eventi locali con mese 23 su 27. Su 30 eventi etichettati
a mano (`valutazione/campioni/campione_eventi.yaml`): precisione dei mesi 1,00, recall da 0,92 a **0,97**; località
degli eventi regionali 15/15.
Gli errori di battitura su mesi e feste sono tollerati solo se la parola ha almeno 7 lettere, non è più lunga di
quella giusta e ne differisce per **una sola lettera sbagliata o mancante** ("Carnavale", "Carneval", "febraio").
**Alternativa scartata.** Tolleranza per somiglianza generica (difflib ≥ 0,85): sul dump trasformava "naturale" in
Natale (192 volte) e "maggiore" in maggio (121). Con la regola stretta, nelle sezioni eventi del corpus si correggono
solo "Carnavale" e "Carneval", entrambi giusti.
**Limiti.** Granularità al mese; il Carnevale è mobile (assegnato a febbraio); refusi più gravi di una lettera fanno
perdere il mese; una frase spezzata su due righe fuori da un elenco viene letta come due righe.

### Al coperto: euristica su tipo e nome della scheda

**Scelta.** Ogni scheda riceve sì / no / non so. Ristoranti, bar, alloggi e negozi sono sempre "sì"; per gli altri
decidono parole chiave a parola intera nel nome (museo, chiesa, grotta, pieve… → sì; parco, lago, sentiero, cimitero…
→ no). Se compaiono parole di entrambi i tipi ("Piazza del Duomo") o nessuna, "non so". Del nome conta la parte prima
di " con " ("Palazzo Coronini Cronberg con parco": il parco è un accessorio, non il luogo) e "pinacoteca" è tra le
parole al chiuso (correzioni del Task 6 bis).
**Perché.** La pioggia è nell'esempio ufficiale e in più domande del set di valutazione, ma Wikivoyage non indica cosa
è al chiuso. In caso di conflitto si sceglie "non so" perché un falso "sì" manda l'utente all'aperto sotto la pioggia.
**Alternative scartate.** Classificazione con un LLM (lenta in ingestion e non riproducibile); nessun metadato (si
lascerebbe tutto alla ricerca semantica, comunque confrontata nei test).
**Risultato.** Su 2.340 schede: 1.134 sì, 141 no, 1.065 non so. Campione di 50 schede etichettate a mano
(`valutazione/campioni/campione_al_coperto.yaml`), stratificato sul valore previsto: precisione dei "sì" 18/18 e dei
"no" 15/15 (prima della correzione 14/15 per il palazzo "con parco"). I 17 "non so" sono in realtà 9 all'aperto, 4 al
chiuso e 4 incerti: il filtro "sì + non so" porterebbe quindi molti luoghi all'aperto, ed è per questo che nella griglia
i "sì" vanno davanti.
**Da verificare.** Nella griglia si confrontano tre strade: filtro "sì", filtro "sì + non so" con i "sì" davanti (per
non perdere castelli e palazzi visitabili), solo ricerca semantica.

### Eventi della pagina regionale e paesi senza pagina

**Scelta.** Gli eventi della pagina regionale vanno al paese che nominano se è nel corpus (fonte = pagina regionale).
Se il paese non ha pagina, l'evento resta regionale ma prende le coordinate vere del comune e un dettaglio di
posizione nel testo, es. "Osoppo (UD), a 25 km da Udine, a 3 km da Trasaghis" (capoluogo + comune del corpus più
vicino). Le coordinate vengono da un elenco statico dei 215 comuni del FVG (OpenStreetMap, ODbL), versionato nel repo.
**Perché.** Così una ricerca "vicino a Gemona" trova anche l'evento di Osoppo, e la risposta sa dire dove si trova il
paese. Il file statico rende l'ingestion riproducibile e senza rete.
**Alternative scartate.** Usare il tool `distanza` del collega durante l'ingestion (dipendenza da un altro componente,
richieste in rete, risultato non riproducibile): il file è invece proposto come fonte comune anche per quel tool.
Prefissi accorciati dei nomi risolti con la ricerca permissiva ("Valli" → "Valli e Dolomiti friulane", sbagliato):
si accettano solo nomi esatti.
**Risultato.** Eventi regionali con paese da 48 a 56 su 78; 9 eventi di paesi senza pagina con coordinate e dettaglio.

### Chunking: schede intere e testo libero a 250 token

**Scelta.** Due tipi di passaggi. *Scheda*: un luogo, un passaggio intero (intestazione "Località › Sezione" + nome,
alt, descrizione, indirizzo, orari, prezzo). *Testo libero*: tagli su paragrafo, poi frase, poi parola; base 250
token; sovrapposizione fino al 30% (le ultime frasi **intere** del passaggio precedente, dal 2026-12-04: se l'ultima è troppo lunga non
si ripete nulla, perché riprenderne un pezzo faceva iniziare il passaggio a metà frase); mai a cavallo di due sezioni.
`id` stabili `Località#Sezione#n`.
**Perché.** Il chunking a lunghezza fissa spezza i luoghi a metà; una scheda intera porta insieme nome, orari e
posizione. L'intestazione dà al passaggio il contesto di dove si trova. La sovrapposizione evita di perdere una frase
che cade sul taglio; il tetto al 30% evita duplicati (prima della correzione un paragrafo intero poteva essere
copiato, fino all'83%). 250 token sono un compromesso tra precisione (passaggi corti) e contesto (passaggi lunghi).
**Alternative scartate.** Lunghezza fissa per caratteri; chunking semantico con embedding (costoso e meno
riproducibile); un passaggio per sezione intera (troppo lungo per le pagine grandi come Trieste).
**Risultato.** 3.597 passaggi prima del dedup (2.340 schede, 1.257 di testo); mediana del testo 30 parole.
**Da verificare.** I passaggi di testo sono spesso corti perché molte sezioni di Wikivoyage lo sono: si lasciano così e
si correggono solo se la griglia mostra che peggiorano la ricerca. Le lunghezze 150 / 350 / 700 / 1000 si confrontano
nella griglia; i token sono contati con il tokenizer del modello di embedding.

### Dedup delle schede: record linkage deterministico a regole

**Problema.** Wikivoyage copia la stessa scheda in molte pagine: l'aeroporto del FVG compare in 59 pagine, quelli di
Venezia e Verona in 57 e 55, la stazione di Maniago in 10. Senza dedup una domanda come "come arrivare a X" riempie i
primi risultati con copie dello stesso luogo.

**Tecnica.** Due schede sono lo stesso luogo se hanno **lo stesso nome normalizzato** (senza maiuscole, accenti, spazi
doppi) **e** sono **entro 100 m** l'una dall'altra.
1. *Blocking per nome:* si confrontano solo le schede con lo stesso nome, quindi poche decine di confronti invece di
   milioni di coppie.
2. *Distanza dall'ancora:* la prima copia del gruppo fa da ancora e una copia entra solo se dista al massimo 100 m da
   lei, senza catene: A–B a 80 m e B–C a 80 m non uniscono A e C, che distano 160 m.
3. Le schede senza coordinate proprie si fondono solo se sono anche nella **stessa località** ("Poste italiane" a
   Sauris e a Venzone restano due uffici).
4. Si tiene la copia della pagina più vicina al luogo; le altre pagine vanno in `citata_in` (il filtro per località
   le considera, quindi l'aeroporto esce anche cercando in una di quelle pagine); i campi `info` mancanti si prendono
   dalle altre copie.

**Perché questa tecnica.**
- *Chiavi affidabili:* le schede sono dati strutturati con nome e, nel 62% dei casi, coordinate. Due luoghi diversi
  con lo stesso nome a meno di 100 m sono praticamente impossibili.
- *Nessun dato etichettato:* il record linkage probabilistico (Fellegi–Sunter) richiede di stimare i pesi dei campi e
  un classificatore di machine learning migliaia di coppie etichettate; non ne abbiamo.
- *Riproducibilità:* gli `id` dei passaggi devono restare identici tra due ingestion, perché l'agente li cita e il
  revisore li controlla. Un metodo deterministico dà sempre lo stesso risultato.
- *Spiegabilità:* ogni fusione si motiva in una frase ("stesso nome, 0,04 km"), e gli errori si trovano guardando le
  coppie vicino alla soglia.
- *Precisione prima di tutto:* fondere due luoghi diversi fa sparire un posto dall'indice; un doppione rimasto costa
  al più un risultato ripetuto.
- *Scala:* 2.340 schede si deduplicano in meno di un secondo.

**Alternative scartate.**

| Tecnica | Perché no |
|---|---|
| Solo nome uguale | Fonderebbe i 13 "Castello" che sono in posti diversi |
| Testo identico (hash) | Le copie hanno descrizioni a volte diverse: molte sfuggirebbero |
| Somiglianza dei nomi (fuzzy) | Con nomi brevi e generici fonde luoghi diversi ("Chiesa di San Rocco" / "di San Marco") |
| Somiglianza degli embedding | Due chiese diverse dello stesso paese hanno vettori vicini: falsi positivi difficili da spiegare |
| MinHash/LSH | Pensata per milioni di documenti, aggiunge parametri senza benefici a questa scala |
| Clustering spaziale (DBSCAN) | Raggruppa a catena: i gruppi si allargano oltre la soglia |

**Risultato sul corpus.** Schede da 2.340 a 2.110 (50 gruppi fusi); passaggi totali da 3.597 a 3.367; i 13 "Castello"
restano separati.

**Limiti.** Le varianti del nome non vengono fuse (es. "Aeroporto Friuli-Venezia Giulia" e la pagina "Aeroporto di
Trieste-Ronchi dei Legionari"), per cui la copia tenuta dell'aeroporto risulta nella pagina di Laguna di Marano, la
più vicina tra quelle che lo citano; la soglia di 100 m è una scelta; il risultato dipende dall'ordine delle pagine
(l'ancora). La quota di "quasi doppioni" (nomi simili entro 100 m) viene misurata: se è alta si aggiunge una seconda
regola deterministica (somiglianza del nome > 0,9 **e** distanza < 50 m).

### Embedding: bge-m3 in container, su CPU (*da verificare*)

**Scelta.** Modello base bge-m3, eseguito nel container del RAG e non in LM Studio.
**Perché.** È multilingue con buon italiano, regge testi lunghi (fino a 8.192 token, utile per provare passaggi da
1.000) e produce dallo stesso modello vettori densi e sparsi, quindi la ricerca ibrida non richiede un secondo modello.
Eseguirlo nel container rende il modulo indipendente dal resto del sistema.
**Dettagli.** Precisione piena (fp32, la CPU non trae vantaggio da fp16); vettore denso da 1024 normalizzato (coseno);
vettore sparso come pesi per token, il formato che Qdrant accetta direttamente. Reranker bge-reranker-v2-m3 con
punteggi normalizzati tra 0 e 1, così la soglia di "nessun risultato" ha una scala fissa. Si scaricano solo i file
necessari (non la copia ONNX). I vettori dei passaggi si salvano su disco, legati a modello, `id` e hash del testo,
così le prove successive non ricalcolano tutto.
**Alternative da confrontare nella griglia.** multilingual-e5-large, Qwen3-Embedding-0.6B, EmbeddingGemma-300m,
paraphrase-multilingual-MiniLM-L12-v2 (base debole di riferimento).

| Modello | Cosa lo distingue | Perché provarlo |
|---|---|---|
| bge-m3 | Encoder ~568M, 1024 dim, 8.192 token; denso **e** sparso | Base: unico che fa da solo la ricerca ibrida |
| multilingual-e5-large | Encoder ~560M, 1024 dim, 512 token; solo denso, prefissi "query:"/"passage:" | Stessa taglia di bge-m3: misura il valore della parte sparsa |
| Qwen3-Embedding-0.6B | Decoder (da un LLM) ~600M, fino a 1024 dim, 32k token; istruzioni nella query | Verifica se un modello nato da un LLM batte gli encoder |
| EmbeddingGemma-300m | Encoder ~308M, 768 dim, 2.048 token; licenza Gemma | Metà taglia: compromesso velocità/qualità |
| multilingual-MiniLM-L12 | Encoder ~118M, 384 dim, addestrato a 128 token | Base debole: se un modello grande non la batte di molto, la pipeline ha un problema |

**Ordine dei test.** Prima i modelli a passaggi fissi di 250 token: EmbeddingGemma-300m per primo, confrontato
subito con MiniLM, poi gli altri. Scelto il modello, si provano le lunghezze dei passaggi. Se i tempi lo permettono si
prova ogni combinazione modello × lunghezza, perché il modello migliore a 250 token potrebbe non esserlo a 1.000. I
modelli senza parte sparsa si confrontano con una parte sparsa comune (BM25), per non confrontare "ibrido contro
solo denso" (*proposta, da decidere al Task 12*).
**Risultati misurati (Task 7, primo giro, portatile i7-1355U senza GPU, fp32, 10 thread)** in
`valutazione/risultati/misure_embedding.md`:
- *Token veri:* i "250 token" del chunking sono contati a parole, e un chunk ha in realtà circa **1,7 token bge-m3
  per parola** (mediana 35 token, p95 321, max 1.448). Nessun chunk supera il limite di 8.192 token.
- *Codifica della query* (denso + sparso): mediana 0,29 s, p95 0,56 s, quindi dentro il tetto.
- *Ingestion:* 3.367 chunk in 14,4 min (3,9 chunk/s), picco di RAM 5,9 GB con i due modelli caricati. I vettori sono
  salvati in `data/rag/`, quindi una nuova prova ricodifica solo i chunk cambiati.
- *Anteprima di qualità* (43 domande, domanda grezza, senza filtri, in memoria): solo denso recall@5 0,589, recall@10
  0,655, MRR 0,532; denso + reranking 0,620 / 0,698 / 0,554. Falliscono soprattutto domande in cui conta un nome
  ("Trst cosa vedere", "Vajont", "frico") o in cui la località andrebbe passata come filtro. È un primo riferimento,
  non il risultato della griglia.
- *Test semantico:* per bge-m3 "cosa fare se piove" è più vicino a "Spiaggia all'aperto" (coseno 0,52) che a "Museo
  d'arte al chiuso" (0,37). Il caso è registrato come test a fallimento atteso ed è una ragione in più per il filtro
  `al_coperto`.

**Limiti.** Su CPU l'ingestion richiede circa un quarto d'ora; il reranking con cross-encoder è troppo lento (vedi
"Database e ricerca"). I modelli si scaricano una volta (~4,4 GB) nella cartella `RAG_CARTELLA_MODELLI`.

### Database e ricerca: Qdrant, ricerca ibrida e reranking (*da verificare*)

**Scelta.** Qdrant con filtri sui metadati (località e figlie, `citata_in`, sezione, raggio geografico, mese, al
coperto); ricerca ibrida densa + sparsa; reranking dei primi 20 con un cross-encoder (bge-reranker-v2-m3); soglia sul
punteggio per restituire `nessun_risultato`.
**Perché.** Qdrant ha il filtro per raggio geografico nativo e tiene vettori densi e sparsi nella stessa collezione.
La ricerca densa capisce il significato ("piove" ≈ musei), quella sparsa i nomi propri esatti ("Tempietto
longobardo"); il reranker rilegge le coppie domanda–passaggio e ordina meglio dei soli vettori. La soglia evita di
passare all'agente passaggi irrilevanti, da cui potrebbe inventare.
**Alternative scartate.** Database senza filtro geografico nativo; solo ricerca densa (debole sui nomi propri).
**Da verificare.** Il reranker su CPU supera il tetto di 2 s. Al Task 7 (primo giro di misure) il cross-encoder
impiega una mediana di 42 s e un p95 di 83 s per 20 candidati, mentre migliora la recall@5 dell'anteprima solo da
0,589 a 0,620. Il motivo: ogni coppia domanda–passaggio richiede una passata completa di un modello da 568M parametri,
e niente si può calcolare in anticipo. Con un riscaldamento sulle domande vere la misura scende a una mediana di
35,5 s e a un p95 di 74,5 s. **Metà del tempo è padding:** il reranker elabora i candidati a gruppi e li allunga tutti
al più lungo del gruppo, tanto che la latenza dipende dal candidato più lungo (correlazione 0,87) più che dai token
totali (0,53); una domanda con 1.691 token reali ne elabora 9.968. Anche senza padding, a circa 190 token/s una domanda
tipica richiede circa 10 s. Le alternative (ordinamento per lunghezza, thread, 5/10/20 candidati, lunghezza
256/512/1.024) e la loro qualità sono in misura (`valutazione/diagnosi_reranker.py`). Ordinando i candidati per lunghezza e usando batch piccoli
(stessi punteggi) i tempi al p95 scendono a 3,0 s (5 candidati, 256 token), 10,7 s (20, 256) e 16,3 s (20, 1.024):
nessuna combinazione sta nei 2 s. Inoltre con 5–10 candidati a 256 token il reranking non migliora il solo denso, e
anche il migliore (20 candidati, 1.024 token) guadagna solo 3 punti di recall@5.
**Decisione (2026-12-01).** Di default **niente reranking**: l'ordinamento finale è quello della ricerca ibrida (RRF) e
la soglia di "nessun risultato" si tara sui suoi punteggi. Il cross-encoder resta nel codice, spento, come riferimento
di qualità. Al Task 8 si misura il **reranking late interaction (ColBERT)** di bge-m3: i vettori per token dei passaggi
si calcolano in ingestion, quindi a ogni domanda restano solo prodotti tra vettori già pronti.
**Calcolo veloce.** `BgeReranker` calcola i punteggi a mano: coppie tokenizzate come in FlagReranker, ordinate per
lunghezza, in batch da 4, senza la passata di prova. Misura su 53 domande, 20 candidati a 1.024 token: **mediana
7,6 s e p95 19,5 s** (con FlagReranker 35,5 s e 74,5 s). La differenza massima dei punteggi rispetto a FlagReranker è
3,5·10⁻⁷, a 1.024 e a 256 token, e la qualità dell'anteprima non cambia. Serve alla griglia e a un'eventuale
accensione su hardware migliore; resta comunque sopra i 2 s. L'equivalenza è verificata con transformers v5 (quello
del progetto).
**Alternative scartate.** Cross-encoder ridotto (sopra il tetto e senza guadagno), cross-encoder quantizzato o più
piccolo (lavoro e modelli in più, esito incerto; si riconsidera se ColBERT non basta). La soglia si tara dopo il Task 9 sulle domande senza risposta del set e
poi per ogni configurazione nel Task 13.

### Interpretazione della domanda: regole esplicite prima della ricerca

**Scelta** (2026-12-04, dopo la prova a mano). Prima di cercare, `domanda.py` ricava dal testo, con regole e senza LLM:
- **refusi:** una parola assente sia dal corpus sia da un vocabolario di circa 57.000 parole (contate in tutto il dump, non solo
  nel FVG) si sostituisce con la parola nota più vicina (distanza di Damerau-Levenshtein 1, oppure 2 per parole lunghe o
  comuni). Si cercano sia il testo originale sia quello corretto e vale il punteggio migliore; le domande in altre lingue non
  si toccano;
- **località:** con "a/in" è un filtro ("a manniago" → Maniago), altrimenti solo una preferenza ("telecabina del Monte
  Lussari"); "vicino a X" ed "entro N km da X" diventano raggio. Il nome usato come filtro si toglie dal testo;
- **mesi** (solo per gli eventi), **sezione**, pioggia, "gratis";
- **modi di dire:** "lasciare la macchina", "mettere il camper", "posteggiare" si cercano come "parcheggio", la parola usata dalla
  guida. È una regola scritta a mano per questo solo caso, non un dizionario di sinonimi.

I parametri passati dall'agente vincono sempre.
**Perché.** Il requisito è reggere "csa è da vedr a manniago", e un agente piccolo può dimenticare i filtri. Prima il tool non
leggeva la località dalla domanda; il progetto prevedeva già questa variante di riserva.
**Alternative scartate.** Correzione con un LLM (secondi in più per domanda, risultati non ripetibili); dizionario esterno (una
dipendenza in più, e non conosce i nomi del corpus).
**Verbi e mesi (2026-12-05, terza prova a mano).** Il correttore storpiava verbi assenti dalla guida: "bevo" → "devo", "scio" → "sono",
"manggio" → "maggio" (un mese, quindi un filtro sugli eventi). Ora le forme dei verbi più comuni nei viaggi sono protette (mai corrette, mai
prese per una località) e nel testo da cercare diventano l'infinito ("scio" → "sciare": la guida scrive "sciare", mai "scio"). Fra due
correzioni ugualmente vicine un mese vince solo se non c'è altro: "manggio" diventa "mangio", "agoto" resta "agosto". Il dialetto ("dove
magno?") non si corregge: lo traduce l'agente. *Risultato:* sulle 37 frasi di prova nessun verbo diventa località né mese; misure invariate
su tutti i gruppi; nella scheda 5 "dove scio a Tarvisio" passa da "nessun risultato" alla pista Di Prampero.
**Limiti.** Le liste di parole sono scritte a mano e in italiano. Un refuso in una domanda in un'altra lingua non si corregge.

**Doppia mancante e "comprare" (2026-12-05, scheda 6).** Tre errori trovati dalla scheda 6:
- *"grote da vedere a clauzeto" → nessun risultato.* "Grote" era nel vocabolario delle parole giuste perché compare 3 volte nel dump
  (testo olandese); "grotte" compare 1237 volte. *Tecnica:* `crea_parole.py` toglie dal vocabolario le parole rare (meno di 20 volte) che,
  raddoppiando una lettera, diventano una parola almeno 50 volte più frequente. *Alternativa scartata:* lo stesso criterio con qualunque
  lettera di differenza: avrebbe tolto 3539 parole, molte italiane vere ("scaduta" → "caduta", "isolare" → "solare"). Con la sola doppia
  sono 62 coppie, quasi tutte refusi del dump ("prezo", "sopratutto", "villagio"); 12 parole vere controllate a mano restano ("capello",
  "fata", "tuta", "contato", "steso"…). Tolte 50 parole, nessuna aggiunta (`esplorazione/parole_rare_vicine.py`).
- *"tore" → "tra" (poi "tre").* Una parola comune vicina batteva "torre". Ora, fra le correzioni possibili, la doppia mancante vince su tutto:
  è il refuso più comune in italiano ("tore" → torre, "pizeria" → pizzeria).
- *"cosa si compra a Fagagna?" → nessun risultato.* "Comprare" non portava alla sezione Acquisti: aggiunte le parole del comprare
  (comprare, compro, compra, acquistare, shopping, souvenir) alle domande generiche di sezione, come "dove mangiare". "Dove compro i
  biglietti del bus" resta una domanda su Come arrivare, perché "bus" è più preciso.

*Risultato:* scheda 6 da 13/15 a **15/15** al primo posto; gruppo refusi R@1 0,862 → 0,871, recall@5 0,946 → 0,951 ("feta della zuca" ora
trovata); tutti gli altri gruppi identici. Un primo tentativo per "tore" (a parità, vince la parola più vicina) faceva diventare
"casetlo" "casello" invece di castello: le misure l'hanno mostrato ed è stato tolto.

### Luoghi fuori dalla guida scritti nella domanda

**Problema** (2026-12-04, seconda prova a mano). Con il filtro, `localita="Bibione"` dava già `localita_non_coperta`. Con "cosa vedere a
Bibione" nel testo il nome non era riconosciuto e si mostravano luoghi di altre città.
**Scelta.** Un elenco di 11.397 nomi (`rag/dati/luoghi_esterni.txt.gz`, 56 KB): le pagine geografiche di tutto il dump italiano di
Wikivoyage, i loro redirect e i comuni del FVG senza pagina. Se la domanda chiede qualcosa "a/in" uno di questi luoghi e non nomina una
nostra località, valgono solo i passaggi che lo citano; se non ce ne sono, l'errore è `localita_non_coperta`. Così "feste a Cormons" trova gli
eventi della pagina regionale e "treno da Trieste a Lubiana" funziona come prima.
**Perché.** È ripetibile, non aggiunge tempo e usa dati che abbiamo già. I nomi usati soprattutto in minuscolo ("amaro", "mare") sono esclusi.
**Nomi abbreviati.** "Cividale" vale per Cividale del Friuli, ma una parola comune non è più un'abbreviazione: "vicino al centro" portava al Centro di
Trieste.
**Alternative scartate.** Riconoscere i nomi con un modello (altro modello, tempi più lunghi); affidarsi alle maiuscole (gli utenti
scrivono in minuscolo); alzare la soglia (respinge anche domande buone).
**Risultato.** Da 8/13 a 13/13 domande senza risposta riconosciute, nessuna domanda buona persa in tutti i gruppi.
**Limiti.** Un luogo che non ha una pagina su Wikivoyage italiano e non è un comune del FVG non è riconosciuto. Se la domanda nomina anche
una nostra località, vale quella.
**Niente "nomi simili" (2026-12-05).** Per un luogo dell'elenco il messaggio non propone più nomi simili: per Villaco proponeva Lauco,
Vivaro e Aviano, per Lubiana Latisana. Il luogo esiste davvero, quindi non è un refuso e i suggerimenti sarebbero solo rumore. Per un nome
sconosciuto (probabile refuso) i suggerimenti restano.

**Luoghi oltre confine senza pagina (2026-12-05).** La scheda 5 ha mostrato che "ristoranti a Bovec" dava ristoranti di altri posti:
Bovec (Plezzo in italiano) non ha né pagina né redirect nel dump, quindi non era nell'elenco. *Tecnica:* una lista scritta a mano e
approvata, `rag/dati/luoghi_confine.txt` (24 nomi, italiano e locale: Plezzo/Bovec, Caporetto/Kobarid, Villaco/Villach, Capodistria/Koper…),
che `crea_luoghi.py` aggiunge all'elenco. *Alternativa scartata:* ricavare i nomi dalle sezioni "Nei dintorni" del corpus: oltre a Bovec
avrebbe preso solo posti del FVG senza pagina (Canin, Sistiana, Val Resia, Lago del Predil), che la guida descrive e che diventerebbero
"non coperti". Esclusi i nomi che sono anche parole comuni (Fiume, Abbazia, Trenta). *Risultato:* elenco con 24 nomi in più e nessuno
tolto; scheda 5 da 14/15 e 4/5 a **15/15 e 5/5** (con la riga 2 corretta, vedi handoff §6a-octies); misure della ricerca identiche.

### Ordinamento, elenchi e "nessun risultato"

**Scelta** (`ricerca.py`). Punteggio = coseno denso + 0,3 × pesi lessicali di bge-m3 + 0,2 × quota delle **parole importanti** della
domanda presenti nel passaggio, pesate per rarità, più piccole preferenze (sezione, descrizione, gratis, al coperto).
- **Soglia 0,48** sul punteggio senza preferenze: "escape room" non compare mai nel corpus, quindi resta sotto. È la più alta
  che sul set ufficiale respinge al massimo una domanda con risposta, secondo il criterio permissivo già deciso.
- **Parole assenti dalla guida (2026-12-04):** la soglia sale fino a 0,04 in più, in proporzione al peso delle parole italiane della
  domanda che nessun passaggio contiene. In "museo egizio" a Udine bastava "museo" per superare la soglia di pochissimo (0,482).
  Refusi e domande in altre lingue sono esclusi: che manchino dalla guida non dice nulla. *Alternativa scartata:* alzare la soglia
  per tutti, perché respingerebbe domande buone. Il valore è il più alto, fra quelli provati (0,03–0,05), che sul set ufficiale non
  respinge altre domande con risposta.
- **Coda 0,20:** i risultati troppo lontani dal primo non si mostrano (in media 2–4 invece di 5 fissi).
- **Domande generiche** ("cosa vedere a Venzone"): il significato non distingue un luogo dall'altro, quindi si elenca la sezione
  ordinando per descrizione e per quante volte il luogo è nominato nella città e nelle pagine d'area, al massimo due chiese,
  due palazzi e così via.
- **Doppioni:** lo stesso evento nella pagina locale e in quella regionale, o un testo copiato, si mostra una volta.

**Perché non DBSF, come deciso il 2026-12-01.** DBSF e RRF normalizzano i punteggi dentro la singola ricerca e non danno un valore
assoluto per la soglia; la somma pesata ordina e decide con lo stesso numero. DBSF non è stata misurata: il confronto resta da
fare al Task 8 con Qdrant. I pesi stanno su un plateau: fra 0,1 e 0,3 la recall@5 cambia di circa un centesimo.
**Approvazione (2026-12-05).** L'utente ha confermato le cinque scelte nate dalla correzione della prima prova a mano: somma pesata al
posto di DBSF (che resta da misurare al Task 8), località ricavata dal testo quando manca il filtro, indice in memoria finché arriva
Qdrant, campo `fonte` nel risultato, "Strada delle malghe in Val Visdende" fra le pagine escluse. Le prove a mano veloci (schede 5 e 6,
40 domande scritte senza guardare i risultati) danno 30/30 al primo posto e 10/10 senza risposta riconosciute.
**Risultato.** `valutazione/risultati/misure_ricerca.md` (tabella in "Valutazione").
**Limiti.** L'indice è in memoria (numpy, ricerca esatta); Qdrant arriva al Task 8. Pesi e soglia sono tarati sul set ufficiale, che
quindi non è una verifica indipendente; alcune regole sono nate guardando gli errori della prova a mano.

### Quanti risultati (top-k) e memoria della conversazione

**Scelta (2026-12-05).** `cerca_luoghi` restituisce al massimo **k = 5** passaggi; la coda (0,20 dal primo) toglie quelli deboli, quindi
in media ne arrivano 2–4. La qualità dell'ordine si misura anche con **R@1**, la quota di domande con un passaggio atteso al primo posto.
**Perché non k = 1.** Nessun sistema di ricerca mette sempre al primo posto la risposta giusta, e non serve: l'LLM legge tutti i passaggi
e sceglie. Molte domande poi ne richiedono più d'uno ("cosa vedere a Bordano"). Un k più alto invece allunga il contesto dell'LLM e
aumenta il rischio che si confonda. Nella terza prova a mano il passaggio giusto era primo in 37 domande su 39; sul set ufficiale,
più difficile, l'MRR è 0,68.
**Come si migliora il primo posto.** Con il riordino dei candidati (ColBERT, Task 8), poi con modello e lunghezza dei chunk (griglia,
Task 12–13); non con ritocchi a mano sui singoli casi, che farebbero perdere al set il valore di verifica.
**Memoria della conversazione.** `cerca_luoghi` non ricorda le domande precedenti: è chiamato via MCP da più utenti e la cronologia
ce l'ha l'agente, che riscrive la domanda ("e per mangiare pesce?" → "ristorante di pesce ad Aquileia") o passa `localita`. Nella
terza prova le frasi riscritte hanno funzionato tutte; quelle senza luogo no.

### Valutazione: recall@5 sotto un tetto di latenza

**Scelta.** 68 domande con passaggi attesi descritti come località + sezione + scheda o frase (indipendenti dal
chunking); metriche recall@5 e @10, MRR, latenza mediana e p95. Delle 68, 16 non hanno risposta nel corpus (q45 e
q54–q68, aggiunte il 2026-12-01). Servono a tarare la soglia di "nessun risultato": con una sola domanda negativa
qualsiasi soglia sarebbe sembrata giusta. Sono di tre tipi:
- sezione assente nella pagina;
- servizio assente nella località;
- trabocchetti, cioè cose che esistono in altre località (funivia a Grado, spiagge vicino a Tolmezzo, museo del
  cioccolato a Udine, mercatini di Natale a Lignano Pineta).

L'assenza è verificata con parole chiave su tutti i chunk della località (`esplorazione/verifica_negative.py`).
**Soglia di "nessun risultato" (decisa per il Task 8).** Un misto: il coseno denso del miglior candidato decide se
c'è qualcosa di pertinente (è una misura assoluta), la fusione DBSF di denso e sparso ordina e taglia la coda. Il
punteggio RRF non va bene come soglia perché dipende solo dalla posizione. La soglia è **permissiva**: meglio passare
all'agente un passaggio in più che dire "non ho trovato niente" quando la risposta c'era. Il criterio è la soglia più
alta che respinge al massimo 1–2 domande con risposta.
*Da verificare (2026-12-02):* il nome della località nel testo della domanda alza il coseno anche senza risposta. Sulle 50
domande della prova a mano, quelle senza risposta con il nome nel testo prendono 0,55–0,64, più di 8 domande buone; con il
nome solo nel filtro, le tre provate scendono a 0,33–0,45 e le buone partono da 0,446. La soglia va quindi tarata con la
località nel filtro e non nella query; tre casi sono pochi e la prova va ripetuta sul set ufficiale.
**Reranker nella griglia.** Si misura per ogni lunghezza dei chunk con bge-m3 e sulle 3 configurazioni migliori: il
reranker legge testo, quindi il suo effetto dipende soprattutto dalla lunghezza dei chunk e meno dal modello. In un
secondo momento si estende a tutte le combinazioni (circa 3–4 h). La configurazione finale è quella con la recall@5 più
alta tra quelle sotto **2 s al p95**; a parità decide l'MRR.
**Perché.** All'agente arrivano i primi 5 risultati: conta che il passaggio giusto ci sia (recall@5) e che sia in alto
(MRR). Il tetto di 2 s lascia all'LLM circa 8 s del budget di 10 s per la risposta completa.
**Misure per ogni fase.** Oltre al banco di prova finale, ogni passaggio della pipeline ha una misura di qualità
(schede estratte su schede presenti, copertura delle località del set, precisione di al coperto e mesi su un campione
etichettato, passaggi attesi rimasti interi dopo il chunking, doppioni rimasti dopo il dedup) e una misura anticipata
sulle domande del set arriva subito dopo il Task 9.

## Valutazione

Il set di domande è in `valutazione/domande.yaml` (68 domande, approvate; 16 senza risposta nel corpus). Ogni domanda riporta i filtri attesi,
l'esito atteso e i passaggi che devono comparire nei risultati, descritti come località + sezione + scheda o frase,
così da restare validi per qualsiasi strategia di chunking. Il retrieval si misura con recall@k, MRR e latenza; le
risposte complete coprono le tipologie della tabella dei casi di prova.

**Ricerca (2026-12-04).** `valutazione/misure_ricerca.py`, report in `valutazione/risultati/misure_ricerca.md`. "Prima" = solo coseno
denso sulla domanda com'è scritta; "adesso" = `cerca_luoghi` con indice in memoria, sugli stessi passaggi.

| Gruppo | Passaggio atteso fra i mostrati (max 5): prima | adesso | Riconosce che manca la risposta: prima | adesso |
|---|---|---|---|---|
| set ufficiale, domanda com'è scritta | 29/43 (recall@5 0,589) | 36/43 (0,702) | 0/16 | 13/16 |
| set ufficiale, con i filtri dell'agente | 30/43 (0,620) | 35/43 (0,690) | 4/16 | 14/16 |
| 50 domande della prova a mano | 41/42 | 42/42 | 2/8 | 8/8 |
| le stesse con errori di battitura casuali (5 versioni) | 195/210 | 204/210 | – | – |
| conversazioni, turni in forma autonoma | 27/28 | 28/28 | 1/2 | 2/2 |
| 60 domande nuove (`domande_bozza_3.yaml`), con i filtri, **primo giro** | – | 51/52 | – | 7/8 |
| 5 conversazioni nuove, turni in forma autonoma, **primo giro** | – | 20/20 | – | 0/1 |

Pesi e soglia sono tarati sul set ufficiale; le 50 domande e i refusi sono serviti a trovare gli errori. Le 60 domande e le 5
conversazioni nuove sono invece state scritte dopo e provate una volta sola, senza ritoccare la ricerca. Le 50 e le 60 sono più facili
del set ufficiale, perché scritte partendo dai passaggi. Il primo giro aveva
due errori: "dove lascio la macchina vicino al centro?" non trovava i parcheggi di Udine e "museo egizio" a Udine (presente anche in una
conversazione) restituiva altri musei. Sono stati poi corretti con due regole (vedi "Scelte tecniche"): da quel momento anche questo gruppo
non è più una verifica indipendente, e i numeri onesti sono quelli del primo giro. Dopo le
correzioni: 52/52 e 8/8 sulle domande, 20/20 e 1/1 sulle conversazioni. Il prezzo è di due domande con refusi in meno (da 206 a 204 su 210):
succede quando il refuso è un'altra parola italiana ("feta" per "festa").

**Seconda e terza prova a mano (2026-12-04).** Le stesse 60 domande e 5 conversazioni, provate dall'utente. Due osservazioni: senza indicare il luogo
con "@" la ricerca sbaglia spesso, e alcune risposte sembrano tagliate. La verifica sui dati dice che non dipendono dalla lunghezza
dei chunk né dal modello di embedding. Le cause erano tre: luoghi fuori dalla guida non riconosciuti nel testo, parole comuni
prese per nomi di luogo, testo accorciato dallo script di prova. Corrette le prime due (vedi "Luoghi fuori dalla guida"), le 74 domande con
"@Udine" riscritte con "a Udine", senza filtro, danno:

| Luogo scritto nel testo, senza filtro | prima | adesso |
|---|---|---|
| passaggio atteso fra i mostrati | 60/61 | 61/61 |
| riconosce che manca la risposta | 8/13 | 13/13 |

Gli altri gruppi non cambiano. Le 40 domande e 4 conversazioni della terza prova (`domande_bozza_4.yaml`, `conversazioni_4.yaml`), scritte
dopo, al primo giro danno 30/30 con risposta, 8/10 senza e 7/7 turni riscritti. Dei due errori uno è stato corretto ("jesollo"), l'altro resta:
"fermata della metropolitana a Udine" porta alla Cattedrale Metropolitana.

Le conversazioni mostrano che il RAG non ha memoria: dei 22 turni che dipendono dal contesto, 12 trovano il passaggio giusto come
li scrive l'utente e 22 se riscritti a mano in forma autonoma. Riscrivere la domanda spetta all'agente. Guida alla prova a mano:
`valutazione/prova_a_mano.md`.

_TODO: rapporto sintetico con la tabella dei casi di prova (quesito sui documenti, su servizio esterno, combinato,
privo di evidenze, errore o risultato vuoto, richiesta ambigua, richiesta fuori ambito), confronto delle varianti di
chunking ed embedding, limiti noti._

## Limiti noti

- **Pagine povere nella fonte.** Su Wikivoyage italiano molte pagine del FVG sono abbozzi (67 nella ricognizione del
  27-11-2026): per alcune località mancano sezioni intere (es. Pordenone non ha "Dove mangiare") o le informazioni sono
  poche. In questi casi l'assistente risponde che nei documenti l'informazione non c'è: nessuna tecnica di retrieval
  può recuperare ciò che la fonte non contiene.
- **Informazioni non aggiornate.** Orari, prezzi e recapiti vengono dal dump del 01-11-2026 e possono essere cambiati;
  le risposte lo segnalano.
- **Eventi senza data precisa.** Wikivoyage riporta al massimo il mese (o la stagione): il filtro per data lavora al mese.
- **Coordinate approssimative.** Circa il 38% delle schede non ha coordinate proprie e usa quelle del paese; la
  distanza per quei luoghi è indicata come "circa".
- **Classificazione "al coperto" euristica.** Deriva dal tipo di scheda e da parole chiave nel nome; quasi metà delle
  schede resta "non so" (castelli, palazzi, ville, servizi).
- **Errori nel testo della fonte.** Due schede non chiuse correttamente su Wikivoyage (Tramonti di Sopra, Lignano
  Pineta) lasciano markup grezzo in 3 chunk; 6 coordinate su 1.993 sono scritte in formati non standard e non vengono
  lette (la scheda prende le coordinate del paese). Scelto di non correggerli: incidono su pochissimi chunk.
- **Quasi doppioni.** Il dedup unisce solo nomi identici: restano 5 coppie con nomi quasi uguali nello stesso posto
  ("Rifugio Luigi Zacchi" / "Rifugio Zacchi", "Al Triestino" / "Al Triestin"…). Una regola per nomi simili fonderebbe
  anche posti diversi vicini (due pizzerie di Grado a 78 m), quindi non è stata adottata. Schede uguali senza coordinate
  proprie in paesi diversi restano separate (il "Parco intercomunale delle colline carniche" compare 3 volte).
- **Testo ripetuto.** 123 chunk hanno lo stesso testo di un altro (righe brevi copiate tra pagine, es. le linee degli autobus).
- **"Nessun risultato" non è infallibile.** Due domande su 16 senza risposta nel set ufficiale (tre senza i filtri) ricevono comunque passaggi: orari
  dell'acquario di Gorizia, funivia a Grado, spiagge vicino a Tolmezzo. L'agente deve controllare che il passaggio risponda.
- **Domande lunghe o con più richieste.** Sono la maggior parte delle domande del set che non trovano il passaggio atteso: l'agente
  dovrebbe dividerle in più ricerche.
- **Nessuna memoria.** "E quanto costa?" va riscritta dall'agente in forma autonoma.
- **Fonti in contraddizione.** Due pagine possono dare informazioni diverse (Monte Lussari a piedi: 2 ore e 30 o 3 ore).
- **Tutto su CPU.** Senza GPU l'ingestion richiede circa 14 minuti e il reranking con cross-encoder decine di secondi
  per domanda (in corso la scelta del rimedio).
- _Da completare con i risultati della valutazione._

Le misure di qualità dei passaggi della pipeline sono in `valutazione/risultati/misure_pipeline.md`
(`valutazione/misure_pipeline.py`).

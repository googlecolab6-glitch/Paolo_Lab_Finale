# Assistente di viaggio per il Friuli Venezia Giulia

> **Bozza** (2026-11-28). Le sezioni con _TODO_ si completano man mano che il progetto avanza.

Prototipo di assistente agentico che aiuta il turista a organizzare una visita o un fine settimana in Friuli Venezia
Giulia: luoghi da visitare, come arrivare, dove mangiare, tenendo conto del meteo e delle distanze tra le località.

Progetto finale del corso ITS Alto Adriatico, traccia B.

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
rendere il corpus riproducibile: lo script lo scarica da un archivio dei dump storici (_TODO: URL e checksum_).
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
| `localita` | stringa | no | filtro per località; accetta alias e nomi locali (es. `Trst` → Trieste) |
| `sezione` | stringa | no | filtro per sezione, da un elenco chiuso (es. `Cosa vedere`, `Come arrivare`, `Dove mangiare`, `Eventi e feste`) |
| `vicino_a` | stringa | no | nome di una località del corpus: si cercano i passaggi entro `raggio_km` dalle sue coordinate |
| `raggio_km` | numero | no | raggio per `vicino_a`, predefinito 10 |
| `mese` | intero 1–12 | no | filtro per gli eventi |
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
      "url": "https://it.wikivoyage.org/wiki/Cividale_del_Friuli",
      "punteggio": 0.82,
      "lat": 46.0951,
      "lon": 13.4331,
      "coordinate_approssimative": false,
      "info": { "orari": "...", "prezzo": "..." },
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
- `citata_in` elenca le altre pagine in cui compare la stessa scheda.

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
- _TODO: formato dei messaggi tra interfaccia e agente (fonti, strumenti utilizzati, errori)._

## Corpus

- **Fonte:** [Wikivoyage in italiano](https://it.wikivoyage.org), dump del 01-11-2026.
- **Licenza:** i testi sono distribuiti con licenza
  [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/). Ogni risultato riporta l'URL della pagina di origine.
- **Criterio di selezione:** pagine che dichiarano la regione Friuli Venezia Giulia, più le pagine con coordinate
  all'interno del territorio regionale.
- **Metadati per chunk:** località, sezione, URL _(TODO: elenco completo)_.

### Località comprese

_TODO: elenco generato dal corpus finale (almeno 20)._

## Valutazione

Il set di domande è in `valutazione/domande.yaml` (bozza in revisione). Ogni domanda riporta i filtri attesi,
l'esito atteso e i passaggi che devono comparire nei risultati, descritti come località + sezione + scheda o frase,
così da restare validi per qualsiasi strategia di chunking. Il retrieval si misura con recall@k, MRR e latenza; le
risposte complete coprono le tipologie della tabella dei casi di prova.

_TODO: rapporto sintetico con la tabella dei casi di prova (quesito sui documenti, su servizio esterno, combinato,
privo di evidenze, errore o risultato vuoto, richiesta ambigua, richiesta fuori ambito), confronto delle varianti di
chunking ed embedding, limiti noti._

## Limiti noti

_TODO._

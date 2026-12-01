# Assistente di viaggio per il Friuli Venezia Giulia

Progetto finale ITS – **Traccia B**. Prototipo di assistente conversazionale che aiuta un turista a
organizzare una visita o un fine settimana in Friuli Venezia Giulia: luoghi da visitare, come arrivare,
dove mangiare, tenendo conto delle previsioni meteo e delle distanze tra località.

> **Stato:** la parte Applicazione (interfaccia web, conversazioni, Docker Compose) funziona con l'agente
> finto (fase 1); il resto è in lavorazione. Le sezioni marcate *(da completare)* verranno compilate man mano. Lo stato aggiornato è in [`docs/HANDOFF.md`](docs/HANDOFF.md).

Esempio di richiesta che il sistema deve gestire end-to-end:

> «Sabato prevedo di visitare Cividale del Friuli e una seconda località nelle vicinanze: quali soluzioni
> sono consigliate in caso di pioggia?»

## Come funziona (in breve)

- Un **modello linguistico locale** (LM Studio, API compatibile OpenAI) guida un **agente** che alterna
  chiamate al modello ed esecuzione di strumenti, con un numero massimo di iterazioni configurabile.
- Gli strumenti sono esposti da un **server MCP**:
  - `cerca_luoghi`: ricerca semantica (RAG) sulle pagine Wikivoyage, con filtri per località e sezione;
  - `meteo`: previsioni per località e data (Open-Meteo);
  - `distanza`: distanza **in linea d'aria** tra due località, calcolata dal codice;
  - `salva_itinerario`: *(estensione facoltativa)* salva un itinerario dopo conferma dell'utente.
- Ogni informazione tratta dai documenti è accompagnata dalla **fonte** (località, sezione, URL), e il
  codice verifica che le fonti mostrate provengano davvero dai risultati di `cerca_luoghi`.
- Un'**interfaccia web** mostra l'elenco delle conversazioni a sinistra e la conversazione aperta a destra;
  conversazioni e messaggi sono salvati in un database su volume Docker.

## Architettura *(proposta, in attesa di approvazione)*

```
 browser ──▶ web (interfaccia + API conversazioni + SQLite)
                │  contratto 2
                ▼
             agente (ciclo modello ↔ strumenti) ──▶ LM Studio (sull'host)
                │  MCP (Streamable HTTP)
                ▼
             mcp (cerca_luoghi, meteo, distanza) ──▶ indice vettoriale, Open-Meteo
```

## Organizzazione del gruppo

| Ruolo | Responsabilità |
|---|---|
| 1. Agente e strumenti | Ciclo dell'agente, istruzioni di sistema, server MCP, strumenti `meteo` e `distanza` |
| 2. Documenti e retrieval | Acquisizione da Wikivoyage, pulizia, chunking, metadati, embedding, indice, `cerca_luoghi` |
| 3. Applicazione | Interfaccia web, database delle conversazioni, integrazione con l'agente, Docker Compose |

## Prerequisiti *(da completare)*

- Docker con Docker Compose.
- [LM Studio](https://lmstudio.ai/) in esecuzione sull'host con il server locale attivo e un modello che
  supporta il tool calling (es. Qwen3 8B). È l'unico prerequisito esterno.

## Configurazione

Il file `.env` è **facoltativo**: senza, valgono i default del compose e tutto parte su una macchina pulita.
Per cambiare un valore, copiare `.env.example` in `.env` e modificarlo.

| Variabile | Default | Uso |
|---|---|---|
| `AGENTE_URL` | `http://agente_finto:8001` (fase 1; dopo il merge `http://agente:8001`) | indirizzo del servizio agente |
| `AGENTE_TIMEOUT_S` | `120` | secondi di attesa della risposta dell'agente |
| `CRONOLOGIA_MAX_MESSAGGI` | `20` | messaggi di cronologia inviati all'agente a ogni turno |
| `DB_PERCORSO` | `/dati/conversazioni.db` | file SQLite (nel compose è fissato sul volume `conversazioni`) |

Le variabili degli altri ruoli (indirizzo di LM Studio, modello, iterazioni dell'agente, ...) si aggiungeranno
dopo il merge.

## Ingestion dei documenti *(da completare)*

Comando separato che scarica (o rilegge dalla copia salvata, anche senza rete) le pagine Wikivoyage,
le ripulisce, le divide in chunk per sezione e le indicizza.

## Avvio

```
docker compose up --build
```

Poi aprire <http://localhost:8000>.

> **Stato su questo branch (fase 1):** `docker compose up` avvia l'interfaccia web con l'**agente FINTO**
> (`agente_finto`, risposte d'esempio del contratto 2), senza LM Studio, senza indice e senza rete.
> Il sistema completo (qdrant, server MCP, agente reale, ingestion) arriva dopo il merge con gli altri ruoli.

Le conversazioni sono salvate in un volume Docker (`conversazioni`) e sopravvivono a `docker compose restart` e a
`docker compose down` + `up`. `docker compose down -v` invece le cancella.

## Test e valutazione *(da completare)*

- Test automatici senza rete né LM Studio.
- Script di valutazione end-to-end contro LM Studio reale; i risultati sono nel rapporto di valutazione.

## Località coperte

Pagine di Wikivoyage in italiano verificate tramite API il 2026-11-24 (esistono e hanno contenuto utile):

1. Aquileia
2. Cividale del Friuli
3. Duino
4. Forni di Sopra
5. Gemona del Friuli
6. Gorizia
7. Gradisca d'Isonzo
8. Grado (pagina «Grado (Italia)»)
9. Lignano Sabbiadoro
10. Marano Lagunare
11. Muggia
12. Palmanova
13. Pordenone
14. Sacile
15. San Daniele del Friuli
16. Sappada
17. Spilimbergo
18. Tarvisio
19. Tolmezzo
20. Trieste
21. Udine
22. Venzone

## Contratti tra componenti

Descritti in [`docs/contratti.md`](docs/contratti.md) (con esempi JSON di successo ed errore):

- **Contratto 1:** risultati di `cerca_luoghi` (documenti e retrieval → agente), con formato di errore unico
  per tutti gli strumenti.
- **Contratto 2** *(bozza del ruolo Applicazione, da confermare con gli altri ruoli)*: messaggi tra interfaccia
  e agente. L'agente è un servizio HTTP **senza memoria**: `POST /chat` e `GET /health`.
  - Richiesta: `id_conversazione`, `messaggio`, `cronologia` (solo testo, ultimi `CRONOLOGIA_MAX_MESSAGGI`).
  - Risposta (sempre HTTP 200): `risposta` in Markdown con marcatori `[n]`, `fonti` verificate
    (`numero`, `id`, `documento`, `sezione`, `url`), `strumenti` (`nome`, `argomenti`, `esito`, `errore`,
    `durata_ms`), `citazioni_scartate`, `errore` (`null` oppure `{codice, messaggio}`).
  - Codici di errore: `modello_non_raggiungibile`, `errore_interno` (agente); `agente_non_raggiungibile`,
    `timeout_agente` (applicazione).

Un contratto cambia solo con una modifica esplicita segnalata al gruppo.

## Verifica manuale

Lista di controllo da eseguire prima della consegna, con `docker compose up --build` e <http://localhost:8000>
(su questo branch con l'agente finto; dopo il merge con l'agente reale):

- [ ] Requisiti dell'interfaccia 1–7 della traccia: elenco conversazioni dalla più recente con titolo e voce
  aperta evidenziata; messaggi utente e agente distinguibili; indicatore di attesa e invio bloccato durante
  l'elaborazione; fonti sotto la risposta; pannello «Strumenti utilizzati»; campo di testo con pulsante Invia e
  tasto Invio.
- [ ] La risposta di esempio mostra la **tabella Markdown** resa come tabella.
- [ ] Le **fonti** sotto la risposta hanno documento, sezione e link funzionante.
- [ ] Il pannello **«Strumenti utilizzati»** si espande e mostra argomenti, esito e durata; con un messaggio che
  contiene «meteo» compare l'errore dello strumento `meteo`.
- [ ] Un messaggio che contiene «errore» mostra un avviso nella conversazione e il pulsante Invia torna attivo.
- [ ] `docker compose stop agente_finto`, poi un nuovo messaggio: avviso «non raggiungibile» e pagina ancora
  utilizzabile (`docker compose start agente_finto` per ripristinare).
- [ ] Sicurezza (XSS): inserire temporaneamente in un esempio dell'agente finto `<img src=x onerror="alert(1)">`
  nella risposta: nessun alert; poi ripristinare l'esempio.
- [ ] Persistenza: dopo `docker compose restart` e dopo `docker compose down` + `docker compose up` (senza `-v`)
  le conversazioni e i messaggi sono ancora presenti.

## Fonti e licenza dei contenuti

I testi delle località provengono da **[Wikivoyage in italiano](https://it.wikivoyage.org/)** e sono
distribuiti con licenza **[Creative Commons Attribuzione – Condividi allo stesso modo (CC BY-SA)](https://creativecommons.org/licenses/by-sa/4.0/deed.it)**.
Ogni risposta che usa questi contenuti cita la pagina e la sezione di provenienza con il link.
Previsioni meteo e geocoding: [Open-Meteo](https://open-meteo.com/).
L'attribuzione a Wikivoyage (CC BY-SA) è mostrata anche nel piè di pagina dell'interfaccia web.

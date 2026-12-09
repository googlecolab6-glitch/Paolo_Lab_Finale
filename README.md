# Assistente di viaggio per il Friuli Venezia Giulia

Progetto finale ITS – **Traccia B**. Prototipo di assistente conversazionale che aiuta un turista a
organizzare una visita o un fine settimana in Friuli Venezia Giulia: luoghi da visitare, come arrivare,
dove mangiare, tenendo conto delle previsioni meteo e delle distanze tra località.

> **Stato:** in progettazione. Le sezioni marcate *(da completare)* verranno compilate man mano che il
> lavoro procede. Lo stato aggiornato è in [`docs/HANDOFF.md`](docs/HANDOFF.md).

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
- Allo stesso modo il codice verifica le **distanze** scritte nella risposta: ogni «N km» deve venire dallo
  strumento `distanza` o dai passaggi recuperati, altrimenti viene tolto con una nota.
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

1. Copiare il modello di configurazione: `cp .env.example .env` (il file `.env` è ignorato da Git).
2. Avviare **LM Studio sull'host** con il server locale attivo (porta 1234) e caricare un modello con buon
   tool calling: suggerito **Qwen3 8B** (alternative: Qwen2.5 7B Instruct, Llama 3.1 8B Instruct).
   Dai container LM Studio si raggiunge come `host.docker.internal` (già impostato in `LMSTUDIO_URL`).
3. Adattare `.env` se serve: `MODELLO` deve coincidere col nome del modello caricato in LM Studio (predefinito `qwen/qwen3-8b`).
   Ogni variabile è commentata in `.env.example` (indirizzo di LM Studio, temperatura, numero massimo di
   iterazioni dell'agente, timeout, indirizzo del server MCP, agente finto, `cerca_luoghi` finto).

## Ingestion dei documenti *(da completare)*

Comando separato che scarica (o rilegge dalla copia salvata, anche senza rete) le pagine Wikivoyage,
le ripulisce, le divide in chunk per sezione e le indicizza.

## Avvio

Compose **provvisorio** (solo i servizi `agente` e `mcp`; sarà sostituito dal compose completo del ruolo 3):

```
docker compose up --build
```

Verifica che l'agente sia vivo e prova una domanda (contratto 2, vedi `docs/contratti.md`):

```
curl -s localhost:8001/health
# {"stato":"ok"}

curl -s -X POST localhost:8001/chat -H "Content-Type: application/json"   -d '{"id_conversazione":"prova","messaggio":"Cosa posso vedere a Cividale del Friuli?","cronologia":[]}'
```

La risposta è sempre HTTP 200 con `risposta`, `fonti`, `strumenti`, `citazioni_scartate` ed `errore`
(contratto 2 del ruolo Applicazione). Se LM Studio è spento `risposta` è vuota ed `errore` vale
`{"codice": "modello_non_raggiungibile", ...}`; `/health` risponde anche con LM Studio spento.
Con `AGENTE_FINTO=1` nel `.env` l'agente risponde con un testo d'esempio senza usare il modello (utile
per sviluppare l'interfaccia). Con `CERCA_LUOGHI_FINTO=1` (predefinito) `cerca_luoghi` restituisce gli
esempi del contratto invece di interrogare l'indice reale.

## Strumenti MCP

Il server `mcp` (SDK `mcp`, Streamable HTTP, `http://mcp:8002/mcp`) espone tre strumenti. Ognuno restituisce
**sempre** un JSON: in caso di successo l'oggetto del risultato, altrimenti il formato di errore unico del
contratto 1 `{"errore": "<codice>", "messaggio": "...", "suggerimenti": [...]}` (un risultato è un errore se e
solo se ha la chiave `errore`; nessuna eccezione esce dallo strumento; `errore_interno` è l'ultima rete).
Dettagli ed esempi JSON in `docs/contratti.md`.

| Strumento | Descrizione | Parametri | Risultato | Errori |
|---|---|---|---|---|
| `cerca_luoghi` | Cerca in Wikivoyage passaggi su luoghi, attrazioni, cibo e consigli di viaggio in FVG | `query` (testo), `localita` (facoltativo), `sezione` (facoltativo; esempi: «Cosa vedere», «Cosa fare»; nel dubbio omessa), `k` (facoltativo, 1–20; omesso = decide lo strumento) | `risultati`: passaggi ordinati per `punteggio` decrescente, con `id`, testo, località, sezione, URL; facoltativi `localita_intesa`, `vicino_a_inteso` (nome corretto dal RAG) | `nessun_risultato`, `localita_non_coperta` e `sezione_non_valida` (con `suggerimenti`), `indice_in_preparazione`, `indice_mancante`, `parametri_non_validi` (`query` vuota, `k` fuori da 1–20) |
| `meteo` | Previsione per una località FVG e una data (Open-Meteo) | `localita`, `data`: `AAAA-MM-GG`, `oggi`, `domani`, `dopodomani` o giorno della settimana (prossima occorrenza, oggi incluso; fuso Europe/Rome) | `localita`, `data`, `giorno`, `temperatura_min`, `temperatura_max`, `probabilita_precipitazione`, `descrizione`, solo per oggi `temperatura_attuale` e `ora_rilevazione`, `modello` (ItaliaMeteo ARPAE ICON 2i, griglia di circa 2 chilometri, fino a dopodomani; poi il globale di Open-Meteo), `fonte` | `localita_non_trovata`, `data_non_valida` (fuori dai 16 giorni di previsione, da oggi a oggi + 15), `servizio_non_disponibile`, `parametri_non_validi` |
| `distanza` | Distanza **in linea d'aria** (non stradale) tra due località FVG, calcolata dal codice (emisenoverso) | `da`, `a` | `da`, `a`, `km` (0,1 km), `tipo`, `nota` («il percorso su strada è più lungo») | `localita_non_trovata` (il messaggio dice quale delle due), `servizio_non_disponibile` |

`parametri_non_validi` (l'errore torna al modello perché si corregga) nasce in più punti: gli argomenti non
conformi allo schema (parametro mancante o di tipo sbagliato) sono rifiutati da FastMCP prima che lo strumento
giri, e il client MCP dell'agente (`interpreta_risultato`) li traduce in questo codice; gli strumenti lo
emettono direttamente solo `meteo` (data non riconosciuta) e `cerca_luoghi` (`k` fuori da 1–20); il ciclo dell'agente
lo emette per argomenti non JSON o strumento sconosciuto. `errore_interno` è l'ultima rete di ogni strumento.
Finché il modulo `rag_fvg` del ruolo 2 non è integrato, `cerca_luoghi` è la versione
finta (`CERCA_LUOGHI_FINTO=1`).

## Sviluppo e test

Pacchetti Python: `contratti/` (pacchetto condiviso `contratti_fvg` scritto dal ruolo Applicazione, con
l'aggiunta del ruolo 1 per il contratto 1 in `strumenti.py`), `strumenti/` (server MCP), `agente/`
(servizio FastAPI e ciclo dell'agente).

```
python -m venv .venv
.venv/Scripts/python -m pip install -e ./contratti ./strumenti ./agente --config-settings editable_mode=compat
PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest contratti/tests strumenti/tests agente/tests -q
```

- **Perché `editable_mode=compat`:** con l'installazione editabile predefinita, lanciando pytest dalla radice
  i test di `agente/` non trovano i moduli `tests` e `valutazione` (verificato il 2026-12-04, dopo il passaggio
  a `contratti_fvg`). La modalità `compat` crea file `.pth` che puntano alle cartelle dei pacchetti.
- `PYTHONIOENCODING=utf-8` serve su Windows per l'output con lettere accentate.
- I test di `agente/` richiedono installato anche `strumenti`: due test (`test_con_server_vero` e
  `test_integrazione`) girano contro il vero server MCP collegato in memoria.
- La dipendenza `mcp<2` è fissata di proposito: il codice usa l'API della versione 1 dell'SDK
  (`FastMCP`, `streamablehttp_client`), cambiata nella 2.
- I test non richiedono rete né LM Studio.

## Test e valutazione

- **Test automatici:** senza rete né LM Studio; comandi in «Sviluppo e test».
- **Valutazione end-to-end** (richiede LM Studio con un modello caricato):
  ```
  docker compose up -d
  cd agente && ../.venv/Scripts/python -m valutazione.valuta
  ```
  L'indirizzo dell'agente si cambia con `URL_AGENTE` (predefinito `http://localhost:8001`); il tempo massimo per caso con `TIMEOUT_VALUTAZIONE_S` (secondi, predefinito 3600). I risultati
  finiscono in `agente/valutazione/risultati/`; le tipologie 4, 5, 6 e 7 vanno giudicate a mano.
- **Ripetizioni:** il modello non è deterministico, la stessa domanda può riuscire una volta e fallire
  la successiva. Con `--ripetizioni N` (es. `python -m valutazione.valuta --ripetizioni 3`) ogni caso
  gira N volte e alla fine si stampa, per caso, quante esecuzioni hanno superato i controlli (es. `2/3`).
- **Limite del cerca_luoghi finto:** finché è attivo (`CERCA_LUOGHI_FINTO=1`) conosce solo Cividale del
  Friuli e Udine, quindi i risultati valgono solo per queste; il caso T4 (Venzone, «nessuna evidenza»)
  prova allora il percorso «località fuori corpus». Lo script lo ricorda all'avvio.
- **Tempi massimi:** un turno può durare fino a `MAX_ITERAZIONI` × `TIMEOUT_MODELLO_S` (predefiniti
  6 × 600 s = 3600 s). Per lo script di valutazione `TIMEOUT_VALUTAZIONE_S` (predefinito 3600) è il
  timeout HTTP di lettura per caso: scade se il servizio resta in silenzio per quel tempo, non è un tetto rigido
  alla durata del caso. Chi realizza il client (ruolo 3) deve prevedere un timeout adeguato. Se il modello non risponde
  entro `TIMEOUT_MODELLO_S` l'errore resta `modello_non_raggiungibile`, ma il messaggio dice che il tempo
  massimo è scaduto (non che LM Studio è spento).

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

## Contratti tra i componenti *(da completare)*

Descritti in `docs/contratti.md` (con esempi JSON di successo ed errore) e riportati qui una volta approvati:

- **Contratto 1:** risultati di `cerca_luoghi` (documenti e retrieval → agente), con formato di errore unico
  per tutti gli strumenti.
- **Contratto 2:** messaggi tra interfaccia e agente.

## Fonti e licenza dei contenuti

I testi delle località provengono da **[Wikivoyage in italiano](https://it.wikivoyage.org/)** e sono
distribuiti con licenza **[Creative Commons Attribuzione – Condividi allo stesso modo (CC BY-SA)](https://creativecommons.org/licenses/by-sa/4.0/deed.it)**.
Ogni risposta che usa questi contenuti cita la pagina e la sezione di provenienza con il link.
Previsioni meteo e geocoding: [Open-Meteo](https://open-meteo.com/).

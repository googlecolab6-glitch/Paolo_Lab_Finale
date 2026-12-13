# Contratti tra componenti

> Stato: **contratto 2 approvato dal ruolo Applicazione (2026-11-30), da confermare con il gruppo.**
> Contratto 1: proposta del ruolo Documenti e retrieval sul branch `feature_rag` (README, § Strumenti MCP).
>
> Regola: un contratto cambia solo con una modifica esplicita, segnalata al gruppo, che aggiorna **insieme**
> questo documento, la definizione condivisa nel codice (modelli Pydantic), gli esempi e i test di contratto.

## Contratto 1 – Risultati di `cerca_luoghi` (Documenti e retrieval → Agente)

Definito dal ruolo Documenti e retrieval, vedi `README.md` del branch `feature_rag`. In sintesi:

- ogni passaggio ha un `id` stabile e leggibile (`<Località>#<Sezione>#<n>`, es. `Cividale_del_Friuli#Cosa_vedere#3`),
  oltre a `testo`, `localita`, `sezione`, `url`, `punteggio` e altri metadati;
- gli errori hanno la forma unica `{"errore": "<codice>", "messaggio": "...", "suggerimenti": [...]}`, da usare
  anche per `meteo` e `distanza`;
- `k` è facoltativo e senza valore predefinito: se manca, lo sceglie il RAG (1 o 3 passaggi); un `k` passato vince (1–20);
- `al_coperto` (2026-12-13, facoltativo, da segnalare al gruppo): se vero, toglie i posti sicuramente all'aperto e tiene quelli al chiuso o incerti;
- codici di errore di `cerca_luoghi` legati all'indice: `indice_mancante` (dati o indice non pronti, il messaggio dice perché)
  e `indice_in_preparazione` (il server è appena partito e sta caricando indice e modello: riprovare fra qualche minuto).
- campi facoltativi accanto a `risultati` e agli errori (`nessun_risultato`, `localita_non_coperta` quando un altro filtro è
  stato ignorato o corretto, `parametri_non_validi` di `vicino_a`), che il modello legge così come sono:
  `localita_intesa` (nome corretto o forma breve, Task 9), `localita_ignorata` (il nome della regione, "Friuli Venezia Giulia" o
  "FVG": nessun filtro), `sezione_ignorata` (sezione inesistente o senza passaggi pertinenti: si è cercato in tutte le sezioni) e
  `nota` (la spiegazione in una frase). Modello: `RisultatiCercaLuoghi` in `contratti/src/contratti_fvg/strumenti.py`, esempio
  `esempi/cerca_luoghi_sezione_ignorata.json`.
- *Modifica del Task 10.8 (2026-12-09, dalla batteria dell'integrazione; da segnalare al gruppo):* il codice `sezione_non_valida`
  non esiste più. La sezione è una preferenza: se non esiste o non dà risultati si cerca in tutte e la risposta ha `sezione_ignorata`.
  L'esempio `cerca_luoghi_sezione_non_valida.json` è diventato `cerca_luoghi_sezione_ignorata.json`; il `cerca_luoghi` finto si
  comporta allo stesso modo. I messaggi di `localita_non_coperta` (tranne per i luoghi che esistono fuori dalla guida) e di
  `nessun_risultato` con un filtro `localita` dicono come riprovare.

Il contratto 2 si appoggia su due cose del contratto 1: l'`id` del passaggio (per verificare le citazioni) e il
formato di errore unico degli strumenti (riportato nel campo `strumenti[].errore`).

## Contratto 2 – Messaggi tra interfaccia e agente (Applicazione ↔ Agente)

### Principi

- **L'agente è un servizio HTTP senza memoria.** Ogni richiesta contiene tutto quello che serve al turno.
- **La cronologia la conserva l'applicazione** (database delle conversazioni) e la invia a ogni turno: solo quella
  della conversazione selezionata.
- **Niente streaming** nella versione base: una richiesta, una risposta JSON a fine turno. Estensione possibile a
  fine lavoro: eventi di avanzamento (strumento iniziato/finito) che riusano gli stessi oggetti di `strumenti`.
  Lo streaming dei token è escluso perché mostrerebbe citazioni non ancora verificate dal revisore.
  *Aggiornamento (Task 10.4):* l'estensione c'è, `POST /chat/stream` (sezione "Contratto 2 – streaming
  (estensione)"): il testo in diretta è solo provvisorio e alla fine vale la risposta verificata.

### Endpoint del servizio `agente`

| Metodo e percorso | Scopo |
|---|---|
| `POST /chat` | esegue un turno completo dell'agente |
| `POST /chat/stream` | lo stesso turno, con gli eventi man mano (estensione, vedi "Contratto 2 – streaming (estensione)") |
| `GET /health` | risponde `200 {"stato": "ok"}` se il servizio è avviato (usato dall'healthcheck di Docker Compose) |

`GET /health` non controlla LM Studio: l'agente deve avviarsi anche con LM Studio spento.

### Richiesta `POST /chat`

| Campo | Tipo | Obbligatorio | Descrizione |
|---|---|---|---|
| `id_conversazione` | stringa | sì | identificativo della conversazione; l'agente lo usa solo per i log |
| `messaggio` | stringa non vuota | sì | nuovo messaggio dell'utente |
| `cronologia` | lista di `{ruolo, testo}` | sì (può essere vuota) | turni precedenti, in ordine cronologico, dal più vecchio |
| `cronologia[].ruolo` | `"utente"` \| `"assistente"` | sì | autore del messaggio |
| `cronologia[].testo` | stringa | sì | testo del messaggio (per l'assistente: il Markdown già mostrato, con i marcatori `[n]`) |

- La cronologia contiene **solo testo**: niente risultati degli strumenti dei turni precedenti. Se all'agente
  servono di nuovo dei passaggi, richiama `cerca_luoghi` (coerente con la regola "fonti verificate nel turno").
- L'applicazione invia al massimo gli ultimi `CRONOLOGIA_MAX_MESSAGGI` messaggi (default 20, da `.env`).
- I messaggi di errore salvati nella conversazione **non** vengono inviati nella cronologia.

```json
{
  "id_conversazione": "3f2c9a1e-7b4d-4c1a-9e0f-2a6b8c4d5e10",
  "messaggio": "E se piove sabato?",
  "cronologia": [
    { "ruolo": "utente", "testo": "Cosa vedere a Cividale del Friuli?" },
    { "ruolo": "assistente", "testo": "A Cividale puoi visitare il Tempietto longobardo [1]..." }
  ]
}
```

### Risposta `POST /chat`

L'agente risponde **sempre `200`** con questo JSON, anche quando il turno è fallito (vedi `errore`).
Una richiesta non conforme riceve `422` (validazione di FastAPI).

| Campo | Tipo | Descrizione |
|---|---|---|
| `risposta` | stringa (Markdown) | testo da mostrare; le citazioni sono marcatori `[n]` che rimandano a `fonti[].numero`. Vuota se `errore` non è `null` |
| `fonti` | lista | fonti **verificate** del turno, in ordine di numero |
| `fonti[].numero` | intero ≥ 1 | numero usato nel marcatore `[n]` del testo |
| `fonti[].id` | stringa | `id` del passaggio restituito da `cerca_luoghi` in questo turno (contratto 1) |
| `fonti[].documento` | stringa | titolo della pagina Wikivoyage |
| `fonti[].sezione` | stringa | sezione della pagina |
| `fonti[].url` | stringa | URL della pagina |
| `strumenti` | lista | chiamate agli strumenti del turno, in ordine di esecuzione |
| `strumenti[].nome` | stringa | `cerca_luoghi` \| `meteo` \| `distanza` (\| `salva_itinerario`) |
| `strumenti[].argomenti` | oggetto | argomenti passati allo strumento |
| `strumenti[].esito` | `"ok"` \| `"errore"` | esito della chiamata |
| `strumenti[].errore` | oggetto \| `null` | se `esito = "errore"`: l'errore dello strumento nel formato unico del contratto 1 |
| `strumenti[].durata_ms` | intero | durata della chiamata in millisecondi |
| `citazioni_scartate` | lista di stringhe | `id` citati dal modello ma non presenti nei risultati del turno, scartati dal revisore |
| `errore` | oggetto \| `null` | `null` se il turno è riuscito; altrimenti `{codice, messaggio}` |

**Citazioni.** Il modello cita i passaggi con il loro `id`. Il revisore verifica ogni `id` sui risultati reali di
`cerca_luoghi` del turno, sostituisce quelli validi con `[1]`, `[2]`, … e costruisce `fonti` da quei risultati;
gli `id` non riscontrati vengono tolti dal testo e riportati in `citazioni_scartate`.

**Errori degli strumenti** (es. meteo non raggiungibile, località non coperta): **non** fanno fallire il turno.
Compaiono in `strumenti` con `esito = "errore"`; il modello li segnala nella risposta e prosegue.

**Limite di iterazioni:** non è un errore del turno. L'agente restituisce una `risposta` controllata
(es. «Non sono riuscito a completare la richiesta…») con `errore = null`.

#### Esempio: turno riuscito

```json
{
  "risposta": "Se sabato piove, a Cividale ti consiglio il **Museo Archeologico Nazionale** [1].\n\n| Località | Previsione sabato |\n|---|---|\n| Cividale del Friuli | pioggia, 6–11 °C |",
  "fonti": [
    {
      "numero": 1,
      "id": "Cividale_del_Friuli#Cosa_vedere#3",
      "documento": "Cividale del Friuli",
      "sezione": "Cosa vedere",
      "url": "https://it.wikivoyage.org/wiki/Cividale_del_Friuli"
    }
  ],
  "strumenti": [
    {
      "nome": "meteo",
      "argomenti": { "localita": "Cividale del Friuli", "data": "2026-12-05" },
      "esito": "ok",
      "errore": null,
      "durata_ms": 840
    },
    {
      "nome": "cerca_luoghi",
      "argomenti": { "query": "musei e luoghi al coperto", "localita": "Cividale del Friuli" },
      "esito": "ok",
      "errore": null,
      "durata_ms": 1310
    }
  ],
  "citazioni_scartate": [],
  "errore": null
}
```

#### Esempio: errore di uno strumento, turno riuscito

```json
{
  "risposta": "Non riesco a ottenere le previsioni meteo in questo momento, ma al coperto puoi visitare il **Tempietto longobardo** [1].",
  "fonti": [
    {
      "numero": 1,
      "id": "Cividale_del_Friuli#Cosa_vedere#1",
      "documento": "Cividale del Friuli",
      "sezione": "Cosa vedere",
      "url": "https://it.wikivoyage.org/wiki/Cividale_del_Friuli"
    }
  ],
  "strumenti": [
    {
      "nome": "meteo",
      "argomenti": { "localita": "Cividale del Friuli", "data": "2026-12-05" },
      "esito": "errore",
      "errore": { "errore": "servizio_non_disponibile", "messaggio": "Open-Meteo non ha risposto entro 10 s." },
      "durata_ms": 10004
    },
    {
      "nome": "cerca_luoghi",
      "argomenti": { "query": "luoghi al coperto", "localita": "Cividale del Friuli" },
      "esito": "ok",
      "errore": null,
      "durata_ms": 1205
    }
  ],
  "citazioni_scartate": ["Cividale_del_Friuli#Dove_mangiare#7"],
  "errore": null
}
```

#### Esempio: turno fallito

```json
{
  "risposta": "",
  "fonti": [],
  "strumenti": [],
  "citazioni_scartate": [],
  "errore": {
    "codice": "modello_non_raggiungibile",
    "messaggio": "LM Studio non risponde all'indirizzo configurato."
  }
}
```

### Codici di errore del turno

| Codice | Chi lo genera | Quando |
|---|---|---|
| `modello_non_raggiungibile` | agente | LM Studio spento, irraggiungibile o in timeout |
| `errore_interno` | agente | eccezione imprevista durante il turno |
| `agente_non_raggiungibile` | applicazione | il servizio `agente` non risponde (connessione rifiutata, risposta non valida) |
| `timeout_agente` | applicazione | l'agente non risponde entro `AGENTE_TIMEOUT_S` (default 120 s, da `.env`) |

L'applicazione inoltra all'interfaccia lo stesso formato di risposta anche per gli errori che genera lei, così
l'interfaccia gestisce un solo caso: se `errore` non è `null` mostra un messaggio di errore nella conversazione,
lo salva nel database come messaggio di tipo errore e riabilita l'invio.

### Agente finto

Il servizio `agente` può essere sostituito da un agente finto (stesso endpoint, stesso contratto) che restituisce
le risposte d'esempio di questo documento, scelte in base al messaggio (es. un messaggio che contiene
`errore` produce il turno fallito). Serve all'applicazione per lavorare senza agente reale né LM Studio.

## Contratto 2 – streaming (estensione)

> Aggiunta del Task 10.4 (spec §15.6), senza cambiare `POST /chat`. Nel codice: `EventoTesto`,
> `EventoStrumentoInizio`, `EventoStrumentoFine`, `EventoFine`, `evento_sse` e `leggi_evento` in
> `contratti/src/contratti_fvg/modelli.py`, usati da agente e applicazione.

`POST /chat/stream` riceve **lo stesso corpo** di `POST /chat` (`422` se non conforme) e risponde `200` con
`Content-Type: text/event-stream` (server-sent events). Ogni evento è una riga `data: <json su una riga>`
seguita da una riga vuota; il campo `tipo` dice quale evento è.

| `tipo` | Campi | Quando |
|---|---|---|
| `testo` | `testo` | un pezzo del testo che il modello sta scrivendo (grezzo: citazioni `[F1]` non verificate, km non controllati) |
| `strumento_inizio` | `nome`, `argomenti` | prima di eseguire uno strumento; argomenti non JSON: `{"grezzi": "<stringa>"}` |
| `strumento_fine` | `nome`, `esito` (`"ok"` \| `"errore"`), `durata_ms`, `errore` (formato unico del contratto 1 \| `null`) | dopo lo strumento |
| `fine` | `risposta` (la `RispostaChat` di questo contratto) | ultimo evento, **sempre presente** |

Regole:

- **Il testo provvisorio si cancella a `strumento_inizio`; vale solo `fine`.** Il testo di un giro del modello
  che poi chiama strumenti («Controllo il meteo») non è la risposta; anche il testo dell'ultimo giro va
  sostituito con `fine.risposta.risposta`, che ha le citazioni verificate (`[1]`, `[2]`…) e le fonti.
- `fine` contiene **la stessa `RispostaChat`** che `POST /chat` avrebbe dato per lo stesso turno, anche per i
  turni falliti (es. LM Studio spento: un solo evento, `fine` con `errore.codice = "modello_non_raggiungibile"`),
  per il server MCP giù e per l'agente finto. Dopo `fine` lo stream si chiude.
- Il ragionamento del modello (`reasoning_content` di Qwen3) non viene mai mandato.
- `strumento_inizio`/`strumento_fine` compaiono anche per uno strumento inesistente chiesto dal modello, che
  però non entra in `fine.risposta.strumenti` (come in `POST /chat`).
- Se lo stream si interrompe prima di `fine`, il turno va trattato come un agente non raggiungibile.
- Se il client chiude la connessione, l'agente interrompe il turno.

Esempio (un turno con `cerca_luoghi`; la `risposta` di `fine` è abbreviata):

```text
data: {"tipo":"strumento_inizio","nome":"cerca_luoghi","argomenti":{"query":"cosa vedere","localita":"Cividale del Friuli"}}

data: {"tipo":"strumento_fine","nome":"cerca_luoghi","esito":"ok","durata_ms":1310,"errore":null}

data: {"tipo":"testo","testo":"Ecco "}

data: {"tipo":"testo","testo":"il Tempietto [F1]."}

data: {"tipo":"fine","risposta":{"risposta":"Ecco il Tempietto [1].","fonti":[{"numero":1,"id":"Cividale_del_Friuli#Cosa_vedere#3","documento":"Cividale del Friuli","sezione":"Cosa vedere","url":"https://it.wikivoyage.org/wiki/Cividale_del_Friuli"}],"strumenti":[{"nome":"cerca_luoghi","argomenti":{"query":"cosa vedere","localita":"Cividale del Friuli"},"esito":"ok","errore":null,"durata_ms":1310}],"citazioni_scartate":[],"errore":null}}

```

Lettura in Python: `leggi_evento(riga[len("data: "):])` per ogni riga che comincia con `data: `.

## Aggiunta del ruolo Agente e strumenti (2026-12-04) – codici di `meteo` e `distanza`

> Aggiunta, non modifica: il formato è quello unico del contratto 1, `{"errore", "messaggio", "suggerimenti"}`.
> Da segnalare al gruppo. Nel codice: `contratti/src/contratti_fvg/strumenti.py` (modelli dei risultati di
> `cerca_luoghi`, funzione `errore_strumento`, riconoscimento `e_errore`) ed esempi `esempi/cerca_luoghi_*.json`.

Un risultato di strumento è un errore **se e solo se** ha la chiave `errore`; un risultato riuscito non ha
né `errore` né `ok`.

| Strumento | Codici |
|---|---|
| `meteo` | `localita_non_trovata` (geocoding Open-Meteo senza risultati in FVG), `data_non_valida` (data passata o oltre i 16 giorni di previsione), `servizio_non_disponibile` |
| `distanza` | `localita_non_trovata`, `servizio_non_disponibile` (geocoding non raggiungibile o in timeout) |
| tutti | `parametri_non_validi` (argomenti non conformi: l'agente rimanda l'errore al modello perché si corregga), `errore_interno` |

Precisazioni sull'uso del contratto 2 da parte dell'agente:
- **Citazioni.** Il modello cita i passaggi con etichette brevi `F1`, `F2`… assegnate dall'agente agli `id`
  dei risultati di `cerca_luoghi` (i modelli piccoli ricopiano male gli `id` lunghi). Il risultato è quello
  descritto sopra: `fonti` costruite dai risultati veri, marcatori `[n]`. `citazioni_scartate` riporta le
  citazioni non riscontrate **così come le ha scritte il modello** (es. `F9`), perché un'etichetta inventata
  non ha un `id`.
- **Strumento inesistente.** Se il modello chiama uno strumento che non esiste, riceve `parametri_non_validi`
  ma la chiamata non compare in `strumenti` (che ammette solo i nomi previsti): resta nel log dell'agente.
- **Porte.** Agente `8001` (come da contratto 2); il server MCP degli strumenti passa a `8002`.

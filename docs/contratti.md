# Contratti tra i componenti

> Approvati il 2026-11-30. Un contratto cambia **solo con una modifica esplicita**, segnalata al gruppo,
> che aggiorna insieme questo documento, la definizione condivisa nel codice, gli esempi e i test.
> La definizione nel codice (modelli Pydantic) sta in un unico punto condiviso che tutti i componenti
> importano; il percorso verrà fissato con la struttura del repository.
>
> **Modifiche:**
> - 2026-11-30: aggiunto `SERVIZIO_NON_DISPONIBILE` ai codici di `distanza` (usa anche lui il geocoding
>   di Open-Meteo). Da segnalare al gruppo.
> - 2026-11-30: nell'esempio della risposta riuscita del contratto 2, l'argomento `data` di `meteo` è
>   ora `"sabato"` invece di `"2026-12-05"`. In `strumenti[].argomenti` vanno gli argomenti **così come li
>   ha mandati il modello** (spec §6.2): la data la calcola `meteo`, non il modello. Formato invariato,
>   cambia solo l'esempio (anche in `contratti/esempi/chat_risposta_ok.json`, usato dall'agente finto).
>   Da segnalare al gruppo.
> - 2026-11-30: nello stesso esempio il testo della risposta ora contiene il marcatore `[1]`, che rimanda
>   alla prima voce di `fonti`, e parla del Tempietto longobardo, cioè proprio del passaggio con id
>   `cividale-del-friuli/cosa-vedere/2` (come nell'esempio del contratto 1). Prima citava il Museo
>   archeologico, che non è il contenuto di quella fonte. Formato invariato. Da segnalare al gruppo.

| Contratto | Da → a | Chi lo concorda |
|---|---|---|
| 1. Risultati di `cerca_luoghi` + formato di errore unico | Documenti e retrieval → Agente | ruolo 1 e ruolo 2 |
| 2. Messaggi tra interfaccia e agente | Applicazione ↔ Agente | ruolo 1 e ruolo 3 |

---

## Formato di errore unico (vale per tutti gli strumenti e per l'agente)

Ogni caso non riuscito ha la stessa forma, così l'agente (e l'applicazione) seguono un solo percorso.

```json
{
  "ok": false,
  "errore": {
    "codice": "LOCALITA_NON_NEL_CORPUS",
    "messaggio": "La località «Codroipo» non è presente nei documenti.",
    "dettagli": {"localita_disponibili": ["Aquileia", "Cividale del Friuli", "…"]}
  }
}
```

| Campo | Tipo | Significato |
|---|---|---|
| `ok` | bool | sempre `false` in caso di errore |
| `errore.codice` | stringa | uno dei codici della tabella sotto (MAIUSCOLO_CON_TRATTINI_BASSI) |
| `errore.messaggio` | stringa | spiegazione in italiano, leggibile dal modello e dall'utente |
| `errore.dettagli` | oggetto | informazioni aggiuntive facoltative (può essere `{}`) |

| Componente | Codici |
|---|---|
| `cerca_luoghi` | `NESSUN_RISULTATO`, `LOCALITA_NON_NEL_CORPUS`, `SEZIONE_NON_VALIDA` |
| `meteo` | `LOCALITA_NON_TROVATA`, `DATA_NON_VALIDA` (data passata o oltre l'orizzonte di previsione), `SERVIZIO_NON_DISPONIBILE` |
| `distanza` | `LOCALITA_NON_TROVATA`, `SERVIZIO_NON_DISPONIBILE` (geocoding Open-Meteo non raggiungibile o in timeout) |
| tutti gli strumenti | `ARGOMENTI_NON_VALIDI` (argomenti del modello non conformi: l'errore gli viene rimandato perché si corregga), `ERRORE_INTERNO` |
| agente (contratto 2) | `MODELLO_NON_RAGGIUNGIBILE`, `ERRORE_INTERNO` |

«Nessun risultato» è un errore (`ok: false`), non un elenco vuoto: la traccia chiede una risposta
esplicita e così l'agente gestisce tutti i casi non riusciti nello stesso modo.

---

## Contratto 1 – Risultati di `cerca_luoghi`

### Parametri

| Parametro | Tipo | Obbligatorio | Note |
|---|---|---|---|
| `query` | stringa | sì | testo della ricerca |
| `localita` | stringa | no | filtro per località (nome come nel corpus) |
| `sezione` | stringa | no | filtro per sezione (nome come in Wikivoyage, es. «Cosa vedere») |
| `k` | intero | no | numero di risultati (valore predefinito e massimo da confermare con il ruolo 2) |

### Risultato riuscito

```json
{
  "ok": true,
  "risultati": [
    {
      "id": "cividale-del-friuli/cosa-vedere/2",
      "testo": "Il Tempietto longobardo, uno dei monumenti altomedievali meglio conservati…",
      "localita": "Cividale del Friuli",
      "sezione": "Cosa vedere",
      "url": "https://it.wikivoyage.org/wiki/Cividale_del_Friuli#Cosa_vedere",
      "punteggio": 0.83
    }
  ]
}
```

| Campo | Tipo | Significato |
|---|---|---|
| `id` | stringa | identifica il chunk; **stabile** tra un'ingestion e l'altra (le citazioni salvate restano valide). È la base della verifica delle citazioni |
| `testo` | stringa | testo del chunk ripulito dal markup wiki |
| `localita` | stringa | località (pagina Wikivoyage) |
| `sezione` | stringa | sezione della pagina |
| `url` | stringa | URL della pagina (eventualmente con ancora della sezione) |
| `punteggio` | numero | **più alto = più pertinente**; confrontabile solo tra risultati della stessa ricerca. Come si calcola lo decide il ruolo 2 |

`risultati` contiene almeno un elemento ed è ordinato per `punteggio` decrescente.

### Errori

```json
{"ok": false, "errore": {"codice": "NESSUN_RISULTATO",
  "messaggio": "Nessun passaggio trovato per «terme» nella sezione «Cosa fare» di Sappada.", "dettagli": {}}}
```

```json
{"ok": false, "errore": {"codice": "LOCALITA_NON_NEL_CORPUS",
  "messaggio": "La località «Codroipo» non è presente nei documenti.",
  "dettagli": {"localita_disponibili": ["Aquileia", "Cividale del Friuli", "…"]}}}
```

```json
{"ok": false, "errore": {"codice": "SEZIONE_NON_VALIDA",
  "messaggio": "La sezione «Da vedere» non esiste.",
  "dettagli": {"sezioni_disponibili": ["Cosa vedere", "Come arrivare", "Dove mangiare", "…"]}}}
```

### Da concordare con il ruolo 2
- formato esatto dell'`id` (l'esempio è indicativo; basta che sia stabile e univoco);
- elenco esatto dei nomi di sezione (Wikivoyage usa «Cosa vedere», non «Da vedere»);
- valore predefinito e massimo di `k`.

---

## Contratto 2 – Messaggi tra interfaccia e agente

L'applicazione chiama l'agente con `POST /chat` e riceve **una sola risposta** (niente streaming).
L'agente **non salva nulla**: la cronologia la manda l'applicazione a ogni richiesta, presa dal suo
database e limitata alla conversazione selezionata.

### Richiesta

```json
{
  "conversazione_id": "c-42",
  "messaggio": "Sabato vado a Cividale, cosa faccio se piove?",
  "cronologia": [
    {"ruolo": "utente", "testo": "Ciao, sto organizzando un weekend in FVG"},
    {"ruolo": "assistente", "testo": "Volentieri! Quali località ti interessano?"}
  ]
}
```

| Campo | Tipo | Significato |
|---|---|---|
| `conversazione_id` | stringa | id della conversazione (usato nei log) |
| `messaggio` | stringa | nuovo messaggio dell'utente |
| `cronologia` | elenco | messaggi precedenti in ordine cronologico, solo testo; `ruolo` è `utente` o `assistente`. Le chiamate agli strumenti dei turni precedenti non sono incluse |

### Risposta riuscita

```json
{
  "ok": true,
  "risposta": "Con la pioggia ti consiglio il **Tempietto longobardo**, uno dei monumenti altomedievali meglio conservati d'Europa [1]…",
  "fonti": [
    {"id": "cividale-del-friuli/cosa-vedere/2", "localita": "Cividale del Friuli",
     "sezione": "Cosa vedere", "url": "https://it.wikivoyage.org/wiki/Cividale_del_Friuli#Cosa_vedere"}
  ],
  "strumenti": [
    {"nome": "meteo", "argomenti": {"localita": "Cividale del Friuli", "data": "sabato"},
     "esito": "ok", "codice_errore": null, "durata_ms": 412}
  ],
  "arresto": "risposta",
  "errore": null
}
```

| Campo | Tipo | Significato |
|---|---|---|
| `ok` | bool | `true` |
| `risposta` | stringa | testo in Markdown |
| `fonti` | elenco | fonti citate: **solo id presenti nei risultati di `cerca_luoghi` di questo turno** (verifica nel codice) |
| `strumenti` | elenco | ogni chiamata del turno: `nome`, `argomenti`, `esito` (`ok`/`errore`), `codice_errore` (o `null`), `durata_ms` |
| `arresto` | stringa | `risposta` (il modello ha finito) oppure `limite_iterazioni` (risposta controllata al limite) |
| `errore` | null | `null` |

### Risposta con errore

```json
{
  "ok": false, "risposta": null, "fonti": [], "strumenti": [], "arresto": null,
  "errore": {"codice": "MODELLO_NON_RAGGIUNGIBILE",
             "messaggio": "Il modello linguistico non risponde. Verifica che LM Studio sia avviato.",
             "dettagli": {}}
}
```

Codici: `MODELLO_NON_RAGGIUNGIBILE`, `ERRORE_INTERNO`. L'agente risponde sempre con questo JSON;
se l'agente stesso non è raggiungibile, l'errore lo gestisce l'applicazione mostrandolo nella conversazione.

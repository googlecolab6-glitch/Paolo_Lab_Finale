# Piano – Adeguamento al contratto 2 del ruolo 3 e al formato di errore del ruolo 2

> Deciso dall'utente il 2026-12-04 («fai quel che dice la mail»): si adotta il contratto 2 scritto dal
> ruolo Applicazione (`docs/contratti.md` del branch `feature_app`) e il formato di errore unico del
> contratto 1 del ruolo Documenti e retrieval (`README.md` del branch `feature_rag`).
> Il contratto **non** si modifica: le tre richieste (timeout ≥ 600 s, campo `arresto`, frase sulle
> citazioni con l'`id`) restano proposte da mandare al gruppo.

## Obiettivo
Agente e strumenti parlano esattamente il formato dei colleghi, usando il **loro** pacchetto condiviso
`contratti_fvg` (nessuna definizione riscritta), così il merge con `feature_app` e `feature_rag` è lineare.

## Mappatura delle differenze

| Punto | Prima (ruolo 1) | Dopo |
|---|---|---|
| Pacchetto condiviso | `contratti/contratti` (`contratti`) | `contratti/src/contratti_fvg`, preso **identico** da `feature_app` |
| Porta e salute dell'agente | 8000, `GET /salute` | 8001, `GET /health` |
| Porta del server MCP | 8001 | 8002 (la 8001 ora è dell'agente) |
| Richiesta | `conversazione_id` | `id_conversazione`; `messaggio` non vuoto (422 altrimenti) |
| Risposta | `ok`, `arresto`, `risposta` null in errore | niente `ok` né `arresto`; `risposta: ""` in errore; `citazioni_scartate` |
| Fonti | `id, localita, sezione, url` | `numero, id, documento, sezione, url` (`documento` = località/pagina) |
| Strumenti nella risposta | `codice_errore` | `errore`: oggetto `{errore, messaggio, suggerimenti}` o `null` |
| Errore del turno | `{codice: MAIUSCOLO, messaggio, dettagli}` | `{codice: minuscolo, messaggio}` |
| Errore degli strumenti | `{ok:false, errore:{codice, messaggio, dettagli}}` | `{errore: "codice", messaggio, suggerimenti: [...]}` |
| Risultato riuscito degli strumenti | `{ok: true, ...}` | senza `ok` (come `cerca_luoghi` del ruolo 2); è un errore se ha la chiave `errore` |
| `cerca_luoghi` finto | id `cividale-del-friuli/cosa-vedere/2`, codici nostri | id `Cividale_del_Friuli#Cosa_vedere#3`, codici del ruolo 2 |

Codici degli strumenti (minuscoli, come il ruolo 2):
- `cerca_luoghi` (ruolo 2): `localita_non_coperta`, `nessun_risultato`, `sezione_non_valida`,
  `parametri_non_validi`, `indice_mancante`;
- `meteo`: `localita_non_trovata`, `data_non_valida`, `servizio_non_disponibile`;
- `distanza`: `localita_non_trovata`, `servizio_non_disponibile`;
- tutti: `parametri_non_validi` (sostituisce il nostro `ARGOMENTI_NON_VALIDI`), `errore_interno`.
I vecchi `dettagli` diventano `suggerimenti` (lista di stringhe) dove hanno senso (località e sezioni
disponibili), altrimenti l'informazione resta nel messaggio.

## Scelte interne (non cambiano il contratto)
- **Citazioni:** il modello continua a citare con le etichette `F1`, `F2`… (scelta approvata il 30/11).
  `citazioni_scartate` riporta le citazioni non riscontrate **come le ha scritte il modello** (es. `F9`):
  un'etichetta inventata non ha un id. La nota nel testo resta.
- **`arresto`:** resta un'informazione interna (log); la valutazione riconosce la risposta al limite dal
  testo fisso `RISPOSTA_LIMITE`.
- **Strumento sconosciuto chiamato dal modello:** il contratto ammette in `strumenti[].nome` solo i quattro
  nomi previsti; la chiamata riceve comunque l'errore `parametri_non_validi` (il modello si corregge) ma
  non compare in `strumenti`, e finisce nel log. Da segnalare al gruppo.
- **Modelli del contratto 1** (helper di errore, riconoscimento dell'errore, esempi di `cerca_luoghi`):
  in un modulo **nuovo** `contratti_fvg/strumenti.py`, senza toccare i file del ruolo 3.

## Task (TDD: prima i test aggiornati, poi il codice)
1. Pacchetto: `git checkout origin/feature_app -- contratti/`, rimuovere `contratti/contratti` e il
   vecchio test; aggiungere `contratti_fvg/strumenti.py` + esempi `cerca_luoghi_*` + test.
2. Strumenti: `cerca_luoghi` finto, `meteo`, `distanza`, server (porta 8002) e i loro test.
3. Agente: client MCP, citazioni (`numero`, `documento`, scartate), ciclo, app (`/health`, 8001),
   config (`MCP_URL` → 8002), prompt (`localita_non_coperta`), valutazione; test.
4. Infrastruttura e documenti: `docker-compose.yml`, Dockerfile, `.env.example`, `docs/contratti.md`
   (copia di quello del ruolo 3 + sezione codici di `meteo`/`distanza`), `CLAUDE.md`, README, HANDOFF.
5. Verifica: suite completa verde, build e avvio con `docker compose`, `/health` e `/chat` con
   `AGENTE_FINTO=1`; commit locale e merge `--no-ff` su `dev`.

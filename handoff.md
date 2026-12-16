# Handoff — Progetto finale: assistente di viaggio FVG (parte RAG)

Ultimo aggiornamento: 2026-12-16

Questo file serve a riprendere il lavoro da una sessione all'altra. Contiene lo stato attuale, le decisioni prese
con i motivi e i passi successivi. Va aggiornato alla fine di ogni sessione.

## 1. Contesto

- Progetto finale di gruppo (ITS Alto Adriatico), **traccia B: assistente di viaggio per il Friuli Venezia Giulia**.
- Consegna **entro il 16 dicembre 2026** tramite repository Git (vedi `PF_ARTI_Assistente_agentico_con_recupero_doc.pdf`).
- Gruppo di tre persone. Il mio ruolo è **Documenti e retrieval**: acquisizione, pulizia, chunking, metadati,
  embedding, indicizzazione e strumento `cerca_luoghi`.
- Gli altri ruoli sono "Agente e strumenti" (grafo, MCP, `meteo`, `distanza`) e "Applicazione" (UI web, DB conversazioni,
  Docker Compose).
- In presentazione ognuno deve saper spiegare anche le parti degli altri. Per questo ogni scelta va motivata
  con le alternative scartate e con misure.

## 2. Stato attuale

- **2026-12-16 (giorno della consegna) — agente con LangGraph: FATTO, committato e pushato su `main`** (design `docs/superpowers/specs/2026-12-16-agente-langgraph-design.md`,
  piano `docs/superpowers/plans/2026-12-16-agente-langgraph.md`, eseguito in sessione).
  - `agente/agente_fvg/grafo.py` nuovo: `StateGraph` con nodi `modello`, `strumenti`, `verifica`, `limite` e archi condizionali; il codice dei nodi è quello
    del `for`, spostato senza cambiarlo. `ciclo._ciclo` prepara lo stato e chiama `grafo.GRAFO.ainvoke` (`recursion_limit` = 4 × giri + 5). Import di
    `grafo` in fondo a `ciclo.py` (import circolare). `langgraph>=1.3,<2` nel `pyproject.toml` (provato con 1.3.3, anche nell'immagine).
  - Test: **726** (718 di prima invariati + 8 in `agente/tests/test_grafo.py`). Revisione indipendente: confronto vecchio/nuovo su 6000 turni casuali
    (risposta, messaggi al modello, chiamate agli strumenti, eventi di streaming): **0 differenze**; unica nota (liste modificate in `verifica` non restituite) corretta.
  - Immagine `agente` ricostruita. Prova vera con 3 casi della batteria (s02, o03, w01): **3/3 casi, 4/4 turni**, omonimi 1/1, mediana 2,6 min per turno (`valutazione/risultati/batteria_langgraph_2026-12-16.*`).
  - Documenti: README «Agente» e scelta tecnica «Agente: il turno come grafo di LangGraph», `docs/claude/CLAUDE-agente-e-strumenti.md` (regole),
    slide 17 e nota cambiate solo nella copia locale di `presentazione/` (23 slide, fuori da Git dal 15-12). Presentazione vera (28 slide) `C:\Users\cap\Downloads\ppt progetto finale.pptx` aggiornata: slide 4 «LangGraph e controlli», slide 21 «Un grafo di LangGraph» e nota; originale accanto, «(prima di LangGraph)».
  - Su questo PC (utente `cap`) il `.venv` è Python 3.13 con contratti, agente, strumenti (compat), pytest, langgraph, python-pptx, pyflakes.
  - Ripasso di Giacomo (`C:\Users\cap\Documents\APPUNTI ITS\...\LLM DIC\15-12-26 LLM.md`, fuori dal progetto) aggiornato con LangGraph e la numerazione del deck da 28 (agente 18–24, limiti 27).
  - Resta aperto, solo nel PowerPoint: la slide 26 dice ancora 718 test per «Agente, strumenti, contratti», mentre ora sono 726.
  - **PROGETTO CHIUSO (2026-12-16).** Nessun lavoro previsto. Se si riapre: avvisare Giacomo del grafo e fare il rimedio dei 12 comuni (meteo e distanza con l'elenco dei comuni del RAG).
- **2026-12-15 giorno — test manuali veloci dal sito: 7/10** (`valutazione/test_manuali_2026-12-15.md`). Sui criteri della batteria 10/10: la batteria ridotta regge.
  Ko: dettagli inventati dal modello (pizza a locali veri di Venzone, piatti e «Cividale vicina» a Sacile) e «non è specificato» per Villa Carnera a dicembre.
  La correzione di c02 non è scattata (il modello ha cercato da solo). Il modello mette `al_coperto: true` anche senza pioggia (innocuo qui, rischioso per posti all'aperto).
  **Decisione dell'utente: codice lasciato così.** Commit `9580f6a` pushato su gruppo.
  - **`main` del gruppo = `9580f6a`** (push in avanti da `integrazione-e-avvio-con-docker`, richiesto dall'utente il 15-12; prima `main` aveva solo i 2 commit iniziali). Da avvisare Simone e Giacomo.
  - **Presentazione portata a 25 slide (non committata):** slide 11 «Ogni passaggio porta con sé i dati per filtrare e per citare» (metadati, numeri contati su
    `rag/indice/chunks.jsonl`) e 16 «Che cosa abbiamo provato e scartato» (cross-encoder, ColBERT, DBSF/RRF, HNSW, k fisso, coda, LLM per al coperto; numeri dal README);
    slide 24 dei limiti: riga «Allucinazioni» e avvertenza in rosso sul modello piccolo, esempi del 15-12 nelle note. Ora 1–8 sito, 9–16 RAG, 17–22 agente, 23–25 fine.
    pptx e PDF rigenerati e copiati sul Desktop. python-pptx è in `C:\Users\EliaMezzasalma\venv`, non in `.venv`.
- **2026-12-15 notte — consegna il 16-12, lavoro in autonomia autorizzato dall'utente fino al push** (commit `84a45a5` già pushato su gruppo).
  - **Batteria ridotta FATTA: 14/15 casi, 22/23 turni**, omonimi 2/2 (`valutazione/risultati/batteria_ridotta_2026-12-15.{md,json}`; i 5 ko del 12-12 ora ok).
    Unico ko **c02** (Aquileia, «e per mangiare pesce?»: ristoranti inventati, nessuna ricerca, citazioni «([F])»). Esiti nel README «Esiti della batteria».
  - **Correzione c02 fatta e nell'immagine `agente`** (ricostruita 02:00): `ricerca_dimenticata` cerca anche nei seguiti senza meteo (località presa dalla
    conversazione da `con_la_localita_del_discorso`) e riconosce «[F]» senza numero; 5 test nuovi; `test_risposta_diretta` adattato. c02 rifatto: 2/2 ok
    (ma il modello ha cercato da solo). Giudizio della batteria: segni di chiarimento «non hai specificato», «devi indicare» (a01). Test: 718 + 76 + 51.
  - Esempio della slide 11 misurato con bge-m3: «dove si mangia?» ~ trattoria 0,50, spiaggia 0,46, museo 0,43, castello 0,37.
  - **Presentazione FATTA** in `presentazione/` (`presentazione_assistente_FVG.pptx` + `.pdf`, copiati anche sul Desktop): 23 slide per argomento
    (1–8 sito/back end/architettura, 9–14 RAG, 15–20 agente e strumenti, 21–23 verifiche, limiti, demo), note di ogni slide con «Se chiedono».
    Si rigenera con `presentazione/crea_presentazione.py` (python-pptx; testi delle note in `testi.py`, numeri di 20–22 letti dai risultati da `numeri.py`;
    immagini = schermate vere del sito in `immagini/`); PDF e immagini con `esporta.ps1` (PowerPoint). Niente file .txt (decisione dell'utente).
  - **Committato e pushato: `ea0272d`** su gruppo / `integrazione-e-avvio-con-docker` (verificato con ls-remote). Fuori dal commit: `p.out` e il PDF (`*.pdf` nel .gitignore; il PDF è sul Desktop).
  - Prossimo: presentazione il 16-12. Se si vuole, rifare c02 col modello finché la correzione nuova scatta davvero (finora il modello ha cercato da solo); comuni di meteo/distanza per Giacomo ancora da fare.
- **2026-12-14 sera — DECISO dall'utente: restano bge-m3 e 250** (Task 12–13 ridotti). Lunghezze misurate con bge-m3
  (`valutazione/misure_lunghezza_chunk.py`, risultati in `risultati/misure_lunghezza_chunk.md`): 150 peggiore, 250–1000 quasi uguali, 500 appena meglio in
  recall@5 a pari R@1. Altri modelli confrontati solo sulle caratteristiche; e5-large escluso dall'utente. Scelte nel README.
  - Su Windows l'ambiente `.venv` non carica più bge-m3: Application Control blocca una DLL di pyarrow. La codifica si fa nel contenitore (`codifica_testi.py`).
  - Risposte tagliate: nessuna su 2108 generazioni nei log di LM Studio dal 9 al 14-12 (massimo 6945 token su 8192).
  - **Giro di test manuali fatto dall'utente: 18 ok su 21** (A 7/8, B 5/5, singole 6/8; W1–W5 non riferiti). Ko: A7, S5, S6; esiti in `valutazione/test_manuali_2026-12-13.md`.
  - **Corretti A7 e S6 nell'agente** (DIRE A GIACOMO; `ricerca_dimenticata`, `posti_al_chiuso`, `togli_spiegazioni_inventate`); S5 resta limite noto. Prove vere: A7 2 volte su 2 con posti veri e al chiuso (Basilica di Santa Maria delle Grazie, Battistero), S6 senza spiegazioni inventate, meteo invariato; restano dettagli imprecisi
    (musei e centri commerciali generici, visita guidata al Battistero), una prova di 710 s.
  - **Sito, su richiesta dell'utente (DIRE A SIMONE):** «Sto pensando…», bozza già formattata, pulsante «Mostra ragionamento» (`static/testo.js` nuovo). Niente più passi in diretta.
  - Test: contratti+strumenti+agente **713**, sito **76** (con Node), batteria 50. `rag/` non toccato. Immagini `web` e `agente` ricostruite.
  - **Meteo e distanza, cause per Giacomo** (non corrette; misure in `data/interim/ripresa_2026-12-14/`): la geocodifica non trova 12 comuni su 215 (fra cui
    Gemona del Friuli; «Gemona» sì), scarto mediano 0,26 km ma 5 km per Azzano Decimo: usare `rag/dati/comuni_fvg.json`. Meteo: un solo punto, modello italiano
    entro 3 giorni e poi globale, che differiscono fino a 4 °C (Grado); probabilità di pioggia dal globale e descrizione dall'italiano possono contraddirsi.
  - **Presentazione:** solo ciò che è implementato: bge-m3 e 250 con le motivazioni, niente test né scelte aperte (richiesta del 14-12, sostituisce quella di mettere i risultati).
  - **Niente committato.** Prossimi passi: commit (messaggio scelto dall'utente: «aggiornamento del sito, correzione errori e aggiunta di sto pensando... e tasto per mostrare
    il thinking»), W1–W5, batteria (decide l'utente), avvisare Simone e Giacomo, `main`, presentazione. `p.out` non va committato.

- **2026-12-13 sera — LE TRE PARTI UNITE (richiesta dell'utente). COMMIT «unione di RAG, agente e sito nuovo» sul ramo di integrazione, con il lavoro del 12 e 13-12; PUSH FATTO su `gruppo` (`0e63cd1`).
  Le note più sotto che dicono «non committato» sono di prima.**
  - Sito nuovo di Simone: ramo locale avanzato a `0dcb78b` (5 commit suoi già su gruppo), il nostro lavoro rimesso sopra, nessun conflitto.
  - Giacomo: dai 4 commit rimasti su `gruppo/feature/agente-e-strumenti` applicati a mano `ca067f2` (meteo ICON 2i, «su strada è più
    lungo») e `f23fbeb` (nomi con `_`). Non presi: `bab00a3` (preparazione all'innesto, superata da `strumenti_fvg/rag.py`) e `7c0ba4d` (solo il suo handoff).
  - Copia del lavoro prima dell'unione: `data/interim/ripresa_2026-12-13/base/lavoro_prima_unione_sera.tgz`.
  - Terzo giro di revisione (fatto da Claude, non da un revisore indipendente): `togli_dettagli_inventati` si fidava di un «chiuso il lunedì» di un altro
    posto; `primo_posto` scattava su «quando torno a X, qual è il primo posto da vedere?». Corretti con test.
  - Filtro `al_coperto` nello strumento MCP (toglie solo i «no») e nell'agente con la pioggia; cache del sito corretta (`principale.py`, `index.html`: DIRE A SIMONE);
    via indirizzi della risposta prima, metri di distanza e ingressi gratuiti inventati. Scelte nel README.
  - Test: contratti+strumenti+agente **687**, sito **75**, batteria 50. RAG: 318/318 identiche, due volte. Immagini ricostruite.
  - Sito, su richiesta dell'utente (DIRE A SIMONE): conversazioni fissate con la puntina (colonna `fissata`, migrazione automatica, `NuovoTitolo` → `ModificaConversazione`).
  - Giro di test manuali consegnato in chat: `valutazione/test_manuali_2026-12-13.md`; l'utente incolla le chat, io giudico e calcolo i totali per le slide.
  - Prove col modello vero (file `prove5.txt`, `finale5.txt` in `data/interim/ripresa_2026-12-13/`): `g01` ×2, `s01`, meteo e distanza ok; `k03` rifatto dopo la correzione: ok (museo Gortani, niente indirizzo di Udine).
  - **PROSSIMI PASSI:** (1) l'utente fa i test manuali e incolla le chat: giudicare sugli esiti attesi, correggere i ko, totali per le slide; (2) push fatto; (3) batteria: decide
    l'utente fra completa (4–6 h), ridotta (~15 casi, 1–1,5 h, consigliata) e nessuna (allora scrivere nel README che 48/53 è del 12-12, prima delle ultime correzioni); (4) revisione
    indipendente, se d'accordo; (5) avvisare Simone e Giacomo; (6) unione su `main` col gruppo e prova di avvio da zero su un altro PC; (7) presentazione; Task 12–13 per ultimi o come
    sviluppo futuro, da decidere.
  - **Decisione dell'utente:** NON aggiungere la frase «la guida non riporta indirizzo e orari». Per il museo di Tolmezzo (Palazzo Campeis) quei campi sono vuoti anche
    nella pagina originale di Wikivoyage; solo 11 schede su 161 fra musei, palazzi e castelli hanno gli orari. Si toglie il dato sbagliato e basta.
  - **Presentazione (quando la chiederà):** due punti sullo streaming (il testo finale può differire dalla bozza ed è voluto; attesa quando il modello riscrive) e tre file .txt
    «slide N: testo», uno a testa, tutti nella repo; `rag.txt` in copia anche sul Desktop dell'utente.
  - Revisione indipendente del codice di stasera NON fatta.
  - `g01` col modello vero, prima di queste correzioni: giro 1 senza «chiuso al pubblico», ma «Ponte del Diavolo… passeggiata al coperto» è sbagliato (modello).

- **2026-12-13, dalle 13:15 — IN CORSO: correzione dei punti imperfetti, via dato dall'utente** (in ordine 1–5, in autonomia finché non dice di
  fermarsi, con aggiornamenti ogni tanto; niente commit né push senza un suo sì).
  - **Vincolo dell'utente: il RAG deve continuare a funzionare come prima; se una correzione lo peggiora, non si fa.** Quindi si lavora solo
    nell'agente, senza toccare `rag/`. Nella scratchpad della sessione (temporanea), cartella `base/`: copia del lavoro, impronte dei file di
    `rag/` e `strumenti/`, e `rag_prima.json` con le risposte di `cerca_luoghi` a 318 domande dei set, da riconfrontare alla fine.
  - **Piano deciso con l'utente (14:20):** oggi pausa dalle 16 alle 20 con il PC spento; **stasera dalle 20 solo** prove vere rimaste, correzioni,
    test, confronto del RAG sulle 318 domande e ricostruzione delle immagini, test manuali dal sito. **Domani 14-12:** batteria completa (4–6 ore al ritmo di oggi),
    correzione dei ko, recap e messaggio di commit (solo con il suo sì). Alla riaccensione: avviare Docker e LM Studio.
  - **Stato alle 15:35: punti 1–4 scritti, 645 test verdi (contratti+strumenti+agente), sito 56, batteria 50.** L'immagine `agente` è ancora quella
    vecchia: il sito non ha queste correzioni. Esiti col modello vero (agente lanciato dal codice, non dal contenitore):
    1. Orari (`orari.py`): `s02` **3 su 3** (prima 0 su 5). `s01` prezzo giusto, non ha scritto orari: la correzione lì è verificata solo sulla risposta salvata.
    2. Conversazioni (`ricerche.py`): `k03` **2 su 2** con il codice corretto; `k01` **4 messaggi su 4** (festival a Monfalcone, castello a Duino).
    3. `g01` **1 su 1** negli strumenti (meteo di sabato, Udine a 15 km, fonti), ma diceva «chiuso al pubblico» di Duomo e Tempietto: inventato.
    4. Testo delle ricerche vuote: visto giusto 2 volte.
    Dettagli inventati («chiuso al pubblico», «Via San Vito, 12» a Tolmezzo): ora tolti da `togli_dettagli_inventati` (`frasi.py`), con test, non ancora
    provato col modello.
  - **Revisione indipendente, due giri fatti** (9 difetti più minori, poi 3 regressioni e 3 minori: corretti con test). Venuti dopo e NON rivisti:
    `primo_posto`, `togli_dettagli_inventati`. Limiti accettati: parole comuni simili a un paese («gradi»/Grado), «mar» nelle date abbreviate, periodi
    diversi non abbinati ai giorni.
  - **File per riprendere:** `data/interim/ripresa_2026-12-13/` (fuori da Git): `prova.py N uscita.json "domanda"...` (agente dal codice, modello vero),
    `foto_rag.py` + `base/rag_prima.json` (confronto del RAG), `verifica_orari.py`, `conv.py`, `giro1.txt`/`giro2.txt` (esiti), `base/lavoro_2026-12-13.tgz`
    (copia del lavoro prima delle correzioni). Sostituisce la scratchpad citata sopra, che un riavvio può cancellare.
  - **STASERA DALLE 20, richieste dell'utente (13-12, 15:35), in quest'ordine:**
    1. Docker e LM Studio accesi (`qwen/qwen3-8b`).
    2. **Il dettaglio inventato di `g01` non deve più comparire** («chiuso al pubblico» per Duomo e Tempietto di Cividale): `togli_dettagli_inventati` è
       scritto e ha i test, va provato col modello vero (`g01` ×2 almeno) e corretto finché non sparisce. Poi `k03` ×1 e `s01` ×1.
    3. Terzo giro di revisione su `primo_posto` e `togli_dettagli_inventati`; correzioni, test, riconferma del RAG (318 domande).
    4. **Sito aggiornato del collega (Simone, `app/`):** `git fetch gruppo`, guardare se ci sono novità e mostrarle all'utente PRIMA di unirle
       (il lavoro qui non è committato: niente merge o checkout alla cieca).
    5. Ricostruire le immagini (`docker compose up -d --build`): serve PRIMA dei test manuali, altrimenti il sito usa l'agente vecchio.
    6. **Test manuali dal sito**: il giro già pronto `valutazione/test_manuali_2026-12-11.md` (20–30 min).
    Se le novità del collega arrivano dopo, ricostruire di nuovo la sola immagine del sito. Domani la batteria completa.
- **Elenco dei punti da correggere (richiesta dell'utente, 2026-12-13; promemoria dato, via ricevuto).**
  Al suo via: correggere e verificare tutto ("controlla tutto"); **solo a lavoro finito** recap e messaggio di commit consigliato. Il commit
  del lavoro del 2026-12-12 aspetta quel momento: niente commit né push senza un suo sì esplicito. Punti da correggere:
  1. **Orari riportati male** (Casa Carnera, `s02`, 3 volte su 3): guida «Maggio-Ottobre: DOM 15:00-19:00», risposte «sabato» o «dal 15 ottobre al
     31 maggio»; una volta anche «provincia di Trieste». La batteria lo segna ok: serve anche un controllo più severo nel caso `s02`.
  2. **Cividale, sabato e pioggia** (`g01`): `meteo`/`distanza` non sempre chiamati, posti senza fonte se qualche ricerca trova passaggi.
  3. **Conversazioni lunghe**: `k01` (festival a giugno cercato in tutta la regione, non a Monfalcone), `k03` (a Tolmezzo Palazzo Frisacco
     invece del museo carnico).
  4. **Testo fisso generico** per le ricerche vuote: non dice che cosa si è cercato.
  5. **Verifiche mancanti**: revisione indipendente del codice del 2026-12-12 (con subagenti solo se l'utente è d'accordo) e batteria completa
     sul codice definitivo (~3 h 30; dopo le ultime due correzioni provati solo 14 casi).
  Poi: "test manuali" (giro già pronto) e spec dei Task 12–13. Consegna il 16 dicembre.
- **2026-12-12 (mattina) — FINITO, NON COMMITTATO (serve l'ok dell'utente).** Richiesta: prima le misure, poi le correzioni se convengono, nell'ordine
  «Sesto in Alto Adige» → filtro della sezione → «a Legnano»/«a Cordova», tutto prima dei test manuali. Recap all'utente alle 13.
  - **Sesto in Alto Adige: FATTO nel codice.** Il dump non conosce nessun altro «Sesto», quindi `fuori_dal_fvg` non ha prove. Nuova
    `area_indicata` (domanda.py) e messaggio `IN_UN_AREA_ESTERNA` (ricerca.py): nome da noi solo abbreviato + area esterna → non coperta,
    senza invito a riprovare né suggerimenti. Solo se il dump non conosce altri luoghi con quel nome: «Moggio in Austria» resta
    come prima (caso `o05` della batteria, atteso Moggio Udinese; la prima versione lo bloccava, corretta subito). «Sesto in
    Sudtirolo»: vedi sotto.
  - **«a Legnano»/«a Cordova»: FATTO nel codice.** Su 5833 luoghi esterni di una parola 13 diventavano località nostre; ora un luogo
    esterno noto si corregge solo se dista un errore da tastiera (`errore_da_tastiera`): restano Saris, Sonico, Vivario, Saviano.
  - **Sezione (c01): FATTO nel codice** (`Parametri.margine_sezione`, `cerca_luoghi`). Margine scelto **0,15** (non 0,25): 0 risposte giuste perse su 333 ricerche con la
    sezione giusta, 290/342 recuperate con quella sbagliata (0,25: 200); su 104 domande nuove 0 perse, 2 guadagnate, 58/66 (0,25: 46).
    Escluse le domande generiche. Script `esplorazione/sezione_filtro_margine.py`, `sezione_filtro_verifica.py`.
  - Test veloci del RAG: **685** verdi (prima 652), altri pacchetti 409. Immagine `mcp` ricostruita, casi giusti nel contenitore.
  - **Verifiche del RAG FATTE:** `misure_ricerca` identico; scheda 5 15/15 e 5/5; scheda 6 15/15 e 4/5 (Codroipo, già approvato);
    `misure_prodotto --refusi` nessun refuso vero perso (solo «sornico» non diventa più Sgonico); test lenti 9 passati + 1 xfail; batteria 50, app 56.
  - **Batteria mirata con l'agente:** ok c01 2/2, Legnano, Cordova, o05. **KO Sesto (1 su 3) e o03 «musei a Ronchi in Veneto» (0 su 3):**
    Qwen3 toglie la regione e passa `localita="Sesto"`/`"Ronchi"`; con il nome completo il RAG risponde giusto.
  - **Regione tolta dal modello: FATTO in `agente/agente_fvg/ciclo.py` (di Giacomo, approvato dall'utente).** `nomi_con_la_zona` e
    `_con_la_zona`: prima di `cerca_luoghi` si prova il nome completo scritto dall'utente, tenuto solo se il RAG conferma che è fuori
    regione («Non proporre località» nel messaggio); «Moggio in Austria» (o05) non cambia. Nessun falso allarme su 1597 frasi dei set.
    25 test in `agente/tests/test_zona_tolta.py`. Anche «Sesto in Sudtirolo» ora riconosciuto (`_NOMI_DEL_SUDTIROLO`, domanda.py).
  - Test veloci ora: RAG **689**, contratti+strumenti+agente **434**. Immagini `mcp` e `agente` ricostruite (13:00 circa).
  - **Prove dal sistema vero FATTE (13:50):** Sesto 3/3, Ronchi in Veneto 3/3 (il modello ha passato da solo il nome intero; controllo
    verificato a parte sul RAG vero, 10/10), Sudtirolo, seguito su Ronchi, c01, Legnano, Cordova, t02 (4/4) ok. Ko o05: distanza
    inventata dal modello e tolta dalla verifica (difetto noto, non del controllo).
  - **Posti inventati dopo «non coperta» («Ronchi di Calazio», «Ronchi di Pertisa»): FATTO (approvato dall'utente).** `senza_esempi_inventati`
    in `ciclo.py` toglie la parentesi o la frase; il controllo sulla regione vale anche se al seguito il modello passa un nome nostro mai
    detto. **Prove finali (14:56): conversazione su Ronchi 3/3, Sesto e c01 ok; ko solo o05 (distanza inventata e tolta, 2 ko su 3 oggi).
** (Ko del giro delle 14:15: «e dove si mangia?» finiva su Ronchi dei Legionari). Test altri pacchetti **456**. Immagine ricostruita 14:27.
  - **SECONDA PARTE, FATTA dalle 15:05 (richiesta dell'utente: i punti imperfetti vanno corretti; lavoro in autonomia fino alla fine, dalle
    18 l'utente non risponde; niente commit né push senza un suo sì esplicito).** Tutto in `agente/agente_fvg`, con TDD:
    (1) o05: la frase con una distanza o una strada che non viene dagli strumenti si toglie intera (nuovo `frasi.py`); se l'utente chiede una
    distanza resta l'avviso di oggi; (2) luogo fuori guida: risposta fissa del codice quando ogni strumento del turno dice «fuori» (su Sesto il modello
    aggiungeva frasi false); (3) controllo della regione anche per `meteo` e `distanza`, con conferma del RAG; (4) difetto trovato oggi: meteo
    per «Cordova» dà Cordovado (la geocodifica completa i nomi). **FATTO** (15:45): anche (5) risposta senza strumenti su un
    luogo fuori guida → la verifica il codice; test altri pacchetti 500; 6 casi nuovi nella batteria (z01–z06, ora 53); immagine ricostruita; o05 ok 3 volte su 3.
    L'utente ha detto NO al commit: aspetta il recap.
    **Batteria completa (16:00–19:26): 48/53 casi, 69/75 turni, omonimi esteri 12/12** (stessi 47 casi di ieri: 42, erano 39). Poi due
    correzioni: località aggiunta dal modello (s02, margine 0,15) e testo fisso se tutte le ricerche sono vuote. **Verifica finale sul
    codice definitivo (21:45): 14 casi tutti ok** (s02 ×3). Test altri pacchetti **510**. Ko rimasti, del modello: g01, k01, k03 (README «Esiti»).
    **LAVORO FINITO. NIENTE COMMIT: l'utente ha detto no; recap consegnato, aspettare il suo ok esplicito.** (2026-12-13: prima si correggono i punti imperfetti, vedi sopra.)
  - Dopo le correzioni dei punti imperfetti: "test manuali" = giro già pronto `valutazione/test_manuali_2026-12-11.md`; poi spec dei Task 12–13.
- **2026-12-11 (08:30): piano del giorno deciso dall'utente, a blocchi.** Alle 08:17 immagini ricostruite con A, B, C (build ok,
  stack sano) e test veloci rifatti: 346 + 101 + 652 verdi. Blocchi: (1) t02 + c03 ×3 (in corso dalle 08:17, risultati in file a parte
  nella scratchpad, non nel cumulativo); (2) giro completo della batteria mirata (15 casi del giro 6); (3) ko → correzioni con TDD e
  rilancio; (4) verifiche "controlla tutto" (test lenti, `misure_ricerca`, schede 5/6, refusi, revisione indipendente, documenti) →
  **resoconto ~13:00 con richiesta di ok al commit: lì FERMARSI e aspettare l'utente a ogni costo**; poi, in autonomia (anche sul
  metodo): (5) ritaratura dei refusi nel testo con casi di prova separati da quelli di misura (proposta: parole del resto del dump
  fuori da vocabolario e guida, divise con un hash in taratura/misura; regola riaccesa solo con (A) = 0 e (B) < 1% sulla metà di
  misura e saldo positivo) e (6) soglia con il filtro località (caso Tolmezzo `k03`) → resoconto e commit; (7) batteria completa
  (45 casi) sul codice finale; stop per oggi, resoconto **prima** dei Task 12–13 per trattarne insieme le spec.
  **Promemoria (utente):** nel resoconto di fine blocco 6 ricordargli i "test manuali" dal sito (funziona davvero nell'uso concreto?).
  **08:55, ripetizione 1:** c03 **ko di nuovo** (come nel giro 6): al terzo turno "c'è qualche festa in autunno?" il modello passa la
  domanda intera come `query` con `sezione="Eventi"` e **senza** `localita="Venzone"`; la risposta mette prima la Festa della Zucca di
  Venzone ma aggiunge Spilimbergo. Errore sistematico del modello nei seguiti senza nome di luogo; la cronologia del contratto ha solo
  ruolo e testo (niente chiamate dei turni prima) e il prompt di Giacomo non ha una regola sui seguiti. Da correggere nel blocco 3
  (ipotesi in esame: regola del prompt sui seguiti e/o controllo nella revisione della bozza). t02 in corso.
  **09:30:** ripetizioni 1–2 (immagini con A, B, C): **t02 ok 2/2** (ko nei giri 4–6 di ieri), c03 1/2; ripetizione 3 in corso.
  **Correzione D (seguito senza località, c03), fatta con TDD, NON ancora nelle immagini:** in `agente/agente_fvg/prompt.py` una frase
  («Se il messaggio continua la conversazione su una località senza nominarla … passa quella località in `localita`», esempio
  Gemona/«e dove si mangia?», diverso dai casi di batteria); in `agente/agente_fvg/ciclo.py` `_problema_del_seguito` nella revisione
  della bozza: scatta solo con cronologia, ogni `cerca_luoghi` del turno senza `localita`/`vicino_a`, passaggi da ≥ 2 località e
  messaggio che non allarga la ricerca (`_ALLARGA`: regione, Friuli, FVG, ovunque, altrove, altre località); chiede UNA riscrittura,
  il modello decide la località. Test: +13 in `test_revisione.py`, +1 in `test_prompt.py`; agente+colleghi **360** verdi. Poi: rebuild
  dell'agente, giro completo della batteria mirata (~09:50–11:20), ko, verifiche, resoconto ~13:00–13:15.
  **10:25:** ripetizioni finite: **t02 3/3, c03 2/3** (risultati `rip1–3.json/.md` nella scratchpad della sessione). Agente
  ricostruito con D (09:47, verificato `_problema_del_seguito` nell'immagine). **Giro 7** (15 casi, con A–D) dalle 09:50, risultati in
  `giro7.json/.md` nella scratchpad (non nel cumulativo): a 2/15, c02 ok, **c03 ok**. Verifiche RAG in parallelo: test lenti **9 + 1
  xfail** (come prima, 12 min perché la CPU è condivisa con la batteria); in corso `misure_ricerca`, schede 5/6, refusi.
  **10:40, revisione indipendente (subagente) di A–D: "con correzioni"** — 4 importanti (A: nome con apostrofo rovinato, nota
  composta messa intera in testa; B: falsi positivi «è stato diverso», «fuori dal Friuli» dopo `distanza`, «limitate al Friuli»;
  D: scattava sui passaggi e non sulle fonti citate, «in zona/dintorni» non riconosciuti) e minori. **Tutti corretti con TDD** (+17 test,
  agente+colleghi **376**, sito+batteria 101) e scritti nel README (voce «Revisione indipendente del 2026-12-11», con i limiti rimasti).
  Seconda verifica del revisore: pronto dopo due ritocchi minori (apostrofo nella sezione, «regione del Friuli»), fatti con test (378 verdi). Il giro 7 gira sull'immagine di PRIMA di queste correzioni: a fine giro rebuild e rilancio dei
  **11:05, giro 7 a 12/15: 10 ok, ko n02 e o05.** n02 Klagenfurt: risposta giusta nel merito («non è un comune del Friuli Venezia Giulia, ma una città austriaca») senza `cerca_luoghi` e senza i segni di assenza → B riconosce anche «non è un comune/una località/una città del/in Friuli» (turno senza strumenti) e la batteria ha il segno «non e un comune del friuli». o05 Moggio in Austria: la bozza citava i passaggi e aveva solo una distanza inventata; la riscrittura ha tolto la distanza ma anche ogni citazione e ha inventato «SS 484» → **correzione E**: se la riscrittura ha più problemi «residui» della bozza (quelli che il codice non corregge da solo: tutti tranne distanze e note), vale la bozza già verificata (`_problemi_residui`). Test +3 in `test_revisione.py`, +1 in `test_batteria_integrazione.py`. Poi: fine giro 7 (~11:30), rebuild, rilancio di ko + casi con revisione + c03 e t02, misure RAG, documenti, **resoconto ~13:15** e attesa dell'utente.
  **11:15, verifiche RAG finite (codice con C):** test lenti 9 + 1 xfail; `misure_ricerca` identico salvo il tempo per ricerca (0,68 s di mediana con la CPU occupata dalla batteria: file rimesso com'era); schede 5 e 6 identiche (15/15; 15/15 e 4/5 senza risposta, cioè Codroipo approvato ieri); `misure_prodotto.md` (refusi) identico.
  **11:35, giro 7 finito: 12/15** (ko n02, o05 → corretti con B allargata ed E; ko t02: Ronchi in Piemonte con `cerca_luoghi` chiamato ma «non figura nella guida» non riconosciuto e «**Ronchi di San Vito**» inventato → segno «non figura» e **correzione F** `_luoghi_proposti_inventati`: nei turni con `localita_non_coperta`, grassetti non presenti nei risultati → riscrittura). Test 384 + 103 verdi. Agente ricostruito con A–F (verificato nell'immagine). **Giro 8** dalle 11:35 su 9 casi (n02 o05 t02 c03 + c02 o03 k02 t01 f01, quelli con revisione nel giro 7), risultati `giro8.*` nella scratchpad. Poi resoconto ~13:15.
  **11:35 (bis):** terza verifica del revisore: F scattava anche dopo una ricerca ripetuta riuscita (Cormons) → giro 8 FERMATO dopo pochi minuti (risultati falsati), F ristretto (solo errori senza invito a riprovare, spento da una ricerca riuscita, apostrofi/punteggiatura/messaggio dell'utente), E senza F e seguito, segno «non figura nella/nel». Test 390 + 103. Agente ricostruito, **giro 8 rilanciato alle 11:33** sugli stessi 9 casi.
  **12:40, giro 8 a 8/9 casi: 7 ok** (n02, o03, k02, c03, c02, f01, t01; i ko n02 e c03 del giro 7 risolti). Ko **o05** (Moggio in Austria): stavolta la riscrittura tiene le citazioni, ma il modello scrive una distanza dell'aeroporto da Moggio, tolta dalla verifica delle distanze (oscillazione del modello, non un difetto dei controlli). Controllato: la fonte [2] con id `Laguna_di_Marano#Come_arrivare#1` e documento «Moggio Udinese» è voluta (scheda dell'aeroporto condivisa, `citata_in` contiene Moggio Udinese). 
  **12:45, giro 8 finito: 7/9 casi, 19/21 turni** (70 min). Ko **t02** solo al turno Cormons: Ronchi in Piemonte ora ok (nessun omonimo proposto, segni di assenza riconosciuti), ma su Cormons (località solo nominata: nota A in testa, poi ricerca senza `localita` riuscita) il modello inventa «**San Vito di Cadore**» (Veneto) e «Castello di San Vito», assenti dai tre passaggi citati: F non scatta perché dopo la terza verifica vale solo per le località non coperte. Possibile correzione G (F anche nei turni con la nota «non descrive», con un messaggio vero per quel caso) da proporre all'utente. Revisione indipendente mirata su E/F: **con correzioni**, F scattava su ogni grassetto non luogo (titoletti «**Attenzione:**», «**Cosa vedere a Udine**», etichette [F1]) → solo grassetti con forma di nome proprio, senza due punti, etichette e virgolette; E: vale la riscrittura se solo lei ha cercato. poi ricontrollo: la regola dei due punti toglieva le liste di alternative → elenco di parole da titoletto. Test 409 + 103. Agente ricostruito alle 13:1x (verificato nell'immagine). F mai scattato nel giro 8: esiti validi. Ricontrollo finale del revisore: **pronto**. RAG veloci verdi. Resoconto alle ~13:25 e ATTESA dell'ok al commit.
  **14:30:** l'utente ha approvato: commit **faefd9c** «Batteria mirata ed altre correzioni a agente e RAG» (senza p.out e cosa_mi_serve), **pushato** su gruppo/integrazione-e-avvio-con-docker. Correzione G misurata (decisione delegata dall'utente: farla solo se vale la pena) su 138 turni veri con le ricerche rifatte: 14 turni con la nota «non descrive» (solo Tarcento, Cormons, Codroipo), G scatterebbe in 4 (1 giusto, 3 titoletti), la variante spezzata in 2 (1 e 1) → **SCARTATA**, F resta com'è; motivi e numeri nel README. Prossimo: blocco 5 (ritaratura dei refusi nel testo), poi 6 (soglia Tolmezzo) → resoconto + commit e promemoria test manuali.
  **Decisione dell'utente (dopo le 14:30):** dopo i blocchi 5–6 niente commit e niente attesa; proseguire fino alla fine e dare SOLO il
  resoconto finale dopo la batteria completa (~21).
  **Blocco 5 (refusi nel testo): regola dei nomi di una parola RESTA SPENTA.** Ripiego dopo la correzione di prima, casi nuovi (883 parole
  del dump intero per (A), 296 varianti dei nomi per recuperi e (B)), metà fisse md5 taratura/misura. Regola com'è: (A) +187/+218.
  Variante stretta (una lettera, errore da tastiera): misura 14/152 recuperati, 0 (B), **2 (A)** («trat» → Trieste, «usine» → Udine)
  → criterio (A) = 0 non rispettato. Script `esplorazione/ritaratura_refusi_testo.py`, spec §14.11, README. Trovato: la correzione di
  oggi nel testo trasforma già luoghi esterni in località («a Legnano» → Lignano, «a Cordova» → Cordovado; il filtro invece dice non
  coperta): coerente con §14.10, da decidere con l'utente.
  **Blocco 6 (soglia Tolmezzo): soglia RESTA 0,48.** Solo domande con filtro località: 0 respinte già a 0,48 in ogni gruppo; abbassarla
  toglie negative (ufficiale 14/16 → 11/16 a 0,47). Script `esplorazione/soglia_con_filtro.py`, README.
  **Blocco 7 (batteria completa, 14:31–17:51, codice faefd9c): 39/47 casi, 59/68 turni, omonimi 5/6** (primo giudizio 38/47, 57/68;
  +2 segni di assenza «non è parte del», «non esiste», con test). Giro del 2026-12-10 rigiudicato uguale: 42/47, 62/68. Migliorati c03 e
  t02 (le A–F); peggiorati m03, c01, o05, g01, t01 → rieseguiti 2 volte (`valutazione/risultati/ripetizioni_2026-12-11/`): m03 e o05 ok
  2/2 (caso), t01 1/2, **c01 0/2 (RAG: `sezione="Cosa fare"` tiene solo Trieste 0,527, Bordano 0,879 in «Cosa vedere»; misura su 54
  ricerche con sezione: unico distacco grande, +0,35)**, g01 0/2 (modello: `meteo` per sabato non chiamato; una volta «domani», che di
  venerdì è sabato → il giudice ora confronta le date, con test). m03: filtro fuori tema, voto rifatto 8 volte = 7 OK 1 FUORI. Ko stabili
  di prima: s02, k01, k03 (modello). Risultati in `valutazione/risultati/batteria_integrazione.*`, README «Esiti della batteria» e due
  limiti nuovi (sezione con un solo passaggio debole: rimedio PROPOSTO, non applicato; filtro fuori tema raro su domande scritte male).
  Test batteria 50. NIENTE commit: resoconto finale all'utente con proposta di commit, decisioni aperte (rimedio sezione, «a Legnano»),
  promemoria test manuali, spec Task 12–13 insieme.
  **Sera, dopo il resoconto:** l'utente ha approvato: commit **1590b1b** «controllo delle cause dei ko: principalmente derivati dal
  modello» (senza p.out), **pushato** su gruppo/integrazione-e-avvio-con-docker. Preparato il giro di test manuali dal sito
  `valutazione/test_manuali_2026-12-11.md` (Palmanova in catena, Muggia con refuso, Sesto in Alto Adige, Bassano, Manzano, Miramare
  senza orari, frase senza senso, meteo a Capodanno; facoltative; riavvio finale), esiti verificati sul RAG e con `distanza`; non
  committato. **Prossima sessione (richieste dell'utente):** APPENA ENTRA, PRIMA dei test manuali, ricordargli la decisione sul filtro della
  sezione (c01: rifare la ricerca senza sezione se il primo passaggio supera di ~0,25 quello della sezione, margine da misurare sui set)
  e su «Sesto in Alto Adige» nel filtro `localita`, così che i test si facciano sul sistema già sistemato; poi, quando scrive "test manuali" rimandargli ESATTAMENTE quel giro (A6: ricalcolare
  la prossima domenica se non si prova il 12/12), raccogliere ok/ko e analizzare i ko; da tenere d'occhio B3: con
  `localita="Sesto in Alto Adige"` il RAG dà il messaggio generico che invita a riprovare senza località (nel testo invece riconosce
  l'Alto Adige come fuori dal FVG) → rischio Sesto al Reghena. Poi decisioni aperte (rimedio della sezione, «a Legnano») e spec
  dei Task 12–13 insieme.
  soli casi in cui è scattata la revisione (log `Revisione della bozza` dell'agente) più c03 e t02.
- **2026-12-10 mattina: test manuali F1–F8 + catene C1–C4 fatti dall'utente** (esiti in `valutazione/test_manuali_2026-12-09.md`).
  Ok: F1, F3, C1–C4, F7, F8 (dettagli C1/C2 verificati sui passaggi). **Ko e cause** (verificate rifacendo le chiamate nel container
  `mcp` e leggendo `conversazioni.db`): **F6** risponde sui mondiali 2006 (regola fuori tema del prompt ignorata a metà di una
  conversazione lunga; in batteria passava solo come primo turno); **F4** "Ronchi in Piemonte": nessuna chiamata a `cerca_luoghi`,
  inventa "Ronchi di Caluso (Cuneo)"; **F2** treno per Sauris: l'agente toglie "treno" dalla query e il RAG con "come arrivare" dava
  k=1 (solo "In auto"); **F5** Cormons: il messaggio invita a riprovare senza filtro ma la domanda generica senza filtro dava di nuovo
  errore (nessun passaggio fuori da Eventi), e il modello riempie con posti inventati (San Vito di Cadore, in Veneto). Prova 3 (riavvio)
  non riportata dall'utente. **Decisioni dell'utente:** correggere il RAG (F2, F5) e l'agente con la strada (a) = prompt di Giacomo
  rinforzato (fuori tema a ogni turno, `cerca_luoghi` prima di dichiarare una località non coperta, niente posti fuori dai risultati);
  se non basta, strada (b) = controllo nel codice. Lavoro sul ramo `integrazione-e-avvio-con-docker`, niente commit senza ok.
  **Fatto (TDD):** `domanda.py` `_MEZZI`: "come arrivare" senza mezzo → k=3, con un mezzo → 1; `ricerca.py`: comune del FVG senza
  pagina in una domanda generica → passaggi che lo nominano (elenco, senza soglia) + `nota` "'X' è un comune … che la guida non
  descrive: questi passaggi lo nominano soltanto"; luoghi fuori regione invariati. 648 test veloci verdi. **Restano:** prova sul
  corpus vero, misure (misure_ricerca, schede 5/6, refusi), test lenti, prompt (a) + test agente, rebuild, casi nuovi in batteria a
  metà conversazione, revisione, recap (previsto ~13:00).
  **Aggiornamento 10:40:** prova sul corpus vero ok (Sauris "come arrivare" → auto + treno; Cormons/Codroipo/Tarcento → passaggi che
  li nominano + `nota`; Bibione, Ronchi in Piemonte, Majano restano errore). Prompt (a) fatto in `agente/agente_fvg/prompt.py` (+4 test,
  298 verdi). Batteria: casi nuovi `t01`, `t02` (a metà conversazione), `nessuna_fonte: false` in n01/c03, segni "non descrive",
  limite turni del test 60 → 70 (97 test sito+batteria verdi). Verifiche: lenti 9 + 1 xfail; refusi e scheda 5 invariati;
  `misure_ricerca` e scheda 6 cambiano SOLO dove voluto (b49/c5.1 Tarcento → Cavazzo_Carnico#Cosa_vedere#2, che nomina solo il pittore
  "C. Boldi di Tarcento"; scheda 6 n.18 Codroipo → Villa Manin): **decisione dell'utente** se approvare i nuovi esiti attesi. Immagini
  ricostruite, stack riavviato 10:06. Batteria mirata (20 casi, 28 turni) in corso: a 15/20 → 9 ok, 6 ko (c03 regione invece di
  Venzone, x02/x03 chiarimento non riconosciuto, n01 Codroipo "non troverai una descrizione" non riconosciuto + Aquileia/Cividale
  presentati "nella zona" dall'elenco regionale, n02 "Klagenfurt nella regione del Carso", o03 modello passa "Ronchi di Calabria").
  Poi: rilanciare i ko (variabilità con temperatura 0,2 o prompt?), segni mancanti, recap. Nuovo: `C:\Users\EliaMezzasalma\.claude\CLAUDE.md` con i comandi rapidi validi
  in ogni progetto.
  **Aggiornamento 15:25 (lavoro finito, in attesa dell'ok al commit):** giro 1 batteria 11/20 → la (a) non basta (mondiali, Divina
  Commedia) → **strada (b)** in `agente/agente_fvg/ciclo.py`: filtro prima del ciclo (`_fuori_tema`, `PROMPT_FUORI_TEMA`,
  `RISPOSTA_FUORI_TEMA`, `CONTROLLO_FUORI_TEMA=1` di default in config, compose, .env.example) + regola del prompt "località con regione
  o Stato". Giro 2: 10/15, il filtro bloccava domande giuste (Ronchi in Veneto, Cormons, lago di Sauris) → prompt del filtro con 8
  esempi diversi dai casi di batteria + **secondo voto** (rifiuto solo con due FUORI); misura diretta 60 verdetti: 12 → 5 errori.
  Giro 3: **11/15**, nessuna domanda giusta bloccata, fuori tema tutti rifiutati, omonimi 5/6; ko: w01 meteo giù (rilanciato: ok),
  o05/c03 distanze inventate (tolte dalla verifica), t02 Cormons senza segni di assenza (e "Tagliamento" aggiunto dal modello).
  Test: agente+colleghi 313, sito+batteria 101, RAG veloci 650. `batteria_integrazione.json/.md` cumulativo (32 casi dal 2026-12-09).
  **Decisione dell'utente:** nuovi esiti attesi Tarcento (b49, c5.1 → Cavazzo_Carnico#Cosa_vedere#2) e Codroipo (scheda 6 n.18 → Villa
  Manin). **Poi:** commit (proposto "task 10 ter: correzioni dai test manuali dal sito"), ultime task RAG (refusi nel testo, soglia
  Tolmezzo, batteria intera sul codice finale), poi ricordare la scelta embedding × chunk (Task 12–13).
  **Aggiornamento 15:50, decisioni dell'utente:** nuovi esiti attesi di Tarcento e Codroipo **APPROVATI**; commit **NON ancora**;
  prova 3 ignorata per ora (focus RAG e agente). **Obiettivo nuovo:** la batteria mirata deve sbagliare quasi mai. Indagine in corso
  (debug sistematico): Cormons → `cerca_luoghi` corretto (3 passaggi + `nota`), l'errore è del modello (nota non riferita, Tagliamento
  aggiunto); Tarcento → unico passaggio tangente (pittore), il modello aggiunge una distanza; o05/c03 → distanze scritte senza chiamare
  `distanza` (la verifica le toglie ma la risposta resta brutta); **sospetto bug RAG**: per "Come arrivare" a Moggio il 2° passaggio ha
  id `Laguna_di_Marano#Come_arrivare#1` ma testo di Moggio Udinese (da verificare). Poi correzioni con TDD e almeno due giri di batteria
  mirata per misurare la stabilità; recap previsto 19:00–19:30.
  **Aggiornamento 18:30:** il RAG dà risultati giusti in tutti i ko (Moggio: scheda dell'aeroporto copiata anche in Moggio, mostrata
  sotto la località chiesta per scelta: non è un bug). Nuova **revisione della bozza** in `agente/agente_fvg/ciclo.py`
  (`_problemi_della_bozza`, `_altri_problemi`, `REVISIONE_BOZZA=1`): violazioni trovate dal codice → UNA riscrittura del modello
  (distanze non verificate, passaggi senza citazioni, nota "non descrive" non riferita, "non coperta" senza `cerca_luoghi`, invito a
  ripetere la ricerca non seguito, siti/aziende non nei risultati). Giro 4 (con le prime tre): **12/15** (c03, o05 ora ok); ko: o03
  bloccata dal filtro (due FUORI: i voti sono correlati), t01 "ATM", t02 Ronchi senza strumento e Cormons senza nuova ricerca → gli
  ultimi tre controlli aggiunti (334 + 101 test verdi). In corso: prova del prompt del filtro senza "in Friuli Venezia Giulia"
  (ipotesi: per questo il Veneto sembra fuori tema). Poi giri 5 e 6 (stabilità), **recap all'utente verso le 21:00**.
  **Aggiornamento 19:50:** ipotesi confermata (40 verdetti: blocchi di località 3 → 0 con "assistente di viaggio" al posto di
  "assistente di turismo in Friuli Venezia Giulia"; resta "dkuawhduadka" fuori tema 3/4) → prompt del filtro cambiato (+1 test,
  334 + 101 verdi), immagine ricostruita, giri 5 e 6 in fila dalle 19:15 (log `batteria5.log`/`batteria6.log` e copie
  `batteria_giro5/6.json` nella scratchpad). Giro 5 a 2/15: c02 e c03 ok. **Recap verso le 21:45.**
  **Aggiornamento 21:40:** giro 5 **14/15** (ko solo t02: Ronchi in Piemonte rifiutato senza strumento con "non posso fornire informazioni… database limitato al FVG", non riconosciuto dal controllo; Cormons: nuova ricerca fatta ma Collio/Gorizia/Carso presentati come di Cormons, "spiagge" inventate). Giro 6 a 10/15: 9 ok, ko c03 (seguito "feste in autunno" senza filtro Venzone). Revisione scattata 6 volte nel giro 6 finora. Giro 6 finisce ~22:15, **recap ~22:35** con cause e correzioni proposte; codice non toccato finché l'utente non vede il recap; commit NON ancora.
  **22:15:** giro 6 **13/15** (c03 seguito senza filtro ma risposta giusta con fonte Venzone; t02 Ronchi: strumento chiamato ma "Ronchi dei Legionari in provincia di Udine" proposto; Cormons: passaggi vicini come suoi, Tagliamento e distanza inventati). Cormons ko in t02 nei giri 4, 5, 6: punto debole sistematico. Correzioni proposte nel recap, in attesa dell'utente.
  **22:50:** utente: A, B, C sì, c03 resta severa; commit **363dab1** "correzioni dai test manuali + filtro fuori tema + batteria per risultati" (messaggio dell'utente) e push su `gruppo` del ramo `integrazione-e-avvio-con-docker` (scelta dell'utente: "fai il push" su questo ramo = questo ramo su gruppo). **RIPRENDERE DA QUI (fermato dall'utente 2026-12-10 22:50): correzioni A (nota "la guida non descrive X" aggiunta dal codice se ancora non riferita), B (rifiuto "fuori regione" con altre parole senza cerca_luoghi → revisione), C (messaggio fuori FVG: non proporre omonimi del FVG) FATTE con TDD ma NON committate (ciclo.py, ricerca.py e i loro test; 346 + 101 + 652 verdi); immagini Docker NON ricostruite (build interrotta); prossimi passi: docker compose up -d --build, t02 e c03 ×3, poi giro completo della batteria mirata, recap, proposta di commit; c03 resta severa (decisione utente).** Stima: ~3 h (ripetizioni ~80 min, giro completo ~85 min).
- **2026-12-09 sera, dopo il push del ramo di integrazione su `gruppo` (3134702, ordine dell'utente; commit "task 10 bis" non creato
  perché non c'era niente da committare, l'utente ha detto di lasciare così): test manuali dal sito, scheda
  `valutazione/test_manuali_2026-12-09.md`.** Fatte le prove 1–2: prova 2 (LM Studio spento → errore, poi risposta su Udine) ok;
  prova 1 (Lussari) **ko parziale**: prezzo giusto ma orari, telefono e sito inventati dal modello (non nel passaggio) → limite nel
  README, rimedio da concordare col gruppo (prompt di Giacomo o controllo dei recapiti sul testo dei passaggi). **Alla prossima
  sessione:** prova 3 (riavvio, conversazioni presenti) e domande F1–F8 della scheda; quando l'utente chiede di ristamparle, aggiungere
  conversazioni concatenate riferite ai luoghi della domanda prima, con gli esiti verificati sulla guida.
- **STATO FINALE AL 2026-12-09 (sera): Task 10 finito, revisione finale fatta.** Ramo `integrazione-e-avvio-con-docker`, solo commit
  locali, niente push. Commit di oggi: `dd6dadc` (stato a metà), `53c235b`, `dd64ead`, `de9d87f` (10.7 documenti e revisione), `f40fbbf`
  (filtri di `cerca_luoghi` più tolleranti dalla batteria), `193faa6` (revisione dei filtri), `a325f90` (omonimi esteri senza invito a
  riprovare, `--rigiudica`), `ae0cae5` (fuori dal FVG solo con un'area esterna, `vietate` negli omonimi), `40122d0` (segni della
  batteria), `5c35c2c` (esiti della batteria), più il commit delle correzioni della revisione finale ("task 10.8: correzioni della
  revisione finale": comuni FVG senza pagina con un messaggio loro, conteggi, limiti, esiti).
  **10.6(b) Docker:** build 191 s; primo avvio sito 10 s, `cerca_luoghi` 94 s (download di bge-m3); riavvio sito 3 s, `cerca_luoghi`
  21 s; guasti gestiti (dettagli in spec §15.13). **Batteria (10.8):** 42/45 casi, 57/60 turni, omonimi esteri 6/6; turno mediana 148 s,
  p90 226 s, p95 250,5 s. I 3 ko: `k01` (catena, Qwen3 passa la regione invece di Monfalcone: modello), `s02` (indovina Udine per Villa
  Carnera e non riprova dopo `nessun_risultato`: modello, non deterministico), `k03` (Tolmezzo, Museo carnico a 0,476 sotto la soglia
  0,48 con il filtro: RAG al limite della soglia; nella risposta anche link e distanza inventati, distanza tolta dalla verifica). I
  casi ok dei giri 1–2 non sono stati rifatti sul codice finale (spec §15.13): batteria completa da rifare quando c'è tempo.
  **Verifiche delle 16:48 sul codice finale dei filtri:** test lenti 9 passati + 1 xfailed; `misure_ricerca.py` identico; schede 5 e
  6 15/15 e 5/5; `misure_prodotto.py --refusi` M3 246/0/59, M4 504/0/11/0/0, M5 giuste 1428, rare 300, M6 0/639. Test veloci: RAG
  640, colleghi 294, sito 56, batteria 41. Decisioni dell'utente: il prompt di Giacomo (`agente/agente_fvg/prompt.py`, "dichiara
  localita_non_coperta") resta com'è; da segnalare a Giacomo come dubbio (frena il nuovo tentativo, visto in `s02`).
  **Restano:** "test manuali" dal sito con l'utente (`valutazione/prova_integrazione.md`, ≤ 30 min); **promemoria per l'utente:** push del
  ramo su gruppo (`git push gruppo integrazione-e-avvio-con-docker`, solo su suo ordine). Poi il lavoro RAG torna su `feature_rag`:
  ritaratura dei refusi nel testo, soglia da rivedere con il filtro località (caso Tolmezzo, `k03`), Task 12–13 (modelli × chunk).
- **STATO PRECEDENTE (2026-12-09, fine sessione notturna): Task 10 a metà, tutto ciò che non richiede Docker è fatto e approvato.**
  Commit locali sul ramo `integrazione-e-avvio-con-docker` (niente push), ultimo `e84abad`: 10.1 unione dei tre rami; 10.2 indice
  pronto `rag/indice/` (3351 chunk, 134 località, 0 differenze su 827 ricerche, LF con `.gitattributes`) e `python -m rag_fvg.ingestion`;
  10.3 `cerca_luoghi` vero nel server MCP di Giacomo (`strumenti_fvg/rag.py`, `MotoreRag` con `indice_in_preparazione` e nuovi
  tentativi su Qdrant per 60 s); 10.4 `POST /chat/stream` dell'agente; 10.5 streaming nel sito (`/messaggi/stream`, `app.js`,
  timeout fra eventi 660 s); 10.6(a) compose unico (file, `docker compose config` ok, qdrant v1.20.0, torch 2.15.0+cpu); 10.8 file
  (`valutazione/batteria_integrazione.yaml/.py`, 45 casi/60 turni; `valutazione/prova_integrazione.md`, ≤ 30 min). Test: colleghi
  286, sito 56, batteria 31, RAG 535. **Domani (decisione dell'utente):** l'utente accende Docker Desktop e LM Studio (server porta
  1234, modello con tool calling, es. `qwen/qwen3-8b`); poi 10.6(b) verifiche Docker (avvio, riavvio < 60 s, LM Studio spento, browser),
  10.8 passo 3 (batteria ~2 h e correzioni), 10.7 documenti (README unico con i tempi misurati), revisione finale del ramo; infine
  **"test manuali" sul sito** con l'utente. **Promemoria per l'utente:** pubblicare il ramo di integrazione su `gruppo` (deciso di farlo il 2026-12-09, dopo la verifica con Docker). Registro: `.superpowers/sdd/2026-11-28-modulo-rag/progress.md` (sezione Task 10).
- **TASK 10 = INTEGRAZIONE E AVVIO CON DOCKER (2026-12-08 notte, spec §15 APPROVATA; sostituisce i vecchi Task 10–11).** Ramo
  `integrazione-e-avvio-con-docker` (unisce `feature_rag`, `gruppo/feature/agente-e-strumenti` di Giacomo e `gruppo/feature_app` di
  Simone; storie senza commit in comune → merge con `--allow-unrelated-histories`). Piano: Task 10.1–10.8 nel piano del modulo RAG.
  Decisioni: un solo `docker compose up` (sito 8000, agente 8001, mcp 8002 con `cerca_luoghi` vero dentro il server di Giacomo,
  Qdrant); LM Studio sull'host; indice pronto nella repo (`rag/indice/`, ~34 MB), niente ingestion all'avvio; streaming parola per
  parola + versione verificata alla fine + passi in diretta (contro la decisione 2 di Simone: l'utente lo avvisa); tempo di risposta
  non è criterio; verifica = batteria automatica completa + giro dal sito ≤ 30 min. **Autonomia (2026-12-08):** l'utente ha chiesto di
  fare tutto il Task 10 senza aspettare il suo ok fino ai risultati (commit locali sul ramo di integrazione compresi; niente push).
  Il lavoro successivo del RAG (ritaratura refusi, Task 12–13) torna su `feature_rag`. Non decisi: push del ramo di integrazione,
  passaggio su `main`.
- **TASK 9 CHIUSO (2026-12-08 sera): commit `94947f7` "task 9: filtro cerca_luoghi e località scritte male" su feature_rag, pushato su gruppo.** Prossimo: **Task 10** (ingestion): spec §15 con domande aperte prima di implementare; poi Task 11 (MCP e Docker), poi ritaratura dei refusi nel testo con casi separati, poi Task 12–13. Storia del Task 9 qui sotto.
- **Storico Task 9 (2026-12-08, §6a-duodecies):** spec §14 approvata, piano 9.1–9.5 confermato; l'utente ha chiesto tutte e cinque
  le sotto-task di fila con risultati e recap alla fine. Stop solo se la 9.2 dà differenze ≠ 0 o prima di accendere la regola dei
  refusi (9.5). Registro: `.superpowers/sdd/2026-11-28-modulo-rag/progress.md`, sezione "Sessione 2026-12-08". Alla ripresa: ripartire
  dalla prima sotto-task senza riga "complete" nel registro. Niente committato.
  Al 2026-12-08 ore 12: 9.1–9.4 complete e approvate; 9.5 in corso (implementatore opus, foto base 1342287); poi revisione 9.5,
  revisione finale del Task 9 (foto 65f2657 → finale), recap all'utente con proposta di commit.
  Ore 12:35: la 9.5 ha finito la taratura e rifatto le misure di controllo (`misure_ricerca.md`, `misure_prodotto.md`); sta chiudendo
  test, README e spec §14.9 (resoconto `task-9.5-report.md` non ancora scritto).
  Ore 13: regressione in corso (misure_ricerca.md rifatto 12:46, schede 5 e 6 rifatte 12:47–48, poi test completi).
  **9.5 FATTA (resoconto `task-9.5-report.md`, foto 6cd3246):** A = 0, B = 0/615, 7 refusi recuperati, 9 persi (grafie usate dalla guida:
  Sapada, Goriza, Lgnano, Ligano; "Duno"), R@1 invariato, schede 15/15 e 5/5, p95 807 ms, 513 test veloci. Interruttore
  `NOMI_DI_UNA_PAROLA_NEL_TESTO` acceso. Revisione della 9.5 in corso; poi revisione finale.
  **REVISIONE 9.5: ❌ (esito `.superpowers/sdd/2026-11-28-modulo-rag/review-9.5-esito.md`).** C1: (A) > 0 nel testo con frasi nuove
  (Ravel→Raveo, Rigoletto→Rigolato, Muggio→Muggia, Undine→Udine, Basile→Sacile, Quino→Duino, ovaio→Ovaro, tryst→Trieste); C2: misura 5
  circolare (set costruiti con le liste delle protezioni); I1: la protezione "parola della guida" protegge anche i refusi della guida
  (Sapada, Goriza, Lgnano: 7 dei 9 persi) e il "370 prima" è gonfiato; I2: interruttore spento ≠ comportamento 8.8; I3: filtro senza
  protezione, (A) nel filtro non misurato (officina→Opicina, lasagna→Fagagna); 6 minori. Numeri riprodotti dal revisore (18 min).
  **DECISIONI DELL'UTENTE (2026-12-08 pomeriggio, spec §14.10):** regola dei nomi di una parola SPENTA nel testo, che torna come prima
  del Task 9 (anche i refusi scritti nella guida: "a Sapada", "a Goriza", "a Duno" si correggono, richiesta esplicita); correzione nel
  filtro tenuta con protezione leggera (parola italiana o comune → incerta con suggerimenti); "gado" tolto da parole_it. **Ritaratura
  della regola nel testo con casi di prova separati da quelli di misura: dopo i Task 10–11, PRIMA dei Task 12–13.** Esiti: misura 3
  246/305 = prima; misura 4 504 giuste, 11 incerte, 0 sbagliate, 0 perse; misura 5 (A), (B), (C) ≤ prima ovunque; misura 6 (nuova, (A) nel filtro,
  59 275 parole) 0 (prima 101). Test veloci 519 verdi, lenti verdi, misure_ricerca identico a 7bc2821, schede 15/15 e 5/5. **Sera (richiesta utente):** errori rimasti nel filtro CORRETTI: parola vera = italiana/comune, usata dalla guida almeno una volta ("oreste", "terst", anche "triest"/"udin") o abitanti ("udinesi") → incerta con suggerimenti (sonda: parole rare + nomi corretti in silenzio 80 → 0; misura 4: 4 refusi resi incerti, "dino" compreso); test 520 verdi; misura 6 allargata a parole rare e nomi. Misure complete fatte (ricerca identica al 7bc2821, schede 15/15 e 5/5, lenti verdi). Revisione finale indipendente: ❌ 3 importanti (luoghi esterni nel testo non dichiarati; documenti con numeri vecchi; misura 6 circolare e "tris" → aeroporto) e 6 minori: tutti sistemati (limiti e numeri riscritti, spec §14.10). Seconda verifica: ❌ solo documenti (numeri della misura 4 superati) + 2 minori;
  poi: alias di 3 lettere ("trs") solo correzioni incerte nel filtro (escluderli perdeva tsr/tts/ts e portava trsv su Trieste),
  test dei luoghi esterni che fallisce col 7bc2821 ("Legnano cosa vedere"). Terza verifica ✅ con 3 minori: il controllo "luogo esterno
  → niente correzione" che avevo aggiunto nel testo toglieva refusi veri ("a Saris", "a Vivario", "a Sonico") → TOLTO (testo come prima,
  richiesta utente). Misure finali: misura 3 246 = prima, misura 4 504/11/0/0, misura 5 (A)/(B)/(C) ≤ prima, misura 6 0/639, ricerca
  identica al 7bc2821 (anche nei tempi), schede 15/15 e 5/5, 531 test verdi (ultimo giro ~20:40, tutto confermato). Resoconto dato; commit 94947f7 fatto e pushato su gruppo. Regola utente "controlla tutto": niente risultato finché tutto non è verificato.
  Ancora aperti: batteria "test manuali" sulle località nuove (Valvasone, Pinzano, Cimolais, Fogliano Redipuglia, Duino, Ovaro, Forni
  Avoltri, Comeglians, Sgonico, Artegna, Andreis, Poffabro, Amaro, Trasaghis); `esplorazione/sistema_rag.py` va esteso per mostrare
  `localita_intesa` e accettare `vicino_a`.
- **(storico) RIPRESA (2026-12-08, fine sessione): si riparte dal Task 9** (spec §14, domande aperte, ok dell'utente prima di implementare).
  **Al primo messaggio ricordare all'utente di scrivere "partiamo con le spec del task 9"** (sua richiesta): si parte da lì.
  **Decisione dell'utente (2026-12-08):** i test fra modelli di embedding e lunghezze dei chunk si fanno **per ultimi, dopo tutte le
  altre task** (Task 12–13): prima un prodotto di base funzionante (Task 9 `cerca_luoghi`, 10 ingestion, 11 MCP e Docker) con bge-m3 e
  i chunk attuali, poi i miglioramenti. Modello e lunghezza dei chunk restano parametri di configurazione (nessuna scelta fissata nel
  codice), così la scelta finale richiede solo di rifare l'ingestion. L'elenco dei modelli e delle lunghezze con le differenze
  (§6b) va dato all'utente **prima del Task 12**, non a inizio sessione.
  Ultimo commit: **`7bc2821` "task 8 bis"**, pushato **solo su `gruppo/feature_rag`** (nuova regola "fai il push": solo
  `git push gruppo feature_rag`, niente `origin`, mai `main`; `origin/feature_rag` è fermo a 98ea611). Non committati: `CLAUDE.md`,
  `handoff.md` (regola push, stato). Prossimi test manuali: anche frasi senza senso e fuori tema, e ricontrollo di tutti i casi del
  Task 8 bis (nemmeno un errore). Script delle prove: `esplorazione/sistema_rag.py` (ex prova_a_mano.py, k automatico).

- **Git (2026-11-28):** repo locale nella cartella del progetto; remoto privato temporaneo
  `https://github.com/eliafilippomezzasalma/rag_agente_gruppo_6` (la repo definitiva del gruppo non esiste ancora).
  `main` = commit iniziale 9916718; tutto il lavoro sul ramo **`feature_rag`**. **Ogni commit, push e init va
  approvato dall'utente prima di eseguirlo.** Il PDF della consegna e `data/` sono esclusi da `.gitignore`.
  `gh` installato (C:\Program Files\GitHub CLI\gh.exe), login fatto.

- **Fase (aggiornata 2026-12-01):** implementazione con subagenti, un task alla volta. Su `feature_rag` (pushati su `gruppo` e `origin`): Task 1–6, misure `76dac75`, correzioni `ddf9d60`. **Task 7 chiuso e pushato:** `c9ae117` "task 7: embedding bge-m3 e reranker" e `e7d54b7` "task 7 bis: valutazione su 15 domande 'senza risposta'" (vedi §6a-ter). Reranker spento di default (calcolo veloce: 20×1024 mediana 7,6 s, p95 19,5 s), ColBERT da misurare al Task 8. Set di valutazione: **68 domande**. **Prossimo: brainstorming del Task 8**, con le decisioni già prese in §6a-ter.
- **Stato (2026-12-05):** prove a mano 3, 4 (scheda 5) e 5 (scheda 6) fatte e corrette; scelte di §6a-quinquies **approvate**; schede 5 e 6
  approvate. Tutto il lavoro dopo e7d54b7 è nel commit **"task 7 tris: prove a mano e correzioni"** su `feature_rag`, `e066b33`, **pushato** su `gruppo` e `origin`.
  Storia: §6a-quinquies, §6a-sexies, §6a-septies, §6a-octies.
- **Stato (2026-12-06):** spec del Task 8 (§13) **approvata**; piano del Task 8 **riscritto** in sette sotto-task 8.1–8.7 (vedi
  §6a-nonies). **Prossimo: l'utente rivede il piano del Task 8, poi si parte dalla 8.1** (etichette `quanti`, da fargli approvare).
  Niente committato: spec, piano, CLAUDE.md, handoff.md, README.md modificati.
- **Stato (2026-12-06, seconda parte):** l'utente ha **confermato il piano 8.1–8.7** e chiesto di eseguire **tutte le sotto-task di fila,
  senza fermarsi, con il resoconto solo alla fine** (stima 4–5 ore). **Niente commit né push finché le task non sono finite.**
  Al posto dei punti di approvazione: etichette `quanti` scritte da me con la regola §13.2 (dubbi segnalati nel resoconto), regola
  della coda di 8.6 implementata come proposta reversibile, ColBERT **spento** di default finché l'utente non decide sui numeri.
  Registro dell'esecuzione: `.superpowers/sdd/2026-11-28-modulo-rag/progress.md` (foto del working tree con `snap.sh` al posto dei commit).
- **Stato (2026-12-06, fine giornata):** Task 8 (8.1–8.7) **eseguito, non committato**. Decisioni dell'utente: ColBERT spento
  (prove a mano più avanti), etichette `quanti` approvate, coda 0,1 tenuta (prove a mano poi), proposta "cividal" approvata (task
  successivo). **Revisione finale fatta** (nessun critico) e **giro di correzioni finale fatto**. Dettagli in **§6a-decies**.
- **Stato (2026-12-07, "aggiorna"):** giro di correzioni rivisto (solo minori, sistemati). **Task 8.8 "cividal"** implementato con due
  giri di correzioni; terza revisione: **con correzioni** solo sulla regola degli omonimi esteri ("in Grecia ad Arta"), scelta (a)
  (Stato accanto al nome): terzo e quarto giro fatti e rivisti; ultima riga chiesta dal revisore fatta da me (Stato dopo il nome con
  preposizione solo se chiude la frase), **Task 8.8 pronto: 384 test veloci, prove del revisore sul corpus ok**. **Task 8 committato
  il 2026-12-07 in `98ea611` su `feature_rag`, "task 8: Qdrant, top-1 o top-3 automatico e filtro località rifiutate" (43 file);
  **pushato su `gruppo` e `origin` il 2026-12-07.** **Opzione (b) FATTA e rivista, non committata**: il dump italiano non ha
  IsPartOf né breadcrumb, quindi i contenitori vengono dal riquadro (Stato/Regione/Territorio risaliti) e dalle disambigue →
  `rag/dati/contenitori_esterni.txt.gz` (nuovo, va nel commit); `_omonimo_estero` accetta lo Stato accanto solo se contiene un
  omonimo. Revisione: nessun critico; sistemati nomi composti ("San Vito di Cadore" vale anche "San Vito") e redirect ("Aquila").
  399 test veloci, misure e schede 5–6 identiche. Limiti nel README ("in Trentino a Ronchi", "in Gibuti ad Arta"). Commit proposto
  "task 8 bis: omonimi esteri, lo Stato deve contenere davvero il luogo (dal dump)", in attesa di ok. Poi l'utente ha chiesto
  "test manuali": giro in preparazione (località nuove: Palmanova, Sesto al Reghena, Polcenigo, Erto e Casso, Marano Lagunare,
  Gradisca, Barcis, Paularo, Verzegnis, Monfalcone; catene con memoria, omonimi, refusi, fuori guida). Poi spec §14 del Task 9.
  **Per mancanza di tempo l'utente ha fatto solo la parte D (omonimi)** (`valutazione/test_manuali_2026-12-07.md`): 7/8 ok; ko
  "in Austria ad Arta cosa vedere" (Arta Terme giusta ma "in austria" restava nel testo → nessun risultato). **Corretto**:
  `domanda._stati_accanto`, lo Stato accanto che non contiene il luogo si toglie dal testo; ora dà le chiese di Arta Terme. Richiesta
  nuova: non confondere "maggio" e "Moggio" → verificato che non si confondono, fissato con test (limiti: "a mogio" non dà la località,
  "a moggo" → "molto"). Misure dopo questa correzione identiche in tutti i gruppi.
  **Secondo giro di test manuali solo sulla (b)** (richiesta dell'utente, 2026-12-07): preparando la batteria l'ho provata io sul
  corpus vero e sbagliavano 4 frasi; l'utente ha chiesto di correggerle e di dargli il test solo quando funziona tutto. **Corrette**
  (README "Correzioni dopo i test manuali della (b)"): Stato che contiene l'omonimo vale anche se la frase continua ("ad Arta in
  Grecia cosa vedere"); nome senza preposizione ("Moggio, Lombardia: dove mangiare", `_omonimo_senza_preposizione`); "nelle/nei/negli";
  lo Stato contenitore e le parentesi vuote tolti dal testo; in `ricerca.py` un omonimo estero non prende passaggi (uscivano Ronchi
  dei Legionari, Carnia, Chiesa di San Vito di Resia). Due revisioni: corretti "Carinzia"→Carnia per somiglianza (`_nome_nostro`, campo
  `Analisi.omonimo`), "da Moggio in Lombardia" (partenza), "nell'", "Legnano in Lombardia" di nuovo non coperta, "nelle vicinanze di".
  442 test veloci; 38 frasi ok sul corpus vero; misure identiche al commit. Batteria data all'utente
  (`valutazione/test_manuali_2026-12-07_b.md`): **20/20 ok** (2026-12-08). Su richiesta dell'utente `esplorazione/prova_a_mano.py` è
  diventato `esplorazione/sistema_rag.py`; la modalità interattiva passava k = 5 fisso (l'utente vedeva 5 risultati): ora usa il k
  automatico. Prossimi test manuali: anche frasi senza senso e fuori tema. Poi: commit "task 8 bis" (messaggio già proposto), poi test finali su modelli di embedding e
  dimensioni dei chunk (l'utente: poco tempo, saltare i test manuali non indispensabili). Dettagli in **§6a-undecies**.
- **Nuova regola (2026-12-07): "test manuali".** Quando l'utente scrive "test manuali", gli preparo un giro di prove a mano nuovo
  (diverso dai precedenti): domande, conversazioni e frasi in catena su ogni dettaglio, anche la memoria delle domande precedenti,
  con l'esito atteso per ognuna; durata 20–30 minuti.
- Dump scaricato in `data/raw/`; script di esplorazione in `esplorazione/` (estrai_pagine, panoramica,
  verifica_domande); risultati intermedi in `data/interim/`.
- La cartella contiene: PDF della consegna, `handoff.md`, `CLAUDE.md` e `README.md` (bozze), `valutazione/domande.yaml`.
- Gli script di ricognizione del 27-11 sono andati persi (erano in una cartella temporanea). I numeri al §4 restano validi.
  D'ora in poi gli script vanno nel repo.

## 3. Decisioni prese

### 3.1 Corpus
- **Fonte:** dump `itwikivoyage` del 01-11-2026 (13.891 articoli, 2.512 redirect). Si usa il dump, non l'API, per avere
  il corpus completo e riproducibile.
- **Regola di inclusione:** pagine che dichiarano FVG (footer o quickbar "Regione") ∪ pagine con coordinate dentro il
  **poligono reale** del FVG senza un'altra regione o stato dichiarati. Il rettangolo delle coordinate non basta perché
  prende Veneto, Slovenia e Austria.
- **Esclusi:** Dolomiti e Val Visdende (pagine miste, da rivedere se creano problemi).
- I quartieri di Trieste (Centro, Periferia est/nord, Opicina, Prosecco, Contovello...) sono località collegate a Trieste.
- **Alias** dai redirect (Trst, Lignano, Magredi...) e dai nomi locali, per normalizzare la località nei filtri.

### 3.2 Pulizia e metadati
- Pulizia del wikitext, sezioni vuote tolte.
- Metadati minimi richiesti: località, sezione, URL. In più: sottosezione, coordinate (lat/lon), flag coordinate
  approssimative, mese (per gli eventi), tipo di chunk, "citata in".
- **Eventi:** granularità al mese (Wikivoyage non ha date precise). Gli eventi della pagina regionale sono attribuiti al
  paese che nominano.

### 3.3 Chunk di due tipi
- **Schede (listing):** un chunk per scheda, intera, con coordinate proprie. Le schede povere si tengono tutte: il testo
  indicizzato è composto dai campi (nome + sezione + località + zona + indirizzo...).
- Le schede senza coordinate (38%) prendono quelle del paese con il flag "approssimative" (la distanza diventa "circa").
- **Dedup:** stessa scheda = nome normalizzato uguale **e** coordinate entro ~100 m. Si tiene una sola copia con il
  metadato "citata in". Mai dedup solo per nome: "Castello" compare 15 volte con 10 coordinate diverse.
- **Testo libero:** ~250 token (≈900 caratteri), taglio su paragrafo e poi su frase, overlap 15%, intestazione
  "Località › Sezione › Sottosezione", mai a cavallo tra due sezioni. Coordinate del paese.
- **Griglia di test chunking:** 150 / 250 / 350 / 700 / 1000 token, con e senza overlap.

### 3.4 Embedding
- **Base:** bge-m3 (dense + sparse), in container, su CPU (il portatile non ha GPU NVIDIA).
- **Varianti da confrontare:** multilingual-e5, Qwen3-Embedding-0.6B, EmbeddingGemma-300m, MiniLM come base debole.
  Il test a 1000 token si fa solo con i modelli a contesto lungo.

### 3.5 Retrieval
- **Database vettoriale:** Qdrant (filtro `geo_radius` nativo, dense e sparse nella stessa collezione).
- **Pipeline:** filtri (località con alias, sezione, raggio geografico, mese) → ricerca ibrida dense+sparse →
  reranking dei primi ~20 (es. bge-reranker-v2-m3) → soglia sul punteggio per decidere "nessun risultato".
- **"Vicino a":** `cerca_luoghi` accetta posizione + raggio e filtra i chunk per coordinate. Il calcolo della distanza
  in km resta nel tool `distanza` (altro membro).
- **Tempo massimo:** 10 s per la risposta completa, da ritarare con i test su attesa e precisione.

### 3.6 Formato di `cerca_luoghi` (approvato 2026-11-28, da confermare col gruppo)
- **Autonomia:** ogni tool funziona da solo; il RAG non dipende da `distanza` né viceversa. I collegamenti si
  aggiungono alla fine come miglioramento.
- **Parametri:** `query`; facoltativi `localita` (con alias), `sezione` (elenco chiuso), `vicino_a` + `raggio_km`
  (predefinito 10, coordinate prese dal corpus), `mese` (1–12), `k` (automatico, 1 o 3, se non passato; 1–20 se passato: dal Task 8).
- **Risultato:** `id` stabile (`Località#Sezione#n`), `tipo` (scheda/testo), `nome`, `testo`, `localita`, `sezione`,
  `sottosezione`, `url`, `punteggio`, `lat`/`lon`, `coordinate_approssimative`, `info` (solo campi presenti),
  `citata_in`.
- **Errori strutturati:** `localita_non_coperta` (con suggerimenti), `nessun_risultato`, `sezione_non_valida` (tolto al Task 10.8, spec §15.14),
  `parametri_non_validi`.
- **Grafo immaginato dall'utente:** START → router → agente → revisore → END; RAG e tool collegati all'agente.
  Il **revisore** controlla che le fonti citate siano nei risultati: l'agente cita per `id`, il revisore fa un
  confronto esatto. Dettagli completi nel README (§ Strumenti MCP e § Interfacce).

### 3.7 Metadato `al_coperto` (approvato 2026-11-28)
- Ogni scheda riceve `al_coperto` = sì / no / non so, ricavato in ingestion dal tipo di luogo (museo, chiesa,
  castello, parco...). Motivo: la pioggia è nell'esempio ufficiale e in 2 delle 4 domande dell'utente, ma Wikivoyage
  non segna cosa è al chiuso.
- **Nei test si confrontano le due strade:** filtro `al_coperto` vs solo retrieval semantico ("piove" → musei/chiese).
- Da decidere nel dettaglio: regole di classificazione e se `al_coperto` diventa un parametro di `cerca_luoghi`.

### 3.8 Set di valutazione (in corso)
- Domande dell'utente: (1) cosa visitare a Cividale se piove sabato; (2) domani in giornata a Udine, attività carine;
  (3) eventi Pordenone 10 luglio; (4) oggi piove a Trieste, che faccio.
- Cosa testano: (1)(4) pioggia → al chiuso, (4) anche volume di Trieste + quartieri; (2) domanda vaga → varietà dei
  risultati; (3) filtro mese + sezione eventi, giorno esatto non disponibile.
- Due livelli: **retrieval** (passaggi attesi per domanda → recall@k, MRR, latenza, sulla griglia chunking × embedding)
  e **risposta completa** (tabella casi di prova della consegna).
- **Bozza pronta (2026-11-28), DA RIVEDERE dall'utente:** `valutazione/domande.yaml`, 53 domande (38 corte, 9 medie,
  6 lunghe; 16 con contesto, 7 con esempi; alias, inglese, refusi, nomi esatti; 3 località non coperte, 2 ambigue,
  1 fuori ambito, 1 senza informazione). Passaggi attesi indipendenti dal chunking (località + sezione + scheda o frase),
  divisi in `attesi` (recall) e `accettabili` (precisione). Verificati sul corpus con `esplorazione/verifica_domande.py`.
- **Revisione in corso a gruppi di 10 in chat:** TUTTE le 53 domande APPROVATE senza modifiche (2026-11-28). Prossimo: spec del modulo RAG. (Storico: revisione a gruppi delle
  correzioni. Poi q11–q20, q21–q30, q31–q40, q41–q53. Applicare le correzioni a `domande.yaml` e rilanciare
  `verifica_domande.py` dopo ogni gruppo.
- **Scelta mia (da confermare):** nel test di retrieval la query è la domanda grezza dell'utente (caso peggiore);
  una seconda variante applica anche i `filtri` indicati per domanda.
- **Scoperte dalla preparazione:** i musei di Cividale non hanno scheda (solo testo); la pagina Trieste ha "Cosa
  vedere" quasi vuoto (tutto in Centro di Trieste, Miramare in Periferia nord): i quartieri sono indispensabili;
  Pordenone non ha "Dove mangiare"; la sezione si chiama "Cosa vedere", non "Da vedere"; molte schede di ristoranti
  hanno solo il nome.

### 3.9 Cosa vede l'utente per ogni posto
Nome, distanza, descrizione, info (orari, prezzo...). La fonte (località, sezione, URL) è sempre presente nei risultati
e sotto la risposta, come chiede la consegna.

## 4. Numeri dalla ricognizione (27-11)

- Categoria "Friuli-Venezia Giulia": 126 pagine (97 città, 17 aree, 4 sentieri, 4 parchi, 2 acque, 1 itinerario,
  1 monte); 67 abbozzi. La categoria è incompleta (es. Opicina manca).
- Dal dump: 134 pagine dichiarano FVG (10 in più della categoria). Sfuggono a entrambi i criteri: la pagina
  regionale, Collio, 6 pagine "Stazione di …", Pozze smeraldine.
- Testo per città: mediana ~2,7k caratteri; Trieste 30k; Centro di Trieste ~59k; Polcenigo 0,6k.
- 2.123 schede: 62% con coordinate, 196 con orari, 19 con prezzo.
- 3 aeroporti (FVG, Venezia, Verona) copiati in ~57 pagine ciascuno = 171 schede duplicate.
- "Eventi e feste": 298 voci in 56 pagine, 220 con il mese esplicito (78 nella pagina regionale).
- Intorno a Maniago: 9 pagine entro 10 km, 32 entro 25 km, 100 schede con coordinate entro 10 km.
- Senza pagina: Cormons, Tarcento, Codroipo, Osoppo.

## 5. Macchina di sviluppo

Portatile i7-1355U (10 core / 12 thread), Intel Iris Xe, 47,7 GB RAM, ~29 GB liberi su C:, Docker 29.5.
LM Studio con bge-m3 Q8, gemma-4 E2B/E4B, Qwen3.5-9B. Deploy locale (docker + LM Studio); online forse in futuro.

## 6. Prossimi passi

1. ~~Formato di `cerca_luoghi`~~ — fatto (§3.6, README). Resta da **presentarlo al gruppo** e confermarlo.
2. **Set di valutazione** (bozza fatta, §3.8: manca la revisione dell'utente): domande di prova con risposte attese, metriche (recall@k, MRR, latenza). Serve per la
   griglia chunking × embedding e per la tabella dei casi di prova della consegna.
3. **Spec scritta** del modulo RAG (fatta, §6a; manca l'approvazione), poi piano di implementazione.
4. Inizializzare il repo Git e la struttura delle cartelle.
5. Implementazione: download e parsing del dump → filtro FVG → pulizia → chunking → embedding → indicizzazione in
   Qdrant → `cerca_luoghi` → valutazione.

## 6a. Spec del modulo RAG (2026-11-28)

- `docs/superpowers/specs/2026-11-28-modulo-rag-design.md`: scritta, passata al builder check (revisore), integrata.
- **Decise dall'utente dopo il check:** riproducibilità (dump fisso da archivio storico con URL+checksum, `latest`
  solo ripiego; modelli scaricati al primo avvio in volume Docker; ingestion = comando separato); tetto 2 s al p95 per
  `cerca_luoghi`, scelta finale = recall@5 più alta sotto il tetto, parità → MRR.
- **Scelte mie scritte nella spec:** cerca_luoghi non estrae la località dalla query (errori valutati solo con filtri;
  chiarimento/fuori_ambito/e2e fuori dal livello retrieval); filtro località su `localita` + `citata_in`; eventi
  regionali di paesi senza pagina restano regionali (coperte = solo località con pagina); `localita_madre` per
  distretti/frazioni, non aree; `al_coperto` parametro facoltativo subito; runner e2e = lavoro di gruppo.
- **Spec APPROVATA dall'utente (2026-11-28).**
- **Piano scritto:** `docs/superpowers/plans/2026-11-28-modulo-rag.md`, 13 task (dump → wikitext → corpus → arricchimento
  → chunking → dedup → embedding → indice Qdrant → cerca_luoghi → ingestion → server MCP/Docker → banco di prova →
  esecuzione griglia). Piano APPROVATO; metodo scelto: **subagent-driven** (un implementatore + un revisore per task, revisione finale complessiva). Avanzamento nel ledger `.superpowers/sdd/…/progress.md` (creato all'avvio).
  Ogni commit e il `git init` solo con l'ok dell'utente.

## 6a-bis. Esecuzione del piano (in corso)

- **Registro di avanzamento (ledger):** `.superpowers/sdd/2026-11-28-modulo-rag/progress.md` (fuori da Git). Contiene
  il pre-flight scan, le decisioni prese durante l'esecuzione ("Ruling") e una riga per ogni task completato.
  **Dopo una pausa o una sessione nuova, ripartire da lì**, senza rilanciare i task già segnati come completi.
- **Flusso per ogni task:** implementatore (subagente) → modifiche lasciate NON committate → revisore sul diff
  (`git add -N` + `git diff BASE`) → eventuali correzioni → ok dell'utente → commit su `feature_rag`.
- **Decisioni prese all'avvio:** `git init` già fatto (il passo del Task 1 si salta); modelli scaricati in
  `data/modelli/` (fuori da Git); dati del RAG in `data/rag/`.
- **Stato (2026-11-30):**
  - Task 1 `e7a6414` "task 1: inizializzazione della struttura" (messaggio corretto dall'utente con amend).
  - Task 2 `94d1d4c` "task 2: parsing delle sezioni": `wikitext.py` (sezioni, schede contando le graffe, pulizia,
    coordinate anche in gradi/primi/secondi come nel quickbar di Gorizia).
  - Task 3 `36cc091` "task 3: selezione del corpus": `geo.py` + `corpus.py`; **135 località** (133 regione dichiarata,
    1 poligono = Collio (territorio), 1 pagina regionale); confine OSM 317 vertici; esclusi stati esteri (es. Nova
    Gorica); `risolvi`: esatto → alias (16) → prefisso a parola intera ≥4 lettere se unico ("Cividale") → fuzzy 0,85;
    8 località madre, `figlie()` transitiva (Opicina → Periferia est → Trieste); aree mai madri.
  - Task 4 `80ca9a1` "task 4: arricchimento del testo": mesi, `al_coperto`, eventi regionali, con le 6 regole
    approvate dall'utente (stagione ignorata se c'è un mese; Carnevale=2, aggettivi stagionali; località dal titolo
    solo con nomi esatti; "e" non è più connettivo; conflitto sì/no → non so; chiesetta/cappella/pieve sì, cimitero no).
    Dati veri: al_coperto 1134 sì / 141 no / 1065 non so su 2340 schede; eventi regionali 56/78 con località, 11 senza mese.
  - Task 4 bis `62b1b2d` "task 4 bis: comuni e posizioni degli eventi": prefissi accorciati dei nomi solo su titoli
    esatti/alias; `rag/dati/comuni_fvg.json` (215 comuni da OSM) per i paesi senza pagina: coordinate vere + dettaglio
    "Osoppo (UD), a 25 km da Udine, a 3 km da Trasaghis" (località vicina = solo comuni del corpus, senza madre);
    `.gitignore` esclude `cosa_mi_serve(agente_e_tool).md`.
  - Task 5 `8248111` "task 5: chunking a 250 tk": schede intere + testo libero 250 token, overlap 15–30% (tetto dopo la
    revisione), mai a cavallo di sezioni, `id` stabili; `dettaglio_posizione` accodato agli eventi regionali. Dump:
    3.597 chunk (2.340 schede, 1.257 testo), mediana del testo 30 parole → **lasciati così per decisione dell'utente**,
    da rivedere se la griglia mostra problemi. Conteggio token ancora finto (1 parola = 1 token) fino al Task 7.
  - Task 6 `0cfa01c` "task 6: dedup delle schede" (commit riscritto con amend per includere la documentazione):
    record linkage deterministico (nome normalizzato + ≤100 m dall'ancora; senza coordinate solo stessa località);
    schede 2.340 → 2.110, 50 gruppi; aeroporti 59/57/55 copie (copia tenuta FVG a Laguna di Marano: le pagine più
    vicine non contengono la scheda); 13 "Castello" separati. Nel commit anche README (sezione "Scelte tecniche e
    motivazioni", 14 voci, e "Limiti noti"), spec §11, CLAUDE.md.
  - Push: `feature_rag` a `0cfa01c` su `gruppo` (https://github.com/googlecolab6-glitch/Paolo_Lab_Finale, pubblica, ok
    dell'utente; il suo `main` ha storia separata, non toccarlo) e su `origin` (repo privata temporanea).
  - URL dump = mirror Wikimedia ftp.acc.umu.se (archive.org non ha il dump completo): conservare data/raw.
- **Decisioni del 2026-11-30 sera (spec §11):** misure di qualità per ogni task, anche a ritroso per i Task 1–6
  (`valutazione/misure_pipeline.py`; campione etichettato di ~50 schede + ~30 eventi da far approvare all'utente;
  conteggio dei "quasi doppioni"); latenza misurata al Task 7; misura anticipata sulle 53 domande dopo il Task 9 con
  taratura della soglia `nessun_risultato`; varianti nella griglia: località di riserva dalla domanda e al_coperto
  "sì + non so".
- **Comando "aggiorna" (dall'utente, 2026-11-30):** aggiornare insieme memoria di Claude, `CLAUDE.md`, `handoff.md`,
  `README.md` e `cosa_mi_serve(agente_e_tool).md`; non comporta commit.
- **Regole di lavoro (dall'utente):** un task alla volta, a fine task ci si ferma e si riferisce; commit e push solo
  su sua conferma esplicita (lui sceglie il messaggio, stile "task N: …"); ogni scelta tecnica va subito nel README
  (sezione "Scelte tecniche e motivazioni"); prima dei test embedding elencare e descrivere i modelli.
- **Misure Task 1–6 (2026-11-30):** `valutazione/misure_pipeline.py` → `valutazione/risultati/misure_pipeline.md`;
  campioni etichettati e **approvati dall'utente** in `valutazione/campioni/` (34 varianti di nomi, 50 schede per
  al_coperto stratificate sul valore previsto, 30 eventi con mesi e località). Commit `76dac75` "task 6 bis: misure dal
  task 1 al 6", pushato su gruppo e origin. Le predizioni dei campioni si ricalcolano dal codice attuale per id.
  Esiti iniziali: dump ok (16.403 pagine); schede 2.340/2.342 (2 errori nella fonte: Tramonti di Sopra, Lignano
  Pineta → markup in 3 chunk); coordinate 1.987/1.993; varianti nomi 31/34 (**"Venezia" → "Venezia Giulia"** via
  prefisso, Malborghetto e Fusine non risolti); al_coperto precisione sì 17/17, no 15/16; mesi recall 0,92; località
  eventi regionali 15/15; passaggi attesi interi 70/70 a ogni dimensione (misura poco discriminante: quasi tutti
  schede); dedup 0 doppioni esatti, 5 quasi doppioni veri + 1 falso (pizzerie di Grado a 78 m), 158 chunk con corpo
  identico.
- **Task 6 tris, correzioni (decise dall'utente; commit `ddf9d60`, pushato):** (a) prefisso mai verso aree/pagina regionale,
  trattino come separatore, `suggerisci` mette prima i nomi che iniziano così (aree comprese); testa geografica
  (Lago/Laghi/Monte/Val/Valle/Sella/Passo/Foresta/Bosco + nome: "Fusine", "Zoncolan"), solo se nessun prefisso; scartata
  la regola "qualsiasi fine di titolo" ("Terme" → Arta Terme). (d) "pinacoteca" al chiuso, nome valutato prima di
  " con ". (e) mesi riga per riga nei chunk di testo degli eventi; refusi su mesi/feste ≥7 lettere con una sola
  lettera sbagliata o mancante (scartata la somiglianza difflib: "naturale" → Natale 192 volte). Esiti: varianti
  **34/34**, al_coperto sì 18/18 e no 15/15 ("non so" = 9 no, 4 sì, 4 incerti), mesi **30/30** (P=R=1,0). Test: 149
  veloci + 4 lenti ok. Revisione (giro 1, a+d+e): Approved, solo Minor (frase spezzata su due righe fuori elenco;
  test mancanti); Fusine e refusi non rivisti dal revisore. README aggiornato (scelte + limiti noti).
  **Non si correggono (limiti nel README):** (b) schede non chiuse nella fonte, (c) 4 formati di coordinate, (f) dedup
  per nomi simili.
- **Commit:** misure `76dac75` "task 6 bis: misure dal task 1 al 6"; correzioni `ddf9d60` "task 6 tris: correzioni nomi,
  al coperto e mesi" (messaggio dell'utente). Entrambi pushati su `gruppo` e `origin`.
- **Prossimo (chiesto dall'utente a fine sessione 2026-11-30): definire le specifiche del Task 7 prima di
  implementarlo**, come nuova sezione della spec, e chiedere all'utente:
  1. se vuole subito l'**elenco descritto dei modelli di embedding** candidati (bge-m3, multilingual-e5,
     Qwen3-Embedding-0.6B, EmbeddingGemma-300m, MiniLM come base debole: architettura, dimensioni, contesto, lingue,
     denso/sparso, costo su CPU) o al Task 12;
  2. dopo la misura dei **token veri** col tokenizer di bge-m3: rifare il chunking contando token veri (250 = 250 token
     bge-m3) oppure tenere il conteggio a parole e dichiararlo nel README;
  3. le misure del Task 7: latenza su CPU di codifica della query, reranking di 20 candidati e ingestion dei 3.367
     chunk (tetto 2 s al p95 per `cerca_luoghi`); download dei modelli (~4 GB) in `data/modelli/`.
  **Decisione 2026-12-01 (domanda 1 chiusa):** si sviluppa con bge-m3 di default. Dopo, prova degli altri modelli con
  chunk fissi a 250: prima EmbeddingGemma-300m, confrontato subito con paraphrase-multilingual-MiniLM-L12-v2 (base
  debole). Scelto il modello, test sulle lunghezze dei chunk; **se i tempi lo permettono, tutte le combinazioni**
  modello × lunghezza. Domanda 2: chunk restano a 250, al Task 7 si misurano i token veri, altre lunghezze solo nei test.
  Domanda 3: download accettato (34 GB liberi prima, circa 29 dopo). **Spec del Task 7 = §12, APPROVATA 2026-12-01**;
  piano Task 7 con Step 4b; modelli in `C:\Users\EliaMezzasalma\modelli_hf` (condivisa, riuso nel progetto aziendale);
  anteprima recall densa in memoria approvata. README aggiornato (tabella modelli, ordine dei test; BM25 comune per i
  modelli senza sparso = proposta da decidere al Task 12).

## 6a-ter. Task 7 — embedding e reranker (CHIUSO 2026-12-01, committato e pushato)

- **Fatto dall'implementatore (subagente):** `rag/src/rag_fvg/embedding.py` (`Embedder`, `Vettori`, `BgeM3`,
  `BgeReranker`, finti, `crea_embedder`, download mirato in `RAG_CARTELLA_MODELLI`, cache dei vettori in
  `data/rag/vettori_bge-m3.npz`), `rag/tests/test_embedding.py`, fixture `cartella_modelli` in `conftest.py`,
  `valutazione/misure_embedding.py` → `valutazione/risultati/misure_embedding.md`. In `misure_pipeline.py` estratte
  `indice_per_localita` e `chunk_corrispondenti` (riusate dall'anteprima; risultati identici, cambiano solo i tempi:
  verificato). Modelli in `C:\Users\EliaMezzasalma\modelli_hf` (~4,3 GB). Test: 156 veloci + 7 lenti ok.
- **Misure (primo giro):** token veri bge-m3 mediana 35, p95 321, max 1.448, ~1,7 token/parola, 0 troncati; query
  p95 0,56 s; **reranking di 20: mediana 42 s, p95 83 s (tetto 2 s superato)**; ingestion 14,4 min (3,9 chunk/s, RAM
  5,9 GB); anteprima 43 domande senza filtri: denso R@5 0,589 R@10 0,655 MRR 0,532; + rerank 0,620 / 0,698 / 0,554.
  "Cosa fare se piove" è più vicino a spiaggia che a museo con bge-m3 vero.
- **Revisione:** Needs fixes. I1 latenza del reranking non spiegata (1,7–128 s, nessuna diagnostica); I2 `data/rag/`
  non in `.gitignore`; I3 "un thread" falso nel report. Minor rimandati nel registro.
- **Decisioni del controller (registro):** query del test semantico cambiata in "musei a Trieste" accettata, più un test
  xfail sul caso pioggia; nel giro di correzione si misurano le alternative del reranking (candidati 5/10/20 ×
  max_length 256/512/1024, thread 4/8/10), senza cambiare i default.
- **Giro di correzione 1 (in esecuzione dalle 11:25):** `.gitignore` con `data/rag/` fatto; xfail aggiunto; script di
  misura con diagnostica rieseguito (12:03): reranking di 20 **mediana 35,5 s, p95 74,5 s** con riscaldamento su
  domande vere. **Causa trovata: il padding dei batch.** La latenza correla 0,87 con il candidato più lungo e solo 0,53
  con i token totali: q08 ha 1.691 token reali che diventano 9.968 con il riempimento (98 s). Velocità circa 190
  token/s, quindi anche senza padding una domanda tipica (~2.000 token) richiede circa 10 s. Dalle 12:03 gira
  `valutazione/diagnosi_reranker.py` → `valutazione/risultati/misure_reranker.md`: A varianti di calcolo (padding,
  ordinamento, batch) su 8 domande; B thread 4/8/10 su 6; C candidati 5/10/20 × max_length 256/512/1024 su 8; D
  qualità (R@5, MRR) con reranking a 5/10/20 su 43. Fine prevista verso le 13:00–13:30. L'utente ha scelto di lasciarlo
  girare tutto.
- **Esito:** giro di correzione 1 approvato dalla revisione mirata (4/4, nessuna rottura). Calcolo a mano ordinato
  con batch piccolo: p95 3,0 s (5×256), 10,7 s (20×256), 16,3 s (20×1024), mai sotto 2 s; con rerank a 256 la qualità
  non migliora il solo denso. **Decisione utente (2026-12-01): A = niente reranking di default (ibrida + RRF, soglia sui
  punteggi della ricerca), B = ColBERT di bge-m3 da misurare al Task 8.** Scritta in spec §12.4 e README.
- **CHIUSO (2026-12-01):** commit `c9ae117` "task 7: embedding bge-m3 e reranker" (codice, test, misure, documenti)
  e `e7d54b7` "task 7 bis: valutazione su 15 domande 'senza risposta'" (messaggi dell'utente), **pushati su `gruppo` e
  `origin`**. Il test lento del reranker usa q01–q03 reali e una query lunga: differenza massima 3,1e-6.
- **Prossimo: riprendere il brainstorming del Task 8** (spec §13). Restano da discutere: ColBERT come riordino finale
  sui ~50 candidati (senza HNSW, compresso), ricerca esatta, Qdrant incorporato per la griglia e server per il compose,
  misura del Task 8 per modo con e senza filtri. Poi promemoria top-k.
- **Regole Git (decisioni utente 2026-12-01):** `CLAUDE.md` entra in **ogni** commit in cui è modificato e non va mai
  nel `.gitignore`. `handoff.md` per ora resta tracciato e va nei commit (si potrà rivedere). Le modifiche a entrambi
  fatte dopo il Task 7 vanno nel primo commit del Task 8.
- **Task 8, decisioni del brainstorming (2026-12-01, da mettere nella spec §13):**
  - soglia = misto coseno denso (decide se c'è qualcosa di pertinente) + fusione DBSF (ordinamento e taglio della coda),
    confrontata con RRF;
  - errore preferito: meglio un passaggio in più che un falso "nessun risultato", quindi soglia permissiva (respinge al
    massimo 1–2 domande con risposta);
  - **FATTO: 15 domande "senza risposta nel corpus" approvate e aggiunte come q54–q68** (`valutazione/domande.yaml` ora
    68 domande, `verifica_domande.py`: 0 problemi). Verifica severa con `esplorazione/verifica_negative.py` su
    `valutazione/candidate_negative.yaml`. Tipi: 3 sezioni assenti (n01–n03, come q45), 8 servizi assenti, 4
    trabocchetti (n12–n15: funivia a Grado, spiagge a Tolmezzo, cioccolato a Udine, mercatini a Lignano Pineta);
    forme: inglese, refusi, lunga;
  - mie proposte ancora da discutere: ColBERT come riordino finale sui ~50 candidati senza indice HNSW e compresso;
    ricerca esatta; Qdrant incorporato per la griglia e server per il compose; misura per modo, con e senza filtri.
  - **Promemoria: far scegliere all'utente il top-k.**
- **Reranker (decisioni utente 2026-12-01, spec §12.4):** calcolo veloce nel Task 7 prima del commit (in corso); nella
  griglia strada b (reranker per lunghezza con bge-m3 + 3 finalisti); **promemoria: più avanti applicare anche la strada
  a** (tutte le combinazioni, 3–4 h). Lunghezza dei chunk da scegliere più avanti, bilancio velocità/precisione.

## 6a-quater. Prova a mano del RAG e 14 errori trovati (2026-12-02; stato aggiornato in §6a-quinquies)

**Metodo deciso dall'utente:** i temi si trattano **uno alla volta, in ordine**; finito uno ci si ferma e si riferisce.

**PROSSIMA SESSIONE (deciso dall'utente il 2026-12-02; si riprende con la frase "riprendiamo il RAG"):** priorità agli errori
della prova a mano rispetto al resto del Task 8, con le skill `superpowers:systematic-debugging` (causa prima della
correzione) e `superpowers:brainstorming` (scelte da fare insieme). Ordine:
1. chiedere all'utente se recuperare i template a blocco (dettagli sotto, punto 11): **non ha ancora risposto**, non
   implementare prima del suo ok;
2. chiudere il punto 11: test lenti, revisione, commit su conferma;
3. punto 4 (chunk "Farmacia"/"Farmacie");
4. punto 12 (sentiero della Val Visdende);
5. gli altri punti della tabella; al 9 (domande scritte male) la tecnica si sceglie insieme.

**Strumenti della prova** (ricerca densa bge-m3 in memoria: niente sparso, niente soglia, niente LLM):
- `esplorazione/sistema_rag.py`: interattivo (`cosa vedere @Gorizia` = filtro località; uscita con `esci` o Ctrl+C),
  `--bozza` (50 domande) e `--conversazioni`.
- `valutazione/domande_bozza_2.yaml`: 50 domande approvate dall'utente, 18 con `@`, 8 senza risposta. Tenute **separate**
  dal set ufficiale (mia proposta): scritte partendo dai chunk, sono più facili (recall@5 0,96 contro 0,589).
- `valutazione/conversazioni.yaml` (7 conversazioni, 30 turni, bozza) e guida `valutazione/prova_a_mano.md`.
- Report: `valutazione/risultati/prova_bozza_2.md` e `prova_conversazioni.md`.

**Misure:** 50 domande, atteso nei primi 5: 41/42 con i filtri, 38/42 senza. Conversazioni, 22 turni che dipendono dal
contesto: 8 scritti dall'utente, 21 riscritti in forma autonoma (riscritture fatte a mano: caso migliore). Contando la
risposta valida che mancava fra gli attesi ("Giornata del Cinema Mutto") i primi sono 9, di cui 7 per fortuna.

**I 14 errori** (trovati sull'output della prova fatta dall'utente; non ha ancora detto se ne ha visti altri):

| # | Errore | Dove si risolve | Stato |
|---|---|---|---|
| 1 | Il contesto si perde: "e quanto costa?" cerca a caso | agente (riscrittura della domanda) | da fare |
| 2 | Mai "nessun risultato" (`escape room @Pordenone` → farmacia) | soglia, Task 8–9 | da fare |
| 3 | `cosa vedere @Venzone`: solo schede con il nome, niente Duomo né mummie (305 schede su 2.110 hanno solo il nome) | ricerca, Task 8–9 | da fare |
| 4 | Chunk vuoti in cima: 34 chunk sono solo "Farmacia"/"Farmacie" | chunking, prima dell'indice | **prossimo** |
| 5 | Sempre 5 risultati, anche se quello buono è uno | soglia, Task 8–9 | da fare |
| 6 | "gratis" non capito: prima una strada e un museo da 6 € | agente (legge il prezzo) | da fare |
| 7 | Mesi e stagioni non filtrati senza il parametro `mese` | filtro, Task 8–9 + agente | da fare |
| 8 | La parola esatta pesa poco ("Campeggio Isola del Paradiso" quinto) | ricerca ibrida, da misurare | da fare |
| 9 | Refusi nel testo della domanda ("mengia" → Maniago) | vedi sotto | da fare |
| 10 | Doppioni tra pagina locale e pagina regionale (zucca, folklore, cinema muto; Terrano tre volte) | Task 8–9 | da fare |
| 11 | Nomi cancellati dalla pulizia ("`* , posta lungo la ferrovia`") | `wikitext.py` | **corretto** |
| 12 | "Strada delle malghe in Val Visdende" nel corpus (dichiara Veneto e FVG; footer solo Veneto) | selezione, prima dell'indice | da fare |
| 13 | Località mostrata diversa dalla fonte (`@Bordano` → "Sacile › Aeroporto di Verona"; eventi con URL della pagina regionale) | formato risultato, Task 9 | da fare |
| 14 | Fonti in contraddizione (Lussari a piedi: 2 h 30 e 3 h) | agente | da fare |

**Ordine proposto:** 11 (fatto) → 4 → 12, perché cambiano i chunk; poi 2, 5, 8, 9, 7, 10, 3, 13 nei Task 8–9; 1, 6 e 14
sono richieste all'agente (scritte in `cosa_mi_serve(agente_e_tool).md`).

**Punto 11, dettagli.** `pulisci` toglieva ogni template, anche quelli dentro le frasi. Ora `_testo_template` tiene il nome
di `{{marker}}` (140 nel corpus, 52 pagine), la sigla di `{{IATA}}` (7) e la strada di `{{strada}}` (6). Test prima della
correzione (3 nuovi), 160 veloci ok; passaggi con nome perso 47 → 1; chunk 3.367 → 3.368 (69 testi nuovi o cambiati);
recall@5 ufficiale invariata (0,589), MRR 0,532 → 0,533. `misure_pipeline` rigenerato, vettori in cache aggiornati.
**Manca:** i test lenti (fermati dall'utente), la revisione, il commit. **Da decidere con l'utente:** si perdono ancora i
template a blocco con testo: `Citylist` (20) e `Destinationlist` (15) con le descrizioni dei luoghi, `Regionlist` (4),
`Nota` (3), `Sentiero` (5, tempi e tappe), `Avviso`, `Citazione`, `Clima`. Tenerli aggiungerebbe chunk nuovi.

**Punto 9, requisito dell'utente (2026-12-02):** il RAG deve dare il risultato **anche se l'utente scrive male**, es. "csa è
da vedr a manniago" invece di "cosa c'è da vedere a Maniago". Misura di partenza (solo denso): senza filtro 1 risultato
su 5 è di Maniago (gli altri sono di Polcenigo, Cansiglio e Vivaro); `@manniago` viene risolto, ma i punteggi scendono
(primo 0,394, contro 0,514 di "cosa vedere @Maniago"). Quindi refusi e soglia vanno tarati insieme. Tecnica da scegliere
con l'utente. Anche `@Gardo` (lettere scambiate) non viene risolto, solo suggerito.

**Soglia, novità per il Task 8:** il nome della località nel testo della domanda gonfia il coseno. Le domande senza
risposta scritte con il nome prendono 0,55–0,64, più di 8 domande buone; con il nome solo nel filtro, le tre provate
scendono a 0,33–0,45, mentre le buone partono da 0,446. La soglia decisa il 2026-12-01 va quindi verificata togliendo la
località dalla query; tre casi sono pochi, da rifare sul set ufficiale.

**Gruppo:** il 2026-12-01 è uscito il ramo `gruppo/feature_app` (interfaccia, DB conversazioni, compose, agente finto,
`docs/contratti.md`). Usa il nostro formato di `cerca_luoghi`, chiede i modelli del risultato in `contratti/` e prevede
già l'elenco degli strumenti usati. Al merge vanno unificati i due `CLAUDE.md`. Non c'è ancora un ramo dell'agente.

## 6a-quinquies. Correzione degli errori della prova a mano (2026-12-04, non committata)

Richiesta dell'utente: recuperare i template a blocco e correggere **tutti** gli errori, non più uno alla volta.

| Errori | Stato |
|---|---|
| 11 nomi cancellati, 4 "Farmacia", 12 Val Visdende, template a blocco | corretti (`wikitext.py`, `corpus.py`): 134 località, 3.353 passaggi |
| 2 "nessun risultato", 5 sempre 5 risultati | soglia 0,48 e coda 0,20 (`ricerca.py`); restano q64, q65, q66 |
| 3 `cosa vedere @Venzone`, 8 parola esatta, 10 doppioni, 13 località e fonte | corretti (`ricerca.py`) |
| 7 mesi e stagioni, 9 domande scritte male | corretti (`domanda.py`, vocabolario `rag/dati/parole_it.txt.gz`) |
| 6 "gratis" | i gratuiti vanno prima; controllare resta compito dell'agente |
| 1 contesto, 14 fonti in contraddizione | **agente**, non ancora nel repo |

**Scelte mie, approvate dall'utente il 2026-12-05:**
1. punteggio = coseno + 0,3 lessicale + 0,2 parole importanti, **al posto di DBSF** deciso il 2026-12-01 (DBSF non misurata);
2. `cerca_luoghi` ricava dal testo la località se il filtro manca (prima era una variante da provare nella griglia);
3. indice in memoria: Qdrant resta al Task 8, dietro `IndiceMemoria`. `Motore` copre già gran parte del Task 9;
4. campo nuovo `fonte` nel risultato, da dire al gruppo;
5. "Strada delle malghe in Val Visdende" fra le pagine escluse a mano.

**Misure** (`valutazione/risultati/misure_ricerca.md`): soglia e pesi tarati sul set ufficiale; bozza 2 e refusi guardati per
correggere le regole, quindi **non sono più una verifica indipendente**. Domande nuove: `valutazione/domande_bozza_3.yaml` (60) e
`conversazioni_3.yaml` (5, 21 turni), da approvare; scheda per l'utente `valutazione/prova_a_mano_2.md`, esito automatico con
`sistema_rag.py --bozza3`. **Primo giro, senza ritocchi:** 51/52 con risposta, 7/8 senza, turni riscritti 16/16. I due errori sono
stati poi corretti su richiesta dell'utente, quindi anche questo gruppo ora non è più indipendente:
- n43 "dove lascio la macchina": `_PARCHEGGIO` in `domanda.py` lo cerca come "parcheggio";
- n57 e d4.1 "museo egizio @Udine": `Parametri.soglia_assenti` = 0,04 in `ricerca.py` alza la soglia se la domanda ha parole italiane
  assenti dalla guida. Le domande straniere sono escluse (`straniera`), altrimenti si perdeva b41 (tedesco).

La soglia va ritarata se cambiano modello o lunghezza dei chunk. Test veloci: 209 ok (dati superati da §6a-sexies).
**Verifica finale (2026-12-04):** ufficiale 36/43 e 13/16 senza filtri, 35/43 e 14/16 con i filtri; bozza 2 42/42 e 8/8; refusi 204/210 (erano
206 prima di `soglia_assenti`); conversazioni 28/28 e 2/2; bozza 3 52/52 e 8/8, turni riscritti 16/16. Tempo 0,38 s mediana, 0,75 s p95 con
il computer occupato (0,20 e 0,35 s nel giro precedente). Giro completo dei test, lenti compresi: 217 passed, 1 xfailed in 1964.72s (0:32:44).

**Prossimi passi (superati, vedi §6a-sexies):** prova a mano dell'utente con `valutazione/prova_a_mano_2.md`; conferma delle scelte qui sopra;
commit su conferma (proposta: `task 7 ter: ricerca, refusi e correzioni dalla prova a mano`); Task 8.

## 6a-sexies. Seconda prova a mano (2026-12-04) e quattro correzioni approvate

L'utente ha provato le 60 domande e le 5 conversazioni di `prova_a_mano_2.md`. Ha segnalato: senza "@" spesso sbaglia; risposte tagliate a
metà frase. Ha chiesto se dipende dai chunk o dall'embedding. **No**, verificato sui dati:
- 74 domande con "@" riscritte con il luogo nel testo ("a Udine"): con risposta 61/61 → 60/61, senza risposta 13/13 → **8/13**. I 5 casi persi
  sono tutti luoghi fuori dalla guida (Bibione, Lubiana, Cortina, Tarcento due volte): il tool mostrava altre città. Errore nostro;
- frasi senza alcun luogo ("dove parcheggio?"): 9 turni su 16 falliscono, riscritti 16/16. Spetta all'agente;
- testo tagliato: lo script di prova stampava 170 caratteri. Nessun passaggio finisce a metà frase, alcuni però **iniziano** a metà
  (sovrapposizione che riprendeva le ultime parole di una frase lunga, es. `Monfalcone#Da_sapere#7`);
- residui di codice wiki in 4 pagine (Forni di Sopra, Sequals, Tramonti di Sopra, Lignano Pineta).

**Approvate dall'utente e fatte (non committate).** Lunghezza dei chunk e modello restano alla griglia (Task 12–13), il contesto all'agente.
1. **Luoghi fuori dalla guida** (`domanda.py`, `ricerca.py`): elenco `rag/dati/luoghi_esterni.txt.gz` (11.397 nomi: pagine geografiche di tutto il
   dump, redirect, comuni FVG senza pagina; si rigenera con `esplorazione/crea_luoghi.py`). "cosa vedere a Bibione" → `localita_non_coperta`.
   Se la guida nomina il luogo si cercano solo quei passaggi ("feste a Cormons" → eventi della pagina regionale).
2. **Inizi a metà frase** (`chunking.py`): la sovrapposizione riprende solo frasi intere, o niente. Ora 0 casi.
3. **Residui wiki** (`wikitext.py`): scheda che contiene un titolo, scheda chiusa con una sola graffa, "alt=" finito nel nome, scheda dentro una
   frase ("servito dall'ATAP di Pordenone"). Schede estratte 2330/2330 (erano 2328), residui 0, passaggi 3.351.
4. **Stampa** (`sistema_rag.py`): testo intero dei passaggi.

**Trovati misurando, stessa causa "senza @":** "centro" era preso per l'abbreviazione di "Centro di Trieste" ("parcheggio vicino al centro a Udine"
non trovava nulla), e così "lago", "bosco", "cima", "borgo", "aeroporto": una parola comune non è più un'abbreviazione. "Cortina d'Ampezzo" era
letta come Ampezzo.

**Misure finali:** luogo nel testo invece che nel filtro 61/61 e 13/13 (gruppo nuovo in `misure_ricerca.py`; prima 60/61 e 8/13); tutti gli altri gruppi
invariati (ufficiale 36/43 e 13/16, con filtri 35/43 e 14/16; bozza 2 42/42 e 8/8; refusi 204/210; conversazioni 28/28 e 2/2; bozza 3 52/52 e 8/8).
Tempo 0,20 s mediana, 0,44 s p95. Giro completo dei test, lenti compresi: 250 passed, 1 xfailed in 671.23s (0:11:11).

**Terza prova a mano:** `valutazione/prova_a_mano_3.md` (40 domande e 4 conversazioni nuove, quasi tutte senza "@"; `domande_bozza_4.yaml`,
`conversazioni_4.yaml`, da approvare; `--bozza4`). Primo giro: 30/30 con risposta, 8/10 senza, riscritte 7/7. Errori: "jesollo" (refuso di un
luogo assente dalla guida, poi corretto) e "fermata della metropolitana a Udine" → Cattedrale **Metropolitana** (lasciato: limite noto).

**Prossimi passi:** esito della terza prova a mano; conferma delle scelte di §6a-quinquies; commit su conferma; Task 8.

**Attenzione:** non lanciare script dalla cartella TEMP di Windows: contiene file `.py` che oscurano librerie (errore pyarrow).

## 6a-septies. Terza prova a mano (2026-12-05) e sei interventi approvati

**Esito della prova dell'utente** (`valutazione/prova_a_mano_3.md`, quasi tutte senza "@"): domande 39/40 (manca solo n. 38 "metropolitana",
limite noto). Al **primo posto** 37 su 39: n. 11 (rifugio Flaiban, risposta 2ª dietro la scheda senza tempi) e n. 19 (10 miglia, 3ª).
Conversazioni: tutte le frasi riscritte ok, "cimitero romano ad Aquileia" con il Sepolcreto 3°; le frasi senza luogo falliscono (compito
dell'agente). Difetto visto nei risultati: i "Nomi simili" per luoghi fuori dalla guida sono assurdi (Villaco → Lauco, Lubiana → Latisana).

**Osservazioni dell'utente e diagnosi:**
1. *Caricamento lento (~3,5 min).* Misurato (`esplorazione/tempi_caricamento.py`): corpus 187 s, dump 17 s, modello 10 s, resto ~6 s.
   Profilo (`esplorazione/profilo_corpus.py`): `_template_chiamato` chiamato 4 volte per ognuna delle 13.891 pagine, e ogni volta divide in
   campi **tutti** i template della pagina un carattere alla volta (965.000 analisi); `_fine_blocco` avanza un carattere alla volta.
2. *Le conversazioni non ricordano la domanda prima.* Voluto: `cerca_luoghi` è senza stato (consegna, più utenti via MCP); la cronologia
   la ha l'agente, che deve riscrivere la domanda o passare `localita`.
3. *Top-1.* Il 100% al primo posto non è realistico né necessario (l'LLM legge tutti i k passaggi, molte domande ne vogliono più d'uno).
   Leve, in ordine: riordino (ColBERT, Task 8), modello, lunghezza dei chunk (griglia, Task 12–13). Sul set ufficiale MRR 0,68.
4. *"magno" preso per un luogo:* **no** (località nessuna, esterna nessuna); fallisce perché è dialetto e "magno" esiste nella guida.
   Prova su 37 frasi (`esplorazione/verbi_scritti_male.py`): nessun verbo diventa luogo, ma il correttore storpia verbi:
   "manggio" → "maggio" (un mese!), "bevo" → "devo", "scio" → "sono"; "vado a Cividal" non trova Cividale.

**Approvati dall'utente (2026-12-05), tutti e sei:**
1. caricamento: (a) `_fine_blocco` con `str.find` e nome del template controllato prima di dividerlo in campi; (b) corpus e chunk salvati in
   `data/interim/cache_corpus/` (`valutazione/cache_corpus.py`, chiave = dump + codice `rag_fvg` + `rag/dati` + parametri). Verifica:
   uscita identica a quella salvata prima (`esplorazione/confronta_corpus.py`, `data/interim/uscita_prima.pkl`);
2. regola delle conversazioni nel documento per il collega (§3), con gli esempi della terza prova;
3. R@1 (giusta al primo posto) in `misure_ricerca.py`; **top-k = 5** nel tool con la coda che taglia (in media 2–4); miglioramento del
   primo posto al Task 8 (ColBERT) e con la griglia, non a mano sui singoli casi;
4. correttore: proteggere le forme dei verbi comuni nei viaggi e non trasformare mai un refuso in un mese; dialetto all'agente;
5. niente "Nomi simili" quando il luogo esiste fuori dalla guida;
6. nuova modalità `sistema_rag.py --scheda` (una riga per domanda, posizione del risultato atteso, ✓/✗, dettaglio a richiesta) e
   prossima prova in quel formato (15–20 domande + 5–10 libere dell'utente).

**Stato (2026-12-05, fatti tutti e sei, non committati):**
1. *caricamento:* dump + corpus 233,6 s → 14,9 s, uscita **identica** (località, alias, pagine, 3.351 chunk); con la cache la prova a mano
   parte in ~15 s (era ~3,5 min); test lenti 11 min → 6,5 min;
2. *conversazioni:* `cosa_mi_serve(agente_e_tool).md` §3, tabella con i sei turni della terza prova e "il RAG non avrà memoria";
3. *R@1:* colonna nuova in `misure_ricerca.md`; ufficiale 0,581 senza filtri, 0,628 con i filtri; bozza 2 0,929; refusi 0,862;
   conversazioni 0,964; luogo nel testo 0,951. Tutte le altre colonne **identiche** a ieri. README: "Quanti risultati (top-k)";
4. *verbi:* `VERBI` in `domanda.py` (forme protette in COMUNI, nel testo diventano l'infinito), mese solo come ultima scelta a parità di
   distanza. "manggio" → "mangio", "bevo"/"scio" intatti, "agoto" → "agosto". Primo giro della scheda 5: "dove scio" dava `nessun_risultato`
   (la parola protetta mancava dalla guida e alzava la soglia) → aggiunto il passaggio all'infinito, ora al primo posto;
5. *nomi simili:* tolti quando il luogo è in `luoghi_esterni` (`ricerca.py`, `non_coperta`);
6. *scheda veloce:* `sistema_rag.py --scheda N` legge `valutazione/scheda_N.yaml`, scrive `risultati/scheda_N.md`, poi dettaglio per numero
   e domande libere. **Scheda 5** (20 domande, località nuove, da approvare): primo giro **13/15 al primo posto, 14/15 presenti, 4/5 senza
   risposta**; dopo il punto 4: 14/15, 15/15, 4/5. Restano n. 2 "comune più alto" (2°, dietro Sappada) e n. 17 "Bovec" (non è nell'elenco
   dei luoghi esterni: in italiano è Plezzo e il dump non ha la pagina). Guida per l'utente: `valutazione/prova_a_mano_5.md`.

Verifiche: test veloci 249 ok; giro completo **257 passed, 1 xfailed in 384 s**; terza prova invariata (28/30 primo posto, 30/30 presenti,
9/10 senza risposta). Script di diagnosi tenuti in `esplorazione/`: `tempi_caricamento.py`, `profilo_corpus.py`, `verbi_scritti_male.py`,
`confronta_corpus.py`, `cerca_spunti.py` (spunti per nuove domande), `prova_frasi.py` (poche frasi da riga di comando).
**Prossimi passi:** prova a mano dell'utente con `prova_a_mano_5.md`; conferma delle scelte di §6a-quinquies; commit su conferma (proposta:
`task 7 ter: ricerca, refusi, caricamento veloce e correzioni dalle prove a mano`); Task 8.

## 6a-octies. Quarta prova a mano (scheda 5) e scheda 6 (2026-12-05)

Esito dell'utente uguale al giro automatico (14/15, 4/5). Due proposte approvate:
1. **riga 2** ("comune più alto"): la guida si contraddice. Sappada "supera Sauris di 33 m" (è in FVG dal 2017), la pagina di Sauris dice
   ancora "il comune più alto". Nella scheda vale Sappada, accettata anche Sauris; la contraddizione la gestisce l'agente (esempio per il collega).
2. **riga 17** ("ristoranti a Bovec"): lista a mano `rag/dati/luoghi_confine.txt` (24 nomi) aggiunta da `crea_luoghi.py`
   all'elenco dei luoghi esterni (README, "Luoghi oltre confine"). Diagnosi in `esplorazione/guarda_due_righe.py`, `candidati_dintorni.py`.
Dopo: scheda 5 **15/15, 5/5**; test veloci 250 ok, lenti 8 passed + 1 xfailed; misure della ricerca identiche (solo il tempo varia).

L'utente ha chiesto le domande della prova già scritte: **scheda 6** (`valutazione/scheda_6.yaml`, guida `prova_a_mano_6.md` con 10 domande
libere e il risultato atteso). Giro automatico: **13/15 al primo posto, 5/5 senza risposta**. Due errori veri, cause trovate, correzioni DA PROPORRE:
- n. 6 "cosa si compra a Fagagna?" → nessun risultato: "compra/comprare" non portano alla sezione Acquisti (la somiglianza resta 0,45 < 0,48);
- n. 13 "grote da vedere a clauzeto" → nessun risultato: "grote" è nel vocabolario (parola olandese scritta in minuscolo nel dump), quindi
  non diventa "grotte" e la soglia sale per la parola assente. Stesso problema per "museu".
- visto in diagnosi: "tore" diventa "tra" e non "torre" (parola comune a distanza 2 che pareggia con una rara a distanza 1).
Diagnosi in `esplorazione/diagnosi_scheda6.py`.
**Correzioni approvate e fatte** (utente: "correggi i tre errori, poi faccio la prova"): sezione Acquisti in GENERICHE; vocabolario senza le
parole con la doppia mancante (50 tolte, 12 vere tenute: README "Doppia mancante"); nel correttore la doppia mancante vince su tutto
("tore" diventava "tre" dopo il primo tentativo, che usava solo la distanza come spareggio). Scheda 6, riga 13: anche la Grotta del Clusantin
(è una grotta di Clauzetto) è accettata, la mancava la mia risposta attesa. Un primo spareggio sulla distanza faceva diventare "casetlo" "casello" invece di castello: tolto. **Esito finale:** scheda 5 15/15 e 5/5,
scheda 6 **15/15 e 5/5**; terza prova invariata; misure: refusi R@1 0,862 → 0,871, recall@5 0,946 → 0,951, MRR 0,911 → 0,920 ("feta della
zuca" ora trovata), tutto il resto identico; test veloci 251 ok, lenti 8 passed + 1 xfailed. Ora tocca all'utente: `prova_a_mano_6.md`.

**Quinta prova a mano dell'utente (2026-12-05):** scheda 6 **15/15 e 5/5**, domande libere L1–L10 tutte come previsto (anche con refusi
diversi: "festa midievale", "museo di coltelli"). Nota: in "vorrei mangiare a cividal" i posti 3–5 sono Come arrivare e Cenni storici
(punteggi 0,80, la coda non li taglia): ordine da migliorare al Task 8 e con la griglia. Domanda dell'utente su Codroipo: nel dump non c'è
nessuna pagina Codroipo (né Passariano né Villa Manin), solo citazioni in 12 pagine d'altri posti, quindi `localita_non_coperta` è giusto.
**Approvati dall'utente:** `scheda_5.yaml` e `scheda_6.yaml`; le cinque scelte di §6a-quinquies; l'esempio Sappada/Sauris aggiunto in
`cosa_mi_serve(agente_e_tool).md` (§3, fonti in contraddizione). Guida `prova_a_mano_6.md` allineata a quella data in chat (L9, L10).
Commit "task 7 tris: prove a mano e correzioni" `e066b33`, pushato su `gruppo` e `origin` (feature_rag). Dopo il push l'utente ha scritto "aggiorna": stato salvato, modifiche ai documenti
non ancora committate. **Prossima sessione: spec del Task 8 (§13).** Da portare nella spec: in "vorrei mangiare a cividal" i posti 3–5
sono fuori tema con punteggio 0,80 (ordine da migliorare con ColBERT/DBSF e misurarlo con R@1).

## 6a-nonies. Spec e piano del Task 8 (2026-12-06)

**Spec §13 approvata** (`docs/superpowers/specs/2026-11-28-modulo-rag-design.md`, dalla riga ~306), builder check fatto (4 domande:
2 risolte da me e scritte come mie scelte, 2 decise dall'utente). Decisioni dell'utente:
- obiettivo = passaggio giusto **al primo posto**: misura principale **R@1** (base: 0,581 ufficiale grezza, 0,628 con filtri, 0,871 refusi);
- **k automatico deciso dal RAG** (il lavoro del collega non c'è ancora): 1 = cosa precisa e già nominata, 3 = scegliere in una categoria,
  dubbio = 3 ("vorrei mangiare a cividal" → 3); più avanti potrà passarlo l'agente (k esplicito vince: scelta mia);
- coda più severa (fuori tema tagliati anche sotto k); soglia di `nessun_risultato` resta permissiva;
- ordinamento: **somma pesata** attuale; DBSF e RRF rimandati a test successivi;
- **ColBERT misurato già nel Task 8** (varianti a/b, N 10/20/50), acceso solo se vince e con ok dell'utente;
- **Task 11:** la descrizione MCP dirà di passare sempre la località e riscrivere la domanda in forma autonoma (memoria = agente);
- **criteri §13.7:** vince R@1 più alto sulle 43 ufficiali; refusi R@1 ≥ 0,871; respinte mai in aumento; colpite al massimo −1 su 43
  (k = 5), nessuna in meno su refusi e conversazioni; a parità più veloce e più semplice.
Mie scelte (da rivedere leggendo): ricerca esatta; Qdrant incorporato (sviluppo, misure) e server (compose); Qdrant = filtri + somiglianze
di tutti i chunk ammessi, il resto resta in `Motore`; equivalenza con `IndiceMemoria` come criterio; soglia sui punteggi senza ColBERT;
etichette `quanti` approvate dall'utente; misura "fuori tema mostrati" per sezione; schede lette con k = 5 (non regressione) e k automatico.

**Piano riscritto** (`docs/superpowers/plans/2026-11-28-modulo-rag.md`, Task 8, righe ~348–555): 8.1 etichette `quanti` (approvazione
utente) → 8.2 vettori ColBERT con cache (float16) → 8.3 `IndiceQdrant` equivalente (filtro per id, stessi risultati sul corpus vero) →
8.4 k automatico → 8.5 riordino ColBERT → 8.6 diagnosi Cividale e regola della coda (approvazione utente prima di implementare) →
8.7 misure finali e scelta di ColBERT (decide l'utente). Aggiornati anche i vincoli globali (k automatico, reranker spento) e il Task 11.
Esecuzione: subagenti come dal 2026-11-28. **L'utente deve ancora confermare il piano.**

## 6a-decies. Task 8 eseguito (8.1–8.7, 2026-12-06): stato e decisioni dell'utente

**Niente committato** (né add, né commit, né push). Tutte le sotto-task fatte e riviste; registro in
`.superpowers/sdd/2026-11-28-modulo-rag/progress.md`, report per sotto-task in `task-8.N-report.md` (8.7: `task-8.7-report.md`).
Esiti riassunti nella spec §13.9 e nel README ("Indice Qdrant", "Quanti risultati", "Coda più severa", "Riordino ColBERT").
- **8.1** etichette `quanti` nei YAML (ufficiale, bozza 2, schede 5–6, conversazioni): **approvate** così come sono (dubbi
  registrati in `valutazione/etichette_quanti.md`).
- **8.2** vettori ColBERT: cache `data/rag/colbert_bge-m3.npz` (543 MiB, 29,4 min di codifica: **non cancellarla**).
- **8.3** `rag/src/rag_fvg/indice.py` (`IndiceQdrant`, `apri_indice`): 0 differenze dall'indice in memoria; p95 0,23 s senza
  filtri. Prova a mano e misure usano Qdrant incorporato in `data/rag/qdrant/` (un processo alla volta).
- **8.4** k automatico (`Analisi.quanti`): 132/146 (90,4%), errori tutti 1 → 3 (nomi nudi).
- **8.5** riordino ColBERT nel `Motore`, spento di default; collezione con ColBERT in `data/rag/qdrant_colbert/` (2,5 GiB,
  solo per le misure: si può cancellare, si ricostruisce in 46 s).
- **8.6** coda 0,2 → **0,1** (fuori tema −28%, nessuna colpita persa); `coda_sezione` spenta. Diagnosi in
  `valutazione/risultati/diagnosi_coda.md`; proposta sulla località con refuso troncato ("cividal") in §6: **approvata**, la
  implementa un task successivo.
- **8.7** tabella completa in `misure_indice.md` (sezione Task 8.7); `misure_ricerca.md` e `misure_indice.md` rigenerati con la
  coda 0,1; `sistema_rag.py --scheda` stampa due letture (k = 5 e k automatico): schede 5 e 6 → 15/15, 5/5 in entrambe.

**Decisioni dell'utente (2026-12-06 sera):**
1. **ColBERT resta spento** per ora; più avanti l'utente lo proverà a mano e deciderà con un altro test manuale. Motivo dalle misure
   (§13.7 alla lettera): la variante b (w 0,3/0,5) **rispetta** i criteri (R@1 ufficiale uguale 0,581/0,628, refusi 0,871 → 0,919/0,924,
   respinte uguali), ma non alza R@1 ufficiale e perde allo spareggio (più veloce e più semplice vince); inoltre fa uscire dai primi 5
   alcune risposte giuste (con w = 0,5: q34, q46, b32, b17/3). La variante a peggiora l'ufficiale. Se lo si accende: b, w = 0,5, N = 10, coda 0,15,
   MaxSim in memoria o Qdrant server (l'incorporato fa ~1,3 s fissi, p95 > 2 s; che il server filtri prima del MaxSim è atteso
   dall'architettura, non misurato).
2. **Etichette `quanti` approvate.** Requisito dell'utente: quando arrivano 3 risultati, la risposta all'utente li unisce **in un
   solo messaggio** (richiesta all'agente, nel README e in `cosa_mi_serve(agente_e_tool).md`).
3. **Coda 0,1 tenuta**; dopo prove a mano l'utente deciderà se alzarla, abbassarla o tenerla.
4. **Proposta "cividal" approvata** (`diagnosi_coda.md` §6): la implementa il task successivo.
5. Commit ancora da proporre (es. `task 8: indice Qdrant, k automatico, coda 0,1, ColBERT misurato e spento`), su `feature_rag`,
   push su `gruppo` e `origin` solo con l'ok.

**Revisione finale (2026-12-06):** pronto da consegnare, nessun critico. **Giro di correzioni finale fatto** (dettagli in
`task-8.7-report.md`, sezione "Giro di correzioni finale"): criteri §13.7 per tipo di variante e spareggio in `misure_indice.py`
(riassunto 8.7 di `misure_indice.md` corretto a mano dagli stessi numeri, senza rilanciare la misura); "server filtra prima" scritto
come atteso; `k` automatico in spec §7 e handoff §3.6; `apri_indice` chiude il client se fallisce (test nuovo); avviso
`search_params` zittito solo in locale; numeri nei testi (coda 0,05 perde 7 domande; nella b anche b17/3 esce e b15/2 guadagna);
nota sui due p95 di Qdrant; riga "b, coda 0,2" nel README.
- *Restano (deciso dal revisore):* gli altri minori del registro (Task 11: `RAG_QDRANT_URL` in `apri_indice`, percorso assoluto,
  doppio `qdrant_url`; ColBERT spento: `colbert_n < k`, dedup, test fragili).

**Per riprendere:** `valutazione/misure_indice.py` (tutto, ~90 min; `--finale` solo 8.7 ~60 min; `--coda` solo 8.6),
`valutazione/misure_ricerca.py` (~5 min), `esplorazione/sistema_rag.py --scheda 5|6`. Chiudere la prova a mano prima delle misure.

## 6a-undecies. Task 8.8 "cividal" e revisioni (2026-12-07)

**Niente committato.** Registro: `.superpowers/sdd/2026-11-28-modulo-rag/progress.md` (sezione "Sessione 2026-12-07"), report
`task-8.8-report.md` (primo giro, "Giro di correzioni", "Secondo giro"); foto `foto-8.8-base.txt` (8aeb640) → `foto-8.8-fix2.txt`.
- **Re-review del giro di correzioni finale del Task 8:** pronto, solo minori. Sistemati da me i testi (7 domande distinte, colpite
  1–2 fra N, coda 0,05 perde 7, dati w = 0,3/0,5, nota della correzione a mano, commento in `indice.py`, CLAUDE.md). Rimandati al
  Task 11: ramo `coda=True` morto in `rispetta`, `_incorporato` su attributo privato, `catch_warnings` non thread-safe.
- **Regola "prima parola con refuso"** (`domanda._prima_parola_con_refuso`): dopo una preposizione, una parola sconosciuta che il
  correttore porta alla prima parola (non comune né italiana) di un solo nome non area diventa quella località ("cividal" → Cividale
  del Friuli). Protezioni: non scatta su luoghi esterni né sui loro refusi (regressione Merano → Marano trovata in revisione e
  corretta), né se un luogo esterno è vicino quanto la correzione ("maiano": Majano, indice per cancellazione); se la correzione è
  già un nome, vince quello. Misure: tutti i gruppi identici alla foto base; nuovo gruppo **"luogo nel testo con refusi"** (305
  prove): 0,905 con e senza la regola (guadagno 0: nei set i nomi sono quasi tutti di una parola). Stress
  (`esplorazione/localita_prima_parola.py --stress 5`, ~5 min): 22 parole, tutte giuste; 0 sui set. Schede 5–6: 15/15, 5/5.
- **Ritocchi approvati e fatti:** memoria nel `Correttore`, `Corpus.e_nome()`.
- **Omonimi esteri** ("in Grecia ad Arta"): `crea_luoghi.py` scrive `rag/dati/aree_esterne.txt.gz` (3922 Stati e regioni dal dump,
  QuickbarCountry/Region; **va nel commit**), regola `_omonimo_estero`. **Revisione: falsi positivi** — basta uno Stato nominato in
  qualunque punto: "vivo in Austria, vorrei andare ad Arta", "atterro a Ronchi e poi vado in Slovenia", "siamo in Carinzia, vorremmo
  andare a Moggio" perdono la località. **Da decidere (utente):** (a) Stato accanto al nome ("in Grecia ad Arta", "ad Arta in
  Grecia", "Arta (Grecia)") — consigliata; (b) lo Stato deve contenere davvero l'omonimo (IsPartOf/breadcrumb dal dump); (a)+(b);
  oppure togliere la regola da questo commit. Poi test negativi della tabella, schede e stress, re-review.
  **DECISO (utente, 2026-12-07): (a) ora** (terzo giro fatto: adiacenza, 370 test; re-review: punteggiatura troppo larga, 10 falsi
  positivi come "siamo in Carinzia, a Moggio cosa vedere?"; quarto giro fatto e rivisto; ultima riga fatta da me con TDD: lo Stato
  dopo il nome con preposizione conta solo se chiude la frase, 3 test negativi nuovi, 384 test veloci; prezzo: "vorrei andare ad Arta
  in Grecia quest'estate" → Arta Terme; restano alla (b) "in Veneto ad Arta", "a San Vito in Veneto", "a Ronchi in Slovenia!";
  foto finale `foto-8.8-finale.txt`); **(b) come controllo in più dopo il commit e prima del Task 9.**
- Minori aperti: memoria `_corrette` senza tetto; `aree_esterne` contiene parole italiane (brava, corvo, creta…) da citare nei
  limiti; Pyright su `(km or accanto).start()` = falso positivo preesistente.
- **Commit FATTO (`98ea611`, messaggio scelto dall'utente; pushato su gruppo e origin) — proposta originale:** uno solo su `feature_rag` (43 file, compreso `rag/dati/aree_esterne.txt.gz`),
  `task 8: indice Qdrant, k automatico, coda 0,1, ColBERT misurato e spento, località con refuso troncato e omonimi esteri`; push su
  `gruppo` e `origin` solo con l'ok.

## 6a-duodecies. Task 9: `cerca_luoghi` come prodotto e località scritte male (2026-12-08)

Spec §14 (approvata), piano Task 9 riscritto in 9.1–9.5 nel piano principale. **Decisioni dell'utente:**
- il Task 9 comprende la chiusura di prodotto (dati salvati `localita.json` / `chunks.jsonl` / `manifesto.json`, `crea_motore`,
  `indice_mancante`), il **refuso nel filtro `localita`** passato dall'agente ("cividal") e i **refusi nei nomi di una parola**
  ("Gado", "Travisio", "Venzno": 40/305 perse oggi) — importanti per l'utente;
- **correzione sicura → si cerca subito** e la risposta porta `localita_intesa` (e `vicino_a_inteso`); correzione incerta →
  `localita_non_coperta` con suggerimenti;
- soglie: **(A) parola giusta trasformata in località = 0**; **(B) refuso corretto nella località sbagliata < 1%**; "gado a udine" → Udine
  (un nome esatto non si corregge mai, "gado" senza preposizione non è Grado), "vado a gado" → Grado.
**Scelte mie** (spec §14.7): `risolvi` resta per l'ingestion (chunk e id invariati), domande e filtri usano `risolvi_esatto` + una
sola funzione `localita_scritta_male`; `localita_intesa` anche per le forme brevi ("Cividale"), non per gli alias; set delle
correzioni false generato in automatico; `RAG_MODELLO_EMBEDDING=bge-m3`, nuove `RAG_TOKEN`/`RAG_OVERLAP`; misura "0 differenze"
del motore da file prima di toccare i refusi. Se A = 0 e B < 1% la regola resta accesa come proposta reversibile, da confermare.
**Stato (2026-12-08 ore 12):** 9.1–9.4 complete e approvate (foto iniziale 65f2657, dopo la 9.4 1342287); 9.5 in corso.
- **9.1** dati salvati (`data/rag/chunks.jsonl` 2,7 MB, `localita.json` 23 KB, `manifesto.json`), `Corpus.salva/da_file`, `risolvi_esatto`.
- **9.2** `crea_motore` da file: **0 differenze su 827 ricerche**; avvio 3,18 s (file 0,04, Qdrant 0,65, valida 0,04, modello 2,21);
  `cerca_luoghi` mediana 573 ms, p95 731 ms. Cartella del modello mancante → eccezione (rimandato al Task 11).
- **9.3** `localita_scritta_male` (477 test): 1 lettera fino a 5 lettere, 2 da 6 ("venzno"→Venzone); "travisio" incerta (Tarvisio,
  Travesio); esterni solo di zona per la distanza diretta (Majano sì, Godo/Garda no); "gado" è in parole_it (gado-gado): nel testo
  "a gado" → niente, nel filtro "gado" → Grado. **Revisione: soglia A non rispettata** (75 parole rare su 2539 diventano luoghi:
  "cena da oreste"→Trieste, "pranzo da tullio"→Zuglio, luigia→Muggia, pecile→Sacile; B: topolo→Toppo, conconello→Contovello) → da
  tarare nella 9.5.
- **9.4** filtro dell'agente (495 test): cividal/Cividale → Cividale del Friuli con `localita_intesa`; gado → Grado; maiano →
  non coperta "Forse: Marano Lagunare"; Villaco senza suggerimenti; `vicino_a` udin → Udine con `vicino_a_inteso`.
- **9.5** in corso: script `valutazione/misure_refusi.py`, taratura della regola per A = 0 e B < 1% (se impossibile: regola spenta
  e casi all'utente). Poi revisione finale e recap.
**Opzione (d) fatta (2026-12-08):** "gado" tolto da `parole_it` (`crea_parole.py`, `NON_ITALIANE`; differenza col file di prima: solo "gado").
**Dopo la revisione del 9.5 (2026-12-08, spec §14.10):** revisione ❌ (A > 0 nel testo con frasi nuove, misura circolare). L'utente ha
deciso: regola dei nomi di una parola spenta nel testo (`NOMI_DI_UNA_PAROLA_NEL_TESTO = False`), testo come prima del Task 9 con
`_parola_scritta_male_come_prima` (risolvi + 8.8, protezioni abitanti e "gradne", nome intero dopo la prima parola corretta), anche i
refusi scritti nella guida corretti; filtro con protezione leggera (parola italiana o comune → incerta); ritaratura con casi separati
dopo i Task 10–11 e prima dei 12–13. Misure in §14.10 della spec e in `misure_prodotto.md` (nuova misura 6).
Dopo il Task 9: Task 10 (ingestion), 11 (MCP e Docker), poi 12–13 (modelli × chunk).

## 6b. Promemoria per dopo il RAG

- **ColBERT per il reranking** (richiesto dall'utente il 2026-12-01): quando si sceglie il rimedio al reranking lento
  (cross-encoder 42 s mediana / 83 s p95 per 20 candidati su CPU), chiedere all'utente se usare la late interaction
  ColBERT di bge-m3 (multi-vettore per token calcolato in ingestion; in Qdrant un terzo vettore nominato multivector).

- **Streaming della risposta** (richiesto dall'utente il 2026-11-28): una volta finito il RAG, ricordare all'utente di
  implementare la visualizzazione progressiva della risposta. È un'estensione facoltativa della consegna (§5.3 del
  PDF) e tocca agente e interfaccia (ruoli "Agente e strumenti" e "Applicazione"): va concordata col gruppo.
- **Tool chiamati visibili nell'interfaccia** (richiesto dall'utente il 2026-11-30): quando il modello restituisce la
  risposta, l'interfaccia web deve mostrare se sono stati chiamati strumenti e quali (es. `cerca_luoghi`, `meteo`,
  `distanza`, eventualmente con i parametri). Serve che l'agente passi all'interfaccia l'elenco delle chiamate del
  turno. Tocca agente e interfaccia: da concordare col gruppo insieme allo streaming.
- **Modelli di embedding** (richiesto dall'utente il 2026-11-30): prima dei test sugli embedding (Task 12–13), elencare
  tutti i modelli candidati con una descrizione e cosa cambia rispetto agli altri (architettura, dimensione dei vettori,
  contesto massimo, lingue, dense/sparse, costo su CPU), così l'utente sa cosa sta testando prima di lanciarlo.
- **Refusi nei nomi di una parola** (trovato il 2026-12-07; ora DENTRO il Task 9, §6a-duodecies): nel gruppo "luogo nel testo con refusi" 40 domande su 305 perdono la
  località per un refuso in un nome di una parola sola ("Travisio", "Gado", "Ude", "Venzno"): né `risolvi` né la regola 8.8 le
  recuperano. È il prossimo margine per le domande scritte male.
- **Filtro `localita` con refuso dall'agente** ("cividal"): ora DENTRO il Task 9 (§6a-duodecies).
- **Dimensioni dei chunk** (richiesto dall'utente il 2026-12-07): nei test (Task 12–13) provare non solo i modelli di
  embedding ma anche lunghezze di chunk diverse (griglia 150/250/350/700/1000 token, con e senza overlap; 1000 solo con
  modelli a contesto lungo), e confrontare le combinazioni modello × lunghezza (tutte, se i tempi lo permettono). Prima di
  lanciare, ricordare all'utente cosa cambia fra le lunghezze (precisione, contesto, numero di chunk, tempi).

## 7. Questioni aperte

- Nomi e ruoli degli altri due membri, repo condiviso: da inserire.
- Framework dell'agente e lingua del codice (Python?): da concordare col gruppo.
- Elenco delle ≥20 località da riportare nel README: si genera dal corpus finale.
- **Documento per il collega "Agente e strumenti"** (2026-11-30): `cosa_mi_serve(agente_e_tool).md` (formato cerca_luoghi, MCP A/B, filtri, citazioni, comuni condivisi, compose, 6 domande aperte). In attesa delle sue risposte.
- **Da proporre al collega del tool `distanza`** (2026-11-30): usare `rag/dati/comuni_fvg.json` (comuni FVG da OSM con coordinate e provincia) come prima fonte del suo tool, così trova anche paesi poco noti senza rete e dà le stesse coordinate del RAG.

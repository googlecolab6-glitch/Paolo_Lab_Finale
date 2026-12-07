# Test manuali — giro 1 (2026-12-07)

Durata prevista: 25–30 minuti, circa 75 ricerche. Località mai usate nelle prove precedenti: Palmanova, Sesto al Reghena, Polcenigo, Erto e
Casso, Marano Lagunare, Gradisca d'Isonzo, Barcis, Paularo, Verzegnis e Monfalcone, più gli omonimi esteri appena cambiati con l'opzione (b).
Gli esiti attesi li ho scritti leggendo il corpus **prima** di provare la ricerca.

**Come si prova.** Dalla cartella del progetto: `.venv/Scripts/python esplorazione/sistema_rag.py`, poi scrivi le domande una per una
("esci" per finire). Per ogni prova segna **ok** o **ko** nell'ultima colonna, con una nota se serve. "k" è il numero di risultati che
il RAG dovrebbe decidere da solo: 1 per una cosa precisa, 3 quando si sceglie in una categoria; "—" vuol dire che non conta.

**Memoria.** Il RAG non ricorda i turni precedenti: la memoria è compito dell'agente, che riscrive la domanda prima di cercare. Per
questo nelle conversazioni (parte F) ogni turno ha due righe:
- **(a) com'è scritta**, cioè la frase incompleta dell'utente ("e lì dove mangio?"). Il RAG non deve inventarsi una località: va bene
  "nessun risultato", oppure risultati generici o di altre località. È ko se esce con sicurezza una località sbagliata come se fosse
  quella giusta.
- **(b) riscritta** come la passerebbe l'agente, con il filtro `@Località`. Deve dare la risposta giusta.

## A. Una località nella frase

| # | Domanda | Atteso | k | ok/ko |
|---|---|---|---|---|
| A1 | quando è stata costruita Palmanova? | Da sapere: 1593, Repubblica di Venezia | 1 | |
| A2 | quante punte ha la stella di Palmanova | 9 punte | 1 | |
| A3 | musei a Palmanova | Museo Civico e Museo Militare | 3 | |
| A4 | si arriva in treno a Palmanova? | Stazione di Palmanova, linea Udine–Cervignano | 1 | |
| A5 | abbazia fortificata a Sesto al Reghena | Abbazia di Santa Maria in Sylvis | 1 | |
| A6 | biscotti tipici di Sesto al Reghena | i bussolani (Acquisti) | 1 | |
| A7 | dove dormire a Sesto al Reghena | Hotel In Sylvis | 3 | |
| A8 | sagre a Polcenigo | Fortajada (aprile), Festa dei Ciclamini (agosto), Sagra dei Thést (settembre), Sagra della Castagna (ottobre) | 3 | |
| A9 | cosa visitare a Gradisca d'Isonzo | Castello, cinta muraria, Duomo, Loggia dei Mercanti… | 3 | |
| A10 | terme romane di Monfalcone sono aperte? | Terme romane: "Chiuso temporaneamente" | 1 | |
| A11 | il lago di Verzegnis è balneabile? | no, non balneabile (pesca, passeggiate, mountain bike) | 1 | |

## B. Località non nella frase (la deve trovare il RAG)

| # | Domanda | Atteso | k | ok/ko |
|---|---|---|---|---|
| B1 | la diga più alta d'Italia | Erto e Casso, Diga del Vajont (261,6 m) | — | |
| B2 | dove si vede la frana del Monte Toc? | Erto e Casso | — | |
| B3 | isola delle conchiglie | Marano Lagunare, Isola di Martignano | — | |
| B4 | falò del 5 gennaio che predice il raccolto | Paularo, Femenate | — | |
| B5 | museo all'aperto di arte contemporanea in Carnia | Verzegnis, Art Park | — | |
| B6 | sfida con le balestre tra Strassoldo e Gradisca | Gradisca, Palio della scure (prima domenica di giugno) | — | |
| B7 | dove si mangia la trota dell'Alto Livenza | Polcenigo | — | |
| B8 | festival musicale davanti a un'abbazia | Sesto al Reghena, Sexto 'Nplugged | — | |

## C. Scritte male: refusi, maiuscole, nomi troncati

| # | Domanda | Atteso | k | ok/ko |
|---|---|---|---|---|
| C1 | cosa vedre a palmanva | Palmanova, Cosa vedere | 3 | |
| C2 | dove si magna a erto | Erto e Casso: Gallo Cedrone, Cervo Bianco, Trattoria Julia, Pizzeria Stella | 3 | |
| C3 | albergi a gradisca | Gradisca d'Isonzo: Albergo Al Ponte, Hotel Franz, La Fortezza | 3 | |
| C4 | lago di barcs | Barcis, Lago di Barcis | — | |
| C5 | SAGRE A POLCENIGO??? | come A8 | 3 | |
| C6 | cascate a paular | Paularo: Cascata di Salino, "das Glirs", "da Naše" | 3 | |
| C7 | museo militare palmanova orari | Museo Militare di Palmanova (Piazza Grande 21); orario solo se c'è nel testo | 1 | |

## D. Omonimi all'estero (novità dell'opzione (b))

| # | Domanda | Atteso | ok/ko |
|---|---|---|---|
| D1 | cosa vedere ad Arta in Grecia | località non coperta (è l'Arta greca) | |
| D2 | in Austria ad Arta cosa vedere | Arta Terme (in Austria non c'è nessuna Arta) | |
| D3 | dove dormire a San Vito in Cadore | località non coperta (San Vito di Cadore) | |
| D4 | festa di San Vito a Marano | Marano Lagunare, Festa di San Vito (giugno): NON San Vito al Tagliamento | |
| D5 | chiesa di San Vito a Resia | Resia, Chiesa di San Vito | |
| D6 | ristoranti a Ronchi in Toscana | località non coperta | |
| D7 | come arrivo a Moggio in Austria? | Moggio Udinese (in Austria non c'è nessun Moggio) | |
| D8 | in Lombardia a Moggio cosa vedere | località non coperta (Moggio in provincia di Lecco) | |

## E. Fuori dalla guida o senza risposta: il RAG deve dirlo, non inventare

| # | Domanda | Atteso | ok/ko |
|---|---|---|---|
| E1 | spiagge a Bibione | località non coperta | |
| E2 | cosa vedere a Portogruaro | località non coperta | |
| E3 | orari di Villa Manin | nessun orario: al massimo l'evento "Estate musicale Villa Manin" (pagina regionale); niente orari inventati | |
| E4 | piscina a Palmanova | nessun risultato | |
| E5 | noleggio sci a Marano Lagunare | nessun risultato (o niente di pertinente sopra la soglia) | |

## F. Conversazioni (memoria): per ogni turno prova prima (a) e poi (b)

**F1 — Erto e Casso, dal luogo ai servizi**

| Turno | (a) com'è scritta → atteso | (b) riscritta → atteso | ok/ko |
|---|---|---|---|
| 1 | cosa c'è da vedere alla diga del Vajont → Erto e Casso (diga, centro visite) | — | |
| 2 | e lì dove mangio? → niente località inventata | dove mangiare @Erto e Casso → le 4 trattorie/ristoranti | |
| 3 | c'è anche un albergo? → niente località inventata | dove dormire @Erto e Casso → Hotel ristorante Erto, La Voce del Tempo | |
| 4 | quando fanno la processione del venerdì santo? → Erto e Casso anche senza filtro? (annota) | sacra rappresentazione della Passione @Erto e Casso → ogni venerdì santo, la sera | |

**F2 — Marano Lagunare, con riferimento a un risultato di 3 turni prima**

| Turno | (a) com'è scritta → atteso | (b) riscritta → atteso | ok/ko |
|---|---|---|---|
| 1 | cosa vedere a Marano Lagunare → Loggia, Torre Millenaria, Palazzo dei Provveditori… | — | |
| 2 | l'isola delle conchiglie dov'è? → Isola di Martignano, vicino a Lignano | — | |
| 3 | si può fare kitesurf lì? → niente località inventata | kitesurf @Marano Lagunare → Kitersurf, isola di Martignano | |
| 4 | e la torre che mi hai detto prima quanto è alta? → niente località inventata | altezza Torre Millenaria @Marano Lagunare → 32 metri | |
| 5 | da lì a Lignano si va in barca? → annota | collegamento in barca da Marano Lagunare a Lignano → motobarca di linea SAF d'estate | |

**F3 — Palmanova, cambio di città e ritorno**

| Turno | (a) com'è scritta → atteso | (b) riscritta → atteso | ok/ko |
|---|---|---|---|
| 1 | com'è fatta Palmanova? → città fortezza a stella con 9 punte | — | |
| 2 | e il museo militare cosa contiene? → annota se trova Palmanova da solo | museo militare @Palmanova → uniformi, cimeli, documenti 1593–seconda guerra mondiale | |
| 3 | ok, adesso Gradisca: c'è un castello? → Gradisca, Castello | — | |
| 4 | e a Palmanova invece quali porte ci sono? → Porta Aquileia, Porta Cividale, Porta Udine | — | |
| 5 | quanti km ci sono fra le due? → il RAG non ha la distanza fra le due: è compito del tool `distanza` dell'agente | — | |

**F4 — Paularo, "quella" e mesi**

| Turno | (a) com'è scritta → atteso | (b) riscritta → atteso | ok/ko |
|---|---|---|---|
| 1 | malghe a paularo → Malga Pizzul, Zermula, Valbertat Bassa, Lanza | — | |
| 2 | quella più in alto? → niente località inventata | malga più alta @Paularo → Malga Pizzul, 1630 m | |
| 3 | c'è una festa a inizio anno? → niente località inventata | festa a gennaio @Paularo → Femenate, 5 gennaio | |

**F5 — Polcenigo, stesso posto e mesi diversi**

| Turno | (a) com'è scritta → atteso | (b) riscritta → atteso | ok/ko |
|---|---|---|---|
| 1 | cosa si fa a Polcenigo a ottobre? → Sagra della Castagna | — | |
| 2 | e in aprile? → niente località inventata | eventi ad aprile @Polcenigo → Fortajada | |
| 3 | cosa compro di tipico? → niente località inventata | acquisti tipici @Polcenigo → cesti in vimini | |

## G. Frasi in catena, vaghe, "vicino a"

| # | Domanda | Atteso | ok/ko |
|---|---|---|---|
| G1 | voglio un posto tranquillo in montagna con un lago | domanda generica: 3 laghi di montagna diversi (es. Barcis, Verzegnis, Cavazzo, Sauris) | |
| G2 | e che abbia anche un museo d'arte (scritta così: deve fallire con grazia) | niente località inventata | |
| G2b | lago in montagna con museo di arte contemporanea all'aperto | Verzegnis (lago + Art Park) | |
| G3 | Art Park Verzegnis è aperto d'inverno? | visitabile tutto l'anno, senza vincoli di orario | |
| G4 | cosa vedere vicino a Palmanova | luoghi vicini (non solo Palmanova), es. Aquileia, Cervignano | |
| G5 | borghi entro 15 km da Sesto al Reghena | Cordovado e San Vito al Tagliamento fra i primi | |
| G6 | eventi a settembre vicino a Sesto al Reghena | Palio di Cordovado (prima domenica di settembre) o altri eventi di settembre vicini | |

## Note finali (da compilare)
- ko e cosa è uscito:
- sorprese:

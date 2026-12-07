# Diagnosi della coda: "vorrei mangiare a cividal" (Task 8.6, 2026-12-06)

Script: `esplorazione/diagnosi_coda.py` (una domanda: `diagnosi_coda.py "vorrei mangiare a cividal"`; tutte le domande con
`quanti: 3`: `--tutte`). Misure delle varianti: `valutazione/misure_indice.py --coda` → sezione "Coda più severa" di
`misure_indice.md`. Indice in memoria (identico a Qdrant, Task 8.3). Numeri "prima" con la coda di allora (0,2).

## 1. Il caso

| # | punti | pura | sezione | passaggio |
|---|---|---|---|---|
| 1 | 0,952 | 0,866 | Dove mangiare | Al Campanile |
| 2 | 0,868 | 0,783 | Dove mangiare | Taverna Longobarda |
| 3 | 0,807 | 0,783 | Come arrivare | Collegamenti ferroviari per Udine… |
| 4 | 0,801 | 0,773 | Come arrivare | Collegamenti autobus per Udine… |
| 5 | 0,800 | 0,760 | Da sapere | Il centro storico medievale… |

Analisi: `corretto = "vorrei mangiare a cividale"`, `sezione = Dove mangiare`, `localita = []`, `generica = False`,
`elenco = False`, `quanti = 3`. Con la coda 0,2 il limite è 0,952 − 0,2 = 0,752: passano tutti fino al 7°.

## 2. Cause

**Causa 1 — perché non diventa un elenco di Dove mangiare: "cividal" non è riconosciuta come località.**
`_localita_nel_testo` prova i refusi solo con `corpus.risolvi`, che confronta la parola con il nome intero
("cividale del friuli": somiglianza 0,54, sotto il limite) e accetta i prefissi solo a parola intera ("cividale", non
"cividal"). Il correttore dei refusi invece la corregge ("cividale") nel testo da cercare. Risultato: nessun filtro di
località, quindi niente modalità `elenco` (serve una località), e la domanda non è "generica" perché "cividale" resta
come parola di contenuto. Con "vorrei mangiare a Cividale" (scritto giusto) si entra in `elenco` e escono solo i due
ristoranti. Questa causa riguarda il riconoscimento delle località (`domanda.py`/`corpus.py`), non la coda: **non è
toccata in questo task** (proposta in fondo).

**Causa 2 — perché la coda 0,2 non taglia gli 0,80: il nome della località resta nel testo da cercare.**
Quando la località è un filtro, `analizza_domanda` la toglie dal testo proprio perché "gonfia il coseno di qualunque suo
passaggio". Qui non è un filtro, quindi resta: tutti i passaggi di Cividale (Come arrivare, Da sapere) hanno pura
0,74–0,79, appena sotto i ristoranti (0,78–0,87). L'unica cosa che separa la sezione giusta è `pref_sezione` (+0,08),
molto meno della coda (0,2). La coda è uno scarto **assoluto** dal primo: con punteggi così compatti lascia passare
qualunque passaggio della stessa città.

## 3. Quante altre domande hanno lo stesso schema

Domande con `quanti: 3` e passaggi attesi (ufficiale con i filtri, bozza 2, conversazioni, schede 5 e 6): **97**, nessuna
esclusa (la sezione attesa si ricava sempre, anche dagli attesi con solo `scheda`/`contiene`). Con k automatico e coda
0,2 mostravano **215 risultati, 32 fuori tema** (sezione non fra quelle degli attesi), in **22 domande**:

| schema | domande | esempi |
|---|---|---|
| non elenco, la domanda **indica una sezione** (come Cividale) | 6 | q32, q53, b21, b24, c7.2 "campeggio @Grado", s6.2 |
| non elenco, **nessuna sezione** nella domanda | 16 | q05, q18, q30, q47, q48, q52, b15, b17, b30, b32, c6.2, c7.1, s5.5, s5.15, s6.3, s6.10 |
| elenco | 0 | — |

Il punto comune a tutte e 22 è la causa 2 (scarto del primo largo rispetto a quanto i punteggi sono vicini); la causa 1
(località scritta male non riconosciuta) l'ho vista solo nel caso Cividale, che non è nei set.
Avvertenza sulla misura: "fuori tema" guarda solo la sezione. Alcuni "fuori" sono utili (s5.5: il lago di Cavazzo
descritto in "Da sapere"; b30: lo stesso testo sui vini in "A tavola"; q32: "Nei dintorni" per "cosa vedere nei
dintorni"), quindi il numero è un tetto, non un conteggio di errori.

## 4. Regole provate (tutte generali, nessuna parola o soglia per una domanda)

- **A — `coda_sezione`** (dalla causa 2 nello schema Cividale): se la domanda indica una sezione e non è un elenco, un
  passaggio di un'altra sezione resta solo se è più simile alla domanda (pura) del migliore della sezione chiesta.
- **B, C, E — coda più stretta**: 0,15 / 0,1 / 0,05 (stesso meccanismo di oggi, scarto dal primo).
- **D — A + coda 0,1.**

| variante | colpite ufficiali k = 5 (grezza / filtri) | refusi | conversazioni | respinte | fuori tema (senza refusi) | refusi: fuori tema | criteri §13.7 |
|---|---|---|---|---|---|---|---|
| oggi (0,2) | 36/43 · 35/43 | 205/210 | 28/28 | invariate | 32/215 | 48/287 | — |
| A `coda_sezione` | −1 / −1 (q34) | ±0 | ±0 | invariate | 30/213 (−6%) | 44/283 | rispettati, ma calo non netto |
| B coda 0,15 | ±0 / ±0 | ±0 | ±0 | invariate | 29/205 (−9%) | 39/270 | rispettati, calo non netto |
| **C coda 0,1** | **±0 / ±0** | **±0** | **±0** | **invariate** | **23/188 (−28%)** | **33/242 (−31%)** | **rispettati** |
| D A + coda 0,1 | −1 / −1 (q34) | ±0 | ±0 | invariate | 23/188 (−28%) | 33/242 | rispettati, A non aggiunge nulla |
| E coda 0,05 | −1 / −1 (q34) | −5 (b32 ×5) | ±0 | invariate | 17/159 (−47%) | 31/195 | **non** rispettati |

R@1 identico in tutte le varianti e in tutti i gruppi (la coda toglie solo dal fondo). Domande con un atteso fra i
mostrati (k automatico): 90/97 in A–D come oggi; 89/97 con E. Negative invariate.

Perché A rende poco: la sezione indicata dalle parole è un indizio, non la verità. In q34 "rifugio" indica Dove
alloggiare, ma il Rifugio Zacchi sta in Dove mangiare: A lo toglie. E nei 16 casi senza sezione A non agisce.

## 5. Scelta

- **`coda` = 0,1 di default** (era 0,2): rispetta tutti i criteri §13.7 e toglie il 28% dei fuori tema mostrati (31% sui
  refusi). Il caso Cividale con la nuova coda: limite 0,852 → mostrati Al Campanile e Taverna Longobarda, nient'altro.
  Si spegne rimettendo `coda=0.2`.
- **`coda_sezione` resta nel codice, spenta** (calo −6%, una colpita persa).
- Limite: 0,1 è l'ultimo valore della curva senza perdite (0,05 ne perde 7: q34, b32 nella bozza 2 e b32 nelle 5 versioni con refusi), quindi il margine è stretto e la scelta è
  tarata sugli stessi set su cui si misura. La coda taglia anche passaggi giusti della sezione chiesta: "campeggio a
  Grado" mostra il primo campeggio e "Come arrivare" (pura più alta), il secondo campeggio (0,581) esce.

## 6. Approvata dall'utente il 2026-12-06, implementata il 2026-12-07 (Task 8.8)

Causa 1: accettare come località una parola dopo "a/in" che è il **prefisso con un refuso** della prima parola di un solo
nome ("cividal" → "Cividale del Friuli"), con le stesse protezioni di oggi (parola non comune, nome unico). È una modifica
a `domanda.py`/`corpus.py` da misurare sui gruppi "refusi" e "luogo nel testo".

**Implementata il 2026-12-07** (`domanda._prima_parola_con_refuso`, `Corpus.prime_parole`; voce nel README). Una parola non nota
dopo una preposizione diventa località se non è un luogo esterno (nemmeno scritta male: "Merano" non è Marano Lagunare), se il
correttore la corregge in una parola né comune né italiana, che è l'unica prima parola di nome altrettanto vicina e inizia un solo
nome non area (o è essa stessa un nome: "sappada"). Esito:
- il caso: i mostrati sono gli stessi di prima con la coda 0,1 (Al Campanile e Taverna Longobarda, 0 fuori tema), ma ora tramite
  `localita = [Cividale del Friuli]`, `generica` ed `elenco`: regge anche se la coda cambia;
- `misure_ricerca.py`: tutti i gruppi identici a prima (R@1, colpite, respinte, negative; "prima" = report della foto base 8aeb640);
  schede 5 e 6 15/15 e 5/5; fuori tema 23 su 97 domande come prima;
- località nuove (`esplorazione/localita_prima_parola.py --stress 5`): 0 sui 589 testi distinti dei set; 20 parole sui 3636 testi
  distinti con refusi casuali, tutte giuste (Cividale, Gemona, Cervignano), 35 analisi cambiate, nessuna località falsa né luogo
  esterno scavalcato.
- secondo giro (stesso giorno): niente località se un luogo esterno è vicino quanto la correzione ("maiano": Majano), nuovo gruppo
  "luogo nel testo con refusi" in `misure_ricerca.py` (R@1 0,905 con e senza la regola: nessun guadagno misurato, gli altri gruppi
  identici), prova di stress su 856 + 4956 testi: 0 parole nei set, 22 giuste nello stress, le 35 analisi di prima invariate.
  "In Grecia ad Arta" ora è il luogo esterno (voce "Omonimi all'estero" nel README).

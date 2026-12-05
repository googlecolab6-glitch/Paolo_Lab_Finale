# Misure di qualità dei Task 1–6

Generato da `valutazione/misure_pipeline.py` il 2026-12-04 17:42. Token = parole (contatore provvisorio fino al Task 7).

## 1. Dump (Task 1)

- sha256 uguale a quello in `config.py`: **sì**
- pagine ns0: 16403 = 13891 articoli + 2512 redirect; articoli vuoti: 0; titoli duplicati: 0
- lettura in streaming: 9.0 s

## 2. Schede e pulizia (Task 2)

- schede nel wikitext grezzo delle pagine del corpus: 2330; estratte dal parser: **2330** (0 pagine con differenze)
- coordinate `lat` scritte nelle schede: 1980, lette come numero: **1974**
  - non letta: Val Rosandra: `45.624°N`
  - non letta: Val Rosandra: `45.624°N`
  - non letta: Monfalcone: `45.808679°`
  - non letta: Monfalcone: `45.799039°`
  - non letta: Clauzetto: `46.245776, 12.887173`
  - non letta: Travesio: `46°11′52N`
- chunk (base 250/0.15, dopo il dedup) con residui di markup, su 3351:
  - template {{ }}: 0
  - link [[ ]]: 0
  - tag html: 0
  - grassetto/corsivo '': 0
  - titolo ==: 0
  - tabella {| |}: 0
  - entita' &...;: 0

## 3. Località (Task 3)

- località nel corpus: 134; località citate nei passaggi del set: 34, mancanti nel corpus: **0** 
- filtri `localita`/`vicino_a` del set (ok = risolta se la domanda si aspetta una località coperta, non risolta se si aspetta `localita_non_coperta`):

| domanda | valore | risolto | via | esito atteso | ok |
|---|---|---|---|---|---|
| q01 | Cividale del Friuli | Cividale del Friuli | esatto | risultati | ✓ |
| q02 | Udine | Udine | esatto | risultati | ✓ |
| q03 | Pordenone | Pordenone | esatto | risultati | ✓ |
| q04 | Trieste | Trieste | esatto | risultati | ✓ |
| q05 | Cividale del Friuli | Cividale del Friuli | esatto | risultati | ✓ |
| q06 | Trst | Trieste | alias | risultati | ✓ |
| q07 | Trieste | Trieste | esatto | risultati | ✓ |
| q09 | Lignano Sabbiadoro | Lignano Sabbiadoro | esatto | risultati | ✓ |
| q11 | Aquileia | Aquileia | esatto | risultati | ✓ |
| q15 | Trieste | Trieste | esatto | risultati | ✓ |
| q16 | Trieste | Trieste | esatto | risultati | ✓ |
| q17 | Venzone | Venzone | esatto | risultati | ✓ |
| q20 | gorizzia | Gorizia | somiglianza | risultati | ✓ |
| q21 | Cormons | None | nessuno | localita_non_coperta | ✓ |
| q22 | Bled | None | nessuno | localita_non_coperta | ✓ |
| q23 | Venezia | None | nessuno | localita_non_coperta | ✓ |
| q29 | Grado | Grado (Italia) | alias | risultati | ✓ |
| q30 | Trieste | Trieste | esatto | risultati | ✓ |
| q31 | Maniago | Maniago | esatto | risultati | ✓ |
| q39 | Palmanova | Palmanova | esatto | risultati | ✓ |
| q43 | Cividale del Friuli | Cividale del Friuli | esatto | risultati | ✓ |
| q45 | Pordenone | Pordenone | esatto | nessun_risultato | ✓ |
| q46 | Trieste | Trieste | esatto | risultati | ✓ |
| q48 | Friuli-Venezia Giulia | Friuli-Venezia Giulia | esatto | risultati | ✓ |
| q49 | Trieste | Trieste | esatto | risultati | ✓ |
| q51 | sauris | Sauris | esatto | risultati | ✓ |
| q54 | Arta Terme | Arta Terme | esatto | nessun_risultato | ✓ |
| q55 | Cervignano del Friuli | Cervignano del Friuli | esatto | nessun_risultato | ✓ |
| q56 | Malborghetto-Valbruna | Malborghetto-Valbruna | esatto | nessun_risultato | ✓ |
| q57 | Venzone | Venzone | esatto | nessun_risultato | ✓ |
| q58 | Sauris | Sauris | esatto | nessun_risultato | ✓ |
| q59 | Cividale del Friuli | Cividale del Friuli | esatto | nessun_risultato | ✓ |
| q60 | Tolmezzo | Tolmezzo | esatto | nessun_risultato | ✓ |
| q61 | San Daniele del Friuli | San Daniele del Friuli | esatto | nessun_risultato | ✓ |
| q62 | Aquileia | Aquileia | esatto | nessun_risultato | ✓ |
| q63 | Sappada | Sappada | esatto | nessun_risultato | ✓ |
| q64 | Gorizia | Gorizia | esatto | nessun_risultato | ✓ |
| q65 | Grado (Italia) | Grado (Italia) | esatto | nessun_risultato | ✓ |
| q66 | Tolmezzo | Tolmezzo | esatto | nessun_risultato | ✓ |
| q67 | Udine | Udine | esatto | nessun_risultato | ✓ |
| q68 | Lignano Pineta | Lignano Pineta | esatto | nessun_risultato | ✓ |

- varianti dei nomi (`campioni/varianti_nomi.yaml`): **34/34** corrette

| variante | atteso | risolto | via | ok | suggerimenti |
|---|---|---|---|---|---|
| udine | Udine | Udine | esatto | ✓ |  |
| TRIESTE | Trieste | Trieste | esatto | ✓ |  |
| Cividale | Cividale del Friuli | Cividale del Friuli | prefisso | ✓ |  |
| Gemona | Gemona del Friuli | Gemona del Friuli | prefisso | ✓ |  |
| San Daniele | San Daniele del Friuli | San Daniele del Friuli | prefisso | ✓ |  |
| Gradisca | Gradisca d'Isonzo | Gradisca d'Isonzo | prefisso | ✓ |  |
| Cervignano | Cervignano del Friuli | Cervignano del Friuli | prefisso | ✓ |  |
| Grado | Grado (Italia) | Grado (Italia) | alias | ✓ |  |
| Lignano | Lignano Sabbiadoro | Lignano Sabbiadoro | alias | ✓ |  |
| Ampezzo | Ampezzo (Italia) | Ampezzo (Italia) | alias | ✓ |  |
| Collio | Collio (territorio) | Collio (territorio) | alias | ✓ |  |
| Lago dei Tre Comuni | Lago di Cavazzo | Lago di Cavazzo | alias | ✓ |  |
| Trst | Trieste | Trieste | alias | ✓ |  |
| Zgonik | Sgonico | Sgonico | alias | ✓ |  |
| Gorizzia | Gorizia | Gorizia | somiglianza | ✓ |  |
| Pordenon | Pordenone | Pordenone | somiglianza | ✓ |  |
| Aquilea | Aquileia | Aquileia | somiglianza | ✓ |  |
| Palmanuova | Palmanova | Palmanova | somiglianza | ✓ |  |
| Tarviso | Tarvisio | Tarvisio | somiglianza | ✓ |  |
| Spilimberg | Spilimbergo | Spilimbergo | somiglianza | ✓ |  |
| Gradisca d Isonzo | Gradisca d'Isonzo | Gradisca d'Isonzo | somiglianza | ✓ |  |
| San Canzian dIsonzo | San Canzian d'Isonzo | San Canzian d'Isonzo | somiglianza | ✓ |  |
| Opicina | Opicina | Opicina | esatto | ✓ |  |
| Prosecco | Prosecco | Prosecco | esatto | ✓ |  |
| Erto | Erto e Casso | Erto e Casso | prefisso | ✓ |  |
| Malborghetto | Malborghetto-Valbruna | Malborghetto-Valbruna | prefisso | ✓ |  |
| Fusine | Laghi di Fusine | Laghi di Fusine | testa geografica | ✓ |  |
| Venezia | None | None | nessuno | ✓ | Venezia Giulia |
| Bled | None | None | nessuno | ✓ |  |
| Cormons | None | None | nessuno | ✓ |  |
| Codroipo | None | None | nessuno | ✓ |  |
| Lubiana | None | None | nessuno | ✓ | Latisana |
| San Vito | San Vito al Tagliamento | San Vito al Tagliamento | prefisso | ✓ |  |
| Forni | None | None | nessuno | ✓ | Forni Avoltri, Forni di Sopra, Forni di Sotto |

## 4. al_coperto e mesi (Task 4) — campioni etichettati a mano

Predizioni ricalcolate dal codice attuale; voci senza chunk con lo stesso id: 0.
- al_coperto: 50/50 etichettate; precisione per classe predetta: {'sì': 1.0, 'no': 1.0}
- matrice predetto → atteso: {'sì': {'sì': 18}, 'no': {'no': 15}, 'non so': {'ambiguo': 4, 'no': 9, 'sì': 4}}
- mesi: 30 eventi; insieme esatto 30; precisione 1.0, recall 1.0
- località degli eventi regionali: 15/15 corrette

## 5. Chunking (Task 5): passaggi attesi rimasti interi

Scheda: esiste un chunk-scheda con quel nome nella località (o in `citata_in`) e sezione. Frase (`contiene`): la frase che la contiene sta intera in un chunk della località e sezione.

| token | overlap | chunk | testo | mediana parole testo | p95 | interi | spezzati | persi |
|---|---|---|---|---|---|---|---|---|
| 150 | 0.15 | 3519 | 1420 | 33.0 | 142 | 70 | 0 | 0 |
| 250 | 0.15 | 3351 | 1252 | 26.0 | 221 | 70 | 0 | 0 |
| 250 | 0.0 | 3343 | 1244 | 26.0 | 211 | 70 | 0 | 0 |
| 350 | 0.15 | 3295 | 1196 | 24.0 | 278 | 70 | 0 | 0 |
| 700 | 0.15 | 3257 | 1158 | 23.0 | 261 | 70 | 0 | 0 |
| 1000 | 0.15 | 3252 | 1153 | 23 | 256 | 70 | 0 | 0 |

## 6. Dedup (Task 6)

- schede prima/dopo: 2330 → 2099
- doppioni esatti rimasti (stesso nome, ≤100 m): **0**
- quasi doppioni (nome simile ≥0.8, ≤100 m): **6**
  - Ristorante Pizzeria Al Doge (Grado (Italia)) ~ Ristorante pizzeria Il Panino (Grado (Italia)) (0.078 km)
  - Santa Maria Maddalena (Pievi della Carnia) ~ Pieve di Santa Maria Maddalena (Villa Santina) (0.0 km)
  - Santuario del Monte Lussari (Tarvisio) ~ Santuario di Monte Lussari (Sentiero del Pellegrino (Monte Lussari)) (0.014 km)
  - Rifugio Luigi Zacchi (Tarvisio) ~ Rifugio Zacchi (Laghi di Fusine) (0.031 km)
  - Rifugio Locanda Al Convento (Tarvisio) ~ Ristorante Locanda al Convento (Monte Lussari) (0.009 km)
  - Bar trattoria Al Triestino (Cimolais) ~ Bar trattoria Al Triestin (Val Cimoliana) (0.0 km)
- stesso nome a 100–500 m (appena oltre la soglia): **0**
- chunk con corpo identico a un altro: 123
  - «* Pievi della Carnia — Dieci antiche pievi che furono un tempo, oltre che centri di culto, sedi di potere civile.»
  - «* Aeroporto Friuli-Venezia Giulia, a Ronchi dei Legionari * Aeroporto di Venezia-Marco Polo * Aeroporto di Verona (Catul»
  - «* Stazione ferroviaria a Carnia sulla linea Pontebbana Udine-Tarvisio.»
  - «* L'azienda SAF gestisce corse extraurbane indirizzate a Tolmezzo e a Udine.»
  - «* Casello autostradale Carnia-Tolmezzo sull'autostrada A23»

Tempo totale: 124.8 s.

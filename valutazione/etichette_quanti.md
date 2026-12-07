# Etichette `quanti` (Task 8.1, 2026-12-06) — DA APPROVARE

Scritte con `esplorazione/etichetta_quanti.py` seguendo la regola della spec §13.2:
**1** = una cosa precisa e già nominata (orario, prezzo, come arrivare, recapito, un fatto o un luogo chiamato per nome);
**3** = scegliere in una categoria; **nel dubbio 3**. Le domande senza risposta non hanno etichetta.
Controllo: `python -I esplorazione/verifica_domande.py --quanti FILE...` (0 problemi su tutti i set).

| Set | con risposta | quanti 1 | quanti 3 |
|---|---|---|---|
| ufficiale (`domande.yaml`) | 46 | 12 | 34 |
| bozza 2 | 42 | 15 | 27 |
| scheda 5 | 15 | 4 | 11 |
| scheda 6 | 15 | 5 | 10 |
| conversazioni (turni) | 28 | 10 | 18 |

## Casi dubbi (da guardare per primi)

**A. Una cosa sola, ma descritta e non nominata → messe a 3** (la regola dice "già nominata"; se preferisci 1, cambiano tutte insieme):
q33 museo sulla prima guerra mondiale · b07 farmacia aperta il sabato @Udine · b09 farfalle vive · b10 museo dei coltelli ·
b11 vecchia miniera · b12 campo di concentramento · b13 un faro · b14 villa di Pasteur · b15 cascata quando piove ·
b16 murales del ciclismo · b17 dove si studia il mosaico · b21 processione di barche per la Madonna · b23 sagra della castagna ·
b24 tanti presepi · b25 cibi di vari paesi a Gorizia · b26 carnevale di Sappada · b29 dolce con noci e uvetta · b30 vino del Carso ·
b35 parcheggio gratis @Gorizia · b36 ciclabile da Salisburgo · scheda 5: comune più alto, uccelli da canto, torre contro i Turchi,
secondo lago naturale, mosaico a Spilimbergo, chiesa esagonale, lago artificiale di Sauris · scheda 6: processione di barche,
chiesa longobarda UNESCO, festa medievale a Gemona, museo dei coltelli, città romana più a nord · conversazioni: c1.0 farfalle,
c3.2 museo gratis, c4.1 festival di libri, c4.2 festival di cinema, c6.1 vino del Carso, c6.2 campo di concentramento,
c7.0 terme, c7.3 parcheggio gratis, c7.6 processione in barca.

**B. Nome nudo di una cosa → messe a 1**: q14 Vajont (ambiguo: diga o comune), q26 Sentiero Rilke, q35 Sagra dei Osei,
q37 tempietto longobardo, q38 frico, b20 festa della zucca, b39 castelo @Gorizzia, scheda 6 "corsa degli asini".

**C. Singoli**: q42 "che tempo farà domani a Udine" (solo meteo, nessun passaggio atteso) → 3; b40 "Is there a synagogue?" → 1
(in inglese, ma la cosa è nominata); scheda 5 "a Lignano d'inverno è tutto chiuso?" → 1 (fatto su un luogo nominato);
scheda 5 "museo delle arti popolari a Tolmezzo" → 1 (nome descrittivo del Museo carnico).

## Tutte le altre
1: q08 q09 q11 q17 q27 q34 q39 · b01–b06 b08 b18 b27 b28 b33 b34 · scheda 5 Krampus, Lignano in treno · scheda 6 Grado in treno,
terremoto, cjalcions quando, nascita di Carnera · c2.0–c2.2, c3.0 c3.1 c3.3, c6.0 c6.3 c6.5, c7.7. Tutto il resto 3.

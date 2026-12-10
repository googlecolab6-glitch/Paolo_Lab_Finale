# Misure della ricerca

Generato da `valutazione/misure_ricerca.py`. R@1 = quota delle domande con risposta che hanno un passaggio atteso al primo posto. Colpite = domande con almeno un passaggio atteso fra i 5 mostrati. Negative = domande senza risposta in cui la ricerca lo dice. Respinte = domande con risposta finite in 'nessun risultato'. Il gruppo ufficiale serve a tarare, gli altri a verificare.

| gruppo | configurazione | R@1 | recall@5 | MRR | colpite | negative | respinte | risultati medi |
|---|---|---|---|---|---|---|---|---|
| ufficiale, domanda grezza | prima (solo denso, domanda grezza) | 0.419 | 0.589 | 0.512 | 29/43 | 0/16 | 0 | 5.0 |
| ufficiale, domanda grezza | denso + parole esatte | 0.488 | 0.620 | 0.564 | 30/43 | 0/16 | 0 | 5.0 |
| ufficiale, domanda grezza | finale | 0.581 | 0.682 | 0.684 | 36/43 | 13/16 | 0 | 3.3 |
| ufficiale, con i filtri | prima (solo denso, domanda grezza) | 0.419 | 0.620 | 0.524 | 30/43 | 4/16 | 0 | 4.8 |
| ufficiale, con i filtri | denso + parole esatte | 0.512 | 0.655 | 0.595 | 31/43 | 4/16 | 0 | 4.8 |
| ufficiale, con i filtri | finale | 0.628 | 0.671 | 0.707 | 35/43 | 14/16 | 1 | 3.2 |
| bozza 2 | prima (solo denso, domanda grezza) | 0.857 | 0.960 | 0.903 | 41/42 | 2/8 | 0 | 5.0 |
| bozza 2 | denso + parole esatte | 0.976 | 0.984 | 0.988 | 42/42 | 2/8 | 0 | 5.0 |
| bozza 2 | finale | 0.929 | 0.976 | 0.964 | 42/42 | 8/8 | 0 | 1.8 |
| bozza 2 con refusi | prima (solo denso, domanda grezza) | 0.800 | 0.902 | 0.845 | 195/210 | 0/0 | 0 | 5.0 |
| bozza 2 con refusi | denso + parole esatte | 0.848 | 0.915 | 0.883 | 197/210 | 0/0 | 0 | 5.0 |
| bozza 2 con refusi | finale | 0.871 | 0.944 | 0.920 | 205/210 | 0/0 | 3 | 1.9 |
| conversazioni | prima (solo denso, domanda grezza) | 0.929 | 0.964 | 0.940 | 27/28 | 1/2 | 0 | 5.0 |
| conversazioni | denso + parole esatte | 0.929 | 0.964 | 0.946 | 27/28 | 1/2 | 0 | 5.0 |
| conversazioni | finale | 0.964 | 0.935 | 0.982 | 28/28 | 2/2 | 0 | 1.5 |
| luogo nel testo invece che nel filtro | prima (solo denso, domanda grezza) | 0.902 | 0.948 | 0.934 | 60/61 | 0/13 | 0 | 5.0 |
| luogo nel testo invece che nel filtro | denso + parole esatte | 0.885 | 0.967 | 0.922 | 60/61 | 0/13 | 0 | 5.0 |
| luogo nel testo invece che nel filtro | finale | 0.951 | 0.964 | 0.973 | 61/61 | 11/13 | 0 | 1.6 |
| luogo nel testo con refusi | prima (solo denso, domanda grezza) | 0.738 | 0.875 | 0.811 | 281/305 | 0/0 | 0 | 5.0 |
| luogo nel testo con refusi | denso + parole esatte | 0.764 | 0.887 | 0.822 | 279/305 | 0/0 | 0 | 5.0 |
| luogo nel testo con refusi | finale | 0.905 | 0.939 | 0.937 | 298/305 | 0/0 | 5 | 1.6 |
| luogo nel testo con refusi | finale senza la regola 8.8 (prima parola con refuso) | 0.905 | 0.939 | 0.937 | 298/305 | 0/0 | 5 | 1.6 |

Tempo per ricerca (codifica compresa): mediana 0.33 s, p95 0.55 s.

## Errori rimasti: ufficiale, domanda grezza

- q07 (atteso assente): I'm in Trieste for just one day, what are the must-see places? → Periferia_nord_di_Trieste#Cosa_vedere#2, 0.698
- q14 (atteso assente): Vajont → Vajont#Introduzione#1, 0.953
- q32 (atteso assente): Siamo una coppia sulla sessantina, appassionati di storia romana e longobarda. Abbiamo un weekend e partiamo da Udine: cosa ci consigli di vedere nei dintorni? → Udine#Nei_dintorni#1, 0.769
- q43 (atteso assente): Sabato visito Cividale del Friuli e una seconda località nelle vicinanze: quali soluzioni sono consigliate in caso di pioggia? → Cividale_del_Friuli#Cosa_vedere#4, 0.812
- q48 (atteso assente): È la prima volta che vengo in Friuli Venezia Giulia e non so praticamente niente della regione. Da dove mi conviene iniziare? → Friuli-Venezia_Giulia#Da_sapere#1, 0.748
- q52 (atteso assente): Vorrei fare una camminata sul Carso con vista sul mare, niente di troppo impegnativo → Carso_triestino#Cosa_fare#1, 0.692
- q53 (atteso assente): Vorrei visitare un borgo di montagna autentico, con le case tradizionali in pietra o in legno, non le solite località sciistiche piene di gente. → Poffabro#Cosa_vedere#4, 0.714
- q64 (doveva dire 'nessun risultato'): Orari dell'acquario di Gorizia → Gorizia#Sicurezza#2, 0.692
- q65 (doveva dire 'nessun risultato'): c'è una funivia a Grado per vedere la laguna dall'alto? → Grado_(Italia)#Cosa_vedere#6, 0.705
- q66 (doveva dire 'nessun risultato'): spiagge vicino a Tolmezzo per fare il bagno → Trasaghis#Dove_alloggiare#2, 0.618

## Errori rimasti: ufficiale, con i filtri

- q07 (atteso assente): I'm in Trieste for just one day, what are the must-see places? → Periferia_nord_di_Trieste#Cosa_vedere#2, 0.698
- q14 (atteso assente): Vajont → Vajont#Introduzione#1, 0.953
- q32 (atteso assente): Siamo una coppia sulla sessantina, appassionati di storia romana e longobarda. Abbiamo un weekend e partiamo da Udine: cosa ci consigli di vedere nei dintorni? → Udine#Nei_dintorni#1, 0.769
- q43 (atteso assente): Sabato visito Cividale del Friuli e una seconda località nelle vicinanze: quali soluzioni sono consigliate in caso di pioggia? → nessun risultato
- q46 (atteso assente): Arriviamo a Trieste in treno venerdì sera e ripartiamo domenica pomeriggio. Non abbiamo la macchina: cosa possiamo vedere in città e nei dintorni con i mezzi pubblici, tipo il castello di Miramare o il tram di Opicina? → Trieste#Come_arrivare#5, 0.737
- q48 (atteso assente): È la prima volta che vengo in Friuli Venezia Giulia e non so praticamente niente della regione. Da dove mi conviene iniziare? → Friuli-Venezia_Giulia#Da_sapere#1, 0.546
- q52 (atteso assente): Vorrei fare una camminata sul Carso con vista sul mare, niente di troppo impegnativo → Carso_triestino#Cosa_fare#1, 0.692
- q53 (atteso assente): Vorrei visitare un borgo di montagna autentico, con le case tradizionali in pietra o in legno, non le solite località sciistiche piene di gente. → Poffabro#Cosa_vedere#4, 0.714
- q65 (doveva dire 'nessun risultato'): c'è una funivia a Grado per vedere la laguna dall'alto? → Grado_(Italia)#Cosa_vedere#6, 0.705
- q66 (doveva dire 'nessun risultato'): spiagge vicino a Tolmezzo per fare il bagno → Tolmezzo#Nei_dintorni#1, 0.564

## Errori rimasti: bozza 2


## Errori rimasti: bozza 2 con refusi

- b28/1 (atteso assente): Se a Tireste chiedo un cappo in b cosa mi portano? → Periferia_est_di_Trieste#Cosa_vedere#1, 0.612
- b41/1 (atteso assente): Wo kann man im Winer langlaufen? → nessun risultato
- b29/2 (atteso assente): dole friulano ripino di nocci e uveetta → Valli_e_Dolomiti_friulane#Da_sapere#1, 0.545
- b41/3 (atteso assente): Wo kann man im Wniter langlaufen? → nessun risultato
- b40/5 (atteso assente): Is tere a synagogue? → nessun risultato

## Errori rimasti: conversazioni


## Errori rimasti: luogo nel testo invece che nel filtro

- b49 (doveva dire 'nessun risultato'): cosa vedere a Tarcento → Cavazzo_Carnico#Cosa_vedere#2, 0.511
- c5.1 (doveva dire 'nessun risultato'): cosa vedere a Tarcento → Cavazzo_Carnico#Cosa_vedere#2, 0.511

## Errori rimasti: luogo nel testo con refusi

- b40/2 (atteso assente): Is tere a snyagogue a Trieste → nessun risultato
- b41/3 (atteso assente): Wo kaann man im Witer lagnlaufen a Paluza → nessun risultato
- b41/4 (atteso assente): Wo kannn man im Witner langlaufen a Paluzza → nessun risultato
- c7.1/4 (atteso assente): Ci soon le teme a Grado → nessun risultato
- b41/5 (atteso assente): Wo kann man im Wniter langlaufen a Paluzza → nessun risultato
- c5.2/5 (atteso assente): cosa vedere a Venzno → Venzone#Cosa_vedere#4, 0.789
- d5.5/5 (atteso assente): castello a Dino → Parco_naturale_delle_Prealpi_Giulie#Dove_alloggiare#7, 0.652

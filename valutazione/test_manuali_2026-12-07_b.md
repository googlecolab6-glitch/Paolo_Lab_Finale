# Test manuali — giro 2, solo opzione (b) (2026-12-07)

Durata: circa 10 minuti, 20 ricerche. Come si prova: `.venv/Scripts/python esplorazione/sistema_rag.py`, poi le domande una per
una ("esci" per finire). Segna ok/ko. Esiti attesi letti dal dump (`rag/dati/contenitori_esterni.txt.gz`) e verificati sul corpus
vero prima di consegnare la scheda (442 test veloci, misure identiche al commit).

## A. Luogo all'estero: deve dire "località non coperta"

| # | Domanda | Atteso | ok/ko |
|---|---|---|---|
| 1 | spiagge a San Vito in Sicilia | non coperta: San Vito (San Vito Lo Capo) | |
| 2 | ad Arta (Spagna) dove dormire | non coperta: Arta (Artà, Baleari) | |
| 3 | Moggio in Etiopia | non coperta: Moggio | |
| 4 | a Ronchi in Piemonte cosa vedere | non coperta: Ronchi (la frase continua dopo lo Stato) | |
| 5 | ad arta in grecia cosa vedere | non coperta: Arta (tutto minuscolo) | |
| 6 | Moggio, Lombardia: dove mangiare | non coperta: Moggio (senza preposizione) | |
| 7 | Arta nelle Baleari cosa vedere | non coperta: Arta ("nelle") | |
| 8 | musei ad Arta nell'Epiro | non coperta: Arta ("nell'") | |
| 9 | musei a Ronchi in Veneto | non coperta: Ronchi (prima uscivano passaggi di Ronchi dei Legionari) | |
| 10 | chiese a San Vito in Sicilia | non coperta: San Vito (prima la chiesa di San Vito di Resia) | |
| 11 | cosa vedere a Legnano in Lombardia | non coperta: Legnano (non Lignano) | |

## B. Luogo nostro: deve rispondere sul Friuli Venezia Giulia

| # | Domanda | Atteso | ok/ko |
|---|---|---|---|
| 12 | cosa vedere a San Vito in Friuli | San Vito al Tagliamento | |
| 13 | a Ronchi in Francia cosa vedere | Ronchi dei Legionari (in Francia nessuna Ronchi) | |
| 14 | in Grecia ad Arta Terme cosa vedere | Arta Terme, chiese (nome intero: solo nostro) | |
| 15 | a Moggio in Austria ci vado dopo | Moggio Udinese | |
| 16 | treno da Moggio in Lombardia quanto ci mette | Moggio Udinese / Udine, Come arrivare ("da" = partenza) | |
| 17 | aeroporto di Ronchi | Ronchi dei Legionari, Come arrivare | |
| 18 | festa di San Vito a Marano | Marano Lagunare, Festa di San Vito | |
| 19 | sciare in Carinzia, Austria | risultati di sci (non "non coperta", non Carnia come filtro) | |
| 20 | musei nelle vicinanze di Udine | musei di Udine | |

## Limiti noti (non sono ko)
- Nome senza preposizione accanto a uno Stato che **non** lo contiene ("Moggio, Austria: dove mangiare"): risponde "'Austria' non è
  nel corpus".
- "cosa vedere a Legnano" senza Stato dà Lignano Sabbiadoro (correzione dei refusi, già prima).
- Con la virgola lo Stato deve chiudere la frase: "Arta, Grecia cosa vedere" resta Arta Terme ("Arta, Grecia, cosa vedere" no).

## Note finali (da compilare)
- ko e cosa è uscito:

"""Crea la presentazione. Serve python-pptx:  python presentazione/crea_presentazione.py

Ordine per argomento: sito e architettura, RAG, agente e strumenti, verifiche. Le spiegazioni (testi.py) vanno nelle note di ogni slide."""
from pathlib import Path

from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from stile import (ADRIATICO, BIANCO, BORDO, CIELO, GRIGIO, NOTTE, ORO, ORO_TENUE, ROSSO, TENUE, TESTO, Pagina, colore, nuova, poligono)
from testi import TESTI

QUI = Path(__file__).parent
IMG = QUI / "immagini"
SEZIONI = {"sito": "Sito, back end e architettura", "rag": "Documenti e ricerca (RAG)", "agente": "Agente e strumenti", "fine": "Verifiche e conclusioni"}
prs = nuova()
prs.core_properties.title = "Assistente di viaggio per il Friuli Venezia Giulia"
prs.core_properties.author = "Elia, Giacomo, Simone"


def pagina(titolo, sezione, **k):
    p = Pagina(prs, titolo, SEZIONI[sezione], **k)
    n = len(prs.slides)
    p.note(TESTI[n - 1])
    return p


# 1 ---------------------------------------------------------------- titolo
p = pagina("Assistente di viaggio per il\u00a0Friuli\u00a0Venezia\u00a0Giulia", "sito", sfondo=NOTTE)
t = p.s.shapes.title
t.left, t.top, t.width, t.height = Inches(.9), Inches(1.0), Inches(11), Inches(1.7)
for r in t.text_frame.paragraphs[0].runs:
    r.font.size, r.font.color.rgb = Pt(44), colore(BIANCO)
for s in list(p.s.shapes)[1:]:
    s._element.getparent().remove(s._element)
p.testo(.9, 2.8, 11, .5, "Un agente con strumenti e ricerca nei documenti, che gira in locale", 22, "C6D6EA")
p.testo(.9, 3.6, 11, .8, ["**Elia** · documenti e retrieval     **Giacomo** · agente e strumenti     **Simone** · applicazione"], 18, BIANCO)
p.testo(.9, 4.1, 11, .4, "Progetto finale ITS Alto Adriatico, traccia B · 16 dicembre 2026", 16, "C6D6EA")
k = 13.333 / 600
monti = [(0, 92), (28, 58), (52, 74), (86, 34), (112, 62), (140, 44), (172, 70), (206, 56), (248, 82), (345, 97), (345, 110), (0, 110)]
vicini = [(0, 98), (22, 72), (44, 86), (70, 48), (96, 80), (124, 60), (150, 86), (178, 74), (214, 94), (262, 90), (318, 98), (360, 96), (392, 101), (392, 110), (0, 110)]
base = 7.5 - 110 * k
poligono(p, monti, 0, base, k, "4A6C9B")
poligono(p, vicini, 0, base, k, "7F9CC2")
p.riquadro(388 * k, base + 101 * k, 212 * k, 9 * k, fondo=ADRIATICO, forma=MSO_SHAPE.RECTANGLE)

# 2 ---------------------------------------------------------------- che cosa fa
p = pagina("Una domanda, tre strumenti, una risposta con le fonti", "sito")
p.immagine(IMG / "risposta.png", .6, 1.5, 8.1, "Il sito: domanda su Trieste con la pioggia, risposta, fonti e strumenti utilizzati")
for i, (a, b) in enumerate((("Meteo", "Sabato a Trieste: 92% di probabilità di pioggia"), ("Guida", "Solo posti al chiuso, ciascuno con il numero della sua fonte"),
                            ("Distanza", "5,1 km fino a Muggia, in linea d'aria"))):
    y = 1.5 + i * 1.2
    p.testo(9.05, y, 3.7, .35, a, 20, ADRIATICO, True)
    p.testo(9.05, y + .38, 3.7, .7, b, 16)
p.testo(.6, 5.3, 12.1, .4, "Quello che non sa, lo dice", 20, ADRIATICO, True)
p.testo(.6, 5.75, 12.1, 1.1, ["Copre solo la regione e solo ciò che c'è nella guida: rifiuta le domande fuori tema e chiede di precisare quelle ambigue.",
                              "Il modello linguistico gira sul nostro computer: conversazioni e domande non vanno a un servizio esterno."], 16)

# 3 ---------------------------------------------------------------- architettura
p = pagina("Quattro servizi in Docker, il modello sul computer", "sito")
p.riquadro(2.75, 1.5, 8.05, 5.2, fondo=CIELO, bordo=BORDO)
p.testo(2.95, 1.58, 5, .3, "docker compose up", 14, GRIGIO, True)
br = p.riquadro(.6, 2.35, 1.65, 1.1, ["**Browser**"], 16, BIANCO, bordo=GRIGIO)
web = p.riquadro(3.05, 2.1, 2.2, 1.6, ["**web** :8000", "pagina, API, SQLite"], 16, BIANCO, bordo=ADRIATICO)
ag = p.riquadro(5.7, 2.1, 2.2, 1.6, ["**agente** :8001", "ciclo e controlli"], 16, BIANCO, bordo=ADRIATICO)
mcp = p.riquadro(8.35, 2.1, 2.2, 1.6, ["**mcp** :8002", "i tre strumenti"], 16, BIANCO, bordo=ADRIATICO)
qd = p.riquadro(8.35, 4.75, 2.2, 1.6, ["**qdrant**", "3351 passaggi con i loro vettori"], 16, BIANCO, bordo=ADRIATICO)
lm = p.riquadro(5.7, 4.75, 2.2, 1.6, ["**LM Studio** :1234", "Qwen3 8B, fuori da Docker"], 16, ORO_TENUE, bordo=ORO)
om = p.riquadro(11.15, 2.1, 1.6, 1.6, ["**Open-Meteo**", "su Internet"], 15, ORO_TENUE, bordo=ORO, margine=.05)
for a, b in ((br, web), (web, ag), (ag, mcp), (mcp, om)):
    p.freccia(a, b)
p.freccia(mcp, qd, 2, 0)
p.freccia(ag, lm, 2, 0)
p.testo(3.05, 4.75, 2.35, 1.6, ["Ogni servizio si può cambiare o riavviare da solo.", "In oro ciò che sta fuori da Docker."], 14, GRIGIO)

# 4 ---------------------------------------------------------------- front end
p = pagina("Ogni risposta mostra fonti, strumenti e ragionamento", "sito")
p.immagine(IMG / "dettagli.png", .6, 1.5, 5.95, "Risposta con ragionamento aperto, schede delle fonti e strumenti utilizzati con argomenti, esito e durata")
p.testo(7.0, 1.5, 5.7, 5.4, ["**Fonti come schede:** il numero nel testo porta alla scheda, la scheda porta alla pagina di Wikivoyage.",
                             "**Mostra ragionamento:** i passi fatti, in italiano. Compare solo a risposta finita.",
                             "**Strumenti utilizzati:** argomenti esatti, esito e durata di ogni chiamata.",
                             "**Conversazioni:** si riaprono, si rinominano, si fissano in alto e si eliminano con conferma.",
                             "**HTML, CSS e JavaScript senza framework:** niente da compilare, e nulla si scarica da Internet mentre si usa.",
                             "**Sicurezza:** il Markdown diventa HTML con marked e viene ripulito con DOMPurify, così nel testo non passa codice."], 17, punti=True, spazio=11)

# 5 ---------------------------------------------------------------- streaming
p = pagina("La bozza scorre subito, la risposta vera è quella verificata", "sito")
for y, n, testo, file, descr in ((1.5, 1, "Ragiona e usa gli strumenti", "pensando.png", "Indicatore «Sto pensando…» con il cronometro"),
                                 (2.45, 2, "Scrive la bozza, già formattata", "bozza.png", "Bozza con il bordo tratteggiato"),
                                 (4.1, 3, "Il codice verifica: risposta definitiva", "finale.png", "Risposta definitiva con le fonti")):
    p.testo(.6, y, 4.9, .35, f"**{n}.** {testo}", 15, ADRIATICO)
    p.immagine(IMG / file, .6, y + .36, {1: 4.9, 2: 4.9, 3: 3.75}[n], descr)
p.testo(6.2, 1.5, 6.5, .4, "Il testo finale può essere diverso, ed è voluto", 19, ADRIATICO, True)
p.testo(6.2, 1.95, 6.5, 1.5, "Citazioni, distanze e orari si controllano solo sulla risposta completa. La bozza è provvisoria: nel database si salva soltanto la versione verificata.", 17)
p.testo(6.2, 3.55, 6.5, .4, "A volte la bozza si ferma e si aspetta", 19, ADRIATICO, True)
p.testo(6.2, 4.0, 6.5, 1.5, "Se un controllo trova un problema, il modello riscrive. La riscrittura non si trasmette: arriva tutta insieme alla fine, mentre il cronometro va avanti.", 17)
p.testo(6.2, 5.6, 6.5, 1.2, "**Come arriva al browser:** eventi dal server (SSE), dall'agente al sito alla pagina. L'ultimo evento contiene la risposta verificata.", 16)

# 6 ---------------------------------------------------------------- back end
p = pagina("Il back end salva, inoltra e non lascia mai la pagina a metà", "sito")
passi = (("1. Riceve", "POST del messaggio: la conversazione esiste?"), ("2. Prepara", "Legge gli ultimi 20 messaggi e salva subito la domanda"),
         ("3. Inoltra", "Chiama l'agente e gira gli eventi al browser"), ("4. Salva", "Solo la risposta verificata, prima di mandarla"))
prima = None
for i, (a, b) in enumerate(passi):
    r = p.riquadro(.6 + i * 3.1, 1.55, 2.75, 1.5, [f"**{a}**", b], 16, TENUE, spazio=4)
    if prima:
        p.freccia(prima, r)
    prima = r
p.testo(.6, 3.35, 6, .4, "API REST con FastAPI", 20, ADRIATICO, True)
p.tabella(.6, 3.82, [1.2, 5.0], [["Metodo", "/api/conversazioni"], ["GET", "elenco, oppure una conversazione con i messaggi"], ["POST", "nuova conversazione"],
                                  ["PATCH", "cambia il titolo o fissa in alto"], ["DELETE", "elimina la conversazione e i suoi messaggi"],
                                  ["POST", "…/messaggi/stream: domanda e risposta a eventi"]], 15, .47)
p.testo(7.3, 3.35, 5.4, .4, "Perché così", 20, ADRIATICO, True)
p.testo(7.3, 3.85, 5.4, 3, ["**La domanda si salva prima:** se qualcosa si rompe, non va persa.",
                            "**Gli errori diventano messaggi:** agente spento, modello fermo o tempo scaduto si leggono nella conversazione.",
                            "**Il tempo massimo** vale fra un evento e il successivo (660 s), non sulla durata totale.",
                            "**Se si chiude la pagina** non resta salvato nulla a metà."], 16, punti=True, spazio=8)

# 7 ---------------------------------------------------------------- database
p = pagina("Le conversazioni restano in SQLite, separate fra loro", "sito")
p.immagine(IMG / "benvenuto.png", .6, 1.5, 5.95, "Elenco delle conversazioni e pagina iniziale con quattro domande d'esempio")
p.testo(.6, 4.5, 5.95, 2.3, ["**In alto** le conversazioni fissate, poi le più recenti. Il titolo nasce dal primo messaggio.",
                              "**Pagina iniziale:** quattro domande d'esempio che fanno vedere guida, meteo e distanza."], 16, spazio=8)
a = p.riquadro(7.0, 1.5, 5.7, 1.3, ["**conversazioni**", "id, titolo, creata, aggiornata, fissata"], 16, TENUE)
b = p.riquadro(7.0, 3.35, 5.7, 1.5, ["**messaggi**", "conversazione, tipo (utente, assistente, errore), testo, fonti, strumenti, citazioni scartate"], 16, TENUE)
p.freccia(a, b, 2, 0, col=ADRIATICO, spesso=2.5)
p.testo(10.0, 2.88, 2.7, .35, "una, molti messaggi", 14, ADRIATICO, True)
p.testo(7.0, 5.1, 5.7, 1.8, ["**Isolamento:** l'agente riceve solo la cronologia della conversazione aperta.",
                             "**Volume Docker:** i dati restano dopo il riavvio.",
                             "**Perché SQLite:** un file, nessun server in più, adatto a un utente alla volta."], 16, punti=True, spazio=6)

# 8 ---------------------------------------------------------------- avvio
p = pagina("Un comando per partire, e un guasto non blocca la pagina", "sito")
p.riquadro(.6, 1.55, 12.1, .75, "docker compose up", 24, NOTTE, BIANCO, grassetto=True)
p.testo(.6, 2.6, 5.7, .4, "Avvio", 20, ADRIATICO, True)
p.tabella(.6, 3.05, [4.2, 1.5], [["Momento", "Tempo"], ["Costruzione delle immagini", "191 s"], ["Primo avvio: sito pronto", "10 s"], ["Primo avvio: ricerca pronta", "94 s"],
                                 ["Riavvio: ricerca pronta", "21 s"]], 16, .5)
p.testo(.6, 5.75, 5.7, 1.1, "L'indice è già nella repository: nessuna codifica all'avvio. Il primo avvio scarica bge-m3 (2,2 GB).", 15, GRIGIO)
p.testo(7.0, 2.6, 5.7, .4, "Guasti provati", 20, ADRIATICO, True)
p.tabella(7.0, 3.05, [2.5, 3.2], [["Se…", "L'utente vede"], ["LM Studio è spento", "«Il modello non risponde», e può riprovare"], ["L'agente è fermo", "«L'assistente non è raggiungibile»"],
                                  ["Si riavvia Docker", "Le conversazioni di prima"]], 16, .625)
p.testo(7.0, 5.75, 5.7, 1.1, "Unico prerequisito oltre a Docker: LM Studio con Qwen3 8B caricato. Tempi misurati su un portatile senza GPU.", 15, GRIGIO)

# 9 ---------------------------------------------------------------- corpus
p = pagina("Da Wikivoyage a 3351 passaggi pronti per la ricerca", "rag")
passi = (("Dump", "Wikivoyage italiano del 1° novembre 2026, salvato in locale"), ("Selezione", "Pagine che dichiarano il FVG o con coordinate nel suo confine"),
         ("Pulizia", "Via il markup wiki; restano orari, prezzi e coordinate"), ("Arricchimento", "Mesi degli eventi, al chiuso o all'aperto, provincia"),
         ("Doppioni", "Stesso nome entro 100 m: un luogo solo"))
prima = None
for i, (a, b) in enumerate(passi):
    r = p.riquadro(.6 + i * 2.47, 1.6, 2.15, 2.15, [f"**{a}**", b], 15, TENUE, margine=.1, spazio=5)
    if prima:
        p.freccia(prima, r)
    prima = r
for i, (n, d) in enumerate((("134", "località, elencate nel README"), ("2099", "schede di luoghi: un luogo, un passaggio"), ("1252", "passaggi di testo libero"))):
    p.testo(.6 + i * 4.1, 4.15, 3.8, .85, n, 48, ADRIATICO, True)
    p.testo(.6 + i * 4.1, 5.0, 3.7, .6, d, 17)
p.testo(.6, 5.95, 12.1, .9, ["L'aeroporto compariva in 59 pagine: senza togliere i doppioni riempiva i primi risultati.",
                             "Ogni passaggio conserva località, sezione e URL: servono per i filtri e per citare la fonte (licenza CC BY-SA)."], 16)

# 10 ---------------------------------------------------------------- passaggi
p = pagina("Un luogo resta intero, il testo libero si taglia a 250 parole", "rag")
p.riquadro(.6, 1.6, 5.85, 2.35, ["**Scheda: un luogo, un passaggio**", "Centro di Trieste › Cosa vedere › Colle San Giusto", "**Cattedrale di San Giusto**",
                               "La basilica cattedrale di San Giusto è il principale edificio religioso cattolico della città…"], 16, TENUE, al=PP_ALIGN.LEFT, spazio=5, margine=.2)
p.riquadro(6.85, 1.6, 5.85, 2.35, ["**Testo libero: al massimo 250 parole**", "Si taglia sul paragrafo, poi sulla frase.", "Le ultime frasi intere si ripetono nel passaggio dopo (fino al 30%).",
                                 "Mai a cavallo di due sezioni."], 16, ORO_TENUE, al=PP_ALIGN.LEFT, spazio=5, margine=.2)
p.testo(.6, 4.3, 12, .4, "Perché 250 parole, circa 425 token", 20, ADRIATICO, True)
p.testo(.6, 4.8, 12.1, 2.1, ["**Precisione:** un passaggio corto parla di una cosa sola, quindi il suo vettore la rappresenta bene.",
                             "**Contesto:** è abbastanza lungo da tenere insieme un discorso, per esempio come arrivare in un paese.",
                             "**Spazio nel modello:** tre passaggi pieni sono circa 1.300 token sugli 8.192 disponibili per istruzioni, cronologia e risposta.",
                             "**Intestazione:** «Località › Sezione» in testa a ogni passaggio dice sempre di quale posto si parla."], 17, punti=True, spazio=7)

# 11 ---------------------------------------------------------------- bge-m3
p = pagina("bge-m3: un solo modello, due modi di cercare", "rag")
q = p.riquadro(.6, 2.45, 2.5, 1.3, ["**Domanda**", "«vino tipico del Carso»"], 16, TENUE)
m = p.riquadro(3.75, 2.45, 2.1, 1.3, ["**bge-m3**", "nel container, su CPU"], 16, NOTTE, BIANCO)
d = p.riquadro(6.6, 1.6, 6.1, 1.3, ["**Vettore denso**, 1024 numeri: il significato", "Avvicina «dove si mangia» a «trattoria»"], 16, TENUE, al=PP_ALIGN.LEFT, margine=.2)
s = p.riquadro(6.6, 3.25, 6.1, 1.3, ["**Pesi sparsi**, uno per parola: i termini esatti", "Non perde i nomi propri: Terrano, Barcolana, Tempietto"], 16, ORO_TENUE, al=PP_ALIGN.LEFT, margine=.2)
p.freccia(q, m)
p.freccia(m, d, dritta=False)
p.freccia(m, s, dritta=False)
p.testo(.6, 4.95, 12, .4, "Perché lo abbiamo scelto", 20, ADRIATICO, True)
p.testo(.6, 5.42, 12.1, 1.5, ["**Multilingue:** lavora bene in italiano e accetta anche domande in altre lingue.",
                              "**Ricerca ibrida senza un secondo modello:** significato e parole esatte escono dallo stesso calcolo.",
                              "**Legge fino a 8.192 token:** nessun nostro passaggio viene troncato. In locale, senza chiavi né costi."], 17, punti=True, spazio=6)

# 12 ---------------------------------------------------------------- ricerca
p = pagina("cerca_luoghi capisce la domanda, poi cerca, poi decide", "rag")
passi = (("1. Capire", ["Corregge i refusi", "Trova località, sezione, mese", "Riconosce i luoghi fuori regione"]),
         ("2. Filtrare", ["Qdrant: località e quartieri, sezione, raggio, mese, al chiuso"]),
         ("3. Punteggio", ["Significato", "+ 0,3 × parole esatte", "+ 0,2 × parole rare"]),
         ("4. Decidere", ["Sotto 0,48: «nessun risultato»", "1 passaggio se la domanda è precisa, 3 se c'è da scegliere"]))
prima = None
for i, (a, b) in enumerate(passi):
    r = p.riquadro(.6 + i * 3.1, 1.6, 2.75, 2.5, [f"**{a}**"] + b, 16, TENUE if i < 3 else ORO_TENUE, spazio=6)
    if prima:
        p.freccia(prima, r)
    prima = r
p.testo(.6, 4.45, 12, .4, "Le scelte dietro", 20, ADRIATICO, True)
p.testo(.6, 4.92, 12.1, 1.95, ["**Ricerca esatta, non approssimata:** con 3351 passaggi confrontarli tutti costa poco e non si perde niente.",
                               "**Somma pesata:** lo stesso numero ordina i risultati e decide quando dire «non c'è».",
                               "**Soglia:** un passaggio fuori tema è un invito a inventare, quindi meglio non passarlo all'agente.",
                               "**Tempo:** 0,33 s di mediana per una ricerca, 0,55 s nel 95% dei casi."], 17, punti=True, spazio=6)

# 13 ---------------------------------------------------------------- domande scritte male
p = pagina("Regge gli errori di battitura e riconosce i luoghi sbagliati", "rag")
p.tabella(.6, 1.6, [4.6, 4.2, 3.3], [
    ["Domanda", "Che cosa trova", "Che cosa serve"],
    ["trattorria con porzzioni giganti a gorizzia", "Trattoria da Gianni, Gorizia", "Correzione dei refusi"],
    ["quado si fa la barcollana", "Barcolana, Trieste", "Correzione dei refusi"],
    ["Trst, cividal", "Trieste, Cividale del Friuli", "Nomi locali e incompleti"],
    ["cosa vedere a Cormons", "Passaggi che lo nominano, con un avviso", "Comune senza una sua pagina"],
    ["musei a Ronchi in Veneto", "«Non è nella guida»", "Omonimo fuori regione"],
    ["c'è una escape room a Pordenone?", "«Nessun passaggio pertinente»", "Soglia sul punteggio"]], 16, .56)
p.testo(.6, 5.75, 12.1, 1.1, ["**Il rischio opposto:** correggere troppo. «Arta in Grecia» non deve diventare Arta Terme.",
                              "Una correzione si applica solo se il candidato è uno solo; nel dubbio risponde «Forse: …»."], 17)

# 14 ---------------------------------------------------------------- risultati della ricerca
p = pagina("Il passaggio giusto arriva più spesso al primo posto", "rag")
dati = CategoryChartData(number_format="0%")
dati.categories = ["Set ufficiale, con i filtri", "Domande con refusi", "Luogo nel testo, con refusi", "Conversazioni"]
dati.add_series("Solo significato (vettore denso)", (.419, .800, .738, .929))
dati.add_series("Ricerca completa", (.628, .871, .905, .964))
g = p.s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(.6), Inches(1.85), Inches(7.9), Inches(4.9), dati).chart
g.has_legend, g.legend.position, g.legend.include_in_layout = True, XL_LEGEND_POSITION.TOP, False
g.legend.font.size = Pt(14)
g.value_axis.visible, g.value_axis.has_major_gridlines = False, False
g.value_axis.maximum_scale, g.value_axis.minimum_scale = 1, 0
g.category_axis.tick_labels.font.size = Pt(13)
g.category_axis.format.line.color.rgb = colore(BORDO)
pl = g.plots[0]
pl.gap_width, pl.overlap, pl.has_data_labels = 60, -5, True
pl.data_labels.font.size, pl.data_labels.number_format, pl.data_labels.number_format_is_linked = Pt(14), "0%", False
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
for serie, c in zip(pl.series, ("A9BDD6", ADRIATICO)):
    serie.format.fill.solid()
    serie.format.fill.fore_color.rgb = colore(c)
p.testo(.6, 1.42, 7.9, .4, "Domande con il passaggio atteso al primo posto", 16, GRIGIO)
p.testo(9.0, 1.5, 3.7, .75, "14 su 16", 40, ADRIATICO, True)
p.testo(9.0, 2.25, 3.7, .9, "domande senza risposta riconosciute; con il solo significato erano 4", 16)
p.testo(9.0, 3.5, 3.7, .4, "Come leggere i numeri", 18, ADRIATICO, True)
p.testo(9.0, 3.95, 3.7, 2.8, ["Il set ufficiale ha 68 domande ed è il più difficile: molte chiedono più cose insieme.",
                              "Lì abbiamo tarato pesi e soglia, quindi non è una verifica indipendente.",
                              "Gli altri gruppi servono a controllare che le regole valgano anche altrove."], 15, spazio=8)

# 15 ---------------------------------------------------------------- strumenti
p = pagina("Tre strumenti su un server MCP, con un solo formato di errore", "agente")
p.tabella(.6, 1.55, [1.8, 3.0, 4.0, 3.3], [
    ["Strumento", "Che cosa riceve", "Che cosa restituisce", "Errori gestiti"],
    ["cerca_luoghi", "Domanda; facoltativi località, sezione, al coperto, numero di risultati", "Passaggi della guida con id, località, sezione, URL e punteggio", "Località non coperta, nessun risultato, indice in preparazione"],
    ["meteo", "Località e data, anche «sabato» o «domani»", "Minima e massima, probabilità di pioggia, descrizione", "Località non trovata, data non valida, servizio non disponibile"],
    ["distanza", "Due località", "Chilometri in linea d'aria, dichiarati come tali", "Località non trovata, servizio non disponibile"]], 15, .86)
p.testo(.6, 5.2, 12, .4, "I calcoli li fa il codice, non il modello", 20, ADRIATICO, True)
p.testo(.6, 5.65, 12.1, 1.3, ["**Date:** il modello passa la parola «sabato»; lo strumento la trasforma in una data, con il fuso di Roma.",
                              "**Distanze:** formula dell'emisenoverso sulle coordinate; per esempio Udine–Trieste 62,6 km.",
                              "**Errori:** tornano al modello come dati, così può riprovare o dirlo all'utente."], 16, punti=True, spazio=5)

# 16 ---------------------------------------------------------------- contratti
p = pagina("Due contratti ci hanno permesso di lavorare in parallelo", "agente")
for i, (n, r, c) in enumerate((("Simone", "Applicazione", "Sito, conversazioni salvate, Docker Compose"),
                               ("Giacomo", "Agente e strumenti", "Ciclo dell'agente, server MCP, meteo, distanza"),
                               ("Elia", "Documenti e retrieval", "Corpus, indice, strumento cerca_luoghi"))):
    b = p.riquadro(.6 + i * 4.6, 1.6, 2.9, 1.75, [f"**{n}**", r, c], 16, TENUE)
    if i:
        p.freccia(prima, b, doppia=True, col=ADRIATICO, spesso=2.5)
    prima = b
p.testo(3.55, 1.8, 1.6, .5, "Contratto 2", 14, ADRIATICO, True, al=PP_ALIGN.CENTER)
p.testo(8.15, 1.8, 1.6, .5, "Contratto 1", 14, ADRIATICO, True, al=PP_ALIGN.CENTER)
p.tabella(.6, 3.75, [2.3, 5.0, 4.8], [
    ["", "Contratto 1: cerca_luoghi → agente", "Contratto 2: sito ↔ agente"],
    ["Contenuto", "Passaggi con id, testo, località, sezione, URL, punteggio", "Messaggio e cronologia; risposta, fonti, strumenti, errore"],
    ["Errori", "Un formato unico per tutti e tre gli strumenti", "Sempre una risposta leggibile, anche a modello spento"],
    ["Come si rispetta", "Modelli Pydantic condivisi ed esempi JSON nei test", "Un agente finto, per sviluppare il sito senza il modello"]], 15, .62)

# 17 ---------------------------------------------------------------- ciclo
p = pagina("L'agente alterna modello e strumenti, al massimo sei volte", "agente")
a = p.riquadro(.6, 1.75, 1.9, 1.35, ["**Domanda**", "e cronologia"], 16, TENUE)
f = p.riquadro(2.95, 1.75, 1.95, 1.35, ["**È in tema?**", "Se no, rifiuto"], 16, ORO_TENUE)
m = p.riquadro(5.35, 1.75, 2.1, 1.35, ["**Qwen3 8B**", "decide la mossa"], 16, NOTTE, BIANCO)
c = p.riquadro(7.95, 1.75, 2.15, 1.35, ["**Controlli**", "nel codice"], 16, ORO_TENUE)
r = p.riquadro(10.6, 1.75, 2.1, 1.35, ["**Risposta**", "con le fonti"], 16, TENUE)
st = p.riquadro(5.35, 3.85, 2.1, 1.1, ["**Strumenti MCP**"], 16, TENUE)
for x, y in ((a, f), (f, m), (m, c), (c, r)):
    p.freccia(x, y)
p.freccia(m, st, 2, 0, doppia=True, col=ADRIATICO, spesso=2.5)
p.testo(7.65, 3.25, 3.6, .5, "fino a 6 giri per domanda", 15, ADRIATICO, True)
p.testo(.6, 3.85, 4.3, 2.9, ["**Due soli modi di fermarsi**", "Il modello risponde senza chiedere strumenti.",
                            "Oppure finiscono i sei giri: una risposta fissa invita a dividere la domanda."], 18, spazio=9)
p.testo(8.0, 3.85, 4.7, 2.9, ["**Scritto a mano, un solo ciclo for**", "Niente framework: ogni passaggio si legge e si può spiegare.",
                             "L'agente non ha memoria: riceve gli ultimi 20 messaggi della sola conversazione aperta."], 18, spazio=9)

# 18 ---------------------------------------------------------------- passo per passo
p = pagina("Una domanda passo per passo: tre chiamate, poi la risposta", "agente")
p.riquadro(.6, 1.5, 12.1, .65, "«sabato vado a Trieste: cosa faccio se piove? e quanto dista Muggia?»", 18, ADRIATICO, BIANCO)
p.tabella(.6, 2.4, [.6, 2.0, 4.9, 4.6], [
    ["", "Chi", "Che cosa fa", "Risultato"],
    ["1", "Strumento meteo", "località Trieste, data «sabato»", "12,6–15,1 °C, pioggia al 92%"],
    ["2", "cerca_luoghi", "«Cosa fare a Trieste se piove», solo al chiuso", "Cattedrale di San Giusto, Palazzo del Municipio"],
    ["3", "Strumento distanza", "da Trieste a Muggia", "5,1 km in linea d'aria"],
    ["4", "Modello", "scrive la bozza e cita i passaggi con un'etichetta", "… Cattedrale di San Giusto [F1] …"],
    ["5", "Codice", "verifica etichette, distanze e orari, poi rinumera", "… Cattedrale di San Giusto [1] … e le fonti"]], 16, .56)
p.testo(.6, 6.0, 12.1, .9, "Il modello sceglie strumenti e argomenti; i dati arrivano dagli strumenti. Nel sito tutto questo si rivede in «Strumenti utilizzati».", 17)

# 19 ---------------------------------------------------------------- controlli
p = pagina("Il modello propone, il codice verifica prima di mostrare", "agente")
p.tabella(.6, 1.55, [4.3, 4.9, 2.9], [
    ["Se il modello…", "…il codice", "Confronta con"],
    ["cita una fonte", "tiene solo le citazioni vere e le rinumera", "Passaggi del turno"],
    ["scrive una distanza", "toglie quelle che nessuno ha calcolato", "Strumento distanza, passaggi"],
    ["scrive orari, indirizzi o «gratuito»", "corregge o toglie ciò che la guida non dice", "Testo dei passaggi"],
    ["propone luoghi senza aver cercato", "butta la bozza e fa partire la ricerca", "Strumenti chiamati"],
    ["parla di un luogo fuori guida", "dà una risposta fissa, senza invenzioni", "Esito di cerca_luoghi"]], 16, .58)
p.testo(.6, 5.3, 12, .4, "Perché non basta scriverlo nelle istruzioni", 20, ADRIATICO, True)
p.testo(.6, 5.75, 12.1, 1.2, ["Un modello da 8 miliardi di parametri segue le regole quasi sempre, ma non sempre: un controllo nel codice vale ogni volta.",
                              "Se trova un problema grave, il codice chiede al modello **una** riscrittura e tiene la versione con meno errori."], 17)

# 20-23: casi di prova, verifiche, limiti, chiusura (numeri dalle batterie)
from finale import aggiungi  # noqa: E402

aggiungi(pagina)

assert len(prs.slides) == len(TESTI), (len(prs.slides), len(TESTI))
prs.save(QUI / "presentazione_assistente_FVG.pptx")
print(len(prs.slides), "slide")

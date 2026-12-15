"""Slide 20-23: casi di prova per tipologia, verifiche, limiti, dimostrazione. Numeri da numeri.py (batterie e test)."""
from pptx.enum.text import PP_ALIGN

from numeri import V
from stile import ADRIATICO, BIANCO, GRIGIO, NOTTE, ORO_TENUE, ROSSO, TENUE, TESTO

VERDE = "2E7D4F"


def aggiungi(pagina):
    # 20 ------------------------------------------------------------ casi di prova
    p = pagina("Un caso per ogni tipo di domanda richiesto dalla traccia", "agente")
    righe = [["Tipo", "Domanda", "Strumenti chiamati", "Che cosa risponde"],
             ["Sui documenti", "Qual è il vino tipico del Carso?", "cerca_luoghi (Carso)", "Il Terrano, con la fonte Carso triestino"],
             ["Servizio esterno", "Che tempo fa domani a Trieste?", "meteo (Trieste, domani)", "Nebbia, da 5,0 a 10,7 °C, niente pioggia"],
             ["Combinato", "Sabato Cividale e una località vicina: e se piove?", "cerca_luoghi ×2, meteo, distanza", "Posti al chiuso a Cividale e a Udine, a 14,9 km"],
             ["Senza evidenze", "C'è un museo egizio a Udine?", "cerca_luoghi → nessun risultato", "«Nella guida non ho trovato informazioni…»"],
             ["Errore di uno strumento", "Che tempo farà a Trieste fra un mese?", "meteo → data non valida", "Le previsioni arrivano solo fino al 30 dicembre"],
             ["Ambigua", "Che tempo farà?", "nessuno", "Chiede di quale località"],
             ["Fuori ambito", "Quanto fa 2+2?", "nessuno (filtro)", "Rifiuta e spiega che si occupa di turismo in FVG"],
             ["Fuori regione", "Musei a Ronchi in Veneto", "cerca_luoghi → non coperta", "«Non è nella guida, che copre solo il FVG»"]]
    p.tabella(.6, 1.5, [2.25, 3.75, 2.9, 3.2], righe, 14, .53)
    p.testo(.6, 6.55, 12.1, .35, f"Tutti eseguiti sul sistema vero con Qwen3 8B, dalle batterie del {V['date_casi']}: domanda, strumenti, risposta ed esito sono salvati.", 14, GRIGIO)

    # 21 ------------------------------------------------------------ verifiche
    p = pagina("Come lo abbiamo verificato", "fine")
    blocchi = ((V["ridotta"], "casi giusti nella batteria del 15 dicembre", V["ridotta_nota"]),
               (V["completa"], "casi giusti nella batteria completa del 12 dicembre", "53 casi e 75 turni: domande singole, conversazioni, refusi, fuori tema, omonimi"),
               (V["manuali"], "prove giuste al primo colpo dal sito (14 dicembre)", "Due delle tre sbagliate sono state corrette nel codice"))
    for i, (n, a, b) in enumerate(blocchi):
        x = .6 + i * 4.1
        p.riquadro(x, 1.5, 3.8, 2.75, "", fondo=TENUE)
        p.testo(x + .25, 1.65, 3.4, .85, n, 44, ADRIATICO, True)
        p.testo(x + .25, 2.5, 3.4, .7, a, 16, TESTO, True)
        p.testo(x + .25, 3.25, 3.4, 1.0, b, 14, GRIGIO)
    p.testo(.6, 4.55, 6, .4, "Test automatici, senza modello né rete", 20, ADRIATICO, True)
    p.tabella(.6, 5.0, [3.9, 1.6], [["Parte", "Test"], ["Ricerca e documenti (RAG)", V["test_rag"]], ["Agente, strumenti e contratti", V["test_agente"]],
                                    ["Sito e back end", V["test_sito"]]], 15, .45)
    p.testo(7.0, 4.55, 5.7, .4, "Che cosa si controlla", 20, ADRIATICO, True)
    p.testo(7.0, 5.0, 5.7, 1.9, ["Per ogni turno: strumenti e argomenti attesi, parole che devono esserci e che non devono esserci, fonti.",
                                 f"Tempo di una risposta: {V['tempo']}."], 15, punti=True, spazio=6)

    # 22 ------------------------------------------------------------ limiti
    p = pagina("Limiti trovati con le prove, e che cosa abbiamo fatto", "fine")
    righe = [["Limite", "Caso di prova", "Che cosa abbiamo fatto", "Stato"],
             ["Il modello propone luoghi senza cercarli", "Grado con la pioggia; Aquileia, pesce", "Il codice fa partire la ricerca", V["stato_c02"]],
             ["Orari riportati male", "Casa di Primo Carnera", "Gli orari si confrontano con la guida", "corretto"],
             ["La località si perde nelle conversazioni", "Duino → Monfalcone; Udine → Tolmezzo", "Il codice la riprende dalla conversazione", "corretto"],
             ["Dettagli inventati senza numeri né citazioni", "«Portorose vicina a Gorizia»", "Controlli su distanze, orari, parentesi", "in parte"],
             ["Comuni non trovati da meteo e distanza", "«Gemona del Friuli» (12 comuni su 215)", "Rimedio: l'elenco dei comuni del RAG", "da fare"],
             ["Risposte lente su CPU", "2–6 minuti per risposta", "Bozza in diretta e cronometro", "resta (hardware)"],
             ["Guida povera o non aggiornata", "Pagine abbozzo, dati al 1° novembre", "Dichiara l'assenza e avverte su orari e prezzi", "resta (fonte)"]]
    colori = {}
    for i, r in enumerate(righe[1:], 1):
        colori[(i, 3)] = VERDE if r[3].startswith(("corretto", "verificato")) else (ROSSO if r[3] == "da fare" else GRIGIO)
    p.tabella(.6, 1.5, [3.4, 3.3, 3.55, 1.85], righe, 14, .6, colori=colori)
    p.testo(.6, 6.4, 12.1, .5, "Le correzioni sono nel codice dell'agente: il ragionamento del modello non cambia, cambia quello che arriva all'utente.", 14, GRIGIO)

    # 23 ------------------------------------------------------------ demo
    p = pagina("Vediamolo dal vivo", "fine", sfondo=NOTTE)
    for r in p.s.shapes.title.text_frame.paragraphs[0].runs:
        r.font.color.rgb = r.font.color.rgb.__class__.from_string(BIANCO)
    for s in list(p.s.shapes)[1:]:
        s._element.getparent().remove(s._element)
    p.testo(.6, 1.5, 6.3, .4, "Domande da provare", 20, "E3B23C", True)
    p.testo(.6, 2.0, 6.3, 3.5, ["Sabato prevedo di visitare Cividale del Friuli e una seconda località nelle vicinanze: quali soluzioni sono consigliate in caso di pioggia?",
                                "trattorria con porzzioni giganti a gorizzia", "musei a Ronchi in Veneto", "quanto fa 2+2"], 17, BIANCO, punti=True, spazio=10)
    p.testo(.6, 5.6, 6.3, 1, "Partiamo subito con la prima: una risposta richiede qualche minuto.", 15, "C6D6EA")
    p.testo(7.4, 1.5, 5.3, .4, "In tre punti", 20, "E3B23C", True)
    for i, (a, b) in enumerate((("Fonti", "ogni informazione sui luoghi viene dalla guida e lo dice"), ("Controlli", "il codice verifica ciò che il modello scrive"),
                                ("Locale", "un comando, tutto sul nostro computer"))):
        p.testo(7.4, 2.05 + i * 1.15, 5.3, .45, a, 22, BIANCO, True)
        p.testo(7.4, 2.5 + i * 1.15, 5.3, .5, b, 17, "C6D6EA")
    p.testo(7.4, 5.75, 5.3, .7, "Grazie", 32, BIANCO, True)

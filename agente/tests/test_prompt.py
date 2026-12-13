from datetime import date

from agente_fvg.prompt import prompt_di_sistema


def test_prompt_data():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "2026-12-05" in p
    assert "sabato" in p


def test_prompt_regole():
    p = prompt_di_sistema(date(2026, 12, 5))
    for atteso in ["[F1]", "linea d'aria", "cerca_luoghi", "meteo",
                   "localita_non_coperta", "possono non essere aggiornati"]:
        assert atteso in p


def test_prompt_solo_dai_passaggi():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "solo dai passaggi" in p
    assert "conoscenze proprie" in p


def test_prompt_distanza_vicine_e_divieto_di_stimare():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "vicin" in p and "`distanza`" in p
    assert "mai distanze" in p


def test_prompt_richiesta_con_giorno_e_visita():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "giorno e una visita" in p
    assert "senza filtro di località" in p
    # distanza solo se c'è una seconda località; meteo con la parola dell'utente
    assert "se c'è una seconda località" in p
    assert "(con la parola dell'utente)" in p


def test_prompt_distanza_in_linea_daria():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "La distanza è in linea d'aria" in p
    # Il percorso su strada è più lungo: il modello deve dirlo (un tester l'aveva scambiata per stradale).
    assert "su strada il percorso è più lungo" in p


def test_prompt_numeri_del_meteo_invariati():
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "minima e massima del giorno" in p
    assert "temperatura attuale" in p
    assert "non arrotondare" in p


def test_prompt_vicino_solo_con_distanza():
    # Quarta valutazione: T3 e T5 dicevano «vicino» senza aver chiamato `distanza`.
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "Non definire mai «vicino»" in p
    assert "senza il risultato di `distanza`" in p


def test_prompt_sequenza_di_passi_per_giorno_e_visita():
    p = prompt_di_sistema(date(2026, 12, 5))
    passi = ["1) `cerca_luoghi`", "2) ", "3) `distanza`", "4) `meteo`"]
    posizioni = [p.index(passo) for passo in passi]
    assert posizioni == sorted(posizioni)


def test_prompt_fuori_tema_a_ogni_turno():
    # Test manuali 2026-12-10, F6: a metà di una conversazione lunga sul turismo il modello ha risposto sui mondiali del 2006.
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "anche a metà conversazione" in p
    assert "anche se conosci la risposta" in p


def test_prompt_localita_non_coperta_solo_dopo_cerca_luoghi():
    # Test manuali 2026-12-10, F4: «Ronchi in Piemonte» dichiarata non coperta senza chiamare strumenti e con un comune inventato.
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "Prima di dire che una località non è coperta chiama sempre `cerca_luoghi`" in p


def test_prompt_niente_luoghi_o_servizi_fuori_dai_risultati():
    # Test manuali 2026-12-10: F5 suggeriva San Vito di Cadore (Veneto), F2 un'«ATM Friuli Venezia Giulia», F4 «Ronchi di Caluso».
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "Non nominare località, luoghi, aziende o siti web che non compaiono nei risultati degli strumenti" in p


def test_prompt_riprova_e_nota():
    # F5: il messaggio di localita_non_coperta può invitare a ripetere la ricerca; il risultato può avere una `nota` da riferire.
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "se il messaggio invita a ripetere la ricerca, fallo" in p
    assert "`nota`" in p


def test_prompt_localita_con_regione_o_stato():
    # Batteria 2026-12-10 (t02): per «a Ronchi in Piemonte» il modello passava localita="Ronchi" e il RAG trovava Ronchi dei
    # Legionari; con «Ronchi in Piemonte» nel filtro il RAG risponde che è fuori dal FVG.
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "con la regione o lo Stato se l'utente li ha nominati" in p


def test_prompt_seguito_senza_localita():
    # 2026-12-11 (c03): dopo «e a Venzone?», «c'è qualche festa in autunno?» arrivava a `cerca_luoghi` senza `localita`.
    p = prompt_di_sistema(date(2026, 12, 5))
    assert "Se il messaggio continua la conversazione su una località senza nominarla" in p

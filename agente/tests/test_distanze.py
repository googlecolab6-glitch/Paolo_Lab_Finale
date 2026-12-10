"""Verifica delle distanze: i km nella risposta devono venire dallo strumento `distanza` del turno."""
from agente_fvg.distanze import MARCATORE_DISTANZA, NOTA_DISTANZA_RIMOSSA, verifica_distanze


def test_distanza_calcolata_resta():
    testo = "Udine è a 14,9 km da Cividale."
    assert verifica_distanze(testo, [14.9]) == testo


def test_distanza_arrotondata_dal_modello_resta():
    # Il modello scrive spesso «circa 15 km» per un risultato di 14,9: è la stessa distanza.
    testo = "Udine è a circa 15 km da Cividale."
    assert verifica_distanze(testo, [14.9]) == testo


def test_punto_decimale_e_senza_spazio():
    assert verifica_distanze("a 14.9km", [14.9]) == "a 14.9km"


def test_distanza_inventata_rimossa_con_nota():
    # Caso reale della quinta valutazione (T5): nessuna chiamata a `distanza`.
    r = verifica_distanze("Cividale del Friuli (distanza: 18 km da Codroipo)", [])
    assert r == f"Cividale del Friuli (distanza: {MARCATORE_DISTANZA} da Codroipo)\n\n{NOTA_DISTANZA_RIMOSSA}"


def test_circa_tolto_insieme_al_numero():
    r = verifica_distanze("Udine (a circa 40 km)", [])
    assert r.startswith(f"Udine (a {MARCATORE_DISTANZA})")


def test_distanza_diversa_da_quella_calcolata_rimossa():
    r = verifica_distanze("Udine è a 20 km.", [14.9])
    assert "20 km" not in r and NOTA_DISTANZA_RIMOSSA in r


def test_intervallo_rimosso_se_un_estremo_non_torna():
    r = verifica_distanze("a 15-20 km", [14.9])
    assert r.startswith(f"a {MARCATORE_DISTANZA}")


def test_chilometri_per_esteso():
    r = verifica_distanze("a 35 chilometri", [])
    assert "35" not in r and NOTA_DISTANZA_RIMOSSA in r


def test_piu_distanze_inventate_una_sola_nota():
    r = verifica_distanze("Cividale 18 km, Udine 35 km.", [])
    assert r.count(NOTA_DISTANZA_RIMOSSA) == 1
    assert r.count(MARCATORE_DISTANZA) == 2


def test_testo_senza_distanze_invariato():
    testo = "Domani, 2026-12-02, tra 1,3 °C e 8,8 °C [1]."
    assert verifica_distanze(testo, []) == testo


def test_km_nel_testo_di_un_passaggio():
    from agente_fvg.distanze import km_nel_testo

    assert km_nel_testo("Il castello è a 5 km dal centro, il lago a circa 12,5 chilometri.") == [5.0, 12.5]
    assert km_nel_testo("Sentiero di 3-4 km.") == [3.0, 4.0]
    assert km_nel_testo("Nessuna distanza qui.") == []


def test_non_sono_distanze_strade_e_velocita():
    # Prove avversarie: numero attaccato a lettere (strada statale) e velocità in km/h.
    for testo in ["Strada SS13 km 120.", "Vento a 30 km/h.", "Area di 3 kmq."]:
        assert verifica_distanze(testo, []) == testo


def test_numero_di_strada_staccato_da_km():
    # Revisione: «SS 13 km 5» è un punto chilometrico, non una distanza di 13 km.
    for testo in ["Uscita SS 13 km 5.", "Lungo la strada statale 52 km 30."]:
        assert verifica_distanze(testo, []) == testo
    from agente_fvg.distanze import km_nel_testo
    assert km_nel_testo("SS 13 km 120") == []


def test_velocita_per_esteso_e_singolare():
    assert verifica_distanze("Raffiche fino a 40 km orari.", []) == "Raffiche fino a 40 km orari."
    assert verifica_distanze("Vento a 30 km / h.", []) == "Vento a 30 km / h."
    assert MARCATORE_DISTANZA in verifica_distanze("a 1 chilometro", [])


def test_distanze_non_verificate_elenca_quelle_da_togliere():
    from agente_fvg.distanze import distanze_non_verificate
    assert distanze_non_verificate("Udine a 12 km, Trieste a circa 30 km, la SS 13 km 5.", [12.0]) == ["circa 30 km"]
    assert distanze_non_verificate("Nessuna distanza.", []) == []

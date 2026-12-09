import copy

import pytest
from contratti_fvg.esempi import carica_esempio

from agente_fvg.citazioni import NOTA_CITAZIONE_RIMOSSA, RegistroFonti


def _passaggi():
    return carica_esempio("cerca_luoghi_ok")["risultati"]


def _risultato(passaggi):
    return {"risultati": copy.deepcopy(passaggi)}


def test_etichette_progressive():
    p = _passaggi()
    r1, r2 = _risultato(p[:2]), _risultato(p[2:5])
    originale = copy.deepcopy(r1)
    registro = RegistroFonti()
    e1 = registro.etichetta_risultato(r1)
    e2 = registro.etichetta_risultato(r2)
    etichette = [x["etichetta"] for x in e1["risultati"] + e2["risultati"]]
    assert etichette == ["F1", "F2", "F3", "F4", "F5"]
    assert r1 == originale  # l'originale non è modificato
    assert all("etichetta" not in x for x in r1["risultati"])


def test_stesso_id_stessa_etichetta():
    p = _passaggi()
    registro = RegistroFonti()
    a = registro.etichetta_risultato(_risultato(p[:1]))
    b = registro.etichetta_risultato(_risultato(p[:1]))
    c = registro.etichetta_risultato(_risultato(p[1:2]))
    assert a["risultati"][0]["etichetta"] == b["risultati"][0]["etichetta"] == "F1"
    assert c["risultati"][0]["etichetta"] == "F2"  # il contatore non era avanzato


def test_errore_non_etichettato():
    errore = {"errore": "nessun_risultato", "messaggio": "y", "suggerimenti": []}
    assert RegistroFonti().etichetta_risultato(errore) == errore


def test_verifica_semplice():
    p = _passaggi()
    registro = RegistroFonti()
    registro.etichetta_risultato(_risultato(p[:3]))
    testo, fonti, scartate = registro.verifica("Visita il Tempietto [F2].")
    assert testo == "Visita il Tempietto [1]."
    assert scartate == []
    assert len(fonti) == 1
    f = fonti[0]
    # `documento` è il titolo della pagina Wikivoyage, cioè la località del passaggio.
    assert (f.numero, f.id, f.documento, f.sezione, f.url) == (
        1, p[1]["id"], p[1]["localita"], p[1]["sezione"], p[1]["url"])


def test_marcatori_multipli():
    p = _passaggi()
    registro = RegistroFonti()
    registro.etichetta_risultato(_risultato(p[:3]))
    testo, fonti, _ = registro.verifica("A [F3, F1]. B [F1][F3]. C [F1,F3]")
    assert [(f.numero, f.id) for f in fonti] == [(1, p[2]["id"]), (2, p[0]["id"])]
    assert testo == "A [1, 2]. B [2][1]. C [2, 1]"


def test_etichetta_inventata():
    p = _passaggi()
    registro = RegistroFonti()
    registro.etichetta_risultato(_risultato(p[:1]))
    testo, fonti, scartate = registro.verifica("X [F9]. Y [F1, F9].")
    assert testo == "X. Y [1]." + "\n\n" + NOTA_CITAZIONE_RIMOSSA
    assert testo.count(NOTA_CITAZIONE_RIMOSSA) == 1
    assert len(fonti) == 1
    # Come le ha scritte il modello, una volta sola: un'etichetta inventata non ha un id.
    assert scartate == ["F9"]


def _registro_con(n):
    registro = RegistroFonti()
    registro.etichetta_risultato(_risultato(_passaggi()[:n]))
    return registro


def test_marcatore_inventato_con_altra_lettera():
    testo, fonti, scartate = _registro_con(1).verifica("Piove [M1].")
    assert testo == "Piove.\n\n" + NOTA_CITAZIONE_RIMOSSA
    assert fonti == [] and scartate == ["M1"]


def test_marcatore_solo_numero():
    testo, _, scartate = _registro_con(1).verifica("Vedi [1].")
    assert testo == "Vedi.\n\n" + NOTA_CITAZIONE_RIMOSSA
    assert scartate == ["1"]


def test_etichetta_minuscola_vale_come_maiuscola():
    p = _passaggi()
    testo, fonti, _ = _registro_con(1).verifica("A [f1]")
    assert testo == "A [1]"
    assert [f.id for f in fonti] == [p[0]["id"]]


def test_etichette_separate_da_spazio():
    testo, fonti, _ = _registro_con(2).verifica("A [F1 F2]")
    assert testo == "A [1, 2]"
    assert len(fonti) == 2


def test_gruppo_misto_valido_e_inventato():
    testo, fonti, scartate = _registro_con(1).verifica("A [F1, M2].")
    assert testo == "A [1]." + "\n\n" + NOTA_CITAZIONE_RIMOSSA
    assert len(fonti) == 1 and scartate == ["M2"]


def test_nota_una_sola_volta_con_piu_marcatori_inventati():
    testo, _, scartate = _registro_con(1).verifica("A [M1]. B [2].")
    assert testo.count(NOTA_CITAZIONE_RIMOSSA) == 1
    assert scartate == ["M1", "2"]


def test_gruppo_rimosso_non_mangia_l_a_capo():
    testo, _, _ = _registro_con(1).verifica("riga\n[F9]")
    assert testo == "riga\n\n\n" + NOTA_CITAZIONE_RIMOSSA


def test_numeri_prodotti_dalla_rinumerazione_non_sono_riesaminati():
    # [F2] diventa [1]; il [1] appena scritto non deve essere preso per un marcatore inventato.
    testo, fonti, scartate = _registro_con(2).verifica("A [F2].")
    assert testo == "A [1]."
    assert len(fonti) == 1 and scartate == []


@pytest.mark.parametrize("testo", ["[2026-12-05]", "[nota]", "[Udine](https://x)",
                                   "[1](https://x)", "Il [12-14] marzo"])
def test_testo_non_marcatore_resta_invariato(testo):
    risultato, fonti, scartate = _registro_con(1).verifica(testo)
    assert risultato == testo  # nessuna nota
    assert fonti == [] and scartate == []


def test_etichetta_senza_parentesi_vale_come_citazione():
    # Caso reale (valutazione «discordanti» del 2026-12-06): Qwen3 ha scritto **F1** invece di [F1].
    p = _passaggi()
    testo, fonti, scartate = _registro_con(2).verifica("- **F1**: chiuso il lunedì.\n- **F2**: aperto.")
    assert testo == "- **[1]**: chiuso il lunedì.\n- **[2]**: aperto."
    assert [f.id for f in fonti] == [p[0]["id"], p[1]["id"]]
    assert scartate == []


def test_numerazione_segue_l_ordine_anche_con_etichette_miste():
    p = _passaggi()
    testo, fonti, _ = _registro_con(2).verifica("A F2. B [F1]. C F2, F1.")
    assert testo == "A [1]. B [2]. C [1], [2]."
    assert [f.id for f in fonti] == [p[1]["id"], p[0]["id"]]


def test_etichetta_senza_parentesi_inventata_rimossa():
    testo, fonti, scartate = _registro_con(1).verifica("Secondo F9 è aperto.")
    assert testo == "Secondo è aperto.\n\n" + NOTA_CITAZIONE_RIMOSSA
    assert fonti == [] and scartate == ["F9"]


@pytest.mark.parametrize("testo", ["la f1 di casa", "codice AF1", "F1x", "SS13 e A23", "F12345"])
def test_testo_simile_a_etichetta_nuda_resta_invariato(testo):
    # Solo «F» maiuscola + 1-3 cifre, come parola a sé: niente minuscole né pezzi di altre parole.
    risultato, fonti, scartate = _registro_con(1).verifica(testo)
    assert risultato == testo
    assert fonti == [] and scartate == []


def test_senza_citazioni():
    registro = RegistroFonti()
    testo, fonti, scartate = registro.verifica("Nessuna fonte qui.")
    assert testo == "Nessuna fonte qui."
    assert fonti == [] and scartate == []


def test_etichettatura_conserva_i_campi_in_piu_del_rag():
    # localita_intesa (spec §15.5 del ruolo 2) deve arrivare al modello insieme alle etichette.
    risultato = carica_esempio("cerca_luoghi_ok") | {"localita_intesa": "Cividale del Friuli"}
    etichettato = RegistroFonti().etichetta_risultato(risultato)
    assert etichettato["localita_intesa"] == "Cividale del Friuli"
    assert etichettato["risultati"][0]["etichetta"] == "F1"

import copy

from contratti import carica_esempio

from agente_fvg.citazioni import NOTA_CITAZIONE_RIMOSSA, RegistroFonti


def _passaggi():
    return carica_esempio("cerca_luoghi_ok")["risultati"]


def _risultato(passaggi):
    return {"ok": True, "risultati": copy.deepcopy(passaggi)}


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
    errore = {"ok": False, "errore": {"codice": "x", "messaggio": "y"}}
    assert RegistroFonti().etichetta_risultato(errore) == errore


def test_verifica_semplice():
    p = _passaggi()
    registro = RegistroFonti()
    registro.etichetta_risultato(_risultato(p[:3]))
    testo, fonti = registro.verifica("Visita il Tempietto [F2].")
    assert testo == "Visita il Tempietto [1]."
    assert len(fonti) == 1
    f = fonti[0]
    assert (f.id, f.localita, f.sezione, f.url) == (
        p[1]["id"], p[1]["localita"], p[1]["sezione"], p[1]["url"])


def test_marcatori_multipli():
    p = _passaggi()
    registro = RegistroFonti()
    registro.etichetta_risultato(_risultato(p[:3]))
    testo, fonti = registro.verifica("A [F3, F1]. B [F1][F3]. C [F1,F3]")
    assert [f.id for f in fonti] == [p[2]["id"], p[0]["id"]]
    assert testo == "A [1, 2]. B [2][1]. C [2, 1]"


def test_etichetta_inventata():
    p = _passaggi()
    registro = RegistroFonti()
    registro.etichetta_risultato(_risultato(p[:1]))
    testo, fonti = registro.verifica("X [F9]. Y [F1, F9].")
    assert testo == "X. Y [1]." + "\n\n" + NOTA_CITAZIONE_RIMOSSA
    assert testo.count(NOTA_CITAZIONE_RIMOSSA) == 1
    assert len(fonti) == 1


def test_senza_citazioni():
    registro = RegistroFonti()
    testo, fonti = registro.verifica("Nessuna fonte qui.")
    assert testo == "Nessuna fonte qui."
    assert fonti == []

"""`cerca_luoghi` su un piccolo indice in memoria con vettori finti (parole in comune = vicini)."""
import pytest

from rag_fvg.chunking import Chunk, assegna_id
from rag_fvg.corpus import costruisci_corpus
from rag_fvg.dump import Pagina
from rag_fvg.embedding import EmbedderFinto
from rag_fvg.geo import distanza_km
from rag_fvg.ricerca import IndiceMemoria, Motore, Parametri, ParoleEsatte, stesso_contenuto

COORD = {"Cividale del Friuli": (46.0905, 13.435), "Gorizia": (45.94, 13.62), "Pordenone": (45.96, 12.66),
         "Venzone": (46.33, 13.14), "Bordano": (46.31, 13.10), "Sacile": (45.95, 12.50), "Trieste": (45.65, 13.77),
         "Centro di Trieste": (45.65, 13.77), "Grado (Italia)": (45.68, 13.39)}
REGIONE = "Friuli-Venezia Giulia"


def _corpus():
    pagine = []
    for n, (lat, lon) in COORD.items():
        intro = "è un distretto di [[Trieste]]." if n == "Centro di Trieste" else "x"
        pagine.append(Pagina(n, f"{{{{QuickbarCity | Regione = [[{REGIONE}]] | Lat = {lat} | Long = {lon} }}}}\n{intro}", None))
    pagine.append(Pagina("Trst", "", "Trieste"))
    return costruisci_corpus(pagine)


def _c(loc, sezione, testo, nome=None, mesi=(), al_coperto=None, citata_in=(), fonte=None):
    lat, lon = COORD[loc]
    return Chunk(id="", tipo="scheda" if nome else "testo", localita=loc, localita_madre=None, sezione=sezione,
                 sottosezione=None, url=f"https://x/{fonte or loc}", testo=f"{loc} › {sezione}\n{testo}", nome=nome, lat=lat, lon=lon,
                 coordinate_approssimative=False, mesi=list(mesi), al_coperto=al_coperto, citata_in=list(citata_in),
                 fonte_pagina=fonte or loc)


CHUNKS = assegna_id([
    _c("Cividale del Friuli", "Cosa vedere", "Tempietto longobardo\nOratorio di epoca longobarda con stucchi", "Tempietto longobardo", al_coperto="sì"),
    _c("Cividale del Friuli", "Cosa vedere", "Ponte del Diavolo\nPonte sul fiume Natisone simbolo della cittadina", "Ponte del Diavolo", al_coperto="no"),
    _c("Venzone", "Cosa vedere", "Porta di Sotto", "Porta di Sotto"),
    _c("Venzone", "Cosa vedere", "Palazzo Zinutti", "Palazzo Zinutti"),
    _c("Venzone", "Cosa vedere", "Duomo di Venzone\n" + "Eretto nel 1308 su una chiesa preesistente e ricostruito dopo il terremoto del 1976 per anastilosi", "Duomo di Venzone"),
    _c("Venzone", "Eventi e feste", "Festa della zucca\nRievocazione storica dentro le mura con prodotti a base di zucca", "Festa della zucca", mesi=[10]),
    _c("Venzone", "Eventi e feste", "Festa della Zucca - A Venzone (UD) in ottobre.", mesi=[10], fonte=REGIONE),
    _c("Pordenone", "Eventi e feste", "Pordenone Blues Festival\nconcerti", "Pordenone Blues Festival", mesi=[7]),
    _c("Pordenone", "Eventi e feste", "Pordenonelegge\nfestival di libri e autori", "Pordenonelegge", mesi=[9]),
    _c("Sacile", "Come arrivare", "Aeroporto di Verona\nvoli nazionali", "Aeroporto di Verona", citata_in=["Bordano"]),
    _c("Centro di Trieste", "Cosa vedere", "Museo Revoltella\nmuseo di arte moderna", "Museo Revoltella", al_coperto="sì"),
    _c("Gorizia", "Come arrivare", "Parcheggio gratuito in via Manzoni", "Parcheggio Manzoni"),
    _c("Gorizia", "Come arrivare", "Parcheggio centrale 2 € ora", "Parcheggio centrale"),
])


def _motore(**kw):
    emb = EmbedderFinto(dim=32)
    return Motore(IndiceMemoria(CHUNKS, emb.codifica_documenti([c.testo for c in CHUNKS])), _corpus(), emb,
                  Parametri(**({"soglia": -1.0, "coda": 9.0} | kw)))


@pytest.fixture(scope="module")
def motore():
    return _motore()


def nomi(r):
    return [x["nome"] for x in r["risultati"]]


def test_campi_del_risultato(motore):
    r = motore.cerca_luoghi("tempietto longobardo", localita="Cividale")["risultati"][0]
    assert set(r) == {"id", "tipo", "nome", "testo", "localita", "sezione", "sottosezione", "fonte", "url", "punteggio", "lat",
                      "lon", "coordinate_approssimative", "mesi", "al_coperto", "info", "citata_in"}
    assert r["nome"] == "Tempietto longobardo" and 0 <= r["punteggio"] <= 1


def test_localita_con_refusi_non_coperta_e_lettere_scambiate(motore):
    assert motore.cerca_luoghi("parcheggio", localita="gorizzia")["risultati"][0]["localita"] == "Gorizia"
    r = motore.cerca_luoghi("musei", localita="Venezia")
    assert r["errore"] == "localita_non_coperta" and "Venezia" in r["messaggio"]
    assert motore.corpus.risolvi("Gardo") == "Grado (Italia)"


def test_domanda_generica_prima_le_schede_descritte(motore):
    """Prova a mano: `cosa vedere @Venzone` dava solo schede con il nome, senza il Duomo."""
    assert nomi(motore.cerca_luoghi("cosa vedere", localita="Venzone"))[0] == "Duomo di Venzone"


def test_domanda_scritta_male_senza_filtri(motore):
    r = motore.cerca_luoghi("csa è da vedr a venzzone")["risultati"]
    assert {x["localita"] for x in r} == {"Venzone"} and r[0]["nome"] == "Duomo di Venzone"


def test_mesi_ricavati_dalla_domanda(motore):
    assert nomi(motore.cerca_luoghi("eventi a luglio", localita="Pordenone")) == ["Pordenone Blues Festival"]
    assert nomi(motore.cerca_luoghi("concerti", localita="Pordenone", mese=9)) == ["Pordenonelegge"]
    assert motore.cerca_luoghi("feste a gennaio", localita="Pordenone")["errore"] == "nessun_risultato"


def test_evento_doppio_mostrato_una_volta_nella_versione_completa(motore):
    r = motore.cerca_luoghi("festa della zucca", localita="Venzone")["risultati"]
    zucca = [x for x in r if "zucca" in x["testo"].lower()]
    assert len(zucca) == 1 and zucca[0]["nome"] == "Festa della zucca"


def test_stesso_contenuto():
    assert not stesso_contenuto(CHUNKS[7], CHUNKS[8])
    a = _c("Pordenone", "Eventi e feste", "Le Giornate del cinema muto\nrassegna", "Le Giornate del cinema muto", mesi=[10])
    b = _c("Pordenone", "Eventi e feste", "Giornata del Cinema Mutto - A Pordenone in ottobre.", mesi=[10], fonte=REGIONE)
    assert stesso_contenuto(a, b)


def test_scheda_breve_dentro_un_testo_lungo_non_e_un_doppione():
    """Visto il 2026-12-04: il Caffe' Tommaseo spariva dietro il paragrafo sui caffe' storici di Trieste."""
    breve = "Tommaseo fra i piu antichi caffe ancora aperti dal 1830 in piazza Tommaseo con tavolini"
    lungo = breve + " " + " ".join(f"parola{i}" for i in range(40))
    a, b = _c("Centro di Trieste", "Dove mangiare", breve, "Tommaseo"), _c("Trieste", "Dove mangiare", lungo)
    assert not stesso_contenuto(a, b)
    assert stesso_contenuto(a, _c("Trieste", "Dove mangiare", breve + " storico locale"))


def test_punteggi_in_ordine(motore):
    for q in ("cosa vedere", "duomo"):
        p = [x["punteggio"] for x in motore.cerca_luoghi(q, localita="Venzone")["risultati"]]
        assert p == sorted(p, reverse=True)


def test_scheda_citata_mostrata_con_la_localita_chiesta(motore):
    """Prova a mano: `@Bordano` mostrava "Sacile › Aeroporto di Verona"."""
    r = motore.cerca_luoghi("aeroporto", localita="Bordano")["risultati"][0]
    assert (r["localita"], r["fonte"]) == ("Bordano", "Bordano")
    assert r["testo"].startswith("Bordano › Come arrivare") and r["url"].endswith("Bordano")


def test_gratis_prima_di_quelli_a_pagamento():
    m = _motore(pref_gratis=0.5)
    assert nomi(m.cerca_luoghi("parcheggio gratis", localita="Gorizia"))[0] == "Parcheggio Manzoni"


def test_pioggia_prima_al_coperto(motore):
    assert nomi(motore.cerca_luoghi("cosa fare se piove", localita="Cividale")) == ["Tempietto longobardo"]  # il ponte e' all'aperto


def test_quartieri_sezioni_e_vicinanza(motore):
    assert nomi(motore.cerca_luoghi("museo", localita="Trst")) == ["Museo Revoltella"]
    assert "risultati" in motore.cerca_luoghi("ponte", sezione="Da vedere")
    r = motore.cerca_luoghi("x", sezione="Spiagge")
    assert r["errore"] == "sezione_non_valida" and "Cosa vedere" in r["messaggio"]
    r = motore.cerca_luoghi("ponte", vicino_a="Cividale del Friuli", raggio_km=5)["risultati"]
    assert r and all(distanza_km((x["lat"], x["lon"]), COORD["Cividale del Friuli"]) <= 5 for x in r)


def test_parole_vere_assenti_dal_corpus_alzano_la_soglia():
    """Visto il 2026-12-04: "museo egizio" a Udine restituiva il museo etnografico."""
    parole = ParoleEsatte(["museo etnografico", "museo del duomo", "castello"])
    vera = {"museo", "egizio", "castello"}.__contains__
    assert parole.quota_assente("museo egizio", vera) > 0.5
    assert parole.quota_assente("castello", vera) == 0
    assert parole.quota_assente("museo xyzw", vera) == 0  # refuso o parola straniera
    assert parole.quota_assente("cosa vedere", vera) == 0


def test_soglia_e_coda():
    assert _motore(soglia=5.0).cerca_luoghi("xyz qwerty")["errore"] == "nessun_risultato"
    assert len(_motore(coda=0.0).cerca_luoghi("tempietto longobardo")["risultati"]) == 1
    assert _motore().cerca_luoghi("ristoranti", localita="Pordenone", sezione="Dove mangiare")["errore"] == "sezione_non_valida"


@pytest.mark.parametrize("kw,param", [({"query": "  "}, "query"), ({"k": 0}, "k"), ({"k": 21}, "k"), ({"mese": 13}, "mese"),
                                      ({"raggio_km": 0}, "raggio_km"), ({"al_coperto": "forse"}, "al_coperto")])
def test_parametri_non_validi(motore, kw, param):
    r = motore.cerca_luoghi(**({"query": "musei"} | kw))
    assert r["errore"] == "parametri_non_validi" and param in r["messaggio"]


def test_luogo_fuori_dalla_guida_scritto_nel_testo(motore):
    for domanda, nome in (("cosa vedere a Bibione", "Bibione"), ("castello a lubiana", "Lubiana"), ("hotel a cortina d'ampezzo", "Cortina d'Ampezzo")):
        r = motore.cerca_luoghi(domanda)
        assert r["errore"] == "localita_non_coperta" and f"'{nome}'" in r["messaggio"]
        assert "suggerimenti" not in r and "simili" not in r["messaggio"]  # esiste altrove: i nomi simili sarebbero rumore


def test_luogo_senza_pagina_ma_nominato_nella_guida():
    evento = _c("Gorizia", "Eventi e feste", "Festa dell'uva - A Cormons in settembre.", mesi=[9], fonte=REGIONE)
    evento.luoghi_citati = ["Cormons"]
    chunks = assegna_id([*CHUNKS, evento])
    emb = EmbedderFinto(dim=32)
    m = Motore(IndiceMemoria(chunks, emb.codifica_documenti([c.testo for c in chunks])), _corpus(), emb, Parametri(soglia=-1.0, coda=9.0))
    for domanda in ("feste a Cormons", "festa dell'uva a Cormons"):
        assert ["Cormons" in x["testo"] for x in m.cerca_luoghi(domanda)["risultati"]] == [True]
    assert m.cerca_luoghi("cosa vedere a Cormons")["errore"] == "localita_non_coperta"

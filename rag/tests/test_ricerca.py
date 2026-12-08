"""`cerca_luoghi` su un piccolo indice (in memoria e in Qdrant `:memory:`) con vettori finti (parole in comune = vicini)."""
import numpy as np
import pytest
from conftest import CHUNKS_FINTI as CHUNKS, COORD, DIM_FINTA, REGIONE, TIPI_INDICE, corpus_finto as _corpus, indice_finto
from conftest import chunk_finto as _c

from rag_fvg.chunking import assegna_id
from rag_fvg.embedding import EmbedderFinto
from rag_fvg.geo import distanza_km
from rag_fvg.ricerca import Motore, Parametri, ParoleEsatte, stesso_contenuto


def _motore(tipo="memoria", **kw):
    emb = EmbedderFinto(dim=DIM_FINTA)
    return Motore(indice_finto(tipo, CHUNKS, emb.codifica_documenti([c.testo for c in CHUNKS])), _corpus(), emb,
                  Parametri(**({"soglia": -1.0, "coda": 9.0} | kw)))


@pytest.fixture(scope="module", params=TIPI_INDICE)
def tipo_indice(request):
    """Ogni test della ricerca gira con l'indice in memoria e con Qdrant (Task 8.3: stessi risultati)."""
    return request.param


@pytest.fixture(scope="module")
def motore(tipo_indice):
    return _motore(tipo_indice)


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


def test_gratis_prima_di_quelli_a_pagamento(tipo_indice):
    m = _motore(tipo_indice, pref_gratis=0.5)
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


def test_soglia_e_coda(tipo_indice):
    assert _motore(tipo_indice, soglia=5.0).cerca_luoghi("xyz qwerty")["errore"] == "nessun_risultato"
    assert len(_motore(tipo_indice, coda=0.0).cerca_luoghi("tempietto longobardo")["risultati"]) == 1
    assert _motore(tipo_indice).cerca_luoghi("ristoranti", localita="Pordenone", sezione="Dove mangiare")["errore"] == "sezione_non_valida"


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


def test_luogo_senza_pagina_ma_nominato_nella_guida(tipo_indice):
    evento = _c("Gorizia", "Eventi e feste", "Festa dell'uva - A Cormons in settembre.", mesi=[9], fonte=REGIONE)
    evento.luoghi_citati = ["Cormons"]
    chunks = assegna_id([*CHUNKS, evento])
    emb = EmbedderFinto(dim=DIM_FINTA)
    m = Motore(indice_finto(tipo_indice, chunks, emb.codifica_documenti([c.testo for c in chunks])), _corpus(), emb,
               Parametri(soglia=-1.0, coda=9.0))
    for domanda in ("feste a Cormons", "festa dell'uva a Cormons"):
        assert ["Cormons" in x["testo"] for x in m.cerca_luoghi(domanda)["risultati"]] == [True]
    assert m.cerca_luoghi("cosa vedere a Cormons")["errore"] == "localita_non_coperta"


def test_k_automatico_limita_i_risultati(motore):
    """Domanda precisa -> un solo passaggio; domanda di categoria -> al massimo 3."""
    precisa = motore.cerca_luoghi("orari tempietto longobardo")
    assert len(precisa["risultati"]) == 1
    generica = motore.cerca_luoghi("cosa vedere a Venzone")
    assert 1 < len(generica["risultati"]) <= 3


def test_k_esplicito_vince(motore):
    assert len(motore.cerca_luoghi("orari tempietto longobardo", k=5)["risultati"]) > 1
    assert len(motore.cerca_luoghi("cosa vedere a Venzone", k=1)["risultati"]) == 1
    assert len(motore.cerca_luoghi("cosa vedere a Venzone", k=3)["risultati"]) == 3


def test_k_fuori_intervallo(motore):
    for k in (0, 21):
        r = motore.cerca_luoghi("musei", k=k)
        assert r["errore"] == "parametri_non_validi" and "k" in r["messaggio"]
    assert "errore" not in motore.cerca_luoghi("cosa vedere a Venzone", k=None)


# ---------------------------------------------------------------- Task 8.5: ColBERT come riordino

def _motore_colbert(tipo="memoria", **kw):
    emb = EmbedderFinto(dim=DIM_FINTA)
    colbert = emb.codifica_colbert([c.testo for c in CHUNKS])
    indice = indice_finto(tipo, CHUNKS, emb.codifica_documenti([c.testo for c in CHUNKS]), colbert)
    return Motore(indice, _corpus(), emb, Parametri(**({"soglia": -1.0, "coda": 9.0, "coda_colbert": 9.0} | kw))), colbert, emb


def _ids(risultati):
    return [(r.chunk.id, round(r.punteggio, 9)) for r in risultati]


def test_colbert_spento_risultati_identici(tipo_indice):
    spento, _, _ = _motore_colbert(tipo_indice)
    senza, _, _ = _motore_colbert(tipo_indice, colbert_n=0, colbert_peso=0.7)
    assert Parametri().colbert_n == 0 and Parametri().colbert_peso is None
    for q in ("tempietto longobardo", "cosa vedere a Venzone", "parcheggio gratis"):
        assert _ids(spento.cerca(q, k=5)[0]) == _ids(senza.cerca(q, k=5)[0])
    # e uguale al motore costruito senza vettori ColBERT
    emb = EmbedderFinto(dim=DIM_FINTA)
    puro = Motore(indice_finto(tipo_indice, CHUNKS, emb.codifica_documenti([c.testo for c in CHUNKS])), _corpus(), emb,
                  Parametri(soglia=-1.0, coda=9.0))
    assert _ids(spento.cerca("tempietto longobardo", k=5)[0]) == _ids(puro.cerca("tempietto longobardo", k=5)[0])


def test_colbert_variante_a_ordina_per_maxsim(tipo_indice):
    from rag_fvg.embedding import maxsim
    m, colbert, emb = _motore_colbert(tipo_indice, colbert_n=10)
    base, _, _ = _motore_colbert(tipo_indice)
    q = "museo di arte moderna"
    primi10 = [r.chunk.id for r in base.cerca(q, k=20)[0]][:10]
    qc = emb.codifica_colbert_query(q)
    attesi = sorted(primi10, key=lambda i: -maxsim(qc, colbert[[c.id for c in CHUNKS].index(i)]))
    r = m.cerca(q, k=20)[0]
    assert [x.chunk.id for x in r] == attesi
    assert [round(x.punteggio, 5) for x in r] == [round(maxsim(qc, colbert[[c.id for c in CHUNKS].index(x.chunk.id)]), 5) for x in r]


def test_colbert_variante_b_somma(tipo_indice):
    from rag_fvg.embedding import maxsim
    q = "museo di arte moderna"
    base, colbert, emb = _motore_colbert(tipo_indice)
    m, _, _ = _motore_colbert(tipo_indice, colbert_n=10, colbert_peso=0.5)
    punti = {x.chunk.id: x.punteggio for x in base.cerca(q, k=20)[0][:10]}
    qc = emb.codifica_colbert_query(q)
    idx = {c.id: i for i, c in enumerate(CHUNKS)}
    atteso = sorted(punti, key=lambda i: -(punti[i] + 0.5 * maxsim(qc, colbert[idx[i]])))
    r = m.cerca(q, k=20)[0]
    assert [x.chunk.id for x in r] == atteso
    for x in r:  # punteggio restituito: (punti + peso*maxsim) / (1 + peso)
        assert x.punteggio == pytest.approx((punti[x.chunk.id] + 0.5 * maxsim(qc, colbert[idx[x.chunk.id]])) / 1.5, abs=1e-6)


def test_colbert_non_salva_le_respinte(tipo_indice):
    m, _, _ = _motore_colbert(tipo_indice, colbert_n=10, soglia=5.0)
    assert m.cerca("xyz qwerty", k=3)[0] == []
    assert m.cerca_luoghi("xyz qwerty")["errore"] == "nessun_risultato"


def test_colbert_non_tocca_gli_elenchi(tipo_indice):
    spento, _, _ = _motore_colbert(tipo_indice)
    acceso, _, _ = _motore_colbert(tipo_indice, colbert_n=10)
    assert _ids(acceso.cerca("cosa vedere", localita="Venzone")[0]) == _ids(spento.cerca("cosa vedere", localita="Venzone")[0])


def test_colbert_domanda_senza_parole(tipo_indice):
    for peso in (None, 0.5):
        m, _, _ = _motore_colbert(tipo_indice, colbert_n=10, colbert_peso=peso)
        for q in ("???", "   "):
            m.cerca(q, k=3)  # nessun crash (matrice della query vuota = punteggio 0)
        r = m.cerca("???", localita="Venzone", k=3)[0]
        assert all(np.isfinite(x.punteggio) for x in r)


# ---------------------------------------------------------------- Task 8.6: coda piu' severa per i fuori tema

def _motore_sezione(tipo, extra, **kw):
    chunks = assegna_id([*CHUNKS, *extra])
    emb = EmbedderFinto(dim=DIM_FINTA)
    return Motore(indice_finto(tipo, chunks, emb.codifica_documenti([c.testo for c in chunks])), _corpus(), emb,
                  Parametri(**({"soglia": -1.0, "coda": 9.0} | kw)))


_OSTERIE = [
    _c("Venzone", "Dove mangiare", "Osteria Al Portone\nosteria con frico e vino della casa", "Osteria Al Portone"),
    _c("Venzone", "Dove mangiare", "Trattoria Alle Mura\ncucina carnica", "Trattoria Alle Mura"),
    _c("Venzone", "Come arrivare", "Il frico si trova in ogni paese ma Venzone si raggiunge in treno"),
    _c("Venzone", "Da sapere", "osteria frico"),
]


def test_coda_sezione_toglie_le_altre_sezioni_meno_simili(tipo_indice):
    """Schema di "vorrei mangiare a cividal": la domanda chiede una sezione (osteria -> Dove mangiare) ma non e' un elenco;
    i passaggi di altre sezioni, meno simili del migliore della sezione chiesta, escono anche se restano meno di k."""
    spenta = _motore_sezione(tipo_indice, _OSTERIE)
    assert {r.chunk.sezione for r in spenta.cerca("osteria frico", "Venzone", k=3)[0]} != {"Dove mangiare"}
    accesa = _motore_sezione(tipo_indice, _OSTERIE, coda_sezione=True)
    r = accesa.cerca("osteria frico", "Venzone", k=3)[0]
    assert r and {x.chunk.sezione for x in r} == {"Dove mangiare"} and r[0].chunk.nome == "Osteria Al Portone"


def test_coda_sezione_tiene_un_passaggio_piu_simile_di_tutta_la_sezione(tipo_indice):
    """Se un passaggio di un'altra sezione e' piu' simile alla domanda del migliore della sezione chiesta, resta (e' la
    risposta, la parola della domanda aveva solo indicato la sezione sbagliata)."""
    extra = [_c("Venzone", "Dove mangiare", "Osteria Al Portone\nvino della casa", "Osteria Al Portone"), _OSTERIE[3]]
    r = _motore_sezione(tipo_indice, extra, coda_sezione=True).cerca("osteria frico", "Venzone", k=3)[0]
    assert [x.chunk.sezione for x in r][:2] == ["Da sapere", "Dove mangiare"]


def test_coda_sezione_non_tocca_elenchi_e_domande_senza_sezione(tipo_indice):
    for q, loc in (("cosa vedere", "Venzone"), ("zucca dentro le mura", "Venzone"), ("tempietto longobardo", None)):
        a = _motore_sezione(tipo_indice, _OSTERIE).cerca(q, loc, k=5)[0]
        b = _motore_sezione(tipo_indice, _OSTERIE, coda_sezione=True).cerca(q, loc, k=5)[0]
        assert [x.chunk.id for x in a] == [x.chunk.id for x in b]


def test_coda_predefinita_task_8_6():
    """Scelta del Task 8.6 sulle misure: coda 0,1 (prima 0,2) e regola per sezione spenta."""
    assert Parametri().coda == pytest.approx(0.1) and Parametri().coda_sezione is False


def test_omonimo_estero_non_prende_i_passaggi_della_nostra_localita(tipo_indice):
    """Test manuali dell'opzione (b) (2026-12-07): "musei a Ronchi in Veneto" e' un Ronchi veneto, ma i passaggi che contengono la
    parola "ronchi" comprendevano quelli di Ronchi dei Legionari, che uscivano come risposta; e "chiese a San Vito in Sicilia" dava
    la Chiesa di San Vito di Resia. Nella guida un passaggio che nomina Arta parla sempre di Arta Terme."""
    from rag_fvg.chunking import Chunk
    from rag_fvg.corpus import costruisci_corpus
    from rag_fvg.dump import Pagina
    corpus = costruisci_corpus([Pagina("Arta Terme", f"{{{{QuickbarCity | Regione = [[{REGIONE}]] | Lat = 46.48 | Long = 13.02 }}}}\nx",
                                       None)])

    def chunk(sezione, testo, madre=None):
        return Chunk(id="", tipo="testo", localita="Arta Terme", localita_madre=madre, sezione=sezione, sottosezione=None,
                     url="https://x/Arta_Terme", testo=f"Arta Terme › {sezione}\n{testo}", nome=None, lat=46.48, lon=13.02,
                     coordinate_approssimative=False, mesi=[], al_coperto=None, citata_in=[], fonte_pagina="Arta Terme")
    chunks = assegna_id([chunk("Cosa vedere", "Museo della pieve ad Arta, aperto d'estate."), chunk("Da sapere", "Arta e le sue terme."),
                         chunk("Nei dintorni", "Musei della Carnia: a Tolmezzo e ad Arta.", madre="Carnia")])  # nomina Arta Terme
    emb = EmbedderFinto(dim=DIM_FINTA)
    m = Motore(indice_finto(tipo_indice, chunks, emb.codifica_documenti([c.testo for c in chunks])), corpus, emb,
               Parametri(soglia=-1.0, coda=9.0))
    assert m.cerca_luoghi("musei ad Arta in Grecia")["errore"] == "localita_non_coperta"
    assert m.cerca_luoghi("musei ad Arta")["risultati"][0]["localita"] == "Arta Terme"


# Task 9.4 (2026-12-08, spec §14.4): i filtri `localita` e `vicino_a` usano la regola unica `localita_scritta_male`; la risposta dice
# quale localita' si e' intesa quando il nome passato non era gia' un nome esatto o un alias
def test_filtro_con_refuso_sicuro(motore):
    r = motore.cerca_luoghi("tempietto longobardo", localita="cividal")
    assert r["risultati"] and r["localita_intesa"] == "Cividale del Friuli"


def test_filtro_abbreviato_ha_localita_intesa(motore):
    assert motore.cerca_luoghi("tempietto longobardo", localita="Cividale")["localita_intesa"] == "Cividale del Friuli"


@pytest.mark.parametrize("nome", ["Cividale del Friuli", "  CIVIDALE DEL FRIULI ", "Trst"])   # Review Focus 1 + alias
def test_nessuna_localita_intesa_se_esatto_o_alias(motore, nome):
    assert "localita_intesa" not in motore.cerca_luoghi("musei", localita=nome)


def test_filtro_incerto_con_suggerimenti(motore):
    r = motore.cerca_luoghi("musei", localita="maiano")
    assert r["errore"] == "localita_non_coperta" and r["suggerimenti"] == ["Marano Lagunare"] and "Forse: Marano Lagunare" in r["messaggio"]


def test_due_filtri_scritti_male(motore):                       # Review Focus 5
    r = motore.cerca_luoghi("cosa vedere", localita="cividal", vicino_a="udin", raggio_km=30)
    assert r.get("localita_intesa") == "Cividale del Friuli" and r.get("vicino_a_inteso") == "Udine"


def test_luogo_esterno_nel_filtro_resta_senza_suggerimenti(motore):
    assert "suggerimenti" not in motore.cerca_luoghi("musei", localita="Villaco")


def test_localita_intesa_anche_senza_risultati(motore):
    """La localita' e' stata capita, manca l'informazione: il campo resta anche con `nessun_risultato`."""
    r = motore.cerca_luoghi("feste a gennaio", localita="pordenoe")
    assert r["errore"] == "nessun_risultato" and r["localita_intesa"] == "Pordenone"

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
    r = motore.cerca_luoghi("ponte", sezione="Spiagge")  # Task 10.8: sezione inesistente = ignorata, non piu' un errore
    assert r["risultati"] and r["sezione_ignorata"] == "Spiagge"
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
    # Task 10.8: la sezione che manca nella guida si ignora; "ristoranti" senza "Dove mangiare" a Pordenone resta senza risposta
    r = _motore(tipo_indice).cerca_luoghi("ristoranti", localita="Pordenone", sezione="Dove mangiare")
    assert r["errore"] == "nessun_risultato" and r["sezione_ignorata"] == "Dove mangiare"  # qui la sezione non esiste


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


def test_comune_senza_pagina_domanda_generica_da_i_passaggi_che_lo_nominano(tipo_indice):
    """Test manuali 2026-12-10, F5: il filtro localita="Cormons" invita a ripetere la ricerca senza filtro col nome nella query, ma
    "Cosa vedere a Cormons?" rispondeva di nuovo con l'errore (domanda generica fuori dalla sezione Eventi -> nessun passaggio),
    anche se la guida nomina Cormons. Ora un comune del FVG senza pagina da' i passaggi che lo nominano, con una nota che dice
    che la guida non lo descrive; un luogo fuori regione resta un errore."""
    evento = _c("Gorizia", "Eventi e feste", "Festival Jazz and Wine of Peace - A Cormons in ottobre.", mesi=[10], fonte=REGIONE)
    evento.luoghi_citati = ["Cormons"]
    dintorni = _c("Gorizia", "Nei dintorni", "Cormons e il Collio, colline del vino.")
    chunks = assegna_id([*CHUNKS, evento, dintorni])
    emb = EmbedderFinto(dim=DIM_FINTA)
    m = Motore(indice_finto(tipo_indice, chunks, emb.codifica_documenti([c.testo for c in chunks])), _corpus(), emb, Parametri())
    for domanda in ("cosa vedere a Cormons", "Cosa vedere a Cormons?", "cosa c'è da vedere a Cormons"):
        r = m.cerca_luoghi(domanda)
        assert "errore" not in r, domanda
        assert r["risultati"] and all("Cormons" in x["testo"] for x in r["risultati"]), domanda
        assert COMUNE in r["nota"] and "'Cormons'" in r["nota"] and "nominano" in r["nota"], domanda
    r = m.cerca_luoghi("cosa vedere a Bibione")
    assert r["errore"] == "localita_non_coperta"


def test_comune_senza_pagina_tiene_solo_le_righe_che_lo_nominano(tipo_indice):
    """Batteria 2026-12-10 (n01): per Codroipo il passaggio era l'elenco regionale "Cosa vedere" e il modello ha presentato anche
    Aquileia e Cividale come "nella zona". Di un elenco si danno solo l'intestazione e le righe che nominano il comune."""
    elenco = _c("Gorizia", "Cosa vedere", "* Basilica di Aquileia, patrimonio UNESCO.\n* Villa Manin a Passariano di Codroipo, grande villa"
                " veneta.\n* Cividale del Friuli, capitale longobarda.", fonte=REGIONE)
    chunks = assegna_id([*CHUNKS, elenco])
    emb = EmbedderFinto(dim=DIM_FINTA)
    m = Motore(indice_finto(tipo_indice, chunks, emb.codifica_documenti([c.testo for c in chunks])), _corpus(), emb, Parametri())
    (voce,) = m.cerca_luoghi("cosa vedere a Codroipo")["risultati"]
    assert "Villa Manin a Passariano di Codroipo" in voce["testo"]
    assert "Aquileia" not in voce["testo"] and "Cividale" not in voce["testo"]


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


# Task 10.8 (spec §15.14, batteria dell'integrazione): filtri piu' tolleranti. La sezione e' una preferenza, il nome della regione
# vuol dire "nessun filtro", gli alias scritti a mano del filtro ("Carso"), messaggi che dicono come riprovare.
def _motore_con(tipo, extra):
    chunks = assegna_id([*CHUNKS, *extra])
    emb = EmbedderFinto(dim=DIM_FINTA)
    return Motore(indice_finto(tipo, chunks, emb.codifica_documenti([c.testo for c in chunks])), _corpus(), emb,
                  Parametri(soglia=-1.0, coda=9.0))


def test_sezione_inesistente_si_ignora_e_si_segnala(motore):
    """Batteria, caso 1: `sezione="Costo"` dava `sezione_non_valida` e il modello non riprovava."""
    r = motore.cerca_luoghi("tempietto longobardo", localita="Cividale del Friuli", sezione="Costo")
    assert nomi(r)[0] == "Tempietto longobardo"
    assert r["sezione_ignorata"] == "Costo" and "Costo" in r["nota"] and "tutte le sezioni" in r["nota"]


def test_sezione_senza_risultati_si_ignora_e_si_segnala(motore):
    """Cividale non ha "Eventi e feste": si cerca in tutte le sezioni e lo si dice."""
    r = motore.cerca_luoghi("tempietto longobardo", localita="Cividale del Friuli", sezione="eventi")
    assert nomi(r)[0] == "Tempietto longobardo" and r["sezione_ignorata"] == "eventi" and "nota" in r


@pytest.mark.parametrize("query,sezione,attesa", [("duomo", "Cosa vedere", "Cosa vedere"), ("duomo", "da vedere", "Cosa vedere"),
                                                  ("festa della zucca", "Eventi e feste", "Eventi e feste")])
def test_sezione_valida_con_risultati_come_prima(motore, query, sezione, attesa):
    r = motore.cerca_luoghi(query, localita="Venzone", sezione=sezione)
    assert r["risultati"] and "sezione_ignorata" not in r and "nota" not in r
    assert {x["sezione"] for x in r["risultati"]} == {attesa}


def test_dove_dormire_comprende_dove_alloggiare(tipo_indice):
    """Batteria, caso 5: "Dove dormire" esiste come titolo in poche pagine e vinceva sull'alias -> filtro solo su quelle."""
    m = _motore_con(tipo_indice, [_c("Bordano", "Dove alloggiare", "Albergo Alla Terrazza\nalbergo con trattoria sul lago", "Albergo Alla Terrazza"),
                                  _c("Gorizia", "Dove dormire", "Ostello Gorizia\nostello in centro", "Ostello Gorizia")])
    r = m.cerca_luoghi("albergo per dormire", localita="Bordano", sezione="Dove dormire")
    assert nomi(r)[0] == "Albergo Alla Terrazza" and "sezione_ignorata" not in r
    assert nomi(m.cerca_luoghi("ostello", localita="Gorizia", sezione="Dove alloggiare"))[0] == "Ostello Gorizia"


@pytest.mark.parametrize("nome", ["Friuli Venezia Giulia", "Friuli-Venezia Giulia", "friuli venezia-giulia", "FVG", "F.V.G.",
                                  "Regione Friuli Venezia Giulia", "regione FVG", "Regione autonoma Friuli Venezia Giulia",
                                  "Friuli Venezia", "Friuli Venezia Giula", "Fruili Venezia Giulia"])
def test_la_regione_come_localita_vuol_dire_nessun_filtro(motore, nome):
    """Batteria, caso 4: "Friuli Venezia Giulia" diventava la pagina regionale e il filtro escludeva Trieste."""
    r = motore.cerca_luoghi("museo revoltella", localita=nome)
    assert nomi(r)[0] == "Museo Revoltella"
    assert r["localita_ignorata"] == nome and "tutta la regione" in r["nota"] and "localita_intesa" not in r


def test_regione_e_sezione_ignorate_insieme(motore):
    r = motore.cerca_luoghi("museo revoltella", localita="FVG", sezione="Musei")
    assert nomi(r)[0] == "Museo Revoltella" and r["localita_ignorata"] == "FVG" and r["sezione_ignorata"] == "Musei"
    assert "regione" in r["nota"] and "Musei" in r["nota"]


def test_alias_del_filtro_scritto_a_mano(motore, monkeypatch):
    """Batteria, caso 3: "Carso" -> "Carso triestino" (rag/dati/alias_filtro.txt); qui con una localita' del corpus finto."""
    monkeypatch.setattr(motore, "alias_filtro", {"zona dei musei": "Trieste"})
    r = motore.cerca_luoghi("museo", localita="Zona dei musei")
    assert nomi(r) == ["Museo Revoltella"] and r["localita_intesa"] == "Trieste"


def test_alias_del_filtro_sicuri_sul_corpus_vero():
    """Ogni alias scritto a mano punta a una localita' del corpus, non e' gia' un nome o un alias del corpus (non ne cambia uno
    esistente) e non e' un luogo esterno (Venezia, Lubiana devono restare non coperte)."""
    from pathlib import Path

    from rag_fvg.corpus import Corpus, normalizza
    from rag_fvg.domanda import luoghi_esterni
    from rag_fvg.ricerca import alias_del_filtro

    corpus = Corpus.da_file(Path(__file__).resolve().parents[1] / "indice" / "localita.json")
    alias = alias_del_filtro()
    assert alias["carso"] == "Carso triestino"
    for chiave, nome in alias.items():
        assert chiave == normalizza(chiave) and nome in corpus.localita
        assert corpus.risolvi_esatto(chiave) is None and chiave not in luoghi_esterni()
        # promessa dell'intestazione del file: nessun'altra localita' o area ha un nome che inizia cosi'
        altre = {n for c, n in corpus._chiavi().items() if c.startswith(chiave + " ") or c.startswith(chiave + "-")}
        assert altre <= {nome}, (chiave, altre)


def test_localita_non_coperta_dice_come_riprovare(motore):
    """Batteria, caso 2: "Casa di Primo Carnera" passata come localita'. Il messaggio dice di riprovare senza il filtro."""
    r = motore.cerca_luoghi("orari di apertura", localita="Casa di Primo Carnera")
    assert r["errore"] == "localita_non_coperta"
    assert "senza «localita»" in r["messaggio"] and "«query»" in r["messaggio"]


@pytest.mark.parametrize("nome", ["Venezia", "Villaco"])
def test_luogo_esterno_non_coperto_senza_invito_a_riprovare(motore, nome):
    """Un luogo che esiste fuori dalla guida e' davvero non coperto: niente invito a cercarlo senza filtro."""
    r = motore.cerca_luoghi("musei", localita=nome)
    assert r["errore"] == "localita_non_coperta" and "senza «localita»" not in r["messaggio"]


def test_nessun_risultato_con_localita_dice_come_riprovare(motore):
    r = motore.cerca_luoghi("feste a gennaio", localita="Pordenone")
    assert r["errore"] == "nessun_risultato" and "senza «localita»" in r["messaggio"]
    r = _motore(soglia=5.0).cerca_luoghi("xyz qwerty")
    assert r["errore"] == "nessun_risultato" and "«localita»" not in r["messaggio"]


def test_alias_del_filtro_righe_senza_uguale_saltate(tmp_path):
    """Una riga scritta male nel file non deve bloccare l'avvio del server."""
    from rag_fvg.ricerca import alias_del_filtro
    f = tmp_path / "alias.txt"
    f.write_text("# commento\nriga senza uguale\nCarso = Carso triestino\n = vuoto\n", encoding="utf-8")
    assert alias_del_filtro(f) == {"carso": "Carso triestino"}


def test_campi_segnalati_anche_negli_altri_errori(motore, monkeypatch):
    r = motore.cerca_luoghi("castello a lubiana", localita="FVG", sezione="Costo")
    assert r["errore"] == "localita_non_coperta" and r["localita_ignorata"] == "FVG" and r["sezione_ignorata"] == "Costo"
    import dataclasses
    monkeypatch.setitem(motore.corpus.localita, "Sacile", dataclasses.replace(motore.corpus.localita["Sacile"], lat=None))
    r = motore.cerca_luoghi("musei", localita="FVG", vicino_a="sacil")
    assert r["errore"] == "parametri_non_validi" and r["localita_ignorata"] == "FVG" and r["vicino_a_inteso"] == "Sacile"


def test_seconda_ricerca_riusa_i_vettori_della_domanda(tipo_indice):
    """La ricerca senza sezione dopo una con la sezione riusa i vettori della domanda: su CPU la codifica e' la parte lenta.
    Stessi risultati: la codifica e' deterministica."""
    m = _motore(tipo_indice)
    chiamate = []
    originale = m.embedder.codifica_query
    m.embedder.codifica_query = lambda testo: chiamate.append(testo) or originale(testo)
    primi, _ = m.cerca("duomo eretto", "Venzone", "Eventi e feste")
    secondi, _ = m.cerca("duomo eretto", "Venzone", None)
    assert chiamate == ["duomo eretto"] and secondi
    assert [r.chunk.id for r in secondi] == [r.chunk.id for r in _motore(tipo_indice).cerca("duomo eretto", "Venzone", None)[0]]


# Task 10.8, giro 2 (batteria, caso o03): "Ronchi in Veneto" come localita' dava l'invito a riprovare senza filtro, e il modello
# ripresentava il museo di Ronchi dei Legionari. Un nome fuori dal FVG non riceve l'invito.
FUORI = "è fuori dal Friuli Venezia Giulia"


@pytest.mark.parametrize("nome", ["Ronchi in Veneto", "Arta, Grecia", "San Vito (Sicilia)", "Arta in Grecia", "Ronchi - Veneto",
                                  "Veneto", "Sicilia", "Paperopoli in Lombardia"])
def test_nome_fuori_dal_fvg_senza_invito_a_riprovare(motore, nome):
    r = motore.cerca_luoghi("musei", localita=nome)
    assert r["errore"] == "localita_non_coperta" and FUORI in r["messaggio"] and "senza «localita»" not in r["messaggio"]
    assert "suggerimenti" not in r
    assert motore.cerca_luoghi("musei", vicino_a=nome)["errore"] == "localita_non_coperta"


def test_nome_fuori_dal_fvg_vieta_l_omonimo_del_fvg(motore):
    """Batteria mirata, giro 6 (t02): con "Ronchi in Piemonte" il modello proponeva Ronchi dei Legionari. Il messaggio dice di
    non proporre localita' del FVG con un nome simile: l'utente ha indicato un'altra regione."""
    r = motore.cerca_luoghi("cosa vedere", localita="Ronchi in Piemonte")
    assert r["errore"] == "localita_non_coperta" and FUORI in r["messaggio"]
    assert "Non proporre località del Friuli Venezia Giulia con un nome simile" in r["messaggio"]


@pytest.mark.parametrize("nome", ["Milano", "Lubiana", "Venezia", "Bovec", "Camporosso", "Santa Croce", "Sant'Andrea", "Pozzuolo",
                                  "Colloredo"])
def test_luogo_esterno_messaggio_neutro(motore, nome):
    """Giro 3 (I2): un singolo luogo esterno del dump puo' essere anche un posto del FVG senza pagina (Camporosso, Santa Croce):
    niente "fuori dal FVG", ma nemmeno l'invito a riprovare e i suggerimenti."""
    r = motore.cerca_luoghi("musei", localita=nome)
    assert r["errore"] == "localita_non_coperta" and FUORI not in r["messaggio"]
    assert "copre solo il Friuli Venezia Giulia" in r["messaggio"] and "senza «localita»" not in r["messaggio"]
    assert "suggerimenti" not in r


@pytest.mark.parametrize("nome", ["Casa di Primo Carnera", "Udine in Veneto", "Arta Grecia", "Piano d'Arta"])
def test_nome_non_coperto_ma_non_fuori_dal_fvg(motore, nome):
    """Un museo, un nostro nome con una regione che non ne contiene uno omonimo, nome e area senza separatore vero (meglio
    l'invito a riprovare che dire "fuori" per un nome del FVG come Piano d'Arta)."""
    r = motore.cerca_luoghi("musei", localita=nome)
    assert r["errore"] == "localita_non_coperta" and FUORI not in r["messaggio"]


def test_fuori_dal_fvg_sul_corpus_vero():
    """Nessun nome (titolo o alias) del corpus vero e nessun comune del FVG e' preso per fuori dal FVG; i casi della batteria si'.
    Legge solo localita.json e il file dei comuni."""
    from pathlib import Path

    from rag_fvg.corpus import Corpus
    from rag_fvg.domanda import fuori_dal_fvg
    from rag_fvg.geo import carica_comuni

    corpus = Corpus.da_file(Path(__file__).resolve().parents[1] / "indice" / "localita.json")
    assert [c for c in corpus._chiavi() if fuori_dal_fvg(c, corpus)] == []
    assert [c for c in carica_comuni() if fuori_dal_fvg(c, corpus)] == []
    for nome in ("Ronchi in Veneto", "Arta, Grecia", "Arta (Grecia)", "San Vito (Sicilia)", "Ronchi, Lombardia", "Sicilia", "Veneto"):
        assert fuori_dal_fvg(nome, corpus), nome
    for nome in ("Ronchi dei Legionari", "Arta Terme", "San Vito al Tagliamento", "Venezia Giulia", "Ronchi in Austria",
                 "Udine centro", "Casa di Primo Carnera", "Dignano", "Fiume Veneto", "Piano d'Arta", "Arta Grecia", "Milano",
                 "Camporosso", "Santa Croce", "Sant'Andrea", "Pozzuolo", "Colloredo", "Venezia"):
        assert not fuori_dal_fvg(nome, corpus), nome


# Revisione finale del Task 10: un comune del FVG senza pagina non e' "fuori regione"; i passaggi di altre pagine possono citarlo
# ("Nei dintorni", eventi della pagina regionale), quindi l'invito a cercarlo senza filtro resta
COMUNE = "è un comune del Friuli Venezia Giulia che la guida non descrive"


@pytest.mark.parametrize("nome", ["Codroipo", "Fiume Veneto", "Tarcento", "Majano"])
def test_comune_fvg_senza_pagina_come_filtro(motore, nome):
    r = motore.cerca_luoghi("musei", localita=nome)
    assert r["errore"] == "localita_non_coperta" and COMUNE in r["messaggio"] and f"'{nome}'" in r["messaggio"]
    assert "senza «localita»" in r["messaggio"] and "«query»" in r["messaggio"]
    assert FUORI not in r["messaggio"] and "copre solo" not in r["messaggio"] and "suggerimenti" not in r


def test_comune_fvg_senza_pagina_nel_testo_senza_invito(motore):
    """Nella domanda non c'e' un filtro da togliere: niente invito a riprovare senza «localita»."""
    r = motore.cerca_luoghi("cosa vedere a Codroipo")
    assert r["errore"] == "localita_non_coperta" and COMUNE in r["messaggio"] and "«localita»" not in r["messaggio"]


# 2026-12-12: "Sesto in Alto Adige" come filtro dava il messaggio generico con l'invito a riprovare (il dump non conosce nessun altro
# "Sesto", quindi `fuori_dal_fvg` non ha prove) e il modello poteva finire su Sesto al Reghena. Messaggio a parte, vero anche quando
# l'area e' sbagliata ("Cividale in Slovenia"): dice dove l'ha messo l'utente, non invita a riprovare e non suggerisce nomi simili
@pytest.mark.parametrize("nome, area", [("Cividale in Austria", "Austria"), ("Cividale, Slovenia", "Slovenia"),
                                        ("Cividale (Alto Adige)", "Alto Adige")])
def test_nome_abbreviato_in_un_area_esterna(motore, nome, area):
    for campo in ("localita", "vicino_a"):
        r = motore.cerca_luoghi("musei", **{campo: nome})
        assert r["errore"] == "localita_non_coperta" and f"«{area}»" in r["messaggio"] and FUORI not in r["messaggio"]
        assert "ripeti la ricerca" not in r["messaggio"] and "Non proporre" in r["messaggio"] and "suggerimenti" not in r


def test_nome_intero_in_un_area_esterna_resta_come_prima(motore):
    """"Udine in Veneto" e' un nome nostro intero: l'errore e' nell'area, l'invito a riprovare resta."""
    assert "ripeti la ricerca" in motore.cerca_luoghi("musei", localita="Udine in Veneto")["messaggio"]


def test_area_indicata_sul_corpus_vero():
    """I casi veri, e nessun nome del corpus ne' comune del FVG ("Fiume Veneto") preso per un nome messo fuori regione."""
    from pathlib import Path

    from rag_fvg.corpus import Corpus
    from rag_fvg.domanda import area_indicata
    from rag_fvg.geo import carica_comuni

    corpus = Corpus.da_file(Path(__file__).resolve().parents[1] / "indice" / "localita.json")
    assert [c for c in (*corpus._chiavi(), *carica_comuni()) if area_indicata(c, corpus)] == []
    assert area_indicata("Sesto in Alto Adige", corpus) == "alto adige"
    # il dump conosce altri Moggio e Ronchi, nessuno in Austria: l'errore e' nell'area, come nel testo (batteria o05: Moggio Udinese)
    assert area_indicata("Moggio in Austria", corpus) is None and area_indicata("Ronchi in Austria", corpus) is None
    assert area_indicata("Udine in Veneto", corpus) is None and area_indicata("Sesto", corpus) is None


# 2026-12-12 (batteria, c01): "Dove vedere farfalle vive" con `sezione="Cosa fare"` teneva solo Trieste (0,527) e nascondeva la Casa
# delle farfalle di Bordano (0,879, "Cosa vedere"). La sezione resta una preferenza: cede se altrove c'e' un passaggio molto migliore
_FARFALLE = [_c("Trieste", "Cosa fare", "Passeggiata sul lungomare\ndove vedere il tramonto dal molo", "Passeggiata sul lungomare"),
             _c("Bordano", "Cosa vedere", "Casa delle farfalle\nfarfalle vive tropicali", "Casa delle farfalle")]


def test_sezione_cede_a_un_passaggio_molto_migliore(tipo_indice):
    r = _motore_con(tipo_indice, _FARFALLE).cerca_luoghi("farfalle vive tropicali", sezione="da fare")
    assert nomi(r)[0] == "Casa delle farfalle"
    assert r["sezione_ignorata"] == "da fare" and "«da fare»" in r["nota"] and "più pertinente" in r["nota"]


def test_sezione_resta_se_il_distacco_e_sotto_il_margine(tipo_indice):
    m = _motore_con(tipo_indice, _FARFALLE)
    m.parametri = Parametri(soglia=-1.0, coda=9.0, margine_sezione=9.0)
    r = m.cerca_luoghi("farfalle vive tropicali", sezione="Cosa fare")
    assert nomi(r) == ["Passeggiata sul lungomare"] and "sezione_ignorata" not in r


def test_sezione_resta_in_una_domanda_generica(tipo_indice):
    """"cosa vedere": il voto di un elenco riassume descrizione e citazioni, non la somiglianza: i due voti non si confrontano."""
    m = _motore_con(tipo_indice, _FARFALLE)
    m.parametri = Parametri(soglia=-1.0, coda=9.0, margine_sezione=-9.0)
    r = m.cerca_luoghi("cosa vedere", sezione="Cosa fare")
    assert {x["sezione"] for x in r["risultati"]} == {"Cosa fare"} and "sezione_ignorata" not in r


@pytest.mark.parametrize("area", ["Sudtirolo", "Sud Tirolo"])
def test_sudtirolo_e_un_area_esterna(motore, area):
    """Nel dump c'e' solo "sudtirol": i nomi italiani si aggiungono a mano (2026-12-12)."""
    assert f"«{area}»" in motore.cerca_luoghi("musei", localita=f"Cividale in {area}")["messaggio"]

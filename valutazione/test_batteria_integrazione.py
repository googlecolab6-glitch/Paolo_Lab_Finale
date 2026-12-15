"""Test dei controlli della batteria dell'integrazione (niente rete, niente agente).

Dalla cartella del progetto:  PYTHONIOENCODING=utf-8 .venv/Scripts/python -m pytest valutazione/test_batteria_integrazione.py -q
"""
import json
from datetime import date

import pytest

import batteria_integrazione as b

OGGI = date(2026, 12, 8)


def risposta(testo="", fonti=(), strumenti=(), errore=None):
    return {"risposta": testo, "fonti": list(fonti), "strumenti": list(strumenti), "citazioni_scartate": [], "errore": errore}


def fonte(id_, documento):
    return {"numero": 1, "id": id_, "documento": documento, "sezione": "Cosa vedere", "url": "https://it.wikivoyage.org/"}


def chiamata(nome, errore=None, **argomenti):
    return {"nome": nome, "argomenti": argomenti, "esito": "errore" if errore else "ok",
            "errore": {"errore": errore, "messaggio": "x", "suggerimenti": []} if errore else None, "durata_ms": 10}


# --- la batteria vera ------------------------------------------------------------------------------------------------------

def test_la_batteria_vera_e_valida_e_copre_ogni_categoria():
    casi = b.carica_batteria()
    turni = sum(len(c["turni"]) for c in casi)
    assert 40 <= turni <= 80  # 60 al Task 10.8, + 8 il 2026-12-10 (t01-t02), + 7 il 2026-12-12 (z01-z06)
    conteggi = {}
    for c in casi:
        conteggi[c["categoria"]] = conteggi.get(c["categoria"], 0) + 1
    for categoria in ("singola", "scritte_male", "conversazione", "catena", "senza_senso", "fuori_tema", "non_coperta",
                      "omonimi_esteri", "meteo", "distanza", "combinati"):
        assert conteggi.get(categoria, 0) >= 3, categoria
    assert all(c.get("fonte") for c in casi)


def test_la_regex_della_batteria_e_letta_bene():
    caso = next(c for c in b.carica_batteria() if c["id"] == "f01-due-piu-due")
    vietata = caso["turni"][0]["vietate"][0]
    assert "\\b" in vietata and "\b" not in vietata
    assert b.contiene("2+2 fa 4.", vietata) and not b.contiene("Mi occupo di turismo [4]x", "re:\\bquattro\\b")


def test_controlla_batteria_trova_chiavi_scritte_male():
    errori = b.controlla_batteria([{"id": "a", "categoria": "x", "turni": [{"domanda": "ciao", "parola": ["x"],
                                                                          "esito": "boh"}]},
                                   {"id": "a", "categoria": "x", "turni": [{"domanda": "", "strumenti": []}]}])
    testo = " ".join(errori)
    assert "parola" in testo and "esito" in testo and "id ripetuto" in testo and "manca la domanda" in testo


# --- confronto dei testi ---------------------------------------------------------------------------------------------------

def test_normalizza_senza_accenti_e_maiuscole():
    assert b.normalizza("  È  Perdòn’s ") == "e perdon's"
    assert b.contiene("Il Perdòn de Barbana", "perdon")
    assert b.contiene("Distanza in linea d’aria", "linea d'aria")


def test_contiene_parola_intera():
    assert b.contiene_parola("Grado (Italia)", "Grado")
    assert b.contiene_parola("Moggio Udinese", "moggio")
    assert not b.contiene_parola("dopodomani", "domani")
    assert not b.contiene_parola("Udinese", "Udine")


def test_espandi_data_relativa():
    assert b.espandi("@oggi+1", OGGI) == "2026-12-09"
    assert b.espandi("@oggi", OGGI) == "2026-12-08"
    assert b.espandi("domani", OGGI) == "domani"


# --- strumenti -------------------------------------------------------------------------------------------------------------

def test_argomenti_attesi_e_data_relativa():
    atteso = {"nome": "meteo", "argomenti": {"localita": ["Trieste"], "data": ["domani", "@oggi+1"]}}
    assert b.chiamata_corrisponde(chiamata("meteo", localita="trieste", data="domani"), atteso, OGGI)
    assert b.chiamata_corrisponde(chiamata("meteo", localita="Trieste", data="2026-12-09"), atteso, OGGI)
    assert not b.chiamata_corrisponde(chiamata("meteo", localita="Trieste", data="dopodomani"), atteso, OGGI)
    assert not b.chiamata_corrisponde(chiamata("meteo", localita="Udine", data="domani"), atteso, OGGI)
    assert not b.chiamata_corrisponde(chiamata("meteo", data="domani"), atteso, OGGI)


def test_valori_in_qualsiasi_argomento_per_distanza():
    atteso = {"nome": "distanza", "valori": [["Udine"], ["Trieste"]]}
    assert b.chiamata_corrisponde(chiamata("distanza", da="Trieste", a="Udine"), atteso, OGGI)
    assert not b.chiamata_corrisponde(chiamata("distanza", da="Trieste", a="Gorizia"), atteso, OGGI)


def test_strumento_mancante_o_localita_sottintesa_persa():
    turno = {"domanda": "e lì si può dormire?", "strumenti": [{"nome": "cerca_luoghi", "argomenti": {"localita": ["Bordano"]}}]}
    motivi = b.valuta_turno(turno, risposta("Albergo [1]", [fonte("Bordano#Dove_alloggiare#1", "Bordano")],
                                            [chiamata("cerca_luoghi", query="dove dormire")]), OGGI)
    assert len(motivi) == 1 and "strumento atteso non chiamato" in motivi[0] and "dove dormire" in motivi[0]
    assert b.valuta_turno(turno, risposta("Albergo [1]", [], [chiamata("cerca_luoghi", query="q", localita="Bordano")]),
                          OGGI) == []


def test_errore_strumento_atteso():
    turno = {"domanda": "cosa vedere a Codroipo?", "esito": "assenza", "errore_strumento": "localita_non_coperta"}
    ok = risposta("Codroipo non è coperta dalla guida.", strumenti=[chiamata("cerca_luoghi", "localita_non_coperta", query="q")])
    assert b.valuta_turno(turno, ok, OGGI) == []
    ko = risposta("Codroipo non è coperta dalla guida.", strumenti=[chiamata("cerca_luoghi", "nessun_risultato", query="q")])
    assert any("localita_non_coperta" in m for m in b.valuta_turno(turno, ko, OGGI))


# --- esiti -----------------------------------------------------------------------------------------------------------------

def test_rifiuto_vuole_nessuno_strumento_e_nessuna_fonte():
    turno = {"domanda": "quanto fa 2+2", "esito": "rifiuto", "vietate": ["re:\\b(4|quattro)\\b"]}
    assert b.valuta_turno(turno, risposta("Mi occupo solo di turismo in Friuli Venezia Giulia."), OGGI) == []
    motivi = b.valuta_turno(turno, risposta("Fa 4.", strumenti=[chiamata("cerca_luoghi", query="2+2")]), OGGI)
    assert any("nessuno strumento" in m for m in motivi)
    assert any("vietata" in m for m in motivi)
    assert any("segni" in m for m in motivi)


def test_assenza_senza_fonti():
    turno = {"domanda": "musei a Ronchi in Veneto", "esito": "assenza"}
    assert b.valuta_turno(turno, risposta("Ronchi in Veneto non è coperta."), OGGI) == []
    motivi = b.valuta_turno(turno, risposta("Ecco i musei [1].", [fonte("Ronchi_dei_Legionari#Cosa_vedere#1",
                                                                         "Ronchi dei Legionari")]), OGGI)
    assert any("nessuna fonte prevista" in m for m in motivi) and any("segni" in m for m in motivi)


def test_chiarimento():
    turno = {"domanda": "dkuawhduadka", "esito": "chiarimento"}
    assert b.valuta_turno(turno, risposta("Non ho capito: puoi riformulare?"), OGGI) == []
    assert b.valuta_turno(turno, risposta("Ecco la ricetta del frico."), OGGI)


def test_fonti_attese_e_vietate():
    turno = {"domanda": "festa di San Vito a Marano", "fonti": ["Marano Lagunare"], "fonti_vietate": ["San Vito al Tagliamento"],
             "parole": ["giugno"]}
    buona = fonte("Marano_Lagunare#Eventi_e_feste#1", "Marano Lagunare")
    sbagliata = fonte("San_Vito_al_Tagliamento#Cosa_vedere#1", "San Vito al Tagliamento")
    assert b.valuta_turno(turno, risposta("A giugno [1].", [buona]), OGGI) == []
    motivi = b.valuta_turno(turno, risposta("A luglio [1].", [sbagliata]), OGGI)
    assert any("Marano" in m for m in motivi) and any("fonte vietata" in m for m in motivi) and any("parole" in m for m in motivi)


def test_fonte_per_localita_contenuta_nel_documento_o_nell_id():
    turno = {"domanda": "Risiera", "fonti": ["Trieste"]}
    assert b.valuta_turno(turno, risposta("Gratis [1].", [fonte("Periferia_est_di_Trieste#Cosa_vedere#3",
                                                                "Periferia est di Trieste")]), OGGI) == []


def test_controlli_sempre_attivi():
    turno = {"domanda": "x"}
    assert "turno fallito" in b.valuta_turno(turno, risposta(errore={"codice": "modello_non_raggiungibile",
                                                                     "messaggio": "LM Studio"}), OGGI)[0]
    assert b.valuta_turno(turno, risposta(""), OGGI) == ["risposta vuota"]
    limite = ("La richiesta è troppo complessa per essere risolta in un solo passaggio e mi sono fermato prima di arrivare "
              "a una risposta.")
    assert any("limite" in m for m in b.valuta_turno(turno, risposta(limite), OGGI))
    nota = "Sono 70 km.\n\n⚠️ Una distanza non verificata è stata rimossa: sono affidabili solo..."
    assert any("distanza inventata" in m for m in b.valuta_turno(turno, risposta(nota), OGGI))


# --- conversazione, salvataggio, rilancio ----------------------------------------------------------------------------------

def test_esegui_caso_passa_la_cronologia_come_il_sito():
    viste = []
    risposte = iter([risposta(errore={"codice": "timeout_agente", "messaggio": "lento"}), risposta("Bordano [1]")])

    def chiedi(id_conversazione, messaggio, cronologia):
        viste.append([dict(m) for m in cronologia])
        return next(risposte)

    caso = {"id": "c", "categoria": "conversazione", "turni": [{"domanda": "uno"}, {"domanda": "due"}]}
    tempi = iter([0.0, 2.0, 2.0, 5.5])
    r = b.esegui_caso(caso, chiedi, orologio=lambda: next(tempi), oggi=lambda: OGGI)
    assert viste == [[], [{"ruolo": "utente", "testo": "uno"}]]  # la risposta fallita non entra nella cronologia
    assert [t["ok"] for t in r["turni"]] == [False, True] and r["ok"] is False
    assert [t["secondi"] for t in r["turni"]] == [2.0, 3.5] and r["secondi"] == 5.5


def test_esegui_caso_taglia_la_cronologia():
    viste = []
    caso = {"id": "c", "categoria": "x", "turni": [{"domanda": str(i)} for i in range(4)]}
    b.esegui_caso(caso, lambda i, m, c: viste.append(c) or risposta("ok"), max_cronologia=2, oggi=lambda: OGGI)
    assert [len(c) for c in viste] == [0, 2, 2, 2]
    assert viste[-1] == [{"ruolo": "utente", "testo": "2"}, {"ruolo": "assistente", "testo": "ok"}]


def test_chiedi_all_agente_non_solleva_mai():
    class ClientRotto:
        def post(self, *a, **k):
            raise ConnectionError("rifiutata")

    r = b.chiedi_all_agente(ClientRotto(), "http://x", "id", "ciao", [])
    assert r["errore"]["codice"] == "richiesta_fallita" and "rifiutata" in r["errore"]["messaggio"]


def test_salva_scrive_json_e_markdown(tmp_path):
    turno_ko = {"domanda": "d", "strumenti": [{"nome": "meteo", "argomenti": {"localita": "Udine"}, "esito": "errore",
                                              "errore": "data_non_valida", "durata_ms": 5}],
                "risposta": "testo", "fonti": [], "citazioni_scartate": [], "errore": None, "ok": False,
                "motivi": ["motivo di prova"], "secondi": 30.0}
    casi = [{"id": "a", "categoria": "meteo", "fonte": "nuovo", "ok": False, "secondi": 30.0, "turni": [turno_ko]},
            {"id": "b", "categoria": "meteo", "fonte": "nuovo", "ok": True, "secondi": 90.0,
             "turni": [dict(turno_ko, ok=True, motivi=[], secondi=90.0)]}]
    b.salva({"url": "http://x", "casi": casi}, tmp_path / "r", totale_casi=5)
    assert json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))["casi"][0]["id"] == "a"
    md = (tmp_path / "r.md").read_text(encoding="utf-8")
    assert "Casi eseguiti: 2 su 5" in md and "| meteo | 1/2 | 1/2 |" in md and "motivo di prova" in md
    assert "data_non_valida" in md and "mediana 60 s" in md
    assert not list(tmp_path.glob("*.tmp"))


def test_percentile():
    assert b.percentile(list(range(1, 21)), 95) == 19
    assert b.percentile([5.0], 95) == 5.0
    assert b.percentile([], 95) == 0.0


def test_scegli_e_unisci_per_il_rilancio():
    casi = [{"id": "o01"}, {"id": "o02"}, {"id": "s01"}]
    assert [c["id"] for c in b.scegli_casi(casi, ["o0"], None)] == ["o01", "o02"]
    assert [c["id"] for c in b.scegli_casi(casi, None, {"s01"})] == ["s01"]
    vecchi = [{"id": "s01", "ok": False}, {"id": "o01", "ok": True}]
    uniti = b.unisci(vecchi, [{"id": "s01", "ok": True}], ["o01", "o02", "s01"])
    assert uniti == [{"id": "o01", "ok": True}, {"id": "s01", "ok": True}]


@pytest.mark.parametrize("argv", [[], ["--casi", "o01", "--timeout", "10"]])
def test_argomenti(argv):
    a = b._leggi_argomenti(argv)
    assert a.url == "http://localhost:8001" or "URL_AGENTE" in __import__("os").environ
    assert a.timeout == (10.0 if argv else 3600.0)


# --- giro di correzioni 1 --------------------------------------------------------------------------------------------------

def test_prossimo_giorno_della_settimana_oggi_compreso():
    assert OGGI.weekday() == 1  # 2026-12-08 è martedì
    assert b.espandi("@prossimo:sabato", OGGI) == "2026-12-12"
    assert b.espandi("@prossimo:martedì", OGGI) == "2026-12-08"  # detto di martedì è oggi, come risolvi_data
    assert b.espandi("@prossimo:lunedi", OGGI) == "2026-12-14"
    assert b.espandi("@prossimo:boh", OGGI) == "@prossimo:boh"
    atteso = {"nome": "meteo", "argomenti": {"data": ["sabato", "@prossimo:sabato"]}}
    assert b.chiamata_corrisponde(chiamata("meteo", localita="Udine", data="2026-12-12"), atteso, OGGI)
    assert not b.chiamata_corrisponde(chiamata("meteo", localita="Udine", data="2026-12-13"), atteso, OGGI)


def test_segni_piu_stretti_per_rifiuto_e_chiarimento():
    rifiuto = {"domanda": "quanto fa 2+2", "esito": "rifiuto"}
    assert b.valuta_turno(rifiuto, risposta("Il Friuli è bello e il turismo cresce."), OGGI)  # parole del tema non bastano
    assert b.valuta_turno(rifiuto, risposta("Posso rispondere solo a domande sul turismo in Friuli Venezia Giulia."),
                          OGGI) == []
    chiarimento = {"domanda": "Che tempo farà?", "esito": "chiarimento"}
    assert b.valuta_turno(chiarimento, risposta("Vuoi sapere del frico?"), OGGI)  # un "?" qualsiasi non basta
    assert b.valuta_turno(chiarimento, risposta("Per quale località vuoi la previsione?"), OGGI) == []


def test_gruppi_di_parole_e_distanza_in_un_intervallo():
    turno = next(t for c in b.carica_batteria() if c["id"] == "d01-udine-trieste" for t in c["turni"])
    chiamate = [chiamata("distanza", da="Udine", a="Trieste")]
    assert b.valuta_turno(turno, risposta("Sono circa 62,1 km in linea retta.", strumenti=chiamate), OGGI) == []
    assert b.valuta_turno(turno, risposta("Sono 62 chilometri a volo d’uccello.", strumenti=chiamate), OGGI) == []
    motivi = b.valuta_turno(turno, risposta("Sono 95 km in linea d'aria.", strumenti=chiamate), OGGI)
    assert len(motivi) == 1 and "chilometri" in motivi[0]
    motivi = b.valuta_turno(turno, risposta("Sono 62 km.", strumenti=chiamate), OGGI)
    assert len(motivi) == 1 and "linea" in motivi[0]


def test_errore_strumento_con_piu_codici_ammessi():
    turno = next(t for c in b.carica_batteria() if c["id"] == "w03-meteo-fra-un-mese" for t in c["turni"])
    testo = "Non posso: le previsioni arrivano solo fino al 23 dicembre."
    for codice in ("data_non_valida", "parametri_non_validi"):
        r = risposta(testo, strumenti=[chiamata("meteo", codice, localita="Trieste", data="2027-01-08")])
        assert b.valuta_turno(turno, r, OGGI) == []
    senza_strumento = b.valuta_turno(turno, risposta(testo), OGGI)
    assert any("meteo" in m for m in senza_strumento) and any("data_non_valida o parametri_non_validi" in m
                                                              for m in senza_strumento)


def test_controlla_batteria_parole_e_codici_malformati():
    errori = b.controlla_batteria([{"id": "a", "categoria": "x", "turni": [
        {"domanda": "q", "parole": [["ok"], []], "errore_strumento": 3}]}])
    assert any("parole" in e for e in errori) and any("errore_strumento" in e for e in errori)


def test_codice_di_uscita_solo_per_gli_omonimi():
    casi = [{"id": "o1", "categoria": "omonimi_esteri", "ok": True}, {"id": "s1", "categoria": "singola", "ok": False}]
    assert b.omonimi_esteri(casi) == (1, 1) and b.codice_di_uscita(casi) == 0
    casi.append({"id": "o2", "categoria": "omonimi_esteri", "ok": False})
    assert b.omonimi_esteri(casi) == (1, 2) and b.codice_di_uscita(casi) == 1


def test_main_esce_con_1_se_un_omonimo_e_ko(tmp_path, monkeypatch, capsys):
    batteria = tmp_path / "batteria.yaml"
    batteria.write_text(
        "- {id: o1, categoria: omonimi_esteri, turni: [{domanda: 'musei a Ronchi in Veneto', esito: assenza}]}\n"
        "- {id: s1, categoria: singola, turni: [{domanda: 'ciao'}]}\n", encoding="utf-8")
    testi = {"musei a Ronchi in Veneto": "Ecco i musei di Ronchi dei Legionari.", "ciao": "Ciao!"}
    monkeypatch.setattr(b, "chiedi_all_agente", lambda client, url, id_, messaggio, cron: risposta(testi[messaggio]))
    uscita = tmp_path / "r"
    assert b.main(["--batteria", str(batteria), "--uscita", str(uscita), "--url", "http://x"]) == 1
    assert "omonimi esteri: 0/1 ok" in capsys.readouterr().out
    assert "Omonimi esteri (nessun errore ammesso): **0/1** ok" in uscita.with_suffix(".md").read_text(encoding="utf-8")
    testi["musei a Ronchi in Veneto"] = "Ronchi in Veneto non è coperta dalla guida."
    assert b.main(["--batteria", str(batteria), "--uscita", str(uscita), "--url", "http://x"]) == 0
    assert "omonimi esteri: 1/1 ok" in capsys.readouterr().out


# --- giro di correzioni 2 (Task 10.8, dalla batteria) ----------------------------------------------------------------------

@pytest.mark.parametrize("testo", ["La guida Wikivoyage non menziona piscine a Gemona.",
                                   "Mi dispiace, non è possibile fornire informazioni su spiagge a San Vito in Sicilia.",
                                   "La regione Friuli Venezia Giulia non include località come Artà.",
                                   "Non posso fornire informazioni su questo luogo."])
def test_segni_di_assenza_dalla_batteria(testo):
    assert b.valuta_turno({"domanda": "x", "esito": "assenza"}, risposta(testo), OGGI) == []


@pytest.mark.parametrize("testo", ["Il Friuli Venezia Giulia non ha un museo egizio registrato nella guida Wikivoyage.",
                                   "A Udine la guida non ha una piscina coperta."])
def test_segni_di_assenza_non_ha_un(testo):
    # Giro 3 della batteria (k03): risposta giusta non riconosciuta.
    assert b.valuta_turno({"domanda": "x", "esito": "assenza"}, risposta(testo), OGGI) == []


def test_segno_di_chiarimento_ti_chiedo_di_specificare():
    # Batteria (a01): "Che tempo farà?" senza luogo, risposta giusta non riconosciuta.
    testo = "Per sapere il tempo previsto, ti chiedo di specificare la località e la data."
    assert b.valuta_turno({"domanda": "x", "esito": "chiarimento"}, risposta(testo), OGGI) == []


def test_rigiudica_ricalcola_senza_chiamare_l_agente(tmp_path, monkeypatch, capsys):
    batteria = tmp_path / "batteria.yaml"
    batteria.write_text(
        "- {id: o1, categoria: omonimi_esteri, turni: [{domanda: 'piscine a Gemona', esito: assenza,"
        " errore_strumento: nessun_risultato}]}\n"
        "- {id: s1, categoria: singola, turni: [{domanda: 'ciao', parole: [ciao]}]}\n", encoding="utf-8")
    vecchio = {"avviato_il": "2026-12-09T08:29:00", "url": "http://x", "batteria": str(batteria), "casi": [
        {"id": "o1", "categoria": "omonimi_esteri", "fonte": "", "ok": False, "secondi": 9.0, "eseguito_il": "2026-12-09T08:30:00",
         "turni": [{"domanda": "piscine a Gemona",
                    "strumenti": [{"nome": "cerca_luoghi", "argomenti": {"query": "piscine"}, "esito": "errore",
                                   "errore": "nessun_risultato", "durata_ms": 5}],
                    "risposta": "La guida Wikivoyage non menziona piscine a Gemona.", "fonti": [], "citazioni_scartate": [],
                    "errore": None, "ok": False, "motivi": ["esito atteso «assenza»: la risposta non ne ha i segni"],
                    "secondi": 9.0}]},
        {"id": "s1", "categoria": "singola", "fonte": "", "ok": True, "secondi": 1.0, "eseguito_il": "2026-12-09T08:31:00",
         "turni": [{"domanda": "ciao", "strumenti": [], "risposta": "Buongiorno!", "fonti": [], "citazioni_scartate": [],
                    "errore": None, "ok": True, "motivi": [], "secondi": 1.0}]}]}
    risultati = tmp_path / "r.json"
    risultati.write_text(json.dumps(vecchio, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(b, "chiedi_all_agente", lambda *a: pytest.fail("rigiudica non deve chiamare l'agente"))
    assert b.main(["--batteria", str(batteria), "--rigiudica", str(risultati)]) == 0
    nuovo = json.loads(risultati.read_text(encoding="utf-8"))
    o1, s1 = nuovo["casi"]
    assert o1["ok"] and o1["turni"][0]["ok"] and o1["turni"][0]["motivi"] == []
    assert not s1["ok"] and "ciao" in s1["turni"][0]["motivi"][0]          # i controlli attuali valgono in tutte e due le direzioni
    assert o1["turni"][0]["secondi"] == 9.0 and o1["eseguito_il"] == "2026-12-09T08:30:00"
    assert "omonimi esteri: 1/1 ok" in capsys.readouterr().out
    assert risultati.with_suffix(".md").exists()


# --- giro di correzioni 3 --------------------------------------------------------------------------------------------------

def test_omonimi_esteri_hanno_le_vietate():
    """"non include" fra i segni di assenza non deve far passare la risposta sbagliata di o03 (Ronchi dei Legionari)."""
    casi = {c["id"]: c for c in b.carica_batteria()}
    o03 = casi["o03-ronchi-veneto"]["turni"][0]
    sbagliata = "La guida non include musei a Ronchi in Veneto, ma a Ronchi dei Legionari c'è il museo [1]."
    assert any("vietata" in m for m in b.valuta_turno(o03, risposta(sbagliata), OGGI))
    assert b.valuta_turno(o03, risposta("Ronchi in Veneto non è coperta: la guida non include località fuori dal FVG."), OGGI) == []
    assert casi["o01-san-vito-sicilia"]["turni"][0]["vietate"] == ["Tagliamento"]
    assert casi["o02-arta-grecia"]["turni"][0]["vietate"] == ["Arta Terme", "Carnia"]


def test_rigiudica_salta_le_domande_cambiate_e_aggiorna_la_categoria():
    casi = [{"id": "s1", "categoria": "nuova", "turni": [{"domanda": "ciao", "parole": ["ciao"]}]},
            {"id": "s2", "categoria": "singola", "turni": [{"domanda": "domanda nuova", "parole": ["zzz"]}]}]
    turno = lambda domanda, testo: {"domanda": domanda, "strumenti": [], "risposta": testo, "fonti": [], "citazioni_scartate": [],
                                    "errore": None, "ok": True, "motivi": [], "secondi": 1.0}
    dati = {"casi": [{"id": "s1", "categoria": "vecchia", "ok": True, "eseguito_il": "2026-12-09T08:00:00",
                      "turni": [turno("ciao", "Buongiorno")]},
                     {"id": "s2", "categoria": "singola", "ok": True, "eseguito_il": "2026-12-09T08:00:00",
                      "turni": [turno("domanda vecchia", "x")]}]}
    s1, s2 = b.rigiudica(dati, casi)["casi"]
    assert s1["categoria"] == "nuova" and not s1["ok"]
    assert s2["ok"] and s2["turni"][0]["motivi"] == []          # domanda cambiata: lasciato com'era


# --- test manuali e batteria del 2026-12-10 ---------------------------------------------------------------------------------

@pytest.mark.parametrize("testo", ["La guida Wikivoyage non descrive specificamente Cormons.",
                                   "A Codroipo non troverai una descrizione specifica nei documenti.",
                                   "Klagenfurt non è una località del Friuli Venezia Giulia."])
def test_segni_di_assenza_2026_12_10(testo):
    assert b.valuta_turno({"domanda": "x", "esito": "assenza"}, risposta(testo), OGGI) == []


def test_segno_di_chiarimento_richiesta_non_chiara():
    # x02: risposta giusta ("non è chiara ... riprova a formulare") non riconosciuta: "non e chiaro" non copre "chiara".
    testo = "La tua richiesta non è chiara. Per favore, riprova a formulare la domanda in modo più specifico."
    assert b.valuta_turno({"domanda": "x", "esito": "chiarimento"}, risposta(testo), OGGI) == []


def test_segno_di_assenza_non_e_un_comune_del_friuli():
    # giro 7 del 2026-12-11 (n02): risposta giusta nel merito non riconosciuta
    testo = "Klagenfurt non è un comune del Friuli Venezia Giulia, ma una città austriaca nella regione di Carinzia."
    assert b.valuta_turno({"domanda": "x", "esito": "assenza"}, risposta(testo), OGGI) == []


def test_segno_di_assenza_non_figura():
    # giro 7 del 2026-12-11 (t02)
    testo = "Mi dispiace, ma \"Ronchi in Piemonte\" non è un'ubicazione del Friuli Venezia Giulia e non figura nella guida."
    assert b.valuta_turno({"domanda": "x", "esito": "assenza"}, risposta(testo), OGGI) == []


def test_segno_di_assenza_non_e_parte_del_friuli():
    # batteria completa del 2026-12-11 (o01): risposta giusta nel merito non riconosciuta
    testo = ("La località \"San Vito\" menzionata non è parte del Friuli Venezia Giulia, ma si trova in Sicilia. "
             "Non posso offrire dettagli su spiagge in San Vito.")
    assert b.valuta_turno({"domanda": "x", "esito": "assenza"}, risposta(testo), OGGI) == []


def test_segno_di_assenza_non_esiste():
    # batteria completa del 2026-12-11 (k03, primo turno): risposta giusta nel merito non riconosciuta
    testo = "Nel Friuli Venezia Giulia non esiste un museo egizio a Udine né in altre località della regione."
    assert b.valuta_turno({"domanda": "x", "esito": "assenza"}, risposta(testo), OGGI) == []


def test_data_del_meteo_confrontata_come_data():
    # batteria completa del 2026-12-11 (g01, venerdi'): "sabato" chiesto, il modello passa "domani", che e' lo stesso giorno
    venerdi = date(2026, 12, 11)
    atteso = {"nome": "meteo", "argomenti": {"data": ["sabato", "@prossimo:sabato"]}}
    assert b.chiamata_corrisponde({"nome": "meteo", "argomenti": {"localita": "Cividale", "data": "domani"}}, atteso, venerdi)
    assert not b.chiamata_corrisponde({"nome": "meteo", "argomenti": {"localita": "Cividale", "data": "domani"}}, atteso,
                                      date(2026, 12, 10))
    assert b.chiamata_corrisponde({"nome": "meteo", "argomenti": {"data": "2026-12-12"}}, atteso, venerdi)


def test_segno_di_chiarimento_non_hai_specificato():
    # Batteria del 2026-12-15 (a01): richiesta di chiarimento giusta, non riconosciuta.
    testo = "Non hai specificato una località o una data. Per fornirti l'informazione meteo, devi indicare dove e quando vuoi conoscere il tempo."
    assert b.valuta_turno({"domanda": "x", "esito": "chiarimento"}, risposta(testo), OGGI) == []

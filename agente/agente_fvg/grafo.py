"""Il turno dell'agente come grafo di LangGraph (2026-12-16): prima era un ciclo `for` in `ciclo._ciclo`.

Lo stato del grafo sono le variabili del turno (messaggi, strumenti chiamati, fonti, bozza…) più il contatore dei giri.
Ogni giro è una chiamata al modello. Quattro nodi:

    START ──▶ modello ──(chiede strumenti)──▶ strumenti ──▶ modello (o limite, a giri finiti)
                 │
                 └──(risponde a parole)──▶ verifica ──▶ END (risposta finale)
                                              └──(revisione della bozza)──▶ modello (o limite)
    limite ──▶ END: giri finiti; vale la bozza se c'è, altrimenti RISPOSTA_LIMITE.

Il codice dei nodi è quello del `for` di prima, spostato così com'era: stesse correzioni, stesse risposte. Gli helper si
chiamano attraverso il modulo `ciclo` (es. `ciclo._esegui`), dove sono definiti. Nessun checkpointer: lo stato vive solo
durante il turno (la memoria della conversazione arriva dal sito con la cronologia, contratto 2), quindi può contenere
oggetti non serializzabili (client del modello e MCP, registro delle fonti, callback dello streaming).
"""
import json
import time
from datetime import date
from typing import TypedDict

from contratti_fvg.modelli import (ChiamataStrumento, EventoStrumentoFine, EventoStrumentoInizio, EventoTesto, RichiestaChat,
                                   RispostaChat)
from contratti_fvg.strumenti import e_errore
from langgraph.graph import END, START, StateGraph

from agente_fvg import ciclo
from agente_fvg.citazioni import RegistroFonti
from agente_fvg.distanze import km_nel_testo, verifica_distanze
from agente_fvg.frasi import (togli_dettagli_inventati, togli_distanze, togli_nomi_di_strumenti, togli_province,
                              togli_spiegazioni_inventate, togli_strade)
from agente_fvg.modello import ChiamataRichiesta, Modello, RispostaModello
from agente_fvg.orari import SENZA_ORARI, con_giorni_per_esteso, correggi_orari
from agente_fvg.ricerche import ricerca_dimenticata
from agente_fvg.strumenti_mcp import Strumenti


class StatoTurno(TypedDict, total=False):
    # Ingressi del turno (non cambiano)
    richiesta: RichiestaChat
    modello: Modello
    strumenti: Strumenti
    max_iterazioni: int
    oggi: date
    eventi: "ciclo.Eventi | None"
    revisione_bozza: bool
    elenco: list[dict]  # gli strumenti offerti al modello, letti una volta per turno
    nomi_validi: set[str]
    registro: RegistroFonti
    # Contatore: le chiamate al modello fatte finora
    giro: int
    # Ultima risposta del modello e risposta finale del turno (None finché non c'è)
    risposta: RispostaModello | None
    finale: RispostaChat | None
    # Variabili del turno (prima: variabili locali del `for`; il significato è commentato in `ciclo._ciclo`)
    messaggi: list[dict]
    km_ammessi: list[float]
    chiamati: list[ChiamataStrumento]
    passaggi_visti: int
    note_da_riferire: list[str]
    bozza: RispostaChat | None
    residui_bozza: int
    cerca_alla_bozza: bool
    cerca_chiamato: bool
    riprova_chiesta: bool
    testi_strumenti: str
    cerca_senza_luogo: bool
    fuori_guida: list[str]
    localita_non_coperta: str
    localita_cercata: str
    vicina_trovata: bool
    completata: bool
    non_coperta_nel_turno: bool


async def nodo_modello(s: StatoTurno) -> dict:
    """Un giro: una chiamata al modello. Se risponde con luoghi senza aver cercato (A7), la ricerca la chiede il codice."""
    giro, eventi, bozza, richiesta = s["giro"], s["eventi"], s["bozza"], s["richiesta"]

    async def su_testo(pezzo: str) -> None:
        await eventi(EventoTesto(testo=pezzo))

    # La riscrittura non si trasmette: l'interfaccia accoderebbe il testo alla bozza; arriva con l'evento `fine`.
    if eventi is None or bozza is not None:
        risposta = await s["modello"].completa(s["messaggi"], s["elenco"])  # come prima dello streaming
    else:
        risposta = await s["modello"].completa(s["messaggi"], s["elenco"], su_testo=su_testo)

    # A7 (2026-12-14): luoghi proposti senza aver cercato nella guida. La bozza si butta e la ricerca la chiede il codice: succede una
    # volta sola, perché dopo `cerca_luoghi` risulta chiamato.
    if not risposta.chiamate and bozza is None and giro < s["max_iterazioni"] - 1:
        dimenticata = ricerca_dimenticata(richiesta.messaggio, risposta.testo or "", s["chiamati"], bool(richiesta.cronologia))
        if dimenticata is not None:
            ciclo.log.info("Ricerca nella guida aggiunta dal codice: %s", dimenticata["query"])
            risposta = RispostaModello(None, [ChiamataRichiesta("ricerca_aggiunta", "cerca_luoghi", json.dumps(dimenticata, ensure_ascii=False))])
    return {"risposta": risposta, "giro": giro + 1}


async def nodo_verifica(s: StatoTurno) -> dict:
    """Il modello ha risposto senza chiedere strumenti: pulizie e verifiche della risposta. Imposta `finale`, oppure prepara
    la revisione della bozza (un altro giro del modello)."""
    richiesta, strumenti, risposta = s["richiesta"], s["strumenti"], s["risposta"]
    giro = s["giro"] - 1  # l'indice del giro che ha dato questa risposta, come nel `for` di prima
    max_iterazioni, registro, messaggi = s["max_iterazioni"], s["registro"], s["messaggi"]
    chiamati, fuori_guida, km_ammessi = s["chiamati"], s["fuori_guida"], s["km_ammessi"]
    note_da_riferire, testi_strumenti, passaggi_visti = s["note_da_riferire"], s["testi_strumenti"], s["passaggi_visti"]
    bozza, cerca_chiamato = s["bozza"], s["cerca_chiamato"]
    non_coperta_nel_turno = s["non_coperta_nel_turno"]

    if not chiamati:  # ha risposto senza strumenti: se il luogo della domanda è fuori guida lo dice il RAG
        verifica = await ciclo._cerca_il_luogo(richiesta.messaggio, strumenti)
        if verifica is not None:
            chiamati.append(verifica[0])
            fuori_guida.append(verifica[1])
    if chiamati and len(fuori_guida) == len(chiamati):  # solo luoghi fuori guida: risponde il codice
        return {"finale": RispostaChat(risposta=ciclo.risposta_fuori_guida(fuori_guida), fonti=[], strumenti=list(chiamati),
                                       citazioni_scartate=[], errore=None)}
    if (chiamati and not richiesta.cronologia
            and all(x.errore is not None and x.errore.errore == "nessun_risultato" for x in chiamati)):
        # in una conversazione no: l'informazione può essere nei messaggi prima
        return {"finale": RispostaChat(risposta=ciclo.risposta_niente_trovato(chiamati), fonti=[], strumenti=list(chiamati),
                                       citazioni_scartate=[], errore=None)}
    # Distanze e strade inventate: via la frase (o05), prima delle citazioni così le fonti restano quelle del testo
    pulito = togli_distanze(risposta.testo or "", km_ammessi, richiesta.messaggio)
    noti = "\n".join([testi_strumenti, richiesta.messaggio, *(m.testo for m in richiesta.cronologia)])
    # Con passaggi nuovi le risposte di prima non valgono: k03 dava al museo di Tolmezzo l'indirizzo di quello di Udine
    detti_prima = [m.testo for m in richiesta.cronologia if m.ruolo == "utente" or not passaggi_visti]
    noti_del_turno = "\n".join([testi_strumenti, richiesta.messaggio, *detti_prima])
    pulito = togli_dettagli_inventati(togli_province(togli_strade(pulito, noti), noti), noti_del_turno)
    if passaggi_visti:
        pulito = togli_spiegazioni_inventate(pulito, noti_del_turno)
    if pulito != (risposta.testo or ""):
        ciclo.log.info("Tolte frasi con distanze o strade non verificate")
    detto = "\n".join([richiesta.messaggio, *(m.testo for m in richiesta.cronologia)])
    corretto = correggi_orari(pulito, registro.passaggi(), detto) or (SENZA_ORARI if pulito else "")  # s02: orari letti male dal modello
    if corretto != pulito:
        ciclo.log.info("Orari diversi da quelli della guida: messi quelli della guida")
    testo, fonti, scartate = registro.verifica(togli_nomi_di_strumenti(corretto))
    verificato = verifica_distanze(testo, km_ammessi)  # i km devono venire dagli strumenti
    verificato = ciclo._con_le_note(verificato, note_da_riferire)
    if non_coperta_nel_turno:
        verificato = ciclo.senza_esempi_inventati(verificato, testi_strumenti, richiesta.messaggio, s["localita_non_coperta"])
    finale = RispostaChat(risposta=verificato, fonti=fonti, strumenti=list(chiamati),
                          citazioni_scartate=scartate, errore=None)
    problemi = ciclo._problemi_della_bozza(risposta.testo or "", km_ammessi, passaggi_visti, fonti, note_da_riferire)
    problemi += ciclo._altri_problemi(risposta.testo or "", cerca_chiamato, s["riprova_chiesta"], testi_strumenti, bool(chiamati))
    problemi += ciclo._problema_del_seguito(richiesta, cerca_chiamato and s["cerca_senza_luogo"], {f.documento for f in fonti})
    problemi += ciclo._luoghi_proposti_inventati(risposta.testo or "", non_coperta_nel_turno, testi_strumenti, richiesta.messaggio)
    # Giro 7 (o05): la riscrittura può essere peggiore della bozza (via la distanza inventata, ma anche ogni citazione).
    # Contano i problemi che il codice NON corregge da solo (distanze e note le sistemano già le verifiche): se la
    # riscrittura ne ha più della bozza, vale la bozza, già verificata.
    residui = len(ciclo._problemi_residui(problemi))
    # Quarta verifica del revisore: se la bozza non aveva cercato e la riscrittura sì, la bozza non poteva avere i problemi
    # che nascono dai risultati (etichette, siti): vale la riscrittura.
    if bozza is not None and residui > s["residui_bozza"] and not (cerca_chiamato and not s["cerca_alla_bozza"]):
        ciclo.log.info("Riscrittura peggiore della bozza (%d problemi contro %d): vale la bozza", residui, s["residui_bozza"])
        return {"finale": bozza}
    if not s["revisione_bozza"] or bozza is not None or giro == max_iterazioni - 1 or not problemi:
        return {"finale": finale}
    ciclo.log.info("Revisione della bozza: %s", " | ".join(problemi))
    messaggi.append({"role": "assistant", "content": risposta.testo or ""})
    messaggi.append({"role": "user", "content": ciclo.RICHIESTA_REVISIONE + "\n- " + "\n- ".join(problemi)})
    return {"bozza": finale, "residui_bozza": residui, "cerca_alla_bozza": cerca_chiamato, "messaggi": messaggi,
            "chiamati": chiamati, "fuori_guida": fuori_guida}


async def nodo_strumenti(s: StatoTurno) -> dict:
    """Il modello ha chiesto strumenti: li esegue con le correzioni del codice, poi aggiunge gli strumenti dimenticati (g01)."""
    richiesta, strumenti, eventi, risposta = s["richiesta"], s["strumenti"], s["eventi"], s["risposta"]
    nomi_validi, registro, messaggi = s["nomi_validi"], s["registro"], s["messaggi"]
    chiamati, fuori_guida, km_ammessi, note_da_riferire = s["chiamati"], s["fuori_guida"], s["km_ammessi"], s["note_da_riferire"]
    testi_strumenti, passaggi_visti = s["testi_strumenti"], s["passaggi_visti"]
    cerca_chiamato, riprova_chiesta, cerca_senza_luogo = s["cerca_chiamato"], s["riprova_chiesta"], s["cerca_senza_luogo"]
    localita_non_coperta, localita_cercata = s["localita_non_coperta"], s["localita_cercata"]
    vicina_trovata, completata, non_coperta_nel_turno = s["vicina_trovata"], s["completata"], s["non_coperta_nel_turno"]

    chieste = risposta.chiamate
    if sum(c.nome == "meteo" for c in chieste) == 1:  # con più giorni chiesti insieme decide il modello
        chieste = [ciclo._col_giorno_detto(c, richiesta.messaggio, s["oggi"]) for c in chieste]
    chiamate = [await ciclo._con_la_zona(c, richiesta, strumenti) for c in chieste]
    lotti = [chiamate]
    for n, lotto in enumerate(lotti):  # il secondo lotto, se serve, lo aggiunge il codice: gli strumenti dimenticati (g01)
        messaggi.append({
            "role": "assistant", "content": risposta.testo if n == 0 else None,
            "tool_calls": [{"id": c.id, "type": "function",
                            "function": {"name": c.nome, "arguments": c.argomenti_grezzi}}
                           for c in lotto],
        })
        for c in lotto:
            if eventi is not None:
                letti = ciclo._argomenti(c)  # `{}` è valido: si confronta con None, non con la verità
                await eventi(EventoStrumentoInizio(
                    nome=c.nome, argomenti=letti if letti is not None else {"grezzi": c.argomenti_grezzi}))
            inizio = time.perf_counter()
            argomenti, risultato = await ciclo._esegui(c, nomi_validi, strumenti)
            argomenti, risultato = await ciclo._senza_localita_aggiunta(c.nome, argomenti, risultato, richiesta, strumenti)
            if c.nome == "cerca_luoghi":
                argomenti, risultato = await ciclo._aiuta_la_ricerca(argomenti, risultato, richiesta, strumenti)
            risultato, fuori = await ciclo._luogo_fuori_guida(c.nome, argomenti, risultato, richiesta.messaggio, strumenti)
            if fuori:
                fuori_guida.append(fuori)
            durata_ms = int(round((time.perf_counter() - inizio) * 1000))
            testi_strumenti += "\n" + json.dumps(risultato, ensure_ascii=False)
            if c.nome == "cerca_luoghi":
                cerca_chiamato = True
                if not e_errore(risultato) and argomenti.get("localita"):
                    localita_cercata = localita_cercata or str(argomenti["localita"])
                if argomenti.get("localita") or argomenti.get("vicino_a"):
                    cerca_senza_luogo = False
                if e_errore(risultato) and risultato.get("errore") == "localita_non_coperta":
                    testo_errore = str(risultato.get("messaggio", ""))
                    if not any(x in testo_errore for x in ("ripeti la ricerca", "Forse:", "riprova")):
                        non_coperta_nel_turno = True
                        localita_non_coperta = str(argomenti.get("localita") or "")
                elif not e_errore(risultato):
                    non_coperta_nel_turno = False  # una ricerca riuscita dopo: si risponde su quella
                riprova_chiesta = e_errore(risultato) and "ripeti la ricerca" in str(risultato.get("messaggio", ""))
                risultato = registro.etichetta_risultato(risultato)  # il modello vede F1, F2…
                if not e_errore(risultato):
                    risultato = con_giorni_per_esteso(risultato)
                    for passaggio in risultato.get("risultati", []):
                        km_ammessi += km_nel_testo(passaggio.get("testo", ""))
                    passaggi_visti += len(risultato.get("risultati", []))
                    nota = risultato.get("nota") or ""
                    if "non descrive" in nota and nota not in note_da_riferire:
                        note_da_riferire.append(nota)
            if (c.nome == "distanza" and not e_errore(risultato)
                    and isinstance(risultato.get("km"), (int, float))):
                km_ammessi.append(float(risultato["km"]))
                vicina_trovata = vicina_trovata or 0 < float(risultato["km"]) <= ciclo.KM_VICINO
            messaggi.append({"role": "tool", "tool_call_id": c.id,
                             "content": json.dumps(risultato, ensure_ascii=False)})
            if c.nome in nomi_validi:
                chiamati.append(ciclo._registra(c.nome, argomenti, risultato, durata_ms))
            else:
                # Il contratto 2 ammette in `strumenti[].nome` solo gli strumenti previsti: uno inventato
                # dal modello riceve l'errore (così si corregge) ma resta solo nel log.
                ciclo.log.warning("Il modello ha chiesto uno strumento inesistente: %s", c.nome)
            if eventi is not None:
                # Stesso esito ed errore che finiscono in `strumenti` (anche per uno strumento inesistente).
                esito, errore = ciclo._esito(risultato)
                await eventi(EventoStrumentoFine(nome=c.nome, esito=esito, durata_ms=durata_ms, errore=errore))
        if not completata and localita_cercata:
            completata = True
            mancanti = await ciclo._strumenti_dimenticati(richiesta.messaggio, localita_cercata, {c.nome for c in chiamati},
                                                          vicina_trovata, strumenti)
            if mancanti:
                lotti.append(mancanti)

    return {"messaggi": messaggi, "chiamati": chiamati, "fuori_guida": fuori_guida, "km_ammessi": km_ammessi,
            "note_da_riferire": note_da_riferire, "testi_strumenti": testi_strumenti, "passaggi_visti": passaggi_visti,
            "cerca_chiamato": cerca_chiamato, "riprova_chiesta": riprova_chiesta, "cerca_senza_luogo": cerca_senza_luogo,
            "localita_non_coperta": localita_non_coperta, "localita_cercata": localita_cercata,
            "vicina_trovata": vicina_trovata, "completata": completata, "non_coperta_nel_turno": non_coperta_nel_turno}


async def nodo_limite(s: StatoTurno) -> dict:
    """Giri finiti senza una risposta: ci fermiamo noi."""
    if s["bozza"] is not None:  # la riscrittura non è finita in tempo: vale la bozza, già verificata
        return {"finale": s["bozza"]}
    ciclo.log.info("Limite di %d iterazioni raggiunto: risposta controllata", s["max_iterazioni"])
    return {"finale": RispostaChat(risposta=ciclo.RISPOSTA_LIMITE, fonti=[], strumenti=s["chiamati"],
                                   citazioni_scartate=[], errore=None)}


def _giri_rimasti(s: StatoTurno) -> str:
    """Il limite: al massimo `max_iterazioni` giri, cioè chiamate al modello."""
    return "modello" if s["giro"] < s["max_iterazioni"] else "limite"


def _dopo_il_modello(s: StatoTurno) -> str:
    # Condizione di arresto: nessuna chiamata richiesta = risposta da verificare (forse finale).
    # Un eventuale testo accompagnato da chiamate NON è finale (es. "Controllo il meteo").
    return "strumenti" if s["risposta"].chiamate else "verifica"


def _dopo_la_verifica(s: StatoTurno) -> str:
    return END if s["finale"] is not None else _giri_rimasti(s)  # senza finale: revisione della bozza


def costruisci_grafo():
    g = StateGraph(StatoTurno)
    g.add_node("modello", nodo_modello)
    g.add_node("strumenti", nodo_strumenti)
    g.add_node("verifica", nodo_verifica)
    g.add_node("limite", nodo_limite)
    g.add_conditional_edges(START, _giri_rimasti, ["modello", "limite"])
    g.add_conditional_edges("modello", _dopo_il_modello, ["strumenti", "verifica"])
    g.add_conditional_edges("strumenti", _giri_rimasti, ["modello", "limite"])
    g.add_conditional_edges("verifica", _dopo_la_verifica, ["modello", "limite", END])
    g.add_edge("limite", END)
    return g.compile()  # senza checkpointer: lo stato vive solo durante il turno


GRAFO = costruisci_grafo()


def limite_di_ricorsione(max_iterazioni: int) -> int:
    """LangGraph ferma un grafo dopo `recursion_limit` passi; un giro ne usa al massimo due (modello + strumenti o verifica),
    più il limite finale: con 4 × giri + 5 si arriva sempre a `max_iterazioni`, il limite vero resta il nostro."""
    return 4 * max_iterazioni + 5

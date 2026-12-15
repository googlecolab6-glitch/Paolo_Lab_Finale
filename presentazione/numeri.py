"""Numeri delle ultime slide e testi delle loro note, presi dai file dei risultati (valutazione/risultati/)."""
import json
import statistics
from pathlib import Path

R = Path(__file__).parent.parent / "valutazione" / "risultati"


def _casi(nome):
    f = R / f"{nome}.json"
    return json.loads(f.read_text(encoding="utf-8"))["casi"] if f.exists() else []


ridotta, completa = _casi("batteria_ridotta_2026-12-15"), _casi("batteria_integrazione")
rifatti = [c for i in (1, 2) for c in _casi(f"batteria_ridotta_2026-12-15_dopo_c02_{i}")]
turni = [t["secondi"] for c in ridotta for t in c["turni"]]
ok_c02 = sum(c["ok"] for c in rifatti)
V = {
    "ridotta": f"{sum(c['ok'] for c in ridotta)} su {len(ridotta)}",
    "ridotta_nota": "I 5 casi sbagliati il 12 dicembre ora sono giusti; l'unico errore (c02) è stato corretto nel codice"
                    + (f" e poi è risultato giusto {ok_c02} volte su {len(rifatti)}" if rifatti else ""),
    "completa": f"{sum(c['ok'] for c in completa)} su {len(completa)}",
    "manuali": "18 su 21",
    "test_rag": "689", "test_agente": "718", "test_sito": "76",
    "tempo": f"{statistics.median(turni) / 60:.1f} minuti di mediana, al massimo {max(turni) / 60:.1f}".replace(".", ","),
    "date_casi": "15 dicembre",
    "stato_c02": "corretto",
}
N = {
    "casi": "La traccia chiede almeno un caso per ogni tipo di domanda, con richiesta, strumenti, risposta ed esito. Eccoli, eseguiti sul sistema vero. "
            "Sui documenti: il Terrano, con la fonte. Servizio esterno: lo strumento meteo con la parola «domani», che il codice trasforma in data. "
            "Combinato: è la domanda d'esempio della traccia; l'agente cerca a Cividale solo posti al chiuso, controlla il meteo di sabato, cerca una "
            "località vicina e ne calcola la distanza. Senza evidenze: lo dice invece di inventare. Errore di uno strumento: la data è oltre l'orizzonte "
            "delle previsioni e la risposta lo spiega. Ambigua: chiede la località. Fuori ambito: rifiuto motivato. In più, una località fuori regione.",
    "verifiche": "Tre livelli di verifica. Primo: le batterie, script che fanno domande vere all'agente e controllano per ogni turno strumenti, "
                 f"argomenti, parole attese e vietate, fonti. La batteria completa del 12 dicembre: {V['completa']} casi. Dopo le ultime correzioni, una "
                 f"batteria ridotta stanotte su 15 casi scelti fra i più difficili, compresi i 5 sbagliati il 12: {V['ridotta']}; "
                 + V["ridotta_nota"].lower() + ": in quelle due prove però il modello ha cercato da solo, quindi la correzione nuova è "
                 "verificata dai test automatici, non ancora dal modello vero. Secondo: prove a mano dal sito, 18 giuste su 21 al primo colpo. Terzo: i test automatici, "
                 "che non usano né il modello né la rete, con modelli finti che seguono un copione: quasi 1.500 in tutto. "
                 f"Una risposta richiede {V['tempo']}: il tempo è quasi tutto del modello su processore, la ricerca dura meno di un secondo.",
    "limiti": "La traccia chiede di presentare i limiti con riferimento ai casi di prova. Il più importante: un modello piccolo a volte propone "
              "luoghi senza cercarli nella guida (a Grado con la pioggia, ad Aquileia per il pesce); ora se ne accorge il codice e fa partire la "
              "ricerca. Gli orari letti male e la località persa nelle conversazioni lunghe sono corretti e verificati nella batteria di stanotte. "
              "Restano: dettagli inventati senza numeri né citazioni, come «Portorose vicina a Gorizia», che il codice non può riconoscere; "
              "dodici comuni che meteo e distanza non trovano con il loro nome completo, per esempio «Gemona del Friuli», e il rimedio è usare "
              "l'elenco dei 215 comuni che il RAG ha già; la lentezza, che dipende dall'hardware; e la guida stessa, a volte povera o non aggiornata. "
              "Se chiedono come mai il 12 dicembre era 48 su 53 e non di più: i 5 errori erano del modello, e sono proprio i casi rifatti stanotte. Se chiedono perché non un modello più grande: su questo portatile senza GPU un 8B è già al limite dei tempi.",
}

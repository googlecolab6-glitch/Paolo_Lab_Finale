"""Server MCP (Streamable HTTP, endpoint /mcp) con i tre strumenti dell'assistente.

Gli strumenti sono funzioni sincrone: FastMCP le esegue direttamente sul ciclo degli
eventi, quindi durante le chiamate HTTP ai servizi esterni il server resta bloccato. `meteo` (geocoding +
previsione) e `distanza` (due geocoding) fanno due chiamate ciascuno; il timeout di `TIMEOUT_HTTP_S`
(predefinito 5 s) vale per ogni fase di ogni chiamata (connessione, lettura, ...), quindi non è un
limite complessivo. Va bene per un prototipo con un utente alla volta;
se servisse, la correzione sarebbe usare wrapper `async` con `anyio.to_thread.run_sync`.
Ogni chiamata apre il
proprio client HTTP e lo chiude alla fine; qualsiasi eccezione imprevista (ad esempio
dati malformati dal servizio esterno) diventa un errore `errore_interno`, così l'agente
riceve sempre una risposta nel formato concordato.
"""
import os

import httpx
from mcp.server.fastmcp import FastMCP

from contratti_fvg.strumenti import errore_strumento
from strumenti_fvg.cerca_luoghi import cerca_luoghi
from strumenti_fvg.date_relative import oggi_roma
from strumenti_fvg.distanza import distanza
from strumenti_fvg.geocoding import crea_client
from strumenti_fvg.meteo import meteo
from strumenti_fvg.rag import motore_rag

# Porta 8002: la 8001 è dell'agente (contratto 2).
server = FastMCP("strumenti-fvg", host="0.0.0.0", port=8002)


def crea_client_http() -> httpx.Client:
    # Letto a ogni chiamata (non all'import); i test sostituiscono questa funzione.
    return crea_client(float(os.environ.get("TIMEOUT_HTTP_S", "5")))


@server.tool(
    name="cerca_luoghi",
    description=(
        "Cerca nella guida Wikivoyage del Friuli Venezia Giulia passaggi su luoghi, attrazioni, cibo, "
        "eventi e consigli di viaggio. Scrivi «query» come una domanda autonoma e completa: lo strumento "
        "non conosce la conversazione. «localita» è il paese, la città o la zona di cui si parla, non un "
        "museo, un monumento o un locale: passala anche se l'utente non la ripete in questo messaggio (se prima "
        "si parlava di Venzone e ora chiede «c'è qualche festa?», «localita» è Venzone, non la regione). "
        "Se l'utente nomina un luogo preciso (museo, casa, chiesa, locale), mettilo nella «query» e "
        "ometti «localita» (o metti il paese, se lo conosci); per tutta la regione ometti «localita». "
        "«sezione» è facoltativa: per esempio «Cosa vedere», «Cosa fare», «Dove mangiare», "
        "«Dove alloggiare», «Come arrivare»; se non sei sicuro del nome, omettila. Passa «k» (da 1 a 20) "
        "solo se l'utente chiede un numero preciso di risultati: senza, lo strumento sceglie da solo quanti "
        "darne. Metti «al_coperto» a true se piove o se l'utente chiede posti al chiuso: toglie quelli all'aperto. "
        "Se ricevi un errore, leggi il messaggio e riprova correggendo i parametri. Ogni passaggio "
        "ha un «id» e l'URL della fonte."
    ),
)
def strumento_cerca_luoghi(
    query: str, localita: str | None = None, sezione: str | None = None, k: int | None = None,
    al_coperto: bool | None = None,
) -> dict:
    # I modelli piccoli mandano "" (o solo spazi) per dire «nessun filtro»: lo trattiamo come None,
    # altrimenti si otterrebbe localita_non_coperta «La località «»». Qui nel server, così vale
    # anche quando il finto sarà sostituito da rag_fvg.
    localita = localita if localita and localita.strip() else None
    sezione = sezione if sezione and sezione.strip() else None
    try:
        return cerca_luoghi(query, localita, sezione, k, al_coperto)
    except Exception:
        return errore_strumento("errore_interno", "Errore interno durante la ricerca nei documenti.")


@server.tool(
    name="meteo",
    description=(
        "Previsione meteo per una località del Friuli Venezia Giulia. «data» può essere "
        "«oggi», «domani», «dopodomani», un giorno della settimana (es. «sabato») oppure una "
        "data ISO AAAA-MM-GG; sono ammessi solo oggi e i prossimi giorni di previsione. "
        "Dà minima e massima del giorno e, per oggi, anche la temperatura attuale."
    ),
)
def strumento_meteo(localita: str, data: str) -> dict:
    try:
        with crea_client_http() as client:
            return meteo(localita, data, client, oggi_roma())
    except Exception:
        return errore_strumento("errore_interno", "Errore interno durante il recupero del meteo.")


@server.tool(
    name="distanza",
    description=(
        "Distanza in linea d'aria (non percorso stradale) in km tra due località "
        "del Friuli Venezia Giulia."
    ),
)
def strumento_distanza(da: str, a: str) -> dict:
    try:
        with crea_client_http() as client:
            return distanza(da, a, client)
    except Exception:
        return errore_strumento("errore_interno", "Errore interno durante il calcolo della distanza.")


def main() -> None:
    # Con il RAG vero la preparazione (indice e modello) parte subito, in un thread.
    if os.environ.get("CERCA_LUOGHI_FINTO", "1").strip().lower() not in ("1", "true", "si"):
        motore_rag().avvia()
    server.run(transport="streamable-http")

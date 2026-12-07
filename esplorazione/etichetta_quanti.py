"""Task 8.1: scrive `quanti: 1|3` nei set di domande (regola della spec §13.2), una volta sola.

1 = una cosa precisa e gia' nominata (orario, prezzo, come arrivare, recapito, un fatto o un luogo chiamato per nome);
3 = scegliere in una categoria, oppure dubbio. Le domande senza risposta (nessun_risultato, localita_non_coperta,
chiarimento, fuori_ambito) non hanno etichetta. Le etichette vanno approvate dall'utente: i casi dubbi sono elencati
in valutazione/etichette_quanti.md. I file si leggono e scrivono come byte, per non cambiare gli a capo.
"""
import re
import sys
from pathlib import Path

V = Path(__file__).resolve().parent.parent / "valutazione"
UNO = {
    "domande.yaml": {"q08", "q09", "q11", "q14", "q17", "q26", "q27", "q34", "q35", "q37", "q38", "q39"},
    "domande_bozza_2.yaml": {"b01", "b02", "b03", "b04", "b05", "b06", "b08", "b18", "b20", "b27", "b28", "b33", "b34",
                             "b39", "b40"},
    "scheda_5.yaml": {0, 6, 7, 9},            # posizione fra le voci della scheda
    "scheda_6.yaml": {0, 3, 6, 8, 10},
    "conversazioni.yaml": {("c2", 0), ("c2", 1), ("c2", 2), ("c3", 0), ("c3", 1), ("c3", 3), ("c6", 0), ("c6", 3),
                           ("c6", 5), ("c7", 7)},
}
ESITO = "esito: risultati"


def in_linea(riga: str, q: int) -> str:
    return riga.replace(ESITO, f"{ESITO}, quanti: {q}", 1)


def etichetta(nome: str) -> int:
    p = V / nome
    righe = p.read_bytes().decode("utf-8").splitlines(keepends=True)
    if any(re.search(r"\bquanti:", r) for r in righe):
        sys.exit(f"{nome}: etichette gia' presenti")
    uno, nuove, n, conv, turno, id_ = UNO[nome], [], 0, None, -1, None
    for r in righe:
        corpo = r.rstrip("\r\n")
        a_capo = r[len(corpo):]
        m = re.match(r"- \{?id: (\w+)", r)
        if m:
            id_ = m.group(1)
        if nome == "conversazioni.yaml":
            m = re.match(r"- id: (c\d+)", r)
            if m:
                conv, turno = m.group(1), -1
            if r.lstrip().startswith("- {utente:"):
                turno += 1
                if ESITO in r:
                    r = in_linea(r, 1 if (conv, turno) in uno else 3)
        elif nome.startswith("scheda_"):
            if r.startswith("- {domanda:"):
                if ESITO in r:
                    r = in_linea(r, 1 if n in uno else 3)
                n += 1
        elif r.startswith("- {id:") and ESITO in r:
            r = in_linea(r, 1 if id_ in uno else 3)
        elif corpo == "  " + ESITO:
            r = r + f"  quanti: {1 if id_ in uno else 3}{a_capo}"
        nuove.append(r)
    p.write_bytes("".join(nuove).encode("utf-8"))
    return sum(r.count("quanti:") for r in nuove)


if __name__ == "__main__":
    for nome in UNO:
        print(nome, etichetta(nome))

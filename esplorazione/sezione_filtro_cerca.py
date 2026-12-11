"""Rifà nel contenitore mcp le ricerche raccolte da sezione_filtro_raccogli.py, con e senza `sezione` (stdin -> stdout, JSON)."""
import json, sys
from rag_fvg import prodotto
m = prodotto.crea_motore()
out = []
for k, dove in json.load(sys.stdin).items():
    a = json.loads(k)
    try:
        con = m.cerca_luoghi(**a)
        b = {x: y for x, y in a.items() if x != 'sezione'}
        senza = m.cerca_luoghi(**b)
    except Exception as e:
        continue
    f = lambda r: [(v['id'], v['punteggio'], v['sezione']) for v in r.get('risultati', [])]
    out.append({'dove': dove, 'arg': a, 'con': f(con), 'senza': f(senza), 'ignorata': con.get('sezione_ignorata'), 'err': con.get('errore')})
json.dump(out, sys.stdout, ensure_ascii=False)

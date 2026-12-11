"""Batteria completa del 2026-12-11 (c01): quante ricerche con `sezione` nascondono un passaggio molto migliore di un'altra sezione.
Raccoglie le chiamate a cerca_luoghi con sezione dai file di risultati della batteria (argomenti: i .json) e scrive il JSON su stdout;
poi `docker compose cp` di esplorazione/sezione_filtro_cerca.py nel contenitore mcp e `MSYS_NO_PATHCONV=1 docker compose exec -T mcp
python /tmp/sezione_filtro_cerca.py < chiamate.json > esiti.json` rifà ogni ricerca con e senza sezione."""
import json, sys
uniche = {}
for f in sys.argv[1:]:
    d = json.load(open(f, encoding='utf-8'))
    for c in d['casi']:
        for i, t in enumerate(c['turni']):
            for s in t.get('strumenti') or []:
                a = s['argomenti']
                if s['nome'] == 'cerca_luoghi' and a.get('sezione'):
                    a = {k: v for k, v in a.items() if v is not None}
                    uniche.setdefault(json.dumps(a, sort_keys=True, ensure_ascii=False), f"{f.split('/')[-1]}:{c['id']}:t{i}")
json.dump(uniche, sys.stdout, ensure_ascii=False)

"""Copia panel/today (guardado con db_get as_file) a data/today.json, si es válido.
Uso: python3 -I tools/publicar.py ARCHIVO_GUARDADO"""
import json, pathlib, sys
from datetime import datetime

def cargar(ruta):
    texto = pathlib.Path(ruta).read_text(encoding='utf-8')
    candidatos = [texto] + texto.splitlines()
    for c in candidatos:
        try: j = json.loads(c)
        except ValueError: continue
        if isinstance(j, dict):
            d = j.get('data', j)
            if isinstance(d, dict) and 'nba' in d: return d
    sys.exit('ERROR: no encontré el documento del panel en el archivo')

def exigir(ok, msg):
    if not ok: sys.exit('ERROR: ' + msg + '. No se publicó nada.')

destino = pathlib.Path(__file__).resolve().parent.parent / 'data' / 'today.json'
d = cargar(sys.argv[1])
exigir(d.get('v') == 1, 'v debe ser 1')
exigir(isinstance(d.get('dateLabel'), str) and d['dateLabel'], 'falta dateLabel')
nuevo = datetime.fromisoformat(d['updated'])
exigir(nuevo.tzinfo is not None, 'updated necesita zona horaria')
nba = d['nba']
for dia in ('today', 'tomorrow'):
    exigir(isinstance(nba.get(dia), list), 'falta nba.' + dia)
    for g in nba[dia]:
        exigir(all(isinstance(g.get(k), str) for k in ('t', 'a', 'h', 'st')), 'partido NBA incompleto')
        datetime.fromisoformat(g['t'])
        for k in ('sc', 'wp'):
            if g.get(k): exigir(all(type(g[k].get(x)) in (int, float) for x in 'ah'), k + ' inválido')
exigir(isinstance(d.get('hoy', {}).get('events'), list), 'falta hoy.events')
exigir(isinstance(d.get('tabs'), dict), 'falta tabs')
anterior = json.loads(destino.read_text(encoding='utf-8'))
if anterior == d:
    print('SIN CAMBIOS'); sys.exit()
exigir(nuevo >= datetime.fromisoformat(anterior['updated']), 'los datos son más viejos que los publicados')
destino.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print('LISTO', d['updated'])

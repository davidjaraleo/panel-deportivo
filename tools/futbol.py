"""Suma partidos de los equipos europeos a data/futbol.json, si son válidos.
Uso: python3 -I tools/futbol.py ENTRADA.json   (el formato está en tools/futbol-europeo.md)"""
import json, pathlib, sys
from datetime import datetime, timedelta, timezone

LIGA = {'premier': 'arsenal chelsea liverpool mancity manutd', 'laliga': 'madrid barcelona atletico athletic sevilla',
  'seriea': 'juventus inter milan napoli roma como', 'bundesliga': 'bayern dortmund leverkusen leipzig frankfurt',
  'ligue1': 'psg marsella lyon monaco lille'}
EQUIPOS = {e: l for l, es in LIGA.items() for e in es.split()}
COPAS = ('champions',)

def exigir(ok, msg):
    if not ok: sys.exit('ERROR: ' + msg + '. No se guardó nada.')

destino = pathlib.Path(__file__).resolve().parent.parent / 'data' / 'futbol.json'
antes = json.loads(destino.read_text(encoding='utf-8'))
nuevo = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
ahora = datetime.now(timezone(timedelta(hours=-3)))
clave = lambda p: (p[1], p[2], p[3])
partidos = {clave(p): p for p in antes['partidos']}
reg = antes['registro']

for p in nuevo.get('partidos', []):
    exigir(isinstance(p, list) and len(p) in (7, 8), 'cada partido lleva 7 u 8 datos: ' + str(p))
    t, liga, local, visita, st, gl, gv = p[:7]
    exigir(liga in LIGA or liga in COPAS, 'liga desconocida: ' + str(p))
    exigir(isinstance(t, str) and t.endswith('-03:00'), 'la hora va en ISO con -03:00: ' + str(p))
    f = datetime.fromisoformat(t)
    exigir(st in ('prog', 'vivo', 'final'), 'estado desconocido: ' + str(p))
    exigir(st == 'prog' or all(type(g) is int and 0 <= g < 20 for g in (gl, gv)), 'falta el marcador: ' + str(p))
    exigir(st != 'final' or f < ahora, 'un partido final no puede ser futuro: ' + str(p))
    mios = [e for e in (local, visita) if e in EQUIPOS]
    exigir(mios, 'ningún equipo del catálogo: ' + str(p))
    exigir(all(EQUIPOS[e] == liga for e in mios) or liga in COPAS, 'el equipo no juega esa liga: ' + str(p))
    viejo = partidos.get(clave(p))
    if viejo and viejo[4] == 'final' and st != 'final': continue
    partidos[clave(p)] = p
    if st == 'final' and liga in LIGA:
        for e, dif in ((local, gl - gv), (visita, gv - gl)):
            r = reg.get(e)
            if not r or t[:10] <= r['desde'] or t[:10] in [u[0] for u in r['ult']]: continue
            r['ult'].append([t[:10], 'W' if dif > 0 else 'L' if dif < 0 else 'D'])
            r['ult'].sort()

tabla = dict(antes['tabla'])
for e, v in (nuevo.get('tabla') or {}).items():
    exigir(e in EQUIPOS and isinstance(v, list) and len(v) == 5 and all(type(x) is int for x in v), 'tabla inválida: ' + e)
    exigir(v[4] <= v[1] * 3 + v[2], 'los puntos no cierran: ' + e)   # puede haber quitas de puntos
    tabla[e] = v

faltan, forma = [], {}
for e, r in reg.items():
    while len(r['ult']) > 8:
        r['base']['WDL'.index(r['ult'].pop(0)[1])] += 1
    c = [r['base'][i] + sum(u[1] == x for u in r['ult']) for i, x in enumerate('WDL')]
    if e in tabla and any(tabla[e][i + 1] > c[i] for i in range(3)): faltan.append(e); continue
    if len(r['ult']) >= 5: forma[e] = [u[1] for u in r['ult'][-5:]]

quedan, fin = [], dict.fromkeys(EQUIPOS, 0)
for p in sorted(partidos.values(), key=lambda p: p[0], reverse=True):
    f = datetime.fromisoformat(p[0])
    if p[4] == 'final':
        mios = [e for e in p[2:4] if e in EQUIPOS]
        if any(fin[e] < 2 for e in mios): quedan.append(p)
        for e in mios: fin[e] += 1
    elif f > ahora - timedelta(hours=30): quedan.append(p)
    else: print('AVISO: sin resultado, se quitó', p[2], 'vs', p[3], p[0][:10])

d = {'v': 1, 'updated': ahora.isoformat(timespec='seconds'), 'partidos': quedan[::-1], 'tabla': tabla, 'forma': forma, 'registro': reg}
if faltan: print('AVISO: faltan resultados de liga de', ', '.join(faltan), '(no se muestran sus últimos 5)')
lineas = lambda o: '{\n' + ',\n'.join(' ' + json.dumps(k) + ': ' + (('[\n  ' + ',\n  '.join(json.dumps(p, ensure_ascii=False) for p in v) + '\n ]') if k == 'partidos' else json.dumps(v, ensure_ascii=False)) for k, v in o.items()) + '\n}\n'
destino.write_text(lineas(d), encoding='utf-8')
print('LISTO', d['updated'], len(d['partidos']), 'partidos')

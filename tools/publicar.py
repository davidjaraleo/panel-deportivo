"""Copia panel/today (guardado con db_get as_file) a data/today.json, si es válido.
Uso: python3 -I tools/publicar.py ARCHIVO_GUARDADO [--sumar "2026-12-26 CHA 111 ATL 107"]...

Además arma los últimos 5 resultados de cada equipo (nba.form y forma) con un registro
que viaja dentro de today.json (registro). --sumar agrega un partido NBA terminado que falte:
fecha argentina, visitante, puntos, local, puntos."""
import json, pathlib, re, sys
from datetime import datetime, timedelta

NICK = dict(ATL='Hawks', BKN='Nets', BOS='Celtics', CHA='Hornets', CHI='Bulls', CLE='Cavaliers', DEN='Nuggets', DET='Pistons',
  GSW='Warriors', HOU='Rockets', IND='Pacers', LAC='Clippers', LAL='Lakers', MEM='Grizzlies', MIA='Heat', MIL='Bucks',
  MIN='Timberwolves', NOP='Pelicans', NYK='Knicks', OKC='Thunder', ORL='Magic', PHI='76ers', PHX='Suns', POR='Trail Blazers',
  SAC='Kings', DAL='Mavericks', SAS='Spurs', TOR='Raptors', UTA='Jazz', WAS='Wizards')
CODIGO = {v.lower(): k for k, v in NICK.items()}
CODIGO.update({'sixers': 'PHI', 'cavs': 'CLE', 'wolves': 'MIN', 'blazers': 'POR', 'mavs': 'DAL'})
FUTBOL = {'river': r'\bRiver\b', 'moron': 'Morón', 'madrid': 'Real Madrid', 'como': r'\bComo\b'}
MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()

def dia_del_panel(d):
    m = re.search(r'(\d+) de (\w+) de (\d{4})', d['dateLabel'])
    if m and m[2].lower() in MESES:
        return datetime(int(m[3]), MESES.index(m[2].lower()) + 1, int(m[1]))
    return datetime.fromisoformat(d['updated']).replace(tzinfo=None)

def gano(g, c):
    return (g[2] > g[4]) == (g[1] == c)

def armar_nba(d, reg, sumar):
    """reg = {base: {COD: [g, p]}, partidos: [[fecha, visitante, pts, local, pts]]}; devuelve equipos con resultados faltantes."""
    ps = reg['partidos']
    vistos = {(g[0][:10], frozenset((g[1], g[3]))) for g in ps}
    def agregar(f, a, pa, h, ph):
        clave = (f[:10], frozenset((a, h)))
        if a in NICK and h in NICK and a != h and pa != ph and clave not in vistos:
            vistos.add(clave); ps.append([f, a, pa, h, ph])
    for g in d['nba']['today']:
        if g['st'] == 'final' and g.get('sc'): agregar(g['t'][:16], g['a'], g['sc']['a'], g['h'], g['sc']['h'])
    ayer = (dia_del_panel(d) - timedelta(days=1)).strftime('%Y-%m-%d')
    for y in d['nba'].get('yesterday') or []:
        m = re.match(r'\s*(\d+)\s*[-–]\s*(\d+)\s+(vs|en)\s+(.+?)\s*$', str(y.get('x', '')))
        rival = m and CODIGO.get(m[4].lower())
        if not rival: continue
        yo, el = int(m[1]), int(m[2])
        if (yo > el) != (y.get('r') == 'W'): continue
        if m[3] == 'vs': agregar(ayer + 'T23:59', rival, el, y['c'], yo)
        else: agregar(ayer + 'T23:59', y['c'], yo, rival, el)
    for x in sumar:
        f, a, pa, h, ph = x.split(); agregar(f + 'T23:59', a, int(pa), h, int(ph))
    ps.sort(key=lambda g: g[0])
    tabla = {r['c']: (r['w'], r['l']) for l in (d['nba'].get('stand') or {}).values() for r in l}
    form, faltan = {}, []
    for c in NICK:
        mios = [gano(g, c) for g in ps if c in (g[1], g[3])]
        b = reg['base'].get(c, [0, 0])
        w, l = b[0] + sum(mios), b[1] + len(mios) - sum(mios)
        if c in tabla and (tabla[c][0] > w or tabla[c][1] > l): faltan.append(c); continue
        if len(mios) >= 5: form[c] = ['W' if x else 'L' for x in mios[-5:]]
    d['nba']['form'] = form
    # se guardan los últimos 8 de cada equipo; lo que sale pasa a la base
    cuenta, quedan = dict.fromkeys(NICK, 0), []
    for g in reversed(ps):
        if cuenta[g[1]] < 8 or cuenta[g[3]] < 8: quedan.append(g)
        else:
            for c in (g[1], g[3]): reg['base'].setdefault(c, [0, 0])[0 if gano(g, c) else 1] += 1
        cuenta[g[1]] += 1; cuenta[g[3]] += 1
    reg['partidos'] = quedan[::-1]
    return faltan

def armar_futbol(d, reg):
    """reg = {equipo: [[fecha, 'W'|'D'|'L']]}, todas las competencias; los penales cuentan como empate."""
    evs = list(d['hoy']['events'])
    for s in d['tabs'].get('futbol') or []: evs += s.get('items') or []
    for e in evs:
        if e.get('k') != 'ev' or e.get('sport') != 'fut' or e.get('st') != 'final': continue
        lados = re.split(r'\s+vs\.?\s+', str(e.get('title', '')))
        m = re.match(r'\s*(\d+)\s*[-–]\s*(\d+)', str(e.get('res', '')))
        if len(lados) != 2 or not m or not e.get('t'): continue
        dif = int(m[1]) - int(m[2])
        for eq, pat in FUTBOL.items():
            for i in (0, 1):
                if re.search(pat, lados[i]):
                    x = dif if i == 0 else -dif
                    lista = reg.setdefault(eq, [])
                    if e['t'][:10] not in [r[0] for r in lista]:
                        lista.append([e['t'][:10], 'W' if x > 0 else 'L' if x < 0 else 'D'])
                        lista.sort(); del lista[:-8]
    d['forma'] = {k: [r[1] for r in v[-5:]] for k, v in reg.items() if len(v) >= 5}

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
reg = json.loads(json.dumps(anterior.get('registro') or {'nba': {'base': {}, 'partidos': []}, 'futbol': {}}))
sumar = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == '--sumar']
faltan = armar_nba(d, reg['nba'], sumar)
armar_futbol(d, reg['futbol'])
d['registro'] = reg
if faltan: print('AVISO: faltan resultados NBA de', ', '.join(faltan), '(no se muestran sus últimos 5)')
if anterior == d:
    print('SIN CAMBIOS'); sys.exit()
exigir(nuevo >= datetime.fromisoformat(anterior['updated']), 'los datos son más viejos que los publicados')
destino.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print('LISTO', d['updated'])

# Fútbol europeo: cómo se actualizan los datos

La app lee `data/futbol.json`. No se edita a mano: se arma un archivo de entrada y lo suma `tools/futbol.py`.

## Pasos
1. Con `fetch_sports_data` pedir `scores` y `standings` de `epl`, `la_liga`, `serie_a`, `bundesliga` y `ligue_1`, sin indicar equipo; y `scores` de `champions_league`.
2. Escribir un JSON de entrada fuera del repositorio con los partidos de los equipos del catálogo:
   todos los terminados y en juego que traiga la fuente y todos los programados. No importa repetir los que ya estaban.
3. Correr `python3 -I tools/futbol.py ENTRADA.json`.

## Entrada
```
{"partidos": [
  ["2026-12-26T17:00:00-03:00", "premier", "Newcastle", "mancity", "final", 1, 2],
  ["2026-12-29T17:15:00-03:00", "premier", "Everton", "mancity", "prog", null, null, "ESPN / Disney+"]],
 "tabla": {"mancity": [2, 10, 4, 3, 34]}}
```
- Partido: hora argentina (la fuente la da en `local_start`), liga, local, visitante, estado (`prog`, `vivo`, `final`), goles del local, goles del visitante y, solo si se verificó para Argentina, el canal.
- Tabla: puesto, ganados, empatados, perdidos, puntos. Si un equipo está jugando en ese momento, no incluirlo en la tabla.
- Los rivales que no están en el catálogo van con su nombre corto en español ("Newcastle", "Celta", "Colonia").
- Los partidos con fecha sin confirmar (`date_confirmed: false`) no se cargan.

## Catálogo (usar siempre estos códigos)
- `premier`: arsenal, chelsea, liverpool, mancity, manutd
- `laliga`: madrid (Real Madrid), barcelona, atletico, athletic (Bilbao), sevilla
- `seriea`: juventus, inter, milan, napoli, roma, como
- `bundesliga`: bayern, dortmund, leverkusen, leipzig, frankfurt
- `ligue1`: psg, marsella, lyon, monaco, lille
- `champions`: los mismos equipos cuando juegan la Champions

## Avisos
- `faltan resultados de liga de X`: pedir `scores` de esa liga con `team` X, agregar a la entrada los partidos terminados que falten y volver a correrlo.
- `ERROR`: corregir la entrada. Nunca inventar un resultado, un horario ni un canal.

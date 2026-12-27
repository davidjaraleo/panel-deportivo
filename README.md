# Mi panel deportivo (beta)

App web instalable. No necesita compilación: se publica tal cual con GitHub Pages.

- `index.html`: la app
- `data/today.json`: los datos del día; es lo único que cambia en cada actualización
- `sw.js`: uso sin conexión
- `manifest.webmanifest`, `icons/`, `fonts/`: instalación y aspecto
- `tools/publicar.py`: valida y publica los datos, y arma los últimos 5 resultados de cada equipo
- `data/futbol.json`, `tools/futbol.py`, `tools/futbol-europeo.md`: datos de los equipos europeos y cómo se actualizan

// Red primero; si no hay conexión (o tarda más de 5 s), usa la última copia guardada.
const CACHE = 'panel-v2';
const FILES = ['./', 'manifest.webmanifest', 'data/today.json', 'data/futbol.json', 'icons/icon-192.png',
  'fonts/barlow-400.woff2', 'fonts/barlow-500.woff2', 'fonts/barlow-600.woff2',
  'fonts/barlow-condensed-500.woff2', 'fonts/barlow-condensed-600.woff2', 'fonts/barlow-condensed-700.woff2'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('panel-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  e.respondWith(answer(e.request, e.request.mode === 'navigate' ? './' : e.request));
});
async function answer(req, key) {
  const cache = await caches.open(CACHE);
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 5000);
  try {
    const res = await fetch(req.url, { cache: 'no-cache', signal: ctl.signal });
    if (!res.ok) throw new Error(res.status);
    await cache.put(key, res.clone());
    return res;
  } catch (err) {
    const hit = await cache.match(key, { ignoreSearch: true, ignoreVary: true });
    if (!hit) return Response.error();
    const h = new Headers(hit.headers);
    h.set('x-saved-copy', '1');
    return new Response(hit.body, { status: 200, headers: h });
  } finally { clearTimeout(timer); }
}

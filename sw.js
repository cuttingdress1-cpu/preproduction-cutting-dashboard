// Service worker: selalu ambil versi terbaru dari internet (network-first).
// Cache hanya dipakai kalau sedang offline. Data (Cloudflare & Google Sheets) tidak di-cache.
const CACHE = 'cutting-monitor-v4';
const CORE = ['./', './index.html', './manifest.json', './icon-192.png', './icon-512.png'];
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE)).catch(() => {})); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const req = e.request; const url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin) return;
  // simpan tanpa query (?v=...) supaya cache tidak menumpuk tiap pengecekan versi
  const key = new Request(url.origin + url.pathname);
  e.respondWith(fetch(req, { cache: 'no-store' }).then(res => {
    if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(key, copy)).catch(() => {}); }
    return res;
  }).catch(() => caches.match(key).then(r => r || caches.match('./index.html'))));
});

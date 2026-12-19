// Lets the published page open without a connection after the first visit.
// The network comes first, so updates show up at once; the cache covers being offline or slow.
const CACHE = "odmiana-drill-v1";
const FILES = ["./", "index.html", "manifest.webmanifest", "icon-180.png", "icon-192.png", "icon-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  // Other projects on the same github.io address share this cache storage: touch only our own.
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith("odmiana-drill-") && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;
  const fresh = fetch(e.request).then(async r => {
    if (r.ok) await (await caches.open(CACHE)).put(e.request, r.clone());
    return r;
  });
  e.waitUntil(fresh.catch(() => {}));
  const saved = () => caches.open(CACHE).then(c => c.match(e.request, {ignoreSearch: true}));
  const slow = new Promise(done => setTimeout(done, 3000)).then(saved);
  e.respondWith(Promise.race([fresh, slow.then(r => r || fresh)]).catch(async () => (await saved()) || Response.error()));
});

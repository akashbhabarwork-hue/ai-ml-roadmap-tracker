// Service worker for the web version: the app opens offline, and Python for the Code lab
// is kept after its first download.
// - The app's own files: network first, so a new version shows on the next load; the cached copy when offline.
// - Pyodide (Python) from jsDelivr: cache first. Its address has the version in it, so a cached file never goes stale.
// - Everything else (Google Drive, AI providers, YouTube): straight to the network, never cached.
const VERSION = "rt-2.3.0";
const APP_CACHE = `${VERSION}-app`;
const PY_CACHE = "rt-pyodide";
const CORE = ["./", "index.html", "styles.css", "app.js", "config.js", "manifest.webmanifest", "icons/icon-192.png", "plans/ai-ml-12-week.json"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(APP_CACHE).then((c) => Promise.all(CORE.map((u) => c.add(u).catch(() => {})))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== APP_CACHE && k !== PY_CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin === self.location.origin) {
    e.respondWith((async () => {
      try {
        const res = await fetch(req);
        if (res.ok && res.type === "basic") (await caches.open(APP_CACHE)).put(req, res.clone());
        return res;
      } catch {
        const hit = await caches.match(req, { ignoreSearch: true });
        if (hit) return hit;
        if (req.mode === "navigate") return (await caches.match("index.html")) || Response.error();
        return Response.error();
      }
    })());
    return;
  }
  if (url.hostname === "cdn.jsdelivr.net" && url.pathname.startsWith("/pyodide/")) {
    e.respondWith((async () => {
      const cache = await caches.open(PY_CACHE);
      const hit = await cache.match(req);
      if (hit) return hit;
      const res = await fetch(req);
      if (res.ok) cache.put(req, res.clone());
      return res;
    })());
  }
});

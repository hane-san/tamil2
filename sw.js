const CACHE_NAME = "tamil2-launcher-20261219-02";
const APP_FILES = [
  "./",
  "./index.html",
  "./textbook.html",
  "./app-icon.png",
  "./manifest-v50.webmanifest",
  "./tamil/",
  "./tamil/index.html",
  "./tamil/cards.json?v=20261219-01",
  "./nepali/",
  "./nepali/index.html",
  "./nepali/cards.json?v=20261205-01",
  "./russian/",
  "./russian/index.html",
  "./russian/cards.json?v=20261205-01",
  "./indonesian/",
  "./indonesian/index.html",
  "./indonesian/cards.json?v=20261205-01",
  "./tamil-telugu/",
  "./tamil-telugu/index.html",
  "./tamil-telugu/cards.json?v=20261214-02"
];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(APP_FILES)));
  self.skipWaiting();
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(key => key.startsWith("tamil2-") && key !== CACHE_NAME).map(key => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  if (event.request.method !== "GET") return;
  if (event.request.mode === "navigate") {
    event.respondWith(
      fetch(event.request)
        .then(response => {
          const copy = response.clone();
          if (response.ok) caches.open(CACHE_NAME).then(cache => cache.put(event.request, copy));
          return response;
        })
        .catch(async () => (await caches.match(event.request, { ignoreSearch: true })) || new Response(
          '<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>通信を確認してください</title><body><h1>このページはまだ保存されていません</h1><p>通信を確認して、再読み込みしてください。</p></body></html>',
          { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } }
        ))
    );
    return;
  }
  // Lesson fragments explicitly request a fresh copy. Versioned assets must
  // also keep their query string so a previous release cannot shadow this one.
  if (event.request.cache === "no-store") {
    event.respondWith(fetch(event.request));
    return;
  }
  event.respondWith(
    caches.match(event.request).then(cached => cached || fetch(event.request).then(response => {
      const copy = response.clone();
      if (response.ok) caches.open(CACHE_NAME).then(cache => cache.put(event.request, copy));
      return response;
    }))
  );
});

const CACHE_NAME = "tamil2-launcher-20261205-08";
const APP_FILES = [
  "./",
  "./index.html",
  "./textbook.html",
  "./styles-v28.css",
  "./styles-supplements-v46.css",
  "./styles-ui-v48.css",
  "./styles-practice-v49.css",
  "./styles-compact-v51.css",
  "./tamil-core-v30.js",
  "./reference-v30.js",
  "./lesson01-v30.js",
  "./lesson02-v30.js",
  "./lesson03-v31.js",
  "./lesson04-v31.js",
  "./lesson05-v32.js",
  "./lesson06-v32.js",
  "./lesson07-v33.js",
  "./lesson08-v33.js",
  "./lesson09-v35.js",
  "./lesson10-v35.js",
  "./lesson11-v36.js",
  "./lesson12-v36.js",
  "./lesson13-v37.js",
  "./lesson14-v37.js",
  "./lesson15-v38.js",
  "./lesson16-v38.js",
  "./lesson17-v39.js",
  "./lesson18-v39.js",
  "./lesson19-v40.js",
  "./lesson20-v40.js",
  "./pedagogy-v34.js",
  "./clarity-v41.js",
  "./practice-v49.js",
  "./reading-v31.js",
  "./curriculum-v41.js",
  "./audio-shell-v48.js",
  "./app-v28.js",
  "./supplement-preview-loader-v48.js",
  "./supplements-v42.js",
  "./supplementA-v42.js",
  "./supplementB-v42.js",
  "./supplementC-v43.js",
  "./supplementD-v43.js",
  "./supplementE-v44.js",
  "./supplementF-v44.js",
  "./supplementG-v45.js",
  "./supplementH-v45.js",
  "./supplementH-clarity-v45.js",
  "./copy-polish-v47.js",
  "./supplement-ui-v42.js",
  "./supplement-app-v46.js",
  "./ui-controls-v48.js",
  "./practice-ui-v51.js",
  "./app-icon.png",
  "./manifest-v50.webmanifest",
  "./nepali/",
  "./nepali/index.html",
  "./nepali/cards.json?v=20261205-01",
  "./russian/",
  "./russian/index.html",
  "./russian/cards.json?v=20261205-01",
  "./indonesian/",
  "./indonesian/index.html",
  "./indonesian/cards.json?v=20261205-01"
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

// Nomos One — Service Worker (offline shell)
// v2: η μετάβαση σε Vite άλλαξε τις διαδρομές των assets (/static -> /assets). Νέο όνομα = ο
// παλιός service worker σβήνει την παλιά cache στο activate, ώστε να μη μείνουν παλιά shell.
// v3: η σελίδα ζητείται πρώτα από το δίκτυο. Πριν ερχόταν από την cache, και μετά από κάθε αναβάθμιση
// ο browser έδειχνε την παλιά οθόνη ώσπου να αλλάξει αυτό το όνομα.
const CACHE = "nomos-one-v3";
const APP_SHELL = [
  "/",
  "/manifest.json",
  "/nomos-logo.png",
  "/letterhead-logo.png",
  "/favicon.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(APP_SHELL)).catch(() => {})
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  // Never cache API calls, ούτε τη σελίδα του πελάτη: το token είναι μέσα στη διαδρομή
  if (url.pathname.startsWith("/api/") || url.pathname.startsWith("/portal/") || url.pathname.startsWith("/stripe/")) {
    return;
  }
  // Σελίδες: πρώτα το δίκτυο· χωρίς σύνδεση, το τελευταίο κέλυφος που φορτώθηκε.
  // no-cache: ο browser κρατά και δικό του αντίγραφο της σελίδας, που αλλιώς το θεωρεί φρέσκο για ώρες ή μέρες.
  if (event.request.mode === "navigate") {
    event.respondWith(
      fetch(event.request, { cache: "no-cache" }).then((res) => {
        if (res.ok && url.pathname === "/") {
          const clone = res.clone();
          caches.open(CACHE).then((cache) => cache.put("/", clone));
        }
        return res;
      }).catch(() => caches.match("/"))
    );
    return;
  }
  // Cache-first for static assets, network fallback
  event.respondWith(
    caches.match(event.request).then((cached) => {
      if (cached) return cached;
      return fetch(event.request).then((res) => {
        if (res.ok && event.request.method === "GET" && url.origin === self.location.origin) {
          const clone = res.clone();
          caches.open(CACHE).then((cache) => cache.put(event.request, clone));
        }
        return res;
      }).catch(() => cached);
    })
  );
});

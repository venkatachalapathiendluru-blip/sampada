const CACHE_NAME = "edr-properties-shell-v1";

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET" || new URL(event.request.url).origin !== self.location.origin) return;
  event.respondWith(fetch(event.request).catch(() => caches.match(event.request)));
});

self.addEventListener("message", (event) => {
  if (event.data?.type === "CLEAR_EDR_CACHE") event.waitUntil(caches.delete(CACHE_NAME));
});

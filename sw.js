const CACHE_NAME = "current-affairs-bd-v11";
const CORE = ["./", "./index.html", "./archive.html", "./data/archive.json", "./data/current_affairs.json", "./data/current_affairs_watch.json", "./manifest.webmanifest", "./icon.svg"];
const STORE_URL = new URL("./data/store.json", self.registration.scope).href;
const AFFAIRS_URL = new URL("./data/current_affairs.json", self.registration.scope).href;
const AFFAIRS_WATCH_URL = new URL("./data/current_affairs_watch.json", self.registration.scope).href;

self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    await cache.addAll(CORE);
    // Pre-cache the shared edition when online. Failure here must not block installation.
    try {
      const response = await fetch(STORE_URL, { cache: "no-cache" });
      if (response.ok) await cache.put(STORE_URL, response);
    } catch (_) {}
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(
        keys.filter(key => key.startsWith("current-affairs-bd-") && key !== CACHE_NAME)
          .map(key => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  const isStore = url.pathname.endsWith("/data/store.json");
  const isCurrentAffairs = url.pathname.endsWith("/data/current_affairs.json");
  const isNavigation = request.mode === "navigate";

  // The historical archive must be network-first so scheduled publications appear promptly.
  const isArchiveData = url.pathname.endsWith("/data/archive.json");
  if (isArchiveData) {
    event.respondWith(
      fetch(request, { cache: "no-store" }).then(async response => {
        if (response.ok) {
          const cache = await caches.open(CACHE_NAME);
          await cache.put(request, response.clone());
        }
        return response;
      }).catch(async () => (await caches.match(request)) || Response.error())
    );
    return;
  }

  const isAffairsWatch = url.pathname.endsWith("/data/current_affairs_watch.json");
  if (isAffairsWatch) {
    event.respondWith(
      fetch(request, { cache: "no-store" }).then(async response => {
        if (response.ok) {
          const cache = await caches.open(CACHE_NAME);
          await cache.put(AFFAIRS_WATCH_URL, response.clone());
        }
        return response;
      }).catch(async () => (await caches.match(AFFAIRS_WATCH_URL)) || Response.error())
    );
    return;
  }

  if (isCurrentAffairs) {
    event.respondWith(
      fetch(request, { cache: "no-store" }).then(async response => {
        if (response.ok) {
          const cache = await caches.open(CACHE_NAME);
          await cache.put(AFFAIRS_URL, response.clone());
        }
        return response;
      }).catch(async () => (await caches.match(AFFAIRS_URL)) || Response.error())
    );
    return;
  }

  if (isStore) {
    event.respondWith(
      fetch(request, { cache: "no-cache" }).then(async response => {
        if (response.ok) {
          const cache = await caches.open(CACHE_NAME);
          await cache.put(STORE_URL, response.clone());
        }
        return response;
      }).catch(async () => (await caches.match(STORE_URL)) || Response.error())
    );
    return;
  }

  if (isNavigation) {
    event.respondWith(
      fetch(request, { cache: "no-cache" }).then(async response => {
        if (response.ok) {
          const cache = await caches.open(CACHE_NAME);
          await cache.put(request, response.clone());
        }
        return response;
      }).catch(async () =>
        (await caches.match(request)) ||
        (await caches.match("./index.html")) ||
        (await caches.match("./")) ||
        Response.error()
      )
    );
    return;
  }

  event.respondWith(
    caches.match(request).then(cached => cached || fetch(request).then(async response => {
      if (response.ok) {
        const cache = await caches.open(CACHE_NAME);
        await cache.put(request, response.clone());
      }
      return response;
    }))
  );
});

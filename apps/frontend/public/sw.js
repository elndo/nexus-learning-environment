const SHELL_CACHE = 'nexus-shell-v1';
const PACK_CACHE = 'nexus-packs-v1';
const ALLOWED_CACHES = new Set([SHELL_CACHE, PACK_CACHE]);

const SHELL_URLS = ['/', '/manifest.webmanifest', '/nexus-icon.svg'];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then((cache) => cache.addAll(SHELL_URLS)).catch(() => undefined),
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys.map((key) => {
            if (!ALLOWED_CACHES.has(key)) {
              return caches.delete(key);
            }
            return Promise.resolve(false);
          }),
        ),
      )
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('message', (event) => {
  if (!event.data || typeof event.data !== 'object') return;
  if (event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
  if (event.data.type === 'CLEAR_PACK_CACHES') {
    event.waitUntil(caches.delete(PACK_CACHE));
  }
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Never cache authenticated, personal, or admin API endpoints.
  if (url.pathname.startsWith('/api/')) {
    if (url.pathname.startsWith('/api/offline/packs/')) {
      event.respondWith(
        caches.open(PACK_CACHE).then(async (cache) => {
          const cached = await cache.match(req);
          if (cached) return cached;
          return fetch(req);
        }),
      );
    }
    return;
  }

  // Network-first for HTML navigation, cache-first for versioned static assets.
  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req)
        .then((resp) => {
          const clone = resp.clone();
          caches.open(SHELL_CACHE).then((cache) => cache.put('/', clone)).catch(() => undefined);
          return resp;
        })
        .catch(() => caches.match('/') || Response.error()),
    );
    return;
  }

  if (url.pathname.startsWith('/assets/') || SHELL_URLS.includes(url.pathname)) {
    event.respondWith(
      caches.open(SHELL_CACHE).then(async (cache) => {
        const cached = await cache.match(req);
        if (cached) return cached;
        const resp = await fetch(req);
        if (resp.ok) {
          cache.put(req, resp.clone()).catch(() => undefined);
        }
        return resp;
      }),
    );
  }
});

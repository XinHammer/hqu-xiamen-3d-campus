// V10.1 updates runtime bundle with night signage illumination (Admin Tower rooftop glowing「華僑大學」,
// South/West Gate & Library warm gold inscriptions) and night skylight specular fix.
// Preserve ALL 13 cached V4 hero GLBs + LOD0 shell in MODEL_CACHE_NAME across activations with zero re-download!
const CACHE_NAME = 'hqu-campus-v10.1';
const MODEL_CACHE_NAME = 'hqu-campus-models-v7.0';
const V95_UPDATED_MODEL_RE = /\/models\/v7\/(campus_lod0_shell|hero_academic_labs_v4)(_clay)?\.glb$/;

function isSupersededV95Model(url) {
  return V95_UPDATED_MODEL_RE.test(url.pathname) && url.searchParams.get('v') !== '9.5';
}

self.addEventListener('install', (event) => {
  event.waitUntil(self.skipWaiting());
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      const oldKeys = keys.filter((k) => k !== CACHE_NAME && k !== MODEL_CACHE_NAME && k.startsWith('hqu-campus-'));
      // Migrate immutable /models/v7/* responses from previous caches (skipping superseded V9.5 models)
      const modelCache = await caches.open(MODEL_CACHE_NAME);
      for (const oldKey of oldKeys) {
        try {
          const oldCache = await caches.open(oldKey);
          const reqs = await oldCache.keys();
          for (const req of reqs) {
            const u = new URL(req.url);
            if (isV7ModelRequest(u) && !isSupersededV95Model(u)) {
              const existing = await modelCache.match(req);
              if (!existing) {
                const resp = await oldCache.match(req);
                if (resp) await modelCache.put(req, resp);
              }
            }
          }
        } catch {
          // Keep the old store if a quota error interrupted model migration.
          continue;
        }
        await caches.delete(oldKey);
      }
      // Prune only old versions of campus_lod0_shell & hero_academic_labs_v4 from MODEL_CACHE_NAME
      try {
        const cachedModelReqs = await modelCache.keys();
        for (const req of cachedModelReqs) {
          const u = new URL(req.url);
          if (isSupersededV95Model(u)) {
            await modelCache.delete(req);
          }
        }
      } catch {
        // Ignore cache cleanup errors on restricted storage
      }
      await self.clients.claim();
    })(),
  );
});

function isHtmlRequest(request, url) {
  if (request.mode === 'navigate') return true;
  const p = url.pathname;
  return p === '/' || p.endsWith('.html');
}

function isV7ModelRequest(url) {
  return url.pathname.includes('/models/v7/');
}

function isImmutableCacheFirst(url) {
  const p = url.pathname;
  const v = url.searchParams.get('v');
  if (isV7ModelRequest(url)) return true;
  if (p.includes('/assets/')) return true;
  if (p.includes('/draco/')) return true;
  if ((p.includes('/models/') || p.includes('/data/') || p.includes('/textures/')) && v) {
    return true;
  }
  return false;
}

async function isNoCacheClient(clientId) {
  if (!clientId) return false;
  try {
    const client = await self.clients.get(clientId);
    if (!client || !client.url) return false;
    return new URL(client.url).searchParams.get('nocache') === '1';
  } catch {
    return false;
  }
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.endsWith('/sw.js')) return;

  // Direct ?nocache=1 bypass on navigation or resource request
  if (url.searchParams.get('nocache') === '1') return;

  if (isHtmlRequest(request, url)) {
    // Network-First for HTML pages so new releases take effect immediately
    event.respondWith(
      fetch(request)
        .then((response) => {
          if (response && response.ok && response.type === 'basic') {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(request, copy)).catch(() => {});
          }
          return response;
        })
        .catch(() => caches.match(request)),
    );
    return;
  }

  if (isImmutableCacheFirst(url)) {
    const targetCacheName = isV7ModelRequest(url) ? MODEL_CACHE_NAME : CACHE_NAME;
    event.respondWith(
      (async () => {
        if (await isNoCacheClient(event.clientId)) {
          return fetch(request, { cache: 'no-store' });
        }
        const cache = await caches.open(targetCacheName);
        const cached = await cache.match(request);
        if (cached) {
          return cached;
        }
        const response = await fetch(request);
        if (response && response.ok && response.type === 'basic') {
          try {
            await cache.put(request, response.clone());
          } catch {
            // Ignore quota errors on very restricted mobile storage
          }
        }
        return response;
      })(),
    );
  }
});

// The service worker. scripts/build-sw.mjs fills in the three values below.
const VERSION = '__VERSION__';
const GAME = ['__GAME__'];
const FILES = { __FILES__: '' };
const SHELL = `deepwonder-game-${VERSION}`;
const siteCache = (id) => `deepwonder-site-${id}`;
const at = (f) => new URL(f, self.registration.scope).href;
const nameOf = (url) => url.split(/[?#]/)[0].slice(self.registration.scope.length);

self.addEventListener('install', (e) => {
  e.waitUntil(
    (async () => {
      const cache = await caches.open(SHELL);
      // Files with a hash in their name never change, so copy them from the older version when possible.
      const todo = [...GAME];
      const work = async () => {
        for (let f = todo.pop(); f; f = todo.pop()) {
          const old = f.startsWith('assets/') && (await caches.match(at(f)));
          const r = old || (await fetch(at(f), { cache: 'no-cache' }));
          if (!r.ok) throw new Error(f);
          await cache.put(at(f), r);
        }
      };
      await Promise.all(Array.from({ length: 6 }, work));
    })(),
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    (async () => {
      for (const name of await caches.keys())
        if (name.startsWith('deepwonder-game-') && name !== SHELL) await caches.delete(name);
      // Remove files that changed. The Dive Site is marked as not ready until it is visited again.
      for (const name of await caches.keys()) {
        if (!name.startsWith('deepwonder-site-') && !name.startsWith('deepwonder-voice-')) continue;
        const cache = await caches.open(name);
        for (const r of await cache.keys()) {
          const f = nameOf(r.url);
          if (f === 'ready') continue;
          const kept = (await cache.match(r))?.headers.get('x-version');
          if (f in FILES && kept !== FILES[f]) {
            await cache.delete(r);
            await cache.delete(at('ready'));
          }
        }
      }
      await self.clients.claim();
    })(),
  );
});

/** Keeps files in a cache of their own, and marks it as ready when none is missing. */
async function keep(name, files) {
  const cache = await caches.open(name);
  const todo = files.filter((f) => f in FILES || f.startsWith('thumbs/'));
  let failed = 0;
  const work = async () => {
    for (let f = todo.pop(); f; f = todo.pop()) {
      const old = await cache.match(at(f));
      if (old && old.headers.get('x-version') === (FILES[f] ?? '')) continue;
      try {
        // These files are kept here, so a second copy in the browser's own cache would only waste space.
        const r = await fetch(at(f), { cache: 'no-store' });
        if (r.status !== 200) throw new Error(f);
        const headers = new Headers(r.headers);
        headers.set('x-version', FILES[f] ?? '');
        headers.delete('content-encoding');
        headers.delete('content-length');
        await cache.put(at(f), new Response(await r.blob(), { headers }));
      } catch {
        failed++;
      }
    }
  };
  await Promise.all([work(), work(), work(), work()]);
  if (!failed) await cache.put(at('ready'), new Response(VERSION));
}
self.addEventListener('message', (e) => {
  const m = e.data ?? {};
  // The page asks for this only on the Boat, so an update never interrupts a Dive.
  if (m.type === 'use') self.skipWaiting();
  // One voice at a time. The voice of the language before is only in the way.
  if (m.type === 'voice' && /^[a-z]{2}$/.test(m.language))
    e.waitUntil(
      (async () => {
        const mine = `deepwonder-voice-${m.language}`;
        for (const name of await caches.keys())
          if (name.startsWith('deepwonder-voice-') && name !== mine) await caches.delete(name);
        await keep(
          mine,
          Object.keys(FILES).filter((f) =>
            // Bedtime mode and bedtime stories must work offline, even the first time.
            new RegExp(`^audio/${m.language}/(core|act-F98|act-F188)\\.`).test(f),
          ),
        );
      })(),
    );
  if (m.type === 'keep' && /^[a-z0-9-]+$/.test(m.site) && Array.isArray(m.files))
    e.waitUntil(
      keep(
        siteCache(m.site),
        m.files.filter((f) => typeof f === 'string'),
      ),
    );
});

self.addEventListener('fetch', (e) => {
  const { request } = e;
  if (request.method !== 'GET' || !request.url.startsWith(self.registration.scope)) return;
  e.respondWith(
    (async () => {
      // Only the game itself opens from here. The pages about Creatures come from the network.
      const page = request.mode === 'navigate' && ['', 'index.html'].includes(nameOf(request.url));
      const game = await (
        await caches.open(SHELL)
      ).match(page ? at('index.html') : request.url, {
        ignoreSearch: true,
      });
      if (game) return game;
      const f = nameOf(request.url);
      const kept = await caches.match(request.url, { ignoreSearch: true });
      if (kept && (!(f in FILES) || kept.headers.get('x-version') === FILES[f])) return kept;
      return fetch(request);
    })(),
  );
});

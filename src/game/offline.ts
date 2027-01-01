import { SITES, creaturesAt } from '../content';
import { animalsAt } from '../content/life';
import { animalPack } from '../content/spoken';
import { look } from '../world/looks';
import soundsJson from '../../content/sounds.json';

const has = () =>
  typeof caches !== 'undefined' && typeof navigator !== 'undefined' && !!navigator.serviceWorker?.controller;
const nameFor = (site: string) => `deepwonder-site-${site}`;

/** Dive Sites that are fully kept on this device. */
export async function savedSites(): Promise<string[]> {
  if (!has()) return [];
  const out: string[] = [];
  for (const s of SITES)
    if (await caches.has(nameFor(s.id))) {
      const c = await caches.open(nameFor(s.id));
      if (await c.match(new URL('ready', document.baseURI).href)) out.push(s.id);
    }
  return out;
}
/** The animals that this device can show with no connection, for each saved Dive Site. A Dive then chooses from these. */
export const savedAnimals = new Map<string, ReadonlySet<string>>();
/** Every Dive saves its own Cast, so what can be met with no connection grows with each one. */
async function findSavedAnimals(site: string) {
  if (!has() || !(await caches.has(nameFor(site)))) return;
  const files = new Set((await (await caches.open(nameFor(site))).keys()).map((r) => r.url));
  const kept = (f: string) => files.has(new URL(f, document.baseURI).href);
  savedAnimals.set(
    site,
    new Set(
      [...creaturesAt(site), ...animalsAt(site)]
        .map((a) => a.id)
        .filter((id) => [0, 1, 2].every((l) => kept(`models/${look(id).model ?? id}.lod${l}.glb`))),
    ),
  );
}
/** A Dive Site can be opened when there is a connection, or when it has been saved. */
export async function isReady(site: string) {
  await findSavedAnimals(site);
  return navigator.onLine || (await savedSites()).includes(site);
}
/** Every file that one Dive needs, beyond the game itself. The size check counts the same list. */
export const diveFiles = (site: string, creatures: string[], models: string[], language: string) => [
  ...models.flatMap((m) => [0, 1, 2].map((l) => `models/${m}.lod${l}.glb`)),
  // The pictures are small, and the Logbook shows all of them.
  ...creaturesAt(site).map((c) => `thumbs/${c.id}.webp`),
  // A swarm of Supporting Life is drawn with small pictures too.
  ...animalsAt(site)
    .filter((l) => l.look.crowd)
    .map((l) => `thumbs/${l.id}.webp`),
  ...soundsJson
    .filter((s) => s.creature !== null && creatures.includes(s.creature))
    .map((s) => (s.file.startsWith('sounds/') ? s.file : `sounds/${s.file}`)),
  ...[site, 'core', ...creatures.map(animalPack)].flatMap((p) => [
    `audio/${language}/${p}.json`,
    `audio/${language}/${p}.mp3s`,
  ]),
];
/** Asks the service worker to keep everything this Dive needs, so that its Cast can be met again with no connection. */
export function keepDive(site: string, creatures: string[], models: string[], language: string) {
  const worker = typeof navigator === 'undefined' ? undefined : navigator.serviceWorker;
  if (!worker) return;
  const ask = () =>
    worker.controller?.postMessage({
      type: 'keep',
      site,
      files: diveFiles(site, creatures, models, language),
    });
  if (worker.controller) ask();
  // On the very first visit the worker is still copying the game. It is asked as soon as it is ready.
  else worker.addEventListener('controllerchange', ask, { once: true });
}
/** Keeps the Captain's voice for offline play, in the chosen language only. */
export function keepVoice(language: string) {
  const worker = typeof navigator === 'undefined' ? undefined : navigator.serviceWorker;
  if (!worker) return;
  const ask = () => worker.controller?.postMessage({ type: 'voice', language });
  ask();
  // A new worker has not been asked yet.
  worker.addEventListener('controllerchange', ask);
  return () => worker.removeEventListener('controllerchange', ask);
}
/** Keeps the Player's own Avatar, for the Boat and for Dives. The lightest version of every part is always kept. */
export function keepAvatar(files: string[]) {
  navigator.serviceWorker?.controller?.postMessage({ type: 'keep', site: 'avatar', files });
}
export const forgetSite = (site: string) => caches.delete(nameFor(site));

/** A new version waits until no Dive is running. It never interrupts one. */
export function startOffline(whenUpdateReady: (apply: () => void) => void) {
  if (!('serviceWorker' in navigator) || !import.meta.env.PROD) return;
  // A Dive can start from more than one page, so what is saved has to be known before any of them opens.
  const findAll = () => void Promise.all(SITES.map((s) => findSavedAnimals(s.id)));
  findAll();
  addEventListener('offline', findAll);
  void navigator.serviceWorker
    .register(`${import.meta.env.BASE_URL}sw.js`)
    .then((r) => {
      const offer = (w: ServiceWorker | null) => {
        if (!w) return;
        const check = () => {
          if (w.state === 'installed' && navigator.serviceWorker.controller)
            whenUpdateReady(() => w.postMessage({ type: 'use' }));
        };
        check();
        w.addEventListener('statechange', check);
      };
      offer(r.waiting);
      r.addEventListener('updatefound', () => offer(r.installing));
    })
    .catch(() => undefined);
}

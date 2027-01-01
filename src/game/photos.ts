import type { Photo } from './save';

/** Photos are kept in IndexedDB on this device and are never sent anywhere. */
const open = () =>
  new Promise<IDBDatabase>((resolve, reject) => {
    const r = indexedDB.open('deepwonder', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('photos', { keyPath: 'key' });
    r.onsuccess = () => resolve(r.result);
    r.onerror = () => reject(r.error ?? new Error('storage'));
  });
type Row = Photo & { key: string; owner: string };

async function run<T>(mode: IDBTransactionMode, f: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const db = await open();
  try {
    return await new Promise<T>((resolve, reject) => {
      const tx = db.transaction('photos', mode);
      const r = f(tx.objectStore('photos'));
      tx.oncomplete = () => resolve(r.result);
      tx.onerror = () => reject(tx.error ?? new Error('storage'));
      tx.onabort = () => reject(tx.error ?? new Error('storage'));
    });
  } finally {
    db.close();
  }
}
export const listPhotos = async (owner: string): Promise<Photo[]> => {
  try {
    const rows = (await run('readonly', (s) => s.getAll())) as Row[];
    return rows.filter((r) => r.owner === owner).sort((a, b) => b.taken - a.taken);
  } catch {
    return [];
  }
};
export const addPhoto = async (owner: string, p: Photo) => {
  await run('readwrite', (s) => s.put({ ...p, owner, key: `${owner}/${p.id}` }));
};
export const removePhoto = async (owner: string, id: string) => {
  await run('readwrite', (s) => s.delete(`${owner}/${id}`));
};
export async function removeAllPhotos(owner: string) {
  for (const p of await listPhotos(owner)) await removePhoto(owner, p.id);
}
export async function storageUse() {
  const e = await navigator.storage?.estimate?.();
  if (!e?.quota) return null;
  return { used: e.usage ?? 0, quota: e.quota, nearlyFull: (e.usage ?? 0) / e.quota > 0.85 };
}

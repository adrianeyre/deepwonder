/** Clips from Dives, kept in their own database on this device. They are never sent anywhere. */
export interface ClipInfo {
  /** The Profile that the clip belongs to. */
  owner: string;
  site: string;
  creature?: string | null;
  seconds: number;
}
export interface Clip extends ClipInfo {
  id: string;
  taken: number;
  size: number;
  blob: Blob;
}
export const CLIP_BYTES = 60_000_000;
const open = () =>
  new Promise<IDBDatabase>((resolve, reject) => {
    const r = indexedDB.open('deepwonder-clips', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('clips', { keyPath: 'id' });
    r.onsuccess = () => resolve(r.result);
    r.onerror = () => reject(r.error ?? new Error('storage'));
  });
async function run<T>(mode: IDBTransactionMode, f: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const db = await open();
  try {
    return await new Promise<T>((resolve, reject) => {
      const tx = db.transaction('clips', mode);
      const r = f(tx.objectStore('clips'));
      tx.oncomplete = () => resolve(r.result);
      tx.onerror = () => reject(tx.error ?? new Error('storage'));
      tx.onabort = () => reject(tx.error ?? new Error('storage'));
    });
  } finally {
    db.close();
  }
}
export async function listClips(owner: string): Promise<Clip[]> {
  try {
    const rows = (await run('readonly', (s) => s.getAll())) as Clip[];
    return rows.filter((c) => c.owner === owner).sort((a, b) => a.taken - b.taken);
  } catch {
    return [];
  }
}
/** Keeps a clip. Gives its id, or null when there is no room for it. */
export async function saveClip(blob: Blob, info: ClipInfo): Promise<string | null> {
  if (!blob.size || blob.size > CLIP_BYTES) return null;
  const id = crypto.randomUUID().slice(0, 12);
  try {
    await run('readwrite', (s) => s.put({ ...info, id, taken: Date.now(), size: blob.size, blob }));
    return id;
  } catch {
    return null;
  }
}
export const removeClip = (id: string) => run('readwrite', (s) => s.delete(id)).then(() => undefined);
/** For when a Profile is deleted. */
export async function removeAllClips(owner: string) {
  for (const c of await listClips(owner)) await removeClip(c.id);
}

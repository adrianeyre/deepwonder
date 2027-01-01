import { useSyncExternalStore } from 'react';

/** A screen this small is a phone. Dives need more room, so the phone version leads with the Logbook and games. */
const query = '(max-width: 600px), (max-height: 430px)';
const watch = (f: () => void) => {
  const m = matchMedia(query);
  m.addEventListener('change', f);
  return () => m.removeEventListener('change', f);
};
export const usePhone = () => useSyncExternalStore(watch, () => matchMedia(query).matches);

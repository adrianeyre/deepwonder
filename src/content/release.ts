import release from '../../content/release.json';
import reviews from '../../content/reviews.json';
import { PREVIEW, SHOWN, WAITING } from 'virtual:release';

const number = (r: string) => {
  const [a, b] = r.split('.').map(Number);
  return a * 1000 + b;
};
/** Whether something from this release is shown. Without a release, it is not ready for anybody. */
export const upTo = (r: string | null | undefined) => !!r && number(r) <= number(SHOWN);
const features = release.features as Record<string, string | null>;
/** Whether a feature is in this build, for example has('F43'). Later ones are left out without a word. */
export const has = (feature: string) => upTo(features[feature]);
/** The release of a Creature that came later than its Dive Site. */
export const creatureRelease = (id: string) => (release.creatures as Record<string, string>)[id];
/** Whether a Creature has a page that nobody has checked yet. Until somebody does, it is Supporting Life. */
export const waits = (id: string) => WAITING.includes(id);
/** Whether an expert, and not only the owner, has reviewed a Creature's Facts. */
export const reviewed = (id: string) =>
  (reviews as Record<string, { expert?: boolean } | undefined>)[id]?.expert === true;
export { PREVIEW };

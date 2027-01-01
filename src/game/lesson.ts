import { creature, type Site } from '../content';

/** What a teacher's link chose. It lasts until the page is closed, and is never saved. */
export const lesson = { site: null as string | null, creature: null as string | null };
/** How deep, in metres, the Creature in the link begins to appear. */
const shallowest = () => (lesson.creature ? creature(lesson.creature).behaviour.depth[0] : 0);
/**
 * A Dive Site from a teacher's link is open to the whole class, as deep as the Creature that they are looking for.
 * Nobody's Depth Rating changes.
 */
export const lessonRating = (s: Site) => {
  if (lesson.site !== s.id) return 0;
  return Math.max(s.needsRating, shallowest() >= 1000 ? 4000 : 0);
};
/** The way to explore that can reach the Creature in the link. */
export const lessonWay = (s: Site) =>
  shallowest() > 40 && s.ways.includes('submarine') ? 'submarine' : s.ways[0];

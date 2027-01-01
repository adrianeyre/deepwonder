import type { Creature, Question } from '../content/schema';
import { rng } from '../sim/math';

export interface Asked {
  creature: string;
  question: Question;
}
/** Three to five questions, only about Creatures already Scanned. */
export function makeQuiz(
  creatures: Creature[],
  scanned: string[],
  seed: number,
  recent: string[] = [],
): Asked[] {
  const r = rng(seed);
  const pool = creatures
    .filter((c) => scanned.includes(c.id))
    .flatMap((c) => c.quiz.map((question) => ({ creature: c.id, question })));
  for (let i = pool.length - 1; i > 0; i--) {
    const j = Math.floor(r() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }
  pool.sort((a, b) => Number(recent.includes(b.creature)) - Number(recent.includes(a.creature)));
  const n = Math.min(5, pool.length);
  return n < 3 ? [] : pool.slice(0, n);
}

import type { Text } from './schema';
import wordsJson from '../../content/words.json';

/** Words worth collecting, with a meaning at both reading levels. */
export interface GlossaryWord {
  id: string;
  word: string;
  /** How to say it. */
  say: string;
  meaning: Text;
}
export const WORDS = wordsJson as GlossaryWord[];
/** What is read aloud for a word: the word itself, and then its meaning. */
export const spokenWord = (w: GlossaryWord): Text[] => [{ easy: w.word, full: w.word }, w.meaning];

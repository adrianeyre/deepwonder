import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const { homepage, version } = JSON.parse(
  readFileSync(fileURLToPath(new URL('../package.json', import.meta.url)), 'utf8'),
);
/** The address that search engines and shared links use. It always ends with a slash. */
export const SITE = homepage.replace(/\/*$/, '/');
export const VERSION = version;

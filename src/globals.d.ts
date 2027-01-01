/** The version in package.json, which a release sets. */
declare const __APP_VERSION__: string;
/** What this build shows, from scripts/release-content.mjs. */
declare module 'virtual:release' {
  /** The latest release that is shown. */
  export const SHOWN: string;
  export const PREVIEW: boolean;
  /** Creatures whose Facts nobody has checked yet, by id. Until somebody does, they are Supporting Life. */
  export const WAITING: readonly string[];
}

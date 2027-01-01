import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import pkg from './package.json' with { type: 'json' };
import { DIST, PREVIEW, ROBOTS, SHOWN, counts, waiting } from './scripts/release-content.mjs';

const release = {
  name: 'release',
  resolveId: (id: string) => (id === 'virtual:release' ? '\0virtual:release' : undefined),
  load: (id: string) =>
    id === '\0virtual:release'
      ? `export const SHOWN = ${JSON.stringify(SHOWN)}; export const PREVIEW = ${PREVIEW}; export const WAITING = ${JSON.stringify(waiting())};`
      : undefined,
};

export default defineConfig({
  base: './',
  plugins: [
    react(),
    release,
    // Search engines and shared links need whole addresses.
    {
      name: 'site-address',
      transformIndexHtml: (html) => {
        const n = counts();
        return html
          .replaceAll('%SITE%', pkg.homepage)
          .replaceAll('%ROBOTS%', ROBOTS)
          .replaceAll('%SITES%', String(n.sites))
          .replaceAll('%CREATURES%', String(n.creatures));
      },
    },
  ],
  define: { __APP_VERSION__: JSON.stringify(pkg.version) },
  build: {
    outDir: DIST,
    target: 'es2022',
    chunkSizeWarningLimit: 1500,
    assetsInlineLimit: 0,
    // The tour is the script of the "How it works" page. scripts/build-pages.mjs writes the page around it.
    rolldownOptions: { input: { index: 'index.html', tour: 'src/tour/main.tsx' } },
  },
  test: {
    environment: 'node',
    // Some tests follow animals for ten minutes or more of a Dive, which takes a slow CI machine up to a minute.
    testTimeout: 120_000,
    include: ['tests/unit/**/*.test.{ts,tsx}'],
  },
});

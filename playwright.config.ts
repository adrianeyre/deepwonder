import { defineConfig, devices } from '@playwright/test';

const port = Number(process.env.PORT ?? 4173);
/** Another server can be tested instead, for example the live site. */
const live = process.env.SITE_URL;
// No sound ever comes out of the machine that runs the tests.
const quiet = ['--mute-audio'];
const metal =
  process.platform === 'darwin' ? ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] : [];

export default defineConfig({
  testDir: 'tests/e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? 2 : 4,
  timeout: 90_000,
  expect: { timeout: 15_000 },
  reporter: process.env.CI ? [['github'], ['list']] : 'list',
  use: {
    baseURL: live ?? `http://localhost:${port}/`,
    trace: 'on-first-retry',
    viewport: { width: 1024, height: 700 },
  },
  webServer: live
    ? undefined
    : {
        command: `node node_modules/vite/bin/vite.js preview --port ${port} --strictPort`,
        port,
        reuseExistingServer: !process.env.CI,
      },
  projects: [
    {
      name: 'chromium',
      testIgnore: /touch/,
      use: { browserName: 'chromium', launchOptions: { args: [...quiet, ...metal] } },
    },
    {
      name: 'tablet',
      testMatch: /(touch|core)\.spec/,
      use: {
        ...devices['Galaxy Tab S4 landscape'],
        launchOptions: { args: [...quiet, ...metal] },
      },
    },
    {
      name: 'firefox',
      testMatch: /core\.spec/,
      use: {
        browserName: 'firefox',
        // Without a graphics card, Firefox draws 3D only on a screen. CI gives it a virtual one with Xvfb.
        headless: !process.env.DISPLAY,
        launchOptions: { firefoxUserPrefs: { 'media.volume_scale': '0.0', 'webgl.force-enabled': true } },
      },
    },
    { name: 'webkit', testMatch: /core\.spec/, use: { browserName: 'webkit' } },
  ],
});

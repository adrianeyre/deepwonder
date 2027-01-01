import { board, dive, expect, open, test } from './game';

test('the footer opens each page in a window and gives the focus back', async ({ page }) => {
  await page.goto('./');
  const footer = page.getByRole('contentinfo');
  const design = footer.getByRole('link', { name: /Website design/ });
  await expect(design).toHaveAttribute('href', 'https://github.com/adrianeyre/deepwonder');
  await expect(design).toHaveAttribute('target', '_blank');
  for (const [button, title, words] of [
    [/^Version: \d+\.\d+\.\d+/, 'What has changed', /\d+\.\d+\.\d+/],
    ['Privacy Policy', 'Privacy Policy', 'does not track them'],
    ['Terms and Conditions', 'Terms and Conditions', 'not diving training'],
    ['Cookie Policy', 'Cookie Policy', 'does not set any cookies'],
    ['Accessibility', 'Accessibility', 'Level AA'],
  ] as const) {
    const opener = footer.getByRole('button', { name: button });
    await opener.click();
    const window = page.getByRole('dialog', { name: title });
    await expect(window).toBeVisible();
    await expect(window.locator('.policy').getByText(words).first()).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(window).toHaveCount(0);
    await expect(opener).toBeFocused();
  }
});

test('the footer never covers the page, and leaves during a Dive', async ({ page }) => {
  await board(page);
  for (const width of [1024, 360]) {
    await page.setViewportSize({ width, height: 700 });
    await page.locator('.deck button').last().scrollIntoViewIfNeeded();
    await expect
      .poll(async () => {
        const last = (await page.locator('.deck button').last().boundingBox())!;
        const footer = (await page.getByRole('contentinfo').boundingBox())!;
        return last.y + last.height <= footer.y && Math.abs(footer.y + footer.height - 700) < 1;
      })
      .toBe(true);
  }
  await page.setViewportSize({ width: 1024, height: 700 });
  await dive(page, { site: 'reef', way: 'scuba' });
  await expect(page.getByRole('contentinfo')).toHaveCount(0);
});

test('a list opens, takes keys and closes without closing its page', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F46');
  await page.getByRole('button', { name: 'Colouring sheet' }).click();
  const start = page.locator('dialog[open]').getByRole('button', { name: /^Which Creature/ });
  await start.click();
  const list = page.getByRole('listbox');
  await expect(list).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(list).toHaveCount(0);
  await expect(page.locator('dialog[open]')).toBeVisible();
  await expect(start).toBeFocused();
  await page.keyboard.press('ArrowDown');
  await page.keyboard.type('clown');
  await expect(page.getByRole('option', { name: 'Clownfish' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(start).toContainText('Clownfish');
  await expect(page.locator('select')).toHaveCount(0);
  await start.click();
  await page.mouse.click(5, 5);
  await expect(list).toHaveCount(0);
});

test('the surface can be looked around and zoomed with the mouse', async ({ page }) => {
  await board(page, { captions: false, narration: false });
  // Reduced motion stops the sea and the gulls, so only the mouse can change the picture.
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.waitForTimeout(8000);
  const clip = { x: 420, y: 200, width: 560, height: 250 };
  const picture = async () => (await page.screenshot({ clip })).toString('base64');
  const first = await picture();
  expect(await picture()).toBe(first);
  await page.mouse.move(700, 300);
  await page.mouse.wheel(0, -400);
  // CI draws only every few seconds. What is compared is true or false, because a failure prints both values.
  const changed = (from: string) => expect.poll(async () => (await picture()) !== from).toBe(true);
  await changed(first);
  // The zoom glides to a stop.
  await page.waitForTimeout(5000);
  const near = await picture();
  await page.mouse.down();
  await page.mouse.move(820, 300, { steps: 4 });
  await page.mouse.up();
  await changed(near);
});

test('the wheel and the plus and minus keys zoom during a Dive', async ({ page }) => {
  await board(page);
  await dive(page, { site: 'reef', way: 'scuba' });
  const zoom = () => page.evaluate(() => window.__deepwonder.session.controls.zoom);
  expect(await zoom()).toBe(1);
  await page.mouse.move(500, 330);
  await page.mouse.wheel(0, -200);
  await expect.poll(zoom).toBeGreaterThan(1.1);
  await page.mouse.wheel(0, 200);
  await page.mouse.wheel(0, 200);
  await expect.poll(zoom).toBeLessThan(1);
  await page.keyboard.press('Equal');
  await expect.poll(zoom).toBeGreaterThanOrEqual(1);
});

test('search engines find a title, a description and a picture on every page', async ({ page, request }) => {
  const map = await (await request.get('sitemap.xml')).text();
  const all = [...map.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => new URL(m[1]).pathname.slice(1));
  expect(all.length).toBeGreaterThan(130);
  expect(await (await request.get('robots.txt')).text()).toContain('Sitemap: https://');
  const titles = new Set<string>();
  const robots = new Set<string>();
  const about = new Set<string>();
  for (const path of all) {
    const answer = await request.get(path || './');
    expect(answer.status(), path).toBe(200);
    const html = await answer.text();
    const one = (re: RegExp) => re.exec(html)?.[1] ?? '';
    titles.add(one(/<title>([^<]+)</));
    about.add(one(/name="description"\s+content="([^"]+)"/));
    robots.add(one(/name="robots" content="([^"]+)"/));
    expect(one(/rel="canonical" href="([^"]+)"/), path).toBe(`https://deepwonder.adrianeyre.co.uk/${path}`);
    expect(html.match(/<h1[ >]/g)?.length, path).toBe(1);
    const data = JSON.parse(one(/<script type="application\/ld\+json">([\s\S]+?)<\/script>/)) as object;
    expect(data).toHaveProperty('@graph');
    const image = new URL(one(/property="og:image" content="([^"]+)"/)).pathname.slice(1);
    expect((await request.get(image)).headers()['content-type'], image).toBe('image/jpeg');
  }
  expect(titles.size).toBe(all.length);
  expect(about.size).toBe(all.length);
  // Every page asks the same of search engines: to stay away until the launch, or to come in after it.
  expect(robots.size).toBe(1);
  expect([...robots][0]).toMatch(/^(noindex$|index, follow)/);
  await page.goto('./creatures/clownfish/');
  await page.getByRole('link', { name: 'Find it in the game' }).click();
  await expect(page.getByLabel('What shall we call you?')).toBeVisible();
  await page.goto('./creatures/clownfish/');
  await page.getByRole('link', { name: 'Cookie Policy' }).click();
  await expect(page.getByRole('dialog', { name: 'Cookie Policy' })).toBeVisible();
});

test('every icon in the manifest and the page exists at its stated size', async ({ page, request }) => {
  await page.goto('./');
  const m = (await (await request.get('manifest.webmanifest')).json()) as {
    icons: { src: string; sizes: string }[];
    screenshots: { src: string; sizes: string }[];
  };
  for (const { src, sizes } of [
    ...m.icons,
    ...m.screenshots,
    { src: 'apple-touch-icon.png', sizes: '180x180' },
  ]) {
    const size = await page.evaluate(async (src) => {
      const i = new Image();
      i.src = src;
      await i.decode();
      return `${i.naturalWidth}x${i.naturalHeight}`;
    }, src);
    if (sizes !== 'any') expect(size, src).toBe(sizes);
  }
  expect((await request.get('favicon.ico')).status()).toBe(200);
});

test('the first screen fits without scrolling, with space above the footer', async ({ page }) => {
  for (const [width, height] of [
    [1440, 789],
    [1280, 640],
    [390, 780],
  ]) {
    await page.setViewportSize({ width, height });
    await page.goto('./');
    await expect(page.getByLabel('What shall we call you?')).toBeVisible();
    const { over, gap } = await page.evaluate(async () => {
      // The letters change size when their fonts arrive.
      await document.fonts.ready;
      const t = document.querySelector('.title')!;
      const card = t.firstElementChild!.getBoundingClientRect();
      const footer = document.querySelector('footer')!.getBoundingClientRect();
      return { over: t.scrollHeight - t.clientHeight, gap: footer.top - card.bottom };
    });
    expect(over, `${width}x${height}`).toBe(0);
    expect(gap, `${width}x${height}`).toBeGreaterThanOrEqual(16);
  }
});

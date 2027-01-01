import { board, dive, expect, open, take, test } from './game';

test('a thumb stick moves while another finger looks around', async ({ page, context }) => {
  await board(page);
  await dive(page, { site: 'reef', way: 'scuba' });
  const stick = (await page.locator('.stick').boundingBox())!;
  const x = stick.x + stick.width / 2;
  const y = stick.y + stick.height / 2;
  const state = () =>
    page.evaluate(() => {
      const b = window.__deepwonder.session.dive!.body;
      return { x: b.pos.x, z: b.pos.z, yaw: b.yaw };
    });
  const before = await state();
  const touch = await context.newCDPSession(page);
  const send = (type: 'touchStart' | 'touchMove' | 'touchEnd', points: number[][]) =>
    touch.send('Input.dispatchTouchEvent', {
      type,
      touchPoints: points.map(([px, py], id) => ({ x: px, y: py, id })),
    });
  await send('touchStart', [[x, y]]);
  await send('touchMove', [[x, y - 40]]);
  await send('touchStart', [
    [x, y - 40],
    [700, 300],
  ]);
  for (let i = 1; i <= 25; i++) {
    await send('touchMove', [
      [x, y - 40],
      [700 - i * 8, 300],
    ]);
    await page.waitForTimeout(60);
  }
  await send('touchEnd', []);
  const after = await state();
  expect(Math.hypot(after.x - before.x, after.z - before.z)).toBeGreaterThan(0.5);
  expect(Math.abs(after.yaw - before.yaw)).toBeGreaterThan(0.2);
});

test('a finger drags the before-and-after picture', async ({ page, context }) => {
  await board(page);
  await open(page, 'activity', 'F50');
  const picture = page.locator('dialog[open] canvas.drawing').first();
  await picture.scrollIntoViewIfNeeded();
  const b = (await picture.boundingBox())!;
  const touch = await context.newCDPSession(page);
  const send = (type: 'touchStart' | 'touchMove' | 'touchEnd', at?: number) =>
    touch.send('Input.dispatchTouchEvent', {
      type,
      touchPoints: at === undefined ? [] : [{ x: b.x + b.width * at, y: b.y + b.height / 2, id: 0 }],
    });
  const slider = page.locator('dialog[open]').getByRole('slider');
  await send('touchStart', 0.9);
  for (const at of [0.7, 0.5, 0.3, 0.03]) await send('touchMove', at);
  await send('touchEnd');
  await expect.poll(async () => Number(await slider.inputValue())).toBeGreaterThan(0.9);
});

test('the robotic arm works by touch', async ({ page }) => {
  await board(page);
  await open(page, 'activity', 'F59');
  await page.getByRole('button', { name: 'Take a sample here' }).tap();
  await expect(page.getByText('Collected: Middle water')).toBeVisible();
  await page.getByRole('button', { name: 'Arm up' }).tap();
  await page.getByRole('button', { name: 'Arm up' }).tap();
  await page.getByRole('button', { name: 'Take a sample here' }).tap();
  await expect(page.getByText('Collected: Clear water')).toBeVisible();
});

test('two children steer and aim at the same moment by touch, and make a Scan together', async ({
  page,
  context,
}) => {
  await board(page);
  await open(page, 'activity', 'F96');
  const box = page.locator('dialog[open]');
  await box.getByText('Help from the ring').tap();
  const middle = async (side: number, pad: number) => {
    const button = box.locator('section').nth(side).getByRole('button').nth(pad);
    await button.scrollIntoViewIfNeeded();
    const r = (await button.boundingBox())!;
    return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  };
  const touch = await context.newCDPSession(page);
  await middle(1, 0);
  // The Pilot goes a little to the right, then up to the top, where the Creature is always in range.
  const right = { ...(await middle(0, 2)), id: 0 };
  await touch.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [right] });
  await page.waitForTimeout(500);
  await touch.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  // Meanwhile the Spotter moves the ring.
  const fingers = [
    { ...(await middle(0, 0)), id: 0 },
    { ...(await middle(1, 0)), id: 1 },
  ];
  await touch.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: fingers });
  await page.waitForTimeout(350);
  await touch.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [fingers[0]] });
  await page.waitForTimeout(4000);
  await touch.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  await expect(box.getByText('The ring needs to be on the Clownfish.')).toBeVisible();
  const picture = box.locator('canvas').first();
  await picture.scrollIntoViewIfNeeded();
  const size = (await picture.boundingBox())!;
  await picture.tap({ position: { x: (350 / 760) * size.width, y: (135 / 420) * size.height } });
  await expect(box.locator('li', { hasText: 'Clownfish' })).toBeVisible();
  await box.getByRole('button', { name: 'Swap jobs' }).tap();
  await expect(box.getByText('Left-hand player: Spotter')).toBeVisible();
});

test('a tap on the water swims there, and a tap on a Creature leads to its Scan', async ({ page }) => {
  await board(page, { scanTime: 1 });
  await take(page, 'reef-shell-friends');
  await dive(page, { site: 'reef', way: 'scuba' });
  const at = () => page.evaluate(() => ({ ...window.__deepwonder.session.dive!.body.pos }));
  const start = await at();
  await page.touchscreen.tap(560, 300);
  await expect
    .poll(async () => Math.hypot((await at()).x - start.x, (await at()).z - start.z), { timeout: 30_000 })
    .toBeGreaterThan(1);
  // The turtle is about 9 metres ahead. Any closer than it likes, and it would swim off.
  await page.evaluate(() => {
    const d = window.__deepwonder.session.dive!;
    const turtle = d.agents.find((x) => x.creature === 'green-turtle')!;
    d.tapTarget = null;
    Object.assign(d.body.pos, { x: turtle.pos.x, y: turtle.pos.y, z: turtle.pos.z + 9 });
    Object.assign(d.body, { yaw: 0, pitch: 0 });
    // It is kept where it is, or it could swim out of view before the Scan is done.
    const here = { ...turtle.pos };
    const keep = () => {
      Object.assign(turtle.pos, here);
      requestAnimationFrame(keep);
    };
    keep();
  });
  const middle = page.viewportSize()!;
  await page.touchscreen.tap(middle.width / 2, middle.height / 2);
  await expect
    .poll(() => page.evaluate(() => window.__deepwonder.useGame.getState().profiles[0].scanned as string[]), {
      timeout: 30_000,
    })
    .toContain('green-turtle');
});

test('every touch target on a Dive is large enough, and none covers another', async ({ page }) => {
  await board(page);
  for (const way of ['scuba', 'submarine', 'snorkel'] as const) {
    await dive(page, { site: way === 'snorkel' ? 'rockpools' : 'reef', way });
    await page.locator('.tools button').first().tap();
    await expect(page.locator('.sonar')).toBeVisible();
    const wrong = await page.evaluate(() => {
      const box = (e: Element) => e.getBoundingClientRect();
      const targets = [...document.querySelectorAll('.dive button, .stick')];
      const sonar = box(document.querySelector('.sonar')!);
      return targets.flatMap((e) => {
        const r = box(e);
        const name = e.getAttribute('aria-label') ?? e.textContent ?? e.className;
        const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        const over =
          r.left < sonar.right && r.right > sonar.left && r.top < sonar.bottom && r.bottom > sonar.top;
        return [
          ...(r.width < 44 || r.height < 44 ? [`${name} is ${r.width} by ${r.height}`] : []),
          ...(e.contains(top) ? [] : [`${name} is covered`]),
          ...(over ? [`${name} is over the Sonar`] : []),
        ];
      });
    });
    expect(wrong, way).toEqual([]);
  }
});

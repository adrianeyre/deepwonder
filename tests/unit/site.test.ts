import { renderToStaticMarkup } from 'react-dom/server';
import { createElement } from 'react';
import { describe, expect, it } from 'vitest';
import { CLEAR, flight, type Bird } from '../../src/sim/gulls';
import { Markdown } from '../../src/ui/markdown';
import { keyFactor, wheelFactor } from '../../src/world/zoom';
// @ts-expect-error A plain script that Node runs in CI.
import { check, withNotes, withVersion } from '../../scripts/release/files.mjs';

const at = (i: number, t: number) => flight(i, t, {} as Bird);

describe('seagulls', () => {
  it('stay clear of the mast and above the sea', () => {
    for (let i = 0; i < 8; i++)
      for (let t = 0; t < 300; t += 0.5) {
        const b = at(i, t);
        expect(Math.hypot(b.x, b.z)).toBeGreaterThanOrEqual(CLEAR - 0.01);
        expect(b.y).toBeGreaterThan(3);
      }
  });
  it('fly forwards smoothly, at the speed of a gull, and lean into turns', () => {
    for (let i = 0; i < 8; i++)
      for (let t = 1; t < 60; t += 0.7) {
        const a = at(i, t);
        const b = at(i, t + 0.05);
        const v = Math.hypot(b.x - a.x, b.z - a.z) / 0.05;
        expect(v).toBeGreaterThan(3);
        expect(v).toBeLessThan(16);
        expect((b.x - a.x) * -Math.sin(a.yaw) + (b.z - a.z) * -Math.cos(a.yaw)).toBeGreaterThan(0);
        expect(Math.abs(a.roll)).toBeLessThan(0.9);
      }
  });
  it('both glide and beat their wings', () => {
    const arms = Array.from({ length: 900 }, (_, k) => at(0, k / 30).arm);
    expect(Math.max(...arms)).toBeGreaterThan(0.6);
    expect(arms.filter((a) => Math.abs(a - 0.16) < 0.01).length).toBeGreaterThan(100);
  });
});

describe('zoom', () => {
  it('is even, whichever way a mouse reports its wheel', () => {
    const f = (deltaY: number, deltaMode = 0, ctrlKey = false) => wheelFactor({ deltaY, deltaMode, ctrlKey });
    expect(f(-100)).toBeGreaterThan(1);
    expect(f(100) * f(-100)).toBeCloseTo(1);
    expect(f(-3, 1)).toBeCloseTo(f(-90));
    expect(f(-9999)).toBeLessThan(1.3);
    expect(keyFactor('+') * keyFactor('-')).toBeCloseTo(1);
    expect(keyFactor('a')).toBe(0);
  });
});

describe('releases', () => {
  it('takes only a plain version from the plan', () => {
    expect(check('1.2.3', ' notes ')).toEqual({ version: '1.2.3', notes: 'notes' });
    for (const v of ['', 'v1.2.3', '1.2', '1.2.3-beta', '1.2.3\nx', '$(id)'])
      expect(() => check(v, '')).toThrow();
    expect(() => check('1.2.3', 'x'.repeat(125_001))).toThrow();
  });
  it('changes only the version of the package itself', () => {
    const text = '{\n  "name": "x",\n  "version": "0.1.0",\n  "a": { "version": "0.1.0" }\n}\n';
    expect(withVersion(text, '0.2.0')).toBe(text.replace('0.1.0', '0.2.0'));
  });
  it('puts new notes above the old ones, and shows them safely', () => {
    const notes =
      '## [0.2.0](https://github.com/a/b/compare/v0.1.0...v0.2.0) (2026-12-31)\n\n### Features\n\n* **reef:** more fish <img src=x onerror=alert(1)> ([abc](https://github.com/a/b/commit/abc))';
    const all = withNotes('## 0.1.0 (2026-12-01)\n\nFirst.\n', notes, '0.2.0') as string;
    expect(all.indexOf('0.2.0')).toBeLessThan(all.indexOf('## 0.1.0'));
    const again = withNotes('## 0.2.0 (by hand)\n\nMine.\n\n## 0.1.0\n\nFirst.\n', notes, '0.2.0') as string;
    expect(again).not.toContain('Mine');
    expect(again).toContain('First');
    const html = renderToStaticMarkup(createElement(Markdown, { text: all }));
    expect(html.match(/<h3>/g)).toHaveLength(2);
    expect(html).toContain('<h4>Features</h4>');
    expect(html).toContain('<b>reef:</b>');
    expect(html).not.toContain('<img');
    expect(renderToStaticMarkup(createElement(Markdown, { text: '[x](javascript:alert(1))' }))).not.toContain(
      '<a',
    );
  });
});

import { describe, expect, it } from 'vitest';
import { EDGE, fit, parse, whole } from '../../src/game/windows';

const room = { w: 1000, h: 700 };
describe('windows', () => {
  it('stay whole and in sight, wherever they are dragged', () => {
    for (const [x, y] of [
      [-500, -500],
      [5000, 5000],
    ]) {
      const b = fit({ x, y, w: 400, h: 300 }, room);
      expect(b.x).toBeGreaterThanOrEqual(EDGE);
      expect(b.y).toBeGreaterThanOrEqual(EDGE);
      expect(b.x + b.w).toBeLessThanOrEqual(room.w - EDGE);
      expect(b.y + b.h!).toBeLessThanOrEqual(room.h - EDGE);
    }
  });
  it('that were placed on a large screen fit a small one', () => {
    expect(fit({ x: 2000, y: 900, w: 1800, h: 1200 }, room)).toEqual(whole(room));
  });
  it('cannot be made too small to use', () => {
    const b = fit({ x: 50, y: 50, w: 1, h: 1 }, room);
    expect([b.w, b.h]).toEqual([340, 260]);
  });
  it('open in the usual place when what was saved is damaged', () => {
    const usual = { title: {}, page: {}, wide: {} };
    for (const raw of [null, '', 'null', '{', '[]', '{"title":{"box":{"x":"1"}},"page":7}'])
      expect(parse(raw)).toEqual(usual);
  });
  it('remember that the first screen is small, but never a page', () => {
    const d = parse('{"title":{"small":true},"wide":{"small":true,"big":true}}');
    expect(d).toEqual({ title: { small: true }, page: {}, wide: { big: true } });
  });
});

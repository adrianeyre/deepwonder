import { existsSync, readFileSync, statSync } from 'node:fs';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { attack } from '../../src/audio/sound';
import { Controls } from '../../src/game/controls';
import { FIXED_BUTTONS, findPad, kindOf, padName } from '../../src/game/pad';
import { newProfile } from '../../src/game/save';
import { DEFAULT_SETTINGS, useGame } from '../../src/game/store';
import { SYMBOLS } from '../../src/ui/kit';
import { COMFORT_RATE, Pace, Step, chooseRate, turned } from '../../src/world/headset';

const pad = (pressed: number[] = [], axes = [0, 0, 0, 0], more = {}) => ({
  id: 'Xbox',
  connected: true,
  mapping: 'standard',
  axes,
  buttons: Array.from({ length: 17 }, (_, i) => ({
    pressed: pressed.includes(i),
    value: pressed.includes(i) ? 1 : 0,
  })),
  ...more,
});
const plug = (...pads: unknown[]) => vi.stubGlobal('navigator', { getGamepads: () => pads });
afterEach(() => {
  vi.unstubAllGlobals();
  useGame.setState({ settings: DEFAULT_SETTINGS });
});

describe('a gamepad', () => {
  it('is known by its maker, and its buttons have the names printed on it', () => {
    expect(kindOf('DualSense Wireless Controller (STANDARD GAMEPAD Vendor: 054c Product: 0ce6)')).toBe(
      'playstation',
    );
    expect(kindOf('Pro Controller (STANDARD GAMEPAD Vendor: 057e Product: 2009)')).toBe('nintendo');
    expect(kindOf('Some other gamepad')).toBe('xbox');
    expect(['xbox', 'playstation', 'nintendo'].map((k) => padName(0, k as 'xbox'))).toEqual(['A', '✕', 'B']);
    // A button that nobody has named still has a number.
    expect(padName(20)).toBe('21');
  });
  it('with the standard layout comes first, and an unplugged one is ignored', () => {
    const odd = pad([], undefined, { mapping: '', id: 'odd' });
    plug(null, odd, pad());
    expect(findPad()?.id).toBe('Xbox');
    plug(odd);
    expect(findPad()?.id).toBe('odd');
    plug(pad([], undefined, { connected: false }));
    expect(findPad()).toBeNull();
  });
  it('starts with no action on a button that always has the same job', () => {
    const used = Object.values(DEFAULT_SETTINGS.pad);
    expect(used.filter((b) => FIXED_BUTTONS.includes(b))).toEqual([]);
    expect(new Set(used).size).toBe(used.length);
  });
  it('does an action once for each press, and not for the press that closed a page', () => {
    const act = vi.fn();
    const c = new Controls(act);
    const scan = DEFAULT_SETTINGS.pad.tool;
    // The button is already down when the Dive starts to listen.
    plug(pad([scan]));
    c.sample(0.016);
    c.sample(0.016);
    expect(act).not.toHaveBeenCalled();
    plug(pad());
    c.sample(0.016);
    plug(pad([scan]));
    c.sample(0.016);
    c.sample(0.016);
    expect(act.mock.calls).toEqual([['tool']]);
    plug(pad());
    c.sample(0.016);
    c.rearm();
    plug(pad([scan]));
    c.sample(0.016);
    expect(act).toHaveBeenCalledTimes(1);
  });
  it('swims with the left stick, but is only a switch in one-switch play', () => {
    const c = new Controls(() => {});
    plug(pad([], [0, -1, 0, 0]));
    expect(c.sample(0.016).forward).toBe(1);
    useGame.setState({ settings: { ...DEFAULT_SETTINGS, oneSwitch: true } });
    expect(c.sample(0.016).forward).toBe(0);
  });
});

describe('quiet mode', () => {
  it('starts every sound slowly, and leaves ordinary sounds as they were', () => {
    for (const s of [0, 0.01, 0.03, 0.25]) {
      expect(attack(s, true)).toBeGreaterThanOrEqual(0.15);
      expect(attack(s, false)).toBe(s);
    }
  });
});

describe('a headset', () => {
  it('runs at the slowest comfortable rate, and never below it', () => {
    expect(chooseRate([60, 120, 72, 90])).toBe(72);
    expect(chooseRate([60, 90, 120])).toBe(90);
    expect(chooseRate([60])).toBe(COMFORT_RATE);
    expect(chooseRate(undefined)).toBe(COMFORT_RATE);
  });
  it('gives up sharpness when frames are slow, and nothing when they are quick', () => {
    const run = (rate: number, seconds: number) => {
      const p = new Pace(72);
      for (let i = 0; i < rate * seconds; i++) p.frame(1 / rate);
      return p;
    };
    expect(run(72, 10).level).toBe(1);
    expect(run(45, 3).level).toBeLessThan(1);
    const slow = run(30, 30);
    expect(slow.level).toBe(0.5);
    expect(slow.fewer).toBe(true);
    // A pause, such as taking the headset off, is not slowness.
    const paused = new Pace(72);
    for (let i = 0; i < 100; i++) paused.frame(2);
    expect(paused.level).toBe(1);
  });
  it('turns around the head of the Player, so that they do not move', () => {
    const at = (s: { x: number; z: number; turn: number }, h: { x: number; z: number }) => [
      s.x + Math.cos(s.turn) * h.x + Math.sin(s.turn) * h.z,
      s.z - Math.sin(s.turn) * h.x + Math.cos(s.turn) * h.z,
    ];
    const from = { x: 3, z: -2, turn: 0.4 };
    const head = { x: 0.5, z: -0.3 };
    const to = turned(from, Math.PI / 6, head);
    expect(to.turn).toBeCloseTo(0.4 + Math.PI / 6);
    at(to, head).forEach((v, i) => expect(v).toBeCloseTo(at(from, head)[i]));
  });
  it('turns one step for each push of the stick', () => {
    const s = new Step();
    expect([0.2, 0.9, 1, 0.5, 0.9, 0, -0.9, -1].map((x) => s.read(x))).toEqual([0, 1, 0, 0, 0, 0, -1, 0]);
  });
});

describe('symbols', () => {
  it('have a small picture file, listed with its licence, for every word', () => {
    const listed = readFileSync('content/assets.json', 'utf8');
    for (const [word, file] of Object.entries(SYMBOLS)) {
      const path = `public/symbols/${file}.svg`;
      expect(existsSync(path), `${word}: ${path}`).toBe(true);
      expect(statSync(path).size, path).toBeLessThan(40_000);
      expect(listed, path).toContain(`symbols/${file}.svg`);
    }
  });
  it('are all known to the icons, or an empty box would show', () => {
    const icons = /new Set\(\s*'([^']+)'/.exec(readFileSync('src/ui/icons.tsx', 'utf8'))![1].split(' ');
    for (const [word, file] of Object.entries(SYMBOLS)) expect(icons, word).toContain(file);
  });
  it('come from the last kind of Noto release whose licence file is Apache 2.0', () => {
    const assets = JSON.parse(readFileSync('content/assets.json', 'utf8')) as {
      file: string;
      author: string;
      source: string;
    }[];
    const noto = assets.filter((a) => a.file.startsWith('symbols/') && a.author === 'Google');
    expect(noto.length).toBeGreaterThan(50);
    for (const a of noto) expect(a.source, a.file).toContain('/v2.042/');
  });
});

describe('the settings for access', () => {
  it('start turned off, and a save from an earlier version still opens with them', async () => {
    expect(DEFAULT_SETTINGS).toMatchObject({ oneSwitch: false, quiet: false, switchKey: 'Space' });
    const old = {
      v: 2,
      profiles: [{ ...newProfile('Coral'), scanned: ['clownfish'] }],
      settings: { calm: true, keys: { forward: 'KeyI' }, pad: { photo: 5 } },
    };
    vi.stubGlobal('localStorage', { getItem: () => JSON.stringify(old), setItem: () => {} });
    vi.resetModules();
    const { useGame: later } = await import('../../src/game/store');
    const s = later.getState();
    expect(s.profiles[0].scanned).toEqual(['clownfish']);
    expect(s.settings).toMatchObject({ calm: true, switchKey: 'Space', quiet: false });
    expect(s.settings.keys).toEqual({ ...DEFAULT_SETTINGS.keys, forward: 'KeyI' });
    expect(s.settings.pad).toEqual({ ...DEFAULT_SETTINGS.pad, photo: 5 });
  });
});

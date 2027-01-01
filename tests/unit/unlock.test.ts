// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { CREATURES, MISSIONS, SITES } from '../../src/content';
import { EARNED, EARNED_KINDS, isUnlocked } from '../../src/game/avatar';
import { BADGES, RANKS, UPGRADES, isOpen, missionOpen, rankOf, upgradesOf } from '../../src/game/progress';
import {
  DEFAULT_KEYS,
  addProfile,
  profile,
  recordScan,
  setSettings,
  shownProfile,
  toggleUnlocked,
  updateProfile,
  useGame,
} from '../../src/game/store';
import { listenUnlock } from '../../src/ui/unlock-key';

const press = (o: KeyboardEventInit = {}, on: EventTarget = document.body) =>
  on.dispatchEvent(
    new KeyboardEvent('keydown', { code: 'Backquote', key: '~', shiftKey: true, bubbles: true, ...o }),
  );
const on = () => useGame.getState().unlocked;

describe('Shift and ` unlock everything', () => {
  let stop = () => {};
  beforeEach(() => {
    useGame.setState({ profiles: [], current: null, unlocked: false, notices: [] });
    setSettings({ keys: DEFAULT_KEYS });
    addProfile('Coral');
    stop = listenUnlock();
  });
  afterEach(() => stop());

  it('opens everything, and a second press puts real progress back', () => {
    const before = profile()!;
    expect(SITES.every((s) => isOpen(shownProfile()!, s))).toBe(false);
    press();
    const p = shownProfile()!;
    expect(SITES.every((s) => isOpen(p, s))).toBe(true);
    expect(MISSIONS.every((m) => missionOpen(p, m))).toBe(true);
    expect(upgradesOf(p)).toHaveLength(UPGRADES.length);
    expect(p.badges).toHaveLength(BADGES.length);
    expect(p.scanned).toHaveLength(CREATURES.length);
    expect(rankOf(p)).toBe(RANKS.length - 1);
    for (const kind of EARNED_KINDS)
      for (const { id } of EARNED[kind]) expect(isUnlocked(p, kind, id)).toBe(true);
    expect(profile()).toBe(before);
    press();
    expect(shownProfile()).toBe(before);
    expect(useGame.getState().notices.map((n) => n.value)).toEqual(['unlockedAll', 'lockedAgain']);
  });

  it('still records what is really found', () => {
    press();
    expect(recordScan('clownfish', 'scuba')).toBe(true);
    press();
    expect(profile()!.scanned).toEqual(['clownfish']);
    expect(profile()!.badges).toEqual(['first-scan']);
  });

  it('takes back what was only worn while unlocked, and keeps what was earned', () => {
    toggleUnlocked();
    updateProfile((p) => ({
      kept: ['hat-beanie'],
      gear: {
        ...p.gear,
        paint: 'purple',
        look: {
          ...p.gear.look,
          hat: { ...p.gear.look.hat, id: 'beanie' },
          suit: { ...p.gear.look.suit, id: 'dry', main: 'red' },
          patch: 'deep-guide',
        },
      },
    }));
    toggleUnlocked();
    const { paint, look } = profile()!.gear;
    expect([paint, look.hat.id, look.suit.id, look.suit.main, look.patch]).toEqual([
      'yellow',
      'beanie',
      'full',
      'red',
      null,
    ]);
  });

  it('knows the key on other keyboards', () => {
    press({ code: 'IntlBackslash', key: '~' });
    expect(on()).toBe(true);
    press({ key: '¬' });
    expect(on()).toBe(false);
  });

  it('does nothing without Shift, while typing, when held down, or when the key has another job', () => {
    press({ shiftKey: false, key: '`' });
    press({ repeat: true });
    press({ ctrlKey: true });
    const input = document.body.appendChild(document.createElement('input'));
    press({}, input);
    input.remove();
    setSettings({ keys: { ...DEFAULT_KEYS, sonar: 'Backquote' } });
    press();
    expect(on()).toBe(false);
  });
});

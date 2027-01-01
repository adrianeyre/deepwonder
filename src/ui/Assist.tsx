import { useEffect } from 'react';
import { FIXED_BUTTONS, findPad, listening } from '../game/pad';
import { session } from '../game/session';
import { notify, openPanel, useGame } from '../game/store';
import { closeList, openList } from './Dropdown';

const SELECTOR =
  'button:not(:disabled), a[href], input:not([hidden]):not(:disabled), summary, [tabindex="0"]';
/** Buttons that have to be held down. One switch and a gamepad have other ways to go up and down. */
const HELD = '.sticks *';
/** Things that a single press cannot use: boxes to type in, and pictures that are turned by hand. */
const NOT_FOR_SWITCH = 'input:not([type=range], [type=checkbox], [type=radio]), [role=img]';

/** The contents of a closed <details> still have boxes, so a box alone does not mean that a player can see it. */
const seen = (e: HTMLElement) =>
  e.getClientRects().length > 0 &&
  !e.closest('details:not([open]) > :not(summary)') &&
  (e.checkVisibility?.({ visibilityProperty: true }) ?? true);

/** Everything that can be pressed now: the open list or page if there is one, otherwise the screen. */
function targets(oneSwitch = false): HTMLElement[] {
  const list = openList();
  if (list) return [...list.querySelectorAll<HTMLElement>('[role="option"]')];
  const dialogs = document.querySelectorAll<HTMLElement>('dialog[open]');
  const root = dialogs[dialogs.length - 1] ?? document.body;
  return [...root.querySelectorAll<HTMLElement>(SELECTOR)].filter(
    (e) => !e.matches(HELD) && !(oneSwitch && e.matches(NOT_FOR_SWITCH)) && seen(e),
  );
}
/** Moves a slider. React watches the property on the element itself, so the change goes through the browser's own. */
function slide(e: HTMLInputElement, value: number) {
  Reflect.set(HTMLInputElement.prototype, 'value', String(value), e);
  e.dispatchEvent(new Event('input', { bubbles: true }));
}
const isSlider = (e: Element | null): e is HTMLInputElement =>
  e instanceof HTMLInputElement && e.type === 'range';
function press(e: HTMLElement) {
  if (isSlider(e)) {
    const max = Number(e.max);
    const min = Number(e.min);
    const step = Number(e.step) || 1;
    const next = Number(e.value) + step * Math.max(1, Math.round((max - min) / step / 8));
    // From the end it starts again, so that one button reaches every value.
    slide(e, next > max + step / 2 && Number(e.value) >= max - step / 2 ? min : Math.min(max, next));
  } else if (e.matches('.panel-body')) {
    // A long page with nothing to press is read one screen at a time, and then again from the top.
    const end = e.scrollTop + e.clientHeight >= e.scrollHeight - 4;
    e.scrollTo(0, end ? 0 : e.scrollTop + e.clientHeight * 0.8);
  } else e.click();
}

/** One-switch play, and moving around menus with a gamepad. */
export function Assist() {
  const { oneSwitch, switchSpeed, switchKey } = useGame((s) => s.settings);

  useEffect(() => {
    if (!oneSwitch) return;
    // The marker moves between the page and open dialogs, so React must not own it.
    const marker = document.createElement('div');
    marker.className = 'switch-box';
    marker.setAttribute('aria-hidden', 'true');
    let at = -1;
    let current: HTMLElement | null = null;
    let last = -Infinity;
    const show = () => {
      const list = targets(true);
      if (!list.length) return;
      const from = current && list.includes(current) ? list.indexOf(current) : Math.max(-1, at - 1);
      at = (from + 1) % list.length;
      current = list[at];
      current.scrollIntoView({ block: 'nearest' });
      const r = current.getBoundingClientRect();
      Object.assign(marker.style, {
        display: 'block',
        left: `${r.left - 5}px`,
        top: `${r.top - 5}px`,
        width: `${r.width + 10}px`,
        height: `${r.height + 10}px`,
      });
      const dialog = current.closest('.dropdown-list, dialog');
      // An open list or dialog covers everything else, so the marker has to move inside it.
      (dialog ?? document.body).appendChild(marker);
    };
    const id = setInterval(show, switchSpeed * 1000);
    const choose = () => {
      // A shaky press can arrive twice. Only the first one counts.
      const now = performance.now();
      if (now - last < 250) return;
      last = now;
      if (current?.isConnected) press(current);
    };
    const go = (e: Event) => {
      if (e instanceof KeyboardEvent && (listening.on || !['Space', 'Enter', switchKey].includes(e.code)))
        return;
      if (!e.isTrusted) return;
      e.preventDefault();
      e.stopPropagation();
      if (e.type === 'pointerdown' || (e.type === 'keydown' && !(e as KeyboardEvent).repeat)) choose();
    };
    // Many switch boxes, and adaptive controllers, appear to the browser as a gamepad.
    let frame = 0;
    let held = true;
    const poll = () => {
      const down = !!findPad()?.buttons.some((b) => b.pressed);
      if (down && !held && !listening.on) choose();
      held = down;
      frame = requestAnimationFrame(poll);
    };
    frame = requestAnimationFrame(poll);
    for (const n of ['keydown', 'keyup', 'pointerdown', 'pointerup', 'click'])
      window.addEventListener(n, go, true);
    show();
    return () => {
      clearInterval(id);
      cancelAnimationFrame(frame);
      for (const n of ['keydown', 'keyup', 'pointerdown', 'pointerup', 'click'])
        window.removeEventListener(n, go, true);
      marker.remove();
    };
  }, [oneSwitch, switchSpeed, switchKey]);

  useEffect(() => {
    let id = 0;
    let before: boolean[] | null = null;
    let repeat = 0;
    let running = false;
    let signals = false;
    const focus = (e: HTMLElement | undefined) => {
      if (!e) return;
      // The marker has to be seen, even when a mouse was used last.
      document.documentElement.dataset.pad = 'on';
      e.focus();
      e.scrollIntoView({ block: 'nearest' });
    };
    const poll = (now: number) => {
      const g = findPad();
      if (!g) {
        running = false;
        return;
      }
      id = requestAnimationFrame(poll);
      const on = g.buttons.map((b) => b.pressed);
      const was = before;
      before = on;
      const s = useGame.getState();
      // With one switch, every button is the switch. While a page waits for a button, the press belongs to it.
      if (!was || s.settings.oneSwitch || listening.on) return;
      const hit = (i: number) => on[i] && !was[i];
      const c = session.controls;
      const diving = s.screen === 'dive' && !s.panel;
      if (hit(9)) return openPanel(s.panel ? null : 'settings');
      const taken = diving ? Object.values(s.settings.pad) : FIXED_BUTTONS;
      const arrow = (i: number) => on[i] && !taken.includes(i);
      // On a Dive the sticks swim, so only the arrow buttons move between the buttons on the screen.
      const y = diving ? 0 : (g.axes[1] ?? 0);
      const down = arrow(13) || y > 0.6;
      const up = arrow(12) || y < -0.6;
      const side = (arrow(15) ? 1 : 0) - (arrow(14) ? 1 : 0);
      const list = targets();
      const i = list.indexOf(document.activeElement as HTMLElement);
      const here = list[i] as HTMLElement | undefined;
      const leave = () => {
        c.menu = false;
        c.rearm();
        here?.blur();
      };
      if (diving) {
        const opened = session.hud.signalMenu;
        if (opened && !signals) {
          c.menu = true;
          focus(list.find((e) => e.closest('.signal-menu')));
          signals = true;
          // The next look finds the button that now has the focus.
          return;
        }
        signals = opened;
        // Swimming off, or a button that has gone, ends moving between buttons.
        if (c.menu && (!here || Math.hypot(g.axes[0] ?? 0, g.axes[1] ?? 0) > 0.5) && !down && !up && !side)
          return leave();
      } else {
        const page = [...document.querySelectorAll<HTMLElement>('dialog[open] .panel-body')].at(-1);
        const pull = g.axes[3] ?? 0;
        if (Math.abs(pull) > 0.2) page?.scrollBy(0, pull * 16);
      }
      if (!down && !up && !side) repeat = 0;
      else if (now > repeat && list.length) {
        repeat = now + 210;
        if (diving) c.menu = true;
        if (side && isSlider(here ?? null)) {
          const e = here as HTMLInputElement;
          const next = Number(e.value) + side * (Number(e.step) || 1);
          slide(e, Math.max(Number(e.min), Math.min(Number(e.max), next)));
        } else if (side && here?.matches('[role=img], [role=application]'))
          // Pictures that turn with the arrow keys turn with the arrow buttons too.
          here.dispatchEvent(
            new KeyboardEvent('keydown', { key: side > 0 ? 'ArrowRight' : 'ArrowLeft', bubbles: true }),
          );
        else {
          const move = down || side > 0 ? 1 : -1;
          focus(list[i < 0 ? (move > 0 ? 0 : list.length - 1) : (i + move + list.length) % list.length]);
        }
      }
      if (diving && !c.menu) return;
      if (hit(0) && here) press(here);
      if (hit(1)) {
        if (diving) leave();
        else if (!closeList() && s.panel) openPanel(null);
      }
    };
    const start = () => {
      if (!running) {
        running = true;
        before = null;
        id = requestAnimationFrame(poll);
      }
    };
    // Unplugging a gamepad during a Dive opens a page, and that pauses the Dive.
    const gone = () => {
      if (!findPad()) delete document.documentElement.dataset.pad;
      if (session.controls) session.controls.menu = false;
      if (!session.dive) return;
      if (!useGame.getState().panel) openPanel('settings');
      notify('info', 'padGone');
    };
    const mouse = () => delete document.documentElement.dataset.pad;
    // The browser says nothing about a gamepad that was already in use before this page was drawn.
    if (findPad()) start();
    window.addEventListener('gamepadconnected', start);
    window.addEventListener('gamepaddisconnected', gone);
    window.addEventListener('pointerdown', mouse);
    return () => {
      running = false;
      cancelAnimationFrame(id);
      window.removeEventListener('gamepadconnected', start);
      window.removeEventListener('gamepaddisconnected', gone);
      window.removeEventListener('pointerdown', mouse);
    };
  }, []);
  return null;
}

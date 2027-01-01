import type { SwimInput } from '../sim/swim';
import { FIXED_BUTTONS, ZOOM_BUTTON, findPad } from './pad';
import { useGame, type Action } from './store';

/** A Player who has given one of these keys another job keeps that job. */
const ZOOM_KEYS: Record<string, number> = { Equal: 1.25, NumpadAdd: 1.25, Minus: 0.8, NumpadSubtract: 0.8 };

/** Everything a Player can steer with. Every method ends up as the same SwimInput. */
export class Controls {
  private held = new Set<string>();
  private look = { x: 0, y: 0 };
  stick = { x: 0, y: 0 };
  rise = 0;
  /** How far the view is zoomed in. The wheel, a pinch, and plus and minus all change it. */
  zoom = 1;
  /** Set while a drag is turning the view. */
  dragging = false;
  /** On while a gamepad is moving between the buttons on the screen. Its main buttons then press those instead. */
  menu = false;
  /** Null means that the next look at the gamepad only learns what is held, so that no press counts twice. */
  private buttons: boolean[] | null = null;
  constructor(private act: (a: Action) => void) {}

  keyDown = (e: KeyboardEvent) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const el = e.target as HTMLElement;
    if (el.closest?.('input, textarea, dialog')) return;
    if (el.closest?.('button, a') && (e.code === 'Space' || e.code === 'Enter')) return;
    const keys = useGame.getState().settings.keys;
    const action = (Object.keys(keys) as Action[]).find((a) => keys[a] === e.code);
    if (!action && ZOOM_KEYS[e.code]) {
      e.preventDefault();
      this.zoomBy(ZOOM_KEYS[e.code]);
      return;
    }
    if (!action && !e.code.startsWith('Arrow') && e.code !== 'ShiftLeft') return;
    e.preventDefault();
    if (e.repeat) return;
    this.held.add(e.code);
    if (action && !['forward', 'back', 'left', 'right', 'up', 'down'].includes(action)) this.act(action);
  };
  keyUp = (e: KeyboardEvent) => this.held.delete(e.code);
  release = () => {
    this.held.clear();
    this.stick = { x: 0, y: 0 };
    this.rise = 0;
    this.rearm();
  };
  /** A press that opened or closed a page must not also do something in the water. */
  rearm() {
    this.buttons = null;
  }
  turn(dx: number, dy: number) {
    this.look.x += dx / this.zoom;
    this.look.y += dy / this.zoom;
  }
  zoomBy(factor: number) {
    const next = Math.max(0.8, Math.min(4, this.zoom * factor));
    const changed = next !== this.zoom;
    this.zoom = next;
    return changed;
  }
  attach() {
    this.zoom = 1;
    this.menu = false;
    this.rearm();
    window.addEventListener('keydown', this.keyDown);
    window.addEventListener('keyup', this.keyUp);
    window.addEventListener('blur', this.release);
    return () => {
      window.removeEventListener('keydown', this.keyDown);
      window.removeEventListener('keyup', this.keyUp);
      window.removeEventListener('blur', this.release);
    };
  }
  private down(a: Action) {
    return this.held.has(useGame.getState().settings.keys[a]) ? 1 : 0;
  }
  sample(dt: number): SwimInput {
    const speed = useGame.getState().settings.lookSpeed;
    const arrow = (c: string) => (this.held.has(c) ? 1 : 0);
    const out: SwimInput = {
      forward: this.down('forward') - this.down('back') + this.stick.y,
      strafe: this.down('right') - this.down('left') + this.stick.x,
      rise: this.down('up') - this.down('down') - arrow('ShiftLeft') + this.rise,
      yaw: -this.look.x * 0.0042 * speed + (arrow('ArrowLeft') - arrow('ArrowRight')) * 1.5 * dt * speed,
      pitch: -this.look.y * 0.0036 * speed + (arrow('ArrowUp') - arrow('ArrowDown')) * 1.0 * dt * speed,
    };
    this.look = { x: 0, y: 0 };
    this.pad(out, dt, speed);
    const cap = (v: number) => Math.max(-1, Math.min(1, v));
    out.forward = cap(out.forward);
    out.strafe = cap(out.strafe);
    out.rise = cap(out.rise);
    return out;
  }
  private pad(out: SwimInput, dt: number, speed: number) {
    const p = findPad();
    // With one-switch play, any button of a gamepad is the switch.
    if (!p || useGame.getState().settings.oneSwitch) return;
    const dead = (v = 0) => (Math.abs(v) < 0.16 ? 0 : v);
    out.strafe += dead(p.axes[0]);
    out.forward -= dead(p.axes[1]);
    out.yaw -= dead(p.axes[2]) * 1.9 * dt * speed;
    out.pitch -= dead(p.axes[3]) * 1.3 * dt * speed;
    out.rise += (p.buttons[7]?.value ?? 0) - (p.buttons[6]?.value ?? 0);
    const before = this.buttons;
    this.buttons = p.buttons.map((b) => b.pressed);
    if (!before) return;
    const hit = (i: number) => !!this.buttons?.[i] && !before[i];
    const map = useGame.getState().settings.pad;
    for (const [action, index] of Object.entries(map)) {
      if (FIXED_BUTTONS.includes(index) || (this.menu && index < 2)) continue;
      if (hit(index)) this.act(action as Action);
    }
    if (hit(ZOOM_BUTTON) && !Object.values(map).includes(ZOOM_BUTTON))
      this.zoomBy((this.zoom > 1.5 ? 1 : 2) / this.zoom);
  }
}

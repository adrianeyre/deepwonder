import { useRef, useSyncExternalStore, type CSSProperties, type PointerEvent, type RefObject } from 'react';
import { t } from '../content';
import { useGame } from '../game/store';
import { EDGE, fit, place, useWindows, whole, type Box, type Kind, type Room } from '../game/windows';
import { Icon } from './icons';

/** On a screen this small a page fills it, so there is nowhere to move it to. */
const ROOMY = '(min-width: 641px) and (min-height: 431px)';
const watch = (f: () => void) => {
  addEventListener('resize', f);
  return () => removeEventListener('resize', f);
};
const size = () => `${innerWidth} ${innerHeight} ${matchMedia(ROOMY).matches}`;

/** The first screen stays above the footer. Pages open over it. */
function roomFor(kind: Kind): Room {
  const footer =
    kind === 'title' ? parseFloat(document.documentElement.style.getPropertyValue('--footer')) || 0 : 0;
  return { w: innerWidth, h: innerHeight - footer };
}

/**
 * Lets a window be moved, resized, made small and made big. Dragging is never the only way: the two handles
 * also take the arrow keys, and a press on one steps through a few useful places or sizes.
 */
export function useWindow(ref: RefObject<HTMLElement | null>, kind: Kind) {
  const saved = useWindows((s) => s[kind]);
  // One switch would have to go past every handle on every page, and it cannot drag.
  const oneSwitch = useGame((s) => s.settings.oneSwitch);
  const roomy = useSyncExternalStore(watch, size).endsWith('true');
  const drag = useRef<{ x: number; y: number; from: Box; resize: boolean; moved: boolean } | null>(null);
  const dragged = useRef(false);
  const on = roomy && !oneSwitch;
  const small = on && !!saved.small;
  const big = roomy && !small && !!saved.big;
  const room = roomFor(kind);
  const box = !roomy || small ? null : big ? whole(room) : saved.box ? fit(saved.box, room) : null;

  const now = (): Box => {
    const r = ref.current!.getBoundingClientRect();
    return { x: r.left, y: r.top, w: r.width, h: box ? box.h : null };
  };
  const put = (b: Box, keep = true) => place(kind, { box: fit(b, roomFor(kind)), big: false }, keep);

  const move = (e: globalThis.PointerEvent) => {
    const d = drag.current;
    if (!d) return;
    const dx = e.clientX - d.x;
    const dy = e.clientY - d.y;
    // A hand that shakes a little is still pressing, not dragging.
    if (!d.moved && Math.hypot(dx, dy) < 5) return;
    d.moved = true;
    dragged.current = true;
    const f = d.from;
    const free = roomFor(kind);
    put(
      d.resize
        ? {
            ...f,
            w: Math.min(f.w + dx, free.w - f.x - EDGE),
            h: Math.min((f.h ?? 0) + dy, free.h - f.y - EDGE),
          }
        : { ...f, x: f.x + dx, y: f.y + dy },
      false,
    );
  };
  const end = () => {
    // Saved once, when it is let go.
    if (drag.current?.moved) place(kind, {});
    drag.current = null;
    removeEventListener('pointermove', move);
    removeEventListener('pointerup', end);
    removeEventListener('pointercancel', end);
  };
  const start = (resize: boolean) => (e: PointerEvent<HTMLElement>) => {
    dragged.current = false;
    if (!on || big || small || e.button !== 0) return;
    // The other buttons in the bar keep their own presses.
    if (!resize && (e.target as Element).closest('button:not(.window-move)')) return;
    const r = ref.current!.getBoundingClientRect();
    drag.current = {
      x: e.clientX,
      y: e.clientY,
      from: resize ? { x: r.left, y: r.top, w: r.width, h: r.height } : now(),
      resize,
      moved: false,
    };
    // A quick mouse leaves a small handle at once, so the whole page is watched until it is let go.
    addEventListener('pointermove', move);
    addEventListener('pointerup', end);
    addEventListener('pointercancel', end);
  };
  const keys = (resize: boolean) => (e: React.KeyboardEvent) => {
    const step = { ArrowLeft: [-24, 0], ArrowRight: [24, 0], ArrowUp: [0, -24], ArrowDown: [0, 24] }[e.key];
    if (!step) return;
    e.preventDefault();
    e.stopPropagation();
    const b = now();
    const h = b.h ?? ref.current!.offsetHeight;
    put(
      resize
        ? { ...b, w: b.w + step[0], h: step[1] ? h + step[1] : b.h }
        : { ...b, x: b.x + step[0], y: b.y + step[1] },
    );
  };
  /** Letting go of a drag also counts as a click. A press of a key never does. */
  const afterDrag = (e: React.MouseEvent) => e.detail > 0 && dragged.current;
  /** Left, middle, right, and round again. */
  const nextPlace = (e: React.MouseEvent) => {
    if (afterDrag(e)) return;
    const b = now();
    const free = roomFor(kind).w - b.w - EDGE * 2;
    const at = free > 0 ? Math.round(((b.x - EDGE) / free) * 2) : 0;
    put({ ...b, x: EDGE + (free * ((at + 1) % 3)) / 2 });
  };
  /** Half, three quarters and nearly all of the space, and round again. */
  const nextSize = (e: React.MouseEvent) => {
    if (afterDrag(e)) return;
    const b = now();
    const r = roomFor(kind);
    const share = b.w / r.w;
    const to = share < 0.49 ? 0.5 : share < 0.74 ? 0.75 : share < 0.9 ? 0.92 : 0.4;
    put({ ...b, w: r.w * to, h: r.h * Math.max(0.5, to) });
  };

  const style: CSSProperties | undefined = box
    ? {
        left: box.x,
        top: box.y,
        right: 'auto',
        bottom: 'auto',
        margin: 0,
        width: box.w,
        height: box.h ?? undefined,
        minHeight: 0,
        maxWidth: 'none',
        maxHeight: box.h === null ? room.h - box.y - EDGE : 'none',
      }
    : undefined;
  const tool = (icon: string, label: string, onClick: () => void, name = '') => (
    <button type="button" className={`btn round window-tool ${name}`} onClick={onClick} aria-label={label}>
      <Icon name={icon} size={20} />
    </button>
  );
  return {
    small,
    style,
    className: `${box ? 'placed' : ''} ${small ? 'small' : ''} ${on && !big && !small ? 'loose' : ''}`,
    bar: {
      onPointerDown: start(false),
      onDoubleClick: (e: React.MouseEvent) => {
        if (on && !small && !(e.target as Element).closest('button')) place(kind, { big: !big });
      },
    },
    tools: on && (
      <>
        {!big && !small && (
          <button
            type="button"
            className="btn round window-tool window-move"
            aria-label={t('windowMove')}
            onClick={nextPlace}
            onKeyDown={keys(false)}
          >
            <Icon name="move" size={20} />
          </button>
        )}
        {!small && tool('minimise', t('windowSmall'), () => place(kind, { small: true }))}
        {small
          ? tool('restore', t('windowBack'), () => place(kind, { small: false }), 'window-back')
          : tool(big ? 'restore' : 'maximise', t(big ? 'windowBack' : 'windowBig'), () =>
              place(kind, { big: !big }),
            )}
      </>
    ),
    grip: on && !big && !small && (
      <button
        type="button"
        className="window-grip"
        aria-label={t('windowResize')}
        onPointerDown={start(true)}
        onClick={nextSize}
        onKeyDown={keys(true)}
      >
        <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
          <path
            d="M14 3L3 14M14 9l-5 5"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.2"
            strokeLinecap="round"
          />
        </svg>
      </button>
    ),
  };
}

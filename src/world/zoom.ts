import { useFrame, useThree } from '@react-three/fiber';
import { useEffect, useRef, type RefObject } from 'react';
import type * as THREE from 'three';
import { prefersLessMotion } from '../game/store';

/** How much closer one turn of the wheel brings things. Wheels report pixels, lines or whole pages. */
export function wheelFactor(e: Pick<WheelEvent, 'deltaY' | 'deltaMode' | 'ctrlKey'>) {
  const pixels = e.deltaY * (e.deltaMode === 1 ? 30 : e.deltaMode === 2 ? 400 : 1);
  // A pinch on a trackpad arrives as a very small turn of the wheel with the control key held.
  const turn = Math.max(-140, Math.min(140, pixels)) * (e.ctrlKey ? 5 : 1);
  return Math.exp(-turn * 0.0016);
}
export const keyFactor = (key: string) =>
  key === '+' || key === '=' ? 1.25 : key === '-' || key === '_' ? 0.8 : 0;
export const limit = (v: number, min: number, max: number) => Math.max(min, Math.min(max, v));

/**
 * Zooms with the mouse wheel, or by pinching with two fingers. `by` answers whether anything changed.
 * On a page that scrolls, a scroll that is already under way carries on over the picture.
 */
export function listenZoom(
  el: HTMLElement,
  by: (factor: number) => boolean,
  /** Where on the element it works. Left out, it works everywhere. */
  on: (e: Event) => boolean = () => true,
) {
  const GAP = 260;
  let elsewhere = -1e9;
  let here = -1e9;
  const seen = (e: WheelEvent) => {
    if (!el.contains(e.target as Node) || !on(e)) elsewhere = e.timeStamp;
  };
  const wheel = (e: WheelEvent) => {
    if (!on(e)) return;
    if (e.timeStamp - elsewhere < GAP && !e.ctrlKey) {
      elsewhere = e.timeStamp;
      return;
    }
    const going = e.timeStamp - here < GAP;
    if (!by(wheelFactor(e)) && !going && !e.ctrlKey) return;
    here = e.timeStamp;
    e.preventDefault();
  };
  const touches = new Map<number, { x: number; y: number }>();
  const spread = () => {
    const [a, b] = [...touches.values()];
    return Math.hypot(a.x - b.x, a.y - b.y);
  };
  const down = (e: PointerEvent) => {
    if (e.pointerType === 'touch' && on(e)) touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
  };
  const move = (e: PointerEvent) => {
    if (!touches.has(e.pointerId)) return;
    const before = touches.size === 2 ? spread() : 0;
    touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (before > 20) by(spread() / before);
  };
  const up = (e: PointerEvent) => touches.delete(e.pointerId);
  window.addEventListener('wheel', seen, { capture: true, passive: true });
  el.addEventListener('wheel', wheel, { passive: false });
  el.addEventListener('pointerdown', down);
  el.addEventListener('pointermove', move);
  el.addEventListener('pointerup', up);
  el.addEventListener('pointercancel', up);
  return () => {
    window.removeEventListener('wheel', seen, { capture: true });
    el.removeEventListener('wheel', wheel);
    el.removeEventListener('pointerdown', down);
    el.removeEventListener('pointermove', move);
    el.removeEventListener('pointerup', up);
    el.removeEventListener('pointercancel', up);
  };
}

/** Eases a camera towards a zoom. With reduced motion it goes there at once. Answers whether it moved. */
export function easeZoom(camera: THREE.Camera, target: number, dt: number) {
  const c = camera as THREE.PerspectiveCamera;
  if (c.zoom === target) return false;
  const next = c.zoom + (target - c.zoom) * (prefersLessMotion() ? 1 : 1 - Math.exp(-Math.min(dt, 0.1) * 12));
  c.zoom = Math.abs(next - target) < 0.002 ? target : next;
  c.updateProjectionMatrix();
  return true;
}

/**
 * Lets a picture of a model be zoomed with the wheel, a pinch, or the plus and minus keys.
 * `level` tells the page how far in it is.
 */
export function Zoom({
  min = 0.7,
  max = 4,
  level,
}: {
  min?: number;
  max?: number;
  level?: RefObject<number>;
}) {
  const { gl, camera } = useThree();
  const want = useRef(1);
  // Some pictures set a zoom of their own, so this only ever multiplies it.
  const done = useRef(1);
  useEffect(() => {
    const el = gl.domElement;
    const by = (f: number) => {
      const next = limit(want.current * f, min, max);
      if (next === want.current) return false;
      want.current = next;
      return true;
    };
    const stop = listenZoom(el, by);
    const holder = el.closest<HTMLElement>('[tabindex="0"]');
    const key = (e: KeyboardEvent) => {
      const f = e.ctrlKey || e.metaKey || e.altKey ? 0 : keyFactor(e.key);
      if (!f) return;
      e.preventDefault();
      by(f);
    };
    holder?.addEventListener('keydown', key);
    return () => {
      stop();
      holder?.removeEventListener('keydown', key);
    };
  }, [gl, min, max]);
  useFrame((_, dt) => {
    if (done.current === want.current) return;
    const base = (camera as THREE.PerspectiveCamera).zoom / done.current;
    const k = prefersLessMotion() ? 1 : 1 - Math.exp(-Math.min(dt, 0.1) * 12);
    let next = done.current + (want.current - done.current) * k;
    if (Math.abs(next - want.current) < 0.002) next = want.current;
    done.current = next;
    if (level) level.current = next;
    (camera as THREE.PerspectiveCamera).zoom = base * next;
    camera.updateProjectionMatrix();
  });
  return null;
}

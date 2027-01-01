import { useEffect, useRef, useState } from 'react';
import {
  MEASURED,
  ROUTE_SITE,
  WARM_UP,
  compared,
  keepResult,
  lastResult,
  rates,
  type RouteResult,
} from '../game/perf-route';
import { session, startDive } from '../game/session';
import { useGame } from '../game/store';

/**
 * The frame rate, for testing on real devices such as an iPad. It appears only when the address ends in #perf.
 * The button swims the same route each time and writes down the result.
 */
export function Perf() {
  const bar = useRef<HTMLDivElement>(null);
  const box = useRef<HTMLSpanElement>(null);
  const run = useRef<{ dive: object | null; since: number; times: number[] } | null>(null);
  const [state, setState] = useState<'ready' | 'running' | 'done'>('ready');
  const [text, setText] = useState('');
  useEffect(() => {
    let id = 0;
    let last = performance.now();
    let since = last;
    let frames = 0;
    let slowest = 0;
    let under: Element | null = null;
    // An open page lies above everything else, so the numbers are lifted over each new one.
    const lift = () => {
      const page = document.querySelector('dialog[open]');
      if (!bar.current?.showPopover || (page === under && bar.current.matches(':popover-open'))) return;
      under = page;
      if (bar.current.matches(':popover-open')) bar.current.hidePopover();
      bar.current.showPopover();
    };
    const tick = (now: number) => {
      const took = now - last;
      frames++;
      slowest = Math.max(slowest, took);
      last = now;
      if (now - since > 1000) {
        const fps = Math.round((frames * 1000) / (now - since));
        if (box.current) box.current.textContent = `${fps} fps, slowest frame ${Math.round(slowest)} ms`;
        lift();
        since = now;
        frames = 0;
        slowest = 0;
      }
      const r = run.current;
      const dive = session.dive;
      if (r && dive && dive.site.id === ROUTE_SITE && dive !== r.dive) {
        dive.autopilot = true;
        if (dive.seconds > WARM_UP) {
          r.since ||= now;
          r.times.push(took);
          if (now - r.since > MEASURED * 1000) {
            run.current = null;
            const result: RouteResult = {
              when: new Date().toISOString(),
              quality: useGame.getState().settings.quality,
              screen: `${innerWidth} x ${innerHeight}`,
              ...rates(r.times),
            };
            const change = compared(result, lastResult());
            keepResult(result);
            setText(
              `Test route: ${result.fps} fps, slowest 1% ${result.low} fps, quality ${result.quality}, ${result.screen}${change && `, ${change}`}`,
            );
            setState('done');
          }
        }
      }
      id = requestAnimationFrame(tick);
    };
    id = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(id);
  }, []);
  const start = () => {
    run.current = { dive: session.dive, since: 0, times: [] };
    setState('running');
    setText('');
    useGame.setState((s) => ({
      plan: {
        ...s.plan,
        site: ROUTE_SITE,
        way: 'scuba',
        time: 'day',
        weather: 'calm',
        season: 'summer',
        extra: null,
      },
    }));
    startDive();
  };
  return (
    <div ref={bar} className="perf" popover="manual">
      <span ref={box} aria-hidden="true" />{' '}
      <button type="button" onClick={start} disabled={state === 'running'}>
        {state === 'running' ? 'Measuring…' : 'Run test route'}
      </button>
      <output>{text}</output>
    </div>
  );
}

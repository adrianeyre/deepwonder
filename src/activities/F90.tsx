import { useLayoutEffect, useRef, useState } from 'react';
import { prefersLessMotion } from '../game/store';
import { zoneAt } from '../sim/depth';
import { Found, Lead, num, words, type Words } from './a-shared';
import { Button, Icon, Pic, Say, Source, type ActivityProps, type Note, type Text } from './kit';

interface Stop {
  m: number;
  creature?: string;
  icon?: string;
  text: Text;
  source: string;
  side?: 'left';
}
interface Data extends Words {
  lead: Text;
  landmarks: { id: string; m: number; name: Text; source: string }[];
  stops: Stop[];
  bottom: Note & { m: number };
  end: Text;
}
const SKY = 70;
const FLOOR = 190;
/** Outlines of the landmarks, one unit wide and one unit tall, hanging down from the surface. */
const SHAPES: Record<string, { wide: number; path: string; fill: string }> = {
  everest: {
    wide: 100,
    path: 'M0 0H100L86 14L80 26L73 34L68 50L60 62L57 78L51 100L45 84L39 70L35 52L27 40L21 24L12 12Z',
    fill: 'rgba(214,226,232,.2)',
  },
  nevis: {
    wide: 62,
    path: 'M0 0H100L88 22L78 40L70 58L60 82L48 100L36 92L28 66L16 38L8 20Z',
    fill: 'rgba(146,176,120,.42)',
  },
  burj: {
    wide: 15,
    path: 'M10 0H90V18H80V34H72V50H64V64H58V78H54L50 100L46 78H42V64H36V50H28V34H20V18H10Z',
    fill: 'rgba(196,222,236,.85)',
  },
  eiffel: {
    wide: 26,
    path: 'M0 0H16Q30 22 34 20H66Q70 22 84 0H100Q80 24 70 40H64Q56 66 53 90L50 100L47 90Q44 66 36 40H30Q20 24 0 0Z',
    fill: 'rgba(180,128,74,.95)',
  },
};
const PLACE: Record<string, string> = { everest: '0%', nevis: '30%', burj: '36%', eiffel: '4%' };

/**
 * On a narrow screen the labels are taller, and some would cover each other. Those move down a little,
 * and the ones just above the bottom move up. Each still says its true depth.
 */
function spread(box: HTMLElement) {
  const all = [...box.querySelectorAll<HTMLElement>('.a-stop')];
  for (const e of all) e.style.marginTop = '';
  const rows = all
    .map((e) => ({
      e,
      x: e.offsetLeft,
      w: e.offsetWidth,
      h: e.offsetHeight,
      y: e.offsetTop,
      was: e.offsetTop,
    }))
    .sort((a, b) => a.y - b.y);
  const meet = (a: (typeof rows)[0], b: (typeof rows)[0]) => a.x < b.x + b.w && b.x < a.x + a.w;
  const gap = 6;
  const bottom = rows.length - 1;
  for (let i = 0; i < bottom; i++)
    for (let j = 0; j < i; j++)
      if (meet(rows[i], rows[j])) rows[i].y = Math.max(rows[i].y, rows[j].y + rows[j].h + gap);
  for (let i = bottom - 1; i >= 0; i--)
    for (let j = bottom; j > i; j--)
      if (meet(rows[i], rows[j])) rows[i].y = Math.min(rows[i].y, rows[j].y - rows[i].h - gap);
  for (const r of rows) if (r.y !== r.was) r.e.style.marginTop = `${r.y - r.was}px`;
}

export default function F90({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const box = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    const e = box.current;
    if (!e) return;
    const again = () => spread(e);
    again();
    // The width changes when a tablet is turned, and the heights when the fonts arrive.
    const o = new ResizeObserver(again);
    o.observe(e);
    void document.fonts.ready.then(again);
    return () => o.disconnect();
  });
  const [m, setM] = useState(0);
  const [end, setEnd] = useState(false);
  const deep = d.bottom.m;
  const marks = [0, ...d.stops.map((s) => s.m).filter((n) => n > 25), deep];
  const go = (to: number) =>
    box.current?.scrollTo({ top: to ? SKY + to - 90 : 0, behavior: prefersLessMotion() ? 'auto' : 'smooth' });
  return (
    <>
      <Lead text={d.lead} />
      <p className="a-small">{w('scale')}</p>
      <div className="row wrap">
        <Button
          icon="up"
          disabled={m <= 0}
          onClick={() => go([...marks].reverse().find((s) => s < m - 5) ?? 0)}
        >
          {w('prev')}
        </Button>
        <Button
          kind="main"
          icon="down"
          disabled={m >= deep}
          onClick={() => go(marks.find((s) => s > m + 5) ?? deep)}
        >
          {w('next')}
        </Button>
        <Button onClick={() => go(0)}>{w('top')}</Button>
      </div>
      <section
        ref={box}
        className="a-deep"
        aria-label={w('region')}
        // The keyboard scrolls this region, so it has to take the focus.
        // oxlint-disable-next-line jsx-a11y/no-noninteractive-tabindex
        tabIndex={0}
        onScroll={(e) => {
          const c = e.currentTarget;
          const atEnd = c.scrollTop + c.clientHeight > c.scrollHeight - 40;
          setM(
            atEnd
              ? deep
              : c.scrollTop < 5
                ? 0
                : Math.max(0, Math.min(deep, Math.round(c.scrollTop + 90 - SKY))),
          );
          if (atEnd && !end) {
            setEnd(true);
            finish();
          }
        }}
      >
        <div
          className="a-deep-in"
          style={{
            height: SKY + deep + FLOOR,
            background: `linear-gradient(#cfeaf5 0 ${SKY}px, #5fc3d8 ${SKY}px, #1f86a3 ${SKY + 90}px, #0b5a74 ${SKY + 210}px, #07384c ${SKY + 600}px, #04202d ${SKY + 1050}px, #020f17 ${SKY + 4000}px, #01080d 100%)`,
          }}
        >
          {[...d.landmarks].reverse().map((l) => {
            const s = SHAPES[l.id];
            return (
              <svg
                key={l.id}
                viewBox="0 0 100 100"
                preserveAspectRatio="none"
                aria-hidden="true"
                style={{
                  position: 'absolute',
                  top: SKY,
                  left: PLACE[l.id],
                  width: `${s.wide}%`,
                  height: l.m,
                }}
              >
                <path d={s.path} fill={s.fill} />
              </svg>
            );
          })}
          {d.landmarks.map((l) => (
            <div key={l.id} className="a-stop left" style={{ top: SKY + l.m - (l.m > 400 ? 46 : 30) }}>
              <b>
                <Say text={l.name} />
              </b>
              <small>{w('upside')}</small> <Source id={l.source} />
            </div>
          ))}
          {d.stops.map((s) => (
            <div key={s.m} className={`a-stop ${s.side ?? 'right'}`} style={{ top: SKY + s.m - 2 }}>
              <b>{w('stop', { n: num(s.m) })}</b>
              {s.creature && <Pic id={s.creature} size={110} />}
              {s.icon && <Icon name={s.icon} size={34} />}
              <Say text={s.text} /> <Source id={s.source} />
            </div>
          ))}
          <div className="a-stop right" style={{ top: SKY + deep + 14, width: 'min(94%, 30rem)' }}>
            <b>{w('stop', { n: num(deep) })}</b>
            <Say text={d.bottom.text} /> <Source id={d.bottom.source!} />
          </div>
          <div
            aria-hidden="true"
            style={{
              position: 'absolute',
              bottom: 0,
              left: 0,
              right: 0,
              height: FLOOR,
              background: 'linear-gradient(#6d5b3c, #2e2517)',
              clipPath: 'polygon(0 6%, 14% 2%, 32% 7%, 55% 1%, 74% 6%, 100% 2%, 100% 100%, 0 100%)',
            }}
          />
          <div className="a-gauge">
            {w('gauge', { n: num(m) })} · {w('zone', { z: w(zoneAt(m)) })}
          </div>
        </div>
      </section>
      {end && <Found text={d.end} />}
    </>
  );
}

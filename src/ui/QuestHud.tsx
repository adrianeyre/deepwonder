import { useEffect, useRef, useState } from 'react';
import { creature, say, t } from '../content';
import type { Dive } from '../game/dive';
import { CHART_SQUARES, MAP_CELLS, squareAt, toScene } from '../game/quest';
import { finishDive, onFrame, session, setHud } from '../game/session';
import { play } from '../audio/sound';
import { dist, wrapAngle, yawTo, type Vec3 } from '../sim/math';
import { seabed } from '../sim/terrain';
import { directionKey } from '../sim/sonar';
import { sea } from '../world/wet';
import { drawRelief } from './relief';
import { Icon } from './icons';
import { Button, ReadButton, Say, Toggle, key } from './kit';

const POINTS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];
/** A bearing in words, so that nobody has to read the compass by eye. */
export const pointName = (degrees: number) =>
  t(key(`way-${POINTS[Math.round((((degrees % 360) + 360) % 360) / 45) % 8]}`));

/** The instructions for a special Dive, with an arrow, a hint and a way to skip any step. */
export function QuestHud({ dive }: { dive: Dive }) {
  const q = dive.quest;
  const arrow = useRef<HTMLSpanElement>(null);
  const far = useRef<HTMLSpanElement>(null);
  const bar = useRef<HTMLProgressElement>(null);
  const lungs = useRef<HTMLElement>(null);
  const map = useRef<HTMLCanvasElement>(null);
  const facing = useRef<HTMLParagraphElement>(null);
  const hole = useRef<HTMLParagraphElement>(null);
  const mapped = useRef<HTMLParagraphElement>(null);
  const [, redraw] = useState(0);
  const [senses, setSenses] = useState(true);
  useEffect(() => {
    const c = dive.quest?.course;
    sea.uSense.value = !senses ? 0 : c?.sense === 'shark' ? 1 : c?.sense === 'echo' ? 2 : 0;
    return () => {
      sea.uSense.value = 0;
    };
  }, [dive, senses]);
  useEffect(() => {
    let last = '';
    let wait = 0;
    return onFrame((d, dt) => {
      const x = d.quest;
      if (!x) return;
      const goal = x.goal(d.watch());
      if (arrow.current && far.current) {
        arrow.current.hidden = far.current.hidden = !goal;
        if (goal) {
          const b = d.active;
          const a = wrapAngle(yawTo(b.pos, goal) - b.yaw);
          arrow.current.style.transform = `rotate(${-a}rad)`;
          const up = goal.y - b.pos.y;
          far.current.textContent = `${Math.round(dist(goal, b.pos))} m${Math.abs(up) > 2 ? ` ${up > 0 ? '↑' : '↓'}` : ''}`;
        }
      }
      if (bar.current) bar.current.value = x.progress;
      if (lungs.current) lungs.current.style.setProperty('--lungs', String((d.lungs + 1) / 2));
      wait -= dt;
      if (wait <= 0) {
        wait = 0.25;
        const b = d.active;
        const side = (p: Vec3) => t(key(`dir-${directionKey(wrapAngle(yawTo(b.pos, p) - b.yaw))}`));
        if (map.current) drawMap(map.current, d);
        if (mapped.current) {
          const gap = x.gap(b.pos);
          mapped.current.textContent = gap
            ? t('mapSoFar', {
                percent: Math.floor((x.mapped.size / (MAP_CELLS * MAP_CELLS)) * 100),
                way: side(gap),
              })
            : '';
        }
        if (facing.current) {
          // To the nearest 5 degrees, as on a real dive compass.
          const degrees = (Math.round((-b.yaw * 180) / Math.PI / 5) * 5 + 360) % 360;
          facing.current.textContent = t('facing', { way: pointName(degrees), degrees });
        }
        if (hole.current && d.exit)
          hole.current.textContent = t('holeIs', {
            metres: Math.round(Math.hypot(d.exit.x - b.pos.x, d.exit.z - b.pos.z)),
            way: side(d.exit),
          });
      }
      const now = [x.at, x.hint, x.turn, x.wrong.length, x.heard > 0, d.safety !== null].join();
      if (now !== last) {
        last = now;
        redraw((n) => n + 1);
      }
    });
  }, []);
  if (!q) return null;
  const s = q.step;
  const c = q.course;
  const n = c.steps.length;
  if (!s)
    return (
      <section className="quest" aria-label={say(c.name)} aria-live="polite">
        <b>
          <Say text={c.name} />
        </b>
        <p>
          <Say text={c.end.text} /> <ReadButton small text={c.end.text} />
        </p>
        <div className="row wrap">
          <Button kind="main" icon="up" onClick={finishDive}>
            {t('backToBoat')}
          </Button>
        </div>
      </section>
    );
  return (
    <>
      {c.label && (
        <p className="label top">
          <Say text={c.label} />
        </p>
      )}
      <section className="quest" aria-label={say(c.name)}>
        <small className="eyebrow">
          <Say text={c.name} /> · {t('stepOf', { n: q.at + 1, all: n })}
        </small>
        <p aria-live="polite">
          <Say text={s.text} /> <ReadButton small text={s.text} />
        </p>
        <div className="towards" aria-hidden="true">
          <span ref={arrow} className="arrow">
            <Icon name="up" size={30} />
          </span>
          <span ref={far} className="big" />
        </div>
        {s.bearing !== undefined && (
          <p className="bearing" aria-live="polite">
            {t('bearing', { way: pointName(s.bearing), degrees: s.bearing })}
            {q.turn !== 0 && <b> {t(q.turn < 0 ? 'turnLeft' : 'turnRight')}</b>}
          </p>
        )}
        {s.bearing !== undefined && <p ref={facing} className="facing" />}
        {dive.exit && <p ref={hole} className="hole" />}
        {['with', 'lights', 'catch', 'map', 'count'].includes(s.kind) && (
          <progress ref={bar} max={1} aria-label={t('progress')} />
        )}
        {s.kind === 'map' && (
          <>
            <p ref={mapped} className="mapped" />
            <canvas ref={map} className="relief" width={400} height={210} aria-hidden="true" />
          </>
        )}
        {c.chart && <Chart dive={dive} chart={c.chart} />}
        {s.kind === 'catch' && <p>{t('caughtOf', { n: q.caught, all: s.count ?? 5 })}</p>}
        {s.kind === 'count' && <Tally dive={dive} />}
        {s.kind === 'ask' && (
          <ul className="options">
            {s.options!.map((o, i) => (
              <li key={i}>
                <button
                  type="button"
                  disabled={q.wrong.includes(i)}
                  onClick={() => {
                    if (!q.answer(i)) play('hint');
                  }}
                >
                  <Say text={o} />
                </button>
              </li>
            ))}
          </ul>
        )}
        {q.hint && s.hint && (
          <p className="note">
            <Say text={s.hint} /> <ReadButton small text={s.hint} />
          </p>
        )}
        {c.breathing && (
          <div className="lungs">
            <small>{t('yourBreath')}</small>
            <i ref={lungs} aria-hidden="true" />
            <small>{t('breatheHow')}</small>
          </div>
        )}
        <div className="row wrap">
          {!q.hint && (s.hint || s.quiet) && (
            <Button
              onClick={() => {
                q.hint = true;
                setHud({});
              }}
            >
              {t('hint')}
            </Button>
          )}
          <Button kind="quiet" onClick={() => q.complete()}>
            {t('skipStep')}
          </Button>
        </div>
        {c.sense && (
          <>
            <Toggle label={t(c.sense === 'shark' ? 'sharkView' : 'echoView')} on={senses} set={setSenses} />
            <small>{t('interpretation')}</small>
          </>
        )}
      </section>
    </>
  );
}

const CHART = 288;
const EDGE = 22;
/** A paper chart to use with the compass. It shows the Player, the Boat and finds already photographed, never the answer. */
function Chart({ dive, chart }: { dive: Dive; chart: [number, number, number] }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [square, setSquare] = useState<string | null>(null);
  useEffect(() => {
    const g = canvas.current?.getContext('2d');
    if (!g) return;
    const [cx, cz, half] = chart;
    const size = CHART - EDGE;
    const land = dive.site.terrain;
    const at = (x: number, z: number) =>
      [EDGE + ((x - cx + half) / (half * 2)) * size, EDGE + ((z - cz + half) / (half * 2)) * size] as const;
    // The seabed never changes, so it is drawn once and copied.
    const paper = document.createElement('canvas');
    paper.width = paper.height = CHART;
    const p = paper.getContext('2d')!;
    p.fillStyle = '#fbf6ea';
    p.fillRect(0, 0, CHART, CHART);
    const cell = 6;
    for (let y = EDGE; y < CHART; y += cell)
      for (let x = EDGE; x < CHART; x += cell) {
        const depth = -seabed(
          land,
          cx - half + ((x + cell / 2 - EDGE) / size) * half * 2,
          cz - half + ((y + cell / 2 - EDGE) / size) * half * 2,
        );
        // One shade for every 4 metres, as contours on a chart.
        const band = Math.min(7, Math.floor(Math.max(0, depth) / 4));
        p.fillStyle = `hsl(200 45% ${90 - band * 7}%)`;
        p.fillRect(x, y, cell, cell);
      }
    p.strokeStyle = 'rgba(6, 42, 56, 0.55)';
    p.fillStyle = '#062a38';
    p.font = 'bold 15px sans-serif';
    p.textAlign = 'center';
    p.textBaseline = 'middle';
    for (let i = 0; i <= CHART_SQUARES; i++) {
      const k = EDGE + (i / CHART_SQUARES) * size;
      p.beginPath();
      p.moveTo(k, EDGE);
      p.lineTo(k, CHART);
      p.moveTo(EDGE, k);
      p.lineTo(CHART, k);
      p.stroke();
      if (i === CHART_SQUARES) break;
      const mid = k + size / CHART_SQUARES / 2;
      p.fillText('ABCDEF'[i], mid, EDGE / 2);
      p.fillText(String(i + 1), EDGE / 2, mid);
    }
    let wait = 0;
    return onFrame((d, dt) => {
      wait -= dt;
      if (wait > 0) return;
      wait = 0.2;
      const b = d.active;
      setSquare(squareAt(chart, b.pos.x, b.pos.z));
      g.drawImage(paper, 0, 0);
      g.fillStyle = '#062a38';
      g.strokeStyle = '#fff';
      g.lineWidth = 4;
      g.font = 'bold 24px sans-serif';
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      const label = (text: string, x: number, z: number) => {
        const [px, py] = at(x, z);
        g.strokeText(text, px, py);
        g.fillText(text, px, py);
      };
      label('⚓', 0, d.startZ);
      d.quest?.course.steps.slice(0, d.quest.at).forEach((s) => {
        if (s.kind !== 'photo' || !s.at) return;
        const o = toScene(land, s.at);
        label('✓', o.x, o.z);
      });
      const [x, y] = at(b.pos.x, b.pos.z);
      g.save();
      g.beginPath();
      g.rect(EDGE, EDGE, size, size);
      g.clip();
      g.translate(x, y);
      g.rotate(-b.yaw);
      g.fillStyle = '#c2410c';
      g.lineWidth = 3;
      g.beginPath();
      g.moveTo(0, -13);
      g.lineTo(9, 10);
      g.lineTo(0, 5);
      g.lineTo(-9, 10);
      g.closePath();
      g.stroke();
      g.fill();
      g.restore();
    });
  }, [dive, chart]);
  return (
    <figure className="paper-chart">
      <canvas ref={canvas} width={CHART} height={CHART} role="img" aria-label={t('chartLabel')} />
      <figcaption>
        <b>{square ? t('chartSquare', { square }) : t('chartOff')}</b> <small>{t('chartKey')}</small>
      </figcaption>
    </figure>
  );
}

/** The survey so far, in 3D with north at the top, and an arrow for the Player. */
function drawMap(c: HTMLCanvasElement, d: Dive) {
  const g = c.getContext('2d');
  if (!g || !d.quest) return;
  const p = d.active;
  const [x, y] = drawRelief(g, c.width, c.height, d.site.terrain, d.quest.mapped, 0, 0.16)(p.pos.x, p.pos.z);
  g.save();
  g.translate(x, y);
  g.rotate(-p.yaw);
  g.fillStyle = '#ffd25a';
  g.strokeStyle = '#062a38';
  g.lineWidth = 3;
  g.beginPath();
  g.moveTo(0, -16);
  g.lineTo(11, 12);
  g.lineTo(-11, 12);
  g.closePath();
  g.stroke();
  g.fill();
  g.restore();
}

/** Counting by hand, as a survey diver does on a slate. */
function Tally({ dive }: { dive: Dive }) {
  const q = dive.quest!;
  const [, set] = useState(0);
  const kinds = dive.quest!.course.only ?? [...dive.creatures.keys()].slice(0, 4);
  return (
    <ul className="tally">
      {kinds.map((id) => (
        <li key={id}>
          <span>{creature(id).name}</span>
          <Button
            kind="quiet"
            aria-label={t('oneLess', { name: creature(id).name })}
            onClick={() => {
              q.tally[id] = Math.max(0, (q.tally[id] ?? 0) - 1);
              set((n) => n + 1);
            }}
          >
            −
          </Button>
          <b>{q.tally[id] ?? 0}</b>
          <Button
            aria-label={t('oneMore', { name: creature(id).name })}
            onClick={() => {
              q.tally[id] = (q.tally[id] ?? 0) + 1;
              set((n) => n + 1);
            }}
          >
            +
          </Button>
        </li>
      ))}
    </ul>
  );
}

/** The wait at 5 metres. */
export function SafetyStop() {
  const [left, setLeft] = useState<number | null>(null);
  useEffect(() => onFrame((d) => setLeft(d.safety === null ? null : Math.ceil(d.safety))), []);
  if (left === null) return null;
  return (
    <section className="quest stop" aria-live="polite">
      <b>{t('safetyStop')}</b>
      <p>{t('safetyStopHow')}</p>
      <span className="big">{left}</span>
      <p>{t('safetySpot')}</p>
      <Button kind="quiet" onClick={() => session.dive?.endStop()}>
        {t('carryOn')}
      </Button>
    </section>
  );
}

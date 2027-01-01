import { useState } from 'react';
import { z } from 'zod';
import { SITES, site as siteOf, t } from '../content';
import { depthRating, isOpen } from '../game/progress';
import { openPanel, setPlan, useGame, useProfile } from '../game/store';
import { AIR_RETURN, AIR_SECONDS } from '../sim/air';
import { SCUBA_LIMIT, sceneDepth } from '../sim/depth';
import { HANDLING } from '../sim/swim';
import { seabed } from '../sim/terrain';
import { key } from '../ui/kit';
import { Button, Choice, Dropdown, Facts, Slider, useMade, type ActivityProps, type Note } from './kit';
import { Meter, Pad, SeaMap, depthAt, words, type Ui } from './D-shared';

interface Data {
  ui: Ui;
  facts: Note[];
}
/** The kept plan. The heads-up display can read it from the Profile during a Dive. */
export const PlanShape = z.object({
  site: z.string().max(40),
  way: z.enum(['scuba', 'submarine', 'snorkel', 'expedition']),
  depth: z.number().min(1).max(11000),
  minutes: z.number().min(0).max(20),
  route: z.array(z.tuple([z.number(), z.number()])).max(6),
});
type Plan = z.infer<typeof PlanShape>;
const EMPTY: Plan = { site: 'reef', way: 'scuba', depth: 12, minutes: 3, route: [] };
const HEAVE = 0.6;

/** Where a Dive begins, worked out in the same way as the Dive itself. */
function entry(s: ReturnType<typeof siteOf>, way: Plan['way']): [number, number] {
  const sub = way === 'submarine' || way === 'expedition';
  const room = sub ? 9 : way === 'snorkel' ? 1.6 : 6;
  let z0 = s.terrain.half * (sub ? 0.1 : 0.5);
  while (z0 > -s.terrain.half * 0.8 && -seabed(s.terrain, 0, z0) < room) z0 -= 2;
  return [0, z0];
}
export default function F146({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d.ui);
  const p = useProfile();
  const airLimit = useGame((s) => s.settings.airLimit);
  const [saved, save] = useMade('F146', PlanShape, EMPTY);
  const known = SITES.some((s) => s.id === saved.site) ? saved : EMPTY;
  const [plan, change] = useState<Plan>(known);
  const [kept, setKept] = useState(false);
  const s = siteOf(plan.site);
  const way = s.ways.includes(plan.way) ? plan.way : s.ways[0];
  const start = entry(s, way);
  const [at, setAt] = useState<[number, number]>(start);
  const set = (x: Partial<Plan>) => {
    change({ ...plan, ...x });
    setKept(false);
  };
  const bottom = s.depthScale[s.depthScale.length - 1][1];
  const limit =
    way === 'scuba'
      ? Math.min(SCUBA_LIMIT, bottom)
      : way === 'snorkel'
        ? Math.min(5, bottom)
        : way === 'submarine'
          ? Math.min(p ? depthRating(p) : 200, bottom)
          : bottom;
  const depth = Math.max(1, Math.min(limit, plan.depth));
  const step = limit > 1000 ? 100 : limit > 100 ? 10 : 1;
  // Times come from the speeds that the Dive uses, and distances from the real shape of the site.
  const speed = HANDLING[way === 'scuba' ? 'scuba' : way === 'snorkel' ? 'snorkel' : 'submarine'].speed;
  const stops: [number, number][] = [start, ...plan.route];
  const length = stops.slice(1).reduce((n, [x, y], i) => n + Math.hypot(x - stops[i][0], y - stops[i][1]), 0);
  const swim = length / (speed * 0.8) / 60;
  const down = (2 * -sceneDepth(s.depthScale, depth)) / (speed * HEAVE) / 60;
  const need = swim + plan.minutes + Math.abs(down);
  const have = (AIR_SECONDS * (1 - AIR_RETURN)) / 60;
  const limited = way === 'scuba' && airLimit;
  const spare = have - need;
  const one = (n: number) => (Math.round(n * 10) / 10).toString();
  const here = Math.round(depthAt(s, ...at));
  const move = (dx: number, dy: number) => {
    const h = s.terrain.half;
    const keep = (v: number) => Math.max(-h + 3, Math.min(h - 3, v));
    setAt([keep(at[0] + (dx * h) / 12), keep(at[1] + (dy * h) / 12)]);
  };
  const names = (n: number) => w('stop', { n: n + 1, d: Math.round(depthAt(s, ...plan.route[n])) });
  return (
    <div>
      <p className="note">{w('optional')}</p>
      <Dropdown
        label={w('site')}
        value={s.id}
        set={(v) => {
          const n = siteOf(v);
          set({ site: n.id, way: n.ways[0], route: [], depth: 12 });
          setAt(entry(n, n.ways[0]));
        }}
        options={SITES.map((x) => ({ value: x.id, label: x.name }))}
      />
      <div className="grid">
        <div>
          <SeaMap
            site={s}
            at={at}
            move={(x, y) => setAt([x, y])}
            route={stops}
            marks={[
              ...plan.route.map(([x, y], i) => ({ x, z: y, text: String(i + 1) })),
              { x: start[0], z: start[1], text: '★', colour: '#8ff0b0' },
            ]}
            label={w('map', { site: s.name, d: here })}
          />
          <div className="row wrap" style={{ justifyContent: 'center' }}>
            <Pad move={move} labels={[w('up'), w('down'), w('left'), w('right')]} />
            <div>
              <p style={{ margin: 0 }}>{w('m', { n: here })}</p>
              <Button
                kind="main"
                disabled={plan.route.length >= 6}
                onClick={() => set({ route: [...plan.route, [Math.round(at[0]), Math.round(at[1])]] })}
              >
                {w('add')}
              </Button>
            </div>
          </div>
        </div>
        <div>
          <Choice
            label={w('way')}
            value={way}
            set={(v) => {
              set({ way: v });
            }}
            options={s.ways.map((x) => ({ value: x, label: t(key(`way-${x}`)) }))}
          />
          <Slider
            label={w('depth')}
            min={step}
            max={limit}
            step={step}
            value={depth}
            set={(v) => set({ depth: v })}
            show={w('m', { n: depth.toLocaleString() })}
          />
          <small>
            {way === 'scuba'
              ? w('limit')
              : way === 'submarine'
                ? w('rated', { n: limit.toLocaleString() })
                : ''}
          </small>
          <Slider
            label={w('minutes')}
            min={0}
            max={12}
            step={1}
            value={plan.minutes}
            set={(v) => set({ minutes: v })}
            show={w('min', { n: plan.minutes })}
          />
          <h3>{w('route')}</h3>
          <ol start={0} aria-live="polite">
            <li>★ {w('begin')}</li>
            {plan.route.map((_, i) => (
              <li key={i}>
                {names(i)}
                {depthAt(s, ...plan.route[i]) > depth + 1 && (
                  <>
                    <br />
                    <small>{w('deepStop', { d: Math.round(depthAt(s, ...plan.route[i])) })}</small>
                  </>
                )}
              </li>
            ))}
          </ol>
          <div className="row wrap">
            <Button
              icon="again"
              disabled={!plan.route.length}
              onClick={() => set({ route: plan.route.slice(0, -1) })}
            >
              {w('undo')}
            </Button>
            <Button kind="quiet" disabled={!plan.route.length} onClick={() => set({ route: [] })}>
              {w('clear')}
            </Button>
          </div>
        </div>
      </div>
      <Side
        label={w('graph', { d: depth.toLocaleString(), n: one(need) })}
        s={s}
        stops={stops}
        depth={depth}
        shares={[Math.abs(down) / 2, swim + plan.minutes, Math.abs(down) / 2]}
      />
      <p>{w('swim', { a: one(swim), b: plan.minutes, c: one(Math.abs(down)) })}</p>
      <div aria-live="polite">
        {limited ? (
          <>
            <Meter
              name={w('air')}
              have={need}
              need={have}
              show={w('airShow', { need: one(need), have: one(have) })}
              ok={spare >= 0}
              status={w(spare < 0 ? 'short' : spare < 1 ? 'tight' : 'enough')}
            />
            <p>{spare < 0 ? w('fix') : w('spare', { n: one(spare) })}</p>
          </>
        ) : (
          <p className="note good">{w(way === 'scuba' ? 'offAir' : 'noAir')}</p>
        )}
      </div>
      <div className="row wrap">
        <Button
          kind="main"
          onClick={() => {
            save({ ...plan, way, depth });
            setKept(true);
            finish();
          }}
        >
          {w('keep')}
        </Button>
        {p && isOpen(p, s) && (
          <Button
            icon="down"
            onClick={() => {
              save({ ...plan, way, depth });
              setPlan({ site: s.id, way });
              openPanel('plan', s.id);
            }}
          >
            {w('go')}
          </Button>
        )}
        <span aria-live="polite">{kept && w('kept')}</span>
      </div>
      <Facts notes={d.facts} />
      <small>{w('real')}</small>
    </div>
  );
}
/** The Dive from the side: the real seabed below the route, and the planned depth above it. */
function Side({
  s,
  stops,
  depth,
  shares,
  label,
}: {
  s: ReturnType<typeof siteOf>;
  stops: [number, number][];
  depth: number;
  shares: [number, number, number];
  label: string;
}) {
  const [W, H] = [720, 190];
  const pts = stops.length > 1 ? stops : [stops[0], [stops[0][0], stops[0][1] - 12] as [number, number]];
  const legs = pts.slice(1).map((q, i) => Math.hypot(q[0] - pts[i][0], q[1] - pts[i][1]));
  const total = legs.reduce((a, b) => a + b, 0) || 1;
  const sum = shares.reduce((a, b) => a + b, 0) || 1;
  const x1 = 30 + (shares[0] / sum) * (W - 60);
  const x2 = W - 30 - (shares[2] / sum) * (W - 60);
  const bed: number[] = [];
  for (let i = 0; i <= 60; i++) {
    let q = (i / 60) * total;
    let k = 0;
    while (k < legs.length - 1 && q > legs[k]) q -= legs[k++];
    const f = legs[k] ? q / legs[k] : 0;
    bed.push(
      depthAt(s, pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f),
    );
  }
  const most = Math.max(depth, ...bed) * 1.15;
  const y = (v: number) => 26 + (v / most) * (H - 40);
  const mid = bed.map(
    (b, i) => `${x1 + (i / 60) * (x2 - x1)},${y(Math.max(0.5, Math.min(depth, b * 0.92)))}`,
  );
  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={label}
      style={{ width: '100%', borderRadius: 16, display: 'block' }}
    >
      <defs>
        <linearGradient id="d-sea" x2="0" y2="1">
          <stop offset="0" stopColor="#8fd7e6" />
          <stop offset="1" stopColor="#145a78" />
        </linearGradient>
      </defs>
      <rect width={W} height={H} fill="#dff1f6" />
      <rect y="26" width={W} height={H - 26} fill="url(#d-sea)" />
      <path
        d={`M0 ${H}V${y(bed[0])}${bed.map((b, i) => `L${x1 + (i / 60) * (x2 - x1)} ${y(b)}`).join('')}L${W} ${y(bed[60])}V${H}z`}
        fill="#c5a66d"
        stroke="#7d6335"
        strokeWidth="3"
      />
      <line x1="0" x2={W} y1={y(depth)} y2={y(depth)} stroke="#fff" strokeDasharray="4 8" strokeWidth="2" />
      <polyline
        points={`30,26 ${mid.join(' ')} ${W - 30},26`}
        fill="none"
        stroke="#062a38"
        strokeWidth="9"
        strokeLinejoin="round"
      />
      <polyline
        points={`30,26 ${mid.join(' ')} ${W - 30},26`}
        fill="none"
        stroke="#f2b632"
        strokeWidth="4"
        strokeLinejoin="round"
      />
    </svg>
  );
}
